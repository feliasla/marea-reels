"""Puente entre el motor IA y la publicación de siempre.

encolar <tanda.json>     suma los reels de la tanda a state/queue/<fecha>.json (Instagram) y a library/ (Buffer: TikTok y Shorts)
traer(item, out)         baja el mp4 del artifact del workflow que lo generó (los videos no se guardan en git)
"""
import os, sys, glob, shutil, subprocess, tempfile
from motor_ia.comun import J, ROOT, guardar, registrar


def encolar(tanda):
    T = J(os.path.abspath(tanda)); fecha = T['fecha']; q = f'state/queue/{fecha}.json'; Q = J(q) or {'date': fecha, 'motor': 'ia', 'alerts': [], 'items': []}
    hs = J('config/volumen.json')['horarios']; F = J('state/reels_ia.json', []) or []; ya = {x['id'] for x in Q['items']}; usados = {x['time'] for x in Q['items']}
    for f in T['reels']:
        if f['id'] in ya: continue
        h = next((x for x in hs if x not in usados), None)
        if not h: registrar('sin_horario', id=f['id']); continue
        usados.add(h); f = {**f, 'run_id': T['run_id']}; F.append(f)
        Q['items'].append({'time': h, 'id': f['id'], 'kind': 'new', 'motor': 'ia', 'run_id': T['run_id'], **{k: f[k] for k in ('serie', 'estilo', 'voz', 'tipo_hook', 'producto')}, 'variant': {}, 'caption': f['caption'], 'status': 'pending'})
        guardar(f"library/{f['id']}/spec.json", {**f, 'title': f['titulo'], 'post': [f['caption']], 'post_tiktok': f['caption'], 'post_youtube': f"{f['caption']} #shorts", 'yt_title': f['titulo'], 'rol': 'alcance' if f['serie'] == 'A' else 'conversion'})
    Q['items'].sort(key=lambda x: x['time']); guardar(q, Q); guardar('state/reels_ia.json', F[-400:]); print('en cola:', [(x['time'], x['id']) for x in Q['items']])


def traer(it, out):
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(['gh', 'run', 'download', str(it['run_id']), '-n', 'reels-ia', '-D', d], capture_output=True, text=True, cwd=ROOT)
        v = glob.glob(f"{d}/**/{it['id']}/reel.mp4", recursive=True)
        if not v: print('no se pudo bajar', it['id'], r.stderr.strip()[:200]); return False
        os.makedirs(os.path.dirname(out), exist_ok=True); shutil.copy(v[0], out); return True


if __name__ == '__main__': encolar(sys.argv[2])
