"""Nombre corto del producto a partir del título de Mercado Libre ("Proyector Profesional 4k..." -> "Proyector").

Se usa en el gancho de los reels: "Proyector a $761.90". Si no se reconoce el producto se usa una frase que
siempre es correcta, en vez de adivinar.
"""
import re
import unicodedata

from .estilo import dinero

# Tal como se escriben en pantalla. Gana el que aparece primero en el título y, si empatan, el más largo.
PRODUCTOS = """
Proyector|Bocina|Barra de sonido|Audífonos|Micrófono|Smartwatch|Reloj inteligente|Reloj|Power bank|Cargador|Cable|
Cámara de seguridad|Cámara|Teclado|Mouse|Monitor|Impresora|Memoria USB|Memoria|Disco duro|Router|Control|Mochila|
Maleta|Funda|Mica|Soporte|Base|Tripié|Aro de luz|Lector de tarjetas|Pantalla|Smart TV|Silla gamer|Silla de oficina|Silla|
Freidora de aire|Freidora|Licuadora|Cafetera|Batidora|Tostador|Sandwichera|Horno|Microondas|Parrilla|Refrigerador|
Lavadora|Aspiradora|Plancha de cabello|Plancha|Ventilador|Calefactor|Calentador|Humidificador|Olla de presión|Olla|
Batería de cocina|Sartén|Juego de sartenes|Juego de ollas|Juego de cuchillos|Cuchillos|Vajilla|Termo|Taza térmica|Taza|
Vaso térmico|Vaso|Colchón|Almohada|Juego de sábanas|Sábanas|Edredón|Cobertor|Cobija|Toallas|Cortinas|Tapete|Espejo|
Lámpara|Guirnalda de luces|Luces navideñas|Serie de luces|Tira LED|Árbol de navidad|Escritorio|Mesa|Sillón|Sofá|Sofá cama|
Librero|Repisa|Zapatera|Organizador|Ropero|Juego de herramientas|Kit de herramientas|Taladro|Rotomartillo|Desarmador|
Hidrolavadora|Compresor|Escalera|Tenis|Zapatos|Botas|Sandalias|Pantuflas|Sudadera|Chamarra|Chaleco|Suéter|Playera|
Playeras|Camisa|Pantalón|Jeans|Vestido|Leggings|Pijama|Calcetines|Bóxer|Gorra|Lentes de sol|Lentes|Bolsa|Cartera|
Perfume|Kit de belleza|Kit de maquillaje|Sérum|Crema|Protector solar|Shampoo|Secadora de cabello|Secadora|Rizadora|
Cepillo eléctrico|Cepillo|Rasuradora|Depiladora|Masajeador|Pistola de masaje|Báscula|Mancuernas|Bicicleta|Caminadora|
Tapete de yoga|Patín eléctrico|Casa de campaña|Carriola|Autoasiento|Juguete|Muñeca|Lego|Rompecabezas|Juego de mesa|
Cama para perro|Cama|Alimento para perro|Alimento para gato|Croquetas|Arenero|Rascador|Proteína|Creatina|Colágeno|Vitaminas
""".replace("\n", "").split("|")
# Otras formas de decir lo mismo en los títulos.
ALIAS = {"tripode": "Tripié", "parlante": "Bocina", "altavoz": "Bocina", "auriculares": "Audífonos", "earbuds": "Audífonos", "airfryer": "Freidora de aire",
         "air fryer": "Freidora de aire", "banco de energia": "Power bank", "bateria portatil": "Power bank", "hoodie": "Sudadera",
         "chaqueta": "Chamarra", "televisor": "Smart TV", "set de herramientas": "Juego de herramientas", "maquina de afeitar": "Rasuradora",
         "sarten": "Sartén", "juego de sabana": "Juego de sábanas", "suero facial": "Sérum"}
# También se nombran en títulos de accesorios ("Vidrio Templado iPhone"), así que solo valen si abren el título.
SOLO_AL_INICIO = ["Celular", "Laptop", "Tablet", "Consola", "iPhone", "iPad", "Nintendo Switch", "PlayStation", "Xbox"]


def _plano(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def nombre_corto(titulo):
    """Nombre corto o None si no se reconoce."""
    t = _plano(titulo)
    for n in SOLO_AL_INICIO:
        if re.match(_plano(n) + r"\b", t):
            return n
    # Lo que va después de "para", "con", etc. es un accesorio o una característica, no el producto.
    corte = re.search(r"\b(para|con|compatible|de|y|sin|tipo)\b", t)
    corte = corte.start() if corte else len(t)
    formas = {_plano(n): n for n in PRODUCTOS} | ALIAS
    halladas = [(m.start(), -len(f), n) for f, n in formas.items()
                if (m := re.search(r"\b" + re.escape(f) + r"\b", t)) and m.start() < corte]
    return min(halladas)[2] if halladas else None


def gancho_precio(p):
    """(renglón, destacado) para el reel del medidor."""
    n = p.get("nombre_corto") or nombre_corto(p["titulo"])
    if n:
        return f"{n} a", dinero(p["precio"])
    if p.get("precio_antes"):
        return f"De {dinero(p['precio_antes'])} a", dinero(p["precio"])
    return "Hoy a", dinero(p["precio"])
