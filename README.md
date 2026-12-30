# CaribeSat

Monitoreo satelital de la región Caribe colombiana con datos públicos, publicado en una
web y como Shorts de YouTube.

| Qué mide | Fuente | Resolución |
|---|---|---|
| Línea de costa y agua (MNDWI) | Landsat 5/7/8/9, Sentinel-2 | 30 m / 10 m |
| Vegetación y manglar (NDVI) | Landsat, Sentinel-2 | 30 m / 10 m |
| Inundación reciente (radar, atraviesa nubes) | Sentinel-1 | 10 m |
| Lluvia mensual y anomalías | CHIRPS | ~5 km |
| Temperatura superficial del mar | NOAA OISST v2.1 | ~25 km |

## Estructura

```
config.yaml              regiones, parámetros de clima y video
caribesat/
  ee_init.py             autenticación Earth Engine
  imagery.py             Landsat/Sentinel armonizados, máscaras de nubes, índices
  climate.py             series mensuales de lluvia y SST con anomalías
  timelapse.py           compuestos anuales -> PNG + métrica
  video.py               Short vertical 1080x1920 con año, métrica y minigráfica
  youtube.py             subida con YouTube Data API v3
  pipeline.py            CLI: series | video | semanal
web/
  app.py                 FastAPI: /api/regiones, /api/capas/{region}
  static/index.html      mapa Leaflet + gráficas Plotly + videos
  static/data/*.json     datos generados por el pipeline
.github/workflows/semanal.yml   cron semanal que procesa, sube y hace commit
render.yaml              despliegue de la web en Render
```

## 1. Earth Engine

1. Crea un proyecto en Google Cloud y regístralo en https://code.earthengine.google.com/register.
2. Habilita la API de Earth Engine en el proyecto.
3. **Local:** `pip install -r requirements.txt`, luego `earthengine authenticate` y `export GEE_PROJECT=tu-proyecto`.
4. **Servidor/CI:** crea una cuenta de servicio con el rol *Earth Engine Resource Viewer* (y *Service Usage Consumer*),
   descarga su llave JSON y guárdala completa en la variable `GEE_SERVICE_ACCOUNT_JSON`.

> El nivel gratuito de Earth Engine es para uso no comercial. Si el canal se monetiza o el
> proyecto se usa comercialmente, revisa los planes de Earth Engine para uso comercial.

## 2. Probar local

```bash
python -m caribesat.pipeline series                     # genera web/static/data/*.json
python -m caribesat.pipeline video --region puerto_colombia   # video en out/
uvicorn web.app:app --reload                            # http://localhost:8000
```

## 3. YouTube

1. En Google Cloud habilita **YouTube Data API v3** y crea un cliente OAuth tipo *App de escritorio*.
2. Descarga `client_secret.json` en la raíz y ejecuta `python scripts/youtube_token.py`.
3. Guarda `YT_CLIENT_ID`, `YT_CLIENT_SECRET` y `YT_REFRESH_TOKEN`.
4. `python -m caribesat.pipeline video --region la_mojana --upload`

> **Importante:** los videos subidos por API desde proyectos no verificados quedan como
> **privados**, aunque pidas `public`. Para publicarlos automáticamente debes solicitar la
> auditoría de la API de YouTube (formulario de cumplimiento de YouTube API Services).
> Mientras tanto, los videos se suben privados y los publicas a mano desde YouTube Studio.
> Además, mientras la pantalla de consentimiento OAuth esté en modo *Testing*, el refresh
> token caduca a los 7 días: pásala a *In production*.

## 4. Automatizar y publicar

