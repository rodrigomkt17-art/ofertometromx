"""Genera la lista del día con los más vendidos de cada categoría de Mercado Libre México.

Sale en lista/mas-vendidos.md (con links a cada producto) para que Pirru elija y genere sus meli.la.
Solo consulta; no publica nada.
"""
import datetime
import os
import re

from ofertometro import ml_api

POR_CATEGORIA = 10


def slug(t):
    t = t.lower()
    for a, b in zip("áéíóúüñ", "aeiouun"):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:80]


def main():
    tk = ml_api.token()
    st, cats = ml_api.categorias(tk)
    zona = datetime.timezone(datetime.timedelta(hours=-6))
    hoy = datetime.datetime.now(zona).strftime("%d/%m/%Y %H:%M")
    lineas = [f"# Más vendidos de Mercado Libre — {hoy}", "",
              "Elige los que quieras, genera su **meli.la** en tu Central de Afiliados y pégalos en `productos.txt`.",
              "El sistema revisa precio y descuento y descarta los que no tienen oferta.", ""]
    total = 0
    for c in cats:
        s, hv = ml_api.mas_vendidos(tk, c["id"])
        if s != 200:
            continue
        filas = []
        for e in hv.get("content", [])[:POR_CATEGORIA]:
            nombre = None
            if e["type"] == "PRODUCT":
                s2, d = ml_api.get(f"/products/{e['id']}", tk)
                nombre = d.get("name") if s2 == 200 else None
                link = f"https://www.mercadolibre.com.mx/{slug(nombre or 'producto')}/p/{e['id']}"
            elif e["type"] == "ITEM":
                s2, d = ml_api.get(f"/items/{e['id']}", tk)
                nombre = d.get("title") if s2 == 200 else None
                link = d.get("permalink") or f"https://articulo.mercadolibre.com.mx/{e['id'][:3]}-{e['id'][3:]}"
            else:
                continue
            if not nombre:
                continue
            filas.append(f"{e['position']}. [{nombre}]({link})")
        if filas:
            lineas += [f"## {c['name']}", ""] + filas + [""]
            total += len(filas)
    os.makedirs("lista", exist_ok=True)
    with open("lista/mas-vendidos.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    print(f"Lista lista: {total} productos en {len(cats)} categorías")


if __name__ == "__main__":
    main()
