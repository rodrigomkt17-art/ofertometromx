"""Prueba de la API de Mercado Libre: token, categorías, más vendidos y precios. No publica nada."""
import json

from ofertometro import ml_api


def main():
    tk = ml_api.token()
    print("Token OK")
    st, cats = ml_api.categorias(tk)
    print(f"Categorías: {st} ({len(cats) if isinstance(cats, list) else cats})")
    resumen = []
    for c in (cats if isinstance(cats, list) else [])[:12]:
        st, hv = ml_api.mas_vendidos(tk, c["id"])
        lista = hv.get("content", []) if isinstance(hv, dict) else []
        print(f"\n== {c['name']} ({c['id']}): más vendidos {st}, {len(lista)} resultados")
        if st != 200:
            print("   ", json.dumps(hv, ensure_ascii=False)[:200])
            continue
        for e in lista[:5]:
            st2, d = ml_api.detalle(tk, e)
            if st2 != 200:
                print(f"   #{e['position']} {e['type']} {e['id']}: detalle {st2} {json.dumps(d, ensure_ascii=False)[:150]}")
                continue
            pct = round(100 * (1 - d["precio"] / d["precio_antes"])) if d.get("precio") and d.get("precio_antes") else 0
            print(f"   #{e['position']} {d['titulo'][:60]} | ${d['precio']} antes ${d['precio_antes']} (-{pct}%)")
            resumen.append({**d, "categoria": c["name"], "posicion": e["position"], "descuento": pct})
    with open("ml_prueba.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)
    print(f"\nTotal con detalle: {len(resumen)}; con descuento >=15%: {sum(r['descuento'] >= 15 for r in resumen)}")


if __name__ == "__main__":
    main()
