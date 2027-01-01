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


# ================================================================ ciudad que crece
def _valor_en(serie: list, anio: float) -> float:
    pts = sorted((float(p["anio"]), float(p["valor"])) for p in serie)
    if anio <= pts[0][0]:
        return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if a <= anio <= b:
            return va + (vb - va) * (anio - a) / (b - a)
    return pts[-1][1]


_CELDAS = {}


def _celdas(x0, y0, x1, y1, costa, rio, paso, cx, semilla=7):
    """Celdas de tierra ordenadas desde el centro histórico (junto al mar) hacia afuera, con algo de azar
    para que el borde se vea natural. Se calculan una vez por tamaño de panel."""
    clave = (x0, y0, x1, y1, paso, cx)
    if clave in _CELDAS:
        return _CELDAS[clave]
    import random
    rnd = random.Random(semilla)
    out = []
    for gx in range(int(x0) + paso, int(x1) - paso, paso):
        yc = costa(gx)
        for gy in range(int(yc) + paso, int(y1) - paso, paso):
            if rio and min(math.dist((gx, gy), p) for p in rio) < paso * 1.6:
                continue
            dx, dy = gx - cx, gy - yc
            dist = math.hypot(dx * 0.95, dy * 1.05)
            # bordes irregulares: barrios que salen por las vías y manchas sueltas
            ang = math.atan2(dy, dx)
            brazos = 1 - 0.22 * math.cos(3 * ang + 0.7) - 0.12 * math.cos(5 * ang + 2.1)
            ruido = 0.85 + 0.3 * rnd.random()
            out.append((dist * brazos * ruido, gx, gy))
    out.sort()
    _CELDAS[clave] = out
    return out


def crecimiento(img: Image.Image, v: dict, t: float, dur: float, estilo: str, y0=600, y1=1330):
    """Mapa ilustrado de una ciudad costera vista desde arriba: el mar arriba, un río opcional y las manzanas
    que se van llenando año a año según la serie (por ejemplo km² construidos del GHSL). Arriba, el año
    y el valor cuentan a la par. No es una foto: lleva la nota "Ilustración con datos de …"."""
    from .guion import num
    serie = v["serie"]
    desde = float(v.get("desde", min(p["anio"] for p in serie)))
    hasta = float(v.get("hasta", max(p["anio"] for p in serie)))
    vmax = max(_valor_en(serie, a) for a in (desde, hasta))
    x0, x1 = 110, 970
    d = ImageDraw.Draw(img)
    entra = ease(min(1, t / 0.5))
    if entra <= 0:
        return img
    p = ease(min(1, max(0, (t - 0.6) / max(0.5, dur * 0.72))))
    anio = desde + (hasta - desde) * p
    valor = _valor_en(serie, anio)
    # panel
    sombra = 18
    d.rounded_rectangle([x0 + sombra * 0.5, y0 + sombra, x1 + sombra * 0.5, y1 + sombra], radius=36, fill=(0, 0, 0, 70))
    capa = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    cd = ImageDraw.Draw(capa)
    ancho, alto = x1 - x0, y1 - y0
    tierra = (214, 196, 150) if estilo == "vector" else (40, 70, 96)
    cd.rectangle([0, 0, ancho, alto], fill=tierra + (255,))

    def costa(x):            # coordenadas locales
        return alto * 0.24 + math.sin(x * 0.012) * 16 + math.sin(x * 0.031 + 1) * 7
    mar = [(0, 0), (ancho, 0)] + [(x, costa(x)) for x in range(ancho, -1, -10)]
    cd.polygon(mar, fill=((40, 140, 190) if estilo == "vector" else (28, 104, 156)) + (255,))
    for k in range(3):        # olas
        yy = costa(0) * (0.3 + 0.22 * k)
        fase = t * 1.2 + k
        cd.line([(x, yy + math.sin(x * 0.03 + fase) * 5) for x in range(20, ancho - 20, 8)],
                fill=(255, 255, 255, 70), width=3)
    rio = None
    if v.get("rio", True):
        rx = ancho * 0.84
        rio = [(rx + math.sin(yy * 0.018) * 34 + (alto - yy) * 0.06, yy) for yy in range(alto, int(costa(rx)) - 6, -8)]
        cd.line(rio, fill=((60, 160, 210) if estilo == "vector" else (44, 140, 190)) + (255,), width=16, joint="curve")
    # manzanas
    paso = 18
    cx = ancho * float(v.get("centro", 0.42))
    celdas = _celdas(0, 0, ancho, alto, costa, rio, paso, cx)
    n_max = int(len(celdas) * float(v.get("lleno", 0.6)))
    n = int(n_max * valor / vmax) if vmax else 0
    n_prev = int(n_max * _valor_en(serie, max(desde, anio - 3)) / vmax) if vmax else 0
    vieja = (248, 244, 236) if estilo == "vector" else (180, 205, 230)
    nueva = (250, 160, 60) if estilo == "vector" else P.AMBAR
    for i, (_, gx, gy) in enumerate(celdas[:n]):
        col = nueva if i >= n_prev else vieja
        cd.rounded_rectangle([gx - paso / 2 + 2, gy - paso / 2 + 2, gx + paso / 2 - 2, gy + paso / 2 - 2], radius=3,
                             fill=col + (255,))
    # rótulos dentro del mapa
    fr = _f(estilo, 30, "SemiBold")
    if v.get("etiqueta_mar"):
        cd.text((ancho * 0.5, costa(ancho * 0.5) * 0.42), v["etiqueta_mar"], font=fr, fill=(255, 255, 255, 200), anchor="mm")
    if rio and v.get("etiqueta_rio"):
        cd.text((ancho * 0.84 - 30, alto - 40), v["etiqueta_rio"], font=fr, fill=(20, 60, 100, 230), anchor="rm")
    if v.get("nota"):
        cd.text((20, alto - 22), v["nota"], font=_f(estilo, 24, "SemiBold"), fill=(60, 60, 60, 200), anchor="lm")
    mascara = Image.new("L", capa.size, 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, ancho, alto], radius=36, fill=255)
    capa.putalpha(Image.eval(Image.composite(capa.getchannel("A"), mascara, mascara), lambda a: int(a * entra)))
    img.alpha_composite(capa, (x0, int(y0 + (1 - entra) * 40)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x1, y1], radius=36, outline=(255, 255, 255, 90), width=3)
    # año y valor
    fa = _f(estilo, 84)
    fv = _f(estilo, 64)
    ya = y0 - 70
    d.text((x0 + 6, ya + 5), str(int(round(anio))), font=fa, fill=(0, 0, 0, 120), anchor="lm")
    d.text((x0, ya), str(int(round(anio))), font=fa, fill=CLARO + (255,), anchor="lm")
    txt = f"{num(valor, 1)} {v.get('unidad', '')}".strip()
    d.text((x1 + 4, ya + 5), txt, font=fv, fill=(0, 0, 0, 120), anchor="rm")
    d.text((x1, ya), txt, font=fv, fill=AMARILLO + (255,), anchor="rm")
    return img


# ================================================================ mapa real animado
_FOTOS = {}


def _foto(ruta: str, ancho: int, alto: int) -> Image.Image:
    """Imagen recortada al tamaño del panel (cubre todo el panel, sin deformar)."""
    clave = (ruta, ancho, alto)
    if clave not in _FOTOS:
        im = Image.open(ruta).convert("RGBA")
        esc = max(ancho / im.width, alto / im.height)
        im = im.resize((int(im.width * esc + 1), int(im.height * esc + 1)), Image.LANCZOS)
        x, y = (im.width - ancho) // 2, (im.height - alto) // 2
        _FOTOS[clave] = im.crop((x, y, x + ancho, y + alto))
    return _FOTOS[clave]


