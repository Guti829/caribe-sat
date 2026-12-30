"""Estilo "plano": reels con dibujos técnicos que se trazan solos y luego se colorean.

Cada escena tiene un titular arriba (blanco, con la palabra clave en ámbar), un dibujo en el
centro que primero aparece como plano azul brillante, trazo a trazo, y después se rellena con
colores planos; subtítulos cortos (2 o 3 palabras) que saltan palabra por palabra y una onda de
la voz abajo. El audio lleva música original con ritmo, un "whoosh" en cada cambio de escena y
un clic suave cuando sube un número.

Todo es original de CaribeSat: tipografía Nunito (licencia OFL), paleta azul noche y ámbar.
"""
import math
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import voz as V
from .video import CUENTA, H, W

FPS = 30
FUENTES = Path(__file__).resolve().parent / "fuentes"

NOCHE = (7, 16, 36)
NOCHE2 = (14, 32, 66)
REJILLA = (24, 48, 86)
CIAN = (110, 205, 255)
AMBAR = (246, 186, 66)
BLANCO = (242, 246, 252)
TENUE = (150, 168, 196)
MAR = (28, 104, 156)
MAR2 = (44, 140, 190)
TIERRA = (64, 150, 98)
ARENA = (226, 196, 128)
NUBE = (230, 238, 248)
ROJO = (232, 92, 72)


def fuente(size: int, peso: str = "Black") -> ImageFont.FreeTypeFont:
    for p in [FUENTES / f"Nunito-{peso}.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")]:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


F_TIT = fuente(78)
F_SUB = fuente(70)
F_MARCA = fuente(30, "SemiBold")
F_GRANDE = fuente(230)
F_MED = fuente(56)
F_TXT = fuente(50, "SemiBold")


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * x)


def salto(x):
    """Entrada con rebote corto (0 -> 1)."""
    x = min(max(x, 0.0), 1.0)
    return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


# ---------------------------------------------------------------- fondo
def _fondo_base() -> Image.Image:
    y = np.linspace(0, 1, H)[:, None, None]
    a, b = np.array(NOCHE2, float), np.array(NOCHE, float)
    img = (a * (1 - y) * 0.6 + b * (0.4 + 0.6 * y))
    img = np.broadcast_to(img, (H, W, 3)).copy()
    xx = (np.arange(W) - W / 2) / W
    yy = (np.arange(H) - H / 2) / H
    vig = 1 - 0.55 * (xx[None, :] ** 2 + yy[:, None] ** 2)
    img *= vig[:, :, None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=tuple(int(c * 0.55) for c in REJILLA), width=1)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=tuple(int(c * 0.55) for c in REJILLA), width=1)
    return im