1. Sube el repo a GitHub y crea los secretos: `GEE_PROJECT`, `GEE_SERVICE_ACCOUNT_JSON`,
   `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
2. El workflow corre cada lunes: actualiza las series, genera el video de una región
   (rotación semanal), lo sube y hace commit de los JSON.
3. En Render crea un *Blueprint* desde el repo (usa `render.yaml`) y define `GEE_PROJECT`
   y `GEE_SERVICE_ACCOUNT_JSON`. Cada commit del workflow redespliega la web con datos nuevos.
4. Para lanzar un video a mano: Actions → *Proceso semanal* → *Run workflow* → región.

## 5. Reels narrados y publicación cada dos días

Los reels ahora llevan voz, subtítulos palabra por palabra y escenas animadas (mapa que se acerca
al lugar, cifra que cuenta, cierre con pregunta). Todo se genera con código, sin videos de terceros.

| Archivo | Qué hace |
|---|---|
| `caribesat/voz.py` | Narración con Piper (gratis), ElevenLabs (opcional) o silencio de prueba |
| `caribesat/alinear.py` | Tiempo de cada palabra para los subtítulos, con Whisper |
| `caribesat/guion.py` | Guion de cada región a partir de sus cifras; textos de publicación |
| `caribesat/animado.py` | Motor de escenas, subtítulos y mezcla de voz con la música original |
| `caribesat/reel.py` | Reels "Así cambió", "¿Adivinas dónde es?" y "El Caribe este mes" |
| `caribesat/curiosidad.py` | Reels de curiosidades de ciencia desde `curiosidades/*.yaml` |
| `caribesat/turnos.py` | Qué toca cada día: un reel cada dos días en un ciclo de 4 turnos |
| `caribesat/publicar.py` | Aloja el video y lo publica en Instagram y YouTube |
| `.github/workflows/publicar.yml` | Corre todos los días a las 5 p. m. y publica en días de turno |

**Voz.** En `config.yaml`, `narracion.motor: auto` narra con ElevenLabs cuando existe el secreto
`ELEVENLABS_API_KEY` y al mes le quedan caracteres para el guion completo; si no, usa Piper con la voz
`es_AR-daniela-high`, que los procesos descargan la primera vez y guardan en caché. Un guion de más de
`max_caracteres_reel` (650) también va con Piper, para que los 10.000 caracteres del plan gratis alcancen
para unos 15 reels al mes. Con el plan gratis el título lleva "Voz: elevenlabs.io".
Para probar sin voz: `CARIBESAT_VOZ=prueba python -m caribesat.pipeline curiosidad --archivo curiosidades/ejemplo-landsat.yaml`.

**Dos estilos que se alternan.** Las curiosidades salen una vez en estilo `plano` (dibujos técnicos
azules que se trazan solos y luego se colorean, `caribesat/plano.py`) y la siguiente en estilo `vector`
(ilustración plana con cielo de noche y mar del Caribe, `caribesat/vector.py`); el orden está en
`config.yaml` → `reels.estilos` y el registro guarda cuál salió. Las letras Nunito y Poppins (licencia
OFL) las baja `python -m caribesat.tipografias` en cada proceso. Para probar uno:
`python -m caribesat.pipeline curiosidad --archivo curiosidades/ejemplo-landsat.yaml --estilo vector`.
Cada curiosidad puede llevar `serie` (etiqueta con número de episodio automático), `gancho` (la pregunta o
"esto es lo que pasa cuando…" que abre el reel), `sorpresa` (un dato sorpresa antes del cierre) y escenas
`corte` (pieza abierta con capas, flechas y etiquetas) y `medida` (número con su línea de medida). Las
palabras clave de los subtítulos salen sobre un recuadro de color.
También hay escenas `recorrido` (la idea contada como un camino con paradas numeradas que un punto
recorre), la clave `paso` (tarjeta "2/4 Captura" que se llena paso a paso) y la mascota de CaribeSat,
un satélite pequeño con cara (`caribesat/extras.py`): con `mascota: true` se sorprende con el dato
sorpresa y se despide en el cierre, y en una escena puede preguntar "¿Y si…?" en un globo.

**Subtítulos con Whisper.** Con `narracion.subtitulos: whisper`, faster-whisper (licencia MIT) escucha la
voz ya narrada y toma el tiempo real de cada palabra, así el subtítulo sale justo cuando suena; el texto
sigue siendo el del guion. El modelo `base` se descarga la primera vez y queda en caché. Si no está
instalado, los tiempos se reparten según el largo de cada palabra (`subtitulos: proporcional`).

**Curiosidades.** Cada archivo de `curiosidades/` es un reel (ver `PLANTILLA.yaml`). Solo salen los que
tienen `aprobado: true`. Si en un turno de curiosidad no hay ninguna aprobada, sale un lugar del catálogo.

**Encender la publicación automática.**
1. Instagram: cuenta profesional (Creador). En developers.facebook.com crea una app con el producto
   Instagram (inicio de sesión de Instagram), conecta @caribe.sat, da los permisos
   `instagram_business_basic` e `instagram_business_content_publish` y genera un token de larga duración.
2. Guarda los secretos `IG_USER_ID` e `IG_ACCESS_TOKEN`. El proceso renueva el token en cada corrida y
   avisa si Instagram entrega uno nuevo.
3. Alojamiento: por defecto los videos se suben a una versión pública del repositorio (etiqueta `reels`).
   Si Instagram no acepta esos enlaces, crea un bucket público de Cloudflare R2 y guarda `R2_ACCOUNT_ID`,
   `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET` y la variable `R2_PUBLIC_URL`.
4. YouTube usa los secretos que ya existen. Sin la auditoría de la API, los videos quedan privados.
5. Crea la variable del repositorio `PUBLICAR_POR_TURNOS` = `si`. Desde ese momento el lunes solo
   actualiza los datos de la web y el reel sale por turnos.
6. Opcional: en Settings → Environments → `publicacion`, agrégate como revisor para aprobar cada reel
   antes de que salga.

Para generar el reel de un turno sin publicarlo: Actions → *Reel cada dos días* → *Run workflow*
(deja *Publicar* sin marcar) y descarga el artefacto `reel-del-turno`.

## Agregar una región

Añade un bloque en `config.yaml` con `id`, `nombre`, `tema`, `bbox`, `sensor`
(`landsat` para históricos desde 1985, `sentinel2` para detalle desde 2017),
`capa_video` (`rgb`, `ndvi`, `agua`), `metrica` (`agua`, `ndvi`), `anio_inicio` y `paso_anios`.
Dibuja el rectángulo en https://geojson.io para obtener el bbox. Mantén el video por
debajo de 60 s: con los tiempos por defecto caben unos 30 años.

## Limitaciones conocidas

- El Caribe es muy nuboso: los compuestos anuales usan la mediana de todas las escenas
  sin nubes, pero algunos años pueden verse incompletos. Para inundaciones usa la capa de radar.
- La métrica de agua cuenta solo píxeles despejados; compárala entre años con cautela.
- Landsat 7 (2003-2012) tiene franjas sin datos; la mediana las disimula en parte.
- Los bbox del `config.yaml` son aproximados; ajústalos a tu zona de interés.
