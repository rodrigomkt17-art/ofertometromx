"""Prueba con token de USUARIO de Mercado Libre (flujo authorization_code).

Recibe el código TG-... de un solo uso, lo cambia por un token y prueba si así sí salen los precios.
No imprime el token ni lo guarda. No publica nada.
"""
import json
import os
import re

import requests

from ofertometro import ml_api


def main():
    code = os.environ["ML_CODE"].strip()
    m = re.search(r"(TG-[A-Za-z0-9-]+)", code)   # acepta el código solo o la dirección completa
    code = m.group(1) if m else code
    print("Código recibido:", code[:6] + "…", "largo", len(code))
    r = requests.post(f"{ml_api.API}/oauth/token", data={
        "grant_type": "authorization_code", "client_id": ml_api.CLIENT_ID,
        "client_secret": os.environ["ML_CLIENT_SECRET"], "code": code,
        "redirect_uri": "https://www.google.com"}, headers={"accept": "application/json"}, timeout=30)
    if r.status_code != 200:
        print("No se pudo cambiar el código:", r.status_code, r.text[:300])
        raise SystemExit(1)
    tk = r.json()["access_token"]
    print("Token de usuario OK (scopes:", r.json().get("scope"), ")")
    st, cats = ml_api.categorias(tk)
    for c in cats[:3]:
        s, hv = ml_api.mas_vendidos(tk, c["id"])
        print(f"\n== {c['name']}: más vendidos {s}")
        for e in hv.get("content", [])[:3]:
            print(f"-- #{e['position']} {e['type']} {e['id']}")
            for ruta, params in ((f"/products/{e['id']}/items", {}), (f"/products/{e['id']}", {}), (f"/items/{e['id']}", {})):
                s2, d = ml_api.get(ruta, tk, **params)
                txt = json.dumps(d, ensure_ascii=False)
                if ruta.endswith("/items") and s2 == 200:
                    res = d.get("results") or []
                    txt = json.dumps([{k: x.get(k) for k in ("item_id", "price", "original_price", "official_store_id")} for x in res[:2]], ensure_ascii=False)
                elif ruta.startswith("/products/") and s2 == 200:
                    txt = json.dumps({"name": d.get("name"), "buy_box": d.get("buy_box_winner")}, ensure_ascii=False)
                print(f"   {ruta} {s2}: {txt[:220]}")


if __name__ == "__main__":
    main()