def _brillo(r: int, color) -> Image.Image:
    s = 2 * r
    yy, xx = np.mgrid[0:s, 0:s]
    dd = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
    a = np.clip(1 - dd, 0, 1) ** 2.2
    arr = np.zeros((s, s, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = (a * 120).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


_BASE = None
_LUCES = None


def fondo(t: float) -> Image.Image:
    global _BASE, _LUCES
    if _BASE is None:
        _BASE = _fondo_base()
        _LUCES = [(_brillo(260, (60, 120, 255)), 0.2, 0.30, 0.07), (_brillo(300, (255, 140, 80)), 0.85, 0.78, 0.05),
                  (_brillo(200, (80, 200, 255)), 0.75, 0.20, 0.09)]
    im = _BASE.copy().convert("RGBA")
    for spr, fx, fy, vel in _LUCES:
        x = fx * W + 90 * math.sin(t * vel * 2 * math.pi) - spr.width / 2
        y = fy * H + 70 * math.cos(t * vel * 1.7 * math.pi) - spr.height / 2
        im.alpha_composite(spr, (int(x), int(y)))
    return im


# ---------------------------------------------------------------- dibujo técnico
@dataclass
class Dibujo:
    """Trazos (polilíneas) que se dibujan en orden y rellenos que aparecen después."""
    trazos: list = field(default_factory=list)          # [(puntos, ancho)]
    rellenos: list = field(default_factory=list)        # [(tipo, datos, color)] tipo: poly/elipse/rect
    textos: list = field(default_factory=list)          # [(x, y, texto, fuente, color, anchor)]

    def linea(self, pts, ancho=4):
        self.trazos.append(([(float(x), float(y)) for x, y in pts], ancho))
        return self

    def elipse(self, cx, cy, rx, ry, ancho=4, ini=0.0, fin=1.0, n=90, giro=0.0):
        pts = []
        for k in range(n + 1):
            a = 2 * math.pi * (ini + (fin - ini) * k / n)
            x, y = rx * math.cos(a), ry * math.sin(a)
            c, s = math.cos(giro), math.sin(giro)
            pts.append((cx + x * c - y * s, cy + x * s + y * c))
        return self.linea(pts, ancho)

    def rect(self, x0, y0, x1, y1, ancho=4):
        return self.linea([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], ancho)

    def relleno(self, tipo, datos, color):
        self.rellenos.append((tipo, datos, color))
        return self


def _largo(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def _recorte(pts, largo):
    """Primeros `largo` píxeles de la polilínea y la punta."""
    out, acum = [pts[0]], 0.0
    for i in range(len(pts) - 1):
        seg = math.dist(pts[i], pts[i + 1])
        if acum + seg >= largo:
            f = (largo - acum) / seg if seg else 0
            p = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)
            out.append(p)
            return out, p
        out.append(pts[i + 1])
        acum += seg
    return out, pts[-1]


def pintar(img: Image.Image, dib: Dibujo, p_traz: float, p_color: float, p_lineas_fin: float = 0.45):
    """p_traz: cuánto del plano está dibujado (0-1). p_color: cuánto color de relleno (0-1)."""
    if p_color > 0 and dib.rellenos:
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        a = int(255 * ease(p_color))
        for tipo, datos, color in dib.rellenos:
            c = tuple(color[:3]) + (int(a * (color[3] / 255 if len(color) > 3 else 1)),)
            if tipo == "poly":
                d.polygon(datos, fill=c)
            elif tipo == "elipse":
                d.ellipse(datos, fill=c)
            elif tipo == "rect":
                d.rounded_rectangle(datos[:4], radius=datos[4] if len(datos) > 4 else 0, fill=c)
        img.alpha_composite(capa)
    largos = [_largo(p) for p, _ in dib.trazos]
    total = sum(largos) or 1
    hasta = total * ease(p_traz)
    lineas = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lineas)
    alfa = int(255 * (1 - (1 - p_lineas_fin) * ease(p_color)))
    punta = None
    acum = 0.0
    for (pts, ancho), lg in zip(dib.trazos, largos):
        if acum >= hasta:
            break
        if acum + lg <= hasta:
            vis, tip = pts, None
        else:
            vis, tip = _recorte(pts, hasta - acum)
            punta = tip
        if len(vis) > 1:
            d.line(vis, fill=CIAN + (alfa,), width=ancho, joint="curve")
        acum += lg
    glow = lineas.filter(ImageFilter.GaussianBlur(9))
    img.alpha_composite(glow)
    img.alpha_composite(glow)
    img.alpha_composite(lineas)
    if punta and p_traz < 1:
        dd = ImageDraw.Draw(img)
        x, y = punta
        dd.ellipse([x - 9, y - 9, x + 9, y + 9], fill=BLANCO + (255,))
    if dib.textos and p_traz > 0.6:
        dd = ImageDraw.Draw(img)
        a = int(255 * ease((p_traz - 0.6) / 0.4))
        for x, y, txt, f, color, anchor in dib.textos:
            dd.text((x, y), txt, font=f, fill=tuple(color) + (a,), anchor=anchor)
    return img


# ---------------------------------------------------------------- piezas
def satelite(dib: Dibujo, cx, cy, s=1.0):
    """Satélite de líneas: cuerpo, dos paneles con rejilla y antena."""
    w, h = 46 * s, 60 * s
    dib.relleno("rect", [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 8], (210, 220, 235, 255))
    dib.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 4)
    for lado in (-1, 1):
        x0 = cx + lado * (w / 2 + 12 * s)
        x1 = cx + lado * (w / 2 + 112 * s)
        xa, xb = min(x0, x1), max(x0, x1)
        dib.relleno("rect", [xa, cy - 26 * s, xb, cy + 26 * s, 4], (40, 90, 170, 255))
        dib.linea([(cx + lado * w / 2, cy), (x0, cy)], 4)
        dib.rect(xa, cy - 26 * s, xb, cy + 26 * s, 3)
        for k in range(1, 4):
            x = xa + (xb - xa) * k / 4
            dib.linea([(x, cy - 26 * s), (x, cy + 26 * s)], 2)
    dib.linea([(cx, cy - h / 2), (cx, cy - h / 2 - 34 * s)], 3)
    dib.elipse(cx, cy - h / 2 - 40 * s, 8 * s, 8 * s, 3, n=24)
    return dib


