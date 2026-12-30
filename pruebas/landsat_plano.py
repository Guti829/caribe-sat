import sys, types, math, os, time
sys.path.insert(0, "/home/claude/caribe-sat")
iio = types.ModuleType("imageio"); iio.v2 = types.ModuleType("imageio.v2"); sys.modules["imageio"]=iio; sys.modules["imageio.v2"]=iio.v2
iff = types.ModuleType("imageio_ffmpeg"); iff.get_ffmpeg_exe=lambda:"ffmpeg"; sys.modules["imageio_ffmpeg"]=iff
from pathlib import Path
from PIL import ImageDraw
from caribesat import plano as P
from caribesat.plano import Dibujo, EscenaPlano, W, H

CLAVES = {"landsat", "tierra", "caribe", "ciudades", "satélite", "órbita", "espacio", "comentarios"}

# 1. órbita
def d_orbita(t, dur):
    d = Dibujo()
    P.tierra(d, 540, 1010, 250)
    d.elipse(540, 1010, 430, 130, 3, giro=-0.32)
    a = 2 * math.pi * (0.62 + max(0, t - dur * 0.42) / 6)
    x, y = 430 * math.cos(a), 130 * math.sin(a)
    c, s = math.cos(-0.32), math.sin(-0.32)
    P.satelite(d, 540 + x * c - y * s, 1010 + x * s + y * c, 0.55)
    return d

def x_reloj(img, t, dur):
    if t < dur * 0.45: return img
    dd = ImageDraw.Draw(img); p = min(1, (t - dur * 0.45) / 1.2)
    dd.arc([780, 1240, 960, 1420], -90, -90 + 360 * P.ease(p), fill=P.AMBAR + (255,), width=10)
    dd.text((870, 1330), str(int(99 * P.ease(p))), font=P.F_MED, fill=P.BLANCO + (255,), anchor="mm")
    dd.text((870, 1450), "minutos", font=P.F_MARCA, fill=P.TENUE + (255,), anchor="mm")
    return img

# 2. altura
def d_altura(t, dur):
    d = Dibujo()
    cx, cy, r = 540, 2480, 1220
    d.relleno("elipse", [cx - r - 40, cy - r - 40, cx + r + 40, cy + r + 40], (60, 150, 230, 70))
    d.relleno("elipse", [cx - r, cy - r, cx + r, cy + r], P.MAR + (255,))
    d.relleno("poly", [(120, 1330), (300, 1290), (420, 1300), (520, 1270), (600, 1300), (560, 1400), (100, 1420)], P.TIERRA + (255,))
    d.elipse(cx, cy, r, r, 5, ini=0.62, fin=0.88, n=120)
    d.elipse(cx, cy, r + 40, r + 40, 2, ini=0.64, fin=0.86, n=120)
    for y in range(1240, 700, -36):
        d.linea([(380, y), (380, y - 18)], 4)
    for y in range(1240, 690, -110):
        d.linea([(352, y), (408, y)], 3)
    P.satelite(d, 380, 600, 0.75)
    return d

def x_705(img, t, dur):
    p = min(1, max(0, (t - 0.5) / (dur * 0.5)))
    dd = ImageDraw.Draw(img)
    dd.text((720, 900), str(int(705 * P.ease(p))), font=P.F_GRANDE, fill=P.AMBAR + (255,), anchor="mm")
    dd.text((720, 1050), "kilómetros", font=P.F_MED, fill=P.BLANCO + (255,), anchor="mm")
    return img

# 3. calendario
X0, Y0, CW, CH = 140, 700, 115, 120
def d_cal(t, dur):
    d = Dibujo()
    d.relleno("rect", [X0, Y0 - 110, X0 + 7 * CW, Y0 + 4 * CH, 22], (16, 38, 74, 230))
    d.rect(X0, Y0 - 110, X0 + 7 * CW, Y0 + 4 * CH, 4)
    d.linea([(X0, Y0), (X0 + 7 * CW, Y0)], 4)
    for k in (2, 5):
        d.linea([(X0 + k * CW + 30, Y0 - 140), (X0 + k * CW + 30, Y0 - 80)], 6)
    for i in range(1, 7): d.linea([(X0 + i * CW, Y0), (X0 + i * CW, Y0 + 4 * CH)], 2)
    for j in range(1, 4): d.linea([(X0, Y0 + j * CH), (X0 + 7 * CW, Y0 + j * CH)], 2)
    return d

def x_cal(img, t, dur):
    dd = ImageDraw.Draw(img)
    if t > 0.3:
        dd.text((X0 + 3.5 * CW, Y0 - 52), "Pasos de Landsat", font=P.F_TXT, fill=P.BLANCO + (255,), anchor="mm")
    hoy = int(min(16, max(0, (t - dur * 0.35) / (dur * 0.45) * 16)))
    for k in range(28):
        i, j = k % 7, k // 7
        x, y = X0 + i * CW + CW / 2, Y0 + j * CH + CH / 2
        if k < hoy:
            dd.rounded_rectangle([x - 50, y - 52, x + 50, y + 52], radius=14, fill=(40, 90, 150, 200))
        col = P.BLANCO if k < hoy else P.TENUE
        if t > dur * 0.3:
            dd.text((x, y), str(k + 1), font=P.F_TXT, fill=col + (255,), anchor="mm")
    if hoy >= 16:
        x, y = X0 + 1 * CW + CW / 2, Y0 + 2 * CH + CH / 2
        dd.ellipse([x - 62, y - 62, x + 62, y + 62], outline=P.AMBAR + (255,), width=8)
        dd.text((X0 + 3.5 * CW, Y0 + 4 * CH + 70), "el día 16 vuelve a pasar por aquí", font=P.F_TXT, fill=P.AMBAR + (255,), anchor="mm")
    return img

