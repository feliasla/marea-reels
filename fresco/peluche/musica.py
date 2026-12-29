"""Música propia por código (sin derechos de nadie): marimba, bajo y percusión suave; cambia de menor a mayor cuando aparece la manta."""
import numpy as np
def pista(N, sr, fin, giro, semilla):
    R = np.random.default_rng(semilla); m = np.zeros((N, 2)); tr = int(R.integers(-4, 5)); bpm = int(R.choice([104, 108, 112, 116, 120])); b = 60 / bpm
    f = lambda n: 440 * 2 ** ((n + tr - 69) / 12); tt = lambda d: np.arange(int(sr * d)) / sr
    def add(x, t, g=1, pan=0):
        i = int(t * sr)
        if 0 <= i < N: x = x[:N - i] * g; m[i:i + len(x), 0] += x * np.sqrt((1 - pan) / 2) * 1.4; m[i:i + len(x), 1] += x * np.sqrt((1 + pan) / 2) * 1.4
    def mar(n, d=.5): x = tt(d); w = f(n); return (np.sin(2*np.pi*w*x) + .35*np.sin(2*np.pi*3.93*w*x)*np.exp(-x*22) + .12*np.sin(2*np.pi*9.2*w*x)*np.exp(-x*50)) * np.exp(-x*8) * np.minimum(1, x*400)
    def bajo(n, d=.32): x = tt(d); w = f(n); return np.tanh(1.6*(np.sin(2*np.pi*w*x) + .3*np.sin(4*np.pi*w*x))) * np.exp(-x*5) * np.minimum(1, x*200) * np.minimum(1, (d-x)*60)
    def bombo(): x = tt(.22); return np.sin(2*np.pi*(48*x + 7*(1-np.exp(-x*32)))) * np.exp(-x*15)
    def ruido(d, k, hp=True): x = R.standard_normal(int(sr*d)); x = np.diff(x, prepend=0) if hp else np.convolve(x, np.ones(12)/12, 'same'); return x * np.exp(-tt(d)*k)[:len(x)]
    def pad(ns, d): x = tt(d); y = sum(np.sin(2*np.pi*f(n)*x + np.sin(x*2+n)) + .4*np.sin(2*np.pi*f(n)*1.004*x) for n in ns); return y/len(ns)*np.minimum(1, x*2)*np.minimum(1, (d-x)*2)
    PA = [[0, None, None, 2, None, 1, None, 2], [0, None, 1, None, 2, None, 1, None]][int(R.integers(2))]; PB = [[0, None, 2, 1, None, 2, 3, 1], [0, 2, None, 1, 3, None, 2, 1], [3, None, 1, 2, None, 0, 2, None]][int(R.integers(3))]
    def seq(t, t1, ch, full):
        k = 0
        while t < t1 - .05:
            c = ch[(k // 8) % len(ch)]; s = k % 8; p = (PB if full else PA)[s]
            if p is not None: add(mar((c + [c[0] + 12])[p] + 12), t, .17, [-.4, .4][k % 2])
            if s in ((0, 3, 6) if full else (0, 5)): add(bajo(c[0] - 24), t, .3)
            if s == 0 or (full and s == 4): add(bombo(), t, .5)
            if full and s in (2, 6): add(ruido(.12, 30), t, .1); add(ruido(.1, 40, False), t, .2)
            if s % 2 or full: add(ruido(.05, 90), t, .035, .3)
            if s == 0: add(pad(c, b * 4), t, .05)
            t += b / 2; k += 1
    seq(0, giro - .08, [[57,60,64],[53,57,60],[50,53,57],[52,56,59]], False); seq(giro, fin, [[[60,64,67],[55,59,62],[57,60,64],[53,57,60]], [[60,64,67],[57,60,64],[53,57,60],[55,59,62]]][int(R.integers(2))], True)
    return m
