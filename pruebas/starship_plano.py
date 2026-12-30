import sys, types, math
sys.path.insert(0, "/home/claude/caribe-sat")
iio = types.ModuleType("imageio"); iio.v2 = types.ModuleType("imageio.v2"); sys.modules["imageio"]=iio; sys.modules["imageio.v2"]=iio.v2
iff = types.ModuleType("imageio_ffmpeg"); iff.get_ffmpeg_exe=lambda:"ffmpeg"; sys.modules["imageio_ffmpeg"]=iff
from pathlib import Path
from PIL import Image, ImageDraw
from caribesat import plano as P
from caribesat.plano import Dibujo, EscenaPlano, W, H

CLAVES = {"starship", "spacex", "cohete", "cohetes", "propulsor", "nave", "torre", "brazos", "palillos", "avión", "espacio", "basura", "motores", "barato", "dos"}
ACERO = (200, 210, 222); GRIS = (120, 134, 156); FUEGO = (255, 150, 60)

def cohete(d, cx, base, alto_b=520, alto_n=380, ancho=110, nave=True, propulsor=True):
    """Propulsor abajo (base en y=base) y nave arriba."""
    x0, x1 = cx - ancho / 2, cx + ancho / 2
    top_b = base - alto_b
    if propulsor:
        d.relleno("rect", [x0, top_b, x1, base, 6], ACERO + (255,))
        d.rect(x0, top_b, x1, base, 4)
        for y in range(int(top_b) + 60, int(base), 90):
            d.linea([(x0, y), (x1, y)], 2)
        d.linea([(x0 - 14, top_b + 30), (x0, top_b + 30)], 3); d.linea([(x1, top_b + 30), (x1 + 14, top_b + 30)], 3)
    if nave:
        b = top_b - 6
        t = b - alto_n
        pts = [(x0, b), (x0, t + 110), (cx - ancho * 0.3, t + 30), (cx, t), (cx + ancho * 0.3, t + 30), (x1, t + 110), (x1, b), (x0, b)]
        d.relleno("poly", pts[:-1], ACERO + (255,))
        d.linea(pts, 4)
        d.linea([(x0 - 26, b - 40), (x0, b - 90)], 3); d.linea([(x1, b - 90), (x1 + 26, b - 40)], 3)
        d.linea([(x0 - 18, t + 150), (x0, t + 120)], 3); d.linea([(x1, t + 120), (x1 + 18, t + 150)], 3)
    return d

def llamas(img, cx, y, t, ancho=110, largo=180):
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(capa)
    for k in range(3):
        l = largo * (1 - 0.25 * k) * (0.85 + 0.15 * math.sin(t * 25 + k))
        w = ancho * (0.5 - 0.12 * k)
        col = [(255, 120, 40, 200), (255, 190, 80, 230), (255, 245, 210, 255)][k]
        dd.polygon([(cx - w, y), (cx + w, y), (cx, y + l)], fill=col)
    img.alpha_composite(capa.filter(P.ImageFilter.GaussianBlur(3)))
    return img

def torre(d, x, base, alto=900):
    d.relleno("rect", [x - 45, base - alto, x + 45, base, 4], (60, 78, 108, 255))
    d.rect(x - 45, base - alto, x + 45, base, 4)
    for y in range(int(base - alto), int(base), 70):
        d.linea([(x - 45, y), (x + 45, y + 70)], 2); d.linea([(x + 45, y), (x - 45, y + 70)], 2)
    return d

# 1. avión a la basura
def d_avion(t, dur):
    d = Dibujo()
    pts = [(170, 900), (560, 860), (640, 840), (700, 860), (640, 900), (560, 905), (170, 930), (170, 900)]
    d.relleno("poly", pts[:-1], ACERO + (255,)); d.linea(pts, 4)
    d.linea([(420, 880), (330, 760), (380, 760), (500, 875)], 4)
    d.linea([(420, 912), (330, 1020), (380, 1020), (500, 905)], 4)
    d.linea([(200, 900), (160, 820), (200, 820), (250, 895)], 4)
    # basurero
    tr = [(700, 1080), (930, 1080), (900, 1380), (730, 1380), (700, 1080)]
    d.relleno("poly", tr[:-1], GRIS + (255,)); d.linea(tr, 5)
    d.linea([(680, 1060), (950, 1060)], 6); d.linea([(780, 1060), (790, 1030), (840, 1030), (850, 1060)], 4)
    for x in (770, 815, 860): d.linea([(x, 1120), (x + 5, 1340)], 3)
    d.linea([(640, 960), (720, 1020)], 3); d.linea([(705, 990), (720, 1020), (690, 1025)], 3)
    return d

