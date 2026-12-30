"""Escala del Ofertómetro: convierte un % de descuento en nivel, color y posición de la aguja."""

COLORES = [(31, 164, 99), (245, 196, 0), (255, 122, 0), (229, 38, 44)]
NIVELES = [
    # (desde %, hasta %, etiqueta en video, nombre corto)
    (15, 30, "BUENA OFERTA", "Buena"),
    (30, 45, "¡MUY BUENA!", "Muy buena"),
    (45, 60, "¡OFERTÓN!", "Ofertón"),
    (60, 101, "¡ESTÁ QUE ARDE!", "Está que arde"),
]
DESCUENTO_MINIMO = 5   # de 5 a 14 % también entra como "Buena" (Pirru elige los links a mano)


def nivel(pct):
    """Devuelve (indice 0-3, etiqueta, color RGB, fraccion 0-1 del arco hasta donde llega la aguja)."""
    i = 0
    for n, (desde, _, _, _) in enumerate(NIVELES):
        if pct >= desde:
            i = n
    desde, hasta, etiqueta, _ = NIVELES[i]
    dentro = max(0.0, min(1.0, (pct - desde) / (hasta - desde)))
    # La aguja siempre cae dentro de la franja de su color (nunca justo en la orilla entre dos colores).
    return i, etiqueta, COLORES[i], (i + 0.25 + 0.5 * dentro) / 4


def nombre(pct):
    return NIVELES[nivel(pct)[0]][3]
