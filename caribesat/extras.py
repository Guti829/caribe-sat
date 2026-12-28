"""Piezas que sirven en los dos estilos (plano y vector):

  contador   tarjeta "2/4 Captura" que se llena paso a paso, para curiosidades que explican un proceso
  recorrido  la idea contada como un camino con paradas numeradas y un punto que lo recorre
  mascota    el personaje de CaribeSat, un satélite pequeño con cara, que pregunta "¿y si…?",
             se sorprende o piensa, con globo de diálogo

Todas dibujan encima de la imagen (RGBA de 1080 x 1920) y solo dependen del tiempo de la escena.
"""
import math

from PIL import Image, ImageDraw

from . import plano as P
from .plano import W, ease, salto

AMARILLO = (250, 210, 70)
OSCURO = (10, 16, 36)
CLARO = (245, 247, 252)


def _f(estilo, size, peso=None):
    if estilo == "plano":
        return P.fuente(size, peso or "Black")
    from . import vector as V
    return V.fuente(size, peso or "ExtraBold")


def _curva(pts, n=24):
    """Catmull-Rom por los puntos: un camino suave que pasa por todas las paradas."""
    if len(pts) < 3:
        return [(pts[0][0] + (pts[-1][0] - pts[0][0]) * k / n, pts[0][1] + (pts[-1][1] - pts[0][1]) * k / n)
                for k in range(n + 1)]
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(n):
            u = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u ** 2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u ** 3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def _largos(pts):
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    return acc


# ================================================================ contador de pasos
def contador(img: Image.Image, paso: int, total: int, nombre: str, t: float, estilo: str, y=505):
    """Tarjeta con el número grande ("2/4"), el nombre del paso y una fila de puntos que se llenan."""
    p = salto(t / 0.45)
    if p <= 0 or total < 1:
        return img
    d = ImageDraw.Draw(img)
    fn = _f(estilo, 96)
    ft = _f(estilo, 44)
    fx = _f(estilo, 30, "SemiBold")
    x0, x1 = 150, 930
    yy = y + (1 - p) * 30
    d.rounded_rectangle([x0, yy - 78, x1, yy + 78], radius=30, fill=OSCURO + (225,),
                        outline=(255, 255, 255, 70), width=2)
    # el número sube del paso anterior al actual
    q = ease(min(1, max(0, (t - 0.25) / 0.35)))
    xn = x0 + 40
    if q < 1:
        d.text((xn, yy - (q * 60)), str(paso - 1), font=fn, fill=CLARO + (int(255 * (1 - q)),), anchor="lm")
    d.text((xn, yy + (1 - q) * 60), str(paso), font=fn, fill=CLARO + (int(255 * q),), anchor="lm")
    wn = d.textlength(str(max(paso, 9)), font=fn)
    d.text((xn + wn + 4, yy + 12), f"/{total}", font=ft, fill=(150, 165, 195, 255), anchor="lm")
    xt = xn + wn + 110
    d.text((xt, yy - 18), "PASO", font=fx, fill=AMARILLO + (255,), anchor="lm")
    d.text((xt, yy + 24), nombre, font=ft, fill=CLARO + (255,), anchor="lm")
    # puntos
    sep = 34
    xd = x1 - 40 - sep * (total - 1)
    for k in range(total):
        cx = xd + k * sep
        lleno = k < paso - 1 or (k == paso - 1 and q >= 1)
        r = 10 if k != paso - 1 else 10 + 4 * math.sin(min(1, q) * math.pi)
        if lleno:
            d.ellipse([cx - r, yy + 50 - r, cx + r, yy + 50 + r], fill=AMARILLO + (255,))
        else:
            d.ellipse([cx - 9, yy + 41, cx + 9, yy + 59], outline=(150, 165, 195, 255), width=3)
    return img


