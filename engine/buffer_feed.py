"""Alimenta TikTok y YouTube Shorts por Buffer: completa la cola de cada canal hasta 10 posts programados.

Correr 3 veces por día (workflow buffer-tiktok-shorts). Cada corrida:
  1. lee cuántos posts programados tiene cada canal en Buffer
  2. busca los próximos horarios libres de cada plataforma (5 por día en diciembre, 2 desde enero)
  3. elige qué video va en cada horario: reparte por rol (alcance / confianza / conversión, 30/30/40 en diciembre),
     primero lo que nunca salió en ese canal, después reciclados de los que mejor rindieron
  4. renderiza una vez cada video (sirve para los dos canales), lo sube a Buffer y crea los posts
     con el texto de cada plataforma: Mercado Libre primero, la web como segunda opción

Env: BUFFER_API_KEY (obligatoria) · BUFFER_DRY_RUN=1 (solo muestra el plan) · BUFFER_QUEUE_MAX (10)
     BUFFER_PER_DAY (5 en diciembre, 2 desde enero) · BUFFER_MAX_RENDERS (8) · STOCK_OK (1: hay stock para conversión)
     BUFFER_SLOTS_TIKTOK / BUFFER_SLOTS_YOUTUBE ("10:00,12:30,...") · BUFFER_AI_LABEL (1: marca contenido generado con IA)
"""
import os, sys, json, glob, random, subprocess, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import buffer as B

ART = dt.timezone(dt.timedelta(hours=-3))
SB = f'{ROOT}/state/buffer'
LOG = f'{SB}/log.json'
QUEUE_MAX = int(os.environ.get('BUFFER_QUEUE_MAX', 10))
MAX_RENDERS = int(os.environ.get('BUFFER_MAX_RENDERS', 8))
LEAD_MIN = 40                      # no programar nada a menos de 40 min
GAP_MIN = 45                       # un horario está ocupado si hay un post del canal a menos de 45 min
FRESH_DAYS = 14                    # el mismo video (sin variar) no vuelve al mismo canal antes de 14 días
REMIX_DAYS = 4                     # un reciclado (otro gancho/color/ritmo) puede salir 4 días después
# en orden de prioridad: a medida que sube el tope diario (ramp.py) se van usando los siguientes
SLOTS = {'tiktok': os.environ.get('BUFFER_SLOTS_TIKTOK', '10:00,12:30,15:00,18:30,21:00,19:30,13:30,22:00,11:00,17:00,20:15,09:00,16:00,23:00,14:15,08:00').split(','),
         'youtube': os.environ.get('BUFFER_SLOTS_YOUTUBE', '12:30,17:30,20:30,10:00,22:00,15:00').split(',')}
DEC_MIX = {'alcance': .30, 'confianza': .30, 'conversion': .40}
NORMAL_MIX = {'alcance': .50, 'confianza': .30, 'conversion': .20}
TAGS = {'tiktok': '#pileta #piletainflable #verano #mercadolibre #regalo #parati',
        'youtube': '#shorts #pileta #piletainflable #verano #mercadolibre'}
ML_LINE = '🛒 Encontralo en Mercado Libre (MAREA) o en la web: link en el perfil.'


def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def now(): return dt.datetime.now(ART)


SERVICE = {'tiktok': 'tiktok', 'youtube': 'youtube'}
_CUR = {'s': 'tiktok'}


def per_day(day):
    v = os.environ.get('BUFFER_PER_DAY')
    if v: return int(v)
    import ramp
    return ramp.cap(_CUR['s'], day)       # sube de a escalones (engine/ramp.py)


def mix_for(day):
    return DEC_MIX if day <= dt.date(2026, 12, 31) else NORMAL_MIX


# ---------- biblioteca ----------

def motor_ia(): return (J(f'{ROOT}/config/motor.json', {}) or {}).get('motor') == 'ia'


def library():
    if motor_ia():                                   # motor IA: solo sus reels de los últimos 12 días (el mp4 vive en el artifact del workflow)
        desde = (now().date() - dt.timedelta(days=12)).isoformat(); L = [J(p, {}) for p in glob.glob(f'{ROOT}/library/ia-*/spec.json')]
        return {s['id']: {**s, '_rol': s.get('rol', 'alcance')} for s in L if s.get('run_id') and s.get('fecha', '') >= desde}
    roles = J(f'{ROOT}/content/roles.json', {})
    out = {}
    for p in glob.glob(f'{ROOT}/library/*/spec.json'):
        d = os.path.dirname(p)
        if not (os.path.exists(f'{d}/voice.mp3') and os.path.exists(f'{d}/words.json')): continue
        s = J(p, {}); sid = s.get('id') or os.path.basename(d)
        s['_rol'] = s.get('rol') or roles.get(sid) or 'alcance'
        out[sid] = s
    return out


