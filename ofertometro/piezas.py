"""Piezas fijas: post de Facebook (1:1), portada del reel (4:5) e historia (9:16)."""
from PIL import Image, ImageDraw

from .estilo import BLANCO, FONDO, GRIS, dinero, envolver, etiquetas, fuente, pegar_logo
from .medidor import COLORES, nivel
from .reel import _medidor

GRIS_CHIP = (42, 44, 49)


def _logo(img, tam, y, x=44):
    """Logo redondo arriba a la izquierda (se pega al final para que quede encima de todo)."""
    pegar_logo(img, tam, False, y, x)


def _tarjeta(img, imagen, caja, radio=32):
    x0, y0, x1, y1 = caja
    w, h = x1 - x0, y1 - y0
    t = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(t).rounded_rectangle((0, 0, w - 1, h - 1), radio, fill=BLANCO)
    foto = Image.open(imagen).convert("RGB")
    s = min((w - 40) / foto.width, (h - 30) / foto.height)
    foto = foto.resize((int(foto.width * s), int(foto.height * s)), Image.LANCZOS)
    t.paste(foto, ((w - foto.width) // 2, (h - foto.height) // 2))
    img.paste(t, (x0, y0), t)


def _nombre(d, texto, x, y, ancho, presupuesto, t_max, t_min=24):
    """Nombre completo, sin cortar: achica la letra hasta que quepa en el alto disponible."""
    for t in range(t_max, t_min - 1, -2):
        f = fuente("Inter-SemiBold.otf", t)
        renglones = envolver(d, texto, f, ancho)
        alto = int(t * 1.22)
        if len(renglones) * alto <= presupuesto:
            break
    for n, r in enumerate(renglones):
        d.text((x, y + n * alto), r, font=f, fill=BLANCO)
    return y + len(renglones) * alto


def _precios(d, p, x, y, t_antes, t_precio, ancho_max):
    """Precio anterior tachado y precio de hoy. Devuelve la y final."""
    if p.get("precio_antes"):
        fa = fuente("Inter-Regular.otf", t_antes)
        antes = "Antes " + dinero(p["precio_antes"])
        d.text((x, y), antes, font=fa, fill=GRIS)
        x0 = x + d.textlength("Antes ", font=fa)
        x1 = x + d.textlength(antes, font=fa)
        d.line((x0, y + t_antes * 0.66, x1, y + t_antes * 0.54), fill=COLORES[3], width=max(4, t_antes // 7))
        y += int(t_antes * 1.25)
    precio = dinero(p["precio"])
    while t_precio > 50 and d.textlength(precio, font=fuente("InterDisplay-Black.otf", t_precio)) > ancho_max:
        t_precio -= 4
    d.text((x, y), precio, font=fuente("InterDisplay-Black.otf", t_precio), fill=BLANCO)
    return y + int(t_precio * 1.05)


def _chips(d, chips, x, y, tam=28, alto=52):
    f = fuente("Inter-Bold.otf", tam)
    for c in chips:
        tw = d.textlength(c, font=f)
        d.rounded_rectangle((x, y, x + tw + 32, y + alto), alto // 2, fill=GRIS_CHIP)
        d.text((x + 16, y + alto // 2), c, font=f, fill=BLANCO, anchor="lm")
        x += tw + 44


def _chips_en_renglones(d, chips, x, y, ancho, tam=28, alto=52):
    """Chips que bajan de renglón si no caben. Devuelve la y final."""
    f = fuente("Inter-Bold.otf", tam)
    cx = x
    for c in chips:
        tw = d.textlength(c, font=f) + 32
        if cx > x and cx + tw > x + ancho:
            cx, y = x, y + alto + 12
        d.rounded_rectangle((cx, y, cx + tw, y + alto), alto // 2, fill=GRIS_CHIP)
        d.text((cx + 16, y + alto // 2), c, font=f, fill=BLANCO, anchor="lm")
        cx += tw + 12
    return y + alto


def _medidor_fijo(img, d, pct, centro, r, sw, t_pct):
    idx, etiqueta, color, frac = nivel(pct)
    _medidor(img, frac, 180 - 180 * frac, color, centro=centro, R=r, SW=sw)
    d.text((centro[0], centro[1] + r * 0.62), f"-{pct}%", font=fuente("InterDisplay-Black.otf", t_pct), fill=color, anchor="mm")


def _banda(d, x0, y0, x1, y1, color, etiqueta, tam):
    d.rounded_rectangle((x0, y0, x1, y1), (y1 - y0) // 4, fill=color)
    d.text(((x0 + x1) // 2, (y0 + y1) // 2), etiqueta, font=fuente("InterDisplay-Black.otf", tam), fill=(17, 17, 17), anchor="mm")


def post_facebook(p, imagen, salida):
    """Post fijo 1080x1080 para Facebook."""
    W = H = 1080
    pct = p["descuento"]
    _, etiqueta, color, _ = nivel(pct)
    img = Image.new("RGB", (W, H), FONDO)
    d = ImageDraw.Draw(img)
    _tarjeta(img, imagen, (56, 108, W - 56, 520))
    _logo(img, 170, 18, 26)  # más grande en FB; se monta sobre la esquina de la foto
    y = _nombre(d, p["titulo"], 56, 540, W - 112, 100, 40)
    y = _precios(d, p, 56, max(y + 14, 650), 40, 108, 560)
    _chips_en_renglones(d, etiquetas(p), 56, y + 14, 560, 26, 48)
    _medidor_fijo(img, d, pct, (840, 800), 150, 38, 66)
    _banda(d, 56, 952, W - 56, 1044, color, etiqueta, 58)
    img.save(salida, quality=92)
    return salida


def portada_reel(p, imagen, salida):
    """Portada 1080x1350 (4:5) del reel. Todo lo importante queda dentro del recorte 3:4 de la cuadrícula."""
    W, H = 1080, 1350
    pct = p["descuento"]
    _, etiqueta, color, _ = nivel(pct)
    img = Image.new("RGB", (W, H), FONDO)
    d = ImageDraw.Draw(img)
    _logo(img, 112, 22)
    d.text((W // 2, 190), f"¡BAJÓ {pct}% HOY!", font=fuente("InterDisplay-Black.otf", 96), fill=BLANCO, anchor="mm")
    _tarjeta(img, imagen, (70, 260, W - 70, 760))
    y = _nombre(d, p["titulo"], 70, 785, W - 140, 104, 42)
    _precios(d, p, 70, max(y + 16, 905), 42, 116, 560)
    _medidor_fijo(img, d, pct, (830, 1040), 160, 40, 70)
    _banda(d, 70, 1180, W - 70, 1290, color, etiqueta, 66)
    img.save(salida, quality=92)
    return salida


def historia(p, imagen, salida):
    """Historia 1080x1920. El espacio para el sticker de link queda a media pantalla (y 1420-1580),
    lejos de la zona de eliminar de Instagram (abajo al centro)."""
    W, H = 1080, 1920
    pct = p["descuento"]
    _, etiqueta, color, _ = nivel(pct)
    img = Image.new("RGB", (W, H), FONDO)
    d = ImageDraw.Draw(img)
    # Arriba ~250 px los tapa la interfaz de Instagram.
    _logo(img, 110, 240)
    d.text((W // 2, 395), f"¡BAJÓ {pct}% HOY!", font=fuente("InterDisplay-Black.otf", 96), fill=BLANCO, anchor="mm")
    _tarjeta(img, imagen, (110, 460, W - 110, 840))
    y = _nombre(d, p["titulo"], 70, 860, W - 140, 96, 38)
    y = _precios(d, p, 70, max(y + 12, 960), 38, 104, 560)
    y = _chips_en_renglones(d, etiquetas(p), 70, y + 12, 560, 24, 44)
    _medidor_fijo(img, d, pct, (830, 1090), 140, 36, 62)
    # La banda va debajo de lo que termine más abajo (chips o el % del medidor), sin encimarse.
    yb = max(y, 1090 + 140 * 0.62 + 36) + 30
    _banda(d, 70, yb, W - 70, yb + 85, color, etiqueta, 56)
    d.text((W // 2, yb + 150), "Toca el link para comprar ↓", font=fuente("Inter-Bold.otf", 38), fill=BLANCO, anchor="mm")
    # Debajo queda libre (~160 px) para el sticker de link, a media pantalla y lejos de "eliminar".
    img.save(salida, quality=92)
    return salida
