"""Genera el video del medidor (1080x1920, 8 s) para un producto."""
import math
import subprocess

from PIL import Image, ImageDraw

from .estilo import BLANCO, FONDO, GRIS, HANDLE, LOGO, dinero, envolver, etiquetas, fuente, pegar_logo, recortar
from .medidor import COLORES, nivel

W, H, FPS, SEG = 1080, 1920, 30, 8
GC, R, SW = (760, 1400), 210, 52


def _ease(t):
    t = max(0, min(1, t))
    return 1 - (1 - t) ** 3


def _back(t):
    t = max(0, min(1, t))
    c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def _medidor(img, fraccion, grados, color, centro=GC, R=R, SW=SW):
    S = 2
    g = Image.new("RGBA", ((R * 2 + SW + 40) * S, (R + SW + 60) * S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    ox = oy = (R + SW // 2 + 20) * S
    caja = (ox - R * S, oy - R * S, ox + R * S, oy + R * S)
    for i, c in enumerate(COLORES):
        a0 = 180 + i * 45
        gd.arc(caja, a0, a0 + 45, fill=c + (38,), width=SW * S)
        lit = max(0, min(1, fraccion * 4 - i))
        if lit > 0:
            gd.arc(caja, a0, a0 + 45 * lit, fill=c + (255,), width=SW * S)
    a = math.radians(grados)
    L = round(R * 0.857) * S
    punta = (ox + L * math.cos(a), oy - L * math.sin(a))
    p = math.radians(grados + 90)
    w = round(R * 0.057) * S
    gd.polygon([punta, (ox + w * math.cos(p), oy - w * math.sin(p)), (ox - w * math.cos(p), oy + w * math.sin(p))], fill=BLANCO)
    c1, c2 = round(R * 0.143) * S, round(R * 0.057) * S
    gd.ellipse((ox - c1, oy - c1, ox + c1, oy + c1), fill=BLANCO)
    gd.ellipse((ox - c2, oy - c2, ox + c2, oy + c2), fill=color)
    g = g.resize((g.width // S, g.height // S), Image.LANCZOS)
    img.paste(g, (centro[0] - (R + SW // 2 + 20), centro[1] - (R + SW // 2 + 20)), g)


def generar_reel(p, imagen, salida, numero=1, segundos=SEG, rapidez=1.0, encabezado=True, cierre_logo=0.0):
    """p: dict de mercadolibre.obtener_producto; imagen: ruta de la foto; salida: .mp4

    Cortinilla al final de un video con modelo: segundos=4, rapidez=1.7, encabezado=False, cierre_logo=1.5
    (medidor sin logo ni @ arriba y luego el logo en grande sobre negro).
    """
    pct = p["descuento"]
    idx, etiqueta, color, frac = nivel(pct)
    chips = etiquetas(p)

    base = Image.new("RGB", (W, H), FONDO)
    d = ImageDraw.Draw(base)
    if encabezado:
        d.text((64, 84), HANDLE, font=fuente("Inter-Regular.otf", 32), fill=(184, 187, 194))
        pegar_logo(base, 130, True, 36, 50)

    tarjeta = Image.new("RGBA", (952, 620), (0, 0, 0, 0))
    ImageDraw.Draw(tarjeta).rounded_rectangle((0, 0, 951, 619), 36, fill=BLANCO)
    foto = Image.open(imagen).convert("RGB")
    s = min(900 / foto.width, 580 / foto.height)
    foto = foto.resize((int(foto.width * s), int(foto.height * s)), Image.LANCZOS)
    tarjeta.paste(foto, ((952 - foto.width) // 2, (620 - foto.height) // 2))

    f_nombre = fuente("Inter-SemiBold.otf", 44)
    f_antes = fuente("Inter-Regular.otf", 48)
    f_pct = fuente("InterDisplay-Black.otf", 96)
    f_banda = fuente("InterDisplay-Black.otf", 76)
    f_cta = fuente("Inter-Bold.otf", 40)
    # Nombre completo (sin cortar): se achica la letra hasta que quepa en el espacio disponible.
    for t_nombre in range(44, 25, -2):
        f_nombre = fuente("Inter-SemiBold.otf", t_nombre)
        renglones = envolver(d, p["titulo"], f_nombre, 952)
        alto_renglon = int(t_nombre * 1.22)
        if len(renglones) * alto_renglon <= 165:
            break
    y_antes = 960 + len(renglones) * alto_renglon + 14
    antes = "Antes " + dinero(p["precio_antes"]) if p.get("precio_antes") else ""
    t_precio = 116   # se achica si el precio es largo, para no encimarse con el medidor
    while t_precio > 60 and d.textlength(dinero(p["precio"]), font=fuente("InterDisplay-Black.otf", t_precio)) > 500:
        t_precio -= 4

    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", salida],
        stdin=subprocess.PIPE)
    for fr in range(int(FPS * segundos)):
        t = fr / FPS * rapidez
        prog = lambda a, b: (t - a) / (b - a)
        im = base.copy()
        d = ImageDraw.Draw(im, "RGBA")
        k = _back(prog(0, 0.5))
        if k > 0.001:
            d.text((W // 2, 232), f"¡BAJÓ {pct}% HOY!", font=fuente("InterDisplay-Black.otf", 92 * k), fill=BLANCO, anchor="mm")
        k = _ease(prog(0.3, 1.0))
        if k > 0.001:
            c = tarjeta.copy()
            c.putalpha(c.getchannel("A").point(lambda v: int(v * k)))
            im.paste(c, (64, 300 + int((1 - k) * 80)), c)
        k = _ease(prog(0.9, 1.4))
        if k > 0.001:
            for n, r in enumerate(renglones):
                d.text((64, 960 + n * alto_renglon), r, font=f_nombre, fill=(255, 255, 255, int(255 * k)))
        k = _ease(prog(1.3, 1.7))
        if k > 0.001 and antes:
            d.text((64, y_antes), antes, font=f_antes, fill=GRIS + (int(255 * k),))
            sl = _ease(prog(1.7, 2.1))
            if sl > 0:
                x0 = 64 + d.textlength("Antes ", font=f_antes)
                x1 = 64 + d.textlength(antes, font=f_antes)
                d.line((x0, y_antes + 32, x0 + (x1 - x0) * sl, y_antes + 26), fill=COLORES[3], width=7)
        k = _back(prog(2.0, 2.4))
        if k > 0.001:
            d.text((64, 1290), dinero(p["precio"]), font=fuente("InterDisplay-Black.otf", t_precio * k), fill=BLANCO, anchor="lm")
        if t >= 2.4:
            k = _ease(prog(2.6, 4.8))
            wob = 6 * math.sin((t - 4.8) * 30 / rapidez) * math.exp(-(t - 4.8) * 5) if 4.8 < t < 5.6 else 0
            _medidor(im, k * frac, 180 - 180 * frac * k + wob, color)
            col = COLORES[min(3, int(k * frac * 4 - 1e-9))] if k > 0 else GRIS
            d.text((760, 1530), f"-{int(round(pct * k))}%", font=f_pct, fill=col, anchor="mm")
        k = _back(prog(4.0, 4.4))
        if k > 0.001 and chips:
            cf = fuente("Inter-Bold.otf", 30 * k)
            x = 64
            for c in chips:
                tw = d.textlength(c, font=cf)
                d.rounded_rectangle((x, 1600, x + tw + 36, 1600 + int(56 * k)), 28, fill=(42, 44, 49))
                d.text((x + 18, 1600 + int(28 * k)), c, font=cf, fill=BLANCO, anchor="lm")
                x += tw + 50
        k = _back(prog(5.0, 5.4))
        if k > 0.001:
            y = 1700 + int((1 - k) * 240)
            d.rounded_rectangle((64, y, W - 64, y + 130), 30, fill=color)
            d.text((W // 2, y + 65), etiqueta, font=f_banda, fill=(17, 17, 17), anchor="mm")
        ff.stdin.write(im.tobytes())
    if cierre_logo > 0:
        logo = Image.open(LOGO).convert("RGBA")
        for fr in range(int(FPS * cierre_logo)):
            k = _back(fr / FPS / 0.35)
            im = Image.new("RGB", (W, H), (0, 0, 0))
            tam = max(2, int(640 * k))
            lg = logo.resize((tam, tam), Image.LANCZOS)
            im.paste(lg, ((W - tam) // 2, (H - tam) // 2 - 40), lg)
            ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg falló al generar " + salida)
    return salida
