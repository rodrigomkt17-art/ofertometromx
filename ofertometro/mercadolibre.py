"""Lee los datos públicos de un producto de Mercado Libre a partir de su link (incluye links meli.la)."""
import html
import re
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-MX,es;q=0.9"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.geturl(), r.read().decode("utf-8", "ignore")


def _num(pat, s, cast=float):
    m = re.search(pat, s)
    return cast(m.group(1)) if m else None


def obtener_producto(link):
    final_url, s = _get(link)
    titulo = re.search(r'og:title" content="([^"]+)"', s)
    titulo = re.sub(r"\s*-\s*\$\s*[\d,.]+$", "", html.unescape(titulo.group(1))).strip() if titulo else ""
    imagen = re.search(r'og:image" content="([^"]+)"', s)
    imagen = imagen.group(1).replace("-P.webp", "-O.webp") if imagen else None
    # El primer bloque de precio de la página corresponde al producto compartido.
    i = s.find('"type":"price"')
    bloque = s[i:i + 1500] if i >= 0 else ""
    ahora = _num(r'"current_price":\{"value":([\d.]+)', bloque)
    antes = _num(r'"previous_price":\{"value":([\d.]+)', bloque)
    pct = _num(r'"discount_pct":(\d+)', bloque, int) or 0
    msi = None
    if '"no_interest":true' in bloque:
        meses = _num(r'"installments":\{"text":"(\d+) meses', bloque, int)
        monto = _num(r'"installments":.*?"value":([\d.]+)', bloque)
        if meses and monto:
            msi = (meses, monto)

    def cercano(pat, cast=float):
        """Valor del patrón más cercano al bloque de precio (la página también trae productos sugeridos)."""
        hallados = [(abs(m.start() - i), m.group(1)) for m in re.finditer(pat, s)]
        return cast(min(hallados)[1]) if hallados else None

    return {
        "link": link,
        "url_final": final_url,
        "titulo": titulo,
        "imagen": imagen,
        "precio": ahora,
        "precio_antes": antes,
        "descuento": pct,
        "msi": msi,
        "envio_gratis": "Envío gratis" in s[i:i + 1500],
        "full": cercano(r'"ship_logistics":"(\w+)"', str) == "full",
        "estrellas": cercano(r'"reviews_rating":([\d.]+)'),
        "tienda_oficial": cercano(r'"official_store":(true|false)', str) == "true",
    }


def descargar_imagen(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r, open(destino, "wb") as f:
        f.write(r.read())
    return destino
