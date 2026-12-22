"""Efectos de sonido sintetizados (sin archivos externos ni derechos) para el reel del medidor.

Sigue la animación de reel.py: aparición de título y tarjeta, "pop" del precio, tic-tic de la aguja
que se va frenando, asentamiento de la aguja y golpe cuando entra la banda de nivel.
"""
import wave

import numpy as np

SR = 44100


def _pop(n_seg=0.09, f0=900, f1=300, vol=0.35):
    t = np.arange(int(SR * n_seg)) / SR
    f = f0 + (f1 - f0) * t / n_seg
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45) * vol


def _tic(vol=0.25):
    t = np.arange(int(SR * 0.025)) / SR
    ruido = np.random.default_rng(3).standard_normal(len(t))
    return (np.sin(2 * np.pi * 2400 * t) * 0.6 + ruido * 0.4) * np.exp(-t * 300) * vol


def _whoosh(dur=0.35, vol=0.18):
    n = int(SR * dur)
    ruido = np.random.default_rng(7).standard_normal(n)
    # filtro pasa-bajos simple que se va abriendo
    out = np.zeros(n)
    acc = 0.0
    for i in range(n):
        a = 0.03 + 0.25 * (i / n)
        acc += a * (ruido[i] - acc)
        out[i] = acc
    env = np.sin(np.pi * np.arange(n) / n) ** 2
    return out / (np.abs(out).max() + 1e-9) * env * vol


def _golpe(vol=0.5):
    t = np.arange(int(SR * 0.35)) / SR
    bajo = np.sin(2 * np.pi * (60 + 80 * np.exp(-t * 30)) * t) * np.exp(-t * 9)
    ruido = np.random.default_rng(5).standard_normal(len(t)) * np.exp(-t * 60) * 0.35
    return (bajo + ruido) * vol


def _poner(pista, sonido, seg):
    i = int(seg * SR)
    if i >= len(pista):
        return
    j = min(len(pista), i + len(sonido))
    pista[i:j] += sonido[: j - i]


def efectos_medidor(pct, salida, segundos=8, rapidez=1.0, cierre_logo=0.0):
    """Escribe un WAV estéreo con los efectos sincronizados a generar_reel(...)."""
    total = segundos + cierre_logo
    pista = np.zeros(int(SR * total) + SR // 10)
    real = lambda t_anim: t_anim / rapidez            # tiempo de la animación -> tiempo del video
    _poner(pista, _whoosh(0.3, 0.15), real(0.0))      # título
    _poner(pista, _whoosh(0.45, 0.12), real(0.3))     # tarjeta
    _poner(pista, _pop(0.08, 1200, 500, 0.3), real(2.05))   # precio
    # Aguja: un tic cada 5 puntos de descuento; ease-out => se van espaciando
    ease = lambda x: 1 - (1 - x) ** 3
    n_tics = max(3, int(pct // 5))
    for k in range(1, n_tics + 1):
        objetivo = k / n_tics
        # invertir ease: x tal que ease(x) = objetivo
        x = 1 - (1 - objetivo) ** (1 / 3)
        _poner(pista, _tic(0.22 + 0.1 * objetivo), real(2.6 + x * 2.2))
    _poner(pista, _pop(0.12, 260, 140, 0.35), real(4.8))    # la aguja se asienta
    _poner(pista, _pop(0.06, 1500, 900, 0.18), real(4.05))  # etiquetas
    _poner(pista, _golpe(0.55), real(5.05))                 # banda de nivel
    if cierre_logo > 0:
        _poner(pista, _golpe(0.45), segundos + 0.05)         # logo final
    pista = np.clip(pista, -1, 1)
    est = (np.stack([pista, pista], axis=1) * 32767).astype(np.int16)
    with wave.open(salida, "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(est.tobytes())
    return salida