# 4. línea de tiempo y ciudad
ANIOS = [1972, 1985, 2000, 2013, 2026]
def d_tiempo(t, dur):
    d = Dibujo()
    y = 1300
    d.linea([(110, y), (970, y)], 5)
    for k, a in enumerate(ANIOS):
        x = 140 + k * 200
        d.linea([(x, y - 18), (x, y + 18)], 4)
        d.textos.append((x, y + 60, str(a), P.F_TXT, P.BLANCO, "mm"))
    # ciudad que crece de izquierda a derecha
    alturas = [60, 90, 70, 140, 120, 200, 170, 260, 220, 330, 280, 360]
    for k, h in enumerate(alturas):
        x = 120 + k * 72
        d.relleno("rect", [x, y - 30 - h, x + 58, y - 30, 4], (36 + k * 6, 92 + k * 4, 150, 255))
        d.rect(x, y - 30 - h, x + 58, y - 30, 3)
        for v in range(y - 30 - h + 24, y - 40, 40):
            d.linea([(x + 14, v), (x + 44, v)], 2)
    return d

# 5. cierre
def d_cierre(t, dur):
    d = Dibujo()
    d.relleno("rect", [130, 640, 950, 1060, 50], (18, 44, 86, 235))
    d.linea([(180, 640), (900, 640)], 4); d.elipse(900, 690, 50, 50, 4, ini=0.75, fin=1.0, n=20)
    d.linea([(950, 690), (950, 1010)], 4); d.elipse(900, 1010, 50, 50, 4, ini=0.0, fin=0.25, n=20)
    d.linea([(900, 1060), (420, 1060), (330, 1170), (340, 1060), (180, 1060)], 4)
    d.elipse(180, 1010, 50, 50, 4, ini=0.25, fin=0.5, n=20)
    d.linea([(130, 1010), (130, 690)], 4); d.elipse(180, 690, 50, 50, 4, ini=0.5, fin=0.75, n=20)
    # pin
    d.relleno("poly", [(540, 990), (470, 870), (470, 810), (540, 760), (610, 810), (610, 870)], P.ROJO + (255,))
    d.linea([(540, 990), (470, 870), (470, 810), (540, 760), (610, 810), (610, 870), (540, 990)], 4)
    d.elipse(540, 830, 26, 26, 4, n=30)
    return d

def x_cierre(img, t, dur):
    if t < dur * 0.5: return img
    dd = ImageDraw.Draw(img); a = int(255 * min(1, (t - dur * 0.5) / 0.4))
    dd.text((540, 1290), "Síguenos en @caribe.sat", font=P.F_MED, fill=P.AMBAR + (a,), anchor="mm")
    dd.text((540, 1370), "Ciencia y el Caribe, cada dos días", font=P.F_TXT, fill=P.TENUE + (a,), anchor="mm")
    return img

esc = [
  EscenaPlano(["¿Sabías que un satélite le da la vuelta a la Tierra en menos de dos horas?"], d_orbita, "Una vuelta a la Tierra", "en 99 minutos", x_reloj, claves=CLAVES),
  EscenaPlano(["Landsat 9 vuela a 705 kilómetros de altura y completa una órbita cada 99 minutos."], d_altura, "Landsat 9 vuela a", "705 km de altura", x_705, claves=CLAVES),
  EscenaPlano(["Cada 16 días vuelve a pasar por el mismo lugar, así que puede ver cómo cambia."], d_cal, "Vuelve al mismo lugar", "cada 16 días", x_cal, claves=CLAVES),
  EscenaPlano(["Los satélites Landsat toman imágenes desde 1972. Con ellas vemos cómo crecen nuestras ciudades."], d_tiempo, "Imágenes del Caribe", "desde 1972", None, claves=CLAVES, trazo=0.6, color_ini=0.55),
  EscenaPlano(["¿Qué lugar del Caribe quieres ver desde el espacio? Cuéntanos en los comentarios."], d_cierre, "¿Qué lugar del Caribe", "quieres ver?", x_cierre, claves=CLAVES, min_dur=4.0),
]
modo = sys.argv[1] if len(sys.argv) > 1 else "video"
ncfg = {"motor": "piper", "voz_piper": "es_AR-daniela-high", "velocidad": 1.1}
if modo == "cuadros":
    for e in esc: e.dur = 6.0
    from PIL import Image
    tiles = []
    for e in esc:
        for tt in (1.5, 5.5):
            im = P.cuadro(e, tt, "curiosidades", tt)
            tiles.append(im.convert("RGB").resize((270, 480)))
    out = Image.new("RGB", (270 * 5, 480 * 2))
    for k, im in enumerate(tiles): out.paste(im, ((k // 2) * 270, (k % 2) * 480))
    out.save("/home/claude/pruebas/plano_cuadros.png")
else:
    t0 = time.time()
    P.render(esc, Path("/home/claude/pruebas/out/plano/landsat-plano.mp4"), ncfg)
    print(round(time.time() - t0), "s")
