import sys, types, math, time
sys.path.insert(0, "/home/claude/caribe-sat")
iio = types.ModuleType("imageio"); iio.v2 = types.ModuleType("imageio.v2"); sys.modules["imageio"]=iio; sys.modules["imageio.v2"]=iio.v2
iff = types.ModuleType("imageio_ffmpeg"); iff.get_ffmpeg_exe=lambda:"ffmpeg"; sys.modules["imageio_ffmpeg"]=iff
from pathlib import Path
from PIL import Image, ImageDraw
from caribesat import plano as P
from caribesat.plano import Dibujo, EscenaPlano, W, H

CLAVES = {"madera", "ventana", "transparente", "lignina", "celulosa", "aluminio", "linköping", "suecia", "plásticos", "luz", "comentarios"}
CAFE = (150, 100, 60); CAFE2 = (186, 132, 82); HOJA = (60, 140, 90)

def hexagono(d, cx, cy, r, sy=1.0, ancho=3):
    pts = [(cx + r * math.cos(math.pi / 3 * k + math.pi / 6), cy + r * sy * math.sin(math.pi / 3 * k + math.pi / 6)) for k in range(7)]
    d.linea(pts, ancho); return pts

# 1. árbol y tronco
def d_arbol(t, dur):
    d = Dibujo()
    d.relleno("rect", [470, 880, 610, 1230, 10], CAFE + (255,))
    d.rect(470, 880, 610, 1230, 4)
    for cx, cy, r in [(540, 760, 190), (400, 850, 130), (680, 850, 130)]:
        d.relleno("elipse", [cx - r, cy - r, cx + r, cy + r], HOJA + (255,))
        d.elipse(cx, cy, r, r, 4)
    d.linea([(300, 1230), (780, 1230)], 4)
    # tronco cortado con anillos
    d.relleno("elipse", [700, 1080, 900, 1200], CAFE2 + (255,))
    for k in (1.0, 0.7, 0.4, 0.15):
        d.elipse(800, 1140, 100 * k, 60 * k, 3, n=50)
    return d

# 2. ventana de madera con luz
def d_luz(t, dur):
    d = Dibujo()
    d.relleno("elipse", [130, 600, 290, 760], P.AMBAR + (255,))
    d.elipse(210, 680, 80, 80, 4)
    d.relleno("rect", [470, 640, 760, 1280, 12], (200, 225, 245, 110))
    d.rect(470, 640, 760, 1280, 6); d.rect(450, 620, 780, 1300, 4)
    d.linea([(615, 640), (615, 1280)], 3); d.linea([(470, 960), (760, 960)], 3)
    for k in range(5):
        y = 760 + k * 110
        d.linea([(290, 700 + k * 25), (470, y)], 3); d.linea([(760, y), (980, y + 40)], 3)
    return d

def x_luz(img, t, dur):
    if t < dur * 0.5: return img
    dd = ImageDraw.Draw(img); a = int(255 * min(1, (t - dur * 0.5) / 0.4))
    dd.text((615, 1370), "Linköping, Suecia", font=P.F_TXT, fill=P.BLANCO + (a,), anchor="mm")
    return img

# 3. baño químico: sale la lignina
def d_bano(t, dur):
    d = Dibujo()
    d.relleno("poly", [(330, 900), (750, 900), (730, 1290), (350, 1290)], (60, 150, 210, 110))
    d.linea([(310, 700), (330, 1300), (750, 1300), (770, 700)], 5)
    d.linea([(300, 700), (780, 700)], 3)
    for y in (800, 1000, 1200):
        d.linea([(745, y), (770, y)], 3)
    d.rect(430, 820, 650, 1160, 4)
    for y in range(860, 1160, 50):
        d.linea([(450, y), (630, y + 8)], 2)
    return d

def x_bano(img, t, dur):
    p = min(1, max(0, (t - dur * 0.35) / (dur * 0.5)))
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(capa)
    c = tuple(int(a + (b - a) * p) for a, b in zip(CAFE, (240, 240, 235)))
    dd.rounded_rectangle([432, 822, 648, 1158], radius=6, fill=c + (230,))
    for k in range(10):
        ph = (t * 0.6 + k * 0.13) % 1
        if p > 0.05:
            x = 470 + (k * 37) % 170; y = 1100 - ph * 420
            dd.ellipse([x - 9, y - 9, x + 9, y + 9], fill=CAFE2 + (int(200 * (1 - ph)),))
    img.alpha_composite(capa)
    if p > 0.3:
        d2 = ImageDraw.Draw(img)
        d2.text((540, 1380), "sale la lignina", font=P.F_TXT, fill=CAFE2 + (255,), anchor="mm")
        d2.text((540, 1440), "queda la celulosa", font=P.F_TXT, fill=P.BLANCO + (255,), anchor="mm")
    return img

# 4. celdas que se encogen
def d_celdas(t, dur):
    d = Dibujo()
    p = min(1, max(0, (t - dur * 0.45) / (dur * 0.4)))
    sy = 1 - 0.82 * P.ease(p)
    r = 62; cy0 = 1000
    for fila in range(4):
        for col in range(6):
            cx = 250 + col * r * 1.73 + (fila % 2) * r * 0.866
            cy = cy0 + (fila - 1.5) * r * 1.5 * sy
            pts = hexagono(d, cx, cy, r, sy, 3)
            d.relleno("poly", pts[:-1], (210, 230, 245, int(60 + 120 * p)))
    return d

