"""Biblioteca de música propia (dominio público, CC0): se compone acá con cuerdas pulsadas, marimba, bajo y percusión sintetizados.

python -m motor_ia.musica   -> rehace assets/musica_cc0/*.mp3
"""
import os, subprocess, wave
import numpy as np
from motor_ia.comun import ROOT
SR = 44100; R = np.random.default_rng(11)


def f(m): return 440 * 2 ** ((m - 69) / 12)


def cuerda(m, L=1.4, br=.5, dec=.996):
    """Karplus-Strong: suena a ukelele / guitarra chica."""
    N = int(SR / f(m)); b = R.uniform(-1, 1, N); b = br * b + (1 - br) * np.convolve(b, np.ones(5) / 5, 'same'); n = int(L * SR); o = np.empty(n)
    for i in range(0, n, N):
        k = min(N, n - i); o[i:i + k] = b[:k]; b = dec * .5 * (b + np.roll(b, 1))
    return o * np.minimum(1, np.arange(n)[::-1] / (.05 * SR))


def marimba(m, L=.7):
    t = np.arange(int(L * SR)) / SR; w = 2 * np.pi * f(m) * t
    return np.sin(w) * np.exp(-t * 6) + .35 * np.sin(3.93 * w) * np.exp(-t * 16) + .12 * np.sin(9.2 * w) * np.exp(-t * 40)


def bajo(m, L=.45):
    t = np.arange(int(L * SR)) / SR; w = 2 * np.pi * f(m) * t
    return (np.sin(w) + .3 * np.sin(2 * w)) * np.exp(-t * 4) * np.minimum(1, t / .006) * np.minimum(1, (L - t) / .03)


def silbido(m, L=.5):
    t = np.arange(int(L * SR)) / SR; v = 1 + .006 * np.sin(2 * np.pi * 5.5 * t)
    return np.sin(2 * np.pi * np.cumsum(f(m) * v) / SR) * np.minimum(1, t / .04) * np.minimum(1, (L - t) / .08)


def ruido(L, dec, hp):
    n = int(L * SR); x = R.normal(0, 1, n); x = x - np.convolve(x, np.ones(hp) / hp, 'same'); return x * np.exp(-np.arange(n) / SR * dec)


def bombo():
    t = np.arange(int(.22 * SR)) / SR; return np.sin(2 * np.pi * np.cumsum(48 + 90 * np.exp(-t * 38)) / SR) * np.exp(-t * 15)


TEMAS = {   # acordes (raíz, notas), pulso, patrón
 'patio-ukelele': dict(bpm=112, ac=[(48, (60, 64, 67, 72)), (43, (59, 62, 67, 71)), (45, (60, 64, 69, 72)), (41, (60, 65, 69, 72))], mel='silbido', sw=.0),
 'siesta-marimba': dict(bpm=96, ac=[(41, (60, 65, 69, 72)), (48, (60, 64, 67, 72)), (43, (59, 62, 65, 67)), (48, (60, 64, 67, 70))], mel='marimba', sw=.12),
 'chapuzon-saltarin': dict(bpm=124, ac=[(43, (59, 62, 67, 71)), (40, (59, 64, 67, 71)), (48, (60, 64, 67, 72)), (38, (57, 62, 66, 69))], mel='marimba', sw=.0),
 'curiosidad-pizzicato': dict(bpm=104, ac=[(45, (57, 60, 64, 69)), (41, (57, 60, 65, 69)), (43, (59, 62, 67, 71)), (40, (56, 59, 64, 68))], mel='pizz', sw=.08),
}


def tema(nom, comp=20):
    T = TEMAS[nom]; b = 60 / T['bpm']; n = int(comp * 4 * b * SR); X = np.zeros((n + SR * 2, 2)); r = np.random.default_rng(sum(map(ord, nom)))
    def pon(t, s, g, pan=0.):
        i = int(t * SR); e = min(len(X), i + len(s)); s = s[:e - i] * g; X[i:e, 0] += s * (1 - max(0, pan)); X[i:e, 1] += s * (1 + min(0, pan))
    motivo = [[int(r.integers(0, 4)) if r.random() < d else None for d in (.95, .3, .75, .55, .6, .7, .85, .3)] for _ in range(2)]
    for c in range(comp):
        raiz, no = T['ac'][c % 4]; t0 = c * 4 * b
        for k, g in enumerate((1, 0, .7, .8, 0, .8, .7, .75)):                   # rasguido
            if not g: continue
            t = t0 + k * b / 2 + (T['sw'] * b if k % 2 else 0); ns = no if k % 2 == 0 else no[::-1]
            if T['mel'] == 'pizz': pon(t, cuerda(ns[k % 4], .35, .3, .985), .30 * g, .2); continue
            for q, m in enumerate(ns): pon(t + q * .011, cuerda(m, .9 if k in (0, 3) else .5, .45, .993), .13 * g, .25)
        for k in (0, 1.5, 2, 3): pon(t0 + k * b, bajo(raiz if k != 2 else raiz + 7), .34)
        if c >= 2:
            for k in range(4): pon(t0 + k * b, bombo(), .38 if k % 2 == 0 else 0); pon(t0 + k * b + b / 2, ruido(.06, 60, 5), .07, -.4)
            for k in (1, 3): pon(t0 + k * b, ruido(.12, 32, 9), .16, -.1)
        if c % 8 >= 4 or (c % 8 >= 2 and c > 8):                                   # melodía
            for k, q in enumerate(motivo[c % 2]):
                if q is None: continue
                m = no[q] + 12; t = t0 + k * b / 2 + (T['sw'] * b if k % 2 else 0)
                s, g = (silbido(m, b * .6), .07) if T['mel'] == 'silbido' else (marimba(m), .20) if T['mel'] == 'marimba' else (cuerda(m, .5, .6, .99), .3)
                pon(t, s, g, -.3)
    X = X[:n]; d = int(.19 * SR); E = X.copy(); E[d:] += .16 * X[:-d, ::-1]; E[2 * d:] += .07 * X[:-2 * d]
    return np.tanh(E / np.abs(E).max() * 1.3) * .8


if __name__ == '__main__':
    D = f'{ROOT}/assets/musica_cc0'; os.makedirs(D, exist_ok=True)
    for nom in TEMAS:
        x = tema(nom); p = f'/tmp/{nom}.wav'
        with wave.open(p, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-af', 'loudnorm=I=-18:TP=-2', '-ar', '44100', '-b:a', '128k', f'{D}/{nom}.mp3'], check=True); print(nom, round(len(x) / SR, 1), 's')
    open(f'{D}/LICENCIA.md', 'w').write('# Música del motor IA\n\nTemas originales compuestos por código (`motor_ia/musica.py`). Sin grabaciones ni melodías de terceros.\nSe liberan como **CC0 1.0** (dominio público): https://creativecommons.org/publicdomain/zero/1.0/deed.es\n')
