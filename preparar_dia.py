"""Uso: python preparar_dia.py productos.txt cola/

Genera el contenido de todos los links (generar.py) y arma la agenda (cola/cola.json):
se publican los POSTS_POR_DIA con más descuento (5 por defecto), empezando en cuanto termina
la preparación y con 30 a 45 minutos entre uno y otro. De 20:00 a 9:30 no se publica:
lo que no alcance a salir pasa a la mañana siguiente.
"""
import datetime
import json
import os
import random
import shutil
import sys

import generar
from publicar import preparar_video_ig

ESPACIO_MIN, ESPACIO_MAX = 30, 45     # minutos entre publicaciones
# Máximo de posts (FB + reel IG) por día: variable del repo POSTS_POR_DIA (5 si no existe).
# Los demás productos de la lista solo van a historias.
POSTS_POR_DIA = int(os.environ.get("POSTS_POR_DIA") or 5)
NOCHE_INICIO = 20                      # después de las 8 pm no se publica (CDMX)
# Links pasados por chat ("publicar ahora"): salen todos, sin tope ni horario, a partir de MINUTOS_PRIMERA
# y con ESPACIO_MINUTOS (+/- 3) entre uno y otro.
AHORA = os.environ.get("PUBLICAR_AHORA") == "si"
MINUTOS_PRIMERA = 10                   # tiempo para que Pirru suba las historias
ESPACIO_MINUTOS = int(os.environ.get("ESPACIO_MINUTOS") or 30)
INICIO_H, INICIO_M = 9, 30             # la primera del día sale a las 9:30 (tiempo para subir historias)


def siguiente_hora(t):
    """Si t cae en la noche, lo pasa a las 9:30 (del mismo día o del siguiente)."""
    inicio = t.replace(hour=INICIO_H, minute=INICIO_M)
    if t.hour >= NOCHE_INICIO:
        t = (t + datetime.timedelta(days=1)).replace(hour=INICIO_H, minute=INICIO_M)
    elif t < inicio:
        t = inicio
    return t


def horarios(n, inicio):
    if AHORA:
        t = inicio.replace(second=0, microsecond=0) + datetime.timedelta(minutes=MINUTOS_PRIMERA)
        salida = []
        for _ in range(n):
            salida.append(t)
            t += datetime.timedelta(minutes=max(5, ESPACIO_MINUTOS + random.randint(-3, 3)))
        return salida
    t = siguiente_hora(inicio.replace(second=0, microsecond=0))
    salida = []
    for _ in range(n):
        salida.append(t)
        t = siguiente_hora(t + datetime.timedelta(minutes=random.randint(ESPACIO_MIN, ESPACIO_MAX)))
    return salida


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
    ahora = generar.ahora_cdmx().replace(tzinfo=None)
    agenda = []
    for cuando, (pct, c, p) in zip(horarios(len(productos) if AHORA else min(len(productos), POSTS_POR_DIA), ahora), productos):
        agenda.append({"cuando": cuando.strftime("%Y-%m-%d %H:%M"), "hora": cuando.strftime("%H:%M"),
                       "carpeta": c, "link": p["link"], "titulo": p["titulo"],
                       "descuento_inicial": pct, "estado": "pendiente", "detalle": ""})
    guardar(cola, {"fecha": ahora.strftime("%Y-%m-%d"), "publicaciones": agenda, "generados": len(carpetas)})
    kit_historias(cola, [{"carpeta": c, "link": p["link"], "titulo": p["titulo"], "descuento_inicial": pct}
                         for pct, c, p in productos])
    print(open(os.path.join(cola, "README.md"), encoding="utf-8").read())


def kit_historias(cola, agenda):
    """Carpeta historias/ con TODOS los productos (mayor descuento primero; los primeros son los que salen en posts) y una página con
    cada historia y su link (se ve en el celular desde GitHub: mantén presionada la imagen para guardarla)."""
    from ofertometro.copys import EMOJI
    from ofertometro.medidor import nombre
    destino = os.path.join(cola, "historias")
    os.makedirs(destino, exist_ok=True)
    mapa = {}
    lineas_txt, lineas_md = [], ["# Historias del día", "",
                                 "Súbelas todas juntas al arrancar el día, en este orden. "
                                 "En cada una pon el sticker de link en el espacio de abajo.", ""]
    for i, a in enumerate(agenda, 1):
        img = f"{i:02d}.jpg"
        shutil.copy(os.path.join(cola, "salida", a["carpeta"], "historia.jpg"), os.path.join(destino, img))
        mapa[a["carpeta"]] = img
        niv = nombre(a["descuento_inicial"])
        lineas_txt += [f"{i:02d}. {a['titulo']} (-{a['descuento_inicial']}%)", a["link"], ""]
        lineas_md += [f"## {i:02d} · -{a['descuento_inicial']}% · {EMOJI[niv]} {niv}", a["titulo"], "",
                      "Link para el sticker:", "", "```", a["link"], "```", "", f"![historia {i:02d}]({img})", ""]
    json.dump(mapa, open(os.path.join(destino, "mapa.json"), "w"))
    open(os.path.join(destino, "links.txt"), "w", encoding="utf-8").write("\n".join(lineas_txt))
    open(os.path.join(destino, "README.md"), "w", encoding="utf-8").write("\n".join(lineas_md))


def guardar(cola, data):
    """Escribe cola.json y un resumen legible (README.md) que se ve directo en GitHub."""
    with open(os.path.join(cola, "cola.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    lineas = [f"# Agenda del {data['fecha']}", "", "| Hora | Producto | Descuento | Estado | Detalle |", "|---|---|---|---|---|"]
    lineas += [f"| {a.get('cuando', a['hora'])} | {a['titulo']} | -{a['descuento_inicial']}% | {a['estado']} | {a['detalle']} |"
               for a in data["publicaciones"]]
    lineas += ["", f"Productos generados: {data.get('generados', '?')} · en posts: {len(data['publicaciones'])}. Historias del día: carpeta historias/ (imágenes numeradas + links)."]
    open(os.path.join(cola, "README.md"), "w", encoding="utf-8").write("\n".join(lineas) + "\n")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