def satelite_real(img: Image.Image, v: dict, t: float, dur: float, estilo: str, y0=600, y1=1330):
    """Imágenes de satélite reales de un lugar, animadas.
    modo "deslizar": la imagen del primer año y la del último, con una línea que barre de izquierda a
    derecha y descubre el último año encima del primero.
    modo "pasar": los años se suceden con fundido y lo construido (GHSL) se enciende en naranja.
    v: {fotos: {1990: ruta, 2020: ruta, ...}, construido: {1990: ruta, ...}, credito: "Landsat · NASA/USGS"}"""
    x0, x1 = 110, 970
    ancho, alto = x1 - x0, y1 - y0
    fotos = sorted((int(a), r) for a, r in v["fotos"].items())
    entra = ease(min(1, t / 0.5))
    if entra <= 0 or not fotos:
        return img
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0 + 9, y0 + 18, x1 + 9, y1 + 18], radius=36, fill=(0, 0, 0, 70))
    mascara = Image.new("L", (ancho, alto), 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, ancho, alto], radius=36, fill=255)
    zoom = 1 + 0.06 * (t / max(dur, 0.1))                      # acercamiento lento
    def foto(ruta):
        f = _foto(ruta, int(ancho * zoom), int(alto * zoom))
        dx, dy = (f.width - ancho) // 2, (f.height - alto) // 2
        return f.crop((dx, dy, dx + ancho, dy + alto))
    fa = _f(estilo, 84)
    fx = _f(estilo, 30, "SemiBold")
    ya = y0 - 70
    if v.get("modo", "deslizar") == "deslizar":
        (a0, r0), (a1, r1) = fotos[0], fotos[-1]
        capa = foto(r0).copy()
        p = ease(min(1, max(0, (t - 0.7) / max(0.6, dur * 0.6))))
        corte = int(ancho * p)
        if corte > 0:
            capa.paste(foto(r1).crop((0, 0, corte, alto)), (0, 0))
        cd = ImageDraw.Draw(capa)
        if 0 < corte < ancho:
            cd.line([(corte, 0), (corte, alto)], fill=(255, 255, 255, 255), width=6)
            cd.ellipse([corte - 26, alto / 2 - 26, corte + 26, alto / 2 + 26], fill=(255, 255, 255, 255))
            cd.polygon([(corte - 14, alto / 2), (corte - 4, alto / 2 - 10), (corte - 4, alto / 2 + 10)], fill=(40, 40, 40, 255))
            cd.polygon([(corte + 14, alto / 2), (corte + 4, alto / 2 - 10), (corte + 4, alto / 2 + 10)], fill=(40, 40, 40, 255))
        for txt, x, anc, ver in ((str(a1), 24, "la", corte > 150), (str(a0), ancho - 24, "ra", corte < ancho - 150)):
            if ver:
                bb = cd.textbbox((x, 22), txt, font=_f(estilo, 44), anchor=anc)
                cd.rounded_rectangle([bb[0] - 14, bb[1] - 8, bb[2] + 14, bb[3] + 10], radius=14, fill=(10, 16, 36, 200))
                cd.text((x, 22), txt, font=_f(estilo, 44), fill=CLARO + (255,), anchor=anc)
        titulo_izq, titulo_der = "", ""
    else:
        n = len(fotos)
        p = min(0.999, max(0, (t - 0.4) / max(0.5, dur * 0.8))) * (n - 1)
        i = int(p)
        mezcla = ease(min(1, (p - i) * 2.2))
        capa = foto(fotos[i][1]).copy()
        if i + 1 < n and mezcla > 0:
            capa = Image.blend(capa, foto(fotos[i + 1][1]), mezcla)
        anio_vis = fotos[i + 1][0] if (i + 1 < n and mezcla > 0.5) else fotos[i][0]
        cons = sorted((int(a), r) for a, r in (v.get("construido") or {}).items())
        cons = [c for c in cons if c[0] <= anio_vis]
        if cons and v.get("mostrar_construido", True):
            ov = foto(cons[-1][1])
            pulso = 0.42 + 0.1 * math.sin(t * 4)
            a = ov.getchannel("A").point(lambda x: int(x * pulso))
            ov = ov.copy()
            ov.putalpha(a)
            capa.alpha_composite(ov)
        titulo_izq, titulo_der = str(anio_vis), v.get("leyenda", "")
    if v.get("capa"):                                           # una capa con su propio color (por ejemplo, ríos)
        cap = foto(v["capa"]).copy()
        ap = ease(min(1, max(0, (t - 0.8) / 0.8))) * (0.8 + 0.2 * math.sin(t * 3))
        cap.putalpha(cap.getchannel("A").point(lambda a: int(a * ap)))
        capa.alpha_composite(cap)
    if v.get("limite"):                                         # límites (por ejemplo, municipios) encima
        from PIL import ImageFilter
        a_lim = foto(v["limite"]).getchannel("A").filter(ImageFilter.MaxFilter(5))
        brillo = 0.8 + 0.2 * math.sin(t * 3)
        halo = Image.new("RGBA", capa.size, (0, 0, 0, 255))
        halo.putalpha(a_lim.filter(ImageFilter.GaussianBlur(4)).point(lambda a: int(a * 0.6)))
        capa.alpha_composite(halo)
        linea = Image.new("RGBA", capa.size, (255, 255, 255, 255))
        linea.putalpha(a_lim.point(lambda a: int(a * brillo)))
        capa.alpha_composite(linea)
    cd = ImageDraw.Draw(capa)
    fe = _f(estilo, 40)
    for k, et in enumerate(v.get("etiquetas", [])):            # nombres sobre el mapa, en fracciones del ancho y alto
        a = ease(min(1, max(0, (t - 0.6 - 0.25 * k) / 0.4)))
        if a <= 0:
            continue
        ex = (float(et["x"]) * ancho * zoom - (ancho * zoom - ancho) / 2)
        ey = (float(et["y"]) * alto * zoom - (alto * zoom - alto) / 2)
        bb = cd.textbbox((ex, ey), et["texto"], font=fe, anchor="mm")
        cd.rounded_rectangle([bb[0] - 16, bb[1] - 10, bb[2] + 16, bb[3] + 12], radius=16,
                             fill=(10, 16, 36, int(200 * a)), outline=(255, 255, 255, int(160 * a)), width=2)
        cd.text((ex, ey), et["texto"], font=fe, fill=CLARO + (int(255 * a),), anchor="mm")
    cred = v.get("credito", "")
    if cred:
        bb = cd.textbbox((ancho - 18, alto - 18), cred, font=fx, anchor="rd")
        cd.rounded_rectangle([bb[0] - 10, bb[1] - 6, bb[2] + 10, bb[3] + 6], radius=10, fill=(0, 0, 0, 140))
        cd.text((ancho - 18, alto - 18), cred, font=fx, fill=(255, 255, 255, 230), anchor="rd")
    capa.putalpha(Image.eval(Image.composite(capa.getchannel("A"), mascara, mascara), lambda a: int(a * entra)))
    img.alpha_composite(capa, (x0, int(y0 + (1 - entra) * 40)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x1, y1], radius=36, outline=(255, 255, 255, 110), width=3)
    if titulo_izq:
        d.text((x0 + 6, ya + 5), titulo_izq, font=fa if len(titulo_izq) <= 4 else _f(estilo, 64), fill=(0, 0, 0, 120), anchor="lm")
        d.text((x0, ya), titulo_izq, font=fa if len(titulo_izq) <= 4 else _f(estilo, 64), fill=CLARO + (255,), anchor="lm")
    if titulo_der:
        fl = _f(estilo, 40)
        bb = d.textbbox((x1, ya), titulo_der, font=fl, anchor="rm")
        d.rounded_rectangle([bb[0] - 54, bb[1] - 10, bb[2] + 12, bb[3] + 10], radius=16, fill=(10, 16, 36, 210))
        d.rounded_rectangle([bb[0] - 42, ya - 12, bb[0] - 18, ya + 12], radius=4, fill=(255, 140, 50, 255))
        d.text((x1, ya), titulo_der, font=fl, fill=CLARO + (255,), anchor="rm")
    return img


# ================================================================ mapa 3D del inicio
_MAPA = {}


def _merc(lat):
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def _textura_relieve(carpeta: str) -> tuple:
    """Une las capas que baja `pipeline cuadros --relieve` en un mapa de relieve con color:
    mar oscuro según la profundidad, tierra según la altura y el sombreado, y bordes en blanco."""
    if carpeta in _MAPA:
        return _MAPA[carpeta]
    import json
    import numpy as np
    from PIL import ImageFilter
    from pathlib import Path
    c = Path(carpeta)
    meta = json.loads((c / "relieve.json").read_text())
    alt = np.asarray(Image.open(c / "relieve_altura.png").convert("L"), np.float32) / 255 * 3500
    mar = np.asarray(Image.open(c / "relieve_mar.png").convert("L"), np.float32) / 255
    som = np.asarray(Image.open(c / "relieve_sombra.png").convert("L"), np.float32) / 255
    tierra = np.asarray(Image.open(c / "relieve_tierra.png").convert("L"), np.float32) / 255 > 0.5
    hondo, bajo = np.array([5, 18, 40], np.float32), np.array([22, 84, 128], np.float32)
    agua = hondo + (bajo - hondo) * (mar[..., None] ** 2.2)
    paleta = [(0, (52, 104, 60)), (200, (96, 132, 66)), (700, (150, 140, 88)), (1600, (128, 98, 66)),
              (2800, (170, 150, 130)), (3500, (238, 234, 228))]
    xs = np.array([a for a, _ in paleta], np.float32)
    suelo = np.stack([np.interp(alt, xs, [col[k] for _, col in paleta]) for k in range(3)], -1)
    luz = np.clip(0.35 + 0.85 * som, 0.25, 1.15)[..., None]
    rgb = np.where(tierra[..., None], suelo * luz, agua)
    base = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
    for nombre, alfa in (("relieve_deptos.png", 70), ("relieve_pais.png", 235)):
        ruta = c / nombre
        if ruta.exists():
            m = Image.open(ruta).convert("RGBA").getchannel("A")
            if nombre == "relieve_pais.png":     # brillo suave alrededor del borde del país
                brillo = m.filter(ImageFilter.GaussianBlur(6)).point(lambda a: int(a * 0.9))
                capa = Image.new("RGBA", base.size, (150, 220, 255, 0))
                capa.putalpha(brillo)
                base.alpha_composite(capa)
            capa = Image.new("RGBA", base.size, (255, 255, 255, 0))
            capa.putalpha(m.point(lambda a: int(a * alfa / 255)))
            base.alpha_composite(capa)
    _MAPA[carpeta] = (base, meta["bbox"])
    return _MAPA[carpeta]


def _a_pixel(lon, lat, bbox, w, h):
    o, s, e, n = bbox
    return (lon - o) / (e - o) * w, (_merc(n) - _merc(lat)) / (_merc(n) - _merc(s)) * h


def _coefs(desde, hacia):
    """Coeficientes de PIL PERSPECTIVE: llevan cada punto de `hacia` (pantalla) a `desde` (textura)."""
    import numpy as np
    A, b = [], []
    for (X, Y), (x, y) in zip(desde, hacia):
        A.append([x, y, 1, 0, 0, 0, -X * x, -X * y]); b.append(X)
        A.append([0, 0, 0, x, y, 1, -Y * x, -Y * y]); b.append(Y)
    return np.linalg.solve(np.array(A, float), np.array(b, float)).tolist()


