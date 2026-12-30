"""Motor de reels animados y narrados (1080x1920, 30 fps).

Un reel es una lista de escenas. Cada escena tiene sus frases narradas y una función que
dibuja el cuadro en el instante t. La escena dura lo que duran sus frases (con un mínimo).
Encima se dibujan los subtítulos palabra por palabra y debajo suena la música original,
más baja que la voz.
"""
import math
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw

from . import voz as V
from .video import ACCENT, BG, CUENTA, H, INK, MUTED, W, _font, _wrap, musica

FPS = 30
F_SUB = _font(60, True)


@dataclass
class Escena:
    dibujar: Callable[[float, float], Image.Image]   # (t local en s, duración) -> imagen RGB W×H
    frases: list[str] = field(default_factory=list)
    min_dur: float = 1.5
    sub_y: int = 1640                                 # centro vertical de los subtítulos
    narr: list[dict] = field(default_factory=list)    # lo llena render()
    dur: float = 0.0


def ease(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * x)


# ---------------------------------------------------------------- subtítulos
def _subtitulo(img: Image.Image, narr: list[dict], t: float, y: int):
    """Dibuja el trozo de frase que suena en t (hasta ~4 palabras) con la palabra actual en ámbar."""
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
    idx = next((i for i, (_, a, b) in enumerate(pal) if tl < b), len(pal) - 1)
    if tl > pal[-1][2] + 0.15:        # silencio después de la frase
        return img
    grupo = 4
    ini = (idx // grupo) * grupo
    trozo = pal[ini:ini + grupo]
    d = ImageDraw.Draw(img)
    textos = [p for p, _, _ in trozo]
    esp = d.textlength(" ", font=F_SUB)
    anchos = [d.textlength(p, font=F_SUB) for p in textos]
    total = sum(anchos) + esp * (len(textos) - 1)
    if total > W - 120:                # palabras muy largas: dos líneas
        mitad = len(textos) // 2 or 1
        lineas = [list(range(0, mitad)), list(range(mitad, len(textos)))]
    else:
        lineas = [list(range(len(textos)))]
    alto = 84
    caja_h = alto * len(lineas) + 30
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    ancho_max = max(sum(anchos[i] for i in ln) + esp * (len(ln) - 1) for ln in lineas)
    x0 = (W - ancho_max) / 2 - 34
    y0 = y - caja_h / 2
    dc.rounded_rectangle([x0, y0, W - x0, y0 + caja_h], radius=26, fill=BG + (215,))
    img = Image.alpha_composite(img.convert("RGBA"), capa).convert("RGB")
    d = ImageDraw.Draw(img)
    for li, ln in enumerate(lineas):
        ancho = sum(anchos[i] for i in ln) + esp * (len(ln) - 1)
        x = (W - ancho) / 2
        yy = y0 + 15 + li * alto
        for i in ln:
            color = ACCENT if ini + i == idx else INK
            d.text((x, yy), textos[i], font=F_SUB, fill=color)
            x += anchos[i] + esp
    return img


# ---------------------------------------------------------------- render
def _ffmpeg():
    return V._ffmpeg()


def render(escenas: list[Escena], out_path: Path, ncfg: dict, voz=None, volumen_musica: float = 0.16) -> Path:
    """Narra, dibuja y une audio y video. Devuelve la ruta del mp4."""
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
        e.dur = max(e.min_dur, sum(f["dur"] for f in e.narr))
    total = sum(e.dur for e in escenas)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        mudo = tmp / "mudo.mp4"
        proc = subprocess.Popen([_ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                 "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0", "-c:v", "libx264",
                                 "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", str(mudo)],
                                stdin=subprocess.PIPE)
        previo = None
        for e in escenas:
            n = max(1, int(round(e.dur * FPS)))
            for k in range(n):
                t = k / FPS
                img = e.dibujar(t, e.dur)
                if previo is not None and k < 6:           # fundido corto entre escenas
                    a = (k + 1) / 7
                    img = Image.blend(previo, img, a)
                if e.narr:
                    img = _subtitulo(img, e.narr, t, e.sub_y)
                proc.stdin.write(img.convert("RGB").tobytes())
                if k == n - 1:
                    previo = img
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg no pudo crear el video")

        # audio: voz por escena + música original de fondo
        pistas = []
        for e in escenas:
            n = int(round(e.dur * FPS)) / FPS
            a = np.concatenate([f["audio"] for f in e.narr]) if e.narr else np.zeros(0, np.float32)
            falta = int(n * V.SR) - len(a)
            pistas.append(np.concatenate([a, np.zeros(max(falta, 0), np.float32)])[:int(n * V.SR)])
        vozp = np.concatenate(pistas)
        mus_wav = tmp / "musica.wav"
        musica(mus_wav, total + 0.5)
        mus = V.leer_wav(mus_wav)[:len(vozp)]
        mus = np.pad(mus, (0, len(vozp) - len(mus)))
        mezcla = vozp * 0.95 + mus * volumen_musica / 0.5
        pico = np.abs(mezcla).max() or 1
        if pico > 0.98:
            mezcla = mezcla / pico * 0.98
        wav = tmp / "audio.wav"
        V.escribir_wav(wav, mezcla.astype(np.float32))
        subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-i", str(mudo), "-i", str(wav),
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
                        str(out_path)], check=True)
    print(f"  Reel narrado: {out_path} ({total:.0f} s)")
    if total > 90:
        print(f"::warning title=Reel largo::{out_path.name} dura {total:.0f} s; Instagram recomienda menos de 90 s")
    return out_path


def portada(img: Image.Image, path: Path) -> Path:
    """Guarda la portada (JPEG) para Instagram y YouTube."""
    img.convert("RGB").save(path, "JPEG", quality=90)
    return path


# ---------------------------------------------------------------- piezas de dibujo comunes
def fondo() -> Image.Image:
    return Image.new("RGB", (W, H), BG)


def marca(d: ImageDraw.ImageDraw, texto_datos: str = ""):
    if texto_datos:
        d.text((60, 1832), texto_datos, font=_font(28), fill=MUTED)
    d.text((W - 60, 1832), CUENTA, font=_font(28), fill=INK, anchor="ra")


def texto_centrado(d, y, texto, font, fill=INK, max_w=W - 140, interlinea=1.15):
    lineas = _wrap(d, texto, font, max_w)
    alto = font.size * interlinea
    y0 = y - alto * len(lineas) / 2
    for i, ln in enumerate(lineas):
        d.text((W / 2, y0 + i * alto + alto / 2), ln, font=font, fill=fill, anchor="mm")
    return y0 + alto * len(lineas)


def contador(valor: float, progreso: float, dec: int = 1) -> str:
    from .guion import num
    return num(valor * ease(progreso), dec)
