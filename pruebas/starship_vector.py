import sys, types, math
sys.path.insert(0, "/home/claude/caribe-sat")
iio = types.ModuleType("imageio"); iio.v2 = types.ModuleType("imageio.v2"); sys.modules["imageio"]=iio; sys.modules["imageio.v2"]=iio.v2
iff = types.ModuleType("imageio_ffmpeg"); iff.get_ffmpeg_exe=lambda:"ffmpeg"; sys.modules["imageio_ffmpeg"]=iff
from pathlib import Path
from PIL import Image, ImageDraw
from caribesat import plano as P, vector as V
from caribesat.plano import EscenaPlano, W, H, ease, salto

CLAVES = {"starship", "spacex", "cohete", "cohetes", "propulsor", "nave", "torre", "brazos", "palillos", "avión", "espacio", "basura", "motores", "barato", "dos"}
SUELO = 1600

def s_avion(img, t, dur):
    p1 = ease(min(1, t / (dur * 0.45)))
    p2 = ease(min(1, max(0, (t - dur * 0.5) / (dur * 0.35))))
    x = -300 + 760 * p1 + 300 * p2
    y = 860 + 560 * p2 ** 1.6
    V.basurero(img, 780, SUELO, 1.0)
    V.avion(img, x, y, 0.9 * (1 - 0.45 * p2), giro=-35 * p2)

def s_partes(img, t, dur):
    p = salto(t / 0.8)
    base = SUELO + (1 - p) * 700
    V.cohete(img, 540, base)
    if t > dur * 0.35:
        V.pildora_lado(img, "NAVE", 820, base - 520 - 190, t - dur * 0.35)
        V.pildora_lado(img, "PROPULSOR", 820, base - 260, t - dur * 0.35 - 0.2)

def x_motores(img, t, dur):
    V.pildora(img, "VUELO 16", 300, t)
    V.fecha_lugar(img, "21 de diciembre", "Starbase, Texas", 400, t)
    return img

def s_motores(img, t, dur):
    sube = ease(max(0, (t - dur * 0.35) / (dur * 0.65)))
    base = SUELO - 380 * sube ** 1.4
    llama = min(1, t / 0.6) if t > 0.2 else 0
    sep = ease(max(0, (t - dur * 0.75) / (dur * 0.25)))
    if sep > 0:
        V.cohete(img, 450, base + 60 * sep, nave=False, llama=llama * (1 - sep), t=t, escala=0.75)
        V.cohete(img, 450, base - 0.75 * 524 - 160 * sep, alto_b=0, propulsor=False, llama=sep, t=t, escala=0.75)
    else:
        V.cohete(img, 450, base, llama=llama, t=t, escala=0.75)
    # círculo de los 33 motores
    d = ImageDraw.Draw(img)
    cx, cy, r = 860, 1180, 150
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(40, 46, 66, 235), outline=(170, 180, 205, 255), width=4)
    pos = [(0, 0)] + [(42 * math.cos(2 * math.pi * k / 10), 42 * math.sin(2 * math.pi * k / 10)) for k in range(10)] \
        + [(108 * math.cos(2 * math.pi * k / 22), 108 * math.sin(2 * math.pi * k / 22)) for k in range(22)]
    n = int(min(33, max(0, t - 0.4) / (dur * 0.4) * 33))
    for k, (x, y) in enumerate(pos):
        col = (255, 160, 60, 255) if k < n else (90, 98, 118, 255)
        d.ellipse([cx + x - 14, cy + y - 14, cx + x + 14, cy + y + 14], fill=col)
    d.text((cx, cy + r + 40), f"{n} motores", font=V.F_TXT, fill=V.AMBAR + (255,), anchor="mm")

def s_torre(img, t, dur):
    V.torre(img, 330, SUELO, 1000)
    p = ease(min(1, max(0, (t - 0.3) / (dur * 0.55))))
    top = 520 + 200 * p
    V.cohete(img, 570, top + 520, nave=False, llama=0 if p > 0.97 else 0.6, t=t)
    cerrado = p > 0.97
    d = ImageDraw.Draw(img)
    ya = 740
    for s in (-1, 1):
        x_f = 570 + s * (64 if cerrado else 170)
        d.line([(376, ya + s * 20), (x_f, ya + s * 20)], fill=(70, 80, 100, 255), width=16)
        d.line([(376, ya + s * 20), (x_f, ya + s * 20)], fill=(150, 160, 180, 255), width=6)
    if cerrado:
        a = int(255 * min(1, (t - 0.3 - dur * 0.55) / 0.3)) if t > 0.3 + dur * 0.55 else 255
        d.text((800, 1080), "¡Atrapado!", font=V.F_FECHA, fill=V.VERDE + (max(0, a),), anchor="mm")

