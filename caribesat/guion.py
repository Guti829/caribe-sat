"""Guiones narrados de los reels del Caribe, armados con las cifras de cada región.

Reglas: frases cortas, una cifra por frase y redondeada, palabras de todos los días
(\"agua\", \"vegetación\") y ninguna causa que los datos no muestren.
Una región puede traer su propio guion en config.yaml (clave `guion`, con las mismas escenas).
"""

DEPTO = {"barranquilla": "Atlántico", "puerto_colombia": "Atlántico", "cartagena": "Bolívar",
         "islas_rosario": "Bolívar", "santa_marta": "Magdalena", "cienaga_grande": "Magdalena",
         "riohacha": "La Guajira", "alta_guajira": "La Guajira", "valledupar": "Cesar", "monteria": "Córdoba",
         "sincelejo": "Sucre", "covenas": "Sucre", "san_andres": "San Andrés y Providencia",
         "la_mojana": "Sucre, Bolívar y Córdoba", "bocas_ceniza": "Atlántico", "magdalena_mompox": "Bolívar",
         "canal_dique": "Bolívar", "delta_sinu": "Córdoba", "cienaga_zapatosa": "Cesar",
         "rio_rancheria": "La Guajira"}


def lugar(region) -> str:
    return region["nombre"].split(",")[0]


HABLADO = {"magdalena_mompox": "el río Magdalena en Mompox", "cienaga_grande": "la Ciénaga Grande de Santa Marta",
           "canal_dique": "el Canal del Dique", "delta_sinu": "el delta del río Sinú",
           "cienaga_zapatosa": "la ciénaga de Zapatosa", "rio_rancheria": "el río Ranchería",
           "islas_rosario": "las Islas del Rosario", "alta_guajira": "la Alta Guajira",
           "bocas_ceniza": "Bocas de Ceniza"}


def hablado(region) -> str:
    """Cómo se dice el lugar dentro de una frase: \"el río Magdalena en Mompox\"."""
    return region.get("hablado") or HABLADO.get(region["id"]) or lugar(region)


def _mayus(t: str) -> str:
    return t[:1].upper() + t[1:]


def num(x: float, dec: int = 1) -> str:
    """Número en formato colombiano: 10,9 · 1.250."""
    s = f"{x:,.{dec}f}" if dec else f"{x:,.0f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def _redondo(v: float) -> str:
    """Cifra hablada: 5,97 -> 'unos 6'; 10,85 -> 'casi 11'; 95,9 -> 'casi 96'."""
    r = round(v) if v >= 3 else round(v, 1)
    pref = "casi" if r > v else "unos"
    return f"{pref} {num(r, 0 if r == int(r) else 1)}"


def _comparacion(pct: float) -> str:
    if pct >= 180:
        return "casi el triple"
    if pct >= 85:
        return "casi el doble"
    if pct >= 15:
        return f"un {num(pct, 0)} % más"
    if pct > -15:
        return f"un cambio de {num(pct, 0)} %"
    return f"un {num(abs(pct), 0)} % menos"


def variable(frames: list[dict]) -> bool:
    """True si la métrica sube y baja tanto que comparar el primer y el último año engañaría."""
    v = [f["valor"] for f in frames if f["valor"] is not None]
    return len(v) >= 4 and min(v) > 0 and max(v) / min(v) >= 1.8


