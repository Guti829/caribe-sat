"""Reels de curiosidades de ciencia y tecnología, armados desde un archivo YAML de la cola.

Cada archivo en curiosidades/ describe un reel (ver curiosidades/PLANTILLA.yaml). Solo se
publican los que tienen `aprobado: true`, es decir, los que Richard aprobó.

Tipos de escena (clave `visual.tipo`):
  titulo       texto grande que aparece palabra por palabra
  cifra        un número que cuenta desde cero, con unidad y etiqueta
  imagen       una foto (ruta del repositorio o URL) con acercamiento lento y su crédito
  lista        hasta 4 puntos que aparecen uno a uno
  comparacion  barras que crecen para comparar hasta 4 valores
"""
import io
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

from .animado import Escena, contador, ease, fondo, marca, portada, render, texto_centrado
from .config import ROOT
from .video import ACCENT, BG, INK, LINE, MUTED, W, _font, _wrap

DIR = ROOT / "curiosidades"
F_BIG, F_MED, F_TXT, F_SMALL = _font(96, True), _font(56, True), _font(44), _font(32)
SERIE = "Curiosidades CaribeSat"
OBLIGATORIOS = ["titulo", "descripcion", "escenas", "fuentes"]


def cargar(path: Path) -> dict:
    c = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    faltan = [k for k in OBLIGATORIOS if not c.get(k)]
    if faltan:
        raise ValueError(f"{path.name}: faltan {', '.join(faltan)}")
    if len(c.get("hashtags", [])) > 5:
        raise ValueError(f"{path.name}: Instagram admite máximo 5 hashtags")
    c["id"] = Path(path).stem
    return c


def cola(aprobadas: bool = True) -> list[dict]:
    out = []
    for p in sorted(DIR.glob("*.yaml")):
        if p.name.upper().startswith("PLANTILLA"):
            continue
        c = cargar(p)
        if c.get("aprobado") or not aprobadas:
            out.append(c)
    return out


# ---------------------------------------------------------------- escenas
def _cabecera(d, c):
    d.text((60, 70), SERIE.upper(), font=F_SMALL, fill=ACCENT)
    for i, ln in enumerate(_wrap(d, c["titulo"], F_MED, W - 120)[:2]):
        d.text((60, 120 + i * 66), ln, font=F_MED, fill=INK)


def _titulo(v, c):
    palabras = v["texto"].split()

    def dibujar(t, dur):
        im = fondo()
        d = ImageDraw.Draw(im)
        d.text((60, 70), SERIE.upper(), font=F_SMALL, fill=ACCENT)
        k = max(1, min(len(palabras), int(len(palabras) * t / max(dur * 0.6, 0.1)) + 1))
        texto_centrado(d, 820, " ".join(palabras[:k]), F_BIG)
        # órbita decorativa
        r = 300
        d.ellipse([W / 2 - r, 820 - r, W / 2 + r, 820 + r], outline=(30, 70, 84), width=3)
        import math
        a = t * 1.4
        d.ellipse([W / 2 + r * math.cos(a) - 14, 820 + r * math.sin(a) - 14,
                   W / 2 + r * math.cos(a) + 14, 820 + r * math.sin(a) + 14], fill=ACCENT)
        marca(d)
        return im
    return dibujar


def _cifra(v, c):
    valor = float(v["valor"])
    dec = int(v.get("decimales", 0 if valor == int(valor) else 1))

    def dibujar(t, dur):
        im = fondo()
        d = ImageDraw.Draw(im)
        _cabecera(d, c)
        p = min(t / 1.6, 1)
        d.text((W / 2, 760), contador(valor, p, dec), font=_font(230, True), fill=ACCENT, anchor="mm")
        d.text((W / 2, 930), v.get("unidad", ""), font=F_MED, fill=INK, anchor="mm")
        texto_centrado(d, 1060, v.get("etiqueta", ""), F_TXT, fill=MUTED)
        marca(d)
        return im
    return dibujar


def _cargar_imagen(v) -> Image.Image:
    if v.get("archivo"):
        return Image.open(ROOT / v["archivo"]).convert("RGB")
    import requests
    r = requests.get(v["url"], timeout=120, headers={"User-Agent": "caribesat-reels"})
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content)).convert("RGB")