def mapa_3d(img: Image.Image, v: dict, t: float, dur: float, estilo: str):
    """Mapa de relieve real como una tarjeta inclinada flotando en el espacio: la cámara baja la inclinación
    y se acerca a la ciudad, que se marca con un pin y una etiqueta. Datos: SRTM y ETOPO1 (relieve),
    LSIB y GAUL (bordes), bajados con `python -m caribesat.pipeline cuadros`.
    v: {relieve: carpeta, lon, lat, nombre, subtitulo, zoom: 3.2}"""
    import numpy as np
    from PIL import ImageFilter
    base, bbox = _textura_relieve(v["relieve"])
    BW, BH = base.size
    puntos = v.get("puntos") or [{"lon": v["lon"], "lat": v["lat"], "nombre": v.get("nombre", ""),
                                 "subtitulo": v.get("subtitulo")}]
    lon_c = v.get("lon", sum(float(q["lon"]) for q in puntos) / len(puntos))
    lat_c = v.get("lat", sum(float(q["lat"]) for q in puntos) / len(puntos))
    px, py = _a_pixel(float(lon_c), float(lat_c), bbox, BW, BH)
    p = ease(min(1, max(0, (t - 0.2) / max(0.6, dur * 0.8))))
    zoom = 1 + (float(v.get("zoom", 3.2)) - 1) * p
    # ventana de la textura: del mapa completo a la ciudad
    cw, ch = BW / zoom, BH / zoom
    cx = BW / 2 + (px - BW / 2) * min(1, p * 1.3)
    cy = BH / 2 + (py - BH / 2) * min(1, p * 1.3)
    cx = min(max(cx, cw / 2), BW - cw / 2)
    cy = min(max(cy, ch / 2), BH - ch / 2)
    caja = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    TW = 1100
    TH = int(TW * BH / BW)
    tex = base.resize((TW, TH), Image.BICUBIC, box=caja)
    # cámara: tarjeta inclinada sobre el eje X que se va enderezando, con un leve giro
    incl = math.radians(58 - 30 * p)
    giro = math.radians(-6 + 6 * p)
    f = 1500.0
    ancho = 880 + 50 * p
    alto = ancho * TH / TW
    centro = (540, 900)
    esquinas = []
    for (u, w) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, y = u * ancho / 2, w * alto / 2
        x, y = x * math.cos(giro) - y * math.sin(giro), x * math.sin(giro) + y * math.cos(giro)
        yy, z = y * math.cos(incl), -y * math.sin(incl)
        esquinas.append((centro[0] + f * x / (f + z), centro[1] + f * yy / (f + z)))
    entra = ease(min(1, t / 0.6))
    if entra <= 0:
        return img
    # sombra y halo debajo de la tarjeta
    sombra = Image.new("L", img.size, 0)
    ImageDraw.Draw(sombra).polygon([(x + 10, y + 40) for x, y in esquinas], fill=int(170 * entra))
    sombra = sombra.filter(ImageFilter.GaussianBlur(28))
    negro = Image.new("RGBA", img.size, (0, 0, 0, 255))
    negro.putalpha(sombra)
    img.alpha_composite(negro)
    halo = Image.new("L", img.size, 0)
    ImageDraw.Draw(halo).polygon(esquinas, fill=int(90 * entra))
    halo = halo.filter(ImageFilter.GaussianBlur(40))
    azul = Image.new("RGBA", img.size, (90, 170, 255, 255))
    azul.putalpha(halo)
    img.alpha_composite(azul)
    coef = _coefs([(0, 0), (TW, 0), (TW, TH), (0, TH)], esquinas)
    proy = tex.transform(img.size, Image.PERSPECTIVE, coef, Image.BICUBIC)
    mascara = Image.new("L", img.size, 0)
    ImageDraw.Draw(mascara).polygon(esquinas, fill=int(255 * entra))
    proy.putalpha(mascara)
    img.alpha_composite(proy)
    d = ImageDraw.Draw(img)
    d.polygon(esquinas, outline=(255, 255, 255, int(120 * entra)), width=2)
    # los pines: la posición de cada ciudad en la textura, llevada a la pantalla
    inv = np.linalg.inv(np.array([[coef[0], coef[1], coef[2]], [coef[3], coef[4], coef[5]], [coef[6], coef[7], 1.0]]))
    varios = len(puntos) > 1
    inicio = v.get("inicio")
    intervalo = float(v.get("intervalo", 0.45))
    for k, q_ in enumerate(puntos):
        t_pin = float(q_["t"]) if "t" in q_ else (float(inicio) if inicio is not None else dur * (0.3 if varios else 0.45)) + intervalo * k
        if q_.get("recuadro"):                      # lugar fuera del mapa (p. ej. San Andrés): recuadro aparte
            _recuadro_isla(d, img, q_, t, t_pin, estilo, esquinas)
            d = ImageDraw.Draw(img)
            continue
        qx, qy = _a_pixel(float(q_["lon"]), float(q_["lat"]), bbox, BW, BH)
        tx, ty = (qx - caja[0]) / (caja[2] - caja[0]) * TW, (qy - caja[1]) / (caja[3] - caja[1]) * TH
        q = inv @ np.array([tx, ty, 1.0])
        sx, sy = q[0] / q[2], q[1] / q[2]
        pin = ease(min(1, max(0, (t - t_pin) / 0.6)))
        if pin <= 0:
            continue
        for j in range(2):
            fase = ((t * 0.9) + j * 0.5) % 1
            r = (10 if varios else 14) + (40 if varios else 60) * fase
            d.ellipse([sx - r, sy - r * 0.55, sx + r, sy + r * 0.55], outline=(255, 200, 80, int(220 * (1 - fase) * pin)), width=3)
        alto_pin = float(q_.get("alto", 70 + 40 * (k % 2) if varios else 150)) * pin
        d.line([(sx, sy), (sx, sy - alto_pin)], fill=(255, 255, 255, 230), width=3)
        d.ellipse([sx - 9, sy - 9, sx + 9, sy + 9], fill=(255, 200, 80, 255), outline=(255, 255, 255, 255), width=3)
        if pin > 0.6:
            a = int(255 * min(1, (pin - 0.6) / 0.4))
            nombre = q_.get("nombre", "").upper()
            if varios:
                fn = _f(estilo, 30)
                w = d.textlength(nombre, font=fn) + 28
                x0 = min(max(sx - w / 2 + float(q_.get("dx", 0)), 30), 1050 - w)
                y0 = sy - alto_pin - 50
                d.rounded_rectangle([x0, y0, x0 + w, y0 + 48], radius=12, fill=(8, 16, 34, int(a * 0.85)),
                                    outline=(110, 205, 255, a), width=2)
                d.text((x0 + 14, y0 + 24), nombre, font=fn, fill=(245, 247, 252, a), anchor="lm")
            else:
                fn = _f(estilo, 40)
                fs = _f(estilo, 26, "SemiBold")
                la, lo = float(q_["lat"]), float(q_["lon"])
                sub = q_.get("subtitulo") or f"{abs(la):.2f}° {'N' if la >= 0 else 'S'} · {abs(lo):.2f}° {'O' if lo < 0 else 'E'}".replace(".", ",")
                w = max(d.textlength(nombre, font=fn), d.textlength(sub, font=fs)) + 44
                x0 = min(max(sx - w / 2, 40), 1040 - w)
                y0 = sy - alto_pin - 96
                d.rounded_rectangle([x0, y0, x0 + w, y0 + 92], radius=14, fill=(8, 16, 34, int(a * 0.85)),
                                    outline=(110, 205, 255, a), width=2)
                d.text((x0 + 22, y0 + 32), nombre, font=fn, fill=(245, 247, 252, a), anchor="lm")
                d.text((x0 + 22, y0 + 70), sub, font=fs, fill=(110, 205, 255, a), anchor="lm")
    if v.get("credito"):
        fc = _f(estilo, 24, "SemiBold")
        d.text((1040, 1330), v["credito"], font=fc, fill=(200, 210, 230, int(200 * entra)), anchor="rd")
    return img


def _recuadro_isla(d, img, q_, t, t_pin, estilo, esquinas):
    """Recuadro con una isla para un lugar que no cabe en el mapa, unido al borde izquierdo de la tarjeta."""
    pin = ease(min(1, max(0, (t - t_pin) / 0.6)))
    if pin <= 0:
        return
    a = int(255 * pin)
    x0, y0, x1, y1 = 50, 1225, 320, 1420
    off = (1 - pin) * -120
    x0, x1 = x0 + off, x1 + off
    d.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(14, 70, 120, int(a * 0.92)), outline=(110, 205, 255, a), width=3)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 10
    isla = [(cx - 12, cy - 58), (cx + 14, cy - 40), (cx + 18, cy - 6), (cx + 10, cy + 40), (cx - 8, cy + 52), (cx - 18, cy + 10), (cx - 20, cy - 30)]
    d.polygon(isla, fill=(232, 204, 140, a), outline=(255, 240, 200, a))
    d.polygon([(x + (cx - x) * 0.25, y + (cy - y) * 0.25) for x, y in isla], fill=(110, 170, 90, a))
    for j in range(2):
        fase = ((t * 0.9) + j * 0.5) % 1
        r = 10 + 34 * fase
        d.ellipse([cx - r, cy - r * 0.55, cx + r, cy + r * 0.55], outline=(255, 200, 80, int(220 * (1 - fase) * pin)), width=3)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(255, 200, 80, a), outline=(255, 255, 255, a), width=3)
    fn = _f(estilo, 28)
    d.text((cx, y0 + 26), q_.get("nombre", "").upper(), font=fn, fill=(245, 247, 252, a), anchor="mm")
    # línea punteada hacia el mapa (esquina izquierda de arriba de la tarjeta)
    ex, ey = esquinas[3][0] + 60, esquinas[3][1] - 40
    sx0, sy0 = (x0 + x1) / 2 + 40, y0
    for k in range(10):
        f0, f1 = k / 10, k / 10 + 0.05
        d.line([(sx0 + (ex - sx0) * f0, sy0 + (ey - sy0) * f0), (sx0 + (ex - sx0) * f1, sy0 + (ey - sy0) * f1)],
               fill=(110, 205, 255, a), width=3)


