"""Plan del día (~05:00 ART): pasa los guiones con voz a la biblioteca y arma la cola de Instagram con horarios.

Todo lo que sale es NUEVO (guiones del día, voces de Chatterbox generadas de madrugada por el workflow `voces`).
Lo único que se repite son los ganadores (buen indicio de vistas), y con otra voz: los prepara `voices.py prep`.
Ya no hay reciclados de relleno. El tope diario lo decide engine/ramp.py (sube de a escalones).

Escribe state/queue/<fecha>.json
"""
import os, sys, json, glob, shutil, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
ART = dt.timezone(dt.timedelta(hours=-3))
GRID = [f'{h:02d}:{m:02d}' for h in range(7, 24) for m in (0, 20, 40)]        # 51 horarios, 07:00–23:40
PRIME = ['12:00', '13:00', '19:00', '20:00', '21:00', '22:00']             # los mejores horarios van a los ganadores
MAX_DUR = 31.0


def today(): return dt.datetime.now(ART).date().isoformat()


def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def voice_len(d):
    w = J(os.path.join(d, 'words.json'), [])
    return w[-1][2] if w else 0


def speed_for(d):
    vl = voice_len(d)
    return round(min(1.18, vl / MAX_DUR + .01), 2) if vl > MAX_DUR else 1.0


def ingest_new(date):
    """specs/<date>/<id>/ (con voice.mp3 + words.json del workflow `voces`) -> library/<id>/. Sin escenas: las arma compose.py."""
    import compose, estilos, mix
    new, alerts = [], []
    files = sorted(glob.glob(f'{ROOT}/specs/{date}/*/spec.json'))
    on = estilos.encendido()
    est = mix.asignar('estilo', len(files), date) if on else ['clasico'] * len(files)
    aps = mix.asignar('apertura', len(files), date + 'a') if on else [None] * len(files)
    rts = mix.asignar('ritmo', len(files), date + 'r') if on else [None] * len(files)
    hers = mix.asignar('herramienta', len(files), date + 'h')        # rotación pareja de herramientas (config/herramientas.json)
    for k, f in enumerate(files):
        src = os.path.dirname(f); spec = J(f)
        if not spec: continue
        sid = spec.get('id') or os.path.basename(src)
        if not (os.path.exists(f'{src}/voice.mp3') and os.path.exists(f'{src}/words.json')):
            alerts.append(f'{sid}: sin voz (no corrió o falló el workflow voces)'); continue
        d = f'{ROOT}/library/{sid}'; os.makedirs(d, exist_ok=True)
        for nm in ('voice.mp3', 'words.json'): shutil.copy(f'{src}/{nm}', f'{d}/{nm}')
        spec['id'] = sid
        if not spec.get('estilo'): spec['estilo'] = est[k]
        if on: spec.setdefault('apertura', aps[k]); spec.setdefault('ritmo', rts[k])
        if spec.get('ficha') and spec['ficha'] != 'motor':           # guion escrito para una ficha del laboratorio
            sys.path.insert(0, os.path.join(ROOT, 'formatos')); import rotacion
            fi = rotacion.fichas().get(spec['ficha'])
            if fi and fi['id'] in rotacion.opciones('ficha'):
                spec['familia'] = fi['familia']; spec['herramienta'] = fi.get('herramienta') or 'ffmpeg'; spec.pop('estilo', None)
                if fi.get('estilo'): spec['estilo_lab'] = fi['estilo']      # ej. curiosidad-2D: así entra al ranking de los viernes
            else:
                alerts.append(f"{sid}: ficha {spec['ficha']} apagada o inexistente → motor"); spec['ficha'] = 'motor'
        spec.setdefault('ficha', 'motor'); spec.setdefault('familia', 'motor')
        if spec.get('visual'):                                        # cruce: guion de un formato con el visual de otro (formatos/cruces.py)
            sys.path.insert(0, os.path.join(ROOT, 'formatos')); import cruces
            if spec['visual'] != 'motor' and spec['visual'] not in cruces.visuales():
                alerts.append(f"{sid}: visual {spec['visual']} apagado → su visual de siempre"); spec.pop('visual')
            else:
                if spec['visual'] != 'motor':
                    cruces.adaptar(spec, spec['visual']); fv = rotacion_ficha(spec['visual'])
                    spec['herramienta'] = fv.get('herramienta') or 'ffmpeg'
                    if fv.get('estilo'): spec['estilo_lab'] = fv['estilo']
                    else: spec.pop('estilo_lab', None)
                else: spec.pop('estilo_lab', None); spec['herramienta'] = hers[k]
        spec.setdefault('herramienta', hers[k])
        if spec.get('scenes') and estilos.get(spec['estilo']):     # guion con escenas a mano: igual se le aplica el estilo
            import random as _r
            cl_ = compose.assets_for(spec, _r.Random(sid))[3]
            spec['scenes'] = estilos.skin(spec, spec['scenes'], _r.Random(sid + spec['estilo']), cl_)
            import puesta; spec['scenes'] = puesta.arrange(spec, spec['scenes'], _r.Random(sid + 'puesta'), cl_)
        if not spec.get('scenes') and (spec['ficha'] == 'motor' or spec.get('visual') == 'motor'):   # también es el plan B si el visual falla
            try: spec['scenes'] = compose.build(spec, J(f'{d}/words.json'))
            except Exception as e:
                alerts.append(f'{sid}: no se pudo armar ({str(e)[:120]})'); shutil.rmtree(d, ignore_errors=True); continue
        json.dump(spec, open(f'{d}/spec.json', 'w'), ensure_ascii=False, indent=1)
        new.append(sid)
    return new, alerts


