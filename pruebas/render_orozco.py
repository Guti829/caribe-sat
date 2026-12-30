import sys, types, yaml
sys.path.insert(0, "/home/claude/caribe-sat")
iio = types.ModuleType("imageio"); iio.v2 = types.ModuleType("imageio.v2"); sys.modules["imageio"]=iio; sys.modules["imageio.v2"]=iio.v2
iff = types.ModuleType("imageio_ffmpeg"); iff.get_ffmpeg_exe=lambda:"ffmpeg"; sys.modules["imageio_ffmpeg"]=iff
class _EE:
    def __getattr__(self, k): return object
sys.modules["ee"] = _EE()
from pathlib import Path
from caribesat import estilos as E
yml, rid, pref = sys.argv[1], sys.argv[2], sys.argv[3]
cfg = yaml.safe_load(open("/home/claude/caribe-sat/config.yaml"))
c = yaml.safe_load(open(yml)); c["id"] = rid
frases = [e["voz"] for e in c["escenas"]] + [c["sorpresa_voz"], c["cierre_voz"]]
audios = {f: f"audios/orozco/{pref}{i+1}.mp3" for i, f in enumerate(frases)}
ncfg = dict(cfg["narracion"]); ncfg.update({"motor": "archivos", "audios": audios})
print(E.construir(c, Path("salida"), ncfg, estilo="vector"))
