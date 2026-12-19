"""Uso:
  python publicar.py verificar            -> solo revisa la conexión con Meta (no publica)
  python publicar.py carpeta salida/01 [ambos|facebook|instagram|ensayo-instagram]
                                          -> publica esa oferta: foto fija en FB + reel en IG

La carpeta es la que crea generar.py (medidor.mp4, facebook.txt, instagram.txt).
"""
import os
import subprocess
import sys

from ofertometro import publicar


def imagen_fija(video, salida):
    """Último cuadro del video del medidor (ya con todo animado) como imagen fija para FB."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-0.2", "-i", video,
                    "-frames:v", "1", "-q:v", "2", salida], check=True)
    return salida


def main():
    if sys.argv[1] == "verificar":
        pagina, ig = publicar.verificar()
        print(f"Facebook OK: {pagina['name']} ({pagina.get('fan_count', 0)} seguidores)")
        print(f"Instagram OK: @{ig['username']} ({ig.get('followers_count', 0)} seguidores, {ig.get('media_count', 0)} publicaciones)")
        return
    carpeta = sys.argv[2]
    leer = lambda n: open(os.path.join(carpeta, n), encoding="utf-8").read().strip()
    video = os.path.join(carpeta, "medidor.mp4")
    donde = sys.argv[3] if len(sys.argv) > 3 else "ambos"
    if donde in ("ambos", "facebook"):
        foto = imagen_fija(video, os.path.join(carpeta, "facebook.jpg"))
        print("Facebook publicado:", publicar.publicar_foto_facebook(foto, leer("facebook.txt")))
    if donde in ("ambos", "instagram"):
        print("Instagram publicado:", publicar.publicar_reel_instagram(video, leer("instagram.txt")))
    if donde == "ensayo-instagram":
        print(publicar.publicar_reel_instagram(video, leer("instagram.txt"), ensayo=True))


if __name__ == "__main__":
    main()
