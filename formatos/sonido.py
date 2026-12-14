"""Sonido sintetizado para el laboratorio de formatos: camas musicales y efectos, sin licencias ni descargas.

Camas (cama(nombre, dur, path, bpm)): 'pop' (alegre, bombo en negras), 'lofi' (relajada, swing), 'pad' (ambiente, sin ritmo),
'rebote' (memes: bajo saltarín + pizzicato), 'pulso' (informativo: tic-tac sintético + bajo).
Efectos (sfx(tipo)): whoosh, pop, boom, plip, splash, chorro, scratch, click, ding, swish, tick, burbuja, risa_no (no hay risas grabadas).
pista(eventos, dur, path) mezcla una lista de (t, tipo, ganancia) en un wav mono de 48 kHz.
"""
import math, wave
import numpy as np

SR = 48000
RNG = np.random.default_rng(7)


def _w(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((x * 32767).astype('<i2').tobytes())
    return path


def _t(L): return np.arange(int(L * SR)) / SR


def _env(L, a=.005, r=.2):
    t = _t(L); return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))


def _lp(x, k):
    k = max(1, int(k)); return np.convolve(x, np.ones(k) / k, 'same')


def _hp(x, k): return x - _lp(x, k)


def _bp(x, lo, hi):
    """Pasabanda por FFT (suficiente para ruido)."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))


def _norm(x, g=1.0):
    m = np.max(np.abs(x)) or 1; return x / m * g


# ------------------------------------------------------------------ efectos

def sfx(tipo):
    if tipo == 'whoosh':
        L = .45; t = _t(L); nz = RNG.normal(0, 1, len(t))
        sweep = np.concatenate([_bp(nz[i:i + 2400], 300 + 5000 * (i / len(t)), 1200 + 7000 * (i / len(t))) for i in range(0, len(t), 2400)])[:len(t)]
        return _norm(sweep * np.sin(np.pi * t / L) ** 2, .55)
    if tipo == 'swish':
        L = .22; t = _t(L); nz = _bp(RNG.normal(0, 1, len(t)), 2500, 9000)
        return _norm(nz * np.sin(np.pi * t / L) ** 3, .4)
    if tipo == 'pop':
        L = .12; t = _t(L); f = 900 * np.exp(-t * 30) + 260
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(L, .001, .03) * .6
    if tipo == 'boom':
        L = 1.2; t = _t(L); f = 38 + 90 * np.exp(-t * 6)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(L, .002, .45)
        s += _lp(RNG.normal(0, 1, len(t)), 60) * _env(L, .001, .05) * .8
        return _norm(np.tanh(s * 2.2), .9)
    if tipo == 'plip':                          # gota: tono que sube rápido
        L = .16; t = _t(L); f = 700 + 1900 * (1 - np.exp(-t * 40))
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(L, .001, .035) * .45
    if tipo == 'burbuja':
        L = .09; t = _t(L); f = 380 + 2600 * t / L
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(L, .002, .025) * .35
    if tipo == 'splash':
        L = 1.4; t = _t(L); nz = RNG.normal(0, 1, len(t))
        body = _bp(nz, 250, 6500) * (np.minimum(1, t / .015) * np.exp(-t * 3.2))
        hiss = _bp(nz, 3500, 12000) * np.exp(-t * 1.6) * .35
        s = body + hiss
        for k in range(14):                     # gotas que caen después
            i = int(SR * (.18 + RNG.random() * 1.0)); p = sfx('plip') * (.25 + .4 * RNG.random())
            s[i:i + len(p)] += p[:len(s) - i]
        return _norm(s, .8)
    if tipo == 'chorro':                        # chorro continuo de rociador (1 s, para repetir)
        L = 1.0; nz = RNG.normal(0, 1, int(L * SR))
        s = _bp(nz, 900, 9000) * (.7 + .3 * np.sin(2 * np.pi * 7 * _t(L)))
        return _norm(s, .3)
    if tipo == 'scratch':
        L = .5; t = _t(L); ph = np.cumsum(220 * (1 + .9 * np.sin(2 * np.pi * 9 * t))) / SR
        s = np.sign(np.sin(2 * np.pi * ph)) * .3 + _bp(RNG.normal(0, 1, len(t)), 800, 5000) * .5
        return _norm(s * _env(L, .005, .35), .5)
    if tipo == 'boing':                         # resorte de dibujito: tono que sube con vibrato
        L = .42; t = _t(L); f = 170 + 520 * (t / L) ** .6 + 60 * np.sin(2 * np.pi * 22 * t) * np.exp(-t * 4)
        return _norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(L, .003, .2), .5)
    if tipo == 'bip':                           # pixel: onda cuadrada corta
        L = .09; t = _t(L); return np.sign(np.sin(2 * np.pi * 988 * t)) * _env(L, .001, .03) * .22
    if tipo == 'moneda':                        # pixel: dos notas cuadradas
        L = .28; t = _t(L); f = np.where(t < .07, 988, 1319)
        return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * _env(L, .001, .2) * .2
    if tipo == 'click':
        L = .03; t = _t(L); return _bp(RNG.normal(0, 1, len(t)), 2000, 9000) * _env(L, .0005, .006) * .7
    if tipo == 'tick':
        L = .05; t = _t(L); return np.sin(2 * np.pi * 2400 * t) * _env(L, .0005, .01) * .35
    if tipo == 'ding':
        L = 1.2; t = _t(L)
        s = sum(np.sin(2 * np.pi * f * t) * g for f, g in ((1318.5, 1), (2637, .35), (3951, .12)))
        return _norm(s * _env(L, .002, .35), .45)
    if tipo == 'tecla':                          # notificación / burbuja de comentario
        L = .32; t = _t(L)
        s = np.sin(2 * np.pi * 880 * t) * _env(L, .002, .06) + np.sin(2 * np.pi * 1320 * np.maximum(0, t - .09)) * _env(L, .002, .09) * (t > .09)
        return _norm(s, .4)
    if tipo == 'riser':
        L = 1.6; t = _t(L); nz = RNG.normal(0, 1, len(t))
        s = np.concatenate([_bp(nz[i:i + 2400], 400 + 6000 * (i / len(t)) ** 2, 2000 + 9000 * (i / len(t)) ** 2) for i in range(0, len(t), 2400)])[:len(t)]
        return _norm(s * (t / L) ** 2, .45)
    raise ValueError(tipo)


def pista(eventos, dur, path):
    """eventos: [(t, tipo, ganancia)] -> wav mono."""
    n = int(dur * SR) + 1; buf = np.zeros(n, np.float32); cache = {}
    for t, tipo, g in eventos:
        s = cache.get(tipo)
        if s is None: s = cache[tipo] = sfx(tipo)
        i = int(max(0, t) * SR); j = min(n, i + len(s))
        if i < n: buf[i:j] += s[:j - i] * g
    return _w(path, buf * .9)


# ------------------------------------------------------------------ camas musicales

NOTAS = {'C': 261.63, 'D': 293.66, 'E': 329.63, 'F': 349.23, 'G': 392.0, 'A': 440.0, 'B': 493.88}
PROGS = {   # (raíz del bajo, acorde) por compás
    'pop': [('C', 'CEG'), ('G', 'GBD'), ('A', 'ACE'), ('F', 'FAC')],
    'lofi': [('D', 'DFAC'), ('G', 'GBDF'), ('C', 'CEGB'), ('A', 'ACEG')],
    'pad': [('F', 'FAC'), ('C', 'CEG'), ('D', 'DFA'), ('A', 'ACE')],
    'rebote': [('C', 'CEG'), ('C', 'CEG'), ('F', 'FAC'), ('G', 'GBD')],
    'pulso': [('E', 'EGB'), ('C', 'CEG'), ('G', 'GBD'), ('D', 'DFA')],
}


def _f(n, oct=0): return NOTAS[n] * (2 ** oct)


def _tono(f, L, forma='sin', a=.005, r=.4):
    t = _t(L)
    if forma == 'sin': s = np.sin(2 * np.pi * f * t)
    elif forma == 'tri': s = 2 / np.pi * np.arcsin(np.sin(2 * np.pi * f * t))
    elif forma == 'saw': s = _lp(2 * ((f * t) % 1) - 1, 6)
    elif forma == 'piano': s = sum(np.sin(2 * np.pi * f * k * t) * math.exp(-k * .9) for k in range(1, 6)) * np.exp(-t * 2.2)
    elif forma == 'pluck': s = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 8)) * np.exp(-t * 9)
    else: s = np.sin(2 * np.pi * f * t)
    return s * _env(L, a, r)


def cama(nombre, dur, path, bpm=None):
    bpm = bpm or {'pop': 118, 'lofi': 82, 'pad': 70, 'rebote': 128, 'pulso': 100}[nombre]
    beat = 60 / bpm; bar = 4 * beat; n = int(dur * SR) + SR; buf = np.zeros(n, np.float32)

    def put(t, s, g=1.0):
        i = int(t * SR); j = min(n, i + len(s))
        if 0 <= i < n: buf[i:j] += s[:j - i] * g

    kick = (lambda: (lambda t: np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-t * 32)) / SR) * np.exp(-t * 8))(_t(.32)))()
    snare = _bp(RNG.normal(0, 1, int(.18 * SR)), 900, 8000) * _env(.18, .001, .05) * .5
    hat = _bp(RNG.normal(0, 1, int(.04 * SR)), 6000, 14000) * _env(.04, .0005, .012) * .35
    prog = PROGS[nombre]; nb = int(dur / bar) + 2
    for b in range(nb):
        t0 = b * bar; root, ch = prog[b % len(prog)]
        if nombre == 'pad':
            for k, nt in enumerate(ch): put(t0, _tono(_f(nt, -1 if k else -2), bar * 1.4, 'tri', a=.8, r=1.6), .10)
            for s in range(8):
                if RNG.random() < .45: put(t0 + s * beat / 2, _tono(_f(ch[RNG.integers(len(ch))], 1), .9, 'piano'), .05)
            continue
        for s in range(4):
            tb = t0 + s * beat
            if nombre in ('pop', 'rebote', 'pulso') or s in (0, 2): put(tb, kick, .55 if nombre != 'lofi' else .4)
            if s in (1, 3): put(tb + (beat * .06 if nombre == 'lofi' else 0), snare, .35 if nombre != 'pulso' else .15)
            for h in (0, .5):
                sw = .58 if nombre == 'lofi' else .5
                put(tb + beat * (0 if h == 0 else sw), hat, .5 if h else .3)
        if nombre == 'pulso':
            for s in range(8): put(t0 + s * beat / 2, sfx('tick'), .25)
        bass_pat = {'pop': [0, 1.5, 2, 3], 'lofi': [0, 2.5], 'rebote': [0, .75, 1.5, 2, 2.75, 3.5], 'pulso': [0, 1, 2, 3]}[nombre]
        for p in bass_pat:
            put(t0 + p * beat, _tono(_f(root, -2), beat * .9, 'tri' if nombre != 'rebote' else 'saw', a=.004, r=.25), .22)
        voic = 'piano' if nombre in ('lofi', 'pop') else 'pluck'
        hits = {'pop': [0, 1.5, 2.5], 'lofi': [0, 2.25], 'rebote': [.5, 1.5, 2.5, 3.5], 'pulso': [0, 2]}[nombre]
        for p in hits:
            for k, nt in enumerate(ch[:3]): put(t0 + p * beat + k * .012, _tono(_f(nt), beat * 1.6, voic), .07)
        if nombre == 'pop' and b % 2 == 1:
            mel = [ch[0], ch[1], ch[2], ch[1]]
            for k, nt in enumerate(mel): put(t0 + (k * .5 + 2) * beat, _tono(_f(nt, 1), beat * .5, 'pluck'), .06)
    if nombre == 'lofi':        # vinilo
        buf += _hp(RNG.normal(0, 1, n), 3) * .006
        for _ in range(int(dur * 3)): put(RNG.random() * dur, sfx('click'), .08)
    buf = buf[:int(dur * SR)]
    fade = int(.8 * SR); buf[-fade:] *= np.linspace(1, 0, fade)
    return _w(path, np.tanh(_norm(buf, .9) * 1.2) * .8)


def ambiente(dur, path, tipo='patio'):
    """Ambiente de fondo: 'patio' (aire + pájaros lejanos + agua suave), 'agua' (rociador continuo)."""
    n = int(dur * SR) + 1; t = np.arange(n) / SR
    if tipo == 'agua':
        s = _bp(RNG.normal(0, 1, n), 700, 10000) * (.8 + .2 * np.sin(2 * np.pi * .3 * t)) * .35
    else:
        s = _lp(RNG.normal(0, 1, n), 120) * 2.5 + _bp(RNG.normal(0, 1, n), 1500, 6000) * .05
        for _ in range(int(dur / 2.5)):
            i = int(RNG.random() * (n - SR)); L = int(.12 * SR); x = np.arange(L) / SR
            f0 = 2600 + 1400 * RNG.random()
            ch = np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.sin(2 * np.pi * 18 * x)) / SR) * np.sin(np.pi * x / x[-1]) * .05
            for k in range(RNG.integers(1, 4)):
                j = i + int(k * .16 * SR); s[j:j + L] += ch[:len(s[j:j + L])]
    return _w(path, _norm(s, .5))
