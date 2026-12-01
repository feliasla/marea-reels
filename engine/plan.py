"""Daily plan: voices for new specs (ElevenLabs) + queue of ~30 reels (new + remixes) with times (ART).

Run once a day (~05:00 ART). Writes state/queue/<date>.json
"""
import os, sys, json, glob, random, shutil, subprocess, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
ART = dt.timezone(dt.timedelta(hours=-3))

SLOTS = [f'{h:02d}:{m:02d}' for h in range(8, 23) for m in (0, 30)]           # 30 slots 08:00–22:30
NEW_SLOTS = ['09:00', '11:00', '13:00', '16:00', '19:00', '21:00']
TOTAL = int(os.environ.get('REELS_PER_DAY', 30))
CAP_PER_SOURCE = int(os.environ.get('REMIX_CAP', 2))
COOLDOWN_DAYS = int(os.environ.get('REMIX_COOLDOWN_DAYS', 2))   # días mínimos entre que un video se publica y su primer reciclado
MAX_DUR = 31.0

HOOKS = [('Mirá hasta el final', '👀'), ('Guardalo para el verano', '📌'), ('Mandáselo a alguien', '📲'),
         ('Esperá el final', '⏳'), ('Para mamás y papás', '☀️'), (None, None), (None, None)]
OPENERS = ['', '👀 ', '☀️ ', '💦 ', '📌 ', '🔥 ']

def today(): return dt.datetime.now(ART).date().isoformat()

def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d

def voice_len(d):
    w = J(os.path.join(d, 'words.json'), [])
    return w[-1][2] if w else 0

def ingest_new(date):
    """specs/<date>/<id>/spec.json (or specs/<date>/<id>.json) -> library/<id>/ with voice"""
    new, alerts = [], []
    files = sorted(glob.glob(f'{ROOT}/specs/{date}/*.json')) + sorted(glob.glob(f'{ROOT}/specs/{date}/*/spec.json'))
    for f in files:
        spec = J(f)
        if not spec: continue
        sid = spec.get('id') or os.path.splitext(os.path.basename(f))[0]
        d = f'{ROOT}/library/{sid}'; os.makedirs(d, exist_ok=True)
        spec['id'] = sid; json.dump(spec, open(f'{d}/spec.json', 'w'), ensure_ascii=False, indent=1)
        src = os.path.dirname(f)
        for nm in ('voice.mp3', 'words.json'):
            if os.path.exists(f'{src}/{nm}') and src != f'{ROOT}/specs/{date}': shutil.copy(f'{src}/{nm}', f'{d}/{nm}')
        if not os.path.exists(f'{d}/voice.mp3'):
            r = subprocess.run([sys.executable, f'{ROOT}/engine/tts.py', d], capture_output=True, text=True)
            print(r.stdout, r.stderr[-800:])
            if r.returncode != 0:
                alerts.append(f'{sid}: {(r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else "error tts"}')
                shutil.rmtree(d, ignore_errors=True); continue
        new.append(sid)
    return new, alerts

def score(sid, metrics, usage):
    m = metrics.get(sid, {}); v = m.get('avg_views')
    base = (v if v is not None else 400) / 400.0            # unmeasured = neutral
    return base / (1 + .15 * usage.get(sid, 0))

def variant(rnd, d):
    h, ic = rnd.choice(HOOKS)
    vl = voice_len(d); sp = rnd.choice([1.0, 1.04, 1.08])
    if vl / sp > MAX_DUR: sp = round(min(1.15, vl / MAX_DUR + .01), 2)
    v = {'remix_style': rnd.choice(['animado', 'real', 'mixto']), 'remix_seed': rnd.randrange(10**6), 'palette': rnd.choice(['navy', 'teal', 'plum', 'night', 'navy']), 'cap_color': rnd.choice(['green', 'yellow', [0, 200, 255]]),
         'speed': sp, 'music_gain': rnd.choice([.1, .14, .18]), 'cap_y': rnd.choice([1540, 1560, 1590])}
    if h: v['hook_tag'] = h; v['hook_icon'] = ic
    return v

