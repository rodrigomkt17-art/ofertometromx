"""Ritmo de las publicaciones: una cada 1:45 a 2 horas (Pirru, 29 dic 2026), con tope diario y sin madrugada.

No hay un límite publicado por Meta para cuentas nuevas; es un ritmo prudente tras los bloqueos del 26 y 29 dic 2026.
Todas las horas son de CDMX, sin zona.
"""
import datetime
import random

ESPACIO_MIN, ESPACIO_MAX = 105, 120   # minutos entre publicaciones
MAXIMO = 6                            # por día y red, contando los de la modelo (Pirru, 30 dic 2026: de 4 a 6)
PARA_MODELO = 1                       # lugares que se guardan para el reel de la modelo
DESDE, HASTA = 9, 20              # horas del día en que se publica

# Días en que Pirru pidió otro ritmo: fecha -> (minutos entre publicaciones, máximo del día, hora de cierre)
ESPECIALES = {}


def reglas(t):
    """(espacio mínimo, espacio máximo, tope, hora de cierre) del día de t."""
    e = ESPECIALES.get(t.strftime("%Y-%m-%d"))
    return (e[0], e[0], e[1], e[2]) if e else (ESPACIO_MIN, ESPACIO_MAX, MAXIMO, HASTA)


def _manana(t):
    return (t + datetime.timedelta(days=1)).replace(hour=DESDE, minute=random.randint(0, 30), second=0, microsecond=0)


def en_horario(t):
    if t.hour < DESDE:
        return t.replace(hour=DESDE, minute=random.randint(0, 30), second=0, microsecond=0)
    return _manana(t) if t.hour >= reglas(t)[3] else t


def horarios(n, inicio, previas=()):
    """previas: horas de lo que ya salió ese día."""
    if previas:
        inicio = max(inicio, max(previas) + datetime.timedelta(minutes=reglas(inicio)[0]))
    salida, t = [], en_horario(inicio.replace(second=0, microsecond=0))
    for _ in range(n):
        if sum(x.date() == t.date() for x in [*previas, *salida]) >= reglas(t)[2]:
            t = _manana(t)
        salida.append(t)
        t = en_horario(t + datetime.timedelta(minutes=random.randint(*reglas(t)[:2])))
    return salida


def esperar_hasta(ahora, publicadas):
    """publicadas: horas de lo que ya está en la cuenta (también lo subido a mano). None = se puede publicar ya."""
    minimo, maximo, tope, _ = reglas(ahora)
    t = en_horario(ahora)
    if t == ahora:
        if sum(x.date() == ahora.date() for x in publicadas) >= tope:
            return _manana(ahora)
        ultima = max(publicadas, default=None)
        if ultima and ahora - ultima < datetime.timedelta(minutes=minimo - 10):
            t = en_horario(ultima + datetime.timedelta(minutes=random.randint(minimo, maximo)))
    return None if t == ahora else t
