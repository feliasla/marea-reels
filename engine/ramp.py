"""Tope de publicaciones por día en cada red, subiendo de a escalones.

Cada día (lo llama plan.py a las 05:00) mira cómo vino cada red y decide:
  - sube un escalón si pasaron STEP_DAYS días desde el último cambio y no hubo errores de límite ni caída de vistas
  - baja un escalón y se queda quieto HOLD_DAYS días si la red rechazó por límite/spam o las vistas se desplomaron
Estado en state/ramp.json (público, sin números de vistas).

Cambiar los números sin tocar código: variables de Actions RAMP_IG="30,5,50" (inicio,escalón,máximo), RAMP_TIKTOK, RAMP_YOUTUBE.
"""
import os, sys, json, glob, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = f'{ROOT}/state/ramp.json'
DEF = {'ig': (30, 5, 50), 'tiktok': (6, 2, 16), 'youtube': (3, 1, 6)}
STEP_DAYS = int(os.environ.get('RAMP_STEP_DAYS', 3))
HOLD_DAYS = int(os.environ.get('RAMP_HOLD_DAYS', 7))
LIMIT_WORDS = ('limit', 'límite', 'spam', 'too many', 'rate', 'quota', 'blocked', '9007', '2207042', '2207051')


def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def conf(red):
    v = os.environ.get(f'RAMP_{red.upper()}')
    if v:
        try: return tuple(int(x) for x in v.split(','))
        except Exception: pass
    return DEF[red]


def load():
    st = J(P, {}) or {}
    for red in DEF:
        ini, _, mx = conf(red)
        st.setdefault(red, {'cap': ini, 'desde': None, 'quieto_hasta': None, 'hist': []})
        st[red]['cap'] = min(st[red]['cap'], mx)
    return st


def cap(red, date=None):
    c = load()[red]['cap']
    if red != 'ig' and date and str(date) >= '2027-01-01' and os.environ.get('RAMP_ENERO', '1') == '1':
        return min(c, 2)          # en enero (viaje) TikTok/Shorts bajan a 2 por día, como estaba decidido
    return c


# ---------- salud de cada red ----------

def salud_ig(date, days=3):
    """(publicados, errores_de_limite, errores) de los últimos días, desde las colas."""
    pub = lim = err = 0
    for k in range(1, days + 1):
        q = J(f'{ROOT}/state/queue/{(date - dt.timedelta(days=k)).isoformat()}.json')
        if not q: continue
        for it in q['items']:
            if it['status'] == 'posted': pub += 1
            elif it['status'] in ('error', 'retry'):
                err += 1
                if any(w in (it.get('error') or '').lower() for w in LIMIT_WORDS): lim += 1
    return pub, lim, err


def vistas_cayeron(date):
    """Mediana de vistas de lo publicado en los últimos 3 días vs los 7 anteriores (si hay métricas)."""
    posts = J(f'{ROOT}/state/posts_last10d.json', []) or []
    def med(a, b):
        v = sorted(p['views'] for p in posts if isinstance(p.get('views'), (int, float)) and a <= p['date'] < b)
        return v[len(v) // 2] if len(v) >= 6 else None
    d = date.isoformat()
    rec = med((date - dt.timedelta(days=4)).isoformat(), (date - dt.timedelta(days=1)).isoformat())   # ayer no: todavía no maduró
    ant = med((date - dt.timedelta(days=11)).isoformat(), (date - dt.timedelta(days=4)).isoformat())
    return bool(rec is not None and ant and rec < .55 * ant)


def salud_buffer(red, date, days=3):
    al = J(f'{ROOT}/state/buffer/alerts.json', []) or []
    lim = err = 0
    for a in al:
        if a.get('at', '')[:10] < (date - dt.timedelta(days=days)).isoformat(): continue
        for e in a.get('errors', []):
            if (red == 'tiktok' and 'tiktok' not in e.lower()) or (red == 'youtube' and 'youtube' not in e.lower()): continue
            err += 1
            if any(w in e.lower() for w in LIMIT_WORDS): lim += 1
    return lim, err


def ig_quota_total():
    if not os.environ.get('IG_TOKEN'): return None
    try:
        sys.path.insert(0, f'{ROOT}/engine'); from ig import quota
        d = quota(); return (d.get('data') or [{}])[0].get('config', {}).get('quota_total')
    except Exception as e:
        print('no pude leer el cupo de Instagram:', e); return None


def update(date):
    date = dt.date.fromisoformat(str(date)); st = load(); hoy = date.isoformat()
    for red in DEF:
        r = st[red]; ini, paso, mx = conf(red)
        if red == 'ig':
            qt = ig_quota_total()
            if qt: mx = min(mx, int(qt) - 2)                                # margen para publicar a mano
            pub, lim, err = salud_ig(date)
            mal = lim > 0 or vistas_cayeron(date)
            bien = not mal and (pub + err) > 0 and err <= .1 * (pub + err)
        else:
            lim, err = salud_buffer(red, date)
            mal = lim > 0; bien = not mal and err <= 1
        antes = r['cap']; motivo = None
        if not r.get('desde'):
            motivo = 'inicio'
        elif r.get('quieto_hasta') and hoy < r['quieto_hasta'] and not mal:
            motivo = 'quieto'
        elif mal and r['cap'] > ini - paso:
            r['cap'] = max(1, r['cap'] - paso); r['quieto_hasta'] = (date + dt.timedelta(days=HOLD_DAYS)).isoformat(); motivo = 'baja (límite o caída de vistas)'
        elif bien and r['cap'] < mx and (date - dt.date.fromisoformat(r['desde'])).days >= STEP_DAYS:
            r['cap'] = min(mx, r['cap'] + paso); motivo = 'sube un escalón'
        r['cap'] = min(r['cap'], mx)
        if r['cap'] != antes or not r.get('desde'):
            r['desde'] = hoy
            r['hist'] = (r.get('hist', []) + [{'fecha': hoy, 'cap': r['cap'], 'motivo': motivo or 'inicio'}])[-30:]
        print(f'{red}: {antes} -> {r["cap"]} por día ({motivo or "igual"})')
    json.dump(st, open(P, 'w'), ensure_ascii=False, indent=1)
    return st


if __name__ == '__main__':
    print(json.dumps(update(sys.argv[1] if len(sys.argv) > 1 else dt.date.today().isoformat()), ensure_ascii=False, indent=1))
