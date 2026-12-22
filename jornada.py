"""Ayudante del workflow "Jornada de publicaciones" (un solo job que espera y publica a cada hora).

  python jornada.py siguiente cola/   -> imprime "SEGUNDOS TIPO REF" de lo próximo que toca
                                         (TIPO = turno | reel; SEGUNDOS = 0 si ya toca) o "FIN" si no queda nada.
"""
import datetime
import glob
import json
import os
import sys


def ahora():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=6)   # CDMX


def pendientes(cola):
    out = []
    ruta = os.path.join(cola, "cola.json")
    if os.path.exists(ruta):
        d = json.load(open(ruta, encoding="utf-8"))
        for a in d["publicaciones"]:
            if a["estado"] in ("pendiente", "lista"):
                out.append((a.get("cuando", d["fecha"] + " " + a["hora"]), "turno", a["carpeta"]))
    for f in glob.glob("reels/*/programado.txt"):
        c = os.path.dirname(f)
        if not os.path.exists(os.path.join(c, "publicado.txt")):
            out.append((open(f).read().strip(), "reel", c))
    return sorted(out)


def siguiente(cola):
    p = pendientes(cola)
    if not p:
        print("FIN")
        return
    cuando, tipo, ref = p[0]
    t = datetime.datetime.strptime(cuando, "%Y-%m-%d %H:%M")
    print(max(0, int((t - ahora()).total_seconds())), tipo, ref)


if __name__ == "__main__":
    siguiente(sys.argv[2])
