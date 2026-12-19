"""Fuentes, colores y utilidades de dibujo compartidas."""
import os
from PIL import Image, ImageFont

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


def envolver(draw, texto, font, ancho):
    """Parte el texto en renglones que quepan en el ancho dado (sin cortar palabras)."""
    renglones, actual = [], ""
    for palabra in texto.split():
        prueba = (actual + " " + palabra).strip()
        if draw.textlength(prueba, font=font) <= ancho or not actual:
            actual = prueba
        else:
            renglones.append(actual)
            actual = palabra
    if actual:
        renglones.append(actual)
    return renglones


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


LOGO = os.path.join(os.path.dirname(__file__), "recursos", "logo.png")


def pegar_logo(img, tam, esquina_der, y, margen=56):
    """Pega el logo redondo (con transparencia) en una esquina superior."""
    logo = Image.open(LOGO).convert("RGBA").resize((tam, tam), Image.LANCZOS)
    x = img.width - margen - tam if esquina_der else margen
    img.paste(logo, (x, y), logo)