# ================================================================ recorrido
def recorrido(img: Image.Image, paradas: list, t: float, dur: float, estilo: str, y0=700, y1=1350):
    """Camino en zigzag con paradas numeradas. Un punto amarillo lo recorre y cada parada se
    enciende al llegar, con su número y su nombre."""
    n = max(2, min(5, len(paradas)))
    paradas = paradas[:n]
    pts = [(300 if i % 2 == 0 else 780, y0 + (y1 - y0) * i / (n - 1)) for i in range(n)]
    camino = _curva(pts)
    largos = _largos(camino)
    total = largos[-1]
    # índice del camino donde queda cada parada
    idx_parada = [min(range(len(camino)), key=lambda j: math.dist(camino[j], pt)) for pt in pts]
    viaje = ease(min(1, max(0, (t - 0.4) / max(0.5, dur * 0.78))))
    recorrido_ = total * viaje
    d = ImageDraw.Draw(img)
    # camino de fondo punteado y tramo recorrido en color
    for k in range(0, len(camino) - 1, 2):
        d.line([camino[k], camino[k + 1]], fill=(255, 255, 255, 70), width=8)
    col = AMARILLO if estilo == "vector" else P.CIAN
    hecho = [pt for pt, l in zip(camino, largos) if l <= recorrido_]
    if len(hecho) > 1:
        d.line(hecho, fill=col + (255,), width=12, joint="curve")
    # paradas
    fnum = _f(estilo, 46)
    fnom = _f(estilo, 44)
    for i, (pt, j) in enumerate(zip(pts, idx_parada)):
        llego = largos[j] <= recorrido_ + 1
        t_llega = 0.4 + max(0.5, dur * 0.78) * (largos[j] / total if total else 0)
        s = salto((t - t_llega) / 0.35) if llego else 0
        r = 46
        d.ellipse([pt[0] - r, pt[1] - r, pt[0] + r, pt[1] + r], fill=OSCURO + (235,),
                  outline=(col if llego else (150, 165, 195)) + (255,), width=6)
        if llego:
            rr = r * (0.75 + 0.25 * s)
            d.ellipse([pt[0] - rr, pt[1] - rr, pt[0] + rr, pt[1] + rr], fill=col + (255,))
            d.text(pt, str(i + 1), font=fnum, fill=OSCURO + (255,), anchor="mm")
        else:
            d.text(pt, str(i + 1), font=fnum, fill=(150, 165, 195, 255), anchor="mm")
        nombre = paradas[i]["nombre"] if isinstance(paradas[i], dict) else str(paradas[i])
        if s > 0:
            der = pt[0] < W / 2
            xt = pt[0] + (r + 28) * (1 if der else -1)
            a = int(255 * min(1, s))
            yt = pt[1] + (1 - s) * 20
            ancla = "lm" if der else "rm"
            d.text((xt + 3, yt + 4), nombre, font=fnom, fill=(0, 0, 0, a // 2), anchor=ancla)
            d.text((xt, yt), nombre, font=fnom, fill=CLARO + (a,), anchor=ancla)
    # el punto que viaja, con brillo
    if viaje > 0:
        j = max(0, max((k for k, l in enumerate(largos) if l <= recorrido_), default=0))
        x, y = camino[j]
        for rr, al in ((38, 50), (26, 110)):
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=AMARILLO + (al,))
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=(255, 250, 230, 255))
    return img


# ================================================================ mascota
EXPRESIONES = ("feliz", "sorprendida", "pensando", "guino")


