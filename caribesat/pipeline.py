"""CLI del proyecto.

  python -m caribesat.pipeline series                  # series de clima + métricas para la web
  python -m caribesat.pipeline video --region la_mojana [--upload]
  python -m caribesat.pipeline semanal [--upload]      # lo que corre el cron cada semana
  python -m caribesat.pipeline turno [--publicar] [--fecha 2026-12-29] [--tipo lugar]
                                                       # reel del día (uno cada dos días)
  python -m caribesat.pipeline curiosidad --archivo curiosidades/x.yaml   # solo genera el video
  python -m caribesat.pipeline adivina --region bocas_ceniza
  python -m caribesat.pipeline clima-mes
"""
import argparse
import datetime as dt
import json

from . import climate, timelapse, video
from .config import DATA_DIR, OUT_DIR, get_region, load_config
from .ee_init import bbox_geom, init_ee


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _read_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def cmd_series(cfg, only=None):
    c = cfg["clima"]
    ref = tuple(c["climatologia"])
    for r in cfg["regiones"]:
        if only and r["id"] != only:
            continue
        print(f"Series: {r['nombre']}")
        geom = bbox_geom(r["bbox"])
        path = DATA_DIR / f"{r['id']}.json"
        data = _read_json(path, {})
        data.update({
            "region": r,
            "actualizado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
            "lluvia": climate.precipitation(geom, c["anio_inicio"], ref),
            "sst": (climate.sea_surface_temperature(geom, c["anio_inicio"], ref)
                    if r.get("mar", True) else None),
        })
        _write_json(path, data)


def _frames(cfg, r, solo_ultimo=False):
    year = dt.date.today().year - 1   # último año completo
    if solo_ultimo:
        r = {**r, "anio_inicio": year}
    print(f"Timelapse: {r['nombre']} ({r['anio_inicio']}-{year})")
    frames = timelapse.build_frames(r, OUT_DIR / r["id"] / "frames", year)
    if not frames or (len(frames) < 2 and not solo_ultimo):
        raise SystemExit("No hay suficientes años con imágenes para el video.")
    if not solo_ultimo:
        # la métrica anual también alimenta la web
        path = DATA_DIR / f"{r['id']}.json"
        data = _read_json(path, {"region": r})
        data["metrica_anual"] = [{"anio": f["anio"], "valor": f["valor"]} for f in frames]
        _write_json(path, data)
    return frames, year


def _narrado(cfg) -> bool:
    return bool(cfg.get("narracion", {}).get("activa"))


def _nombre_siguiente(cfg, actual_id):
    from . import guion, turnos
    try:
        sig = turnos.siguiente_lugar(cfg, turnos.leer_registro() + [{"tipo": "lugar", "region": actual_id,
                                                                     "fecha": "9999"}])
        return guion.hablado(sig)
    except Exception:
        return None


def construir_lugar(cfg, r) -> dict:
    """Arma el reel \"Así cambió\" (narrado si narracion.activa) y su texto."""
    frames, year = _frames(cfg, r)
    out = OUT_DIR / r["id"]
    if _narrado(cfg):
        from . import reel
        res = reel.asi_cambio(r, frames, out, cfg["narracion"], siguiente=_nombre_siguiente(cfg, r["id"]))
        mp4, jpg = res["mp4"], res["jpg"]
    else:
        mp4, jpg = video.build_video(r, frames, out / f"{r['id']}_{year}.mp4", cfg["video"]), None
    texto = video.texto_publicacion(r, frames)
    mp4.with_suffix(".txt").write_text(texto, encoding="utf-8")
    a, b = frames[0]["anio"], frames[-1]["anio"]
    return {"mp4": mp4, "jpg": jpg, "texto": texto, "frames": frames,
            "titulo": f"{r['nombre']} desde el espacio: {a}–{b} | {r['tema']} #Shorts",
            "etiquetas": ["satélite", "Caribe", "Colombia", r["tema"]]}


