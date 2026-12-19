"""API oficial de Mercado Libre (app OfertómetroMX).

El Client ID es público; la Secret Key se lee del secreto ML_CLIENT_SECRET.
"""
import os

import requests

API = "https://api.mercadolibre.com"
CLIENT_ID = "8049350570298865"
SITIO = "MLM"


def token():
    secreto = os.environ.get("ML_CLIENT_SECRET")
    if not secreto:
        raise RuntimeError("Falta el secreto ML_CLIENT_SECRET")
    r = requests.post(f"{API}/oauth/token", data={
        "grant_type": "client_credentials", "client_id": CLIENT_ID, "client_secret": secreto},
        headers={"accept": "application/json"}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"Token ML {r.status_code}: {r.text[:300]}")
    return r.json()["access_token"]


def get(ruta, tk, **params):
    r = requests.get(f"{API}{ruta}", params=params, headers={"Authorization": f"Bearer {tk}"}, timeout=30)
    try:
        datos = r.json()
    except ValueError:
        datos = {"texto": r.text[:200]}
    return r.status_code, datos


def categorias(tk):
    return get(f"/sites/{SITIO}/categories", tk)


def mas_vendidos(tk, categoria):
    """Top 20 más vendidos de una categoría: lista de {id, position, type (ITEM/PRODUCT)}."""
    return get(f"/highlights/{SITIO}/category/{categoria}", tk)


def detalle(tk, entrada):
    """Precio, precio anterior y link de un ITEM o PRODUCT de la lista de más vendidos."""
    if entrada["type"] == "ITEM":
        st, d = get(f"/items/{entrada['id']}", tk)
        if st != 200:
            return st, d
        return st, {"titulo": d.get("title"), "precio": d.get("price"), "precio_antes": d.get("original_price"),
                    "link": d.get("permalink"), "imagen": (d.get("pictures") or [{}])[0].get("secure_url")}
    st, d = get(f"/products/{entrada['id']}", tk)
    if st != 200:
        return st, d
    bb = d.get("buy_box_winner") or {}
    return st, {"titulo": d.get("name"), "precio": bb.get("price"), "precio_antes": bb.get("original_price"),
                "link": d.get("permalink"), "imagen": (d.get("pictures") or [{}])[0].get("url")}
