"""Publica la siguiente oferta de la agenda (la arma preparar_dia.py en la rama "cola").

Uso:
  python turno.py preparar cola/ [--forzar]   -> elige la publicación que toca, revisa el precio
                                                 y rehace las piezas si cambió (escribe cola/turno.json)
  python turno.py publicar cola/ MODO URL_BASE -> publica lo elegido. MODO: ensayo | real
                                                 URL_BASE: URL pública de la rama "cola" (para portada y respaldo del video)

En modo ensayo no se publica nada: Instagram sube y procesa el reel sin publicarlo, y en Facebook solo se revisa la conexión.
"""
import datetime
import json
import os
import shutil
import sys

import generar
from ofertometro import publicar, ritmo
from ofertometro.medidor import DESCUENTO_MINIMO
from ofertometro.mercadolibre import obtener_producto
from preparar_dia import guardar
from publicar import preparar_video_ig


def _cargar(cola):
    return json.load(open(os.path.join(cola, "cola.json"), encoding="utf-8"))


def _actualizar_historia(cola, carpeta):
    """Si el precio cambió, la imagen de la historia (carpeta historias/) también se rehace."""
    mapa_path = os.path.join(cola, "historias", "mapa.json")
    if os.path.exists(mapa_path):
        img = json.load(open(mapa_path)).get(carpeta)
        if img:
            shutil.copy(os.path.join(cola, "salida", carpeta, "historia.jpg"), os.path.join(cola, "historias", img))


def _espera_instagram(ahora):
    """(hasta cuándo esperar o None, motivo). Si la cuenta no responde no se intenta nada: se vuelve a ver en 3 horas."""
    if publicar.instagram_en_pausa():
        return ritmo.en_horario(ahora + datetime.timedelta(hours=3)), "Instagram en pausa"
    try:
        hasta = ritmo.esperar_hasta(ahora, publicar.publicadas_instagram())
        return hasta, "para espaciar Instagram"
    except Exception as e:
        print(f"Instagram no responde: {e}")
        return ritmo.en_horario(ahora + datetime.timedelta(hours=3)), "Instagram no da acceso a la cuenta"


def preparar(cola, forzar=False):
    data = _cargar(cola)
    ahora = generar.ahora_cdmx()
    turno_path = os.path.join(cola, "turno.json")
    if os.path.exists(turno_path):
        os.remove(turno_path)
    hora = ahora.strftime("%Y-%m-%d %H:%M")
    pend = [a for a in data["publicaciones"]
            if a["estado"] in ("pendiente", "lista") and (forzar or a.get("cuando", data["fecha"] + " " + a["hora"]) <= hora)]
    if not pend:
        print(f"{hora}: no hay publicaciones pendientes para esta hora.")
        return
    a = min(pend, key=lambda x: x.get("cuando", x["hora"]))
    if a.get("red") == "instagram":
        hasta, motivo = _espera_instagram(ahora.replace(tzinfo=None, second=0, microsecond=0))
        if hasta:
            a["cuando"], a["hora"] = hasta.strftime("%Y-%m-%d %H:%M"), hasta.strftime("%H:%M")
            a["estado"], a["detalle"] = "pendiente", f"recorrida: {motivo}"
            guardar(cola, data)
            print(f"{a['titulo']}: pasa a {a['cuando']} ({motivo})")
            return
    carpeta = os.path.join(cola, "salida", a["carpeta"])
    viejo = json.load(open(os.path.join(carpeta, "datos.json"), encoding="utf-8"))
    print(f"Toca: {a['hora']} · {a['titulo']} (-{a['descuento_inicial']}% al prepararse)")
    try:
        p = obtener_producto(a["link"])
    except Exception as e:
        a["estado"], a["detalle"] = "error", f"no se pudo revisar el precio: {e}"[:200]
        guardar(cola, data)
        print(a["detalle"])
        return
    if not p["precio"] or p["descuento"] < DESCUENTO_MINIMO:
        a["estado"], a["detalle"] = "saltada", f"ya no tiene descuento suficiente ({p['descuento']}%)"
        guardar(cola, data)
        print("Se salta:", a["detalle"])
        return
    fecha = ahora.strftime("%d/%m/%Y %H:%M")
    numero = int(a["carpeta"])
    if (p["precio"], p["precio_antes"], p["descuento"]) != (viejo["precio"], viejo["precio_antes"], viejo["descuento"]):
        print(f"El precio cambió: ${viejo['precio']} -{viejo['descuento']}% -> ${p['precio']} -{p['descuento']}%. Rehago las piezas.")
        generar.generar_producto(p, carpeta, numero, fecha)
        preparar_video_ig(os.path.join(carpeta, "medidor.mp4"), os.path.join(carpeta, "instagram.mp4"))
        _actualizar_historia(cola, a["carpeta"])
        a["detalle"] = f"precio actualizado: ${p['precio']:,.0f} (-{p['descuento']}%)"
    else:
        generar.escribir_textos(p, carpeta, numero, fecha)   # solo cambia la hora de "Precio revisado"
        a["detalle"] = f"precio confirmado: ${p['precio']:,.0f} (-{p['descuento']}%)"
    a["estado"] = "lista"
    guardar(cola, data)
    json.dump({"carpeta": a["carpeta"], "hora": a["hora"], "red": a.get("red")}, open(turno_path, "w"))
    print(a["detalle"])


def publicar_turno(cola, modo, url_base):
    turno_path = os.path.join(cola, "turno.json")
    if not os.path.exists(turno_path):
        print("No hay nada que publicar en este turno.")
        return
    t = json.load(open(turno_path))
    data = _cargar(cola)
    a = next(x for x in data["publicaciones"] if x["carpeta"] == t["carpeta"] and x.get("red") == t.get("red"))
    carpeta = os.path.join(cola, "salida", a["carpeta"])
    leer = lambda n: open(os.path.join(carpeta, n), encoding="utf-8").read().strip()
    base = f"{url_base.rstrip('/')}/salida/{a['carpeta']}"
    ensayo = modo != "real"
    resultados = []
    try:
        red = a.get("red")
        if red == "instagram":
            pass
        elif ensayo:
            publicar.verificar()
            resultados.append("FB: ensayo OK (no se publicó)")
        else:
            resultados.append("FB: " + publicar.publicar_foto_facebook(os.path.join(carpeta, "facebook.jpg"), leer("facebook.txt")))
        if red == "facebook":
            pass
        elif publicar.instagram_en_pausa():
            resultados.append("IG: pendiente (en pausa)")
        else:
            r = publicar.publicar_reel_instagram(os.path.join(carpeta, "instagram.mp4"), leer("instagram.txt"),
                                                 ensayo=ensayo, video_url=f"{base}/instagram.mp4",
                                                 cover_url=f"{base}/portada.jpg")
            resultados.append("IG: " + ("ensayo OK (no se publicó)" if ensayo else r))
        a["estado"] = "ensayo OK" if ensayo else "publicada"
    except Exception as e:
        resultados.append(f"error: {e}"[:300])
        a["estado"] = "error"
    a["detalle"] = (a["detalle"] + " · " + " · ".join(resultados)).strip(" ·")
    guardar(cola, data)
    os.remove(turno_path)
    print("\n".join(resultados))
    if a["estado"] == "error":
        sys.exit(1)


if __name__ == "__main__":
    if sys.argv[1] == "preparar":
        preparar(sys.argv[2], "--forzar" in sys.argv)
    else:
        publicar_turno(sys.argv[2], sys.argv[3], sys.argv[4])
