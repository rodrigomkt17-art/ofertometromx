"""Ritmo de las publicaciones: una cada 1:45 a 2 horas (Pirru, 29 dic 2026), con tope diario y sin madrugada.

No hay un límite publicado por Meta para cuentas nuevas; es un ritmo prudente tras los bloqueos del 26 y 29 dic 2026.
Todas las horas son de CDMX, sin zona.
"""
import datetime
import random

ESPACIO_MIN, ESPACIO_MAX = 105, 120   # minutos entre publicaciones
MAXIMO = 5                            # por día (en Instagram cuentan los reels)
DESDE, HASTA = 9, 22              # horas del día en que se publica


def _manana(t):
    return (t + datetime.timedelta(days=1)).replace(hour=DESDE, minute=random.randint(0, 30), second=0, microsecond=0)


def en_horario(t):
    if t.hour < DESDE:
        return t.replace(hour=DESDE, minute=random.randint(0, 30), second=0, microsecond=0)
    return _manana(t) if t.hour >= HASTA else t


def horarios(n, inicio, previas=()):
    """previas: horas de lo que ya salió ese día."""
    if previas:
        inicio = max(inicio, max(previas) + datetime.timedelta(minutes=ESPACIO_MIN))
    salida, t = [], en_horario(inicio.replace(second=0, microsecond=0))
    for _ in range(n):
        if sum(x.date() == t.date() for x in [*previas, *salida]) >= MAXIMO:
            t = _manana(t)
        salida.append(t)
        t = en_horario(t + datetime.timedelta(minutes=random.randint(ESPACIO_MIN, ESPACIO_MAX)))
    return salida


def esperar_hasta(ahora, publicadas):
    """publicadas: horas de lo que ya está en la cuenta (también lo subido a mano). None = se puede publicar ya."""
    t = en_horario(ahora)
    if t == ahora:
        if sum(x.date() == ahora.date() for x in publicadas) >= MAXIMO:
            return _manana(ahora)
        ultima = max(publicadas, default=None)
        if ultima and ahora - ultima < datetime.timedelta(minutes=ESPACIO_MIN - 10):
            t = en_horario(ultima + datetime.timedelta(minutes=random.randint(ESPACIO_MIN, ESPACIO_MAX)))
    return None if t == ahora else t