def cmd_video(cfg, region_id, upload=False):
    r = get_region(cfg, region_id)
    pieza = construir_lugar(cfg, r)
    mp4, texto, frames = pieza["mp4"], pieza["texto"], pieza["frames"]
    print(f"  Video: {mp4}")
    if not upload:
        return
    from .youtube import upload_short
    a, b = frames[0]["anio"], frames[-1]["anio"]
    from . import voz as V
    cred = V.credito(cfg.get("narracion", {})) if _narrado(cfg) else ""
    title = f"{r['nombre']} desde el espacio: {a}–{b} | {r['tema']}{cred} #Shorts"
    desc = texto + ("\n\nVoz: elevenlabs.io" if cred else "") + "\n#Shorts"
    try:
        vid = upload_short(mp4, title, desc, ["satélite", "Caribe", "Colombia", r["tema"]],
                           cfg["video"].get("privacidad", "public"))
    except Exception as e:  # el video queda en los artefactos del flujo aunque falle la subida
        msg = str(e).replace("\n", " ")[:400]
        if "invalid_grant" in msg:
            msg = ("El permiso de YouTube venció o fue revocado (invalid_grant). Saca un refresh token "
                   "nuevo en el OAuth Playground y actualiza el secreto YT_REFRESH_TOKEN. " + msg)
        print(f"::error title=Subida a YouTube::{msg}")
        raise SystemExit(1)
    print(f"  Publicado: https://youtube.com/shorts/{vid}")
    vids = _read_json(DATA_DIR / "videos.json", [])
    vids.insert(0, {"id": vid, "region": r["id"], "titulo": title,
                    "fecha": dt.date.today().isoformat()})
    _write_json(DATA_DIR / "videos.json", vids[:200])


def cmd_reels(cfg, regiones: str):
    for rid in [x.strip() for x in regiones.split(",") if x.strip()]:
        try:
            cmd_series(cfg, rid)          # también deja listas las gráficas de la web
        except Exception as e:
            print(f"::warning title=Series {rid}::{type(e).__name__}: {str(e)[:200]}")
        cmd_video(cfg, rid, upload=False)


def cmd_semanal(cfg, upload=False):
    cmd_series(cfg)
    cmd_video(cfg, siguiente_region(cfg), upload)


def siguiente_region(cfg) -> str:
    cfg = {**cfg, "regiones": [r for r in cfg["regiones"] if not r.get("omitir_video")]}
    """Elige la región que lleva más tiempo sin reel (las que nunca han tenido van primero),
    así cada semana sale un lugar distinto y no se repite hasta recorrerlas todas."""
    ultimo = {}
    for v in _read_json(DATA_DIR / "videos.json", []):
        ultimo[v["region"]] = max(ultimo.get(v["region"], ""), v.get("fecha", ""))
    orden = {r["id"]: i for i, r in enumerate(cfg["regiones"])}
    elegida = min(cfg["regiones"], key=lambda r: (ultimo.get(r["id"], ""), orden[r["id"]]))
    print(f"Región de la semana: {elegida['nombre']} (último reel: {ultimo.get(elegida['id'], 'nunca')})")
    return elegida["id"]


# ---------------------------------------------------------------- un reel cada dos días
def construir_adivina(cfg, r) -> dict:
    from . import reel
    frames, _ = _frames(cfg, r, solo_ultimo=True)
    res = reel.adivina(r, frames, OUT_DIR / r["id"], cfg["narracion"])
    texto = reel.texto_adivina(r, frames)
    return {**res, "texto": texto, "titulo": "¿Adivinas dónde es? Imagen de satélite del Caribe #Shorts",
            "etiquetas": ["satélite", "Caribe", "Colombia", "adivina"]}


def construir_clima_mes(cfg) -> dict | None:
    from . import reel
    res = reel.caribe_este_mes(cfg, DATA_DIR, OUT_DIR / "clima_mes", cfg["narracion"])
    if not res:
        return None
    return {**res, "titulo": "El Caribe este mes: lluvia y mar frente a lo normal #Shorts",
            "etiquetas": ["clima", "Caribe", "Colombia", "lluvia"]}


def construir_curiosidad(cfg, c, estilo=None) -> dict:
    """estilo: plano o vector (se alternan reel a reel); 'clasico' usa el diseño anterior."""
    from . import curiosidad, estilos, guion
    estilo = estilo or c.get("estilo") or cfg.get("reels", {}).get("estilos", ["plano"])[0]
    if c.get("serie") and not c.get("episodio"):
        from . import turnos
        c["episodio"] = turnos.siguiente_episodio(c["serie"], turnos.leer_registro())
    if estilo == "clasico":
        res = curiosidad.construir(c, OUT_DIR / "curiosidades", cfg["narracion"])
        res["estilo"] = "clasico"
    else:
        res = estilos.construir(c, OUT_DIR / "curiosidades", cfg["narracion"], estilo)
    texto = guion.texto_curiosidad(c)
    res["mp4"].with_suffix(".txt").write_text(texto, encoding="utf-8")
    return {**res, "texto": texto, "titulo": f"{c.get('gancho') or c['titulo']} #Shorts",
            "etiquetas": ["ciencia", "tecnología", "curiosidades"] + c.get("etiquetas", [])}


