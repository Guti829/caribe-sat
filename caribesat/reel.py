"""Reels narrados de las regiones del Caribe: \"Así cambió\" y \"¿Adivinas dónde es?\"."""
import math
from pathlib import Path

from PIL import Image, ImageDraw

from . import guion as G
from .animado import Escena, contador, ease, fondo, marca, portada, render, texto_centrado
from .video import (ACCENT, BG, INK, LINE, MUTED, SOURCES, UNITS, W, H, _font, _sparkline, _tile, _zoom,
                    escena_anio, escena_cierre, escena_gancho)

# Ventana del mapa base del Caribe colombiano: [lon_min, lat_min, lon_max, lat_max]
CARIBE = [-82.2, 7.4, -70.8, 13.4]
F_BIG, F_MED, F_SMALL = _font(84, True), _font(48, True), _font(34)


# ---------------------------------------------------------------- mapa base
def mapa_caribe(path: Path, ancho: int = 1400) -> Path:
    """Mosaico MODIS en color natural del Caribe colombiano (se genera una vez y se reutiliza)."""
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        import ee
        import requests
        from .ee_init import bbox_geom
        geom = bbox_geom(CARIBE)
        # temporada seca (pocas nubes) y pocas imágenes, para que Earth Engine responda rápido
        img = (ee.ImageCollection("MODIS/061/MCD43A4").filterDate("2024-01-01", "2024-03-01")
               .select(["Nadir_Reflectance_Band1", "Nadir_Reflectance_Band4", "Nadir_Reflectance_Band3"])
               .median())
        url = img.visualize(min=0, max=3000, gamma=1.3).getThumbURL(
            {"region": geom, "dimensions": ancho, "format": "png"})
        r = requests.get(url, timeout=300)
        if not r.ok:
            raise RuntimeError(f"Earth Engine {r.status_code}: {r.text[:300]}")
        path.write_bytes(r.content)
    except Exception as e:  # sin Earth Engine: un mapa sencillo con cuadrícula
        print(f"::warning title=Mapa base::No se pudo generar con Earth Engine ({type(e).__name__}: "
              f"{str(e)[:300]}); uso uno simple")
        alto = int(ancho * (CARIBE[3] - CARIBE[1]) / (CARIBE[2] - CARIBE[0]))
        im = Image.new("RGB", (ancho, alto), (18, 52, 66))
        d = ImageDraw.Draw(im)
        for lon in range(-82, -70):
            x = (lon - CARIBE[0]) / (CARIBE[2] - CARIBE[0]) * ancho
            d.line([(x, 0), (x, alto)], fill=(30, 70, 84), width=1)
        for lat in range(8, 14):
            y = (CARIBE[3] - lat) / (CARIBE[3] - CARIBE[1]) * alto
            d.line([(0, y), (ancho, y)], fill=(30, 70, 84), width=1)
        im.save(path)
    return path


def _a_pixel(lon, lat, im):
    x = (lon - CARIBE[0]) / (CARIBE[2] - CARIBE[0]) * im.width
    y = (CARIBE[3] - lat) / (CARIBE[3] - CARIBE[1]) * im.height
    return x, y


