"""Renderiza un guion con la plantilla de su ficha (laboratorio de formatos).

uso: python formatos/render.py <spec_dir> <out.mp4> [--ficha ID] [--red ig|tiktok|youtube] [--seed N]
La ficha sale de --ficha, o de spec['ficha'], o de la primera ficha activa de spec['familia'].
Deja <out>.reglas.json con la medición de las reglas fijas; si falla una regla dura, sale con error (y publish usa el motor).
"""
import os, sys, json, glob, argparse, hashlib, importlib
AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(AQUI)
sys.path.insert(0, AQUI); sys.path.insert(0, f'{AQUI}/plantillas')


def fichas():
    out = {}
    for p in sorted(glob.glob(f'{AQUI}/fichas/*.json')):
        try: f = json.load(open(p)); out[f['id']] = f
        except Exception as e: print('ficha rota', p, e, file=sys.stderr)
    return out


def familias():
    return json.load(open(f'{AQUI}/familias.json'))['familias']


def ficha_de(spec, fid=None):
    F = fichas()
    fid = fid or spec.get('ficha')
    if fid in F: return F[fid]
    fam = spec.get('familia')
    cands = [f for f in F.values() if f['familia'] == fam and f.get('estado') != 'apagada']
    if not cands: raise SystemExit(f'no hay ficha para {fid or fam}')
    return cands[0]


def render(spec_dir, out, fid=None, red='ig', seed=None):
    spec = json.load(open(f'{spec_dir}/spec.json'))
    import cruces
    if spec.get('visual') and spec['visual'] != 'motor':          # cruce: guion de una ficha, visual de otra
        cruces.adaptar(spec, spec['visual']); json.dump(spec, open(f'{spec_dir}/spec.json', 'w'), ensure_ascii=False, indent=1)
    fx, cruzado = cruces.ficha_render(spec)
    f = fx if cruzado else ficha_de(spec, fid if fid != spec.get('visual') else None)
    seed = seed if seed is not None else int(hashlib.md5(os.path.basename(spec_dir.rstrip('/')).encode()).hexdigest()[:6], 16) % 1000
    if f.get('parametros') and os.path.exists(f'{ROOT}/{f["parametros"]}'):      # ficha nacida de una referencia
        import base; base.AJUSTE.clear(); base.AJUSTE.update(json.load(open(f'{ROOT}/{f["parametros"]}')))
    mod = importlib.import_module(f.get('plantilla_base') or f['plantilla'])
    rep = mod.render(spec_dir, f, out, seed=seed, red=red)
    print(json.dumps({'ficha': f['id'], 'familia': f['familia'], 'guion_de': f.get('guion_de'), **(rep or {})}, ensure_ascii=False))
    return rep


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('out'); ap.add_argument('--ficha')
    ap.add_argument('--red', default='ig'); ap.add_argument('--seed', type=int); a = ap.parse_args()
    rep = render(a.spec, a.out, a.ficha, a.red, a.seed)
    if rep and rep.get('fallas'): print('REGLAS:', rep['fallas'], file=sys.stderr); sys.exit(3)