# 2. dos partes
def d_partes(t, dur):
    d = Dibujo(); cohete(d, 540, 1380)
    d.linea([(620, 1130), (720, 1130)], 3); d.linea([(620, 680), (720, 680)], 3)
    return d
def x_partes(img, t, dur):
    if t < dur * 0.4: return img
    dd = ImageDraw.Draw(img); a = int(255 * min(1, (t - dur * 0.4) / 0.4))
    dd.text((735, 680), "nave", font=P.F_MED, fill=P.AMBAR + (a,), anchor="lm")
    dd.text((735, 1130), "propulsor", font=P.F_MED, fill=P.AMBAR + (a,), anchor="lm")
    return img

# 3. 33 motores
def d_motores(t, dur):
    d = Dibujo()
    d.relleno("elipse", [240, 640, 840, 1240], (70, 84, 110, 255))
    d.elipse(540, 940, 300, 300, 5)
    pos = [(0, 0)] + [(85 * math.cos(2 * math.pi * k / 10), 85 * math.sin(2 * math.pi * k / 10)) for k in range(10)] \
        + [(220 * math.cos(2 * math.pi * k / 20), 220 * math.sin(2 * math.pi * k / 20)) for k in range(20)]
    pos = pos[:3] + pos[1:] if False else pos
    for k, (x, y) in enumerate(pos[:31]):
        d.elipse(540 + x, 940 + y, 32, 32, 3, n=24)
    for x, y in [(0, -150), (0, 150)]:
        d.elipse(540 + x, 940 + y, 32, 32, 3, n=24)
    return d
def x_motores(img, t, dur):
    p = (t - dur * 0.4) / (dur * 0.45)
    if p <= 0: return img
    n = int(min(33, p * 33))
    pos = [(0, 0)] + [(85 * math.cos(2 * math.pi * k / 10), 85 * math.sin(2 * math.pi * k / 10)) for k in range(10)] \
        + [(220 * math.cos(2 * math.pi * k / 20), 220 * math.sin(2 * math.pi * k / 20)) for k in range(20)] + [(0, -150), (0, 150)]
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(capa)
    for x, y in pos[:n]:
        dd.ellipse([540 + x - 30, 940 + y - 30, 540 + x + 30, 940 + y + 30], fill=FUEGO + (255,))
    img.alpha_composite(capa.filter(P.ImageFilter.GaussianBlur(6))); img.alpha_composite(capa)
    d2 = ImageDraw.Draw(img)
    d2.text((540, 1320), f"{n} encendidos", font=P.F_MED, fill=P.AMBAR + (255,), anchor="mm")
    return img

# 4. la torre atrapa el propulsor
def d_torre(t, dur):
    d = Dibujo(); torre(d, 330, 1400)
    return d
def x_torre(img, t, dur):
    p = P.ease(min(1, max(0, (t - dur * 0.3) / (dur * 0.5))))
    y_base = 440 + 220 * p
    d = Dibujo(); cohete(d, 560, y_base + 520, nave=False)
    P.pintar(img, d, 1, 1)
    if p < 0.98: llamas(img, 560, y_base + 520, t, largo=120)
    cerrado = p > 0.95
    dd = ImageDraw.Draw(img)
    ya = 690
    for s in (-1, 1):
        x_f = 560 + s * (60 if cerrado else 150)
        dd.line([(375, ya + s * 18), (x_f, ya + s * 18)], fill=P.CIAN + (255,), width=12)
    if cerrado:
        dd.text((560, 1290), "¡atrapado!", font=P.F_MED, fill=P.AMBAR + (255,), anchor="mm")
    return img