def valid_on(spec, day):
    if spec.get('valid_from') and day.isoformat() < spec['valid_from']: return False
    if spec.get('valid_until') and day.isoformat() > spec['valid_until']: return False
    if spec['_rol'] == 'conversion' and os.environ.get('STOCK_OK', '1') != '1': return False
    return True


def scores():
    """Vistas promedio por video: IG (state/metrics.json) + TikTok/Shorts (state/buffer/metrics.json). Sin medir = neutro."""
    ig = J(f'{ROOT}/state/metrics.json', {}) or {}
    bf = (J(f'{SB}/metrics.json', {}) or {}).get('por_video', {})
    out = {}
    for sid in set(ig) | set(bf):
        vals = [x for x in (ig.get(sid, {}).get('avg_views'), bf.get(sid, {}).get('avg_views')) if isinstance(x, (int, float))]
        if vals: out[sid] = sum(vals) / len(vals)
    return out


# ---------- texto por plataforma ----------

def base_text(spec):
    post = (spec.get('post') or [spec.get('title', '')])[0]
    keep = [l for l in post.split('\n') if l.strip() and 'Mercado Libre' not in l and 'link en el perfil' not in l and not l.strip().startswith('#')]
    return '\n'.join(keep).strip() or spec.get('title', '')


def caption(spec, service, remix):
    custom = spec.get(f'post_{service}')
    if custom: return custom
    if spec.get('cta') == 'compartir':                 # curiosidad-2d: el post pide compartir, sin la línea de Mercado Libre
        return ((spec.get('post') or [spec.get('title', '')])[0])[:2150]
    txt = base_text(spec)
    if remix and service == 'tiktok': txt = random.choice(['', '👀 ', '☀️ ', '💦 ']) + txt
    return f'{txt}\n\n{ML_LINE}\n{TAGS[service]}'[:2150]


def yt_title(spec):
    t = (spec.get('yt_title') or spec.get('title') or 'Marea').strip()
    t = t if len(t) <= 80 else t[:79] + '…'
    return f'{t} | Piletas Marea'


def metadata(spec, service):
    ai = os.environ.get('BUFFER_AI_LABEL', '1') == '1'
    if service == 'youtube':
        return {'youtube': {'title': yt_title(spec), 'categoryId': '22', 'privacy': 'public', 'type': 'short',
                            'madeForKids': False, 'notifySubscribers': True, 'isAiGenerated': ai}}
    return {'tiktok': {'isAiGenerated': ai}}


# ---------- horarios ----------

