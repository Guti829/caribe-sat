"""Estilo "vector": ilustración plana con degradados suaves, cielo de noche con estrellas y,
abajo, el mar y la playa del Caribe en capas. Los objetos entran animados (despegan, orbitan,
giran). Titular centrado en Poppins con la palabra clave en ámbar o verde, etiqueta tipo
píldora y línea de fecha y lugar.

Reutiliza el motor de plano.py (narración, subtítulos, música y render).
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import plano as P
from .plano import EscenaPlano, W, H, ease, salto

FUENTES = P.FUENTES
AMBAR = (250, 190, 70)
VERDE = (92, 214, 140)
BLANCO = (245, 247, 252)
TENUE = (168, 178, 200)
ROJO = (232, 76, 64)


def fuente(size, peso="ExtraBold"):
    p = FUENTES / f"Poppins-{peso}.ttf"
    return ImageFont.truetype(str(p), size) if p.exists() else P.fuente(size)


F_TIT = fuente(70)
F_FECHA = fuente(64)
F_LUGAR = fuente(40, "SemiBold")
F_PILL = fuente(36)
F_SUB = fuente(62)
F_TXT = fuente(44, "SemiBold")
F_MARCA = fuente(28, "SemiBold")


# ---------------------------------------------------------------- fondo
_CIELO = None
_ESTRELLAS = None


def _cielo():
    y = np.linspace(0, 1, H)[:, None]
    top, mid, bot = np.array([6, 10, 28.]), np.array([14, 22, 56.]), np.array([40, 46, 92.])
    c = np.where(y < 0.6, top + (mid - top) * (y / 0.6), mid + (bot - mid) * ((y - 0.6) / 0.4))
    arr = np.broadcast_to(c[:, None, :], (H, W, 3)).astype(np.uint8)
    return Image.fromarray(arr)


def _capas_suelo(t):
    """Capas de mar y arena (identidad Caribe). Devuelve lista de (polígono, color)."""
    capas = []
    specs = [(1440, (16, 62, 96), 28, 0.0018, 0.25), (1500, (18, 88, 118), 24, 0.0024, -0.35),
             (1575, (24, 120, 140), 18, 0.003, 0.45), (1660, (222, 178, 112), 34, 0.0014, 0.0),
             (1760, (196, 146, 86), 40, 0.0011, 0.0)]
    for base, col, amp, k, vel in specs:
        pts = [(0, H)]
        for x in range(0, W + 30, 30):
            y = base + amp * math.sin(x * k * 2 * math.pi + t * vel * 2) + amp * 0.4 * math.sin(x * k * 5 + 1.3)
            pts.append((x, y))
        pts.append((W, H))
        capas.append((pts, col))
    return capas


# Tema del fondo: "noche" (cielo con estrellas y playa), "rio" (atardecer sobre un río con orillas verdes)
# o "fiesta" (noche con fuegos artificiales). Lo fija construir() con la clave `fondo` del guion.
TEMA = "noche"
_FONDOS = {}


def _degradado(paradas):
    y = np.linspace(0, 1, H)[:, None]
    c = np.zeros((H, 1, 3))
    for (y0, c0), (y1, c1) in zip(paradas, paradas[1:]):
        m = (y >= y0) & (y <= y1)
        f = (y - y0) / max(1e-6, y1 - y0)
        mix = np.array(c0, float) + (np.array(c1, float) - np.array(c0, float)) * f
        c = np.where(m[:, :, None], mix[:, None, :] if mix.ndim == 2 else mix, c)
    arr = np.broadcast_to(c.reshape(H, 1, 3), (H, W, 3)).astype(np.uint8)
    return Image.fromarray(arr)


def _fondo_rio(t):
    if "rio" not in _FONDOS:
        cielo = _degradado([(0, (28, 22, 64)), (0.32, (96, 46, 98)), (0.58, (214, 96, 72)), (0.74, (250, 170, 90)),
                            (1, (250, 190, 110))]).convert("RGBA")
        d = ImageDraw.Draw(cielo)
        # sol bajo, con halo
        halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(halo).ellipse([540 - 330, 1260 - 330, 540 + 330, 1260 + 330], fill=(255, 210, 120, 120))
        halo = halo.filter(ImageFilter.GaussianBlur(90))
        cielo.alpha_composite(halo)
        d = ImageDraw.Draw(cielo)
        d.ellipse([540 - 130, 1250 - 130, 540 + 130, 1250 + 130], fill=(255, 226, 150, 255))
        # orillas lejanas con árboles
        rnd = random.Random(5)
        pts = [(0, 1400)]
        for x in range(0, W + 20, 20):
            pts.append((x, 1330 - 30 * abs(math.sin(x * 0.011)) - rnd.uniform(0, 26)))
        pts.append((W, 1400))
        d.polygon(pts, fill=(48, 40, 66, 255))
        for _ in range(8):                      # palmas en la orilla: tronco curvo y hojas que cuelgan
            x = rnd.uniform(30, W - 30)
            base, alto, inc = 1345, rnd.uniform(130, 210), rnd.uniform(-30, 30)
            tronco = [(x + inc * (k / 10) ** 2, base - alto * k / 10) for k in range(11)]
            d.line(tronco, fill=(36, 30, 52, 255), width=9, joint="curve")
            tx, ty = tronco[-1]
            for a in range(7):
                ang = math.pi * (-0.05 + a * 0.185)
                lado = math.cos(ang)
                pts = []
                for k in range(9):
                    f = k / 8
                    pts.append((tx + 95 * lado * f, ty - 34 * math.sin(ang) * f + 55 * f * f))
                hoja = pts + [(px, py + 9 * (1 - abs(2 * (i / 8) - 1))) for i, (px, py) in enumerate(pts)][::-1]
                d.polygon(hoja, fill=(36, 30, 52, 255))
        _FONDOS["rio"] = cielo
    img = _FONDOS["rio"].copy()
    d = ImageDraw.Draw(img)
    # el río: capas con brillos que se mueven
    for base, col, amp, k, vel in [(1390, (120, 70, 80), 6, 0.004, 0.4), (1460, (150, 88, 82), 9, 0.003, -0.3),
                                   (1560, (110, 70, 78), 12, 0.0025, 0.35), (1690, (70, 98, 60), 30, 0.0016, 0.0),
                                   (1790, (52, 80, 48), 36, 0.0012, 0.0)]:
        pts = [(0, H)]
        for x in range(0, W + 30, 30):
            pts.append((x, base + amp * math.sin(x * k * 2 * math.pi + t * vel * 2)))
        pts.append((W, H))
        d.polygon(pts, fill=col + (255,))
    for b in range(5):                              # garzas que cruzan el cielo
        x = (t * (38 + 9 * b) + b * 230) % (W + 200) - 100
        y = 560 + b * 70 + 12 * math.sin(t * 1.3 + b)
        ala = 16 * math.sin(t * 6 + b * 1.7)
        d.line([(x - 26, y - ala), (x, y), (x + 26, y - ala)], fill=(250, 236, 220, 220), width=5, joint="curve")
    for j in range(14):                             # reflejo del sol en el agua
        y = 1400 + j * 18
        w = 160 - j * 9 + 20 * math.sin(t * 3 + j)
        if w > 0:
            d.rounded_rectangle([540 - w / 2, y, 540 + w / 2, y + 5], radius=3, fill=(255, 214, 140, 170 - j * 9))
    return img


def _fondo_fiesta(t):
    if "fiesta" not in _FONDOS:
        _FONDOS["fiesta"] = _degradado([(0, (8, 6, 26)), (0.6, (26, 16, 58)), (1, (60, 28, 70))]).convert("RGBA")
    img = _FONDOS["fiesta"].copy()
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    colores = [(255, 200, 80), (255, 90, 120), (110, 205, 255), (130, 240, 150), (220, 140, 255)]
    for k in range(6):                              # fuegos artificiales que estallan por turnos
        per = 2.6
        ciclo = int((t + k * 0.43) / per)
        f = ((t + k * 0.43) % per) / per
        rnd = random.Random(k * 97 + ciclo * 13)
        cx, cy = rnd.uniform(120, W - 120), rnd.uniform(160, 760)
        col = colores[(k + ciclo) % len(colores)]
        if f < 0.18:                                # la estela que sube
            yy = 1400 - (1400 - cy) * (f / 0.18)
            d.ellipse([cx - 4, yy - 4, cx + 4, yy + 4], fill=col + (230,))
            continue
        q = (f - 0.18) / 0.82
        r = 40 + 190 * (1 - (1 - q) ** 2)
        a = int(240 * (1 - q) ** 1.3)
        for n in range(28):
            ang = 2 * math.pi * n / 28 + k
            x, y = cx + r * math.cos(ang), cy + r * math.sin(ang) + 60 * q * q
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col + (a,))
            x2, y2 = cx + r * 0.7 * math.cos(ang), cy + r * 0.7 * math.sin(ang) + 50 * q * q
            d.line([(x2, y2), (x, y)], fill=col + (a // 2,), width=3)
    img.alpha_composite(capa.filter(ImageFilter.GaussianBlur(1.2)))
    d = ImageDraw.Draw(img)
    # techos de un barrio en silueta
    rnd = random.Random(3)
    x = 0
    while x < W:
        w, h = rnd.uniform(90, 170), rnd.uniform(90, 200)
        d.rectangle([x, 1450 - h, x + w, H], fill=(18, 14, 34, 255))
        d.polygon([(x - 8, 1450 - h), (x + w / 2, 1450 - h - 50), (x + w + 8, 1450 - h)], fill=(22, 16, 40, 255))
        for wx in range(int(x + 18), int(x + w - 30), 46):
            if rnd.random() < 0.6:
                d.rectangle([wx, 1450 - h + 30, wx + 22, 1450 - h + 60], fill=(255, 196, 100, 200))
        x += w + 4
    return img


def _fondo_amanecer(t):
    if "amanecer" not in _FONDOS:
        cielo = _degradado([(0, (14, 20, 56)), (0.35, (52, 50, 112)), (0.6, (186, 104, 140)), (0.72, (250, 160, 120)),
                            (1, (255, 206, 150))]).convert("RGBA")
        halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(halo).ellipse([540 - 380, 1420 - 380, 540 + 380, 1420 + 380], fill=(255, 220, 150, 140))
        cielo.alpha_composite(halo.filter(ImageFilter.GaussianBlur(100)))
        _FONDOS["amanecer"] = cielo
        rnd = random.Random(21)
        _FONDOS["amanecer_est"] = [(rnd.uniform(0, W), rnd.uniform(0, 700), rnd.choice([1.5, 2, 3]), rnd.uniform(0, 6.3))
                                   for _ in range(80)]
    img = _FONDOS["amanecer"].copy()
    d = ImageDraw.Draw(img)
    for x, y, r, ph in _FONDOS["amanecer_est"]:           # estrellas que se apagan con el día
        a = int((60 + 90 * (0.5 + 0.5 * math.sin(t * 2 + ph))) * (1 - y / 800))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, max(0, a)))
    sube = min(60, t * 1.2)                                # el sol asoma despacio
    d.ellipse([540 - 150, 1440 - 150 - sube, 540 + 150, 1440 + 150 - sube], fill=(255, 230, 160, 255))
    for base, col, amp, k, vel in [(1450, (40, 70, 120), 10, 0.003, 0.4), (1520, (52, 96, 140), 14, 0.0025, -0.3),
                                   (1610, (70, 126, 156), 16, 0.002, 0.35), (1700, (232, 190, 130), 30, 0.0014, 0.0),
                                   (1800, (206, 158, 100), 36, 0.0011, 0.0)]:
        pts = [(0, H)]
        for x in range(0, W + 30, 30):
            pts.append((x, base + amp * math.sin(x * k * 2 * math.pi + t * vel * 2)))
        pts.append((W, H))
        d.polygon(pts, fill=col + (255,))
    for j in range(12):
        y = 1460 + j * 16
        w = 180 - j * 12 + 20 * math.sin(t * 3 + j)
        if w > 0:
            d.rounded_rectangle([540 - w / 2, y, 540 + w / 2, y + 5], radius=3, fill=(255, 226, 160, 170 - j * 11))
    return img


def _fondo_espacio(t):
    if "espacio" not in _FONDOS:
        base = _degradado([(0, (4, 6, 20)), (0.5, (10, 12, 36)), (1, (18, 14, 44))]).convert("RGBA")
        neb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dn = ImageDraw.Draw(neb)
        rnd = random.Random(33)
        for col in [(120, 60, 180), (40, 140, 170), (200, 80, 140), (60, 90, 200)]:
            for _ in range(3):
                x, y, r = rnd.uniform(-100, W + 100), rnd.uniform(100, H - 300), rnd.uniform(180, 380)
                dn.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=col + (60,))
        base.alpha_composite(neb.filter(ImageFilter.GaussianBlur(120)))
        _FONDOS["espacio"] = base
        _FONDOS["espacio_est"] = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.choice([1, 1.5, 2, 2.5, 3.5]), rnd.uniform(0, 6.3))
                                  for _ in range(260)]
    img = _FONDOS["espacio"].copy()
    d = ImageDraw.Draw(img)
    for x, y, r, ph in _FONDOS["espacio_est"]:
        a = int(90 + 150 * (0.5 + 0.5 * math.sin(t * 1.7 + ph)))
        y = (y + t * 6 * r) % H                      # deriva lenta, las estrellas grandes más rápido
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
    return img


def _fondo_sol(t):
    if "sol" not in _FONDOS:
        base = _degradado([(0, (26, 8, 20)), (0.5, (40, 12, 30)), (1, (14, 6, 24))]).convert("RGBA")
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(glow)
        dg.ellipse([-700, -300, 300, 700], fill=(255, 150, 60, 150))
        dg.ellipse([-500, -120, 120, 500], fill=(255, 200, 90, 200))
        base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(140)))
        _FONDOS["sol"] = base
        rnd = random.Random(44)
        _FONDOS["sol_est"] = [(rnd.uniform(250, W), rnd.uniform(0, H), rnd.choice([1, 1.5, 2, 2.5]), rnd.uniform(0, 6.3))
                              for _ in range(150)]
    img = _FONDOS["sol"].copy()
    d = ImageDraw.Draw(img)
    for x, y, r, ph in _FONDOS["sol_est"]:
        a = int(70 + 130 * (0.5 + 0.5 * math.sin(t * 1.5 + ph)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 240, 230, a))
    # rayos suaves que giran desde la esquina del Sol
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    for k in range(9):
        a = math.radians(-20 + k * 14) + 0.05 * math.sin(t * 0.6 + k)
        dc.polygon([(-150, 180), (-150 + 2200 * math.cos(a - 0.03), 180 + 2200 * math.sin(a - 0.03)),
                    (-150 + 2200 * math.cos(a + 0.03), 180 + 2200 * math.sin(a + 0.03))], fill=(255, 190, 110, 18))
    img.alpha_composite(capa)
    return img


def fondo(t):
    if TEMA == "sol":
        return _fondo_sol(t)
    if TEMA == "espacio":
        return _fondo_espacio(t)
    if TEMA == "amanecer":
        return _fondo_amanecer(t)
    if TEMA == "rio":
        return _fondo_rio(t)
    if TEMA == "fiesta":
        return _fondo_fiesta(t)
    global _CIELO, _ESTRELLAS
    if _CIELO is None:
        _CIELO = _cielo()
        rnd = random.Random(11)
        _ESTRELLAS = [(rnd.uniform(0, W), rnd.uniform(0, 1400), rnd.choice([1.5, 2, 2.5, 3.5]), rnd.uniform(0, 6.3))
                      for _ in range(170)]
    img = _CIELO.copy().convert("RGBA")
    d = ImageDraw.Draw(img)
    for x, y, r, ph in _ESTRELLAS:
        a = int(110 + 120 * (0.5 + 0.5 * math.sin(t * 2 + ph)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
    for pts, col in _capas_suelo(t):
        d.polygon(pts, fill=col + (255,))
    return img


# ---------------------------------------------------------------- figuras con degradado
def _grad_h(w, h, c_borde, c_luz, luz=0.35):
    x = np.linspace(0, 1, max(w, 1))
    f = np.where(x < luz, x / luz, 1 - (x - luz) / (1 - luz))
    f = f ** 0.7
    cb, cl = np.array(c_borde, float), np.array(c_luz, float)
    fila = cb + (cl - cb) * f[:, None]
    arr = np.broadcast_to(fila[None, :, :], (max(h, 1), max(w, 1), 3)).astype(np.uint8)
    return Image.fromarray(arr)


def metal(img, poly, c_borde=(110, 118, 132), c_luz=(238, 241, 246), luz=0.35):
    """Rellena el polígono con un degradado horizontal metálico."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(math.ceil(max(xs))), int(math.ceil(max(ys)))
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    grad = _grad_h(w, h, c_borde, c_luz, luz).convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon([(x - x0, y - y0) for x, y in poly], fill=255)
    img.paste(grad, (x0, y0), mask)