def _imagen(v, c):
    foto = _cargar_imagen(v)
    lado = min(foto.size)
    foto = foto.crop(((foto.width - lado) // 2, (foto.height - lado) // 2,
                      (foto.width + lado) // 2, (foto.height + lado) // 2)).resize((W, W), Image.LANCZOS)

    def dibujar(t, dur):
        im = fondo()
        z = 1.0 + 0.15 * t / max(dur, 1)
        cl = W / z
        o = (W - cl) / 2
        im.paste(foto.crop((o, o, o + cl, o + cl)).resize((W, W), Image.BILINEAR), (0, 380))
        d = ImageDraw.Draw(im)
        _cabecera(d, c)
        if v.get("leyenda"):
            texto_centrado(d, 1500, v["leyenda"], F_TXT)
        marca(d, f"Imagen: {v.get('credito', '')}")
        return im
    return dibujar


def _lista(v, c):
    items = v["items"][:4]

    def dibujar(t, dur):
        im = fondo()
        d = ImageDraw.Draw(im)
        _cabecera(d, c)
        visibles = min(len(items), int(len(items) * t / max(dur * 0.75, 0.1)) + 1)
        y = 480
        for i, it in enumerate(items[:visibles]):
            d.ellipse([70, y + 14, 106, y + 50], fill=ACCENT)
            d.text((88, y + 32), str(i + 1), font=_font(26, True), fill=BG, anchor="mm")
            for j, ln in enumerate(_wrap(d, it, F_TXT, W - 220)):
                d.text((140, y + j * 56), ln, font=F_TXT, fill=INK)
            y += 56 * len(_wrap(d, it, F_TXT, W - 220)) + 60
        marca(d)
        return im
    return dibujar


def _comparacion(v, c):
    items = v["items"][:4]
    mx = max(float(i["valor"]) for i in items) or 1

    def dibujar(t, dur):
        im = fondo()
        d = ImageDraw.Draw(im)
        _cabecera(d, c)
        p = ease(min(t / 1.8, 1))
        y = 520
        for it in items:
            val = float(it["valor"])
            largo = (W - 200) * val / mx * p
            d.text((80, y), it["etiqueta"], font=F_TXT, fill=INK)
            d.rounded_rectangle([80, y + 64, 80 + max(largo, 8), y + 124], radius=14, fill=LINE)
            dec = 0 if val == int(val) else 1
            d.text((100 + largo, y + 94), f"{contador(val, p, dec)} {v.get('unidad', '')}", font=F_TXT,
                   fill=ACCENT, anchor="lm")
            y += 220
        marca(d)
        return im
    return dibujar


TIPOS = {"titulo": _titulo, "cifra": _cifra, "imagen": _imagen, "lista": _lista, "comparacion": _comparacion}


def _cierre(c):
    def dibujar(t, dur):
        im = fondo()
        d = ImageDraw.Draw(im)
        _cabecera(d, c)
        d.rounded_rectangle([60, 640, W - 60, 960], radius=28, outline=ACCENT, width=4)
        texto_centrado(d, 800, c.get("pregunta", "¿Lo sabías?"), F_MED)
        d.text((W / 2, 1120), "Síguenos en @caribe.sat", font=F_MED, fill=ACCENT, anchor="mm")
        d.text((W / 2, 1200), "Ciencia y el Caribe, cada dos días", font=F_TXT, fill=MUTED, anchor="mm")
        marca(d)
        return im
    return dibujar


def construir(c: dict, out_dir: Path, ncfg: dict, voz=None) -> dict:
    escenas = []
    for e in c["escenas"]:
        v = e["visual"]
        if v["tipo"] not in TIPOS:
            raise ValueError(f"{c['id']}: tipo de escena desconocido '{v['tipo']}'")
        escenas.append(Escena(TIPOS[v["tipo"]](v, c), [e["voz"]], min_dur=float(e.get("min_dur", 2.5))))
    escenas.append(Escena(_cierre(c), [c.get("cierre_voz") or c.get("pregunta", "")], min_dur=3.5, sub_y=1500))
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = render(escenas, out_dir / f"{c['id']}.mp4", ncfg, voz=voz)
    jpg = portada(escenas[0].dibujar(10, 10), out_dir / f"{c['id']}.jpg")
    return {"mp4": mp4, "jpg": jpg}