def tierra(dib: Dibujo, cx, cy, r):
    dib.relleno("elipse", [cx - r, cy - r, cx + r, cy + r], MAR + (255,))
    # Américas estilizadas (Caribe al centro)
    am = [(-0.55, -0.85), (-0.2, -0.78), (0.05, -0.55), (-0.05, -0.38), (-0.18, -0.30), (-0.05, -0.12),
          (0.12, -0.10), (0.30, 0.02), (0.42, 0.18), (0.38, 0.42), (0.22, 0.62), (0.10, 0.85), (0.0, 0.95),
          (-0.04, 0.70), (-0.02, 0.45), (-0.12, 0.25), (-0.25, 0.05), (-0.38, -0.05), (-0.45, -0.30),
          (-0.62, -0.50)]
    pts = [(cx + x * r * 0.86, cy + y * r * 0.86) for x, y in am]
    dib.relleno("poly", pts, TIERRA + (255,))
    dib.elipse(cx, cy, r, r, 5)
    for k in (-0.5, 0, 0.5):
        dib.elipse(cx, cy + k * r, r * math.sqrt(1 - k * k), r * 0.16 * math.sqrt(1 - k * k), 2, n=60)
    for k in (0.35, 0.75):
        dib.elipse(cx, cy, r * k, r, 2, n=60)
    dib.linea(pts + [pts[0]], 3)
    # mancha del Caribe
    dib.textos.append((cx + 0.22 * r, cy - 0.20 * r, "Caribe", F_TXT, AMBAR, "mm"))
    return dib


# ---------------------------------------------------------------- texto
def _palabras_clave(texto: str, claves: set) -> list:
    out = []
    for i, p in enumerate(texto.split()):
        limpio = p.strip("¿?¡!.,:;").lower()
        out.append((p, any(ch.isdigit() for ch in p) or limpio in claves))
    return out


def titular(img: Image.Image, linea1: str, linea2: str, t: float, y=300):
    """Dos líneas: la primera en blanco, la segunda (la clave) en ámbar. Entran con un salto."""
    d = ImageDraw.Draw(img)
    for k, (txt, color) in enumerate([(linea1, BLANCO), (linea2, AMBAR)]):
        if not txt:
            continue
        p = salto((t - 0.12 * k) / 0.45)
        if p <= 0:
            continue
        a = int(255 * min(1, max(0, (t - 0.12 * k) / 0.25)))
        yy = y + k * 92 + (1 - p) * 40
        d.text((W / 2 + 3, yy + 5), txt, font=F_TIT, fill=(0, 0, 0, int(a * 0.5)), anchor="mm")
        d.text((W / 2, yy), txt, font=F_TIT, fill=color + (a,), anchor="mm")
    return img


RECUADRO = (36, 104, 230)