def cohete(img, cx, base, alto_b=520, alto_n=380, ancho=112, nave=True, propulsor=True, llama=0.0, t=0.0,
           escala=1.0):
    """Starship estilizado: propulsor de acero con anillos y nave con aletas."""
    a = ancho * escala
    ab, an = alto_b * escala, alto_n * escala
    x0, x1 = cx - a / 2, cx + a / 2
    d = ImageDraw.Draw(img)
    top_b = base - ab
    if llama > 0:
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(capa)
        for k, col in enumerate([(255, 120, 40, 210), (255, 180, 70, 235), (255, 240, 200, 255)]):
            l = (230 - 50 * k) * escala * llama * (0.88 + 0.12 * math.sin(t * 30 + k))
            w = a * (0.46 - 0.12 * k)
            dc.polygon([(cx - w, base), (cx + w, base), (cx, base + l)], fill=col)
        img.alpha_composite(capa.filter(ImageFilter.GaussianBlur(4)))
    if propulsor and ab > 0:
        metal(img, [(x0, top_b), (x1, top_b), (x1, base), (x0, base)])
        for y in np.arange(top_b + 70 * escala, base, 80 * escala):
            d.line([(x0 + 2, y), (x1 - 2, y)], fill=(120, 128, 142, 255), width=2)
        for s in (-1, 1):
            xa = x0 - 16 * escala if s < 0 else x1
            d.rectangle([xa, top_b + 22 * escala, xa + 16 * escala, top_b + 46 * escala], fill=(150, 158, 172, 255))
    if nave:
        b = top_b - 4 * escala if propulsor and ab > 0 else base
        tp = b - an
        cuerpo = [(x0, b), (x0, tp + 120 * escala)]
        for k in range(1, 12):
            ang = math.pi - math.pi * k / 12
            cuerpo.append((cx + a / 2 * math.cos(ang), tp + 120 * escala - 120 * escala * math.sin(ang) ** 0.8))
        cuerpo += [(x1, tp + 120 * escala), (x1, b)]
        for s in (-1, 1):
            xe = x0 if s < 0 else x1
            d.polygon([(xe, b - 20 * escala), (xe + s * 36 * escala, b - 6 * escala), (xe + s * 36 * escala, b - 90 * escala),
                       (xe, b - 130 * escala)], fill=(150, 158, 172, 255))
            d.polygon([(xe, tp + 150 * escala), (xe + s * 24 * escala, tp + 180 * escala), (xe + s * 24 * escala, tp + 230 * escala),
                       (xe, tp + 220 * escala)], fill=(150, 158, 172, 255))
        metal(img, cuerpo)
        d.line([(x0 + 3, b - an * 0.45), (x1 - 3, b - an * 0.45)], fill=(120, 128, 142, 255), width=2)
    return img


