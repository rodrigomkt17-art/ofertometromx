"""Reel de la modelo sin voz: una sola escena de fondo, la información encima y cierre con logo en negro.

Es la alternativa al reel de la modelo con voz para los productos más relevantes; el reel del medidor
con fondo negro (reel.py) no cambia. Todo el texto queda entre y=250 y y=1610 y a la izquierda de x=940,
fuera de lo que tapa la interfaz de Instagram.
"""
import json
import math
import subprocess

from PIL import Image, ImageChops, ImageDraw

from .estilo import BLANCO, FONDO, LOGO, dinero, envolver, etiquetas, fuente, pegar_logo
from .medidor import COLORES, nivel
from .piezas import _banda, _medidor_fijo
from .reel import _back, _ease, _medidor, dibujar_gancho, letrero_descuento

W, H, FPS = 1080, 1920, 30
X0, X1 = 60, 940
GRIS_CLARO = (205, 208, 214)
SEG_MIN, SEG_MAX = 7.0, 10.0      # menos de 7 s no alcanza para leer la información
LISTO = 5.2                       # segundo (sin contar ESPERA) en que ya apareció todo
ESPERA = 0.5                      # tiempo extra con la escena completa a la vista
SEG_GANCHO = 2.0                  # lo que dura la frase inicial, si lleva


def _duracion(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration:format=duration",
                        "-of", "json", video], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    return float((d["streams"][0].get("duration") if d["streams"] else None) or d["format"]["duration"])


def _sombra(alto_ini, alto_fin, opacidad):
    """Degradado oscuro (máscara) para que la información se lea sobre cualquier video."""
    m = Image.new("L", (1, H))
    for y in range(H):
        abajo = max(0, min(1, (y - alto_ini) / (alto_fin - alto_ini)))
        arriba = max(0, min(1, (430 - y) / 430)) * 0.45
        m.putpixel((0, y), int(255 * max(abajo * opacidad, arriba)))
    return m.resize((W, H))


def _texto(im, xy, texto, f, color, k, **kw):
    ImageDraw.Draw(im, "RGBA").text(xy, texto, font=f, fill=color + (int(255 * k),), **kw)


