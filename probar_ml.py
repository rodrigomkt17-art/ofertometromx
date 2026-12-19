"""Prueba de la API de Mercado Libre (versión 2): busca de dónde sacar el precio de los más vendidos.
Solo consulta; no publica nada."""
import json

from ofertometro import ml_api


def corto(x, n=180):
    return json.dumps(x, ensure_ascii=False)[:n]


def main():
    tk = ml_api.token()
    print("Token OK")
    st, cats = ml_api.categorias(tk)
    for c in cats[:3]:
        st, hv = ml_api.mas_vendidos(tk, c["id"])
        print(f"\n== {c['name']} ({c['id']})")
        for e in hv.get("content", [])[:4]:
            print(f"-- #{e['position']} {e['type']} {e['id']}")
            if e["type"] == "PRODUCT":
                s, d = ml_api.get(f"/products/{e['id']}", tk)
                print(f"   products {s}: buy_box={corto(d.get('buy_box_winner'), 120)} permalink={d.get('permalink')}")
                s, d = ml_api.get(f"/products/{e['id']}/items", tk)
                print(f"   products/items {s}: {corto(d, 300)}")
            elif e["type"] == "ITEM":
                s, d = ml_api.get(f"/items/{e['id']}", tk)
                print(f"   items {s}: price={d.get('price')} original={d.get('original_price')} link={d.get('permalink')}")
                s, d = ml_api.get(f"/items/{e['id']}/sale_price", tk, context="channel_marketplace")
                print(f"   sale_price {s}: {corto(d)}")
            else:
                s, d = ml_api.get(f"/user-products/{e['id']}", tk)
                print(f"   user-products {s}: {corto(d, 250)}")
            s, d = ml_api.get(f"/items", tk, ids=e["id"])
            print(f"   items?ids {s}: {corto(d, 200)}")


if __name__ == "__main__":
    main()
