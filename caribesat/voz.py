"""Narración: convierte frases en audio WAV (mono, 44,1 kHz) con tiempos por palabra.

Motores (config.yaml -> narracion.motor):
  auto        ElevenLabs si hay clave y quedan caracteres en el mes; si no, Piper.
  piper       voz abierta y gratuita (es_AR-daniela-high); corre en GitHub Actions sin cuentas.
  elevenlabs  voz más natural; necesita ELEVENLABS_API_KEY (el plan gratis exige dar crédito).
  prueba      silencio con la duración estimada de cada frase (para probar sin voz).

Con "auto", antes de narrar se pregunta a ElevenLabs cuántos caracteres quedan en el mes.
Si el guion no cabe, o ElevenLabs falla a mitad del reel, todo el reel se narra con Piper,
para que no cambie la voz a mitad del video.

Los tiempos por palabra se toman con Whisper (alinear.py) cuando está instalado; si no,
se reparten según la longitud de cada palabra dentro de la frase.
"""
import io
import os
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 44100
PALABRAS_POR_SEG = 2.6        # ritmo de narración aproximado, solo para el motor de prueba


def _ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def _a_float(pcm16: bytes, sr: int) -> np.ndarray:
    x = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) / 32768.0
    if sr != SR and len(x) > 1:
        t_new = np.arange(int(len(x) * SR / sr)) / SR
        x = np.interp(t_new, np.arange(len(x)) / sr, x).astype(np.float32)
    return x


def escribir_wav(path: Path, x: np.ndarray):
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def leer_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        sr, data = w.getframerate(), w.readframes(w.getnframes())
    return _a_float(data, sr)


# ---------------------------------------------------------------- motores
class _Piper:
    def __init__(self, cfg):
        try:
            from piper_tts import PiperVoice
        except ImportError:
            from piper import PiperVoice
        modelo = Path(os.environ.get("PIPER_VOICES_DIR", "voces")) / f"{cfg.get('voz_piper', 'es_AR-daniela-high')}.onnx"
        if not modelo.exists():
            raise FileNotFoundError(f"No está la voz de Piper en {modelo}. "
                                    f"Descárgala con: python -m piper.download_voices {modelo.stem} --download-dir {modelo.parent}")
        self.voice = PiperVoice.load(str(modelo))
        self.velocidad = float(cfg.get("velocidad", 1.0))

    def __call__(self, texto: str) -> np.ndarray:
        try:
            from piper_tts import SynthesisConfig
        except ImportError:
            from piper import SynthesisConfig
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            # length_scale > 1 habla más despacio
            self.voice.synthesize_wav(texto, w, syn_config=SynthesisConfig(length_scale=1 / self.velocidad))
        buf.seek(0)
        with wave.open(buf, "rb") as r:
            return _a_float(r.readframes(r.getnframes()), r.getframerate())


class _ElevenLabs:
    def __init__(self, cfg):
        self.key = os.environ["ELEVENLABS_API_KEY"]
        self.voice_id = os.environ.get("ELEVENLABS_VOICE_ID") or cfg.get("voz_elevenlabs")
        if not self.voice_id:
            raise ValueError("Falta ELEVENLABS_VOICE_ID (o narracion.voz_elevenlabs en config.yaml)")
        self.modelo = cfg.get("modelo_elevenlabs", "eleven_multilingual_v2")

    def __call__(self, texto: str) -> np.ndarray:
        import requests
        r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}",
                          headers={"xi-api-key": self.key, "accept": "audio/mpeg"},
                          json={"text": texto, "model_id": self.modelo}, timeout=120)
        r.raise_for_status()
        pcm = subprocess.run([_ffmpeg(), "-loglevel", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1",
                              "-ar", str(SR), "pipe:1"], input=r.content, capture_output=True, check=True).stdout
        return _a_float(pcm, SR)


class _Prueba:
    def __init__(self, cfg):
        pass

    def __call__(self, texto: str) -> np.ndarray:
        seg = max(1.0, len(texto.split()) / PALABRAS_POR_SEG)
        return np.zeros(int(seg * SR), dtype=np.float32)


