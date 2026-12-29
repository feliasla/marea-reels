"""Vista rápida de un guion SIN generar voz: python fresco/peluche/vista.py p02 p03 -> trabajo/vista.jpg (1 cuadro por línea)."""
import sys, os, json, subprocess, glob, producir as P
G = {g['id']: g for g in P.leer(os.path.join(P.AQUI, 'guiones.json'), [])}; filas = []
for gid in sys.argv[1:]:
    g = G[gid]; t = .1; T = []; W = []
    for i, l in enumerate(g['lineas']):
        T.append(t if i else 0)
        for w in l['t'].split(): W.append(dict(w=w, a=round(t, 2), b=round(t + .3, 2), p=i)); t += .34
        t += .25
    tl = dict(T=T, words=W, end=t + 1, lineas=g['lineas'], perro=g['perro']); fin = T[1:] + [t + 1]
    for f in glob.glob(os.path.join(P.TR, 'm*.jpg')): os.remove(f)
    P.dibujar(tl, None, None, [a + (b - a) * .8 for a, b in zip(T, fin)])
    o = os.path.join(P.TR, f'fila_{gid}.jpg'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(P.TR, 'm%02d.jpg'), '-vf', 'scale=200:-1,tile=13x1', '-frames:v', '1', o], check=True); filas.append(o)
subprocess.run(['ffmpeg', '-v', 'error', '-y'] + sum([['-i', f] for f in filas], []) + (['-filter_complex', f'vstack={len(filas)}'] if len(filas) > 1 else []) + [os.path.join(P.TR, 'vista.jpg')], check=True)