def cmd_turno(cfg, fecha=None, tipo=None, publicar=False):
    from . import publicar as pub
    from . import turnos
    tcfg = cfg.get("turnos", {})
    hoy = dt.date.fromisoformat(fecha) if fecha else dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).date()
    inicio = dt.date.fromisoformat(str(tcfg.get("inicio", "2026-12-29")))
    tipo = tipo or turnos.turno_de(hoy, inicio)
    if not tipo:
        print(f"{hoy}: hoy no toca reel (uno cada dos días desde {inicio}).")
        return
    reg = turnos.leer_registro()
    if any(x.get("fecha") == hoy.isoformat() and x.get("instagram") for x in reg) and publicar:
        print(f"{hoy}: ya se publicó el reel de hoy.")
        return
    entrada = {"fecha": hoy.isoformat(), "tipo": tipo}
    pieza = None
    if tipo == "curiosidad":
        c = turnos.siguiente_curiosidad(reg)
        if c:
            pieza = construir_curiosidad(cfg, c, turnos.siguiente_estilo(cfg, reg))
            entrada["id"] = c["id"]
            entrada["estilo"] = pieza["estilo"]
            if c.get("serie"):
                entrada["serie"], entrada["episodio"] = c["serie"], c["episodio"]
        else:
            print("::notice title=Sin curiosidad aprobada::Sale un lugar del catálogo en su lugar.")
            tipo = entrada["tipo"] = "catalogo"
    if tipo == "clima_mes":
        pieza = construir_clima_mes(cfg)
        if pieza:
            entrada["region"] = pieza["region"]
        else:
            tipo = entrada["tipo"] = "catalogo"
    if tipo == "adivina":
        r = turnos.del_catalogo(cfg, reg, "adivina")
        pieza = construir_adivina(cfg, r)
        entrada["region"] = r["id"]
    if tipo in ("lugar", "catalogo"):
        r = turnos.siguiente_lugar(cfg, reg) if tipo == "lugar" else turnos.del_catalogo(cfg, reg, "catalogo")
        pieza = construir_lugar(cfg, r)
        entrada["region"] = r["id"]
    print(f"{hoy}: turno {tipo} -> {pieza['mp4']}")
    if not publicar:
        print("  Solo se generó el video (sin --publicar).")
        return
    from . import voz as V
    cred = V.credito(cfg.get("narracion", {}))
    if cred:
        pieza["titulo"] = pieza["titulo"].replace(" #Shorts", cred + " #Shorts")
        pieza["texto"] = pieza["texto"] + "\n\nVoz: elevenlabs.io"
    res = pub.publicar(pieza, cfg["video"].get("privacidad", "public"))
    entrada.update(res)
    reg.append(entrada)
    turnos.guardar_registro(reg)
    if tipo in ("lugar", "catalogo") and res.get("youtube"):
        vids = _read_json(DATA_DIR / "videos.json", [])
        vids.insert(0, {"id": res["youtube"]["id"], "region": entrada["region"], "titulo": pieza["titulo"],
                        "fecha": hoy.isoformat()})
        _write_json(DATA_DIR / "videos.json", vids[:200])
    if not res.get("instagram") and not res.get("youtube"):
        raise SystemExit("No se publicó en ninguna plataforma: " + " | ".join(res["errores"]))