def tierra(img, cx, cy, r, sombra=0.5):
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(30, 110, 220, 255))
    rnd = random.Random(3)
    for _ in range(9):
        ang, dist = rnd.uniform(0, 6.3), rnd.uniform(0.1, 0.75) * r
        x, y = cx + dist * math.cos(ang), cy + dist * math.sin(ang)
        rx, ry = rnd.uniform(0.10, 0.24) * r, rnd.uniform(0.05, 0.12) * r
        d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=(210, 176, 120, 255))
    for _ in range(7):
        ang, dist = rnd.uniform(0, 6.3), rnd.uniform(0.1, 0.8) * r
        x, y = cx + dist * math.cos(ang), cy + dist * math.sin(ang)
        d.ellipse([x - 0.12 * r, y - 0.035 * r, x + 0.12 * r, y + 0.035 * r], fill=(235, 242, 252, 220))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    sh = Image.new("L", img.size, 0)
    ImageDraw.Draw(sh).rectangle([0, 0, cx - r + 2 * r * sombra, H], fill=170)
    sombra_capa = Image.new("RGBA", img.size, (4, 8, 24, 0))
    sombra_capa.putalpha(Image.fromarray(np.minimum(np.array(sh), np.array(mask))))
    img.alpha_composite(capa)
    img.alpha_composite(sombra_capa)
    return img


