"""Subtítulos palabra a palabra con Whisper.

La voz (Piper o ElevenLabs) no dice en qué momento suena cada palabra, así que por defecto
los tiempos se reparten según el largo de cada palabra. Con Whisper (faster-whisper, licencia MIT)
se escucha el audio ya narrado y se toma el tiempo real de cada palabra, para que el subtítulo
salga justo cuando la voz la dice.

config.yaml -> narracion:
  subtitulos: whisper      # o "proporcional" para no usar Whisper
  whisper_modelo: base     # tiny, base o small; base basta para frases cortas en español

Si faster-whisper no está instalado o falla, se usan los tiempos proporcionales y el reel sale igual.
El texto que se muestra es siempre el del guion (con sus tildes y signos); de Whisper solo se toman
los tiempos.
"""
import difflib
import re
import unicodedata

import numpy as np

SR_WHISPER = 16000
_modelo = None
_fallo = False


def _normal(p: str) -> str:
    p = unicodedata.normalize("NFD", p.lower())
    p = "".join(c for c in p if unicodedata.category(c) != "Mn")
    return re.sub(r"[^\w]", "", p)


def _cargar(nombre: str):
    global _modelo, _fallo
    if _modelo is None and not _fallo:
        try:
            from faster_whisper import WhisperModel
            _modelo = WhisperModel(nombre, device="cpu", compute_type="int8")
            print(f"  Subtítulos: Whisper ({nombre})")
        except Exception as ex:          # sin el paquete o sin el modelo: tiempos proporcionales
            _fallo = True
            print(f"  Subtítulos: tiempos proporcionales ({type(ex).__name__})")
    return _modelo


def _a_16k(audio: np.ndarray, sr: int) -> np.ndarray:
    if sr == SR_WHISPER:
        return audio.astype(np.float32)
    n = int(len(audio) * SR_WHISPER / sr)
    return np.interp(np.arange(n) / SR_WHISPER, np.arange(len(audio)) / sr, audio).astype(np.float32)


def emparejar(guion: list[str], oidas: list[tuple], respaldo: list[tuple]) -> list[tuple]:
    """Pone a cada palabra del guion el tiempo de la palabra que Whisper oyó.
    guion: palabras del guion; oidas: [(palabra, t0, t1)] de Whisper;
    respaldo: [(palabra, t0, t1)] proporcionales, para las que no se emparejen."""
    a = [_normal(p) for p in guion]
    b = [_normal(p) for p, _, _ in oidas]
    tiempos = [None] * len(guion)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i0, i1, j0, j1 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i1 - i0):
                tiempos[i0 + k] = oidas[j0 + k][1:]
        elif tag == "replace" and j1 > j0:
            # mismo tramo dicho de otra forma (números, siglas): reparte el tramo oído
            t0, t1 = oidas[j0][1], oidas[j1 - 1][2]
            n = i1 - i0
            for k in range(n):
                tiempos[i0 + k] = (t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n)
    # lo que no se emparejó se rellena entre vecinos, o con el respaldo
    for i, t in enumerate(tiempos):
        if t is None:
            prev = next((tiempos[j][1] for j in range(i - 1, -1, -1) if tiempos[j]), None)
            sig = next((tiempos[j][0] for j in range(i + 1, len(tiempos)) if tiempos[j]), None)
            if prev is not None and sig is not None and sig > prev:
                tiempos[i] = (prev, sig)
            else:
                tiempos[i] = respaldo[i][1:]
    # que no se crucen y que cada palabra dure algo
    out, fin = [], 0.0
    for p, (t0, t1) in zip(guion, tiempos):
        t0 = max(t0, fin)
        t1 = max(t1, t0 + 0.08)
        out.append((p, t0, t1))
        fin = t1
    return out


def palabras(texto: str, audio: np.ndarray, sr: int, respaldo: list[tuple], ncfg: dict | None) -> list[tuple]:
    """Tiempos por palabra para una frase ya narrada. Devuelve el respaldo si no hay Whisper."""
    ncfg = ncfg or {}
    if ncfg.get("subtitulos", "whisper") != "whisper" or not texto.strip():
        return respaldo
    modelo = _cargar(ncfg.get("whisper_modelo", "base"))
    if modelo is None:
        return respaldo
    try:
        segs, _ = modelo.transcribe(_a_16k(audio, sr), language="es", word_timestamps=True,
                                    initial_prompt=texto, beam_size=1, vad_filter=False)
        oidas = [(w.word.strip(), float(w.start), float(w.end)) for s in segs for w in (s.words or [])]
    except Exception as ex:
        print(f"  Whisper falló en una frase ({type(ex).__name__}); tiempos proporcionales")
        return respaldo
    if not oidas:
        return respaldo
    return emparejar(texto.split(), oidas, respaldo)