def parse_iso(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(ART)


def free_slots(service, taken, need, horizon_days=6, net_cap=None):
    """Próximos `need` horarios libres de la plataforma, respetando el tope diario (el nuestro y el de la red)."""
    _CUR['s'] = service
    t0 = now() + dt.timedelta(minutes=LEAD_MIN); out = []
    for k in range(horizon_days + 1):
        day = (t0 + dt.timedelta(days=k)).date()
        cap = min(per_day(day), net_cap or 99)
        same_day = sum(1 for x in taken if x.date() == day)
        for hm in SLOTS[service]:
            if len(out) >= need: return sorted(out)
            if same_day >= cap: break
            h, m = map(int, hm.split(':'))
            t = dt.datetime(day.year, day.month, day.day, h, m, tzinfo=ART)
            if t < t0: continue
            if any(abs((t - x).total_seconds()) < GAP_MIN * 60 for x in taken + out): continue
            out.append(t); same_day += 1
    return sorted(out)


# ---------- elección ----------

def pick(service, slots, lib, log, sc, extra_hist):
    """Elige (sid, remix) por horario: rol con más déficit, después lo nuevo en el canal, después el mejor puntaje."""
    hist = [x for x in log if x['service'] == service] + extra_hist
    vals = sorted(sc.values()); win = {s for s, v in sc.items() if len(vals) >= 5 and v >= max(400, 1.4 * vals[len(vals) // 2], vals[int(len(vals) * .8)])}
    week = [x for x in hist if x['due'][:10] >= (now().date() - dt.timedelta(days=7)).isoformat()]
    plan = []
    for t in slots:
        day = t.date(); mix = mix_for(day)
        counts = {r: sum(1 for x in week + plan if x['rol'] == r) for r in mix}
        tot = max(1, sum(counts.values()))
        order = sorted(mix, key=lambda r: -(mix[r] - counts[r] / tot))
        last = {}
        for x in hist + plan:
            d = x['due'][:10]
            if d > last.get(x['src'], ''): last[x['src']] = d
        choice = None
        for rol in order:
            cands = [s for s, sp in lib.items() if sp['_rol'] == rol and valid_on(sp, day)]
            fresh = [s for s in cands if s not in last or last[s] <= (day - dt.timedelta(days=FRESH_DAYS)).isoformat()]
            remix = [s for s in cands if s in last and s not in fresh and s in win and last[s] <= (day - dt.timedelta(days=REMIX_DAYS)).isoformat()]
            # lo nuevo primero (lo más reciente de la biblioteca antes), después reciclados por puntaje
            if fresh: choice = (sorted(fresh, key=lambda s: (s not in last, sc.get(s, 0), s))[-1], False)
            elif remix and not motor_ia(): choice = (max(remix, key=lambda s: (sc.get(s, 0), s)), True)
            if choice: break
        if not choice: continue
        sid, is_remix = choice
        plan.append({'service': service, 'src': sid, 'rol': lib[sid]['_rol'], 'remix': is_remix, 'due': t.isoformat(), 't': t})
    return plan


# ---------- render ----------

def render(sid, is_remix, seed):
    if motor_ia():
        sys.path.insert(0, ROOT); from motor_ia.cola import traer
        out = f'{ROOT}/out/bf_{sid}.mp4'
        if not traer(J(f'{ROOT}/library/{sid}/spec.json'), out): raise RuntimeError('no se pudo bajar el reel del artifact')
        return out, {}
    os.environ['MAREA_RED'] = 'buffer'          # TikTok/Shorts: config/musica.json
    from plan import speed_for
    d = f'{ROOT}/library/{sid}'; os.makedirs(f'{ROOT}/out', exist_ok=True)
    V = {}; sp = speed_for(d)
    if sp != 1.0: V['speed'] = sp
    out = f'{ROOT}/out/bf_{sid}_{seed}.mp4'; spec_path = f'{d}/spec.json'
    if V.get('remix_style'):
        spec_path = f'{d}/_remix_bf{seed}.json'
        subprocess.run([sys.executable, f'{ROOT}/engine/remix.py', f'{d}/spec.json', spec_path, '--style', V['remix_style'], '--seed', str(V['remix_seed'])], check=True, cwd=ROOT)
    spec = J(f'{d}/spec.json', {}) or {}
    try:
        if not is_remix and spec.get('ficha', 'motor') != 'motor':      # laboratorio: la plantilla de la ficha (Shorts hasta 60 s)
            sys.path.insert(0, f'{ROOT}/formatos'); import rotacion
            if rotacion.render(d, out, spec['ficha'], 'youtube'): V['ficha'] = spec['ficha']; return out, V
            V['ficha_fallo'] = spec['ficha']
        subprocess.run([sys.executable, f'{ROOT}/engine/render.py', spec_path, out, '--variant', json.dumps(V)], check=True, cwd=ROOT)
    finally:
        if '/_remix_' in spec_path and os.path.exists(spec_path): os.remove(spec_path)
    return out, V


def main():
    dry = os.environ.get('BUFFER_DRY_RUN') == '1'
    if motor_ia() and os.environ.get('PUBLISH', '').lower() != 'true' and not dry:
        print('motor IA en modo prueba (PUBLISH no es true): no se programa nada'); return
    os.makedirs(SB, exist_ok=True)
    log = J(LOG, [])
    ch = J(f'{SB}/channels.json')
    if not ch or not all(k in ch for k in ('org', 'tiktok', 'youtube')):
        ch = B.discover(); json.dump(ch, open(f'{SB}/channels.json', 'w'), ensure_ascii=False, indent=1)
    missing = [s for s in ('tiktok', 'youtube') if s not in ch]
    if missing: print('AVISO: no encontré en Buffer el canal de', missing)
    services = [s for s in ('tiktok', 'youtube') if s in ch and not ch[s].get('isQueuePaused')]
    ids = {ch[s]['id']: s for s in services}
    sched = B.posts(ch['org'], list(ids), ['scheduled', 'sending'], since=(now() - dt.timedelta(hours=2)).isoformat())
    lib = library(); sc = scores(); plan = []
    # tope diario de cada red según Buffer (YouTube: 3 por día; TikTok: 25)
    try: lim = B.daily_limits(list(ids), now().astimezone(dt.timezone.utc).isoformat().replace('+00:00', 'Z'))
    except Exception as e: lim = {}; print('no pude leer los límites diarios:', e)
    net_cap = {ids[c]: v.get('limit') for c, v in lim.items() if c in ids}
    for s in services:
        mine = [p for p in sched if ids.get(p['channelId']) == s]
        taken = [parse_iso(p['dueAt']) for p in mine if p.get('dueAt')]
        taken += [parse_iso(x['due']) for x in log if x['service'] == s and x['due'][:10] == now().date().isoformat()]
        need = max(0, QUEUE_MAX - len(mine))
        slots = free_slots(s, taken, need, net_cap=net_cap.get(s))
        p = pick(s, slots, lib, log, sc, [])
        print(f'{s}: {len(mine)} en cola, faltan {need}, tope diario {min(per_day(now().date()), net_cap.get(s) or 99)}, horarios libres {len(slots)}, elegidos {len(p)}')
        plan += p
    for x in plan: print('  ', x['service'], x['t'].strftime('%d/%m %H:%M'), x['rol'], x['src'], 'reciclado' if x['remix'] else 'nuevo en el canal')
    if dry or not plan:
        print('pedidos a Buffer:', B.CALLS); return
    # un render por (video, original/reciclado): el original se comparte entre TikTok y Shorts
    groups = {}
    for x in plan:
        key = (x['src'], x['remix'], x['t'].date().isoformat() if x['remix'] else '')
        if x['remix']: key = key + (x['service'],)
        groups.setdefault(key, []).append(x)
    done = 0; errors = []
    for key, items in sorted(groups.items(), key=lambda kv: min(i['t'] for i in kv[1])):
        if done >= MAX_RENDERS: print('tope de renders por corrida; el resto en la próxima'); break
        sid, is_remix = key[0], key[1]; seed = random.Random(f'{key}').randrange(10**6)
        try:
            path, V = render(sid, is_remix, seed); done += 1
            asset = B.upload_video(path, ch['org'])
        except Exception as e:
            errors.append(f'{sid}: {str(e)[:200]}'); print('ERROR render/subida', sid, e); continue
        spec = lib[sid]
        for x in items:
            try:
                post = B.create_post(ch[x['service']]['id'], caption(spec, x['service'], is_remix), x['t'].astimezone(dt.timezone.utc).isoformat().replace('+00:00', 'Z'),
                                     asset['id'], metadata(spec, x['service']))
                log.append({'service': x['service'], 'post_id': post['id'], 'src': sid, 'rol': x['rol'], 'remix': is_remix,
                            'ficha': V.get('ficha') or 'motor', 'familia': spec.get('familia') if V.get('ficha') else 'motor',
                            'voz': spec.get('voz'), 'producto': spec.get('producto'), 'herramienta': spec.get('herramienta') if V.get('ficha') else 'motor',
                            'variant': V, 'due': x['t'].isoformat(), 'asset': asset['id'], 'created': now().isoformat(timespec='minutes')})
                json.dump(log, open(LOG, 'w'), ensure_ascii=False, indent=1)
                print('programado', x['service'], x['t'].strftime('%d/%m %H:%M'), sid)
            except Exception as e:
                errors.append(f'{x["service"]} {sid}: {str(e)[:200]}'); print('ERROR post', x['service'], sid, e)
        if os.path.exists(path): os.remove(path)
    alerts = J(f'{SB}/alerts.json', [])
    if errors: alerts = (alerts + [{'at': now().isoformat(timespec='minutes'), 'errors': errors}])[-30:]
    json.dump(alerts, open(f'{SB}/alerts.json', 'w'), ensure_ascii=False, indent=1)
    print('pedidos a Buffer:', B.CALLS, B.LAST_RATE)
    if errors and len(errors) >= len(plan): sys.exit(1)


if __name__ == '__main__':
    main()
