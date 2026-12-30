"""Un reel cada dos días, en un ciclo de cuatro turnos que se repite cada 8 días:

  1. lugar       \"Así cambió\" un lugar del Caribe que aún no tiene reel
  2. curiosidad  curiosidad de ciencia o tecnología aprobada en curiosidades/
  3. extra       rota entre \"¿Adivinas dónde es?\", \"El Caribe este mes\" y un lugar del catálogo con voz nueva
  4. curiosidad

Si un turno de curiosidad no tiene ninguna aprobada, sale un lugar del catálogo en su lugar.
Lo publicado queda en publicaciones/registro.json.
"""
import datetime as dt
import json

from .config import DATA_DIR, ROOT

REGISTRO = ROOT / "publicaciones" / "registro.json"
CICLO = ["lugar", "curiosidad", "extra", "curiosidad"]
EXTRAS = ["adivina", "clima_mes", "catalogo"]


def leer_registro() -> list[dict]:
    return json.loads(REGISTRO.read_text(encoding="utf-8")) if REGISTRO.exists() else []


def guardar_registro(reg: list[dict]):
    REGISTRO.parent.mkdir(parents=True, exist_ok=True)
    REGISTRO.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")


def turno_de(fecha: dt.date, inicio: dt.date) -> str | None:
    """Tipo de reel que toca ese día, o None si ese día no hay reel."""
    d = (fecha - inicio).days
    if d < 0 or d % 2:
        return None
    tipo = CICLO[(d // 2) % 4]
    if tipo == "extra":
        tipo = EXTRAS[(d // 8) % len(EXTRAS)]
    return tipo


def _videos():
    p = DATA_DIR / "videos.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def regiones_validas(cfg):
    return [r for r in cfg["regiones"] if not r.get("omitir_video")]


def ultimo_uso(reg, tipos: set[str]) -> dict:
    ult = {}
    for v in _videos():
        if "lugar" in tipos:
            ult[v["region"]] = max(ult.get(v["region"], ""), v.get("fecha", ""))
    for x in reg:
        if x.get("tipo") in tipos and x.get("region"):
            ult[x["region"]] = max(ult.get(x["region"], ""), x.get("fecha", ""))
    return ult


def siguiente_lugar(cfg, reg) -> dict:
    """La región que lleva más tiempo sin reel (las que nunca han tenido van primero)."""
    ult = ultimo_uso(reg, {"lugar", "catalogo"})
    regs = regiones_validas(cfg)
    orden = {r["id"]: i for i, r in enumerate(regs)}
    return min(regs, key=lambda r: (ult.get(r["id"], ""), orden[r["id"]]))


def del_catalogo(cfg, reg, tipo: str) -> dict:
    """Una región que ya tuvo reel, la que lleva más tiempo sin salir en un reel de este tipo
    (y que no salió en los últimos días en ningún otro)."""
    con_reel = {v["region"] for v in _videos()} | {x.get("region") for x in reg if x.get("tipo") == "lugar"}
    regs = [r for r in regiones_validas(cfg) if r["id"] in con_reel] or regiones_validas(cfg)
    recientes = {x.get("region") for x in reg[-4:]}
    regs = [r for r in regs if r["id"] not in recientes] or regs
    # primero las que aún no han salido en Instagram (por ejemplo, las que solo están en YouTube)
    en_ig = {x.get("region") for x in reg if x.get("instagram")}
    ult = ultimo_uso(reg, {"adivina", "catalogo"})
    orden = {r["id"]: i for i, r in enumerate(regs)}
    return min(regs, key=lambda r: (r["id"] in en_ig, ult.get(r["id"], ""), orden[r["id"]]))


def siguiente_estilo(cfg, reg) -> str:
    """Alterna los estilos de config.yaml (reels.estilos) entre una curiosidad y la siguiente."""
    estilos = cfg.get("reels", {}).get("estilos", ["plano", "vector"])
    usados = [x.get("estilo") for x in reg if x.get("tipo") == "curiosidad" and x.get("estilo") in estilos]
    if not usados:
        return estilos[0]
    return estilos[(estilos.index(usados[-1]) + 1) % len(estilos)]


def siguiente_episodio(serie: str, reg) -> int:
    """Número del próximo episodio de una serie, según lo ya publicado."""
    return 1 + sum(1 for x in reg if x.get("serie") == serie)


def siguiente_curiosidad(reg):
    from .curiosidad import cola
    hechas = {x.get("id") for x in reg if x.get("tipo") == "curiosidad"}
    for c in cola(aprobadas=True):
        if c["id"] not in hechas and str(c.get("publicar_desde", "")) <= dt.date.today().isoformat():
            return c
    return None
