"""Uso:
  python preparar_dia.py lista.txt cola/ [cola_anterior.json]
  python preparar_dia.py depurar cola/ cola_actual.json

Genera el contenido y la historia de todos los links de la lista, y agenda desde ese momento en las dos redes solo los de
mayor descuento que caben en el día (de 4 a 6 contando el de la modelo; ver ofertometro/ritmo.py). Los demás quedan solo
en historias, no pasan al día siguiente. Si de la tanda anterior quedaban
publicaciones pendientes, se suman a la nueva para no perderlas.
"depurar" quita, justo antes de guardar, las de la tanda anterior que salieron mientras se generaba la nueva.
"""
import datetime
import json
import os
import shutil
import sys

import generar
from ofertometro import ritmo
from publicar import preparar_video_ig

MINUTOS_PRIMERA = 10                                         # tiempo para que Pirru suba las historias


def pendientes_de(cola_json):
    """[link, red] de lo que falta por salir (las agendas viejas no traían red: cuentan para las dos)."""
    if not os.path.exists(cola_json):
        return []
    return [[a["link"], red] for a in json.load(open(cola_json, encoding="utf-8"))["publicaciones"] if a["estado"] == "pendiente"
            for red in ([a["red"]] if "red" in a else ["facebook", "instagram"])]


def publicadas_hoy(cola_json, ahora):
    """Horas de lo que ya salió hoy, para respetar el espacio y el tope aunque entre una tanda nueva."""
    if not cola_json or not os.path.exists(cola_json):
        return []
    data = json.load(open(cola_json, encoding="utf-8"))
    horas = set(data.get("previas", [])) | {a["cuando"] for a in data["publicaciones"] if a["estado"] in ("publicada", "lista")}
    horas = [datetime.datetime.strptime(h, "%Y-%m-%d %H:%M") for h in sorted(horas)]
    return [h for h in horas if h.date() == ahora.date()]


def depurar(cola, cola_actual):
    ruta = os.path.join(cola, "cola.json")
    data = json.load(open(ruta, encoding="utf-8"))
    pendientes = pendientes_de(cola_actual)
    ya = [l for l in data.get("arrastradas", []) if l not in pendientes]
    data["publicaciones"] = [a for a in data["publicaciones"] if [a["link"], a["red"]] not in ya]
    guardar(cola, data)


def main(lista, cola, anterior=None):
    salida = os.path.join(cola, "salida")
    texto = open(lista, encoding="utf-8").read()
    propios = [l.strip() for l in texto.splitlines()]
    arrastradas = [x for x in (pendientes_de(anterior) if anterior else []) if x[0] not in propios]
    os.makedirs(cola, exist_ok=True)
    lista = os.path.join(cola, "lista.txt")
    open(lista, "w", encoding="utf-8").write("\n".join([texto.rstrip()] + list(dict.fromkeys(l for l, _ in arrastradas))) + "\n")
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
    solo = {l for l, _ in arrastradas}
    toca = lambda red: [x for x in productos if x[2]["link"] not in solo or [x[2]["link"], red] in arrastradas]
    fb, ig = toca("facebook"), toca("instagram")
    previas = publicadas_hoy(anterior, ahora)
    plan = []
    # primero lo que ya estaba pendiente; luego, por descuento. Solo lo que cabe en el primer día.
    orden = [x for x in productos if x[2]["link"] in solo] + [x for x in productos if x[2]["link"] not in solo]
    horas = ritmo.horarios(len(orden), ahora + datetime.timedelta(minutes=MINUTOS_PRIMERA), previas)
    lugares = ritmo.MAXIMO - ritmo.PARA_MODELO - sum(t.date() == horas[0].date() for t in previas) if horas else 0
    horas = [t for t in horas if t.date() == horas[0].date()][:max(0, lugares)]
    for cuando, x in zip(horas, orden):
        plan += [(cuando, red, x) for red, lista_red in (("facebook", fb), ("instagram", ig)) if x in lista_red]
    for cuando, red, (pct, c, p) in sorted(plan, key=lambda x: x[0]):
        agenda.append({"red": red, "cuando": cuando.strftime("%Y-%m-%d %H:%M"), "hora": cuando.strftime("%H:%M"),
                       "carpeta": c, "link": p["link"], "titulo": p["titulo"],
                       "descuento_inicial": pct, "estado": "pendiente", "detalle": ""})
    guardar(cola, {"fecha": ahora.strftime("%Y-%m-%d"), "publicaciones": agenda, "arrastradas": arrastradas,
                   "previas": [t.strftime("%Y-%m-%d %H:%M") for t in previas], "generados": len(carpetas)})
    kit_historias(cola, [{"carpeta": c, "link": p["link"], "titulo": p["titulo"], "descuento_inicial": pct}
                         for pct, c, p in productos])
    print(open(os.path.join(cola, "README.md"), encoding="utf-8").read())


def kit_historias(cola, agenda):
    """Carpeta historias/ con TODOS los productos (mayor descuento primero) y una página con
    cada historia y su link (se ve en el celular desde GitHub: mantén presionada la imagen para guardarla)."""
    from ofertometro.copys import EMOJI
    from ofertometro.medidor import nombre
    destino = os.path.join(cola, "historias")
    os.makedirs(destino, exist_ok=True)
    mapa = {}
    lineas_txt, lineas_md = [], ["# Historias del día", "",
                                 "Súbelas todas juntas antes del primer post, en este orden. "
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
    lineas = [f"# Agenda del {data['fecha']}", "", "| Hora | Red | Producto | Descuento | Estado | Detalle |", "|---|---|---|---|---|---|"]
    lineas += [f"| {a.get('cuando', a['hora'])} | {a.get('red', 'las dos')} | {a['titulo']} | -{a['descuento_inicial']}% | {a['estado']} | {a['detalle']} |"
               for a in data["publicaciones"]]
    lineas += ["", f"Productos generados: {data.get('generados', '?')} · publicaciones en agenda: {len(data['publicaciones'])}. Historias del día: carpeta historias/ (imágenes numeradas + links)."]
    open(os.path.join(cola, "README.md"), "w", encoding="utf-8").write("\n".join(lineas) + "\n")

if __name__ == "__main__":
    if sys.argv[1] == "depurar":
        depurar(sys.argv[2], sys.argv[3])
    else:
        main(*sys.argv[1:4])
