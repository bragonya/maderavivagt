# maderavivagt

Sitio de Madera Viva (maderavivagt.com). HTML, CSS y JavaScript sin paso de compilación: GitHub Pages publica la carpeta tal cual.

- `index.html` — contenido de la página. El formulario usa Web3Forms; la llave se inyecta en el deploy (`__WEB3FORMS_ACCESS_KEY__`), por eso el formulario solo envía en el sitio publicado desde `main`.
- `planificador/index.html` — página del planificador por presupuesto (Stackline), con la misma barra y pie del inicio; se llega desde «Planificador» en el menú. Su llave pública (`__STACKLINE_PLANNER_KEY__`) se inyecta en el deploy desde la variable `STACKLINE_PLANNER_KEY`.
- `avances/<proyecto>/` — control de avances para un cliente, sin enlaces desde el sitio y con `noindex` (igual que `propuestas/`). Ver «Control de avances».
- `css/site.css` — estilos. Tiene dos modos: base (todo visible, sin animación) y `html.motion` (escenas guiadas por el scroll).
- `js/site.js` — animaciones: el video de fondo del inicio que se funde en blanco al bajar, el carrusel del recorrido (cambia cada 15 s; clic o deslizar avanza), etc.
- `js/vendor/` — GSAP 3.15 (ScrollTrigger, SplitText) y Lenis 1.3, copiados aquí para no depender de un CDN.
- `img/SOURCES.md` — de dónde sale cada foto y video, y los créditos de audio.

Para verlo en tu máquina basta un servidor estático, por ejemplo `npx serve .`

Pruebas rápidas: `?estatico` muestra la versión sin animaciones; `?sinlenis` desactiva el scroll suave.

Para agregar fotos de proyectos reales, pon `<figure>` dentro de `#galeria`, entre los comentarios `PROYECTOS:INICIO` y `PROYECTOS:FIN` de `index.html` (clases opcionales `alto` y `ancho`).

## Control de avances

`avances/westin/` (maderavivagt.com/avances/westin/) lee `datos.json` y `fotos.json`, y busca cambios cada minuto mientras está abierta. Los dos archivos se generan con un script; no hace falta editarlos a mano:

```
pip install openpyxl pillow pillow-heif
python3 .github/scripts/avances.py excel "Control de avances.xlsx" --proyecto westin
python3 .github/scripts/avances.py foto a.jpg b.jpg --proyecto westin --celda E13 --nota "Primera mano de tinte"
python3 .github/scripts/avances.py foto c.jpg --proyecto westin          # solo galería general
python3 .github/scripts/avances.py quitar-foto 2026-12-27-01 --proyecto westin
```

- `--celda` es la celda del último Excel cargado: en «Avances», una celda de la columna E o F pone la foto bajo ese texto; cualquier otra, junto al elemento. Para materiales, `--celda "Materiales faltantes!C4"`. La foto queda ligada al nombre del elemento, así que mover filas no la afecta.
- Toda foto entra también a la galería general, reducida y sin los datos del teléfono (ubicación GPS incluida).
- «Observaciones» de la pestaña de materiales no se publica.
- El repositorio es público: lo que se suba aquí lo puede ver cualquiera que lo encuentre.

## Meta Pixel

The homepage includes Meta Pixel `1509813702210954` in the document head. The Pixel ID is public by design and does not belong in GitHub Secrets.

The site tracks page views, WhatsApp and email contacts, appointment-intent clicks, successful appointment form submissions (`Lead`), commercial-video playback, Instagram outbound clicks, and first views of key sections.

Catalog interactions use Meta's `ViewContent` standard event for each visible design, with `content_ids`, `content_name`, `content_category`, `catalog_id`, `design_id`, and `design_slug`. Custom events record magazine opens (`CatalogMagazineView`), design views (`CatalogDesignView`), WhatsApp quote intent (`CatalogQuoteIntent`), and copied catalog links (`CatalogShare`).