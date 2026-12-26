"""Curiosidades en los dos estilos nuevos, que se alternan reel a reel.

  plano   dibujos técnicos azules que se trazan solos y luego se colorean (caribesat/plano.py)
  vector  ilustración plana con degradados, cielo de noche y mar del Caribe (caribesat/vector.py)

Lee el mismo YAML de curiosidades/ (ver PLANTILLA.yaml). Claves opcionales por escena:
  titular: ["Primera línea", "línea clave"]   la segunda va en color
  dibujo: tierra | satelite | cohete | calendario | reciclar | avion
  mes / dia: para el dibujo calendario
  pildora / fecha / lugar: etiqueta dorada y línea de fecha y lugar (útil en noticias)
Tipos de escena: titulo, cifra, lista, comparacion, imagen (los mismos de antes).
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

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
    elif not dib:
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
            d.text((540, 1370), "Ciencia y el Caribe, cada dos días", font=P.F_TXT, fill=P.TENUE + (a,), anchor="mm")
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

        def ex(img, t, dur, items=items, mx=mx):
            d = ImageDraw.Draw(img)
            n = len(items)
            ancho = 760 / n
            p = ease(min(1, max(0, (t - 0.3) / (dur * 0.5))))
            for k, it in enumerate(items):
                x = 160 + k * ancho + ancho * 0.12
                h = 620 * float(it["valor"]) / mx * p
                col = (V.AMBAR, (250, 240, 200)) if k == n - 1 else ((70, 120, 220), (150, 190, 250))
                if h > 4:
                    V.metal(img, [(x, 1380 - h), (x + ancho * 0.76, 1380 - h), (x + ancho * 0.76, 1380), (x, 1380)],
                            col[0], col[1], 0.4)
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
    elif not dib:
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
            V.reciclar(img, 540, 1180, 70, t)
            a = int(255 * min(1, (t - dur * 0.45) / 0.4))
            d.text((540, 1330), "Síguenos en @caribe.sat", font=V.F_TXT, fill=V.AMBAR + (a,), anchor="mm")
            d.text((540, 1390), "Ciencia y el Caribe, cada dos días", font=V.F_LUGAR, fill=V.TENUE + (a,), anchor="mm")
        return img
    return EscenaPlano([c.get("cierre_voz") or c.get("pregunta", "")], None, "", "", extra, claves=claves, min_dur=4.0)


# ================================================================ entrada
def construir(c: dict, out_dir: Path, ncfg: dict, estilo: str = "plano", voz=None) -> dict:
    if estilo not in ESTILOS:
        raise ValueError(f"estilo desconocido: {estilo}")
    claves = _claves(c)
    if estilo == "plano":
        escenas = [_plano_escena(e, c, claves) for e in c["escenas"]] + [_plano_cierre(c, claves)]
        kw = {}
        cuadro = P.cuadro
    else:
        escenas = [_vector_escena(e, c, claves) for e in c["escenas"]] + [_vector_cierre(c, claves)]
        kw = {"cuadro_fn": V.cuadro, "sub_fn": V.subtitulo, "con_onda": False}
        cuadro = V.cuadro
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = P.render(escenas, out_dir / f"{c['id']}.mp4", ncfg, voz=voz,
                   seccion="curiosidades", **kw)
    e0 = escenas[0]
    e0.dur = e0.dur or 6.0
    portada = cuadro(e0, e0.dur * 0.95, "curiosidades", 5.0).convert("RGB")
    jpg = out_dir / f"{c['id']}.jpg"
    portada.save(jpg, "JPEG", quality=90)
    return {"mp4": mp4, "jpg": jpg, "estilo": estilo}
