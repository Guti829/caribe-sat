"""Curiosidades en los dos estilos nuevos, que se alternan reel a reel.

  plano   dibujos técnicos azules que se trazan solos y luego se colorean (caribesat/plano.py)
  vector  ilustración plana con degradados, cielo de noche y mar del Caribe (caribesat/vector.py)

Lee el mismo YAML de curiosidades/ (ver PLANTILLA.yaml). Claves opcionales por escena:
  titular: ["Primera línea", "línea clave"]   la segunda va en color
  dibujo: tierra | satelite | cohete | calendario | reciclar | avion
  mes / dia: para el dibujo calendario
  pildora / fecha / lugar: etiqueta dorada y línea de fecha y lugar (útil en noticias)
Tipos de escena: titulo, cifra, lista, comparacion, imagen, y dos nuevos:
  corte    una pieza abierta por la mitad, con capas (de abajo hacia arriba), flechas y etiquetas
           {tipo: corte, capas: [{nombre: "Concreto"}, {nombre: "Acero"}], flechas: dentro|fuera|arriba, agua: true}
  medida   número grande con su línea de medida  {tipo: medida, valor: 9, unidad: "m", etiqueta: "de punta a punta"}
  recorrido  la idea contada como un camino con paradas numeradas que un punto recorre
           {tipo: recorrido, paradas: ["El satélite", "La antena", "El servidor", "Tu celular"]}
  crecimiento  mapa ilustrado de una ciudad costera que se llena año a año según una serie
           {tipo: crecimiento, serie: [{anio: 1990, valor: 2.7}, ...], unidad: "km²", rio: true,
            etiqueta_mar: "Mar Caribe", etiqueta_rio: "Río Ranchería", nota: "Ilustración con datos del GHSL"}
  satelite_real  imágenes de satélite reales, animadas (las baja: python -m caribesat.pipeline cuadros)
           {tipo: satelite_real, modo: deslizar | pasar, fotos: {1990: ruta.png, 2024: ruta.png},
            construido: {1990: ghsl_1990.png, ...}, leyenda: "Construido", credito: "Landsat · NASA/USGS"}
  mapa_3d  mapa de relieve real como tarjeta inclinada que se acerca a la ciudad y la marca con un pin
           {tipo: mapa_3d, relieve: out/cuadros/riohacha, lon: -72.91, lat: 11.54, nombre: "Riohacha"}
           con varias ciudades: puntos: [{lon, lat, nombre}, ...] (se marcan una tras otra)
  muneco   muñeco de año viejo en su silla; con fase: quemar, el reloj llega a las 12:00 y arde
           {tipo: muneco, letrero: "2026", fase: armar | quemar}
Otras claves por escena:
  paso: "Captura"   tarjeta "2/4 Captura" que se llena paso a paso (el total son las escenas con paso)
  mascota: {expresion: feliz|sorprendida|pensando|guino, lado: derecha|izquierda, dice: "¿Y si…?"}
Claves del reel completo: serie ("Caribe por dentro", con número de episodio automático o fijo en
episodio), gancho (la pregunta o la frase "esto es lo que pasa cuando…" que abre el reel y el texto
de la publicación), sorpresa (un dato sorpresa que sale justo antes del cierre, con su propia escena)
y mascota: true (el personaje de CaribeSat se sorprende con el dato sorpresa y se despide en el cierre).
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

from . import extras as X
from . import plano as P
from . import vector as V
from .plano import Dibujo, EscenaPlano, W, H, ease, salto

ESTILOS = ("plano", "vector")


def _titular(v, c):
    if v.get("titular"):
        t = v["titular"]
        return (t[0], t[1] if len(t) > 1 else "")
    texto = v.get("texto") if v.get("tipo") == "titulo" else c["titulo"]
    pal = texto.split()
    corte = max(1, len(pal) // 2)
    return " ".join(pal[:corte]), " ".join(pal[corte:])


def _claves(c):
    out = set()
    for w in (c.get("titulo", "") + " " + " ".join(c.get("claves", []))).split():
        w = w.strip("¿?¡!.,:;\"'").lower()
        if len(w) > 4:
            out.add(w)
    return out



NARANJA = (250, 140, 50)


def _flechas(img, t, modo, x0, x1, y0, y1):
    """Flechas naranjas que empujan contra la pieza (dentro), salen (fuera) o suben (arriba)."""
    d = ImageDraw.Draw(img)
    n = 5
    ph = (t * 1.6) % 1
    for k in range(n):
        y = y0 + (y1 - y0) * (k + 0.5) / n
        for lado in (-1, 1):
            borde = x0 if lado < 0 else x1
            if modo == "arriba":
                if lado > 0:
                    continue
                x = x0 + (x1 - x0) * (k + 0.5) / n
                yb = y1 - ph * 60
                d.polygon([(x - 14, yb), (x + 14, yb), (x + 14, yb - 50), (x + 28, yb - 50), (x, yb - 82), (x - 28, yb - 50),
                           (x - 14, yb - 50)], fill=NARANJA + (235,))
                continue
            dentro = modo != "fuera"
            sgn = lado if dentro else -lado
            off = 40 + (1 - ph if dentro else ph) * 50
            xa = borde + lado * (off + 90)
            xb = borde + lado * off
            if not dentro:
                xa, xb = borde + lado * off, borde + lado * (off + 90)
            dirx = 1 if xb > xa else -1
            d.polygon([(xa, y - 11), (xb - dirx * 30, y - 11), (xb - dirx * 30, y - 24), (xb, y), (xb - dirx * 30, y + 24),
                       (xb - dirx * 30, y + 11), (xa, y + 11)], fill=NARANJA + (235,))


def _etiqueta(img, texto, x, y, xp, yp, t, estilo):
    """Etiqueta amarilla con línea hacia el punto (xp, yp)."""
    p = salto(t / 0.4)
    if p <= 0:
        return
    f = P.fuente(34) if estilo == "plano" else V.F_PILL
    d = ImageDraw.Draw(img)
    w = d.textlength(texto, font=f) + 44
    d.line([(xp, yp), (x, y)], fill=(250, 210, 70, 255), width=4)
    d.ellipse([xp - 8, yp - 8, xp + 8, yp + 8], fill=(250, 210, 70, 255))
    s = max(0.01, p)
    d.rounded_rectangle([x, y - 30 * s, x + w * s, y + 30 * s], radius=12, fill=(250, 210, 70, 255))
    if p > 0.7:
        d.text((x + w / 2, y), texto.upper(), font=f, fill=(30, 26, 10, 255), anchor="mm")


def _corte(img, v, t, dur, estilo):
    """Pieza abierta: cilindro cortado con capas de abajo hacia arriba."""
    capas = v.get("capas", [])[:4] or [{"nombre": ""}]
    x0, x1, y0, y1 = 330, 750, 700, 1330
    d = ImageDraw.Draw(img)
    if v.get("agua"):
        agua = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(agua).rectangle([60, 820, W - 60, y1 + 40], fill=(40, 140, 200, 90))
        img.alpha_composite(agua)
        d.line([(60, 820), (W - 60, 820)], fill=(150, 210, 245, 255), width=4)
    p = ease(min(1, t / (dur * 0.35)))
    paleta = [(120, 128, 142), (170, 120, 80), (90, 140, 200), (210, 190, 120)]
    alto = (y1 - y0) / len(capas)
    for i, cp in enumerate(capas):
        ya = y1 - (i + 1) * alto
        yb = y1 - i * alto
        if yb > y1 - (y1 - y0) * p + 1 and True:
            ya2 = max(ya, y1 - (y1 - y0) * p)
            col = tuple(cp.get("color", paleta[i % len(paleta)]))
            if estilo == "vector":
                V.metal(img, [(x0, ya2), (x1, ya2), (x1, yb), (x0, yb)], tuple(int(c * 0.55) for c in col), col, 0.35)
            else:
                d.rectangle([x0, ya2, x1, yb], fill=col + (200,))
                d.rectangle([x0, ya2, x1, yb], outline=P.CIAN + (255,), width=3)
    if p >= 1:
        cx = (x0 + x1) / 2
        d.ellipse([x0, y0 - 40, x1, y0 + 40], outline=(P.CIAN if estilo == "plano" else (220, 225, 235)) + (255,), width=4)
        if v.get("flechas"):
            _flechas(img, t, v["flechas"], x0, x1, y0 + 40, y1 - 20)
        for i, cp in enumerate(capas):
            if cp.get("nombre"):
                yc = y1 - (i + 0.5) * alto
                _etiqueta(img, cp["nombre"], 800 if i % 2 == 0 else 60, yc - 60 if i % 2 == 0 else yc + 60,
                          x1 - 30 if i % 2 == 0 else x0 + 30, yc, t - dur * 0.35 - 0.3 * i, estilo)


def _medida(img, v, t, dur, estilo, hay_dibujo=False):
    from .guion import num
    valor = float(v["valor"])
    dec = int(v.get("decimales", 0 if valor == int(valor) else 1))
    d = ImageDraw.Draw(img)
    y_lin = 1250 if hay_dibujo else 1080
    p = ease(min(1, max(0, (t - 0.3) / (dur * 0.45))))
    mitad = 380 * p
    col = (250, 210, 70, 255)
    if mitad > 2:
        d.line([(540 - mitad, y_lin), (540 + mitad, y_lin)], fill=col, width=8)
        for xx in (540 - mitad, 540 + mitad):
            d.line([(xx, y_lin - 34), (xx, y_lin + 34)], fill=col, width=8)
    f = (P.fuente(150) if hay_dibujo else P.fuente(240)) if estilo == "plano" else V.fuente(150 if hay_dibujo else 240)
    texto = f"{num(valor * p, dec)} {v.get('unidad', '')}".strip()
    final = f"{num(valor, dec)} {v.get('unidad', '')}".strip()
    while d.textlength(final, font=f) > 940 and f.size > 90:      # que el número quepa en la pantalla
        f = (P.fuente if estilo == "plano" else V.fuente)(f.size - 10)
    y_num = y_lin - (110 if hay_dibujo else 190)
    if p > 0:
        d.text((546, y_num + 8), texto, font=f, fill=(0, 0, 0, 140), anchor="mm")
        d.text((540, y_num), texto, font=f, fill=(250, 210, 70, 255), anchor="mm", stroke_width=6, stroke_fill=(20, 20, 30, 255))
    if v.get("etiqueta") and p >= 1:
        fe = P.F_TXT if estilo == "plano" else V.F_LUGAR
        d.text((540, y_lin + 70), v["etiqueta"], font=fe, fill=(230, 235, 245, 255), anchor="mm",
               stroke_width=6, stroke_fill=(30, 20, 46, 255))


def _serie(img, c, estilo):
    if not (c.get("serie") and c.get("episodio")):
        return
    d = ImageDraw.Draw(img)
    f = P.fuente(32) if estilo == "plano" else V.F_PILL
    nombre, num_ = c["serie"].upper(), f"#{c['episodio']}"
    w1, w2 = d.textlength(nombre, font=f), d.textlength(num_, font=f)
    w = w1 + w2 + 70
    x0 = 60 if estilo == "plano" else (W - w) / 2
    y = 165 if estilo == "plano" else 205
    d.rounded_rectangle([x0, y - 32, x0 + w, y + 32], radius=32, fill=(14, 20, 40, 235), outline=(255, 255, 255, 60), width=2)
    d.text((x0 + 26, y), nombre, font=f, fill=(245, 247, 252, 255), anchor="lm")
    d.text((x0 + 44 + w1, y), num_, font=f, fill=(250, 210, 70, 255), anchor="lm")


# ================================================================ estilo plano
def _p_cohete(d, cx, base, alto_b=520, alto_n=380, ancho=110):
    x0, x1 = cx - ancho / 2, cx + ancho / 2
    top_b = base - alto_b
    d.relleno("rect", [x0, top_b, x1, base, 6], (200, 210, 222, 255))
    d.rect(x0, top_b, x1, base, 4)
    for y in range(int(top_b) + 60, int(base), 90):
        d.linea([(x0, y), (x1, y)], 2)
    b, t = top_b - 6, top_b - 6 - alto_n
    pts = [(x0, b), (x0, t + 110), (cx - ancho * 0.3, t + 30), (cx, t), (cx + ancho * 0.3, t + 30), (x1, t + 110), (x1, b), (x0, b)]
    d.relleno("poly", pts[:-1], (200, 210, 222, 255))
    d.linea(pts, 4)


def _p_calendario(d, dia):
    x0, y0, cw, ch = 140, 700, 115, 120
    d.relleno("rect", [x0, y0 - 110, x0 + 7 * cw, y0 + 4 * ch, 22], (16, 38, 74, 230))
    d.rect(x0, y0 - 110, x0 + 7 * cw, y0 + 4 * ch, 4)
    d.linea([(x0, y0), (x0 + 7 * cw, y0)], 4)
    for i in range(1, 7):
        d.linea([(x0 + i * cw, y0), (x0 + i * cw, y0 + 4 * ch)], 2)
    for j in range(1, 4):
        d.linea([(x0, y0 + j * ch), (x0 + 7 * cw, y0 + j * ch)], 2)
    k = (int(dia) - 1) % 28
    cx, cy = x0 + (k % 7) * cw + cw / 2, y0 + (k // 7) * ch + ch / 2
    d.relleno("elipse", [cx - 50, cy - 50, cx + 50, cy + 50], P.AMBAR + (255,))
    d.elipse(cx, cy, 56, 56, 5, n=40)


def _p_dibujo(v):
    nombre = v.get("dibujo")
    if not nombre:
        return None

    def f(t, dur):
        d = Dibujo()
        if nombre == "tierra":
            P.tierra(d, 540, 1010, 250)
            d.elipse(540, 1010, 430, 130, 3, giro=-0.32)
            a = 2 * math.pi * (0.62 + max(0, t - dur * 0.42) / 6)
            x, y = 430 * math.cos(a), 130 * math.sin(a)
            c, s = math.cos(-0.32), math.sin(-0.32)
            P.satelite(d, 540 + x * c - y * s, 1010 + x * s + y * c, 0.55)
        elif nombre == "satelite":
            P.satelite(d, 540, 980 + 12 * math.sin(t * 2), 1.6)
        elif nombre == "cohete":
            _p_cohete(d, 540, 1380)
        elif nombre == "calendario":
            _p_calendario(d, v.get("dia", 1))
        elif nombre == "reciclar":
            for k in range(3):
                a0 = k * 2 * math.pi / 3
                d.elipse(540, 1000, 220, 220, 6, ini=a0 / (2 * math.pi) + 0.03, fin=a0 / (2 * math.pi) + 0.28, n=30)
        elif nombre == "avion":
            d.linea([(170, 900), (560, 860), (640, 840), (700, 860), (640, 900), (560, 905), (170, 930), (170, 900)], 4)
            d.linea([(420, 880), (330, 760), (380, 760), (500, 875)], 4)
            d.linea([(420, 912), (330, 1020), (380, 1020), (500, 905)], 4)
        return d
    return f


def _plano_escena(e, c, claves):
    v = e["visual"]
    tipo = v["tipo"]
    l1, l2 = _titular(v, c)
    dib = _p_dibujo(v)
    extra = None
    if tipo == "cifra":
        valor = float(v["valor"])
        dec = int(v.get("decimales", 0 if valor == int(valor) else 1))

        def extra(img, t, dur, valor=valor, dec=dec, v=v, hay_dibujo=bool(dib)):
            from .guion import num
            p = min(1, max(0, (t - 0.4) / (dur * 0.5)))
            d = ImageDraw.Draw(img)
            y = 1300 if hay_dibujo else 900
            d.text((W / 2, y), num(valor * ease(p), dec), font=P.F_GRANDE if not hay_dibujo else P.fuente(150),
                   fill=P.AMBAR + (255,), anchor="mm")
            d.text((W / 2, y + (150 if not hay_dibujo else 105)), v.get("unidad", ""), font=P.F_MED,
                   fill=P.BLANCO + (255,), anchor="mm")
            if v.get("etiqueta") and not hay_dibujo:
                d.text((W / 2, y + 230), v["etiqueta"], font=P.F_TXT, fill=P.TENUE + (255,), anchor="mm")
            return img
    elif tipo == "lista":
        items = v["items"][:4]

        def dib(t, dur, items=items):
            d = Dibujo()
            for i in range(len(items)):
                y = 700 + i * 170
                d.rect(150, y - 40, 230, y + 40, 4)
                d.linea([(165, y), (185, y + 25), (220, y - 30)], 6)
            return d

        def extra(img, t, dur, items=items):
            d = ImageDraw.Draw(img)
            vis = min(len(items), int(len(items) * t / max(dur * 0.6, 0.1)) + 1)
            for i, it in enumerate(items[:vis]):
                d.text((270, 700 + i * 170), it, font=P.F_TXT, fill=P.BLANCO + (255,), anchor="lm")
            return img
    elif tipo == "comparacion":
        items = v["items"][:4]
        mx = max(float(i["valor"]) for i in items) or 1

        def dib(t, dur, items=items, mx=mx):
            d = Dibujo()
            base = 1300
            d.linea([(140, base), (950, base)], 5)
            n = len(items)
            ancho = 700 / n
            for k, it in enumerate(items):
                x = 180 + k * ancho + ancho * 0.15
                h = 560 * float(it["valor"]) / mx
                d.relleno("rect", [x, base - h, x + ancho * 0.7, base, 10],
                          (P.AMBAR if k == n - 1 else (120, 170, 220)) + (255,))
                d.rect(x, base - h, x + ancho * 0.7, base, 4)
            return d

        def extra(img, t, dur, items=items, v=v):
            d = ImageDraw.Draw(img)
            n = len(items)
            ancho = 700 / n
            for k, it in enumerate(items):
                x = 180 + k * ancho + ancho * 0.5
                d.text((x, 1350), it["etiqueta"], font=P.F_MARCA, fill=P.BLANCO + (255,), anchor="ma")
            return img
    elif tipo == "imagen":
        from .curiosidad import _cargar_imagen
        foto = _cargar_imagen(v)
        lado = min(foto.size)
        foto = foto.crop(((foto.width - lado) // 2, (foto.height - lado) // 2, (foto.width + lado) // 2,
                          (foto.height + lado) // 2)).resize((800, 800))

        def extra(img, t, dur, foto=foto, v=v):
            z = 1 + 0.12 * t / max(dur, 1)
            c2 = int(800 / z)
            o = (800 - c2) // 2
            img.paste(foto.crop((o, o, o + c2, o + c2)).resize((800, 800)), (140, 560))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([136, 556, 944, 1364], radius=8, outline=P.CIAN + (255,), width=4)
            if v.get("credito"):
                d.text((944, 1380), f"Imagen: {v['credito']}", font=P.F_MARCA, fill=P.TENUE + (255,), anchor="ra")
            return img
    elif tipo == "corte":
        def extra(img, t, dur, v=v):
            _corte(img, v, t, dur, "plano")
            return img
    elif tipo == "medida":
        def extra(img, t, dur, v=v, hay=bool(dib)):
            _medida(img, v, t, dur, "plano", hay)
            return img
    elif tipo == "recorrido":
        def extra(img, t, dur, v=v):
            return X.recorrido(img, v["paradas"], t, dur, "plano")
    elif tipo == "crecimiento":
        def extra(img, t, dur, v=v):
            return X.crecimiento(img, v, t, dur, "plano")
    elif tipo == "satelite_real":
        def extra(img, t, dur, v=v):
            return X.satelite_real(img, v, t, dur, "plano")
    elif tipo == "mapa_3d":
        def extra(img, t, dur, v=v):
            return X.mapa_3d(img, v, t, dur, "plano")
    elif tipo == "muneco":
        def extra(img, t, dur, v=v):
            return X.muneco(img, v, t, dur, "plano")
    elif not dib and not v.get("mascota"):
        dib = _p_dibujo({"dibujo": "satelite"})
    return EscenaPlano([e["voz"]], dib, l1, l2, extra, claves=claves, min_dur=float(e.get("min_dur", 2.5)))


def _plano_cierre(c, claves):
    def dib(t, dur):
        d = Dibujo()
        d.relleno("rect", [130, 640, 950, 1060, 50], (18, 44, 86, 235))
        d.rect(130, 640, 950, 1060, 4)
        d.linea([(420, 1060), (330, 1170), (340, 1060)], 4)
        return d

    def extra(img, t, dur):
        d = ImageDraw.Draw(img)
        P.titular(img, "", "", t)
        lineas = _partir(d, c.get("pregunta", "¿Lo sabías?"), P.F_MED, 740)
        for i, ln in enumerate(lineas[:3]):
            d.text((540, 850 + (i - (len(lineas[:3]) - 1) / 2) * 70), ln, font=P.F_MED, fill=P.BLANCO + (255,), anchor="mm")
        if t > dur * 0.5:
            a = int(255 * min(1, (t - dur * 0.5) / 0.4))
            d.text((540, 1290), "Síguenos en @caribe.sat", font=P.F_MED, fill=P.AMBAR + (a,), anchor="mm")
            d.text((540, 1370), "Ciencia y el Caribe, cada día", font=P.F_TXT, fill=P.TENUE + (a,), anchor="mm")
        return img
    return EscenaPlano([c.get("cierre_voz") or c.get("pregunta", "")], dib, "", "", extra, claves=claves, min_dur=4.0)


def _partir(d, texto, font, ancho):
    out, ln = [], ""
    for w in texto.split():
        prueba = (ln + " " + w).strip()
        if d.textlength(prueba, font=font) > ancho and ln:
            out.append(ln)
            ln = w
        else:
            ln = prueba
    return out + ([ln] if ln else [])


# ================================================================ estilo vector
SUELO = 1600


def _v_dibujo(v):
    nombre = v.get("dibujo")

    def f(img, t, dur):
        if nombre == "tierra":
            V.orbita_punteada(img, 540, 960, 330, 330)
            V.tierra(img, 540, 960, 190)
            a = -math.pi / 2 + t * 1.2
            _v_satelite(img, 540 + 330 * math.cos(a), 960 + 330 * math.sin(a), 0.5)
        elif nombre == "satelite":
            _v_satelite(img, 540, 1000 + 14 * math.sin(t * 2), 1.4)
        elif nombre == "cohete":
            sube = ease(max(0, (t - dur * 0.4) / (dur * 0.6)))
            V.cohete(img, 540, SUELO - 300 * sube, llama=min(1, t / 0.6), t=t, escala=0.8)
        elif nombre == "calendario":
            p = salto(t / 0.5)
            if p > 0:
                V.calendario(img, 540, 1000, str(v.get("mes", "")).upper()[:3], v.get("dia", 1), max(0.01, p * 1.6))
        elif nombre == "reciclar":
            V.reciclar(img, 540, 1000, 180, t)
        elif nombre == "avion":
            V.avion(img, -300 + 840 * ease(min(1, t / (dur * 0.6))), 950, 1.0)
    return f if nombre else None


def _v_satelite(img, cx, cy, s=1.0):
    d = ImageDraw.Draw(img)
    for lado in (-1, 1):
        xa = cx + lado * 40 * s
        xb = cx + lado * 160 * s
        x0, x1 = min(xa, xb), max(xa, xb)
        V.metal(img, [(x0, cy - 36 * s), (x1, cy - 36 * s), (x1, cy + 36 * s), (x0, cy + 36 * s)],
                (30, 60, 130), (70, 120, 220), 0.4)
        for k in range(1, 4):
            x = x0 + (x1 - x0) * k / 4
            d.line([(x, cy - 36 * s), (x, cy + 36 * s)], fill=(20, 40, 90, 255), width=max(1, int(3 * s)))
    V.metal(img, [(cx - 40 * s, cy - 55 * s), (cx + 40 * s, cy - 55 * s), (cx + 40 * s, cy + 55 * s), (cx - 40 * s, cy + 55 * s)],
            (180, 150, 70), (250, 220, 130), 0.35)
    d.line([(cx, cy - 55 * s), (cx, cy - 95 * s)], fill=(200, 205, 215, 255), width=max(2, int(4 * s)))
    d.ellipse([cx - 12 * s, cy - 107 * s, cx + 12 * s, cy - 83 * s], fill=(220, 225, 235, 255))


def _vector_escena(e, c, claves):
    v = e["visual"]
    tipo = v["tipo"]
    l1, l2 = _titular(v, c)
    dib = _v_dibujo(v)
    extras = []
    if v.get("pildora") or v.get("fecha"):
        def ex_pill(img, t, dur, v=v):
            if v.get("pildora"):
                V.pildora(img, v["pildora"], 300, t)
            if v.get("fecha"):
                V.fecha_lugar(img, v["fecha"], v.get("lugar", ""), 400, t)
        extras.append(ex_pill)
        l1, l2 = "", ""
    if tipo == "cifra":
        valor = float(v["valor"])
        dec = int(v.get("decimales", 0 if valor == int(valor) else 1))

        def ex(img, t, dur, valor=valor, dec=dec, v=v, hay=bool(dib)):
            from .guion import num
            p = salto(t / 0.6)
            q = min(1, max(0, (t - 0.3) / (dur * 0.5)))
            d = ImageDraw.Draw(img)
            y = 1330 if hay else 920
            f = V.fuente(150 if hay else 240)
            if p > 0:
                d.text((W / 2 + 6, y + 8), num(valor * ease(q), dec), font=f, fill=(0, 0, 0, 110), anchor="mm")
                d.text((W / 2, y), num(valor * ease(q), dec), font=f, fill=V.AMBAR + (255,), anchor="mm")
                d.text((W / 2, y + (110 if hay else 160)), v.get("unidad", ""), font=V.F_FECHA, fill=V.BLANCO + (255,), anchor="mm")
                if v.get("etiqueta") and not hay:
                    d.text((W / 2, y + 240), v["etiqueta"], font=V.F_LUGAR, fill=V.TENUE + (255,), anchor="mm")
        extras.append(ex)
    elif tipo == "lista":
        items = v["items"][:4]

        def ex(img, t, dur, items=items):
            d = ImageDraw.Draw(img)
            for i, it in enumerate(items):
                t0 = i * dur * 0.6 / len(items)
                p = salto((t - t0) / 0.4)
                if p <= 0:
                    continue
                y = 680 + i * 160
                x = 140 - (1 - p) * 300
                d.rounded_rectangle([x, y - 58, x + 800, y + 58], radius=58, fill=(26, 34, 70, 235))
                d.ellipse([x + 18, y - 40, x + 98, y + 40], fill=V.VERDE + (255,))
                d.line([(x + 38, y), (x + 54, y + 18), (x + 82, y - 18)], fill=(255, 255, 255, 255), width=9)
                d.text((x + 125, y), it, font=V.F_TXT, fill=V.BLANCO + (255,), anchor="lm")
        extras.append(ex)
    elif tipo == "comparacion":
        items = v["items"][:4]
        mx = max(float(i["valor"]) for i in items) or 1

        destacada = next((k for k, it in enumerate(items) if it.get("destacar")), len(items) - 1)

        def ex(img, t, dur, items=items, mx=mx, destacada=destacada, v=v):
            from .guion import num
            d = ImageDraw.Draw(img)
            n = len(items)
            ancho = 760 / n
            p = ease(min(1, max(0, (t - 0.3) / (dur * 0.5))))
            for k, it in enumerate(items):
                x = 160 + k * ancho + ancho * 0.12
                h = 620 * float(it["valor"]) / mx * p
                col = (V.AMBAR, (250, 240, 200)) if k == destacada else ((70, 120, 220), (150, 190, 250))
                if h > 4:
                    V.metal(img, [(x, 1380 - h), (x + ancho * 0.76, 1380 - h), (x + ancho * 0.76, 1380), (x, 1380)],
                            col[0], col[1], 0.4)
                    valor = float(it["valor"]) * p
                    dec = 0 if float(it["valor"]) == int(float(it["valor"])) else 1
                    txt = f"{'+' if v.get('signo') else ''}{num(valor, dec)}{v.get('sufijo', '')}"
                    d.text((x + ancho * 0.38, 1380 - h - 18), txt, font=V.F_PILL,
                           fill=(V.AMBAR if k == destacada else V.BLANCO) + (255,), anchor="mb")
                d.text((x + ancho * 0.38, 1410), it["etiqueta"], font=V.F_MARCA, fill=V.BLANCO + (255,), anchor="ma")
        extras.append(ex)
    elif tipo == "imagen":
        from .curiosidad import _cargar_imagen
        foto = _cargar_imagen(v)
        lado = min(foto.size)
        foto = foto.crop(((foto.width - lado) // 2, (foto.height - lado) // 2, (foto.width + lado) // 2,
                          (foto.height + lado) // 2)).resize((760, 760))
        mask = Image.new("L", (760, 760), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, 760, 760], radius=40, fill=255)

        def ex(img, t, dur, foto=foto, mask=mask, v=v):
            p = salto(t / 0.5)
            if p <= 0:
                return
            d = ImageDraw.Draw(img)
            y0 = 560 + (1 - p) * 200
            d.rounded_rectangle([170, y0 + 14, 930, y0 + 774], radius=40, fill=(0, 0, 0, 110))
            img.paste(foto, (160, int(y0)), mask)
            if v.get("credito"):
                d.text((920, y0 + 790), f"Imagen: {v['credito']}", font=V.F_MARCA, fill=V.TENUE + (255,), anchor="ra")
        extras.append(ex)
    elif tipo == "corte":
        extras.append(lambda img, t, dur, v=v: _corte(img, v, t, dur, "vector"))
    elif tipo == "medida":
        extras.append(lambda img, t, dur, v=v, hay=bool(dib): _medida(img, v, t, dur, "vector", hay))
    elif tipo == "recorrido":
        extras.append(lambda img, t, dur, v=v: X.recorrido(img, v["paradas"], t, dur, "vector"))
    elif tipo == "crecimiento":
        extras.append(lambda img, t, dur, v=v: X.crecimiento(img, v, t, dur, "vector"))
    elif tipo == "satelite_real":
        extras.append(lambda img, t, dur, v=v: X.satelite_real(img, v, t, dur, "vector"))
    elif tipo == "mapa_3d":
        extras.append(lambda img, t, dur, v=v: X.mapa_3d(img, v, t, dur, "vector"))
    elif tipo == "muneco":
        extras.append(lambda img, t, dur, v=v: X.muneco(img, v, t, dur, "vector"))
    elif tipo in ("ano_nuevo", "linea_tiempo", "puerta", "uvas", "maleta", "papas",
                  "lluvia_meteoros", "orbita_restos", "bola_fuego", "fecha_pico", "cielo_noreste",
                  "orbita_perihelio", "eje_inclinado"):
        extras.append(lambda img, t, dur, v=v, f=getattr(X, tipo): f(img, v, t, dur, "vector"))
    elif tipo == "barco_rio":
        extras.append(lambda img, t, dur, v=v: X.barco_rio(img, v, t, dur, "vector"))
    elif tipo == "pueblo_colonial":
        extras.append(lambda img, t, dur, v=v: X.pueblo_colonial(img, v, t, dur, "vector"))
    elif not dib and not v.get("mascota"):
        dib = _v_dibujo({"dibujo": "satelite"})

    def extra(img, t, dur, extras=extras):
        for f in extras:
            f(img, t, dur)
        return img
    esc = EscenaPlano([e["voz"]], dib, l1, l2, extra, claves=claves, min_dur=float(e.get("min_dur", 2.5)))
    esc.color2 = V.VERDE if v.get("verde") else V.AMBAR
    return esc


def _vector_cierre(c, claves):
    def extra(img, t, dur):
        d = ImageDraw.Draw(img)
        lineas = _partir(d, c.get("pregunta", "¿Lo sabías?"), V.F_TIT, 900)
        for i, ln in enumerate(lineas[:3]):
            p = salto((t - 0.1 * i) / 0.45)
            if p > 0:
                d.text((540, 820 + i * 90 + (1 - p) * 30), ln, font=V.F_TIT, fill=V.BLANCO + (255,), anchor="mm")
        if t > dur * 0.45:
            if not c.get("mascota"):
                V.reciclar(img, 540, 1180, 70, t)
            a = int(255 * min(1, (t - dur * 0.45) / 0.4))
            d.text((540, 1330), "Síguenos en @caribe.sat", font=V.F_TXT, fill=V.AMBAR + (a,), anchor="mm")
            d.text((540, 1390), "Ciencia y el Caribe, cada día", font=V.F_LUGAR, fill=V.TENUE + (a,), anchor="mm")
        return img
    return EscenaPlano([c.get("cierre_voz") or c.get("pregunta", "")], None, "", "", extra, claves=claves, min_dur=4.0)


# ================================================================ dato sorpresa
def _rayos(img, t, col, cx=540, cy=980, r0=300, r1=470):
    d = ImageDraw.Draw(img)
    n = 16
    for k in range(n):
        a = 2 * math.pi * k / n + t * 0.4
        l = r0 + (r1 - r0) * (0.6 + 0.4 * math.sin(t * 5 + k))
        d.line([(cx + r0 * 0.7 * math.cos(a), cy + r0 * 0.7 * math.sin(a)), (cx + l * math.cos(a), cy + l * math.sin(a))],
               fill=col + (200,), width=6)


def _sorpresa(c, claves, estilo):
    voz = c.get("sorpresa_voz") or f"Y un dato sorpresa: {c['sorpresa']}"
    F = P.fuente(64) if estilo == "plano" else V.fuente(60)

    def extra(img, t, dur):
        p = salto(t / 0.5)
        if p <= 0:
            return img
        _rayos(img, t, (250, 210, 70) if estilo == "vector" else P.CIAN)
        d = ImageDraw.Draw(img)
        fp = P.fuente(40) if estilo == "plano" else V.F_PILL
        w = d.textlength("DATO SORPRESA", font=fp) + 60
        d.rounded_rectangle([540 - w / 2 * p, 600 - 36 * p, 540 + w / 2 * p, 600 + 36 * p], radius=36,
                            fill=(250, 210, 70, 255))
        if p > 0.7:
            d.text((540, 600), "DATO SORPRESA", font=fp, fill=(30, 26, 10, 255), anchor="mm")
        for tam in ((64, 60, 54, 48) if estilo == "plano" else (60, 54, 48)):
            F = P.fuente(tam) if estilo == "plano" else V.fuente(tam)
            lineas = _partir(d, c["sorpresa"], F, 820)
            if len(lineas) <= 5:
                break
        lineas = lineas[:6]
        alto_l = int(F.size * 1.32)
        alto = alto_l * len(lineas) + 70
        d.rounded_rectangle([90, 980 - alto / 2, 990, 980 + alto / 2], radius=36, fill=(10, 16, 36, 225),
                            outline=(250, 210, 70, 255), width=3)
        for i, ln in enumerate(lineas):
            q = salto((t - 0.25 - 0.12 * i) / 0.4)
            if q > 0:
                d.text((540, 980 + (i - (len(lineas) - 1) / 2) * alto_l + (1 - q) * 30), ln, font=F,
                       fill=(245, 247, 252, 255), anchor="mm")
        return img
    esc = EscenaPlano([voz], None, "", "", extra, claves=claves, min_dur=3.5)
    return esc


# ================================================================ entrada
def construir(c: dict, out_dir: Path, ncfg: dict, estilo: str = "plano", voz=None) -> dict:
    if estilo not in ESTILOS:
        raise ValueError(f"estilo desconocido: {estilo}")
    claves = _claves(c)
    c = dict(c)
    V.TEMA = c.get("fondo", "noche")
    if c.get("gancho") and c.get("escenas") and not c["escenas"][0]["visual"].get("titular"):
        e0 = dict(c["escenas"][0]); e0["visual"] = dict(e0["visual"])
        pal = c["gancho"].split()
        corte = max(1, len(pal) // 2)
        e0["visual"]["titular"] = [" ".join(pal[:corte]), " ".join(pal[corte:])]
        c["escenas"] = [e0] + list(c["escenas"][1:])
    if estilo == "plano":
        escenas = [_plano_escena(e, c, claves) for e in c["escenas"]]
        if c.get("sorpresa"):
            escenas.append(_sorpresa(c, claves, "plano"))
        escenas.append(_plano_cierre(c, claves))
        kw = {}
        cuadro = P.cuadro
    else:
        escenas = [_vector_escena(e, c, claves) for e in c["escenas"]]
        if c.get("sorpresa"):
            escenas.append(_sorpresa(c, claves, "vector"))
        escenas.append(_vector_cierre(c, claves))
        kw = {"cuadro_fn": V.cuadro, "sub_fn": V.subtitulo, "con_onda": False}
        cuadro = V.cuadro
    # contador de pasos, mascota y serie, encima de lo que ya dibuja cada escena
    pasos = [i for i, e in enumerate(c["escenas"]) if e["visual"].get("paso")]
    extras_de = {}
    for i, e in enumerate(c["escenas"]):
        v = e["visual"]
        if v.get("paso"):
            extras_de.setdefault(i, []).append(
                lambda img, t, dur, n=pasos.index(i) + 1, nom=v["paso"]: X.contador(
                    img, n, len(pasos), nom, t, estilo, y=520 if estilo == "plano" else 560))
        if v.get("mascota"):
            m = v["mascota"] if isinstance(v["mascota"], dict) else {}
            extras_de.setdefault(i, []).append(lambda img, t, dur, m=m: X.escena_mascota(img, m, t, dur, estilo))
    if c.get("mascota"):
        n = len(c["escenas"])
        if c.get("sorpresa"):
            extras_de.setdefault(n, []).append(lambda img, t, dur: X.escena_mascota(
                img, {"expresion": "sorprendida", "lado": "izquierda", "tamano": 0.8}, t, dur, estilo, y=1330))
        cierre = ({"x": 800, "tamano": 0.65}, 1165) if estilo == "plano" else ({"x": 540, "tamano": 0.8}, 1150)
        extras_de.setdefault(len(escenas) - 1, []).append(lambda img, t, dur: X.escena_mascota(
            img, {"expresion": "feliz", "saluda": True, **cierre[0]}, t, dur, estilo, y=cierre[1]))
    for i, esc in enumerate(escenas):
        previo = esc.extra

        def con_serie(img, t, dur, previo=previo, mas=tuple(extras_de.get(i, ()))):
            img = previo(img, t, dur) if previo else img
            for f in mas:
                img = f(img, t, dur) or img
            _serie(img, c, estilo)
            return img
        esc.extra = con_serie
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = P.render(escenas, out_dir / f"{c['id']}.mp4", ncfg, voz=voz,
                   seccion="curiosidades", **kw)
    e0 = escenas[0]
    e0.dur = e0.dur or 6.0
    portada = cuadro(e0, e0.dur * 0.95, "curiosidades", 5.0).convert("RGB")
    jpg = out_dir / f"{c['id']}.jpg"
    portada.save(jpg, "JPEG", quality=90)
    return {"mp4": mp4, "jpg": jpg, "estilo": estilo}