def s_orbita(img, t, dur):
    cx, cy = 540, 960
    V.orbita_punteada(img, cx, cy, 330, 330)
    V.tierra(img, cx, cy, 190, 0.5)
    a = -math.pi / 2 + t * 1.3
    sx, sy = cx + 330 * math.cos(a), cy + 330 * math.sin(a)
    nave = Image.new("RGBA", (200, 500), (0, 0, 0, 0))
    V.cohete(nave, 100, 470, alto_b=0, alto_n=380, propulsor=False, escala=0.8)
    nave = nave.rotate(-math.degrees(a) - 180, resample=Image.BICUBIC, expand=True)
    nave = nave.resize((int(nave.width * 0.32), int(nave.height * 0.32)))
    img.alpha_composite(nave, (int(sx - nave.width / 2), int(sy - nave.height / 2)))
    p = salto((t - dur * 0.45) / 0.5)
    if p > 0:
        V.calendario(img, 540, 1360, "DIC", 22, max(0.01, p))

def s_cierre(img, t, dur):
    p = salto(t / 0.8)
    V.cohete(img, 330, SUELO + (1 - p) * 700, nave=False, alto_b=520)
    V.cohete(img, 750, SUELO + (1 - p) * 700, alto_b=0, alto_n=420, propulsor=False)
    if t > 0.6:
        V.reciclar(img, 540, 1250, 80, t)

def x_cierre(img, t, dur):
    if t < dur * 0.55: return img
    d = ImageDraw.Draw(img); a = int(255 * min(1, (t - dur * 0.55) / 0.4))
    d.text((540, 640), "Síguenos en @caribe.sat", font=V.F_TXT, fill=V.AMBAR + (a,), anchor="mm")
    d.text((540, 700), "Ciencia y el Caribe, cada dos días", font=V.F_LUGAR, fill=V.TENUE + (a,), anchor="mm")
    return img

def esc(frase, dib, l1, l2, extra=None, verde=False, **kw):
    e = EscenaPlano([frase], dib, l1, l2, extra, claves=CLAVES, **kw)
    e.color2 = V.VERDE if verde else V.AMBAR
    return e

escenas = [
  esc("Imagina que después de cada viaje en avión, lo botaran a la basura. Así funcionaron los cohetes durante décadas.", s_avion, "¿Botar el avión", "después de cada viaje?"),
  esc("Starship, de SpaceX, tiene dos partes: un propulsor gigante abajo y una nave arriba.", s_partes, "Starship tiene", "dos partes"),
  esc("El propulsor empuja con 33 motores encendidos a la vez, y luego se suelta de la nave.", s_motores, "", "", x_motores),
  esc("Después regresa solo, y su torre lo atrapa con dos brazos, como unos palillos chinos.", s_torre, "La torre lo atrapa", "con dos brazos"),
  esc("Y este 22 de diciembre, por primera vez, atraparon las dos partes del mismo vuelo, también la nave que volvió del espacio.", s_orbita, "Por primera vez:", "atrapan las dos partes", verde=True),
  esc("Si un cohete se usa otra vez, como un avión, ir al espacio será más barato. ¿A dónde irías tú?", s_cierre, "Usarlo otra vez,", "como un avión", x_cierre, verde=True, min_dur=4.0),
]
ncfg = {"motor": "piper", "voz_piper": "es_AR-daniela-high", "velocidad": 1.05}
if len(sys.argv) > 1 and sys.argv[1] == "cuadros":
    for e in escenas: e.dur = 6.0
    tiles = [V.cuadro(e, tt, "", tt).convert("RGB").resize((240, 427)) for e in escenas for tt in (1.2, 5.6)]
    out = Image.new("RGB", (240 * 6, 427 * 2))
    for k, im in enumerate(tiles): out.paste(im, ((k // 2) * 240, (k % 2) * 427))
    out.save("/home/claude/pruebas/vector_cuadros.png")
else:
    P.render(escenas, Path("/home/claude/pruebas/out/vector/starship-vector.mp4"), ncfg, cuadro_fn=V.cuadro,
             sub_fn=V.subtitulo, con_onda=False)
