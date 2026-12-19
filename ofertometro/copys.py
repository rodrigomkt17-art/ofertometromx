"""Textos para Instagram, Facebook y el kit de historias."""
from .estilo import dinero, etiquetas
from .medidor import nombre

AVISO = "Precios y disponibilidad sujetos a cambio; revisa todos los detalles en el link del producto."
HASHTAGS = "#ofertas #mercadolibre #descuentos #ofertasmexico #ofertometro"
EMOJI = {"Buena": "🟢", "Muy buena": "🟡", "Ofertón": "🟠", "Está que arde": "🔴"}


def _cuerpo(p, numero, fecha):
    niv = nombre(p["descuento"])
    lineas = [f"{EMOJI[niv]} Ofertómetro: {niv.upper()} (-{p['descuento']}%)", "", p["titulo"]]
    if p.get("precio_antes"):
        lineas.append(f"Antes {dinero(p['precio_antes'])} → Hoy {dinero(p['precio'])}")
    else:
        lineas.append(f"Hoy {dinero(p['precio'])}")
    extra = etiquetas(p)
    if extra:
        lineas.append(" · ".join(extra))
    return lineas


def copy_instagram(p, numero, fecha):
    l = _cuerpo(p, numero, fecha)
    l += ["", "🔗 Link en historias y en la bio", "", AVISO, "", HASHTAGS, "", f"Precio revisado el {fecha}."]
    return "\n".join(l)


def copy_facebook(p, numero, fecha):
    l = _cuerpo(p, numero, fecha)
    l += ["", f"🔗 Cómpralo aquí: {p['link']}", "", AVISO, "", HASHTAGS, "", f"Precio revisado el {fecha}."]
    return "\n".join(l)


def kit_historia(p, numero):
    niv = nombre(p["descuento"])
    return (f"Producto: {p['titulo']}\n"
            f"Imagen: historia.jpg (deja el sticker en el espacio libre de abajo)\n"
            f"Sticker de link: {p['link']}\n"
            f"Destacada: {EMOJI[niv]} {niv}. Déjala 2 o 3 días y luego quítala.")


def copy_reel_modelo(p, numero, fecha, red="instagram"):
    """Mismo copy que el post normal; la etiqueta "Hecho con IA" se pone al subir el video."""
    return copy_instagram(p, numero, fecha) if red == "instagram" else copy_facebook(p, numero, fecha)