def x_celdas(img, t, dur):
    p = min(1, max(0, (t - dur * 0.45) / (dur * 0.4)))
    if p < 0.95: return img
    dd = ImageDraw.Draw(img)
    dd.text((540, 1250), "lámina delgada y flexible", font=P.F_TXT, fill=P.AMBAR + (255,), anchor="mm")
    return img

# 5. barras de resistencia
BARRAS = [("plástico", 0.22, (150, 160, 180)), ("madera\ntransparente", 0.9, P.AMBAR), ("aluminio", 0.9, (180, 200, 220))]
def d_barras(t, dur):
    d = Dibujo()
    base = 1300
    d.linea([(140, base), (950, base)], 5)
    d.linea([(160, base), (160, 640)], 4)
    for k, (nom, v, col) in enumerate(BARRAS):
        x = 260 + k * 240
        h = 560 * v
        d.relleno("rect", [x, base - h, x + 150, base, 10], col + (255,))
        d.rect(x, base - h, x + 150, base, 4)
    return d

def x_barras(img, t, dur):
    dd = ImageDraw.Draw(img)
    for k, (nom, v, col) in enumerate(BARRAS):
        dd.multiline_text((335 + k * 240, 1380), nom, font=P.F_MARCA, fill=P.BLANCO + (255,), anchor="ma", align="center")
    dd.text((560, 600), "resistencia según su peso", font=P.F_MARCA, fill=P.TENUE + (255,), anchor="mm")
    return img

# 6. cierre
def d_cierre(t, dur):
    d = Dibujo()
    d.relleno("rect", [130, 640, 950, 1060, 50], (18, 44, 86, 235))
    d.linea([(180, 640), (900, 640)], 4); d.elipse(900, 690, 50, 50, 4, ini=0.75, fin=1.0, n=20)
    d.linea([(950, 690), (950, 1010)], 4); d.elipse(900, 1010, 50, 50, 4, ini=0.0, fin=0.25, n=20)
    d.linea([(900, 1060), (420, 1060), (330, 1170), (340, 1060), (180, 1060)], 4)
    d.elipse(180, 1010, 50, 50, 4, ini=0.25, fin=0.5, n=20)
    d.linea([(130, 1010), (130, 690)], 4); d.elipse(180, 690, 50, 50, 4, ini=0.5, fin=0.75, n=20)
    d.relleno("rect", [440, 720, 640, 980, 8], (200, 225, 245, 120))
    d.rect(440, 720, 640, 980, 5); d.linea([(540, 720), (540, 980)], 3); d.linea([(440, 850), (640, 850)], 3)
    return d

def x_cierre(img, t, dur):
    if t < dur * 0.5: return img
    dd = ImageDraw.Draw(img); a = int(255 * min(1, (t - dur * 0.5) / 0.4))
    dd.text((540, 1290), "Síguenos en @caribe.sat", font=P.F_MED, fill=P.AMBAR + (a,), anchor="mm")
    dd.text((540, 1370), "Ciencia y el Caribe, cada dos días", font=P.F_TXT, fill=P.TENUE + (a,), anchor="mm")
    return img

esc = [
  EscenaPlano(["¿Te imaginas una ventana hecha de madera?"], d_arbol, "Madera que", "deja pasar la luz", None, claves=CLAVES, min_dur=3.0),
  EscenaPlano(["En Suecia, la Universidad de Linköping creó una madera transparente."], d_luz, "Una madera", "transparente", x_luz, claves=CLAVES),
  EscenaPlano(["Primero le quitan la lignina, que le da el color café. Queda solo un esqueleto de celulosa."], d_bano, "Le quitan", "la lignina", x_bano, claves=CLAVES),
  EscenaPlano(["Al secarse, ese esqueleto se encoge solo y forma una lámina delgada, transparente y flexible."], d_celdas, "Se encoge sola", "al secarse", x_celdas, claves=CLAVES, trazo=0.35),
  EscenaPlano(["Para su peso, es tan resistente como el aluminio, y varias veces más que muchos plásticos."], d_barras, "Para su peso, tan fuerte", "como el aluminio", x_barras, claves=CLAVES),
  EscenaPlano(["Todavía es un experimento de laboratorio. ¿Para qué la usarías tú? Cuéntanos en los comentarios."], d_cierre, "¿Para qué", "la usarías tú?", x_cierre, claves=CLAVES, min_dur=4.0),
]
modo = sys.argv[1] if len(sys.argv) > 1 else "video"
print(sum(len(f) for e in esc for f in e.frases), "caracteres")
ncfg = {"motor": "piper", "voz_piper": "es_AR-daniela-high", "velocidad": 1.1}
if modo == "cuadros":
    for e in esc: e.dur = 6.0
    tiles = []
    for e in esc:
        for tt in (1.5, 5.8):
            tiles.append(P.cuadro(e, tt, "ciencia en tendencia", tt).convert("RGB").resize((240, 427)))
    out = Image.new("RGB", (240 * 6, 427 * 2))
    for k, im in enumerate(tiles): out.paste(im, ((k // 2) * 240, (k % 2) * 427))
    out.save("/home/claude/pruebas/madera_cuadros.png")
else:
    P.render(esc, Path("/home/claude/pruebas/out/plano/madera-transparente.mp4"), ncfg, seccion="ciencia en tendencia")