def mascota(img: Image.Image, cx: float, cy: float, t: float, expresion: str = "feliz", s: float = 1.0,
            saluda: bool = False):
    """El personaje de CaribeSat: un satélite redondo con pantalla por cara, paneles solares por brazos
    y una antena con luz. Flota suavemente; con saluda=True mueve un panel."""
    d = ImageDraw.Draw(img)
    cy = cy + math.sin(t * 2.6) * 10 * s
    r = 92 * s
    # sombra
    d.ellipse([cx - r * 0.8, cy + r * 1.55, cx + r * 0.8, cy + r * 1.75], fill=(0, 0, 0, 60))
    # brazos con paneles
    for lado in (-1, 1):
        giro = math.sin(t * 9) * 0.35 if (saluda and lado == 1) else math.sin(t * 2.6 + lado) * 0.06
        bx, by = cx + lado * r * 0.95, cy + r * 0.15
        ex, ey = bx + lado * r * 0.55 * math.cos(giro), by - r * 0.55 * math.sin(giro) * lado
        d.line([(bx, by), (ex, ey)], fill=(200, 205, 215, 255), width=max(3, int(8 * s)))
        pw, ph = r * 0.62, r * 0.95
        px = ex + lado * pw / 2
        ang = -giro * lado
        esq = [(-pw / 2, -ph / 2), (pw / 2, -ph / 2), (pw / 2, ph / 2), (-pw / 2, ph / 2)]
        rot = [(px + a * math.cos(ang) - b * math.sin(ang), ey + a * math.sin(ang) + b * math.cos(ang)) for a, b in esq]
        d.polygon(rot, fill=(36, 104, 230, 255), outline=(170, 200, 255, 255))
        for k in (1, 2):
            u = k / 3
            a0 = (rot[0][0] + (rot[3][0] - rot[0][0]) * u, rot[0][1] + (rot[3][1] - rot[0][1]) * u)
            a1 = (rot[1][0] + (rot[2][0] - rot[1][0]) * u, rot[1][1] + (rot[2][1] - rot[1][1]) * u)
            d.line([a0, a1], fill=(120, 160, 240, 255), width=max(1, int(3 * s)))
        m0 = ((rot[0][0] + rot[1][0]) / 2, (rot[0][1] + rot[1][1]) / 2)
        m1 = ((rot[3][0] + rot[2][0]) / 2, (rot[3][1] + rot[2][1]) / 2)
        d.line([m0, m1], fill=(120, 160, 240, 255), width=max(1, int(3 * s)))
    # antena con luz que parpadea
    d.line([(cx, cy - r), (cx + r * 0.25, cy - r * 1.45)], fill=(200, 205, 215, 255), width=max(3, int(7 * s)))
    luz = 0.6 + 0.4 * math.sin(t * 6)
    lr = r * 0.14
    ax, ay = cx + r * 0.25, cy - r * 1.5
    d.ellipse([ax - lr * 2, ay - lr * 2, ax + lr * 2, ay + lr * 2], fill=AMARILLO + (int(70 * luz),))
    d.ellipse([ax - lr, ay - lr, ax + lr, ay + lr], fill=AMARILLO + (255,))
    # cuerpo
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(236, 240, 247, 255), outline=(150, 160, 180, 255),
              width=max(2, int(5 * s)))
    d.chord([cx - r, cy - r, cx + r, cy + r], 20, 160, fill=(205, 212, 226, 255))
    # pantalla
    fx0, fy0, fx1, fy1 = cx - r * 0.66, cy - r * 0.5, cx + r * 0.66, cy + r * 0.42
    d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=r * 0.3, fill=(16, 26, 52, 255))
    ojo = (130, 225, 255, 255)
    ex_, ey_ = r * 0.27, cy - r * 0.08
    parp = abs(math.sin(t * 1.3)) > 0.985
    for lado in (-1, 1):
        ox = cx + lado * ex_
        if expresion == "feliz" or (expresion == "guino" and lado == 1):
            d.arc([ox - r * 0.13, ey_ - r * 0.1, ox + r * 0.13, ey_ + r * 0.14], 200, 340, fill=ojo, width=max(3, int(7 * s)))
        elif expresion == "sorprendida":
            d.ellipse([ox - r * 0.13, ey_ - r * 0.15, ox + r * 0.13, ey_ + r * 0.15], fill=ojo)
        elif expresion == "pensando":
            d.ellipse([ox - r * 0.09, ey_ - r * 0.16, ox + r * 0.09, ey_ + r * 0.02], fill=ojo)
        elif parp:
            d.line([(ox - r * 0.1, ey_), (ox + r * 0.1, ey_)], fill=ojo, width=max(3, int(6 * s)))
        else:
            d.ellipse([ox - r * 0.09, ey_ - r * 0.12, ox + r * 0.09, ey_ + r * 0.12], fill=ojo)
    by = cy + r * 0.2
    if expresion == "sorprendida":
        d.ellipse([cx - r * 0.09, by - r * 0.09, cx + r * 0.09, by + r * 0.11], outline=ojo, width=max(3, int(6 * s)))
    elif expresion == "pensando":
        d.line([(cx - r * 0.12, by + r * 0.02), (cx + r * 0.14, by - r * 0.03)], fill=ojo, width=max(3, int(6 * s)))
    else:
        d.arc([cx - r * 0.18, by - r * 0.14, cx + r * 0.18, by + r * 0.1], 20, 160, fill=ojo, width=max(3, int(6 * s)))
    # mejillas
    for lado in (-1, 1):
        d.ellipse([cx + lado * r * 0.5 - r * 0.08, cy + r * 0.1, cx + lado * r * 0.5 + r * 0.08, cy + r * 0.22],
                  fill=(255, 140, 150, 150))
    return img