def _producto_gancho(imagen, pct):
    """Foto chica del producto y letrero amarillo con el descuento, abajo a la izquierda (sobre las piernas, no la cara)."""
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    x, y, lado = X0, 1390, 240
    d.rounded_rectangle((x, y, x + lado, y + lado), 30, fill=BLANCO)
    foto = Image.open(imagen).convert("RGB")
    orilla = ImageChops.difference(foto, Image.new("RGB", foto.size, BLANCO)).convert("L").point(lambda v: 255 * (v > 12)).getbbox()
    foto = foto.crop(orilla) if orilla else foto
    s = (lado - 36) / max(foto.size)
    foto = foto.resize((max(1, int(foto.width * s)), max(1, int(foto.height * s))), Image.LANCZOS)
    capa.paste(foto, (x + (lado - foto.width) // 2, y + (lado - foto.height) // 2))
    letrero = letrero_descuento(pct, 0.84)
    capa.alpha_composite(letrero, (x + lado - 8, y + (lado - letrero.height) // 2 + 22))
    return capa


def generar_reel_escena(p, escena, salida, cierre_logo=2.0, gancho=None, imagen=None, leyenda=None,
                        gancho_y=250, titulo_xy=(W // 2, 320), titulo_tam=80, opacidad=0.84):
    """p: dict de mercadolibre.obtener_producto; escena: video vertical de la modelo (su audio no se usa).

    gancho: (renglón, destacado), p. ej. ("Cine en tu casa", "por menos de $800"). Sale desde el primer cuadro y
    después entra la información de siempre. imagen: foto del producto; con el gancho sale abajo, en chico, junto
    a un letrero con el descuento.

    leyenda: texto legal, p. ej. "*SALUD ES BELLEZA. CONSULTA A TU MÉDICO." Va como texto simple al pie del video,
    durante toda la escena.

    gancho_y, titulo_xy, titulo_tam: para mover la frase inicial y "¡BAJÓ X% HOY!" si tapan la cara.
    opacidad: qué tanto se oscurece la parte de abajo (menos = se ve más la escena).

    Dura lo que dure la escena (de 7 a 10 s) más el cierre. Si la escena es más corta se hace un poco más lenta.
    """
    dur = _duracion(escena)
    seg = max(SEG_MIN, min(SEG_MAX, dur))
    lento = max(1.0, seg / dur)
    pct = p["descuento"]
    _, etiqueta, color, frac = nivel(pct)
    chips = etiquetas(p)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))

    # Nombre completo, sin cortar; crece hacia arriba desde y=1215.
    for t_nombre in range(44, 25, -2):
        f_nombre = fuente("Inter-SemiBold.otf", t_nombre)
        renglones = envolver(d0, p["titulo"], f_nombre, X1 - X0)
        alto = int(t_nombre * 1.24)
        if len(renglones) * alto <= 165:
            break
    y_nombre = 1215 - len(renglones) * alto
    f_antes = fuente("Inter-Medium.otf", 42)
    antes = "Antes " + dinero(p["precio_antes"]) if p.get("precio_antes") else ""
    t_precio = 112
    while t_precio > 60 and d0.textlength(dinero(p["precio"]), font=fuente("InterDisplay-Black.otf", t_precio)) > 490:
        t_precio -= 4
    f_pct = fuente("InterDisplay-Black.otf", 68)
    t_leyenda = 30
    while leyenda and t_leyenda > 20 and d0.textlength(leyenda, font=fuente("Inter-Medium.otf", t_leyenda)) > W - 2 * X0:
        t_leyenda -= 1
    f_leyenda = fuente("Inter-Medium.otf", t_leyenda)

    # Chips en uno o dos renglones, sin invadir el medidor.
    f_chip, pos, cx, cy = fuente("Inter-Bold.otf", 28), [], X0, 1402
    for c in chips:
        w = d0.textlength(c, font=f_chip) + 30
        if cx > X0 and cx + w > 565:
            cx, cy = X0, cy + 52
        pos.append((cx, cy, w, c))
        cx += w + 10

    negro, sombra = Image.new("RGB", (W, H), FONDO), _sombra(y_nombre - 170, y_nombre + 60, opacidad)
    lector = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-i", escena, "-an", "-vf",
         f"setpts={lento:.4f}*PTS,fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", salida],
        stdin=subprocess.PIPE)
    abajo = _producto_gancho(imagen, pct) if gancho and imagen else None
    cuadro = None
    espera = SEG_GANCHO - 0.4 if gancho else ESPERA
    entra = SEG_GANCHO if gancho else 0.2                # cuándo entra "¡BAJÓ X% HOY!"
    for fr in range(int(FPS * seg)):
        t = fr / FPS
        prog = lambda a, b: (t - a) / (b - a)
        crudo = lector.stdout.read(W * H * 3)
        if len(crudo) == W * H * 3:
            cuadro = crudo
        if cuadro is None:
            raise RuntimeError("No se pudo leer el video " + escena)
        limpio = Image.frombytes("RGB", (W, H), cuadro)
        im = Image.composite(negro, limpio, sombra)
        k = _ease(prog(0.5 + espera, 1.1 + espera))
        if k < 1:                                        # al inicio se ve la escena limpia
            im = Image.blend(limpio, im, k)
        d = ImageDraw.Draw(im, "RGBA")
        if leyenda:                                      # texto legal, simple, al pie del video
            d.text((W / 2, 1876), leyenda, font=f_leyenda, fill=BLANCO, anchor="mm", stroke_width=2, stroke_fill=(17, 17, 17))
        k = _back(prog(entra, entra + 0.4))
        if k > 0.02:
            f = fuente("InterDisplay-Black.otf", titulo_tam * k)
            txt = f"¡BAJÓ {pct}% HOY!"
            w = d.textlength(txt, font=f) / 2 + 0.55 * titulo_tam * k
            (tx, ty), h = titulo_xy, 0.825 * titulo_tam * k
            d.rounded_rectangle((tx - w, ty - h, tx + w, ty + h), int(0.4 * titulo_tam * k), fill=color)
            d.text((tx, ty), txt, font=f, fill=(17, 17, 17), anchor="mm")
        if gancho and t < SEG_GANCHO:
            k = 1 - _ease(prog(SEG_GANCHO - 0.2, SEG_GANCHO))
            dibujar_gancho(im, gancho, t, color, gancho_y, k, tam=(88, 82))
            if abajo:
                im.paste(abajo, (0, 0), abajo.getchannel("A").point(lambda v: int(v * k)))
        t -= espera                                      # lo de abajo entra después de ver la escena
        k = _ease(prog(1.0, 1.5))
        if k > 0:
            for n, r in enumerate(renglones):
                _texto(im, (X0, y_nombre + n * alto + int((1 - k) * 40)), r, f_nombre, BLANCO, k)
        k = _ease(prog(1.7, 2.1))
        if k > 0 and antes:
            _texto(im, (X0, 1232), antes, f_antes, GRIS_CLARO, k)
            sl = _ease(prog(2.1, 2.5))
            if sl > 0:
                a = X0 + d.textlength("Antes ", font=f_antes)
                b = X0 + d.textlength(antes, font=f_antes)
                d.line((a, 1261, a + (b - a) * sl, 1255), fill=COLORES[3], width=7)
        k = _back(prog(2.4, 2.8))
        if k > 0.02:
            d.text((X0, 1340), dinero(p["precio"]), font=fuente("InterDisplay-Black.otf", t_precio * k), fill=BLANCO, anchor="lm")
        if t >= 2.7:
            k = _ease(prog(2.9, 4.5))
            wob = 5 * math.sin((t - 4.5) * 30) * math.exp(-(t - 4.5) * 5) if 4.5 < t < 5.3 else 0
            _medidor(im, k * frac, 180 - 180 * frac * k + wob, color, centro=(765, 1385), R=145, SW=38)
            col = COLORES[min(3, int(k * frac * 4 - 1e-9))] if k > 0 else GRIS_CLARO
            d.text((765, 1462), f"-{int(round(pct * k))}%", font=f_pct, fill=col, anchor="mm")
        k = _ease(prog(4.2, 4.6))
        if k > 0:
            for x, y, w, c in pos:
                d.rounded_rectangle((x, y, x + w, y + 44), 22, fill=(60, 63, 70, int(235 * k)))
                _texto(im, (x + 15, y + 22), c, f_chip, BLANCO, k, anchor="lm")
        k = _back(prog(4.8, LISTO))
        if k > 0.02:
            y = 1518 + int((1 - k) * 60)
            d.rounded_rectangle((X0, y, X1, y + 92), 24, fill=color + (int(255 * min(1, k)),))
            _texto(im, ((X0 + X1) // 2, y + 46), etiqueta, fuente("InterDisplay-Black.otf", 58), (17, 17, 17), min(1, k), anchor="mm")
        ff.stdin.write(im.tobytes())
    lector.kill()
    lector.wait()
    logo = Image.open(LOGO).convert("RGBA")
    for fr in range(int(FPS * cierre_logo)):
        tam = max(2, int(640 * _back(fr / FPS / 0.35)))
        im = Image.new("RGB", (W, H), (0, 0, 0))
        lg = logo.resize((tam, tam), Image.LANCZOS)
        im.paste(lg, ((W - tam) // 2, (H - tam) // 2 - 40), lg)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg falló al generar " + salida)
    return salida


def portada_escena(p, foto, salida, foco_y=0.35):
    """Portada 1080x1350 (4:5) con la foto de la modelo usando el producto. foco_y: qué tan arriba se recorta la foto."""
    ancho, alto = 1080, 1350
    _, etiqueta, color, _ = nivel(p["descuento"])
    f = Image.open(foto).convert("RGB")
    s = max(ancho / f.width, alto / f.height)
    f = f.resize((math.ceil(f.width * s), math.ceil(f.height * s)), Image.LANCZOS)
    x, y = (f.width - ancho) // 2, int((f.height - alto) * foco_y)
    f = f.crop((x, y, x + ancho, y + alto))
    m = Image.new("L", (1, alto))
    for i in range(alto):
        m.putpixel((0, i), int(225 * max(0, min(1, (i - 780) / 330))))
    img = Image.composite(Image.new("RGB", f.size, FONDO), f, m.resize(f.size))
    d = ImageDraw.Draw(img)
    pegar_logo(img, 130, False, 40, 70)
    d.text((70, 1000), f"¡BAJÓ {p['descuento']}%", font=fuente("InterDisplay-Black.otf", 92), fill=BLANCO)
    d.text((70, 1092), "HOY!", font=fuente("InterDisplay-Black.otf", 92), fill=BLANCO)
    _medidor_fijo(img, d, p["descuento"], (850, 1095), 135, 36, 62)
    _banda(d, 70, 1220, ancho - 70, 1310, color, etiqueta, 58)
    img.save(salida, quality=92)
    return salida