def subtitulo(img: Image.Image, narr: list, t: float, claves: set, y=1505, f_sub=None, c_clave=None,
              recuadro=RECUADRO):
    """Dos o tres palabras a la vez; la que suena entra con un salto. Números y claves en ámbar."""
    t0 = 0.0
    for fr in narr:
        if t < t0 + fr["dur"]:
            break
        t0 += fr["dur"]
    else:
        return img
    pal = fr["palabras"]
    if not pal:
        return img
    tl = t - t0
    if tl > pal[-1][2] + 0.2:
        return img
    idx = next((i for i, (_, a, b) in enumerate(pal) if tl < b), len(pal) - 1)
    grupo = 3 if all(len(p) < 9 for p, _, _ in pal) else 2
    ini = (idx // grupo) * grupo
    trozo = pal[ini:ini + grupo]
    F = f_sub or F_SUB
    d = ImageDraw.Draw(img)
    esp = d.textlength(" ", font=F)
    anchos = [d.textlength(p, font=F) for p, _, _ in trozo]
    esp = esp * 1.35
    x = (W - sum(anchos) - esp * (len(trozo) - 1)) / 2
    for i, ((p, a, b), an) in enumerate(zip(trozo, anchos)):
        j = ini + i
        if j > idx:
            break
        limpio = p.strip("¿?¡!.,:;").lower()
        clave = any(ch.isdigit() for ch in p) or limpio in claves
        s = salto((tl - a) / 0.18) if j == idx else 1
        yy = y + (1 - s) * 26
        if clave and recuadro:
            ab = d.textbbox((x, yy), p, font=F, anchor="lm")
            d.rounded_rectangle([ab[0] - 14, ab[1] - 10, ab[2] + 14, ab[3] + 12], radius=14, fill=recuadro + (255,))
            d.text((x, yy), p, font=F, fill=BLANCO + (255,), anchor="lm")
        else:
            color = (c_clave or AMBAR) if clave else BLANCO
            d.text((x + 4, yy + 6), p, font=F, fill=(0, 0, 0, 150), anchor="lm")
            d.text((x, yy), p, font=F, fill=color + (255,), anchor="lm")
        x += an + esp
    return img


def onda(img: Image.Image, voz_audio: np.ndarray, t_global: float, y=1690):
    """Barras ámbar que siguen el volumen de la voz."""
    d = ImageDraw.Draw(img)
    n, ancho, sep = 34, 9, 7
    x0 = (W - n * (ancho + sep)) / 2
    d.rounded_rectangle([x0 - 40, y - 62, W - x0 + 40, y + 62], radius=62, fill=(5, 12, 28, 170))
    i0 = int(t_global * V.SR)
    for k in range(n):
        a = i0 + (k - n // 2) * 300
        trozo = voz_audio[max(a, 0):max(a + 600, 0)]
        rms = float(np.sqrt(np.mean(trozo ** 2))) if len(trozo) else 0.0
        h = 6 + min(46, rms * 260) * (0.6 + 0.4 * math.sin(k * 1.3 + t_global * 7) ** 2)
        x = x0 + k * (ancho + sep)
        d.rounded_rectangle([x, y - h, x + ancho, y + h], radius=4, fill=AMBAR + (255,))
    return img


def marca(img: Image.Image, seccion: str):
    d = ImageDraw.Draw(img)
    d.text((60, 92), "CARIBESAT", font=F_MARCA, fill=AMBAR + (255,))
    w = d.textlength("CARIBESAT ", font=F_MARCA)
    d.text((60 + w, 92), "· " + seccion.upper(), font=F_MARCA, fill=TENUE + (255,))
    d.text((W - 60, 1850), CUENTA, font=F_MARCA, fill=TENUE + (255,), anchor="ra")
    return img


# ---------------------------------------------------------------- escenas
@dataclass
class EscenaPlano:
    frases: list
    dibujo: Callable[[float, float], Dibujo] | None      # (t, dur) -> Dibujo (puede animarse)
    linea1: str = ""
    linea2: str = ""
    extra: Callable | None = None                         # (img, t, dur) -> img, encima del dibujo
    min_dur: float = 2.0
    trazo: float = 0.42                                   # fracción de la escena para dibujar el plano
    color_ini: float = 0.45                               # cuándo empieza el color
    claves: set = field(default_factory=set)
    narr: list = field(default_factory=list)
    dur: float = 0.0


def cuadro(e: EscenaPlano, t: float, seccion: str, t_global: float = 0.0) -> Image.Image:
    img = fondo(t_global)
    if e.dibujo:
        dib = e.dibujo(t, e.dur)
        p_traz = min(1, t / max(0.8, e.dur * e.trazo))
        p_col = (t - e.dur * e.color_ini) / 0.8 if e.dur * e.color_ini < t else 0
        pintar(img, dib, p_traz, min(1, p_col))
    if e.extra:
        img = e.extra(img, t, e.dur)
    titular(img, e.linea1, e.linea2, t)
    marca(img, seccion)
    return img


# ---------------------------------------------------------------- audio
def ritmo(segundos: float, sr=V.SR) -> np.ndarray:
    """Música original con pulso (≈104 bpm): bombo suave, charles, bajo y acordes."""
    n = int(segundos * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    bpm = 104
    beat = 60 / bpm
    acordes = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [261.63, 329.63, 392.0], [196.0, 246.94, 293.66]]
    bajos = [110.0, 87.31, 130.81, 98.0]
    compas = beat * 4
    for k in range(int(segundos / beat) + 1):
        a = int(k * beat * sr)
        if a >= n:
            break
        # bombo en 1 y 3
        if k % 2 == 0:
            m = min(n - a, int(0.35 * sr))
            tt = np.arange(m) / sr
            f = 55 + 70 * np.exp(-tt * 30)
            out[a:a + m] += np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 9) * 0.55
        # charles en cada corchea
        for half in (0, 0.5):
            b = int((k + half) * beat * sr)
            m = min(n - b, int(0.05 * sr))
            if m > 0:
                ruido = np.random.default_rng(k * 2 + int(half * 2)).standard_normal(m)
                ruido = np.diff(ruido, prepend=0)
                out[b:b + m] += ruido * np.exp(-np.arange(m) / sr * 80) * (0.05 if half else 0.035)
    for c in range(int(segundos / compas) + 1):
        a = int(c * compas * sr)
        b = min(n, int((c + 1) * compas * sr))
        if a >= n:
            break
        tt = t[a:b] - c * compas
        env = np.minimum(1, tt / 0.3) * np.exp(-tt * 0.5)
        for f in acordes[c % 4]:
            out[a:b] += env * np.sin(2 * np.pi * f * tt) * 0.06
        for q in range(4):
            qa = a + int(q * beat * sr)
            qb = min(n, qa + int(beat * 0.9 * sr))
            if qa >= n:
                break
            tq = np.arange(qb - qa) / sr
            out[qa:qb] += np.sin(2 * np.pi * bajos[c % 4] * tq) * np.exp(-tq * 3) * 0.22
    fade = int(1.0 * sr)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    return (out / (np.abs(out).max() or 1) * 0.5).astype(np.float32)


def whoosh(sr=V.SR) -> np.ndarray:
    m = int(0.5 * sr)
    rng = np.random.default_rng(7)
    r = rng.standard_normal(m)
    tt = np.arange(m) / sr
    env = np.sin(np.pi * tt / 0.5) ** 2
    # filtro paso bajo que abre y cierra
    out = np.zeros(m)
    y = 0.0
    for i in range(m):
        a = 0.02 + 0.25 * env[i]
        y += a * (r[i] - y)
        out[i] = y
    return (out * env * 0.9).astype(np.float32)


def clic(sr=V.SR) -> np.ndarray:
    m = int(0.06 * sr)
    tt = np.arange(m) / sr
    return (np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 90) * 0.35).astype(np.float32)


