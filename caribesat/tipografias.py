"""Descarga las letras de los reels (Nunito y Poppins, licencia SIL OFL) desde Google Fonts.

No se guardan en el repositorio: los procesos de GitHub las bajan y las dejan en caché.
Uso: python -m caribesat.tipografias
"""
import re
from pathlib import Path

import requests

DESTINO = Path(__file__).resolve().parent / "fuentes"
# familia, pesos en orden, nombres de archivo en el mismo orden
FAMILIAS = [("Nunito", [600, 900], ["Nunito-SemiBold", "Nunito-Black"]),
            ("Poppins", [600, 800], ["Poppins-SemiBold", "Poppins-ExtraBold"])]


def bajar():
    DESTINO.mkdir(exist_ok=True)
    for familia, pesos, nombres in FAMILIAS:
        if all((DESTINO / f"{n}.ttf").exists() for n in nombres):
            continue
        css = requests.get(f"https://fonts.googleapis.com/css2?family={familia}:wght@{';'.join(map(str, pesos))}",
                           headers={"User-Agent": "Mozilla/4.0"}, timeout=60).text
        urls = re.findall(r"url\((https://[^)]+\.ttf)\)", css)
        if len(urls) != len(nombres):
            raise RuntimeError(f"Google Fonts devolvió {len(urls)} archivos para {familia}")
        for u, n in zip(urls, nombres):
            r = requests.get(u, timeout=60)
            r.raise_for_status()
            (DESTINO / f"{n}.ttf").write_bytes(r.content)
            print(f"  {n}.ttf")


if __name__ == "__main__":
    bajar()