# ================================================================ muñeco de año viejo
def _llamas(img: Image.Image, cx: float, base: float, ancho: float, alto: float, t: float, fuerza: float):
    """Llamas en capas (rojo, naranja, amarillo) que titilan; fuerza de 0 a 1."""
    if fuerza <= 0:
        return
    from PIL import ImageFilter
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for color, esc in (((230, 70, 30), 1.0), ((250, 150, 40), 0.72), ((255, 225, 110), 0.45)):
        pts = [(cx - ancho / 2 * esc, base)]
        n = 16
        for k in range(n + 1):
            x = cx - ancho / 2 * esc + ancho * esc * k / n
            forma = max(0.0, 1 - abs(k / n - 0.5) * 2) ** 0.8
            if k % 2:                                   # valles entre lenguas de fuego
                forma *= 0.55
            pico = alto * esc * fuerza * (0.6 + 0.4 * abs(math.sin(t * 7.3 + k * 1.7))) * forma
            pts.append((x, base - max(0, pico)))
        pts.append((cx + ancho / 2 * esc, base))
        d.polygon(pts, fill=color + (235,))
    capa = capa.filter(ImageFilter.GaussianBlur(3))
    img.alpha_composite(capa)
    d = ImageDraw.Draw(img)
    import random
    rnd = random.Random(int(t * 12))
    for _ in range(int(26 * fuerza)):                # chispas
        x = cx + rnd.uniform(-ancho * 0.6, ancho * 0.6)
        y = base - rnd.uniform(0.3, 1.5) * alto * fuerza
        r = rnd.uniform(2, 5)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 210, 90, 230))


def muneco(img: Image.Image, v: dict, t: float, dur: float, estilo: str):
    """Muñeco de año viejo sentado en una silla, hecho con ropa vieja rellena. Con fase "quemar", un reloj
    llega a las 12:00 y el muñeco arde."""
    d = ImageDraw.Draw(img)
    cx, piso = 540, 1340
    quemar = v.get("fase") == "quemar"
    entra = salto(min(1, t / 0.6))
    dy = (1 - entra) * 120
    p_fuego = ease(min(1, max(0, (t - dur * 0.35) / (dur * 0.4)))) if quemar else 0
    oscuro = int(150 * p_fuego)

    def tono(c):
        return tuple(max(0, x - oscuro) for x in c) + (255,)
    # silla
    d.rectangle([cx - 150, piso - 260 + dy, cx + 150, piso - 230 + dy], fill=(140, 90, 50, 255))
    for x in (cx - 140, cx + 120):
        d.rectangle([x, piso - 230 + dy, x + 20, piso + dy], fill=(120, 76, 42, 255))
    d.rectangle([cx - 150, piso - 520 + dy, cx - 125, piso - 230 + dy], fill=(120, 76, 42, 255))
    d.rectangle([cx + 125, piso - 520 + dy, cx + 150, piso - 230 + dy], fill=(120, 76, 42, 255))
    d.rectangle([cx - 150, piso - 520 + dy, cx + 150, piso - 490 + dy], fill=(140, 90, 50, 255))
    # pantalón y piernas
    d.rounded_rectangle([cx - 110, piso - 290 + dy, cx + 110, piso - 230 + dy], radius=20, fill=tono((60, 80, 130)))
    for s in (-1, 1):
        d.rounded_rectangle([cx + s * 70 - 40, piso - 270 + dy, cx + s * 70 + 40, piso - 30 + dy], radius=18, fill=tono((60, 80, 130)))
        d.ellipse([cx + s * 70 - 50, piso - 50 + dy, cx + s * 70 + 50, piso + dy], fill=tono((40, 30, 25)))
    # camisa a cuadros
    d.rounded_rectangle([cx - 120, piso - 560 + dy, cx + 120, piso - 270 + dy], radius=40, fill=tono((200, 60, 50)))
    for k in range(1, 6):
        x = cx - 120 + 40 * k
        d.line([(x, piso - 555 + dy), (x, piso - 275 + dy)], fill=tono((150, 40, 35)), width=8)
    for k in range(1, 7):
        y = piso - 560 + 41 * k + dy
        d.line([(cx - 115, y), (cx + 115, y)], fill=tono((150, 40, 35)), width=8)
    # brazos rellenos
    for s in (-1, 1):
        d.rounded_rectangle([cx + s * 120 - (40 if s > 0 else 50), piso - 540 + dy, cx + s * 120 + (50 if s > 0 else 40), piso - 330 + dy],
                            radius=30, fill=tono((200, 60, 50)))
        d.ellipse([cx + s * 125 - 30, piso - 360 + dy, cx + s * 125 + 30, piso - 300 + dy], fill=tono((214, 190, 140)))
    # cabeza de costal con cara cosida
    hx, hy = cx, piso - 640 + dy
    d.ellipse([hx - 95, hy - 100, hx + 95, hy + 95], fill=tono((214, 190, 140)), outline=tono((170, 140, 95)), width=5)
    for s in (-1, 1):
        d.line([(hx + s * 38 - 14, hy - 24), (hx + s * 38 + 14, hy - 4)], fill=tono((60, 40, 30)), width=7)
        d.line([(hx + s * 38 - 14, hy - 4), (hx + s * 38 + 14, hy - 24)], fill=tono((60, 40, 30)), width=7)
    d.arc([hx - 45, hy + 5, hx + 45, hy + 55], 20, 160, fill=tono((60, 40, 30)), width=7)
    for k in range(-2, 3):
        d.line([(hx + k * 18, hy + 38), (hx + k * 18, hy + 52)], fill=tono((60, 40, 30)), width=4)
    # sombrero
    d.ellipse([hx - 150, hy - 110, hx + 150, hy - 60], fill=tono((235, 220, 180)), outline=tono((60, 50, 40)), width=4)
    d.rounded_rectangle([hx - 80, hy - 190, hx + 80, hy - 80], radius=30, fill=tono((235, 220, 180)), outline=tono((60, 50, 40)), width=4)
    for k in range(3):
        d.line([(hx - 78, hy - 160 + k * 26), (hx + 78, hy - 160 + k * 26)], fill=tono((60, 50, 40)), width=6)
    # letrero con el año que se va
    if v.get("letrero"):
        f = _f(estilo, 46)
        w = d.textlength(v["letrero"], font=f) + 40
        d.rounded_rectangle([cx - w / 2, piso - 470 + dy, cx + w / 2, piso - 400 + dy], radius=10, fill=tono((250, 245, 230)),
                            outline=tono((60, 50, 40)), width=3)
        d.text((cx, piso - 435 + dy), v["letrero"], font=f, fill=tono((40, 30, 25)), anchor="mm")
    if quemar:
        _llamas(img, cx, piso + dy, 520, 900, t, p_fuego)
        # reloj que llega a las 12
        f = _f(estilo, 96)
        seg = max(0, 10 - int(t * 10 / max(0.1, dur * 0.35)))
        txt = "12:00" if p_fuego > 0 else f"11:59:{min(59, 50 + (10 - seg)):02d}"
        if p_fuego > 0:
            txt = "12:00"
        col = (255, 220, 90) if p_fuego > 0 else (245, 247, 252)
        d.rounded_rectangle([cx - 230, 290, cx + 230, 420], radius=26, fill=(10, 16, 36, 220), outline=col + (255,), width=3)
        d.text((cx, 355), txt, font=f, fill=col + (255,), anchor="mm")
    return img



