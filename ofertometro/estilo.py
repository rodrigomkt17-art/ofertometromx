"""Fuentes, colores y utilidades de dibujo compartidas."""
import os
from PIL import ImageFont

FUENTES = os.environ.get("OFERTOMETRO_FUENTES", "/usr/share/fonts/opentype/inter/")
FONDO = (17, 18, 20)
BLANCO = (255, 255, 255)
GRIS = (154, 158, 166)
HANDLE = "@ofertometro.mx"


def fuente(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), max(6, int(tam)))


def dinero(v):
    return "$" + (format(int(v), ",") if float(v).is_integer() else format(v, ",.2f"))


def recortar(draw, texto, font, ancho):
    """Corta el texto con '…' para que quepa en el ancho dado."""
    if draw.textlength(texto, font=font) <= ancho:
        return texto
    while texto and draw.textlength(texto + "…", font=font) > ancho:
        texto = texto[:-1]
    return texto.rstrip() + "…"


def etiquetas(p):
    """Hasta 3 etiquetas: estrellas, meses sin intereses y envío."""
    out = []
    if p.get("estrellas"):
        out.append(f"★ {p['estrellas']:.1f}")
    if p.get("msi"):
        meses, monto = p["msi"]
        out.append(f"{meses} MSI de {dinero(round(monto))}")
    if p.get("envio_gratis"):
        out.append("Envío gratis · FULL" if p.get("full") else "Envío gratis")
    return out[:3]
