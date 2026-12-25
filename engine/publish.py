"""Publish the next due reel of today's queue. Run every 30 min (cron at slot times).

`python engine/publish.py check`  -> prints due=1/0 (no heavy deps), for the workflow to decide
`python engine/publish.py run`    -> render + publish one item (DRY_RUN=1: render only)
"""
import os, sys, json, subprocess, datetime as dt
os.environ.setdefault('MAREA_RED', 'ig')            # destino para config/musica.json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
ART = dt.timezone(dt.timedelta(hours=-3))
LATE_SKIP_MIN = 75   # if a slot is more than this late, skip it (keeps spacing)

sys.path.insert(0, ROOT)


def motor():
    """'ia' o 'viejo' (config/motor.json)."""
    try: return json.load(open(f'{ROOT}/config/motor.json')).get('motor', 'viejo')
    except Exception: return 'viejo'


def publica():
    """El motor IA no publica nada hasta que la variable de Actions PUBLISH valga true."""
    return motor() != 'ia' or os.environ.get('PUBLISH', '').lower() == 'true'


def now(): return dt.datetime.now(ART)

def load():
    d = now().date().isoformat(); p = f'{ROOT}/state/queue/{d}.json'
    return p, (json.load(open(p)) if os.path.exists(p) else None)

def due_item(Q):
    t = now(); hm = t.strftime('%H:%M')
    ia = motor() == 'ia'                               # con el motor IA, lo que quedó en cola del viejo no sale
    pend = [x for x in Q['items'] if x['status'] in ('pending', 'retry') and x['time'] <= hm and (x.get('motor') == 'ia') == ia]
    for x in pend[:-1]:
        late = (t - t.replace(hour=int(x['time'][:2]), minute=int(x['time'][3:]), second=0)).total_seconds() / 60
        if late > LATE_SKIP_MIN: x['status'] = 'skipped'
    pend = [x for x in pend if x['status'] in ('pending', 'retry')]
    return pend[0] if pend else None

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'run'
    p, Q = load()
    if not Q or not publica():
        print('due=0'); return
    it = due_item(Q)
    if mode == 'check':
        json.dump(Q, open(p, 'w'), ensure_ascii=False, indent=1)
        her = (it or {}).get('herramienta') or 'motor'
        lab = (it or {}).get('visual') or (it or {}).get('ficha', 'motor')
        if lab and lab != 'motor':
            sys.path.insert(0, f'{ROOT}/formatos'); import rotacion; her = rotacion.instalar(lab)
        print(f'due={1 if it else 0}'); print(f"herramienta={her}"); return
    if not it:
        print('nada para publicar'); json.dump(Q, open(p, 'w'), ensure_ascii=False, indent=1); return
    d = f'{ROOT}/library/{it["id"]}'; os.makedirs(f'{ROOT}/out', exist_ok=True)
    out = f'{ROOT}/out/{it["id"]}_{it["time"].replace(":", "")}.mp4'
    spec_path = f'{d}/spec.json'; V = it.get('variant', {})
    if it.get('kind') == 'remix' and V.get('remix_style'):
        spec_path = f'{d}/_remix_{it["time"].replace(":", "")}.json'
        subprocess.run([sys.executable, f'{ROOT}/engine/remix.py', f'{d}/spec.json', spec_path, '--style', V['remix_style'], '--seed', str(V.get('remix_seed', 1))], check=True, cwd=ROOT)
    her = it.get('herramienta') or 'motor'; r = None
    if it.get('motor') == 'ia':                          # ya viene armado: se baja del workflow que lo generó
        from motor_ia.cola import traer
        r = subprocess.CompletedProcess([], 0 if traer(it, out) else 1)
    vis = it.get('visual') or (json.load(open(spec_path)).get('visual') if os.path.exists(spec_path) else None)
    lab_id = vis if vis and vis != 'motor' else (None if vis == 'motor' else (it.get('ficha') if it.get('ficha', 'motor') != 'motor' else None))
    if r is None and lab_id and it.get('kind') != 'remix':   # laboratorio de formatos: plantilla de la ficha (o del visual, si es un cruce)
        sys.path.insert(0, f'{ROOT}/formatos'); import rotacion
        if rotacion.render(d, out, lab_id, 'ig'): r = subprocess.CompletedProcess([], 0); her = 'motor'
        else: it['ficha_fallo'] = lab_id; it['visual'] = 'motor'; it['herramienta'] = 'motor'; her = 'motor'; print('falló la ficha → motor de siempre')
    if r is None and her != 'motor' and it.get('kind') != 'remix':
        r = subprocess.run([sys.executable, f'{ROOT}/herramientas/render.py', d, out, '--herramienta', her], cwd=ROOT)
        if r.returncode != 0: it['herramienta_fallo'] = her; it['herramienta'] = 'motor'; r = None; print('falló', her, '→ motor de siempre')
    if r is None:
        r = subprocess.run([sys.executable, f'{ROOT}/engine/render.py', spec_path, out, '--variant', json.dumps(V)], cwd=ROOT) if r is None else r
    if spec_path.endswith('.json') and '/_remix_' in spec_path and os.path.exists(spec_path): os.remove(spec_path)
    if r.returncode != 0:
        it['status'] = 'error'; it['error'] = 'render'
    elif os.environ.get('DRY_RUN') == '1' or not os.environ.get('IG_TOKEN'):
        it['status'] = 'rendered'; print('DRY RUN:', out)
        if os.environ.get('IG_TOKEN'):
            from ig import ig_user_id, quota
            try:
                tok = os.environ['IG_TOKEN']; print('TOKEN OK · cuenta IG', ig_user_id(tok), '· cupo', quota(token=tok))
            except Exception as e:
                print('TOKEN ERROR', e)
    else:
        from ig import publish_reel
        try:
            it['media_id'] = publish_reel(out, it['caption'][:2150], extra={'is_ai_generated': 'true'} if it.get('motor') == 'ia' else None); it['status'] = 'posted'
            it['posted_at'] = now().isoformat(timespec='minutes')
            up = f'{ROOT}/state/usage.json'; u = json.load(open(up)) if os.path.exists(up) else {}
            u[it['id']] = u.get(it['id'], 0) + 1; json.dump(u, open(up, 'w'), indent=1)
            lp = f'{ROOT}/state/last_posted.json'; L = json.load(open(lp)) if os.path.exists(lp) else {}
            L[it['id']] = now().date().isoformat(); json.dump(L, open(lp, 'w'), indent=1)
        except Exception as e:
            it['status'] = 'error' if it['status'] == 'retry' else 'retry'; it['error'] = str(e)[:400]; print('ERROR', e)
    json.dump(Q, open(p, 'w'), ensure_ascii=False, indent=1)
    print(it['id'], it['status'])

if __name__ == '__main__':
    main()