# 5. las dos partes
def d_doble(t, dur):
    d = Dibujo(); torre(d, 300, 1350, 800); torre(d, 700, 1350, 800)
    cohete(d, 450, 1200, alto_b=480, nave=False, ancho=100)
    cohete(d, 850, 1156, alto_b=0, alto_n=380, propulsor=False, ancho=100)
    return d
def x_doble(img, t, dur):
    if t < dur * 0.5: return img
    dd = ImageDraw.Draw(img); a = int(255 * min(1, (t - dur * 0.5) / 0.4))
    for x, txt in [(450, "propulsor ✓"), (850, "nave ✓")]:
        dd.text((x, 1390), txt.replace(" ✓", ""), font=P.F_TXT, fill=P.BLANCO + (a,), anchor="mm")
        dd.ellipse([x - 28, 1200 - 28 - 60, x + 28, 1200 + 28 - 60], fill=(7, 16, 36, a), outline=P.AMBAR + (a,), width=6)
        dd.line([(x - 13, 1140), (x - 3, 1152), (x + 15, 1128)], fill=P.AMBAR + (a,), width=7)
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
    d.elipse(540, 850, 150, 150, 4, ini=0.08, fin=0.92, n=60)
    d.linea([(540 + 150 * math.cos(0.5), 850 - 150 * math.sin(0.5)), (690, 800), (640, 760)], 4)
    cohete(d, 540, 960, alto_b=110, alto_n=100, ancho=36)
    return d
def x_cierre(img, t, dur):
    if t < dur * 0.5: return img
    dd = ImageDraw.Draw(img); a = int(255 * min(1, (t - dur * 0.5) / 0.4))
    dd.text((540, 1290), "Síguenos en @caribe.sat", font=P.F_MED, fill=P.AMBAR + (a,), anchor="mm")
    dd.text((540, 1370), "Ciencia y el Caribe, cada dos días", font=P.F_TXT, fill=P.TENUE + (a,), anchor="mm")
    return img

esc = [
  EscenaPlano(["Imagina que después de cada viaje en avión, lo botaran a la basura. Así funcionaron los cohetes durante décadas."], d_avion, "¿Botar el avión", "después de cada viaje?", None, claves=CLAVES),
  EscenaPlano(["Starship, de SpaceX, tiene dos partes: un propulsor gigante abajo y una nave arriba."], d_partes, "Starship tiene", "dos partes", x_partes, claves=CLAVES),
  EscenaPlano(["El propulsor empuja con 33 motores encendidos a la vez, y luego se suelta de la nave."], d_motores, "33 motores", "empujando a la vez", x_motores, claves=CLAVES),
  EscenaPlano(["Después regresa solo, y su torre lo atrapa con dos brazos, como unos palillos chinos."], d_torre, "La torre lo atrapa", "con dos brazos", x_torre, claves=CLAVES, trazo=0.25, color_ini=0.25),
  EscenaPlano(["Y este 22 de diciembre, por primera vez, atraparon las dos partes del mismo vuelo, también la nave que volvió del espacio."], d_doble, "Por primera vez:", "las dos partes", x_doble, claves=CLAVES),
  EscenaPlano(["Si un cohete se usa otra vez, como un avión, ir al espacio será más barato. ¿A dónde irías tú?"], d_cierre, "Usarlo otra vez,", "como un avión", x_cierre, claves=CLAVES, min_dur=4.0),
]
print(sum(len(f) for e in esc for f in e.frases), "caracteres")
ncfg = {"motor": "piper", "voz_piper": "es_AR-daniela-high", "velocidad": 1.05}
if len(sys.argv) > 1 and sys.argv[1] == "cuadros":
    for e in esc: e.dur = 6.0
    tiles = [P.cuadro(e, tt, "ciencia en tendencia", tt).convert("RGB").resize((240, 427)) for e in esc for tt in (1.5, 5.8)]
    out = Image.new("RGB", (240 * 6, 427 * 2))
    for k, im in enumerate(tiles): out.paste(im, ((k // 2) * 240, (k % 2) * 427))
    out.save("/home/claude/pruebas/starship_cuadros.png")
else:
    P.render(esc, Path("/home/claude/pruebas/out/plano/starship.mp4"), ncfg, seccion="ciencia en tendencia")