def escena_ubicacion(region, mapa: Image.Image):
    """El mapa del Caribe se acerca hasta la región, con un punto que late."""
    b = region["bbox"]
    cx, cy = _a_pixel((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, mapa)
    x0, y0 = _a_pixel(b[0], b[3], mapa)
    x1, y1 = _a_pixel(b[2], b[1], mapa)
    lado_fin = max(x1 - x0, y1 - y0) * 4 + 60
    lado_ini = min(mapa.width, mapa.height)
    depto = G.DEPTO.get(region["id"], "Caribe colombiano")

    def dibujar(t, dur):
        p = ease(t / max(dur * 0.8, 0.1))
        lado = lado_ini * (lado_fin / lado_ini) ** p
        ccx = mapa.width / 2 + (cx - mapa.width / 2) * p
        ccy = mapa.height / 2 + (cy - mapa.height / 2) * p
        caja = (ccx - lado / 2, ccy - lado / 2, ccx + lado / 2, ccy + lado / 2)
        recorte = mapa.crop(tuple(int(v) for v in caja)).resize((W, W), Image.BILINEAR)
        im = fondo()
        im.paste(recorte, (0, 380))
        d = ImageDraw.Draw(im)
        esc = W / lado
        px, py = (cx - caja[0]) * esc, (cy - caja[1]) * esc + 380
        r = 16 + 10 * (0.5 + 0.5 * math.sin(t * 6))
        d.ellipse([px - r - 14, py - r - 14, px + r + 14, py + r + 14], outline=ACCENT, width=5)
        d.ellipse([px - 14, py - 14, px + 14, py + 14], fill=ACCENT)
        if p > 0.6:
            d.rectangle([(x0 - caja[0]) * esc, (y0 - caja[1]) * esc + 380,
                         (x1 - caja[0]) * esc, (y1 - caja[1]) * esc + 380], outline=INK, width=3)
        texto_centrado(d, 200, G.lugar(region), F_BIG)
        d.text((W / 2, 300), depto, font=F_SMALL, fill=MUTED, anchor="mm")
        marca(d, "Mapa: MODIS · NASA")
        return im
    return dibujar


def escena_historia(region, frames, tiles):
    n = len(frames)

    def dibujar(t, dur):
        prog = min(t / max(dur * 0.92, 0.1), 0.9999)
        i = min(int(prog * n), n - 1)
        return escena_anio(region, frames, i, tiles[i], 1.0 + 0.10 * prog, prog)
    return dibujar


def escena_cifra(region, frames):
    a, b = frames[0], frames[-1]
    delta = b["valor"] - a["valor"]
    pct = delta / a["valor"] * 100 if a["valor"] else 0
    unidad = UNITS[region["metrica"]]
    dec = 3 if region["metrica"] == "ndvi" else 1

    if region["metrica"] == "agua" and G.variable(frames):
        validos = [f for f in frames if f["valor"] is not None]
        lo = min(validos, key=lambda f: f["valor"])
        hi = max(validos, key=lambda f: f["valor"])

        def rango(t, dur):
            im = fondo()
            d = ImageDraw.Draw(im)
            texto_centrado(d, 260, f"{G.lugar(region)}: el agua sube y baja", F_MED)
            p = min(t / 1.6, 1)
            d.text((W / 2, 520), f"{contador(hi['valor'], p, 0)} km²", font=_font(150, True), fill=ACCENT,
                   anchor="mm")
            d.text((W / 2, 640), f"el año con más agua ({hi['anio']})", font=F_SMALL, fill=INK, anchor="mm")
            d.text((W / 2, 800), f"{contador(lo['valor'], p, 0)} km²", font=_font(110, True), fill=LINE, anchor="mm")
            d.text((W / 2, 900), f"el año con menos ({lo['anio']})", font=F_SMALL, fill=INK, anchor="mm")
            upto = int(ease(p) * (len(frames) - 1))
            _sparkline(d, [f["valor"] for f in frames], upto, (80, 1000, W - 80, 1300), width=8)
            d.text((80, 1320), str(a["anio"]), font=F_SMALL, fill=MUTED)
            d.text((W - 80, 1320), str(b["anio"]), font=F_SMALL, fill=MUTED, anchor="ra")
            marca(d, f"Datos: {SOURCES[region['sensor']]}")
            return im
        return rango

    def dibujar(t, dur):
        im = fondo()
        d = ImageDraw.Draw(im)
        texto_centrado(d, 260, f"{G.lugar(region)}: {a['anio']} → {b['anio']}", F_MED)
        p = min(t / 1.6, 1)
        signo = "+" if delta >= 0 else "−"
        d.text((W / 2, 620), f"{signo}{contador(abs(delta), p, dec)}", font=_font(190, True), fill=ACCENT, anchor="mm")
        d.text((W / 2, 780), unidad, font=F_SMALL, fill=INK, anchor="mm")
        d.text((W / 2, 860), f"({'+' if pct >= 0 else '−'}{contador(abs(pct), p, 0)} %)", font=F_MED, fill=MUTED,
               anchor="mm")
        upto = int(ease(p) * (len(frames) - 1))
        _sparkline(d, [f["valor"] for f in frames], upto, (80, 1000, W - 80, 1300), width=8)
        d.text((80, 1320), str(a["anio"]), font=F_SMALL, fill=MUTED)
        d.text((W - 80, 1320), str(b["anio"]), font=F_SMALL, fill=MUTED, anchor="ra")
        fuente = SOURCES[region["sensor"]] + (" · GHSL (JRC)" if region["metrica"] == "urbano" else "")
        marca(d, f"Datos: {fuente}")
        return im
    return dibujar


def _estatica(img):
    return lambda t, dur: img


def asi_cambio(region, frames, out_dir: Path, ncfg: dict, siguiente: str | None = None, voz=None) -> dict:
    """Reel narrado \"Así cambió\". Devuelve {mp4, jpg, guion}."""
    g = G.region(region, frames, siguiente)
    tiles = [_tile(f["png"]) for f in frames]
    mapa = Image.open(mapa_caribe(out_dir.parent / "_mapa_caribe.png")).convert("RGB")
    gancho_img = escena_gancho(region, frames, tiles[0], tiles[-1])
    escenas = [
        Escena(_estatica(gancho_img), [g["gancho"]], min_dur=2.5, sub_y=1600),
        Escena(escena_ubicacion(region, mapa), [g["ubicacion"]], min_dur=3.5, sub_y=1650),
        Escena(escena_historia(region, frames, tiles), g["historia"], min_dur=max(6.0, 0.45 * len(frames)),
               sub_y=1180),
        Escena(escena_cifra(region, frames), [g["cifra"]], min_dur=4.0, sub_y=1580),
        Escena(_estatica(escena_cierre(region, frames)), [g["cierre"]], min_dur=4.0, sub_y=1300),
    ]
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = render(escenas, out_dir / f"{region['id']}_narrado.mp4", ncfg, voz=voz)
    jpg = portada(gancho_img, out_dir / f"{region['id']}_portada.jpg")
    return {"mp4": mp4, "jpg": jpg, "guion": g}


def adivina(region, frames, out_dir: Path, ncfg: dict, voz=None) -> dict:
    """Reel corto \"¿Adivinas dónde es?\": la imagen sin nombre, tres pistas y la revelación."""
    g = G.adivina(region)
    tile = _tile(frames[-1]["png"])

    def misterio(t, dur):
        im = fondo()
        im.paste(_zoom(tile, 1.0 + 0.12 * t / max(dur, 1)).resize((W, W)), (0, 420))
        d = ImageDraw.Draw(im)
        texto_centrado(d, 230, "¿Adivinas dónde es?", F_BIG)
        d.text((W / 2, 340), f"Imagen de satélite, {frames[-1]['anio']}", font=F_SMALL, fill=MUTED, anchor="mm")
        marca(d, f"Datos: {SOURCES[region['sensor']]}")
        return im

    def revela(t, dur):
        im = misterio(dur, dur)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([60, 1000, W - 60, 1200], radius=28, fill=BG)
        texto_centrado(d, 1100, region["nombre"], F_MED, fill=ACCENT)
        return im

    escenas = [Escena(misterio, [g["gancho"]] + g["pistas"], min_dur=8, sub_y=1600),
               Escena(revela, [g["revelacion"]], min_dur=3.5, sub_y=1600)]
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = render(escenas, out_dir / f"{region['id']}_adivina.mp4", ncfg, voz=voz)
    jpg = portada(misterio(0, 1), out_dir / f"{region['id']}_adivina.jpg")
    return {"mp4": mp4, "jpg": jpg, "guion": g}


def texto_adivina(region, frames) -> str:
    sitio = G.lugar(region)
    tags = [f"#{sitio.replace(' ', '')}", "#AdivinaElLugar", "#ImágenesSatelitales", "#CaribeColombiano"]
    return (f"¿Lo adivinaste antes de la tercera pista? Era {region['nombre']}, visto desde satélite en "
            f"{frames[-1]['anio']}. Escribe en cuál pista lo supiste.\n\nMapa en el enlace del perfil.\n"
            f"Datos: {SOURCES[region['sensor']]}, procesados en Google Earth Engine.\n\n" + " ".join(tags))


# ---------------------------------------------------------------- El Caribe este mes
def _ultimos(serie, n):
    s = [x for x in (serie or []) if x.get("valor") is not None and x.get("anomalia") is not None]
    return s[-n:]


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


def _mes(fecha: str) -> str:
    a, m = fecha.split("-")
    return f"{MESES[int(m) - 1]} de {a}"


def datos_clima_mes(cfg, data_dir: Path) -> dict | None:
    """Elige la ciudad con la lluvia más fuera de lo normal en el último mes con datos,
    y el punto de la costa con el mar más caliente frente a lo normal."""
    import json
    lluvia, mar = None, None
    for r in cfg["regiones"]:
        p = data_dir / f"{r['id']}.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        ll = _ultimos(d.get("lluvia"), 4)
        if len(ll) == 4 and r.get("grupo") == "Capitales":
            normal = ll[-1]["valor"] - ll[-1]["anomalia"]
            peso = abs(ll[-1]["anomalia"]) / max(normal, 1)
            if not lluvia or peso > lluvia["peso"]:
                lluvia = {"region": r, "meses": ll, "peso": peso}
        sst = _ultimos(d.get("sst"), 1)
        if sst and (not mar or sst[0]["anomalia"] > mar["dato"]["anomalia"]):
            mar = {"region": r, "dato": sst[0]}
    if not lluvia:
        return None
    return {"lluvia": lluvia, "mar": mar}


def caribe_este_mes(cfg, data_dir: Path, out_dir: Path, ncfg: dict, voz=None) -> dict | None:
    from .guion import lugar, num
    dat = datos_clima_mes(cfg, data_dir)
    if not dat:
        return None
    r, meses = dat["lluvia"]["region"], dat["lluvia"]["meses"]
    ult = meses[-1]
    normal = ult["valor"] - ult["anomalia"]
    ciudad = lugar(r)
    menos = ult["anomalia"] < 0
    frac = ult["valor"] / normal if normal else 1
    if menos and frac < 0.5:
        gancho = f"En {ciudad} llovió menos de la mitad de lo normal en {_mes(ult['fecha']).split(' de ')[0]}."
    elif menos:
        gancho = f"En {ciudad} llovió menos de lo normal en {_mes(ult['fecha']).split(' de ')[0]}."
    else:
        gancho = f"En {ciudad} llovió más de lo normal en {_mes(ult['fecha']).split(' de ')[0]}."
    lluvia_txt = (f"Cayeron unos {num(ult['valor'], 0)} milímetros, cuando lo normal ronda los {num(normal, 0)}.")
    frases_mar = []
    if dat["mar"]:
        m = dat["mar"]["dato"]
        frases_mar = [f"Y frente a {lugar(dat['mar']['region'])}, el mar estuvo a {num(m['valor'], 1)} grados en "
                      f"{_mes(m['fecha']).split(' de ')[0]}: {num(abs(m['anomalia']), 1)} "
                      f"{'por encima' if m['anomalia'] >= 0 else 'por debajo'} de lo normal."]

    def barras(t, dur):
        im = fondo()
        d = ImageDraw.Draw(im)
        texto_centrado(d, 170, "El Caribe este mes", F_BIG)
        d.text((W / 2, 280), f"Lluvia en {ciudad} frente a lo normal (1991-2020)", font=F_SMALL, fill=MUTED,
               anchor="mm")
        p = ease(min(t / 1.8, 1))
        mx = max(max(x["valor"], x["valor"] - x["anomalia"]) for x in meses) or 1
        base, alto = 1250, 760
        ancho = (W - 160) / len(meses)
        for i, x in enumerate(meses):
            nrm = x["valor"] - x["anomalia"]
            xl = 80 + i * ancho + 20
            xr = xl + ancho - 40
            hv = alto * x["valor"] / mx * p
            d.rectangle([xl, base - hv, xr, base], fill=LINE)
            yn = base - alto * nrm / mx
            d.line([(xl - 10, yn), (xr + 10, yn)], fill=ACCENT, width=6)
            d.text(((xl + xr) / 2, base + 40), MESES[int(x["fecha"][5:]) - 1][:3], font=F_SMALL, fill=INK,
                   anchor="mm")
            d.text(((xl + xr) / 2, base - hv - 30), num(x["valor"] * p, 0), font=F_SMALL, fill=INK, anchor="mm")
        d.line([(80, 1340), (130, 1340)], fill=ACCENT, width=6)
        d.text((145, 1340), "lo normal", font=F_SMALL, fill=MUTED, anchor="lm")
        marca(d, "Datos: CHIRPS (lluvia) · NOAA OISST (mar)")
        return im

    def termometro(t, dur):
        im = fondo()
        d = ImageDraw.Draw(im)
        if not dat["mar"]:
            return im
        m = dat["mar"]["dato"]
        texto_centrado(d, 200, f"Mar frente a {lugar(dat['mar']['region'])}", F_MED)
        p = min(t / 1.6, 1)
        d.text((W / 2, 640), f"{num(m['valor'] * ease(p), 1)} °C", font=_font(200, True), fill=ACCENT, anchor="mm")
        sig = "+" if m["anomalia"] >= 0 else "−"
        d.text((W / 2, 820), f"{sig}{num(abs(m['anomalia']), 2)} °C frente a lo normal", font=F_MED, fill=INK,
               anchor="mm")
        d.text((W / 2, 900), _mes(m["fecha"]), font=F_SMALL, fill=MUTED, anchor="mm")
        marca(d, "Datos: NOAA OISST v2.1")
        return im

    escenas = [Escena(barras, [gancho, lluvia_txt], min_dur=6, sub_y=1560)]
    if frases_mar:
        escenas.append(Escena(termometro, frases_mar, min_dur=4, sub_y=1300))
    escenas.append(Escena(_estatica(_cierre_pregunta("¿Cómo lo sentiste en tu casa?")),
                          ["¿Cómo lo sentiste en tu casa? Cuéntanos en los comentarios."], min_dur=3, sub_y=1300))
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = render(escenas, out_dir / "caribe_este_mes.mp4", ncfg, voz=voz)
    jpg = portada(barras(10, 10), out_dir / "caribe_este_mes.jpg")
    texto = (f"Lluvia en {ciudad} frente a lo normal de 1991 a 2020"
             + (f", y temperatura del mar frente a {lugar(dat['mar']['region'])}" if dat["mar"] else "")
             + ".\n\n¿Cómo lo sentiste en tu casa? Cuéntanos.\n\nMapa en el enlace del perfil.\n"
               "Datos: lluvia CHIRPS (UCSB) y temperatura del mar NOAA OISST, procesados en Google Earth Engine.\n\n"
             + f"#{ciudad.replace(' ', '')} #Clima #Lluvia #CambioClimático #CaribeColombiano")
    return {"mp4": mp4, "jpg": jpg, "texto": texto, "region": r["id"]}


def _cierre_pregunta(pregunta):
    im = fondo()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([60, 560, W - 60, 900], radius=28, outline=ACCENT, width=4)
    texto_centrado(d, 730, pregunta, F_MED)
    d.text((W / 2, 1080), "Síguenos en @caribe.sat", font=F_MED, fill=ACCENT, anchor="mm")
    marca(d)
    return im
