"""Uso: python publicar_reel_modelo.py reels/<nombre> MODO URL_BASE

La carpeta trae: video.mp4 (reel editado y aprobado), portada.jpg (4:5) y link.txt (meli.la del producto).
MODO: ensayo | ambos | instagram | facebook.  En ensayo no se publica nada.
URL_BASE: URL pública de la raíz del repo (para la portada y el respaldo del video en Instagram).
Antes de publicar revisa el precio; si ya no tiene descuento suficiente, no publica.
"""
import json
import os
import sys

import generar
from ofertometro import publicar
from ofertometro.copys import copy_reel_modelo
from ofertometro.medidor import DESCUENTO_MINIMO
from ofertometro.mercadolibre import obtener_producto


def main(carpeta, modo, url_base):
    link = open(os.path.join(carpeta, "link.txt"), encoding="utf-8").read().strip()
    p = obtener_producto(link)
    if not p["precio"] or p["descuento"] < DESCUENTO_MINIMO:
        sys.exit(f"No se publica: el producto ya no tiene descuento suficiente ({p['descuento']}%).")
    # Reel sin voz: el precio va escrito en el video. Si subió, ya no se publica (si bajó, el copy lleva el nuevo).
    datos = os.path.join(carpeta, "datos.json")
    if os.path.exists(datos):
        en_video = json.load(open(datos, encoding="utf-8"))["precio"]
        if p["precio"] > en_video:
            sys.exit(f"No se publica: el video dice ${en_video:,.2f} y hoy cuesta ${p['precio']:,.2f}. Hay que rearmarlo.")
    fecha = generar.ahora_cdmx().strftime("%d/%m/%Y %H:%M")
    texto_ig = copy_reel_modelo(p, 1, fecha, "instagram")
    texto_fb = copy_reel_modelo(p, 1, fecha, "facebook")
    print(f"Precio de hoy: ${p['precio']:,.0f} (-{p['descuento']}%)\n\n--- Instagram ---\n{texto_ig}\n\n--- Facebook ---\n{texto_fb}\n")
    video = os.path.join(carpeta, "video.mp4")
    base = f"{url_base.rstrip('/')}/{carpeta.strip('/')}"
    portada = f"{base}/portada.jpg" if os.path.exists(os.path.join(carpeta, "portada.jpg")) else None
    ensayo = modo == "ensayo"
    print(f"Video: {os.path.getsize(video) // 1024} KB · portada: {portada or 'sin portada'}")
    fallos = []
    sin_ig = modo == "ambos" and publicar.instagram_en_pausa()
    if modo == "ambos" and not sin_ig:
        try:
            publicar.publicadas_instagram()
        except Exception as e:
            print(f"Instagram no da acceso a la cuenta: {e}")
            sin_ig = True
    if sin_ig:
        print("Instagram: pendiente (en pausa)")
        modo = "facebook"
    if modo in ("ensayo", "ambos", "instagram"):
        try:
            print("Instagram:", publicar.publicar_reel_instagram(video, texto_ig, espera_max=600, ensayo=ensayo,
                                                                 video_url=f"{base}/video.mp4", cover_url=portada))
        except Exception as e:
            print(f"ERROR Instagram: {e}")
            fallos.append("Instagram")
    if modo in ("ensayo", "ambos", "facebook"):
        try:
            print("Facebook:", publicar.publicar_video_facebook(video, texto_fb, ensayo=ensayo))
        except Exception as e:
            print(f"ERROR Facebook: {e}")
            fallos.append("Facebook")
    if fallos:
        sys.exit("Falló: " + ", ".join(fallos))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
