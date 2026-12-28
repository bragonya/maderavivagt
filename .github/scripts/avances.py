#!/usr/bin/env python3
"""Actualiza las páginas de avance de obra (avances/<proyecto>/).

  avances.py excel "Control de avances.xlsx" --proyecto westin
      Lee el Excel y reescribe datos.json. Imprime qué cambió.

  avances.py foto a.jpg b.jpg --proyecto westin --celda E13 --nota "Primera mano de tinte"
      Agrega fotos a la galería. Con --celda (o --elemento) también salen junto a ese elemento.
      Celdas de la pestaña de materiales: --celda "Materiales faltantes!C4"

  avances.py quitar-foto 2026-12-27-01 --proyecto westin

Necesita openpyxl y Pillow (y pillow-heif para fotos .heic de iPhone).
"""
import argparse, datetime, json, re, sys, unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
HOY = datetime.datetime.now(ZoneInfo("America/Guatemala")).date().isoformat()

COL_AVANCES = {
    "#": "n", "elemento": "nombre", "estado": "estado", "% avance": "avance",
    "lo que llevamos avanzado": "hecho", "lo que falta": "falta",
    "materiales pendientes": "pendientes",
}
# «Observaciones» no se publica: suele traer notas internas.
COL_MATERIALES = {
    "elemento": "elemento", "categoria": "categoria", "material / descripcion": "material",
    "cantidad": "cantidad", "unidad": "unidad", "estado": "estado",
}


