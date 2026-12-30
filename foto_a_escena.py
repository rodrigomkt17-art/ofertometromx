"""Uso: python foto_a_escena.py foto.png escena.mp4 [subir]

Convierte la foto de la modelo en la escena de 8 s que usa armar_reel_escena.py: vertical 1080x1920 con un
acercamiento lento del 6%. Si la foto no es 9:16 se recorta al centro.
subir (0 a 0.15): cuánto se recorre la foto hacia arriba cuando entra la información, para que no tape un producto
que ella sostiene a la altura del pecho. Lo que falta abajo se rellena con reflejo (queda bajo la sombra).
"""
import subprocess
import sys

from PIL import Image, ImageOps

ANCHO, ALTO, FPS, SEGUNDOS, ZOOM = 1080, 1920, 30, 8, 0.06


def foto_a_escena(foto, salida, subir=0.0):
    im = ImageOps.exif_transpose(Image.open(foto)).convert("RGB")
    im = ImageOps.fit(im, (ANCHO * 3 // 2, ALTO * 3 // 2), Image.LANCZOS)
    alto = im.height
    if subir:
        extra = int(alto * subir) + 2
        lienzo = Image.new("RGB", (im.width, alto + extra))
        lienzo.paste(im, (0, 0))
        lienzo.paste(ImageOps.flip(im.crop((0, alto - extra, im.width, alto))), (0, alto))
        im = lienzo
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ANCHO}x{ALTO}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", salida],
        stdin=subprocess.PIPE)
    cuadros = FPS * SEGUNDOS
    for i in range(cuadros):
        z = 1 + ZOOM * i / (cuadros - 1)
        w, h = im.width / z, alto / z
        k = max(0.0, min(1.0, (i / FPS - 1.9) / 1.0))
        x, y = (im.width - w) / 2, (alto - h) * 0.47 + alto * subir * k * k * (3 - 2 * k)   # hacia la cara
        ffmpeg.stdin.write(im.transform((ANCHO, ALTO), Image.AFFINE, (w / ANCHO, 0, x, 0, h / ALTO, y),
                                        Image.BICUBIC).tobytes())
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        sys.exit("ffmpeg no pudo crear la escena.")


if __name__ == "__main__":
    foto_a_escena(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.0)