class _Archivos:
    """Narración ya grabada: cfg["audios"] = {texto de la frase: ruta del mp3 o wav}. Sirve para usar
    audios hechos fuera del pipeline (por ejemplo, en ElevenLabs desde su web)."""
    def __init__(self, cfg):
        self.audios = {k.strip(): v for k, v in (cfg.get("audios") or {}).items()}

    def __call__(self, texto: str) -> np.ndarray:
        ruta = self.audios.get(texto.strip())
        if not ruta:
            raise KeyError(f"No hay audio grabado para: {texto!r}")
        pcm = subprocess.run([_ffmpeg(), "-loglevel", "error", "-i", str(ruta), "-f", "s16le", "-ac", "1",
                              "-ar", str(SR), "pipe:1"], capture_output=True, check=True).stdout
        return _a_float(pcm, SR)


MOTORES = {"piper": _Piper, "elevenlabs": _ElevenLabs, "prueba": _Prueba, "archivos": _Archivos}
usado = None          # motor con el que se narró el último reel (para el crédito)


def caracteres_restantes() -> int | None:
    """Caracteres que le quedan este mes a la cuenta de ElevenLabs (None si no se pudo saber)."""
    import requests
    try:
        r = requests.get("https://api.elevenlabs.io/v1/user/subscription",
                         headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}, timeout=30)
        r.raise_for_status()
        d = r.json()
        return int(d["character_limit"]) - int(d["character_count"])
    except Exception as e:
        print(f"  No pude consultar el cupo de ElevenLabs: {str(e)[:200]}")
        return None


def nombre_motor(cfg: dict, caracteres: int | None = None) -> str:
    """auto = ElevenLabs si hay ELEVENLABS_API_KEY y el guion cabe en el cupo del mes; si no, Piper."""
    nombre = os.environ.get("CARIBESAT_VOZ") or cfg.get("motor", "auto")
    if nombre != "auto":
        return nombre
    if not os.environ.get("ELEVENLABS_API_KEY"):
        return "piper"
    if caracteres is None:
        return "elevenlabs"
    tope = int(cfg.get("max_caracteres_reel", 650))
    if caracteres > tope:
        print(f"::warning title=Guion largo::{caracteres} caracteres (tope {tope}); se narra con Piper. "
              f"Acorta el guion para usar ElevenLabs.")
        return "piper"
    quedan = caracteres_restantes()
    reserva = int(cfg.get("reserva_elevenlabs", 0))
    if quedan is None or quedan - reserva < caracteres:
        print(f"  ElevenLabs: quedan {quedan} caracteres y el guion usa {caracteres}; se narra con Piper.")
        return "piper"
    print(f"  ElevenLabs: quedan {quedan} caracteres; el guion usa {caracteres}.")
    return "elevenlabs"


def motor(cfg: dict, caracteres: int | None = None):
    global usado
    nombre = nombre_motor(cfg, caracteres)
    print(f"  Voz: {nombre}")
    usado = nombre
    return MOTORES[nombre](cfg)


def credito(cfg: dict) -> str:
    """El plan gratis de ElevenLabs exige poner elevenlabs.io en el título de lo que se publica.
    Solo se pone si este reel de verdad se narró con ElevenLabs."""
    if usado == "elevenlabs" and cfg.get("elevenlabs_plan_gratis"):
        return " | Voz: elevenlabs.io"
    return ""


# ---------------------------------------------------------------- tiempos
def _tiempos(texto: str, dur: float, margen: float = 0.12):
    """Reparte la duración entre las palabras según su número de letras."""
    palabras = texto.split()
    pesos = [len(re.sub(r"\W", "", p)) + 2 for p in palabras]
    total = sum(pesos) or 1
    util = max(dur - 2 * margen, 0.1)
    t, out = margen, []
    for p, w in zip(palabras, pesos):
        d = util * w / total
        out.append((p, t, t + d))
        t += d
    return out


def narrar(frases: list[str], voz, ncfg: dict | None = None) -> list[dict]:
    """Devuelve una lista de {texto, audio (np.float32), dur, palabras=[(palabra, t0, t1)]}.
    Cada frase lleva 0,25 s de silencio al final para que respire.
    Con ncfg, los tiempos por palabra se toman con Whisper (ver alinear.py)."""
    out = []
    for texto in frases:
        texto = texto.strip()
        if not texto:
            out.append({"texto": "", "audio": np.zeros(int(0.4 * SR), np.float32), "dur": 0.4, "palabras": []})
            continue
        a = voz(texto)
        habla = len(a) / SR
        a = np.concatenate([a, np.zeros(int(0.25 * SR), np.float32)])
        pal = _tiempos(texto, habla)
        if ncfg is not None:
            from . import alinear
            pal = alinear.palabras(texto, a, SR, pal, ncfg)
        out.append({"texto": texto, "audio": a, "dur": len(a) / SR, "palabras": pal})
    return out