# ================================================================ champán por el río
def barco_rio(img: Image.Image, v: dict, t: float, dur: float, estilo: str):
    """Un champán (la canoa grande con techo de palma de los bogas del Magdalena) que cruza la
    pantalla cargado de bultos, con dos bogas empujando con varas. Pensado para el fondo "rio".
    v: {pildora: texto opcional arriba, p. ej. "1540"}"""
    d = ImageDraw.Draw(img)
    p = min(1, t / max(1.0, dur))
    cx = -120 + 820 * p
    base = 1450 + 6 * math.sin(t * 2.4)
    balanceo = 0.02 * math.sin(t * 2.4)
    L, alto = 600, 80

    def r(x, y):                     # giro leve alrededor del centro del casco
        return (cx + x * math.cos(balanceo) - y * math.sin(balanceo), base + x * math.sin(balanceo) + y * math.cos(balanceo))
    # estela
    for j in range(5):
        a = int(150 - j * 28)
        d.arc([cx - L / 2 - 80 - j * 50, base - 10, cx - L / 2 + 20 - j * 50, base + 26], 200, 340,
              fill=(255, 230, 190, max(0, a)), width=4)
    # casco de madera
    casco = [r(-L / 2, -20), r(L / 2 + 40, -40), r(L / 2, 10), r(L / 2 - 40, alto - 30), r(-L / 2 + 30, alto - 30), r(-L / 2 - 20, 0)]
    d.polygon(casco, fill=(110, 64, 36, 255))
    d.line([r(-L / 2, -20), r(L / 2 + 40, -40)], fill=(160, 104, 60, 255), width=8)
    # techo de palma (bóveda)
    for k in range(3):
        y0 = -20 - k * 4
        d.chord([*r(-L / 2 + 90, y0 - 170), *r(L / 2 - 70, y0 + 60)], 180, 360, fill=(190 - k * 20, 150 - k * 18, 70, 255))
    for x in range(-L // 2 + 100, L // 2 - 80, 26):
        d.line([r(x, -30), r(x + 6, -120)], fill=(150, 112, 52, 200), width=3)
    # bultos de carga asomados
    for i, x in enumerate(range(-L // 2 + 120, L // 2 - 110, 70)):
        col = [(214, 190, 140), (190, 160, 110), (170, 120, 80)][i % 3]
        d.rounded_rectangle([*r(x, -70), *r(x + 58, -22)], radius=10, fill=col + (255,))
    # dos bogas con varas
    for bx, fase in ((L / 2 - 20, 0.0), (-L / 2 + 40, 1.4)):
        mov = math.sin(t * 2.2 + fase)
        hx, hy = r(bx, -40)
        d.line([(hx - 40 + 30 * mov, hy - 150), (hx + 60 + 30 * mov, hy + 120)], fill=(225, 190, 120, 255), width=7)  # vara
        d.line([(hx, hy), (hx - 4, hy - 46)], fill=(120, 76, 50, 255), width=18)                 # piernas
        d.rounded_rectangle([hx - 18, hy - 100, hx + 14, hy - 44], radius=10, fill=(245, 240, 228, 255))  # camisa
        d.line([(hx + 6, hy - 88), (hx - 30 + 30 * mov, hy - 108)], fill=(150, 96, 62, 255), width=10)   # brazo
        d.ellipse([hx - 17, hy - 134, hx + 15, hy - 102], fill=(150, 96, 62, 255))                # cabeza
        d.ellipse([hx - 34, hy - 132, hx + 32, hy - 118], fill=(232, 206, 140, 255))              # sombrero
        d.ellipse([hx - 16, hy - 150, hx + 14, hy - 122], fill=(232, 206, 140, 255))
    if v.get("marca_tiempo"):
        f = _f(estilo, 44)
        a = int(255 * min(1, max(0, (t - 0.4) / 0.5)))
        w = d.textlength(v["marca_tiempo"], font=f) + 56
        d.rounded_rectangle([540 - w / 2, 470, 540 + w / 2, 546], radius=38, fill=(250, 190, 70, a))
        d.text((540, 508), v["marca_tiempo"], font=f, fill=(40, 24, 50, a), anchor="mm")
    return img


# ================================================================ pueblo colonial
def pueblo_colonial(img: Image.Image, v: dict, t: float, dur: float, estilo: str):
    """Hilera de casas coloniales de colores con balcones de madera y tres iglesias frente al río,
    que aparecen una por una. Ilustración inspirada en la descripción de la UNESCO de Mompox
    (casas en hilera con tiendas abajo, balcones, tres plazas con su iglesia a lo largo del río)."""
    d = ImageDraw.Draw(img)
    suelo = 1390
    colores = [(236, 178, 72), (226, 120, 98), (120, 176, 200), (238, 214, 160), (150, 196, 130), (230, 150, 170),
               (240, 196, 110), (130, 160, 214)]
    casas = []
    x = 20
    i = 0
    while x < W - 20:
        w = 150 if i % 3 else 190
        casas.append((x, w, 230 + 40 * (i % 2), colores[i % len(colores)]))
        x += w + 6
        i += 1
    iglesias = {1: 1.0, 3: 1.25, 5: 1.0}           # posición en la hilera y escala de la torre
    n = len(casas)
    for k, (x, w, h, col) in enumerate(casas):
        p = salto((t - 0.25 - k * dur * 0.5 / n) / 0.45)
        if p <= 0:
            continue
        top = suelo - h * p
        if k in iglesias and p > 0.35:              # torre de iglesia detrás de la casa
            s = iglesias[k]
            tx = x + w / 2
            th = 330 * s * p
            d.rectangle([tx - 46 * s, suelo - h - th + 60, tx + 46 * s, suelo - h + 40], fill=(244, 206, 96, 255))
            d.rectangle([tx - 56 * s, suelo - h - th + 40, tx + 56 * s, suelo - h - th + 64], fill=(250, 236, 200, 255))
            d.arc([tx - 24 * s, suelo - h - th + 90, tx + 24 * s, suelo - h - th + 150], 180, 360, fill=(120, 80, 50, 255), width=6)
            d.rectangle([tx - 24 * s, suelo - h - th + 120, tx + 24 * s, suelo - h - th + 160], fill=(120, 80, 50, 255))
            d.polygon([(tx - 40 * s, suelo - h - th + 40), (tx, suelo - h - th - 40 * s), (tx + 40 * s, suelo - h - th + 40)],
                      fill=(220, 120, 80, 255))
            d.line([(tx, suelo - h - th - 40 * s), (tx, suelo - h - th - 90 * s)], fill=(250, 236, 200, 255), width=5)
            d.line([(tx - 16, suelo - h - th - 70 * s), (tx + 16, suelo - h - th - 70 * s)], fill=(250, 236, 200, 255), width=5)
        d.rectangle([x, top, x + w, suelo], fill=col + (255,))
        d.polygon([(x - 10, top), (x + w + 10, top), (x + w, top - 26), (x, top - 26)], fill=(176, 84, 56, 255))  # tejas
        # puerta en arco y ventanas
        pw = w * 0.32
        d.rectangle([x + w / 2 - pw / 2, suelo - 110, x + w / 2 + pw / 2, suelo], fill=(96, 60, 40, 255))
        d.ellipse([x + w / 2 - pw / 2, suelo - 140, x + w / 2 + pw / 2, suelo - 80], fill=(96, 60, 40, 255))
        if h * p > 180:
            by = top + 70
            d.rectangle([x + 16, by - 40, x + w - 16, by + 14], fill=(250, 240, 220, 120))
            d.rectangle([x + 10, by + 14, x + w - 10, by + 24], fill=(110, 70, 42, 255))           # balcón
            for bx in range(int(x + 16), int(x + w - 10), 16):
                d.line([(bx, by + 24), (bx, by + 58)], fill=(110, 70, 42, 255), width=4)
            d.line([(x + 10, by + 58), (x + w - 10, by + 58)], fill=(110, 70, 42, 255), width=5)
    # faroles que se encienden
    if t > dur * 0.6:
        a = int(255 * min(1, (t - dur * 0.6) / 0.6))
        for fx in range(120, W, 240):
            d.line([(fx, suelo + 10), (fx, suelo - 120)], fill=(40, 30, 36, 255), width=6)
            glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).ellipse([fx - 46, suelo - 170, fx + 46, suelo - 78], fill=(255, 210, 120, a // 2))
            from PIL import ImageFilter
            img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
            d = ImageDraw.Draw(img)
            d.ellipse([fx - 14, suelo - 138, fx + 14, suelo - 110], fill=(255, 226, 150, a))
    return img


# ================================================================ año nuevo: escenas ilustradas
def _sombra_texto(d, xy, txt, f, col, a=255, anchor="mm", sombra=8, borde=0):
    d.text((xy[0] + sombra * 0.6, xy[1] + sombra), txt, font=f, fill=(0, 0, 0, int(a * 0.4)), anchor=anchor)
    d.text(xy, txt, font=f, fill=col + (a,), anchor=anchor,
           **({"stroke_width": borde, "stroke_fill": (30, 22, 50, a)} if borde else {}))


def ano_nuevo(img, v, t, dur, estilo):
    """El año viejo se va hacia arriba y entra el nuevo con un estallido de confeti."""
    d = ImageDraw.Draw(img)
    f = _f(estilo, 230)
    cambio = 1.2
    p = ease(min(1, max(0, (t - cambio) / 0.7)))
    if p < 1:
        _sombra_texto(d, (540, 900 - 260 * p), v.get("de", ""), f, (200, 205, 225), int(255 * (1 - p)))
    if p > 0:
        _sombra_texto(d, (540, 900 + 260 * (1 - p)), v.get("a", ""), f, (250, 196, 80), int(255 * p))
    if t > cambio + 0.4:
        import random
        q = t - cambio - 0.4
        rnd = random.Random(7)
        cols = [(255, 200, 80), (255, 100, 130), (110, 205, 255), (130, 240, 150), (220, 150, 255)]
        for k in range(90):
            ang = rnd.uniform(0, 2 * math.pi)
            vel = rnd.uniform(300, 760)
            x = 540 + math.cos(ang) * vel * min(q, 1.4)
            y = 900 + math.sin(ang) * vel * min(q, 1.4) + 260 * q * q
            if y > 1420:
                continue
            w, h = rnd.uniform(10, 18), rnd.uniform(5, 9)
            gi = q * rnd.uniform(4, 9)
            pts = [(x + w * math.cos(gi + a) * (1 if i % 2 else 0.5), y + h * math.sin(gi + a)) for i, a in
                   enumerate((0, math.pi / 2, math.pi, 3 * math.pi / 2))]
            d.polygon(pts, fill=cols[k % len(cols)] + (230,))
    return img


def linea_tiempo(img, v, t, dur, estilo):
    """Línea de tiempo vertical: cada hito entra con su punto, su fecha y una línea de texto."""
    d = ImageDraw.Draw(img)
    hitos = v.get("hitos", [])
    n = max(1, len(hitos))
    y0, y1 = 620, 1300
    paso = (y1 - y0) / max(1, n - 1)
    largo = ease(min(1, t / max(0.8, dur * 0.85)))
    d.line([(250, y0), (250, y0 + (y1 - y0) * largo)], fill=(255, 255, 255, 170), width=6)
    fa, ft = _f(estilo, 66), _f(estilo, 46, "SemiBold")
    for k, h in enumerate(hitos):
        tk = k * dur * 0.8 / n + 0.2
        p = salto((t - tk) / 0.5)
        if p <= 0:
            continue
        y = y0 + paso * k
        r = 22 * p
        d.ellipse([250 - r - 8, y - r - 8, 250 + r + 8, y + r + 8], fill=(250, 196, 80, 90))
        d.ellipse([250 - r, y - r, 250 + r, y + r], fill=(250, 196, 80, 255), outline=(255, 255, 255, 255), width=4)
        x = 300 + (1 - p) * 120
        a = int(255 * min(1, p))
        _sombra_texto(d, (x, y - 34), h.get("cuando", ""), fa, (250, 196, 80), a, anchor="lm", sombra=5, borde=4)
        _sombra_texto(d, (x, y + 36), h.get("que", ""), ft, (245, 247, 252), a, anchor="lm", sombra=4, borde=4)
    return img


def puerta(img, v, t, dur, estilo):
    """Una puerta romana que se abre y deja salir la luz del año nuevo."""
    d = ImageDraw.Draw(img)
    cx, base, ancho, alto = 540, 1400, 440, 640
    top = base - alto
    entra = salto(min(1, t / 0.5))
    if entra <= 0:
        return img
    # marco de piedra con arco
    d.rectangle([cx - ancho / 2 - 50, top + 60, cx + ancho / 2 + 50, base], fill=(214, 200, 176, 255))
    d.ellipse([cx - ancho / 2 - 50, top - 170, cx + ancho / 2 + 50, top + 290], fill=(214, 200, 176, 255))
    for k in range(-3, 4):
        d.line([(cx + k * 70, top - 160 + abs(k) * 22), (cx + k * 60, top - 100 + abs(k) * 16)], fill=(180, 164, 140, 255), width=4)
    # hueco con luz
    abre = ease(min(1, max(0, (t - 0.5) / max(0.8, dur * 0.5))))
    luz = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(luz)
    dl.rectangle([cx - ancho / 2, top + 60, cx + ancho / 2, base], fill=(255, 236, 170, 255))
    dl.ellipse([cx - ancho / 2, top - 160, cx + ancho / 2, top + 280], fill=(255, 236, 170, 255))
    img.alpha_composite(luz)
    if abre > 0:
        from PIL import ImageFilter
        rayo = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(rayo).polygon([(cx - ancho / 2, base), (cx + ancho / 2, base), (cx + 420, 1700), (cx - 420, 1700)],
                                     fill=(255, 230, 160, int(150 * abre)))
        img.alpha_composite(rayo.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(img)
    # dos hojas de madera que giran hacia afuera
    for lado in (-1, 1):
        w = ancho / 2 * (1 - 0.85 * abre)
        x_bisagra = cx + lado * ancho / 2
        x_borde = x_bisagra - lado * w
        sesgo = 40 * abre
        pts = [(x_bisagra, top - 40), (x_borde, top - 40 + sesgo), (x_borde, base - sesgo), (x_bisagra, base)]
        d.polygon(pts, fill=(120, 70, 40, 255), outline=(80, 44, 26, 255))
        for k in range(1, 4):
            yy = top - 40 + (base - top + 40) * k / 4
            d.line([(x_bisagra, yy), (x_borde, yy + sesgo * (0.5 - k / 4))], fill=(86, 50, 30, 255), width=5)
    f = _f(estilo, 54)
    a = int(255 * ease(min(1, max(0, (t - dur * 0.5) / 0.6))))
    if a:
        _sombra_texto(d, (cx, top + 420), v.get("a", "2027"), f, (120, 70, 40), a, sombra=0)
    return img


def uvas(img, v, t, dur, estilo):
    """Racimo de doce uvas: cada una aparece con su número, como una campanada."""
    d = ImageDraw.Draw(img)
    pos = []
    filas = [4, 3, 3, 2]
    y = 720
    for i, n in enumerate(filas):
        for k in range(n):
            pos.append((540 + (k - (n - 1) / 2) * 116 + (i % 2) * 8, y))
        y += 112
    pos.append((540, y))
    pos = pos[:12]
    d.line([(540, 640), (560, 560), (620, 530)], fill=(110, 80, 50, 255), width=12)
    d.polygon([(560, 580), (680, 520), (720, 590), (620, 640)], fill=(90, 170, 90, 255))
    ventana = max(1.0, dur * 0.8)
    for k, (x, y) in enumerate(pos):
        tk = 0.3 + k * ventana / 12
        p = salto((t - tk) / 0.35)
        if p <= 0:
            continue
        r = 56 * p
        d.ellipse([x - r, y - r, x + r, y + r], fill=(122, 60, 140, 255), outline=(80, 30, 100, 255), width=3)
        d.ellipse([x - r * 0.55, y - r * 0.6, x - r * 0.1, y - r * 0.2], fill=(210, 170, 230, 200))
        if p > 0.8:
            d.text((x, y + 6), str(k + 1), font=_f(estilo, 40), fill=(255, 255, 255, 255), anchor="mm")
    hechas = sum(1 for k in range(12) if t >= 0.3 + k * ventana / 12)
    f = _f(estilo, 44)
    _sombra_texto(d, (540, 1250), f"{hechas} de 12", f, (250, 196, 80), 255 if hechas else 0, sombra=4, borde=5)
    return img


def maleta(img, v, t, dur, estilo):
    """Una cuadra vista desde arriba y una maleta que le da la vuelta, dejando su rastro."""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 260, 640, 820, 1200
    d.rounded_rectangle([x0 - 70, y0 - 70, x1 + 70, y1 + 70], radius=60, fill=(70, 74, 92, 230))   # calle
    d.rounded_rectangle([x0, y0, x1, y1], radius=24, fill=(120, 170, 110, 255))                    # manzana
    cols = [(236, 178, 72), (226, 120, 98), (120, 176, 200), (238, 214, 160), (230, 150, 170), (150, 196, 130)]
    for k in range(3):
        for j in range(3):
            hx, hy = x0 + 40 + k * 175, y0 + 40 + j * 175
            d.rectangle([hx, hy, hx + 130, hy + 130], fill=cols[(k + j * 2) % 6] + (255,))
            d.polygon([(hx - 8, hy + 30), (hx + 65, hy - 18), (hx + 138, hy + 30)], fill=(176, 84, 56, 255))
    # recorrido por la calle, en sentido horario
    m = 35
    pts = [(x0 - m, y0 - m), (x1 + m, y0 - m), (x1 + m, y1 + m), (x0 - m, y1 + m), (x0 - m, y0 - m)]
    tramos = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total = sum(tramos)
    p = ease(min(1, max(0, (t - 0.4) / max(1.0, dur * 0.8))))
    falta = total * p
    rastro = [pts[0]]
    pos = pts[0]
    for a, b, l in zip(pts, pts[1:], tramos):
        if falta <= 0:
            break
        q = min(1, falta / l)
        pos = (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)
        rastro.append(pos)
        falta -= l
    for a, b in zip(rastro, rastro[1:]):
        L = math.dist(a, b)
        for s in range(0, int(L), 26):
            f0, f1 = s / L, min(1, (s + 14) / L)
            d.line([(a[0] + (b[0] - a[0]) * f0, a[1] + (b[1] - a[1]) * f0), (a[0] + (b[0] - a[0]) * f1, a[1] + (b[1] - a[1]) * f1)],
                   fill=(250, 196, 80, 255), width=6)
    x, y = pos
    sal = 6 * abs(math.sin(t * 10))
    d.rounded_rectangle([x - 34, y - 52 - sal, x + 34, y + 12 - sal], radius=10, fill=(214, 74, 64, 255), outline=(150, 40, 36, 255), width=3)
    d.rounded_rectangle([x - 14, y - 66 - sal, x + 14, y - 50 - sal], radius=6, outline=(60, 40, 40, 255), width=5)
    d.line([(x - 34, y - 20 - sal), (x + 34, y - 20 - sal)], fill=(250, 220, 120, 255), width=5)
    if p >= 1:
        d.rounded_rectangle([290, 880, 790, 960], radius=40, fill=(30, 22, 50, 235))
        _sombra_texto(d, (540, 920), "¡Vuelta completa!", _f(estilo, 46), (250, 196, 80), sombra=0)
    # ropa interior amarilla: aparece al final, en un tendedero
    a = int(255 * ease(min(1, max(0, (t - dur * 0.62) / 0.5))))
    if a:
        y = 1290
        d.line([(200, y + 8), (880, y - 4)], fill=(240, 240, 240, a), width=4)
        for k, cx in enumerate((360, 720)):
            d.polygon([(cx - 95, y + 4), (cx + 95, y + 2), (cx + 66, y + 80), (cx + 14, y + 104), (cx - 14, y + 104), (cx - 66, y + 80)],
                      fill=(250, 210, 60, a), outline=(200, 150, 30, a))
            d.rectangle([cx - 10, y - 14, cx + 10, y + 18], fill=(230, 230, 230, a))
        _sombra_texto(d, (540, y - 60), "Ropa interior amarilla", _f(estilo, 40), (250, 210, 60), a, sombra=0, borde=5)
    return img


def papas(img, v, t, dur, estilo):
    """Tres papas debajo de la cama; en la mañana se saca una sin mirar y sale la que no está pelada."""
    d = ImageDraw.Draw(img)
    # cama
    d.rounded_rectangle([170, 760, 910, 960], radius=30, fill=(236, 236, 246, 255))
    d.rounded_rectangle([190, 740, 400, 800], radius=26, fill=(250, 250, 255, 255))
    d.rectangle([170, 940, 910, 990], fill=(130, 84, 54, 255))
    d.rectangle([170, 620, 210, 1290], fill=(110, 70, 44, 255))
    d.rectangle([870, 820, 910, 1290], fill=(110, 70, 44, 255))
    d.rectangle([210, 990, 870, 1290], fill=(30, 26, 44, 200))                       # sombra debajo
    tipos = [("pelada", (240, 224, 170), False), ("media", (210, 170, 110), True), ("entera", (170, 120, 70), True)]
    saca = ease(min(1, max(0, (t - dur * 0.5) / 1.2)))
    elegida = 2
    for k, (nombre, col, cascara) in enumerate(tipos):
        p = salto((t - 0.3 - k * 0.4) / 0.45)
        if p <= 0:
            continue
        cx, cy = 340 + k * 200, 1180
        if k == elegida:
            cx, cy = cx + (540 - cx) * saca, cy - 560 * saca
        r = 70 * p
        d.ellipse([cx - r * 1.15, cy - r * 0.8, cx + r * 1.15, cy + r * 0.8], fill=col + (255,))
        if nombre == "media":
            d.chord([cx - r * 1.15, cy - r * 0.8, cx + r * 1.15, cy + r * 0.8], 200, 340, fill=(240, 224, 170, 255))
        if cascara:
            for ox, oy in ((-30, -10), (20, 18), (35, -22)):
                d.ellipse([cx + ox * p - 5, cy + oy * p - 4, cx + ox * p + 5, cy + oy * p + 4], fill=(120, 80, 44, 255))
    # mano que la saca y destello
    if saca > 0.05:
        hx, hy = 540 + 40, 1180 - 560 * saca + 50
        d.rounded_rectangle([hx - 10, hy, hx + 70, hy + 60], radius=24, fill=(200, 150, 110, 255))
    if saca >= 1:
        for k in range(10):
            a = 2 * math.pi * k / 10 + t
            d.line([(540 + 100 * math.cos(a), 620 + 80 * math.sin(a)), (540 + 150 * math.cos(a), 620 + 120 * math.sin(a))],
                   fill=(250, 210, 90, 230), width=6)
        _sombra_texto(d, (540, 1380), "Sin pelar: ¡año con plata!", _f(estilo, 50), (250, 196, 80), sombra=4, borde=5)
    return img


# ================================================================ lluvia de estrellas
def _meteoro(d, x, y, ang, largo, ancho, a, col=(255, 255, 255)):
    """Raya de luz con la cabeza brillante y la cola que se desvanece."""
    n = 12
    for k in range(n):
        f0, f1 = k / n, (k + 1) / n
        x0, y0 = x - math.cos(ang) * largo * f0, y - math.sin(ang) * largo * f0
        x1, y1 = x - math.cos(ang) * largo * f1, y - math.sin(ang) * largo * f1
        d.line([(x0, y0), (x1, y1)], fill=col + (int(a * (1 - f0) ** 1.5),), width=max(1, int(ancho * (1 - f0 * 0.7))))
    d.ellipse([x - ancho, y - ancho, x + ancho, y + ancho], fill=(255, 255, 240, a))


def lluvia_meteoros(img, v, t, dur, estilo):
    """Meteoros que salen de un mismo punto del cielo (el radiante) y cruzan la pantalla."""
    import random
    d = ImageDraw.Draw(img)
    rx, ry = float(v.get("rx", 840)), float(v.get("ry", 660))
    # el radiante: un brillo suave
    from PIL import ImageFilter
    halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([rx - 60, ry - 60, rx + 60, ry + 60], fill=(140, 200, 255, 90))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(img)
    per = 1.0
    cols = [(255, 255, 255), (190, 225, 255), (255, 230, 180)]
    for k in range(int(t / 0.16) + 1):
        t0 = k * 0.16
        f = (t - t0) / per
        if f < 0 or f > 1:
            continue
        rnd = random.Random(k * 31 + 7)
        ang = math.radians(rnd.uniform(95, 200))                 # en abanico desde el radiante
        dist = rnd.uniform(60, 200) + 820 * f
        x, y = rx + math.cos(ang) * dist, ry + math.sin(ang) * dist
        a = int(255 * math.sin(math.pi * f))
        _meteoro(d, x, y, ang, 140 + 220 * f, 9 if k % 6 == 0 else 5, a, cols[k % 3])
    d.text((rx, ry - 80), "radiante", font=_f(estilo, 30), fill=(170, 210, 255, 220), anchor="mm")
    return img


def orbita_restos(img, v, t, dur, estilo):
    """El Sol, la órbita de la Tierra y la órbita alargada del asteroide con su estela de polvo;
    la Tierra avanza y cruza la estela."""
    d = ImageDraw.Draw(img)
    cx, cy = 540, 980
    from PIL import ImageFilter
    sol = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sol).ellipse([cx - 90, cy - 90, cx + 90, cy + 90], fill=(255, 200, 80, 160))
    img.alpha_composite(sol.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(255, 214, 110, 255))
    R = 300
    for k in range(90):                                         # órbita de la Tierra, punteada
        a0 = 2 * math.pi * k / 90
        d.arc([cx - R, cy - R, cx + R, cy + R], math.degrees(a0), math.degrees(a0) + 2, fill=(140, 170, 220, 200), width=3)
    # órbita del asteroide: elipse alargada inclinada, con polvo a lo largo
    ea, eb, inc = 430, 150, math.radians(-35)
    ex, ey = cx + 230 * math.cos(inc), cy + 230 * math.sin(inc)

    def pe(u):
        x, y = ea * math.cos(u), eb * math.sin(u)
        return ex + x * math.cos(inc) - y * math.sin(inc), ey + x * math.sin(inc) + y * math.cos(inc)
    import random
    rnd = random.Random(4)
    p = ease(min(1, t / 1.2))
    for k in range(380):
        u = rnd.uniform(0, 2 * math.pi)
        if rnd.random() > p:
            continue
        x, y = pe(u)
        x, y = x + rnd.gauss(0, 9), y + rnd.gauss(0, 9)
        r = rnd.choice([1.5, 2, 2.5])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(200, 170, 255, 190))
    ua = t * 0.5
    ax, ay = pe(ua)
    d.polygon([(ax - 14, ay - 6), (ax - 2, ay - 15), (ax + 14, ay - 4), (ax + 10, ay + 12), (ax - 8, ay + 13)], fill=(150, 140, 130, 255))
    f = _f(estilo, 30)
    d.text((ax + 22, ay - 30), "2003 EH1", font=f, fill=(210, 190, 255, 255))
    # la Tierra avanza hacia la estela
    ang = math.radians(150) + 0.35 * ease(min(1, t / max(1.0, dur * 0.8)))
    tx, ty = cx + R * math.cos(ang), cy + R * math.sin(ang)
    from . import vector as V
    V.tierra(img, tx, ty, 34)
    d = ImageDraw.Draw(img)
    d.text((tx, ty + 56), "Tierra", font=f, fill=(170, 210, 255, 255), anchor="mm")
    if t > dur * 0.6:                                           # destellos al cruzar
        a = int(255 * min(1, (t - dur * 0.6) / 0.4))
        for k in range(6):
            q = (t * 2 + k / 6) % 1
            _meteoro(d, tx - 40 + k * 14, ty - 60 - 50 * q, math.radians(60), 40, 3, int(a * (1 - q)))
    return img


def bola_fuego(img, v, t, dur, estilo):
    """El borde de la Tierra con su capa de aire; un granito entra, se enciende y deja una estela."""
    d = ImageDraw.Draw(img)
    from PIL import ImageFilter
    cx, cy, R = 540, 2350, 1250
    aire = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(aire).ellipse([cx - R - 60, cy - R - 60, cx + R + 60, cy + R + 60], fill=(90, 170, 255, 120))
    img.alpha_composite(aire.filter(ImageFilter.GaussianBlur(28)))
    d = ImageDraw.Draw(img)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(30, 70, 120, 255))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(150, 210, 255, 255), width=4)
    # la Costa vista desde arriba, en verde
    d.chord([cx - R + 200, cy - R + 20, cx + R - 300, cy + R], 225, 290, fill=(70, 130, 80, 255))
    p = min(1, t / max(1.0, dur * 0.75))
    x0, y0, x1, y1 = 980, 520, 300, 1180
    x, y = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
    caliente = max(0, (p - 0.35) / 0.65)
    ang = math.atan2(y1 - y0, x1 - x0)
    if caliente > 0:
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dg = ImageDraw.Draw(glow)
        r = 30 + 60 * caliente
        dg.ellipse([x - r, y - r, x + r, y + r], fill=(255, 170, 70, int(200 * caliente)))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
        d = ImageDraw.Draw(img)
        _meteoro(d, x, y, ang, 160 + 420 * caliente, int(6 + 10 * caliente), 255, (255, 220, 150))
    d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 250, 230, 255))
    f = _f(estilo, 34)
    if p < 0.35:
        d.text((x + 24, y - 40), "granito de polvo", font=f, fill=(230, 230, 250, 255))
    elif p > 0.55:
        a = int(255 * min(1, (p - 0.55) / 0.2))
        _sombra_texto(d, (540, 760), "¡Bola de fuego!", _f(estilo, 56), (255, 190, 90), a, sombra=4, borde=4)
    return img