def orbita_punteada(img, cx, cy, rx, ry, col=(170, 180, 205, 160), n=70):
    d = ImageDraw.Draw(img)
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col)


def calendario(img, cx, cy, mes, dia, escala=1.0):
    d = ImageDraw.Draw(img)
    w, h = 190 * escala, 200 * escala
    x0, y0 = cx - w / 2, cy - h / 2
    d.rounded_rectangle([x0 + 6, y0 + 10, x0 + w + 6, y0 + h + 10], radius=26 * escala, fill=(0, 0, 0, 90))
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=26 * escala, fill=(246, 246, 250, 255))
    d.rounded_rectangle([x0, y0, x0 + w, y0 + 60 * escala], radius=26 * escala, fill=ROJO + (255,))
    d.rectangle([x0, y0 + 34 * escala, x0 + w, y0 + 60 * escala], fill=ROJO + (255,))
    d.text((cx, y0 + 31 * escala), mes, font=fuente(int(34 * escala)), fill=(255, 255, 255, 255), anchor="mm")
    d.text((cx, y0 + 128 * escala), str(dia), font=fuente(int(96 * escala)), fill=(30, 34, 46, 255), anchor="mm")


def reciclar(img, cx, cy, r, t, col=VERDE):
    d = ImageDraw.Draw(img)
    rot = t * 90
    for k in range(3):
        a0 = rot + k * 120 + 12
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a0 + 92, fill=col + (255,), width=9)
        a = math.radians(a0 + 92)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=col + (255,))


