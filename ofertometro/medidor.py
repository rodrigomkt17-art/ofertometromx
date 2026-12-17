"""Escala del Ofertómetro: convierte un % de descuento en nivel, color y posición de la aguja."""

COLORES = [(31, 164, 99), (245, 196, 0), (255, 122, 0), (229, 38, 44)]
NIVELES = [
    # (desde %, hasta %, etiqueta en video, nombre corto)
    (15, 30, "BUENA OFERTA", "Buena"),
    (30, 45, "¡MUY BUENA!", "Muy buena"),
    (45, 60, "¡OFERTÓN!", "Ofertón"),
    (60, 101, "¡ESTÁ QUE ARDE!", "Está que arde"),
]
DESCUENTO_MINIMO = NIVELES[0][0]


def nivel(pct):
    """Devuelve (indice 0-3, etiqueta, color RGB, fraccion 0-1 del arco hasta donde llega la aguja)."""
    i = 0
    for n, (desde, _, _, _) in enumerate(NIVELES):
        if pct >= desde:
            i = n
    desde, hasta, etiqueta, _ = NIVELES[i]
    dentro = max(0.0, min(1.0, (pct - desde) / (hasta - desde)))
    return i, etiqueta, COLORES[i], (i + dentro) / 4


def nombre(pct):
    return NIVELES[nivel(pct)[0]][3]