def fecha_pico(img, v, t, dur, estilo):
    """Dos calendarios (domingo 3 y lunes 4 de enero) unidos por una flecha, y una luna menguante fina."""
    from . import vector as V
    d = ImageDraw.Draw(img)
    for k, (dia, sem) in enumerate((("3", "DOMINGO"), ("4", "LUNES"))):
        p = salto((t - 0.2 - k * 0.4) / 0.5)
        if p <= 0:
            continue
        cx = 330 + k * 420
        V.calendario(img, cx, 920, "ENE", dia, max(0.01, 1.4 * p))
        d = ImageDraw.Draw(img)
        _sombra_texto(d, (cx, 1110), sem, _f(estilo, 40), (245, 247, 252), int(255 * min(1, p)), sombra=3, borde=3)
    if t > 0.9:
        a = int(255 * min(1, (t - 0.9) / 0.4))
        d.line([(480, 920), (600, 920)], fill=(250, 196, 80, a), width=10)
        d.polygon([(600, 900), (632, 920), (600, 940)], fill=(250, 196, 80, a))
    if t > dur * 0.45:
        a = int(255 * min(1, (t - dur * 0.45) / 0.5))
        mx, my = 540, 1300
        luna = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(luna)
        dl.ellipse([mx - 60, my - 60, mx + 60, my + 60], fill=(245, 236, 200, a))
        dl.ellipse([mx - 38, my - 66, mx + 82, my + 54], fill=(0, 0, 0, 0))
        img.alpha_composite(luna)
        d = ImageDraw.Draw(img)
        _sombra_texto(d, (mx, my + 110), "Luna fina: casi no estorba", _f(estilo, 40), (245, 236, 200), a, sombra=3, borde=4)
    return img