def globo(img: Image.Image, texto: str, cx: float, cy: float, t: float, estilo: str, cola_x: float | None = None):
    """Globo de diálogo blanco con el texto en oscuro; la cola apunta hacia cola_x."""
    p = salto(t / 0.4)
    if p <= 0 or not texto:
        return img
    d = ImageDraw.Draw(img)
    f = _f(estilo, 46)
    from .estilos import _partir
    lineas = _partir(d, texto, f, 520)[:3]
    ancho = max(d.textlength(ln, font=f) for ln in lineas) + 70
    alto = 62 * len(lineas) + 46
    ancho, alto = ancho * p, alto * p
    x0, y0 = cx - ancho / 2, cy - alto / 2
    d.rounded_rectangle([x0, y0, x0 + ancho, y0 + alto], radius=34 * p, fill=(255, 255, 255, 250))
    tx = cola_x if cola_x is not None else cx
    tx = min(max(tx, x0 + 40), x0 + ancho - 40)
    d.polygon([(tx - 22, y0 + alto - 2), (tx + 22, y0 + alto - 2), (tx + 4, y0 + alto + 38 * p)], fill=(255, 255, 255, 250))
    if p > 0.8:
        for i, ln in enumerate(lineas):
            d.text((cx, cy + (i - (len(lineas) - 1) / 2) * 62), ln, font=f, fill=(20, 26, 44, 255), anchor="mm")
    return img


def escena_mascota(img: Image.Image, m: dict, t: float, dur: float, estilo: str, y=1250):
    """Pone la mascota en una escena según la clave mascota: {expresion, lado, dice}."""
    lado = m.get("lado", "derecha")
    cx = m.get("x", 850 if lado == "derecha" else 230)
    entra = ease(min(1, t / 0.5))
    x = cx + (1 - entra) * (300 if cx > W / 2 else -300 if cx < W / 2 else 0)
    y = y + (1 - entra) * (200 if cx == W / 2 else 0)
    expresion = m.get("expresion", "feliz")
    if expresion not in EXPRESIONES:
        expresion = "feliz"
    mascota(img, x, y, t, expresion, s=float(m.get("tamano", 1.0)), saluda=bool(m.get("saluda")))
    if m.get("dice"):
        gx = 540 if lado == "derecha" else 540
        globo(img, m["dice"], gx + (60 if lado == "derecha" else -60), y - 250, t - 0.35, estilo, cola_x=x)
    return img
