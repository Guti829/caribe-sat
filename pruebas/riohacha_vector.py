import sys, types, yaml
sys.path.insert(0, "/home/claude/caribe-sat")
iio = types.ModuleType("imageio"); iio.v2 = types.ModuleType("imageio.v2"); sys.modules["imageio"]=iio; sys.modules["imageio.v2"]=iio.v2
iff = types.ModuleType("imageio_ffmpeg"); iff.get_ffmpeg_exe=lambda:"ffmpeg"; sys.modules["imageio_ffmpeg"]=iff
class _EE:
    def __getattr__(self, k): return object
sys.modules["ee"] = _EE()
from pathlib import Path
from caribesat import estilos as E
cfg = yaml.safe_load(open("/home/claude/caribe-sat/config.yaml"))
ncfg = dict(cfg["narracion"]); ncfg.update({"motor": "piper", "velocidad": 1.1})
c = yaml.safe_load(open("/home/claude/caribe-sat/curiosidades/2026-12-30-riohacha-crecimiento.yaml"))
c["id"] = "reel-riohacha-crecimiento"
r = E.construir(c, Path("salida"), ncfg, estilo="vector")
print(r)