def cmd_cuadros(cfg, region_id, anios: str, ancho: int = 1080, ventana: int = 1, relieve: str = "",
                municipios: str = ""):
    """Baja las imágenes de satélite reales de una región para usarlas en una curiosidad:
    out/cuadros/<region>/rgb_<año>.png (compuesto anual Landsat o Sentinel-2 en color real) y
    ghsl_<año>.png (lo construido según el GHSL, en naranja y transparente, épocas de 5 años)."""
    import io
    import ee
    import requests
    from PIL import Image
    from . import imagery
    r = get_region(cfg, region_id)
    geom = bbox_geom(r["bbox"])
    out = OUT_DIR / "cuadros" / r["id"]
    out.mkdir(parents=True, exist_ok=True)

    def bajar(img, nombre):
        # misma proyección para todas, así las capas quedan alineadas (el GHSL viene en Mollweide)
        for intento in (1, 2):
            try:
                url = img.getThumbURL({"region": geom, "dimensions": ancho, "format": "png", "crs": "EPSG:3857"})
                resp = requests.get(url, timeout=300)
                if not resp.ok:
                    raise RuntimeError(f"Earth Engine {resp.status_code}: {resp.text[:300]}")
                Image.open(io.BytesIO(resp.content)).save(out / nombre)
                print(f"  {nombre}")
                return
            except Exception as e:      # una imagen que falla no tumba las demás
                print(f"::warning title={nombre} (intento {intento})::{type(e).__name__}: {str(e)[:200]}")

    for anio in [int(a) for a in anios.split(",") if a.strip()]:
        # tres años alrededor del año pedido, para tapar los huecos de nubes de los satélites viejos
        # desde 2013 hay Landsat 8 y 9: basta con un año y con escenas de pocas nubes (zonas grandes no se cuelgan)
        v_ = 0 if anio >= 2013 else ventana
        ini, fin = f"{anio - v_}-01-01", f"{anio + v_ + 1}-01-01"
        if r["sensor"] == "sentinel2":
            col_ = imagery.sentinel2(geom, ini, fin, max_nubes=40)
        else:
            col_ = imagery.landsat(geom, ini, fin, max_nubes=50)
        comp, n = col_.median().clip(geom), col_.size()
        if n.getInfo() == 0:
            print(f"  {anio}: sin escenas")
            continue
        bajar(imagery.visualized(comp, "rgb"), f"rgb_{anio}.png")
    if relieve:
        # mapa de relieve de una zona amplia (por defecto el Caribe colombiano) para el mapa 3D del inicio:
        # elevación en tierra, profundidad en el mar, sombreado, y bordes del país y los departamentos
        o, s_, e, n_ = [float(x) for x in relieve.split(",")]
        zona = ee.Geometry.Rectangle([o, s_, e, n_], geodesic=False)
        srtm = ee.Image("USGS/SRTMGL1_003").select("elevation")
        etopo = ee.Image("NOAA/NGDC/ETOPO1").select("bedrock")
        tierra = srtm.unmask(0).max(0)

        def bajar_zona(img, nombre, dims=1400):
            for intento in (1, 2):
                try:
                    url = img.getThumbURL({"region": zona, "dimensions": dims, "format": "png", "crs": "EPSG:3857"})
                    resp = requests.get(url, timeout=300)
                    if not resp.ok:
                        raise RuntimeError(f"Earth Engine {resp.status_code}: {resp.text[:300]}")
                    Image.open(io.BytesIO(resp.content)).save(out / nombre)
                    print(f"  {nombre}")
                    return
                except Exception as ex:
                    print(f"::warning title={nombre} (intento {intento})::{type(ex).__name__}: {str(ex)[:200]}")
        bajar_zona(tierra.visualize(min=0, max=3500), "relieve_altura.png")
        bajar_zona(etopo.visualize(min=-4500, max=0), "relieve_mar.png")
        bajar_zona(ee.Terrain.hillshade(srtm.unmask(0), 315, 35).visualize(min=0, max=255), "relieve_sombra.png")
        bajar_zona(srtm.unmask(-1).gt(0).Or(etopo.gt(0)).visualize(min=0, max=1), "relieve_tierra.png")
        pais = ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017").filter(ee.Filter.eq("country_na", "Colombia"))
        deptos = ee.FeatureCollection("FAO/GAUL/2015/level1").filter(ee.Filter.eq("ADM0_NAME", "Colombia"))
        bajar_zona(ee.Image().byte().paint(pais, 1, 3).selfMask().visualize(palette=["ffffff"]), "relieve_pais.png")
        bajar_zona(ee.Image().byte().paint(deptos, 1, 1).selfMask().visualize(palette=["ffffff"]), "relieve_deptos.png")
        import json as _json
        (out / "relieve.json").write_text(_json.dumps({"bbox": [o, s_, e, n_], "crs": "EPSG:3857"}))
    municipios = municipios or ",".join(r.get("municipios", []))
    if municipios:
        # km² construidos (GHSL) dentro de cada municipio, y sus límites dibujados, para comparar ciudades
        import json as _json
        from .timelapse import ghsl_built_km2
        gaul = ee.FeatureCollection("FAO/GAUL/2015/level2").filter(ee.Filter.eq("ADM0_NAME", "Colombia"))
        series = {}
        for nombre in [m.strip() for m in municipios.split(",") if m.strip()]:
            fc = gaul.filter(ee.Filter.eq("ADM2_NAME", nombre))
            info = fc.aggregate_array("ADM1_NAME").getInfo()
            print(f"  municipio {nombre}: {info}")
            if not info:
                continue
            series[nombre] = {"departamento": info, "km2": ghsl_built_km2(fc.geometry())}
        (out / "municipios.json").write_text(_json.dumps(series, ensure_ascii=False, indent=1))
        lim = gaul.filterBounds(geom)
        bajar(ee.Image().byte().paint(lim, 1, 3).selfMask().visualize(palette=["ffffff"]), "limites.png")
    if r.get("metrica") == "agua":
        # ríos y ciénagas que tienen agua casi siempre (JRC Global Surface Water), en cian, para marcarlos
        gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence")
        bajar(gsw.gt(40).selfMask().clip(geom).visualize(palette=["39d0ff"]), "agua.png")
    col = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S").select("built_surface")
    for anio in range(1975, 2021, 5):
        img = col.filterDate(f"{anio}-01-01", f"{anio + 1}-01-01").first()
        built = img.gt(1500).selfMask().clip(geom)        # celdas de 100 m con más del 15 % construido
        bajar(built.visualize(palette=["ff8c32"], opacity=1), f"ghsl_{anio}.png")