# ---------------------------------------------------------------- render
def render(escenas: list[EscenaPlano], out_path: Path, ncfg: dict, voz=None, seccion="curiosidades",
           volumen_musica=0.22, clics: list[float] | None = None, cuadro_fn=None, sub_fn=None,
           con_onda=True) -> Path:
    caracteres = sum(len(f.strip()) for e in escenas for f in e.frases)
    print(f"  Guion: {caracteres} caracteres")
    voz = voz or V.motor(ncfg, caracteres)
    try:
        for e in escenas:
            e.narr = V.narrar(e.frases, voz, ncfg) if e.frases else []
    except Exception as err:
        if V.usado != "elevenlabs":
            raise
        print(f"::warning title=ElevenLabs falló::{str(err)[:300]} Se narra el reel completo con Piper.")
        voz = V.MOTORES["piper"](ncfg)
        V.usado = "piper"
        for e in escenas:
            e.narr = V.narrar(e.frases, voz, ncfg) if e.frases else []
    for e in escenas:
        e.dur = max(e.min_dur, sum(f["dur"] for f in e.narr) + 0.35)
    total = sum(e.dur for e in escenas)

    pistas, inicios, acum = [], [], 0.0
    for e in escenas:
        n = int(round(e.dur * FPS)) / FPS
        inicios.append(acum)
        a = np.concatenate([f["audio"] for f in e.narr]) if e.narr else np.zeros(0, np.float32)
        a = np.concatenate([np.zeros(int(0.15 * V.SR), np.float32), a])
        pistas.append(np.pad(a, (0, max(0, int(n * V.SR) - len(a))))[:int(n * V.SR)])
        acum += n
    vozp = np.concatenate(pistas)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        mudo = tmp / "mudo.mp4"
        proc = subprocess.Popen([V._ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                 "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0", "-c:v", "libx264",
                                 "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", str(mudo)],
                                stdin=subprocess.PIPE)
        previo = None
        for e, t_ini in zip(escenas, inicios):
            n = max(1, int(round(e.dur * FPS)))
            for k in range(n):
                t = k / FPS
                img = (cuadro_fn or cuadro)(e, t, seccion, t_ini + t)
                if e.narr:
                    img = (sub_fn or subtitulo)(img, e.narr, max(0, t - 0.15), e.claves)
                if con_onda:
                    img = onda(img, vozp, t_ini + t)
                if previo is not None and k < 8:          # paso rápido con desplazamiento
                    a = ease((k + 1) / 9)
                    img = Image.blend(previo, img, a)
                proc.stdin.write(img.convert("RGB").tobytes())
                if k == n - 1:
                    previo = img
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg no pudo crear el video")

        mus = ritmo(total + 0.5)[:len(vozp)]
        mus = np.pad(mus, (0, len(vozp) - len(mus)))
        # la música baja cuando hay voz
        env = np.convolve(np.abs(vozp), np.ones(4410) / 4410, mode="same")
        duck = 1 - 0.55 * np.clip(env * 12, 0, 1)
        mezcla = vozp * 0.95 + mus * duck * volumen_musica / 0.5
        w = whoosh()
        for t_ini in inicios[1:]:
            a = max(0, int((t_ini - 0.25) * V.SR))
            b = min(len(mezcla), a + len(w))
            mezcla[a:b] += w[:b - a] * 0.35
        c = clic()
        for tc in clics or []:
            a = int(tc * V.SR)
            b = min(len(mezcla), a + len(c))
            if a < len(mezcla):
                mezcla[a:b] += c[:b - a]
        pico = np.abs(mezcla).max() or 1
        if pico > 0.98:
            mezcla = mezcla / pico * 0.98
        wav = tmp / "audio.wav"
        V.escribir_wav(wav, mezcla.astype(np.float32))
        subprocess.run([V._ffmpeg(), "-y", "-loglevel", "error", "-i", str(mudo), "-i", str(wav),
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
                        str(out_path)], check=True)
    print(f"  Reel: {out_path} ({total:.0f} s)")
    return out_path
