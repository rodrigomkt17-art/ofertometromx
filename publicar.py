"""Uso:
  python publicar.py verificar            -> solo revisa la conexión con Meta (no publica)
  python publicar.py carpeta salida/01 [ambos|facebook|instagram|ensayo-instagram]
                                          -> publica esa oferta: foto fija en FB + reel en IG

La carpeta es la que crea generar.py (medidor.mp4, facebook.txt, instagram.txt).
"""
import os
import random
import subprocess
import sys

from ofertometro import publicar


def imagen_fija(video, salida):
    """Último cuadro del video del medidor (ya con todo animado) como imagen fija para FB."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-0.2", "-i", video,
                    "-frames:v", "1", "-q:v", "2", salida], check=True)
    return salida


MUSICA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ofertometro", "recursos", "musica")


def preparar_video_ig(video, salida):
    """Copia del video para Instagram con una canción libre de derechos al azar (ofertometro/recursos/musica/),
    con salida suave al final. Si no hay canciones, lleva audio silencioso (Instagram pide pista de audio)."""
    canciones = sorted(f for f in os.listdir(MUSICA) if f.endswith(".mp3")) if os.path.isdir(MUSICA) else []
    if canciones:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                                   capture_output=True, text=True).stdout.strip() or 8)
        audio = ["-i", os.path.join(MUSICA, random.choice(canciones))]
        filtro = ["-filter_complex", f"[1:a]volume=0.8,afade=t=out:st={max(0, dur - 0.8):.2f}:d=0.8,"
                                     f"aresample=48000,apad[a]", "-map", "0:v", "-map", "[a]"]
    else:
        audio = ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
        filtro = ["-map", "0:v", "-map", "1:a"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, *audio, *filtro,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
                    "-movflags", "+faststart", salida], check=True)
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
        foto = os.path.join(carpeta, "facebook.jpg")  # post 1:1 que hace generar.py
        if not os.path.exists(foto):
            foto = imagen_fija(video, foto)
        print("Facebook publicado:", publicar.publicar_foto_facebook(foto, leer("facebook.txt")))
    video_ig = os.path.join(carpeta, "instagram.mp4")
    if not os.path.exists(video_ig):
        video_ig = preparar_video_ig(video, video_ig)
    url = os.environ.get("IG_VIDEO_URL")
    portada = os.environ.get("IG_COVER_URL")
    if donde in ("ambos", "instagram"):
        print("Instagram publicado:", publicar.publicar_reel_instagram(video_ig, leer("instagram.txt"), video_url=url, cover_url=portada))
    if donde == "ensayo-instagram":
        print(publicar.publicar_reel_instagram(video_ig, leer("instagram.txt"), ensayo=True, video_url=url, cover_url=portada))


if __name__ == "__main__":
    main()
