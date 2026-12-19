"""Publicación en la página de Facebook y en Instagram con la API Graph de Meta.

El token de la página se lee de la variable de entorno META_PAGE_TOKEN
(en GitHub es un secreto del repositorio; nunca se escribe en el código).
"""
import os
import time

import requests

VERSION = "v27.0"
GRAPH = f"https://graph.facebook.com/{VERSION}"
FB_PAGE_ID = "1477012232168540"      # Página Ofertómetromx
IG_USER_ID = "17841463704423773"     # @ofertometro.mx


def _token():
    t = os.environ.get("META_PAGE_TOKEN")
    if not t:
        raise RuntimeError("Falta el secreto META_PAGE_TOKEN")
    return t


def _revisar(r):
    data = r.json()
    if r.status_code >= 400 or "error" in data:
        raise RuntimeError(f"Meta respondió {r.status_code}: {data.get('error', data)}")
    return data


def verificar():
    """Solo lee: confirma que el token sirve para la página y para Instagram."""
    tk = _token()
    pagina = _revisar(requests.get(f"{GRAPH}/{FB_PAGE_ID}", params={"fields": "name,fan_count", "access_token": tk}))
    ig = _revisar(requests.get(f"{GRAPH}/{IG_USER_ID}", params={"fields": "username,followers_count,media_count", "access_token": tk}))
    return pagina, ig


def publicar_foto_facebook(ruta_imagen, texto):
    """Sube una imagen fija a la página con su texto (el link va dentro del texto)."""
    with open(ruta_imagen, "rb") as f:
        r = requests.post(f"{GRAPH}/{FB_PAGE_ID}/photos",
                          data={"message": texto, "published": "true", "access_token": _token()},
                          files={"source": f})
    return _revisar(r)["post_id"]


def _esperar_y_publicar(cont_id, tk, espera_max, ensayo):
    inicio = time.time()
    while True:
        estado = _revisar(requests.get(f"{GRAPH}/{cont_id}",
                                       params={"fields": "status_code,status", "access_token": tk}))
        if estado.get("status_code") == "FINISHED":
            break
        if estado.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram no pudo procesar el video: {estado}")
        if time.time() - inicio > espera_max:
            raise RuntimeError("Instagram tardó demasiado en procesar el video")
        time.sleep(10)
    if ensayo:
        return f"ENSAYO OK (procesado, sin publicar): contenedor {cont_id}"
    pub = _revisar(requests.post(f"{GRAPH}/{IG_USER_ID}/media_publish",
                                 data={"creation_id": cont_id, "access_token": tk}))
    return pub["id"]


def _subida_directa(ruta_video, texto, tk):
    """Método 1: subida del archivo a rupload.facebook.com (no necesita URL pública)."""
    cont = _revisar(requests.post(f"{GRAPH}/{IG_USER_ID}/media", data={
        "media_type": "REELS", "upload_type": "resumable", "caption": texto,
        "share_to_feed": "true", "access_token": tk}))
    with open(ruta_video, "rb") as f:
        datos = f.read()
    r = requests.post(f"https://rupload.facebook.com/ig-api-upload/{cont['id']}",
                      headers={"Authorization": f"OAuth {tk}", "offset": "0",
                               "file_size": str(len(datos)), "Content-Type": "application/octet-stream"},
                      data=datos)
    if r.status_code >= 400:
        raise RuntimeError(f"rupload {r.status_code}: {r.text[:500]}")
    return cont["id"]


def _desde_url(video_url, texto, tk):
    """Método 2: Instagram descarga el video desde una URL pública."""
    cont = _revisar(requests.post(f"{GRAPH}/{IG_USER_ID}/media", data={
        "media_type": "REELS", "video_url": video_url, "caption": texto,
        "share_to_feed": "true", "access_token": tk}))
    return cont["id"]


def publicar_reel_instagram(ruta_video, texto, espera_max=300, ensayo=False, video_url=None):
    """Sube un video como Reel de Instagram.

    Intenta la subida directa; si falla y hay video_url (copia pública del mismo video), usa esa.
    Con ensayo=True hace todo (crear, subir y procesar) menos publicar: no aparece nada en Instagram."""
    tk = _token()
    try:
        cont_id = _subida_directa(ruta_video, texto, tk)
        print("Subida directa OK")
    except Exception as e:
        print(f"Subida directa falló: {e}")
        if not video_url:
            raise
        print("Probando con la URL pública:", video_url)
        cont_id = _desde_url(video_url, texto, tk)
    return _esperar_y_publicar(cont_id, tk, espera_max, ensayo)