def llano(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return " ".join(s.lower().split())


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", llano(s)).strip("-")


def texto(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def encabezado(ws, columnas, obligatorias):
    for fila in ws.iter_rows(min_row=1, max_row=40):
        mapa = {columnas[llano(c.value)]: c.column_letter for c in fila if llano(c.value) in columnas}
        if all(o in mapa for o in obligatorias):
            return fila[0].row, mapa
    sys.exit(f"No encontré los encabezados en la pestaña «{ws.title}».")


def hoja(wb, nombre):
    for ws in wb:
        if llano(ws.title) == llano(nombre):
            return ws
    return None


def leer_excel(ruta):
    import openpyxl
    wb = openpyxl.load_workbook(ruta, data_only=True)
    av = hoja(wb, "Avances")
    if av is None:
        sys.exit("El Excel no tiene la pestaña «Avances».")

    estados = []
    pe = hoja(wb, "Porcentaje por estado")
    if pe is not None:
        for nombre, pct in pe.iter_rows(min_row=2, max_col=2, values_only=True):
            if nombre:
                estados.append({"nombre": texto(nombre), "avance": float(pct or 0)})
    por_estado = {llano(e["nombre"]): e["avance"] for e in estados}

    materiales = []
    mf = hoja(wb, "Materiales faltantes")
    if mf is not None:
        f0, cols = encabezado(mf, COL_MATERIALES, ("elemento", "material"))
        for r in range(f0 + 1, mf.max_row + 1):
            m = {k: texto(mf[f"{c}{r}"].value) for k, c in cols.items()}
            if m["elemento"] or m["material"]:
                materiales.append({"fila": r, **m})

    f0, cols = encabezado(av, COL_AVANCES, ("nombre", "estado"))
    elementos = []
    for r in range(f0 + 1, av.max_row + 1):
        v = {k: av[f"{c}{r}"].value for k, c in cols.items()}
        nombre = texto(v["nombre"])
        if not nombre:
            continue
        estado = texto(v["estado"])
        if estado and llano(estado) not in por_estado:
            print(f"AVISO: el estado «{estado}» de {nombre} no está en «Porcentaje por estado».")
        calculado = por_estado.get(llano(estado), 0.0)
        pct = v.get("avance")
        pct = float(pct) if isinstance(pct, (int, float)) else calculado
        if abs(pct - calculado) > 0.001:
            print(f"AVISO: {nombre} dice {pct:.0%} pero su estado vale {calculado:.0%}. Publico {pct:.0%}.")
        pendientes = sum(1 for m in materiales
                         if llano(m["elemento"]) == llano(nombre) and llano(m.get("estado")) != "en taller")
        elementos.append({
            "id": slug(nombre), "n": int(v.get("n") or len(elementos) + 1), "fila": r,
            "nombre": nombre, "estado": estado, "avance": round(pct, 4),
            "hecho": texto(v.get("hecho")), "falta": texto(v.get("falta")), "pendientes": pendientes,
        })
    if not elementos:
        sys.exit("La pestaña «Avances» no tiene elementos.")
    ids = [e["id"] for e in elementos]
    if len(set(ids)) != len(ids):
        sys.exit("Hay elementos con el mismo nombre en «Avances»; cada uno necesita un nombre distinto.")
    return {
        "avance": round(sum(e["avance"] for e in elementos) / len(elementos), 4),
        "instalados": sum(llano(e["estado"]) == "instalado" for e in elementos),
        "estados": estados,
        "columnas": {c: k for k, c in cols.items()},
        "elementos": elementos,
        "materiales": materiales,
    }


def cargar(ruta, defecto):
    return json.loads(ruta.read_text("utf-8")) if ruta.exists() else defecto


def guardar(ruta, obj):
    ruta.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", "utf-8")


def cmd_excel(a, carpeta):
    antes = cargar(carpeta / "datos.json", {})
    datos = {"actualizado": a.fecha or HOY, **leer_excel(a.archivo)}
    guardar(carpeta / "datos.json", datos)

    print(f"Avance general: {antes.get('avance', 0) * 100:.1f}% -> {datos['avance'] * 100:.1f}%"
          f" · instalados {datos['instalados']} de {len(datos['elementos'])}")
    viejos = {e["id"]: e for e in antes.get("elementos", [])}
    nuevos = {e["id"]: e for e in datos["elementos"]}
    if viejos:
        for i, e in nuevos.items():
            v = viejos.get(i)
            if v is None:
                print(f"  + {e['nombre']} (nuevo)")
                continue
            for k in ("estado", "avance", "hecho", "falta", "pendientes"):
                if v[k] != e[k]:
                    print(f"  {e['nombre']} · {k}: {v[k]!r} -> {e[k]!r}")
        for i in viejos.keys() - nuevos.keys():
            print(f"  - {viejos[i]['nombre']} (ya no está)")
    huerfanas = [f["id"] for f in cargar(carpeta / "fotos.json", [])
                 if f.get("elemento") and f["elemento"] not in nuevos]
    if huerfanas:
        print("AVISO: fotos de elementos que cambiaron de nombre o ya no están:", ", ".join(huerfanas))


def ubicar(celda, datos):
    """Convierte una celda del Excel en (elemento, campo, material)."""
    pestana, _, ref = celda.rpartition("!")
    m = re.fullmatch(r"\$?([A-Za-z]+)\$?(\d+)", ref.strip())
    if not m:
        sys.exit(f"No entiendo la celda «{celda}».")
    col, fila = m[1].upper(), int(m[2])
    if "material" in llano(pestana):
        for x in datos["materiales"]:
            if x["fila"] == fila:
                return slug(x["elemento"]) or None, None, x["material"]
        sys.exit(f"No hay material en la fila {fila}.")
    for e in datos["elementos"]:
        if e["fila"] == fila:
            campo = datos["columnas"].get(col)
            return e["id"], campo if campo in ("hecho", "falta") else None, None
    sys.exit(f"No hay elemento en la fila {fila} de «Avances».")


def cmd_foto(a, carpeta):
    from PIL import Image, ImageCms, ImageOps
    import io
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except ImportError:
        pass
    datos = cargar(carpeta / "datos.json", {"elementos": [], "materiales": [], "columnas": {}})
    elemento = campo = material = None
    if a.celda:
        elemento, campo, material = ubicar(a.celda, datos)
    elif a.elemento:
        elemento = slug(a.elemento)
        if elemento not in {e["id"] for e in datos["elementos"]}:
            sys.exit(f"No existe el elemento «{a.elemento}».")

    fotos = cargar(carpeta / "fotos.json", [])
    (carpeta / "fotos").mkdir(exist_ok=True)
    for ruta in a.archivos:
        im = Image.open(ruta)
        tomada = im.getexif().get_ifd(0x8769).get(0x9003) or im.getexif().get(0x0132) or ""
        m = re.match(r"(\d{4}):(\d\d):(\d\d)", str(tomada))
        fecha = a.fecha or ("-".join(m.groups()) if m and m[1] > "2000" else HOY)
        icc = im.info.get("icc_profile")
        im = ImageOps.exif_transpose(im).convert("RGB")
        if icc:
            try:
                im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                               ImageCms.createProfile("sRGB"))
            except ImageCms.PyCMSError:
                pass
        n = 1 + max([int(f["id"][-2:]) for f in fotos if f["id"][:10] == fecha] or [0])
        ident = f"{fecha}-{n:02d}"
        # Imagen nueva: así no se publican la ubicación GPS ni los demás datos del teléfono.
        for lado, suf, q in ((1800, "", 82), (560, "-mini", 76)):
            c = im.copy()
            c.thumbnail((lado, lado), Image.LANCZOS)
            limpia = Image.new("RGB", c.size)
            limpia.paste(c)
            limpia.save(carpeta / "fotos" / f"{ident}{suf}.jpg", quality=q, progressive=True)
            if not suf:
                w, h = c.size
        f = {"id": ident, "fecha": fecha, "ancho": w, "alto": h, "nota": a.nota or ""}
        if elemento:
            f["elemento"] = elemento
        if campo:
            f["campo"] = campo
        if material:
            f["material"] = material
        fotos.append(f)
        print(f"{ident}: {Path(ruta).name} -> {elemento or 'galería general'}"
              + (f" / {campo}" if campo else "") + (f" / {material}" if material else ""))
    fotos.sort(key=lambda f: f["id"], reverse=True)
    guardar(carpeta / "fotos.json", fotos)


def cmd_quitar(a, carpeta):
    fotos = cargar(carpeta / "fotos.json", [])
    if a.id not in {f["id"] for f in fotos}:
        sys.exit(f"No existe la foto {a.id}.")
    guardar(carpeta / "fotos.json", [f for f in fotos if f["id"] != a.id])
    for suf in ("", "-mini"):
        (carpeta / "fotos" / f"{a.id}{suf}.jpg").unlink(missing_ok=True)
    print(f"Quité {a.id}.")


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(dest="cmd", required=True)
s = sub.add_parser("excel"); s.add_argument("archivo"); s.set_defaults(f=cmd_excel)
s = sub.add_parser("foto"); s.add_argument("archivos", nargs="+"); s.set_defaults(f=cmd_foto)
s.add_argument("--celda"); s.add_argument("--elemento"); s.add_argument("--nota")
s = sub.add_parser("quitar-foto"); s.add_argument("id"); s.set_defaults(f=cmd_quitar)
for s in sub.choices.values():
    s.add_argument("--proyecto", required=True)
    s.add_argument("--fecha", help="AAAA-MM-DD; si falta, hoy (o la fecha de la foto)")
a = p.parse_args()
carpeta = RAIZ / "avances" / a.proyecto
if not carpeta.is_dir():
    sys.exit(f"No existe avances/{a.proyecto}/.")
a.f(a, carpeta)