def spread(n, grid):
    if n <= 0: return []
    if n >= len(grid): return grid[:]
    step = len(grid) / n
    return [grid[int(i * step + step / 2)] for i in range(n)]


def rotacion_ficha(fid):
    sys.path.insert(0, os.path.join(ROOT, 'formatos')); import rotacion
    return rotacion.fichas().get(fid) or {}


def item(sid, slot):
    d = f'{ROOT}/library/{sid}'; spec = J(f'{d}/spec.json', {}); sp = speed_for(d)
    return {'time': slot, 'id': sid, 'kind': 'repeat' if spec.get('repite_de') else 'new', 'voz': spec.get('voz'),
            'estilo': spec.get('estilo'), 'formato': spec.get('formato'), 'producto': spec.get('producto'),
            'apertura': spec.get('apertura'), 'ritmo': spec.get('ritmo'), 'herramienta': spec.get('herramienta') or 'motor',
            'familia': spec.get('familia') or 'motor', 'ficha': spec.get('ficha') or 'motor', 'visual': spec.get('visual'),
            'variant': {'speed': sp} if sp != 1.0 else {}, 'caption': (spec.get('post') or [spec.get('title', '')])[0], 'status': 'pending'}


def order(ids):
    """Intercala para que dos seguidos no tengan la misma voz ni el mismo formato."""
    specs = {s: J(f'{ROOT}/library/{s}/spec.json', {}) for s in ids}
    left = list(ids); out = []
    while left:
        prev = specs[out[-1]] if out else {}
        k = next((i for i, s in enumerate(left) if specs[s].get('voz') != prev.get('voz') and specs[s].get('formato') != prev.get('formato') and specs[s].get('estilo') != prev.get('estilo') and specs[s].get('familia', 'motor') != prev.get('familia', '-') and specs[s].get('herramienta') != prev.get('herramienta')), None)
        if k is None: k = next((i for i, s in enumerate(left) if specs[s].get('voz') != prev.get('voz') and specs[s].get('herramienta') != prev.get('herramienta')), None)
        if k is None: k = next((i for i, s in enumerate(left) if specs[s].get('voz') != prev.get('voz') and specs[s].get('formato') != prev.get('formato')), None)
        if k is None: k = next((i for i, s in enumerate(left) if specs[s].get('voz') != prev.get('voz')), 0)
        out.append(left.pop(k))
    return out


def main():
    if (J(f'{ROOT}/config/motor.json', {}) or {}).get('motor') == 'ia' and '--viejo' not in sys.argv:
        print('motor viejo apagado (config/motor.json): el plan del día lo arma motor-ia'); return
    import ramp
    date = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else today()
    qpath = f'{ROOT}/state/queue/{date}.json'
    if os.path.exists(qpath) and '--add' in sys.argv:
        Q = J(qpath); have = {x['id'] for x in Q['items']}
        new, alerts = ingest_new(date); new = [s for s in new if s not in have]
        now = dt.datetime.now(ART).strftime('%H:%M'); used = {x['time'] for x in Q['items']}
        free = [s for s in GRID if s > now and s not in used]
        room = max(0, ramp.cap('ig', date) - len(Q['items']))
        for sid, slot in zip(order(new)[:room], spread(min(room, len(new)), free)):
            Q['items'].append(item(sid, slot))
        Q['items'].sort(key=lambda x: x['time']); Q['alerts'] = Q.get('alerts', []) + alerts
        json.dump(Q, open(qpath, 'w'), ensure_ascii=False, indent=1); print('agregados', new, alerts); return
    if os.path.exists(qpath) and '--force' not in sys.argv:
        print('ya hay plan para', date); return
    ramp.update(date)
    cap = ramp.cap('ig', date)
    new, alerts = ingest_new(date)
    fresh = [s for s in new if not J(f'{ROOT}/library/{s}/spec.json', {}).get('repite_de')]
    reps = [s for s in new if s not in fresh]
    fresh = order(fresh)[:cap]; reps = reps[:max(0, cap - len(fresh))]
    slots = spread(len(fresh) + len(reps), GRID)
    # ganadores a los horarios fuertes; el resto, en orden
    rep_slots = sorted(sorted(slots, key=lambda s: min(abs(int(s[:2]) * 60 + int(s[3:]) - int(p[:2]) * 60 - int(p[3:])) for p in PRIME))[:len(reps)])
    q = [item(s, t) for s, t in zip(reps, rep_slots)]
    q += [item(s, t) for s, t in zip(fresh, [x for x in slots if x not in rep_slots])]
    q.sort(key=lambda x: x['time'])
    if len(fresh) < cap: alerts.append(f'solo {len(fresh)} guiones nuevos con voz (tope {cap})')
    os.makedirs(os.path.dirname(qpath), exist_ok=True)
    json.dump({'date': date, 'cap': cap, 'alerts': alerts, 'items': q}, open(qpath, 'w'), ensure_ascii=False, indent=1)
    print(f'{date}: {len(fresh)} nuevos, {len(reps)} ganadores repetidos (tope {cap}), alertas: {alerts}')


if __name__ == '__main__':
    main()
