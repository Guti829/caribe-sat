"""Publicación automática: aloja el video en un enlace público y lo sube a Instagram y YouTube.

Variables (secretos del repositorio en GitHub):
  IG_USER_ID, IG_ACCESS_TOKEN      cuenta profesional de Instagram (Instagram API con inicio de sesión de Instagram)
  IG_GRAPH_HOST (opcional)          graph.instagram.com (por defecto) o graph.facebook.com
  IG_API_VERSION (opcional)         v23.0 por defecto
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN   YouTube, como ya estaba
  R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET, R2_PUBLIC_URL
                                   (opcional) Cloudflare R2 para alojar los videos; si no están,
                                   se usa una versión pública del repositorio en GitHub (etiqueta "reels").
Si faltan las variables de una plataforma, esa plataforma se salta y se avisa en el registro.
"""
import os
import subprocess
import time
from pathlib import Path

import requests

RELEASE_TAG = "reels"


# ---------------------------------------------------------------- alojamiento
def alojar(path: Path) -> str:
    """Sube el archivo a un lugar público y devuelve su URL directa."""
    path = Path(path)
    if os.environ.get("R2_BUCKET"):
        import boto3
        s3 = boto3.client("s3", endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
                          aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
                          aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"], region_name="auto")
        tipo = "video/mp4" if path.suffix == ".mp4" else "image/jpeg"
        s3.upload_file(str(path), os.environ["R2_BUCKET"], path.name, ExtraArgs={"ContentType": tipo})
        return f"{os.environ['R2_PUBLIC_URL'].rstrip('/')}/{path.name}"
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        raise RuntimeError("No hay dónde alojar el video: define R2_* o corre dentro de GitHub Actions")
    if subprocess.run(["gh", "release", "view", RELEASE_TAG], capture_output=True).returncode != 0:
        subprocess.run(["gh", "release", "create", RELEASE_TAG, "--title", "Reels de CaribeSat",
                        "--notes", "Videos que el proceso publica en Instagram y YouTube."], check=True)
    subprocess.run(["gh", "release", "upload", RELEASE_TAG, str(path), "--clobber"], check=True)
    return f"https://github.com/{repo}/releases/download/{RELEASE_TAG}/{path.name}"


# ---------------------------------------------------------------- Instagram
def _ig():
    host = os.environ.get("IG_GRAPH_HOST", "graph.instagram.com")
    ver = os.environ.get("IG_API_VERSION", "v23.0")
    return f"https://{host}/{ver}", os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]


def instagram_listo() -> bool:
    return bool(os.environ.get("IG_USER_ID") and os.environ.get("IG_ACCESS_TOKEN"))


def revisar_token_instagram():
    """Renueva el token de larga duración (Instagram lo permite una vez tenga más de 24 h) y avisa si vence pronto."""
    if os.environ.get("IG_GRAPH_HOST", "graph.instagram.com") != "graph.instagram.com":
        return
    r = requests.get("https://graph.instagram.com/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": os.environ["IG_ACCESS_TOKEN"]},
                     timeout=60)
    if not r.ok:
        print(f"::warning title=Token de Instagram::No se pudo renovar: {r.text[:300]}")
        return
    j = r.json()
    dias = int(j.get("expires_in", 0)) // 86400
    print(f"  Token de Instagram renovado: vence en {dias} días")
    if j.get("access_token") and j["access_token"] != os.environ["IG_ACCESS_TOKEN"]:
        print("::warning title=Token de Instagram::Instagram entregó un token nuevo; "
              "actualiza el secreto IG_ACCESS_TOKEN con el que muestra la cuenta de desarrollador de Meta.")


def publicar_instagram(video_url: str, texto: str, portada_url: str | None = None) -> dict:
    base, ig_id, token = _ig()
    datos = {"media_type": "REELS", "video_url": video_url, "caption": texto[:2200],
             "share_to_feed": "true", "access_token": token}
    if portada_url:
        datos["cover_url"] = portada_url
    r = requests.post(f"{base}/{ig_id}/media", data=datos, timeout=120)
    if not r.ok:
        raise RuntimeError(f"Instagram (crear contenedor) {r.status_code}: {r.text[:400]}")
    cont = r.json()["id"]
    # Meta recomienda revisar una vez por minuto, máximo 5 minutos; damos hasta 10 por los videos largos
    for _ in range(20):
        time.sleep(30)
        s = requests.get(f"{base}/{cont}", params={"fields": "status_code,status", "access_token": token},
                         timeout=60).json()
        estado = s.get("status_code")
        print(f"  Instagram procesando: {estado}")
        if estado == "FINISHED":
            break
        if estado in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram no pudo procesar el video: {s}")
    else:
        raise RuntimeError("Instagram tardó más de 10 minutos en procesar el video")
    r = requests.post(f"{base}/{ig_id}/media_publish", data={"creation_id": cont, "access_token": token}, timeout=120)
    if not r.ok:
        raise RuntimeError(f"Instagram (publicar) {r.status_code}: {r.text[:400]}")
    media = r.json()["id"]
    link = requests.get(f"{base}/{media}", params={"fields": "permalink", "access_token": token},
                        timeout=60).json().get("permalink")
    return {"id": media, "url": link}


# ---------------------------------------------------------------- YouTube
def youtube_listo() -> bool:
    return bool(os.environ.get("YT_REFRESH_TOKEN"))


def publicar_youtube(path: Path, titulo: str, texto: str, etiquetas: list[str], privacidad: str) -> dict:
    from .youtube import upload_short
    vid = upload_short(path, titulo, texto + "\n#Shorts", etiquetas, privacidad)
    return {"id": vid, "url": f"https://youtube.com/shorts/{vid}"}


# ---------------------------------------------------------------- todo junto
def publicar(pieza: dict, privacidad_yt: str = "public") -> dict:
    """pieza = {mp4, jpg, texto, titulo, etiquetas}. Publica donde haya credenciales."""
    res = {"instagram": None, "youtube": None, "errores": []}
    if instagram_listo():
        try:
            revisar_token_instagram()
            url = alojar(pieza["mp4"])
            portada = alojar(pieza["jpg"]) if pieza.get("jpg") else None
            res["instagram"] = publicar_instagram(url, pieza["texto"], portada)
            print(f"  Instagram: {res['instagram']['url']}")
        except Exception as e:
            res["errores"].append(f"Instagram: {str(e)[:300]}")
            print(f"::error title=Instagram::{str(e)[:400]}")
    else:
        res["errores"].append("Instagram sin configurar (faltan IG_USER_ID e IG_ACCESS_TOKEN)")
    if youtube_listo():
        try:
            res["youtube"] = publicar_youtube(pieza["mp4"], pieza["titulo"], pieza["texto"],
                                              pieza.get("etiquetas", []), privacidad_yt)
            print(f"  YouTube: {res['youtube']['url']}")
        except Exception as e:
            msg = str(e)
            if "invalid_grant" in msg:
                msg = "El permiso de YouTube venció (invalid_grant): actualiza YT_REFRESH_TOKEN. " + msg
            res["errores"].append(f"YouTube: {msg[:300]}")
            print(f"::error title=YouTube::{msg[:400]}")
    else:
        res["errores"].append("YouTube sin configurar (falta YT_REFRESH_TOKEN)")
    return res
