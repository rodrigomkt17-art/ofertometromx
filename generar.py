"""Uso: python generar.py productos.txt salida/

Lee un link de Mercado Libre por línea (líneas con # se ignoran) y por cada producto crea
una carpeta con: datos.json, foto.png, medidor.mp4 (reel IG), portada.jpg (4:5), facebook.jpg (1:1),
historia.jpg (9:16), instagram.txt, facebook.txt e historia.txt.
"""
import datetime
import json
import os
import sys

from PIL import Image

from ofertometro.copys import copy_facebook, copy_instagram, kit_historia
from ofertometro.medidor import DESCUENTO_MINIMO
from ofertometro.mercadolibre import descargar_imagen, obtener_producto
from ofertometro.piezas import historia, portada_reel, post_facebook
from ofertometro.reel import generar_reel


def main(lista, salida):
    os.makedirs(salida, exist_ok=True)
    zona = datetime.timezone(datetime.timedelta(hours=-6))
    fecha = datetime.datetime.now(zona).strftime("%d/%m/%Y %H:%M")
    links = [l.strip() for l in open(lista, encoding="utf-8") if l.strip() and not l.startswith("#")]
    numero = 0
    for link in links:
        try:
            p = obtener_producto(link)
        except Exception as e:  # un link malo no detiene a los demás
            print(f"ERROR leyendo {link}: {e}")
            continue
        if not p["precio"] or p["descuento"] < DESCUENTO_MINIMO:
            print(f"Se omite (sin descuento suficiente): {p['titulo'] or link}")
            continue
        numero += 1
        carpeta = os.path.join(salida, f"{numero:02d}")
        os.makedirs(carpeta, exist_ok=True)
        crudo = descargar_imagen(p["imagen"], os.path.join(carpeta, "foto_original"))
        foto = os.path.join(carpeta, "foto.png")
        Image.open(crudo).convert("RGB").save(foto)
        os.remove(crudo)
        generar_reel(p, foto, os.path.join(carpeta, "medidor.mp4"), numero)
        portada_reel(p, foto, os.path.join(carpeta, "portada.jpg"))
        post_facebook(p, foto, os.path.join(carpeta, "facebook.jpg"))
        historia(p, foto, os.path.join(carpeta, "historia.jpg"))
        for nombre, texto in (("instagram.txt", copy_instagram(p, numero, fecha)),
                              ("facebook.txt", copy_facebook(p, numero, fecha)),
                              ("historia.txt", kit_historia(p, numero))):
            with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
                f.write(texto + "\n")
        with open(os.path.join(carpeta, "datos.json"), "w", encoding="utf-8") as f:
            json.dump(p, f, ensure_ascii=False, indent=2)
        print(f"#{numero} listo: {p['titulo']} (-{p['descuento']}%)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
