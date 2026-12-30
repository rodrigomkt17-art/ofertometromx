"""Publicación en la página de Facebook y en Instagram con la API Graph de Meta.

El token de la página se lee de la variable de entorno META_PAGE_TOKEN
(en GitHub es un secreto del repositorio; nunca se escribe en el código).
"""
import datetime
import os
import time

import requests

VERSION = "v27.0"
GRAPH = f"https://graph.facebook.com/{VERSION}"
FB_PAGE_ID = "1477012232168540"      # Página Ofertómetromx
IG_USER_ID = "17841463704423773"     # @ofertometro.mx


# Si existe este archivo en la raíz del repo, lo automático sale solo en Facebook (Instagram en revisión).
PAUSA_IG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pausa-instagram.txt")


def instagram_en_pausa():
    return os.path.exists(PAUSA_IG)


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


class PublicacionIncierta(RuntimeError):
    """Se pidió publicar e Instagram contestó con error. NUNCA se reintenta: a veces sí publicó (29 dic 2026: 4 repetidos)."""


def publicadas_instagram():
    """Horas (CDMX, sin zona) de lo último que hay en la cuenta. Falla si Instagram no da acceso (cuenta en revisión)."""
    data = _revisar(requests.get(f"{GRAPH}/{IG_USER_ID}/media", timeout=30,
                                 params={"fields": "timestamp", "limit": 25, "access_token": _token()}))
    cdmx = datetime.timezone(datetime.timedelta(hours=-6))
    return [datetime.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(cdmx).replace(tzinfo=None)
            for m in data.get("data", [])]


def _buscar_publicado(texto, tk, desde, espera=60):
    """Busca en la cuenta un reel con ese texto publicado después de "desde" (hora epoch). Devuelve su id o None."""
    fin = time.time() + espera
    while True:
        try:
            data = _revisar(requests.get(f"{GRAPH}/{IG_USER_ID}/media", timeout=30,
                                         params={"fields": "id,caption,timestamp", "limit": 10, "access_token": tk}))
            for m in data.get("data", []):
                hora = datetime.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z").timestamp()
                if hora >= desde - 60 and (m.get("caption") or "").strip() == texto.strip():
                    return m["id"]
        except Exception as e:
            print(f"Instagram: no se pudo revisar si ya salió: {e}")
        if time.time() >= fin:
            return None
        time.sleep(10)


def _esperar_y_publicar(cont_id, tk, espera_max, ensayo, texto=""):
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
    desde = time.time()
    try:
        pub = _revisar(requests.post(f"{GRAPH}/{IG_USER_ID}/media_publish",
                                     data={"creation_id": cont_id, "access_token": tk}))
        return pub["id"]
    except Exception as e:
        print(f"Instagram contestó con error al publicar; reviso si de todos modos salió: {e}")
        ya = _buscar_publicado(texto, tk, desde)
        if ya:
            return ya
        raise PublicacionIncierta(f"Instagram contestó con error al publicar y el reel no aparece; no se reintenta: {e}")


def _datos_reel(texto, tk, cover_url):
    d = {"media_type": "REELS", "caption": texto, "share_to_feed": "true", "access_token": tk}
    if cover_url:
        d["cover_url"] = cover_url   # portada personalizada (URL pública de la imagen)
    return d


def _subida_directa(ruta_video, texto, tk, cover_url=None):
    """Método 1: subida del archivo a rupload.facebook.com (no necesita URL pública)."""
    cont = _revisar(requests.post(f"{GRAPH}/{IG_USER_ID}/media",
                                  data={**_datos_reel(texto, tk, cover_url), "upload_type": "resumable"}))
    with open(ruta_video, "rb") as f:
        datos = f.read()
    r = requests.post(f"https://rupload.facebook.com/ig-api-upload/{cont['id']}",
                      headers={"Authorization": f"OAuth {tk}", "offset": "0",
                               "file_size": str(len(datos)), "Content-Type": "application/octet-stream"},
                      data=datos)
    if r.status_code >= 400:
        raise RuntimeError(f"rupload {r.status_code}: {r.text[:500]}")
    return cont["id"]


def _desde_url(video_url, texto, tk, cover_url=None):
    """Método 2: Instagram descarga el video desde una URL pública."""
    cont = _revisar(requests.post(f"{GRAPH}/{IG_USER_ID}/media",
                                  data={**_datos_reel(texto, tk, cover_url), "video_url": video_url}))
    return cont["id"]


def publicar_reel_instagram(ruta_video, texto, espera_max=300, ensayo=False, video_url=None, cover_url=None):
    """Sube un video como Reel de Instagram.

    Prueba en orden: subida directa, URL pública (si hay video_url) y, si la portada (cover_url) causa
    el error, repite todo sin portada. Con ensayo=True hace todo (crear, subir y procesar) menos publicar."""
    tk = _token()
    portadas = [cover_url, None] if cover_url else [None]
    errores = []
    for portada in portadas:
        intentos = [("subida directa", lambda: _subida_directa(ruta_video, texto, tk, portada))]
        if video_url:
            intentos.append(("URL pública", lambda: _desde_url(video_url, texto, tk, portada)))
        for nombre, crear in intentos:
            etiqueta = f"{nombre}{' con portada' if portada else ' sin portada'}"
            try:
                cont_id = crear()
                print(f"Instagram: {etiqueta} -> contenedor creado, procesando…")
                return _esperar_y_publicar(cont_id, tk, espera_max, ensayo, texto)
            except PublicacionIncierta:
                raise
            except Exception as e:
                print(f"Instagram: {etiqueta} falló: {e}")
                errores.append(f"{etiqueta}: {e}")
    raise RuntimeError("Instagram no aceptó el reel. Intentos:\n  " + "\n  ".join(errores))


def publicar_video_facebook(ruta_video, texto, ensayo=False):
    """Sube un video (reel con modelo) a la página de Facebook con su texto.

    Con ensayo=True solo revisa que el archivo exista y que el token sirva; no sube nada."""
    tk = _token()
    if ensayo:
        _revisar(requests.get(f"{GRAPH}/{FB_PAGE_ID}", params={"fields": "name", "access_token": tk}))
        return f"ENSAYO OK (Facebook): se subiría {os.path.basename(ruta_video)} ({os.path.getsize(ruta_video) // 1024} KB)"
    with open(ruta_video, "rb") as f:
        r = requests.post(f"https://graph-video.facebook.com/{VERSION}/{FB_PAGE_ID}/videos",
                          data={"description": texto, "published": "true", "access_token": tk},
                          files={"source": f}, timeout=600)
    return _revisar(r)["id"]
