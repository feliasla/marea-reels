"""Despacha un video a la herramienta que le tocó en la rotación.

uso: python herramientas/render.py <spec_dir> <out.mp4> --herramienta hyperframes|animate-recorte|animate-pixel|ffmpeg|blender [--seed N]
Todas respetan las reglas de comun.py (tomas reales, subtítulos blanco/verde en caja negra sutil, CTA fijo).
"""
import os, sys, json, argparse, hashlib
AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
CFG = f'{ROOT}/config/herramientas.json'


def activas():
    try: c = json.load(open(CFG))
    except Exception: return ['motor']
    if not c.get('activo', True): return ['motor']
    return [k for k, v in c['herramientas'].items() if v.get('activo', True)] or ['motor']


def render(spec_dir, out, herramienta, seed=None):
    seed = seed if seed is not None else int(hashlib.md5(os.path.basename(spec_dir.rstrip('/')).encode()).hexdigest()[:6], 16) % 1000
    if herramienta == 'hyperframes':
        import subprocess; subprocess.run([sys.executable, f'{AQUI}/hyperframes/render.py', spec_dir, out, '--seed', str(seed)], check=True)
    elif herramienta in ('animate-recorte', 'animate-pixel'):
        from animate import render as A; A.render(spec_dir, out, herramienta.split('-')[1], seed)
    elif herramienta == 'ffmpeg':
        from ffmpeg import render as Fm; Fm.render(spec_dir, out, seed)
    elif herramienta == 'blender':
        from blender import render as Bl; Bl.render(spec_dir, out, seed)
    else:
        raise SystemExit(f'herramienta desconocida: {herramienta}')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('out'); ap.add_argument('--herramienta', required=True)
    ap.add_argument('--seed', type=int); a = ap.parse_args()
    render(a.spec, a.out, a.herramienta, a.seed); print('ok', a.out)
