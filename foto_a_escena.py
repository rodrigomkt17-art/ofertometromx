"""Uso: python foto_a_escena.py foto.png escena.mp4

Convierte la foto de la modelo en la escena de 8 s que usa armar_reel_escena.py: vertical 1080x1920 con un
acercamiento lento del 6%. Si la foto no es 9:16 se recorta al centro.
"""
import subprocess
import sys

from PIL import Image, ImageOps

ANCHO, ALTO, FPS, SEGUNDOS, ZOOM = 1080, 1920, 30, 8, 0.06


def foto_a_escena(foto, salida):
    im = ImageOps.exif_transpose(Image.open(foto)).convert("RGB")
    im = ImageOps.fit(im, (ANCHO * 3 // 2, ALTO * 3 // 2), Image.LANCZOS)
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ANCHO}x{ALTO}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", salida],
        stdin=subprocess.PIPE)
    cuadros = FPS * SEGUNDOS
    for i in range(cuadros):
        z = 1 + ZOOM * i / (cuadros - 1)
        w, h = im.width / z, im.height / z
        x, y = (im.width - w) / 2, (im.height - h) * 0.47      # hacia la cara
        ffmpeg.stdin.write(im.transform((ANCHO, ALTO), Image.AFFINE, (w / ANCHO, 0, x, 0, h / ALTO, y),
                                        Image.BICUBIC).tobytes())
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        sys.exit("ffmpeg no pudo crear la escena.")


if __name__ == "__main__":
    foto_a_escena(*sys.argv[1:3])
