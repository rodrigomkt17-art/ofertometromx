"""Uso: python preparar_dia.py productos.txt cola/

Genera el contenido de todos los links (generar.py) y arma la agenda del día (cola/cola.json):
las mejores ofertas (más descuento primero) se reparten en los horarios del día.
Los demás productos quedan solo para historias (kit manual).
"""
import json
import os
import sys

import generar
from publicar import preparar_video_ig

# Horarios del día (hora de CDMX) en orden de prioridad: la mejor oferta va en el mejor horario.
HORARIOS = ["19:00", "13:00", "21:00", "10:00", "16:00"]
MAXIMO = len(HORARIOS)


def main(lista, cola):
    salida = os.path.join(cola, "salida")
    generar.main(lista, salida)
    carpetas = sorted(c for c in os.listdir(salida) if os.path.isdir(os.path.join(salida, c))) if os.path.isdir(salida) else []
    productos = []
    for c in carpetas:
        p = json.load(open(os.path.join(salida, c, "datos.json"), encoding="utf-8"))
        productos.append((p["descuento"], c, p))
        # copia con audio silencioso para Instagram (también queda pública en la rama "cola" como respaldo)
        preparar_video_ig(os.path.join(salida, c, "medidor.mp4"), os.path.join(salida, c, "instagram.mp4"))
    productos.sort(key=lambda x: -x[0])
    # solo horarios que aún no pasan (si la lista llega tarde, hoy salen menos publicaciones)
    ahora = generar.ahora_cdmx().strftime("%H:%M")
    horarios = [h for h in HORARIOS if h > ahora]
    if not horarios:
        print("Ya pasaron todos los horarios de hoy: la agenda queda vacía (las piezas sí se generaron).")
    agenda = []
    for hora, (pct, c, p) in zip(horarios, productos[:MAXIMO]):
        agenda.append({"hora": hora, "carpeta": c, "link": p["link"], "titulo": p["titulo"],
                       "descuento_inicial": pct, "estado": "pendiente", "detalle": ""})
    agenda.sort(key=lambda a: a["hora"])
    hoy = generar.ahora_cdmx().strftime("%Y-%m-%d")
    guardar(cola, {"fecha": hoy, "publicaciones": agenda, "generados": len(carpetas)})
    print(open(os.path.join(cola, "README.md"), encoding="utf-8").read())


def guardar(cola, data):
    """Escribe cola.json y un resumen legible (README.md) que se ve directo en GitHub."""
    with open(os.path.join(cola, "cola.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    lineas = [f"# Agenda del {data['fecha']}", "", "| Hora | Producto | Descuento | Estado | Detalle |", "|---|---|---|---|---|"]
    lineas += [f"| {a['hora']} | {a['titulo']} | -{a['descuento_inicial']}% | {a['estado']} | {a['detalle']} |"
               for a in data["publicaciones"]]
    lineas += ["", f"Productos generados: {data.get('generados', '?')} (todos sirven para historias: carpeta salida/)."]
    open(os.path.join(cola, "README.md"), "w", encoding="utf-8").write("\n".join(lineas) + "\n")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