def torre(img, x, base, alto=900):
    d = ImageDraw.Draw(img)
    metal(img, [(x - 46, base - alto), (x + 46, base - alto), (x + 46, base), (x - 46, base)],
          (50, 58, 74), (120, 132, 152), 0.4)
    for y in range(int(base - alto), int(base), 70):
        d.line([(x - 46, y), (x + 46, y + 70)], fill=(40, 46, 60, 255), width=3)
        d.line([(x + 46, y), (x - 46, y + 70)], fill=(40, 46, 60, 255), width=3)


def avion(img, cx, cy, escala=1.0, giro=0.0):
    capa = Image.new("RGBA", (700, 400), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    d.polygon([(330, 200), (200, 330), (250, 330), (400, 205)], fill=(150, 160, 178, 255))
    d.polygon([(100, 190), (60, 120), (110, 120), (170, 190)], fill=(150, 160, 178, 255))
    tmp = Image.new("RGBA", capa.size, (0, 0, 0, 0))
    metal(tmp, [(60, 180), (520, 160), (600, 175), (640, 195), (600, 212), (520, 225), (60, 215)],
          (130, 140, 156), (245, 247, 250), 0.4)
    capa.alpha_composite(tmp)
    d.polygon([(330, 185), (200, 70), (250, 70), (400, 180)], fill=(190, 198, 212, 255))
    for k in range(6):
        d.ellipse([420 - k * 40, 180, 434 - k * 40, 194], fill=(60, 90, 140, 255))
    capa = capa.rotate(giro, resample=Image.BICUBIC, expand=False)
    if escala != 1:
        capa = capa.resize((int(700 * escala), int(400 * escala)))
    img.alpha_composite(capa, (int(cx - capa.width / 2), int(cy - capa.height / 2)))


def basurero(img, cx, base, escala=1.0):
    d = ImageDraw.Draw(img)
    w = 230 * escala
    metal(img, [(cx - w / 2, base - 300 * escala), (cx + w / 2, base - 300 * escala), (cx + w / 2 - 25 * escala, base),
                (cx - w / 2 + 25 * escala, base)], (60, 74, 94), (150, 164, 184), 0.4)
    d.rounded_rectangle([cx - w / 2 - 20, base - 330 * escala, cx + w / 2 + 20, base - 296 * escala], radius=10,
                        fill=(90, 104, 124, 255))
    d.rounded_rectangle([cx - 30, base - 360 * escala, cx + 30, base - 326 * escala], radius=8, fill=(90, 104, 124, 255))
    for k in (-1, 0, 1):
        d.line([(cx + k * 55, base - 260 * escala), (cx + k * 48, base - 30 * escala)], fill=(50, 60, 78, 255), width=6)


# ---------------------------------------------------------------- texto
def titular(img, l1, l2, t, y=330, c2=AMBAR):
    d = ImageDraw.Draw(img)
    for k, (txt, col) in enumerate([(l1, BLANCO), (l2, c2)]):
        if not txt:
            continue
        p = salto((t - 0.12 * k) / 0.45)
        if p <= 0:
            continue
        a = int(255 * min(1, (t - 0.12 * k) / 0.25))
        yy = y + k * 86 + (1 - p) * 36
        d.text((W / 2 + 3, yy + 5), txt, font=F_TIT, fill=(0, 0, 0, int(a * 0.45)), anchor="mm")
        d.text((W / 2, yy), txt, font=F_TIT, fill=col + (a,), anchor="mm")


def pildora(img, texto, y, t, t0=0.0):
    p = salto((t - t0) / 0.4)
    if p <= 0:
        return
    d = ImageDraw.Draw(img)
    w = d.textlength(texto, font=F_PILL) + 60
    h = 66
    s = max(0.01, p)
    x0, x1 = W / 2 - w / 2 * s, W / 2 + w / 2 * s
    d.rounded_rectangle([x0, y - h / 2 * s, x1, y + h / 2 * s], radius=h / 2 * s, fill=(58, 44, 14, 235),
                        outline=AMBAR + (255,), width=4)
    if p > 0.7:
        d.text((W / 2, y), texto, font=F_PILL, fill=AMBAR + (255,), anchor="mm")


def fecha_lugar(img, fecha, lugar, y, t, t0=0.2):
    a = int(255 * min(1, max(0, (t - t0) / 0.35)))
    if a <= 0:
        return
    d = ImageDraw.Draw(img)
    d.text((W / 2, y), fecha, font=F_FECHA, fill=BLANCO + (a,), anchor="mm")
    d.text((W / 2, y + 66), lugar, font=F_LUGAR, fill=TENUE + (a,), anchor="mm")


def marca(img):
    d = ImageDraw.Draw(img)
    d.text((W / 2, 140), "@caribe.sat", font=F_MARCA, fill=(190, 198, 220, 200), anchor="mm")


# ---------------------------------------------------------------- escena
def cuadro(e: EscenaPlano, t: float, seccion: str, t_global: float = 0.0) -> Image.Image:
    img = fondo(t_global)
    if e.dibujo:
        e.dibujo(img, t, e.dur)          # en este estilo, dibujo pinta directo sobre la imagen
    titular(img, e.linea1, e.linea2, t, c2=getattr(e, "color2", AMBAR))
    if e.extra:
        img = e.extra(img, t, e.dur) or img
    marca(img)
    return img


def subtitulo(img, narr, t, claves, y=1520):
    return P.subtitulo(img, narr, t, claves, y=y, f_sub=F_SUB, c_clave=VERDE, recuadro=(30, 150, 96))


def pildora_lado(img, texto, x, y, t):
    """Etiqueta con línea hacia el objeto (a la izquierda)."""
    p = salto(t / 0.4)
    if p <= 0:
        return
    d = ImageDraw.Draw(img)
    w = d.textlength(texto, font=F_PILL) + 50
    d.line([(x - 200, y), (x, y)], fill=AMBAR + (255,), width=4)
    d.ellipse([x - 208, y - 8, x - 192, y + 8], fill=AMBAR + (255,))
    s = max(0.01, p)
    d.rounded_rectangle([x, y - 33 * s, x + w * s, y + 33 * s], radius=33 * s, fill=(58, 44, 14, 235),
                        outline=AMBAR + (255,), width=4)
    if p > 0.7:
        d.text((x + w / 2, y), texto, font=F_PILL, fill=AMBAR + (255,), anchor="mm")
