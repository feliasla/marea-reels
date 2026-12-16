"""Nitidez de las tomas reales: ningún video sale con tomas borrosas o movidas del producto.

Para cada clip de assets/clips/index.json mide la nitidez (varianza del laplaciano, en gris, 480 px de ancho)
en 8 cuadros repartidos, solo en la zona que se usa (sin la franja de textos quemados: comun.zona_limpia).
  nitidez      = mediana de los cuadros
  nitidez_min  = el peor cuadro (una sacudida a mitad de la toma)
Marca "borrosa": true cuando la mediana queda debajo del umbral, o cuando el peor cuadro es muy malo o cae a menos del 15% de la mediana (toma movida).
comun.indice() deja afuera las borrosas: así ninguna plantilla las puede elegir.

uso: python herramientas/nitidez.py            (mide las que faltan y guarda el índice)
     python herramientas/nitidez.py --todas    (vuelve a medir todo)
     python herramientas/nitidez.py --ver      (lista de peor a mejor)
"""
import os, sys, json, subprocess, argparse
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(AQUI)
IDX = f'{ROOT}/assets/clips/index.json'
W = 480
UMBRAL = float(os.environ.get('NITIDEZ_MIN', 38))        # mediana mínima
UMBRAL_PEOR = float(os.environ.get('NITIDEZ_PEOR', 14))  # peor cuadro mínimo (movida)


def _cuadros(path, dur, n=8):
    out = []
    for k in range(n):
        t = dur * (k + .5) / n
        r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', path, '-frames:v', '1', '-vf', f'scale={W}:-2,format=gray',
                            '-f', 'rawvideo', '-'], capture_output=True)
        if r.returncode or not r.stdout: continue
        h = len(r.stdout) // W
        if h < 10: continue
        out.append(np.frombuffer(r.stdout[:W * h], np.uint8).reshape(h, W).astype(np.float32))
    return out


def lap_var(g):
    l = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(l.var())


def medir(c):
    sys.path.insert(0, AQUI); import comun
    p = f'{ROOT}/assets/clips/{c["file"]}'
    fr = _cuadros(p, float(c.get('dur') or 3))
    if not fr: return None
    y0, y1 = comun.zona_limpia(c)
    vals = [lap_var(f[int(f.shape[0] * y0):max(int(f.shape[0] * y0) + 10, int(f.shape[0] * y1))]) for f in fr]
    return round(float(np.median(vals)), 1), round(min(vals), 1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--todas', action='store_true'); ap.add_argument('--ver', action='store_true'); a = ap.parse_args()
    idx = json.load(open(IDX))
    if not a.ver:
        for c in idx:
            if 'nitidez' in c and not a.todas: continue
            m = medir(c)
            if m is None: continue
            c['nitidez'], c['nitidez_min'] = m
        for c in idx:
            if 'nitidez' in c:
                c['borrosa'] = bool(c['nitidez'] < UMBRAL or c['nitidez_min'] < UMBRAL_PEOR or c['nitidez_min'] < .15 * c['nitidez']) or bool(c.get('borrosa_a_mano'))
        json.dump(idx, open(IDX, 'w'), ensure_ascii=False, indent=1)
    for c in sorted(idx, key=lambda c: c.get('nitidez', 1e9)):
        print(f"{c['file']:32s} {c.get('nitidez', '-'):>8} {c.get('nitidez_min', '-'):>8} {'BORROSA' if c.get('borrosa') else ''} {' '.join(c['tags'])}")


if __name__ == '__main__':
    main()