def cielo_noreste(img, v, t, dur, estilo):
    """Playa de noche: el radiante asoma por el noreste y salen meteoros; una persona mira acostada en la arena."""
    import random
    d = ImageDraw.Draw(img)
    hor = 1320
    # mar y arena
    d.rectangle([0, hor, 1080, 1460], fill=(14, 30, 60, 255))
    for k in range(6):
        y = hor + 18 + k * 22
        d.line([(0, y + 4 * math.sin(t + k)), (1080, y - 4 * math.sin(t + k))], fill=(40, 70, 110, 160), width=2)
    d.rectangle([0, 1460, 1080, 1920], fill=(46, 42, 66, 255))
    for x0 in (60, 960):                                        # palmas en silueta
        d.line([(x0, 1500), (x0 + 30, 1180)], fill=(16, 16, 30, 255), width=14)
        for a in range(7):
            ang = math.pi * (-0.05 + a * 0.185)
            pts = [(x0 + 30 + 130 * math.cos(ang) * q, 1180 - 40 * math.sin(ang) * q + 70 * q * q) for q in (0, 0.33, 0.66, 1)]
            d.line(pts, fill=(16, 16, 30, 255), width=12, joint="curve")
    # brújula
    f = _f(estilo, 34)
    for lab, x in (("N", 360), ("NE", 720), ("E", 1020)):
        d.line([(x, hor - 12), (x, hor + 12)], fill=(200, 210, 230, 220), width=3)
        d.text((x, hor + 40), lab, font=f, fill=(200, 210, 230, 230), anchor="mm")
    # el radiante sube despacio sobre el noreste
    sube = ease(min(1, t / max(1.0, dur * 0.5)))
    rx, ry = 700, hor - 80 - 340 * sube
    from PIL import ImageFilter
    halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([rx - 70, ry - 70, rx + 70, ry + 70], fill=(150, 210, 255, int(160 * sube)))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(26)))
    d = ImageDraw.Draw(img)
    if sube > 0.3:
        for k in range(int(t / 0.22) + 1):
            f0 = (t - k * 0.22) / 0.8
            if f0 < 0 or f0 > 1:
                continue
            rnd = random.Random(k * 13 + 1)
            ang = rnd.uniform(math.pi * 1.05, math.pi * 1.95)          # hacia arriba, en abanico
            dist = 60 + 560 * f0
            x, y = rx + math.cos(ang) * dist, ry + math.sin(ang) * dist
            _meteoro(d, x, y, ang, 120 + 160 * f0, 6, int(255 * math.sin(math.pi * f0)))
    # persona acostada mirando
    px, py = 640, 1660
    d.ellipse([px - 120, py - 8, px + 140, py + 40], fill=(200, 80, 70, 255))            # toalla
    d.ellipse([px - 110, py - 26, px - 60, py + 18], fill=(150, 100, 70, 255))            # cabeza
    d.rounded_rectangle([px - 60, py - 18, px + 90, py + 18], radius=18, fill=(60, 120, 180, 255))
    d.line([(px + 90, py), (px + 150, py + 6)], fill=(150, 100, 70, 255), width=14)
    hora = v.get("hora")
    if hora:
        _sombra_texto(d, (540, 1790), hora, _f(estilo, 44), (250, 196, 80), sombra=3, borde=4)
    return img