def cmd_curiosidad(cfg, archivo, estilo=None):
    from . import curiosidad
    c = curiosidad.cargar(archivo)
    pieza = construir_curiosidad(cfg, c, estilo)
    print(f"  Curiosidad lista: {pieza['mp4']}")


def main():
    p = argparse.ArgumentParser(prog="caribesat")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("series")
    s.add_argument("--region")
    v = sub.add_parser("video")
    v.add_argument("--region", required=True)
    v.add_argument("--upload", action="store_true")
    rr = sub.add_parser("reels")
    rr.add_argument("--regiones", required=True, help="ids separados por coma")
    w = sub.add_parser("semanal")
    w.add_argument("--upload", action="store_true")
    t = sub.add_parser("turno")
    t.add_argument("--fecha", help="AAAA-MM-DD (por defecto, hoy en Colombia)")
    t.add_argument("--tipo", choices=["lugar", "curiosidad", "adivina", "clima_mes", "catalogo"])
    t.add_argument("--publicar", action="store_true")
    cu = sub.add_parser("curiosidad")
    cu.add_argument("--archivo", required=True)
    cu.add_argument("--estilo", choices=["plano", "vector", "clasico"])
    ad = sub.add_parser("adivina")
    ad.add_argument("--region", required=True)
    sub.add_parser("clima-mes")
    cd = sub.add_parser("cuadros", help="imágenes reales de una región para una curiosidad")
    cd.add_argument("--region", required=True)
    cd.add_argument("--anios", default="1990,1995,2000,2005,2010,2015,2020,2024")
    cd.add_argument("--relieve", default="-77.6,7.6,-70.9,12.7",
                    help="oeste,sur,este,norte de la zona del mapa 3D del inicio; vacío para no bajarlo")
    cd.add_argument("--municipios", default="", help="municipios (GAUL) para medir km² construidos, separados por coma")
    args = p.parse_args()

    cfg = load_config()
    try:
        _run(args, cfg)
    except SystemExit:
        raise
    except Exception as e:
        import traceback
        donde = traceback.extract_tb(e.__traceback__)[-1]
        print(f"::error title=Fallo en {args.cmd}::{type(e).__name__} en {donde.filename.split('/')[-1]}:{donde.lineno}: {str(e)[:400]}")
        raise


def _run(args, cfg):
    if args.cmd == "curiosidad":       # no necesita Earth Engine
        cmd_curiosidad(cfg, args.archivo, args.estilo)
        return
    init_ee()
    if args.cmd == "turno":
        cmd_turno(cfg, args.fecha, args.tipo, args.publicar)
    elif args.cmd == "adivina":
        print(construir_adivina(cfg, get_region(cfg, args.region))["mp4"])
    elif args.cmd == "clima-mes":
        print((construir_clima_mes(cfg) or {}).get("mp4", "Sin datos de lluvia suficientes"))
    elif args.cmd == "series":
        cmd_series(cfg, args.region)
    elif args.cmd == "cuadros":
        cmd_cuadros(cfg, args.region, args.anios, relieve=args.relieve, municipios=args.municipios)
    elif args.cmd == "video":
        cmd_video(cfg, args.region, args.upload)
    elif args.cmd == "reels":
        cmd_reels(cfg, args.regiones)
    else:
        cmd_semanal(cfg, args.upload)


if __name__ == "__main__":
    main()
