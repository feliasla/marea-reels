"""Blender (headless, módulo bpy de PyPI, GPL): explicadores 3D low-poly.

Reemplaza a "Blender MCP": el MCP necesita Blender abierto con interfaz y un agente manejándolo, cosa que no existe
en GitHub Actions. Acá la escena está escrita en Python (escena.py) y se renderiza con Cycles en CPU, gratis.
La toma REAL va en la pantalla magenta del diorama (ffmpeg la pone detrás, a resolución completa).

uso: python herramientas/blender/render.py <spec_dir> <out.mp4> [--seed N] [--res 432x768] [--samples 8]
Requiere BPY_PYTHON (un python con `pip install bpy`), por defecto el python actual.
"""
import os, re, sys, json, random, argparse, tempfile, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comun as C

AQUI = os.path.dirname(os.path.abspath(__file__))
BPY = os.environ.get('BPY_PYTHON', sys.executable)
FPS_B, STEP = 24, 2


def render(spec_dir, out, seed=1, res=(432, 768), samples=8):
    spec = C.guion(spec_dir); prod = spec.get('producto', 'soak'); nombre = C.NOMBRES.get(prod, prod.title())
    tmp = tempfile.mkdtemp(prefix='bl_')
    wav, words, D, _ = C.voz(spec_dir, tmp)
    F = C.frases_escena(words); END = 3.0; TOT = D + END
    ph = []
    for i, f in enumerate(F):
        t0 = 0 if i == 0 else round(f[0][1] - .06, 3); t1 = round(F[i + 1][0][1] - .06, 3) if i + 1 < len(F) else D
        ph.append({'t0': t0, 't1': t1, 'key': C.clave(f)})
    txt = ' '.join(w[0] for w in words).lower()
    storm = None
    m = next((i for i, f in enumerate(F) if re.search(r'trueno|truena|tormenta|lluvia|rayo', ' '.join(w[0] for w in f), re.I)), None)
    if m is not None: storm = [ph[m]['t0'], ph[m]['t1']]
    plan = {'dur': D, 'end': END, 'frases': ph, 'tormenta': storm, 'seed': seed, 'step': STEP, 'res': list(res), 'samples': samples,
            'font': f'{C.FONTS}/Anton-Regular.ttf'}
    json.dump(plan, open(f'{tmp}/plan.json', 'w'))
    C.sh(BPY, f'{AQUI}/escena.py', f'{tmp}/plan.json', f'{tmp}/fr', stdout=subprocess.DEVNULL)
    # el fondo: tomas reales cortadas en los mismos tiempos (una por frase) + cierre
    pool = C.elegir(prod, len(ph) + 1, seed); rnd = random.Random(seed); segs = []
    for i, (a, b) in enumerate([(p['t0'], p['t1']) for p in ph] + [(D, TOT)]):
        c = pool[i % len(pool)]; d = b - a
        ss = rnd.uniform(0, max(0, c['dur'] - d - .1)) if c['dur'] > d + .2 else 0
        src = C.clip_limpio(c, C.W, C.H, t=d + .1, ss=ss)
        o = f'{tmp}/bg{i:02d}.mp4'
        C.sh('ffmpeg', '-v', 'error', '-y', '-i', src, '-t', f'{d:.3f}', '-an', '-vf', f'fps={C.FPS}', '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', o)
        segs.append(o)
    open(f'{tmp}/bg.txt', 'w').write(''.join(f"file '{s}'\n" for s in segs))
    C.sh('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/bg.txt', '-c', 'copy', f'{tmp}/bg.mp4')
    # cuadros 3D (cada 2) → 12 cps "stop motion", escalados a 1080x1920, magenta vaciado
    fs = sorted(x for x in os.listdir(f'{tmp}/fr') if x.endswith('.png'))
    open(f'{tmp}/fr.txt', 'w').write(''.join(f"file '{tmp}/fr/{x}'\nduration {STEP / FPS_B:.5f}\n" for x in fs))
    ANT = f'{C.FONTS}/Anton-Regular.ttf'; BK = f'{C.FONTS}/Montserrat-Black.ttf'; XB = f'{C.FONTS}/Montserrat-ExtraBold.ttf'
    cta = (f"drawbox=x=0:y=1020:w=1080:h=560:color=0x14183a@0.72:t=fill:enable='gte(t,{D + .3:.2f})',"
           f"drawtext=fontfile={ANT}:text='{nombre.upper()}':fontsize=140:fontcolor=white:x=(w-tw)/2:y=1060:enable='gte(t,{D + .35:.2f})',"
           f"drawtext=fontfile={BK}:text='Encontralo en':fontsize=62:fontcolor=white:x=(w-tw)/2:y=1240:enable='gte(t,{D + .55:.2f})',"
           f"drawbox=x=170:y=1330:w=740:h=120:color=0xFFE600@1:t=fill:enable='gte(t,{D + .75:.2f})',"
           f"drawtext=fontfile={BK}:text='Mercado Libre':fontsize=78:fontcolor=0x1b1b1b:x=(w-tw)/2:y=1349:enable='gte(t,{D + .75:.2f})',"
           f"drawtext=fontfile={XB}:text='(Marea) o en la web':fontsize=58:fontcolor=white:x=(w-tw)/2:y=1480:enable='gte(t,{D + .95:.2f})'")
    fc = (f'[1:v]scale={C.W}:{C.H}:flags=neighbor,fps={C.FPS},colorkey=0xFF00FF:0.22:0.05,format=yuva420p[fg];'
          f'[0:v][fg]overlay=0:0:shortest=1,{cta},format=yuv420p[v]')
    C.sh('ffmpeg', '-v', 'error', '-y', '-i', f'{tmp}/bg.mp4', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/fr.txt', '-filter_complex', fc,
         '-map', '[v]', '-t', f'{TOT:.3f}', '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', f'{tmp}/mudo.mp4')
    C.cerrar(f'{tmp}/mudo.mp4', wav, words, out, sub_y=1500, sub_size=62, sin_subs_desde=D, tmp=tmp)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('out'); ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--res', default='432x768'); ap.add_argument('--samples', type=int, default=8)
    a = ap.parse_args(); render(a.spec, a.out, a.seed, tuple(int(x) for x in a.res.split('x')), a.samples); print('ok', a.out)