def main():
    date = sys.argv[1] if len(sys.argv) > 1 else today()
    qpath = f'{ROOT}/state/queue/{date}.json'
    if os.path.exists(qpath) and '--add' in sys.argv:
        # suma guiones nuevos que llegaron tarde: reemplaza reciclados pendientes en los horarios de nuevos que quedan
        Q = J(qpath); have = {x['id'] for x in Q['items']}
        new, alerts = ingest_new(date); new = [s for s in new if s not in have]
        now = dt.datetime.now(ART).strftime('%H:%M')
        slots = [s for s in NEW_SLOTS if s > now] + [x['time'] for x in Q['items'] if x['status'] == 'pending' and x['kind'] == 'remix' and x['time'] > now and x['time'] not in NEW_SLOTS]
        for sid, slot in zip(new, slots):
            spec = J(f'{ROOT}/library/{sid}/spec.json'); d = f'{ROOT}/library/{sid}'; sp = 1.0
            if voice_len(d) > MAX_DUR: sp = round(min(1.15, voice_len(d) / MAX_DUR + .01), 2)
            Q['items'] = [x for x in Q['items'] if not (x['time'] == slot and x['status'] == 'pending')]
            Q['items'].append({'time': slot, 'id': sid, 'kind': 'new', 'variant': {'speed': sp} if sp != 1.0 else {}, 'caption': (spec.get('post') or [spec.get('title', '')])[0], 'status': 'pending'})
        Q['items'].sort(key=lambda x: x['time']); Q['alerts'] = Q.get('alerts', []) + alerts
        json.dump(Q, open(qpath, 'w'), ensure_ascii=False, indent=1); print('agregados', new, alerts); return
    if os.path.exists(qpath) and '--force' not in sys.argv:
        print('ya hay plan para', date); return
    new, alerts = ingest_new(date)
    metrics = J(f'{ROOT}/state/metrics.json', {}); usage = J(f'{ROOT}/state/usage.json', {})
    lib = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(f'{ROOT}/library/*/spec.json') if os.path.exists(os.path.join(os.path.dirname(p), 'voice.mp3')))
    last = J(f'{ROOT}/state/last_posted.json', {})
    cutoff = (dt.date.fromisoformat(date) - dt.timedelta(days=COOLDOWN_DAYS)).isoformat()
    olds = [s for s in lib if s not in new and last.get(s, '0000') <= cutoff]
    print('en espera (publicados hace menos de', COOLDOWN_DAYS, 'días):', [s for s in lib if s not in new and s not in olds])
    rnd = random.Random(date)
    q = []
    for sid, slot in zip(new, NEW_SLOTS):
        d = f'{ROOT}/library/{sid}'; sp = 1.0
        if voice_len(d) > MAX_DUR: sp = round(min(1.15, voice_len(d) / MAX_DUR + .01), 2)
        spec = J(f'{d}/spec.json')
        q.append({'time': slot, 'id': sid, 'kind': 'new', 'variant': {'speed': sp} if sp != 1.0 else {}, 'caption': (spec.get('post') or [spec.get('title', '')])[0], 'status': 'pending'})
    n_remix = max(0, min(TOTAL - len(q), CAP_PER_SOURCE * len(olds)))
    pool = []
    ranked = sorted(olds, key=lambda s: -score(s, metrics, usage))
    for k in range(CAP_PER_SOURCE):
        for s in ranked: pool.append(s)
    pool = pool[:n_remix]
    free = [s for s in SLOTS if s not in {x['time'] for x in q}]
    # spread remixes evenly over free slots, avoid same source in adjacent slots
    step = len(free) / max(1, len(pool)); chosen = [free[int(i * step)] for i in range(len(pool))]
    rnd.shuffle(pool)
    for i in range(1, len(pool)):
        if pool[i] == pool[i - 1]:
            j = next((j for j in range(i + 1, len(pool)) if pool[j] != pool[i]), None)
            if j: pool[i], pool[j] = pool[j], pool[i]
    for sid, slot in zip(pool, chosen):
        d = f'{ROOT}/library/{sid}'; spec = J(f'{d}/spec.json')
        cap = rnd.choice(OPENERS) + (spec.get('post') or [spec.get('title', '')])[rnd.randrange(len(spec.get('post') or ['']))]
        q.append({'time': slot, 'id': sid, 'kind': 'remix', 'variant': variant(rnd, d), 'caption': cap, 'status': 'pending'})
    q.sort(key=lambda x: x['time'])
    os.makedirs(os.path.dirname(qpath), exist_ok=True)
    json.dump({'date': date, 'alerts': alerts, 'items': q}, open(qpath, 'w'), ensure_ascii=False, indent=1)
    print(f'{date}: {len(new)} nuevos, {len(q) - len(new)} reciclados, alertas: {alerts}')

if __name__ == '__main__':
    main()
