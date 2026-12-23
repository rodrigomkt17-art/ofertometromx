"""Uso: python armar_reel_escena.py reels/<nombre> LINK_MELI escena.mp4 [foto_portada]

Arma el reel de la modelo sin voz: la escena de fondo, la información del producto encima, música al azar y
cierre con logo. Deja en la carpeta lo que pide publicar_reel_modelo.py: video.mp4, portada.jpg y link.txt,
más datos.json con el precio que quedó escrito en el video.
"""
import json
import os
import sys

from ofertometro.medidor import DESCUENTO_MINIMO
from ofertometro.mercadolibre import obtener_producto
from ofertometro.reel_escena import generar_reel_escena, portada_escena
from publicar import preparar_video_ig


def main(carpeta, link, escena, foto=None):
    p = obtener_producto(link)
    if not p["precio"] or p["descuento"] < DESCUENTO_MINIMO:
        sys.exit(f"El producto no tiene descuento suficiente ({p['descuento']}%).")
    os.makedirs(carpeta, exist_ok=True)
    mudo = os.path.join(carpeta, "sin-audio.mp4")
    generar_reel_escena(p, escena, mudo)
    preparar_video_ig(mudo, os.path.join(carpeta, "video.mp4"))
    os.remove(mudo)
    if foto:
        portada_escena(p, foto, os.path.join(carpeta, "portada.jpg"))
    with open(os.path.join(carpeta, "link.txt"), "w", encoding="utf-8") as f:
        f.write(link + "\n")
    with open(os.path.join(carpeta, "datos.json"), "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    print(f"Listo: {carpeta} · {p['titulo']} · ${p['precio']:,.2f} (-{p['descuento']}%)")


if __name__ == "__main__":
    main(*sys.argv[1:5])