# ================================================================ perihelio
def orbita_perihelio(img, v, t, dur, estilo):
    """Órbita de la Tierra (elipse exagerada a propósito, con aviso) con el Sol corrido a un lado;
    la Tierra llega al punto más cercano, que se marca como perihelio."""
    from PIL import ImageFilter
    from . import vector as V
    d = ImageDraw.Draw(img)
    cx, cy, a, b = 540, 980, 400, 300
    c = 150                                              # foco corrido (exagerado)
    sx, sy = cx - c, cy
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([sx - 130, sy - 130, sx + 130, sy + 130], fill=(255, 180, 70, 170))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(img)
    d.ellipse([sx - 70, sy - 70, sx + 70, sy + 70], fill=(255, 214, 110, 255))
    for k in range(120):                                  # órbita punteada
        a0 = 360 * k / 120
        d.arc([cx - a, cy - b, cx + a, cy + b], a0, a0 + 1.5, fill=(200, 190, 230, 210), width=4)
    # la Tierra va desde arriba a la derecha hasta el punto más cercano (a la izquierda del Sol)
    p = ease(min(1, t / max(1.0, dur * 0.7)))
    ang = math.radians(300 - 120 * p)                     # 300° -> 180°
    ex, ey = cx + a * math.cos(ang), cy - b * math.sin(ang)
    V.tierra(img, ex, ey, 44)
    d = ImageDraw.Draw(img)
    f = _f(estilo, 36)
    # afelio, al otro lado
    d.text((cx + a + 10, cy + 60), "julio", font=_f(estilo, 30, "SemiBold"), fill=(200, 190, 230, 230), anchor="mm")
    if p >= 1:
        q = (t * 1.2) % 1
        r = 60 + 60 * q
        d.ellipse([ex - r, ey - r, ex + r, ey + r], outline=(250, 196, 80, int(255 * (1 - q))), width=4)
        _sombra_texto(d, (ex + 40, ey - 110), "Perihelio", f, (250, 196, 80), sombra=3, borde=4)
        d.line([(ex + 44, ey), (sx - 70, sy)], fill=(250, 196, 80, 220), width=4)
    d.text((540, 1330), "Órbita exagerada para que se note", font=_f(estilo, 26, "SemiBold"), fill=(200, 190, 220, 200), anchor="mm")
    return img


def eje_inclinado(img, v, t, dur, estilo):
    """La Tierra con su eje inclinado; el Sol a la izquierda ilumina más el hemisferio sur."""
    from . import vector as V
    d = ImageDraw.Draw(img)
    cx, cy, r = 600, 980, 230
    # la Tierra con el lado de día hacia el Sol (a la izquierda): se dibuja aparte y se voltea
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    V.tierra(capa, W - cx, cy, r, sombra=0.55)
    img.alpha_composite(capa.transpose(Image.FLIP_LEFT_RIGHT))
    d = ImageDraw.Draw(img)
    inc = math.radians(23.4)
    p = ease(min(1, t / 0.8))
    l = (r + 110) * p
    # el polo norte se inclina hacia el lado contrario al Sol: invierno en el norte
    d.line([(cx + l * math.sin(inc), cy - l * math.cos(inc)), (cx - l * math.sin(inc), cy + l * math.cos(inc))],
           fill=(255, 255, 255, 230), width=6)
    # ecuador inclinado
    d.arc([cx - r, cy - r * 0.25, cx + r, cy + r * 0.25], 0, 180, fill=(255, 255, 255, 120), width=3)
    f = _f(estilo, 36)
    if t > 0.6:
        a = int(255 * min(1, (t - 0.6) / 0.5))
        _sombra_texto(d, (cx + 170, cy - r - 40), "23,4°", f, (250, 196, 80), a, sombra=3, borde=4)
        _sombra_texto(d, (cx, cy - r - 120), "Norte: invierno", _f(estilo, 40), (170, 210, 255), a, sombra=3, borde=4)
        _sombra_texto(d, (cx, cy + r + 90), "Sur: verano", _f(estilo, 40), (255, 190, 110), a, sombra=3, borde=4)
    for k in range(5):                                    # rayos del Sol desde la izquierda
        y = cy - 160 + k * 90 + 30
        x0 = 60 + 30 * ((t * 2 + k * 0.3) % 1)
        d.line([(x0, y), (x0 + 200, y + 30)], fill=(255, 200, 110, 200), width=5)
    return img
