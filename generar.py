"""Uso: python generar.py productos.txt salida/

Lee un link de Mercado Libre por línea (líneas con # se ignoran) y por cada producto crea
una carpeta con: datos.json, foto.png, medidor.mp4 (reel IG), portada.jpg (4:5), facebook.jpg (1:1),
historia.jpg (9:16), instagram.txt, facebook.txt e historia.txt.
"""
import datetime
import json
import os
import shutil
import sys

from PIL import Image

from ofertometro.copys import copy_facebook, copy_instagram, kit_historia
from ofertometro.medidor import DESCUENTO_MINIMO
from ofertometro.mercadolibre import descargar_imagen, obtener_producto
from ofertometro.piezas import historia, portada_reel, post_facebook
from ofertometro.nombres import gancho_precio
from ofertometro.reel import generar_reel


def ahora_cdmx():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-6)))


def escribir_textos(p, carpeta, numero, fecha):
    """Copys de IG, FB y kit de historia (rápido; se rehace con la hora de cada publicación)."""
    for nombre, texto in (("instagram.txt", copy_instagram(p, numero, fecha)),
                          ("facebook.txt", copy_facebook(p, numero, fecha)),
                          ("historia.txt", kit_historia(p, numero))):
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(texto + "\n")
    with open(os.path.join(carpeta, "datos.json"), "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)


def generar_producto(p, carpeta, numero, fecha, foto=None):
    """Crea todas las piezas de un producto en la carpeta. Si ya hay foto.png, la reutiliza."""
    os.makedirs(carpeta, exist_ok=True)
    foto = foto or os.path.join(carpeta, "foto.png")
    if not os.path.exists(foto):
        crudo = descargar_imagen(p["imagen"], os.path.join(carpeta, "foto_original"))
        Image.open(crudo).convert("RGB").save(foto)
        os.remove(crudo)
    generar_reel(p, foto, os.path.join(carpeta, "medidor.mp4"), numero, cierre_logo=2, gancho=gancho_precio(p))
    portada_reel(p, foto, os.path.join(carpeta, "portada.jpg"))
    post_facebook(p, foto, os.path.join(carpeta, "facebook.jpg"))
    historia(p, foto, os.path.join(carpeta, "historia.jpg"))
    escribir_textos(p, carpeta, numero, fecha)


def main(lista, salida):
    os.makedirs(salida, exist_ok=True)
    fecha = ahora_cdmx().strftime("%d/%m/%Y %H:%M")
    links = [l.strip() for l in open(lista, encoding="utf-8") if l.strip() and not l.startswith("#")]
    links = list(dict.fromkeys(links))   # sin links repetidos
    numero = 0
    vistos = set()                       # ni el mismo producto con dos links distintos
    for link in links:
        try:
            p = obtener_producto(link)
        except Exception as e:  # un link malo no detiene a los demás
            print(f"ERROR leyendo {link}: {e}")
            continue
        if not p["precio"] or p["descuento"] < DESCUENTO_MINIMO:
            print(f"Se omite (sin descuento suficiente): {p['titulo'] or link}")
            continue
        if p["titulo"] in vistos:
            print(f"Se omite (repetido): {p['titulo']}")
            continue
        vistos.add(p["titulo"])
        numero += 1
        try:
            generar_producto(p, os.path.join(salida, f"{numero:02d}"), numero, fecha)
        except Exception as e:
            print(f"ERROR generando {link}: {e}")
            shutil.rmtree(os.path.join(salida, f"{numero:02d}"), ignore_errors=True)
            numero -= 1
            continue
        print(f"#{numero} listo: {p['titulo']} (-{p['descuento']}%)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