def region(r: dict, frames: list[dict], siguiente: str | None = None) -> dict:
    """Escenas: gancho, ubicacion, historia (lista), cifra, cierre."""
    if r.get("guion"):
        return r["guion"]
    a, b = frames[0], frames[-1]
    sitio = hablado(r)
    depto = DEPTO.get(r["id"], "el Caribe")
    va, vb = a["valor"], b["valor"]
    pct = (vb - va) / va * 100 if va else 0
    m = r["metrica"]
    if m == "urbano":
        if pct >= 85:
            gancho = f"{_mayus(sitio)} casi duplicó su área construida. ¿Se nota desde el espacio?"
        elif pct >= 25:
            gancho = f"{_mayus(sitio)} tiene mucha más ciudad que en {a['anio']}. ¿Se nota desde el espacio?"
        else:
            gancho = f"¿Cuánto creció {sitio}? Lo vemos desde el espacio."
        historia = [f"En {a['anio']} había {_redondo(va)} kilómetros cuadrados construidos.",
                    "Mira cómo la mancha gris se extiende año tras año."]
        cifra = (f"Para {b['anio']} ya eran {_redondo(vb)}: {_comparacion(pct)}.")
    elif m == "agua" and variable(frames):
        lo = min((f for f in frames if f["valor"] is not None), key=lambda f: f["valor"])
        hi = max((f for f in frames if f["valor"] is not None), key=lambda f: f["valor"])
        gancho = f"{_mayus(sitio)} cambia de tamaño con el agua. Mira cómo crece y se encoge desde el espacio."
        historia = [f"El satélite midió el agua de esta zona cada dos años desde {a['anio']}.",
                    "Las crecientes y las sequías hacen que suba y baje mucho de un año a otro."]
        cifra = (f"El año con más agua fue {hi['anio']}, con {_redondo(hi['valor'])} kilómetros cuadrados. "
                 f"El de menos, {lo['anio']}, con {_redondo(lo['valor'])}.")
    elif m == "agua":
        sube = vb >= va
        gancho = f"¿Cuánta agua {'ganó' if sube else 'perdió'} {sitio}? El satélite lo midió año por año."
        historia = [f"En {a['anio']} había {_redondo(va)} kilómetros cuadrados de agua en esta zona.",
                    "Fíjate en los bordes: ahí es donde cambia."]
        cifra = (f"En {b['anio']}, el satélite midió {_redondo(vb)}: "
                 f"unos {num(abs(vb - va), 0 if abs(vb - va) >= 3 else 1)} kilómetros cuadrados "
                 f"{'más' if sube else 'menos'} que en {a['anio']}.")
    else:  # ndvi
        sube = vb >= va
        gancho = f"¿{_mayus(sitio)} está más verde o más seco que hace {b['anio'] - a['anio']} años?"
        historia = ["El color verde muestra el vigor de la vegetación, medido por satélite.",
                    "Mira cómo cambia de un año a otro."]
        cifra = (f"Entre {a['anio']} y {b['anio']}, el verdor medio "
                 f"{'subió' if sube else 'bajó'} un {num(abs(pct), 0)} %.")
    cierre = ("¿Conoces este lugar? Cuéntanos qué ha cambiado. "
              + (f"La próxima vez viajamos a {siguiente}.".replace(" a el ", " al ") if siguiente else "Síguenos para ver otro rincón del Caribe."))
    return {"gancho": gancho, "ubicacion": f"Estamos en {sitio}, {depto}.",
            "historia": historia, "cifra": cifra, "cierre": cierre}


def adivina(r: dict, pistas: list[str] | None = None) -> dict:
    """\"¿Adivinas dónde es?\": tres pistas y la revelación. Las pistas salen de config.yaml (clave `pistas`)."""
    pistas = pistas or r.get("pistas")
    if not pistas:
        depto = DEPTO.get(r["id"], "el Caribe")
        pistas = [f"Primera pista: está en {depto}.",
                  f"Segunda: el tema aquí es {r['tema'].lower()}.",
                  "Tercera: lo vemos desde unos 700 kilómetros de altura."]
    return {"gancho": "¿Adivinas dónde es?", "pistas": pistas[:3],
            "revelacion": f"¡Es {r['nombre']}! ¿Acertaste? Escríbelo en los comentarios."}


def texto_curiosidad(c: dict) -> str:
    fuentes = "\n".join(f"• {f['nombre']}: {f['url']}" for f in c.get("fuentes", []))
    creditos = c.get("creditos", "")
    tags = " ".join(c.get("hashtags", [])[:5])
    gancho = f"{c['gancho']}\n" if c.get("gancho") else ""
    serie = f"{c['serie']} #{c['episodio']}\n" if c.get("serie") and c.get("episodio") else ""
    return (f"{gancho}{serie}{c['descripcion']}\n\n{c.get('pregunta', '')}\n\n"
            + (f"Fuentes:\n{fuentes}\n" if fuentes else "")
            + (f"Imágenes: {creditos}\n" if creditos else "")
            + f"\n{tags}").strip()
