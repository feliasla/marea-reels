"""Reparto de pruebas: cuánto lugar le toca a cada estilo, voz y formato.

~70% del día va a lo que viene ganando y ~30% se reparte parejo entre todo (para seguir probando).
"Ganar" = vistas medianas por publicación de los últimos 10 días (con retención y seguidores como desempate si la API los da),
y solo cuenta una opción con al menos MIN_N publicaciones medidas: hasta entonces todo va parejo.

state/mix.json (público, sin números de vistas): pesos por dimensión + cuántos guiones de cada formato escribir por día.
Lo usan: voices.py (voz), plan.py/compose (estilo) y el guionista (formatos).
"""
import os, sys, json, random, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = f'{ROOT}/state/mix.json'
EXPLORE = float(os.environ.get('MIX_EXPLORE', .3))
MIN_N = int(os.environ.get('MIX_MIN_N', 6))


def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def opciones(dim=None):
    def est():
        import estilos; return list(estilos.ACTIVOS())
    def voz():
        import voices; return list(voices.ORDER)
    def fmt():
        import compose; return list(compose.FORMATOS)
    def ap():
        import puesta; return list(puesta.APERTURAS)
    def rt():
        import puesta; return list(puesta.RITMOS)
    def her():
        sys.path.insert(0, os.path.join(ROOT, 'herramientas')); from render import activas; return activas()
    def lab(d):
        def g():
            sys.path.insert(0, os.path.join(ROOT, 'formatos')); import rotacion; return rotacion.opciones(d)
        return g
    def cru(d):
        def g():
            sys.path.insert(0, os.path.join(ROOT, 'formatos')); import cruces
            return {'guion': cruces.guiones, 'visual': cruces.visuales}[d]()
        return g
    f = {'estilo': est, 'voz': voz, 'formato': fmt, 'apertura': ap, 'ritmo': rt, 'herramienta': her, 'familia': lab('familia'), 'ficha': lab('ficha'),
         'cierre': lambda: ['compartir', 'venta'], 'guion': cru('guion'), 'visual': cru('visual')}
    return f[dim]() if dim else {k: v() for k, v in f.items()}


def med(v):
    v = sorted(v); return v[len(v) // 2] if v else 0


def puntaje(p):
    """Vistas, ajustadas un poco por retención y seguidores ganados (si hay), más envíos y guardados
    (cada envío trae gente nueva y cada guardado dice que sirvió: pesan como 30 y 15 vistas)."""
    s = float(p.get('views') or 0)
    s += 30 * float(p.get('shares') or 0) + 15 * float(p.get('saved') or p.get('saves') or 0)
    if isinstance(p.get('retencion'), (int, float)): s *= .75 + .5 * p['retencion']
    if isinstance(p.get('follows'), (int, float)): s += 200 * p['follows']
    return s


def puntaje_venta(p):
    """Para el cierre de venta: además del alcance, cuentan las visitas al perfil (de ahí sale al link) y los seguidores."""
    return puntaje(p) + 60 * float(p.get('profile_visits') or 0)


def pesos(dim, ops, posts):
    pt = puntaje_venta if dim == 'cierre' else puntaje
    by = {o: [pt(p) for p in posts if p.get(dim) == o] for o in ops}
    medibles = {o: med(v) for o, v in by.items() if len(v) >= MIN_N}
    base = {o: EXPLORE / len(ops) for o in ops}
    if len(medibles) < 2 or not any(medibles.values()):
        return {o: round(1 / len(ops), 4) for o in ops}, 'parejo (faltan datos)'
    top = sorted(medibles, key=lambda o: -medibles[o])
    ref = med(list(medibles.values())) or 1
    w = {o: max(0.0, medibles[o] / ref - .8) ** 2 for o in medibles}        # solo empuja lo que está arriba de la mediana
    tot = sum(w.values()) or 1
    out = {o: base[o] + (1 - EXPLORE) * w.get(o, 0) / tot for o in ops}
    return {o: round(v, 4) for o, v in out.items()}, 'ganadores: ' + ', '.join(top[:3])


def lab_ajuste(dim, w):
    """familia/ficha: 'motor' (los 5 estilos de siempre) se queda con al menos 1 - parte_laboratorio del día;
    el resto se reparte entre las fichas con el mismo 70/30. Si el laboratorio gana, la parte sube sola (pesos ya lo dicen)."""
    if dim not in ('familia', 'ficha') or 'motor' not in w or len(w) < 2: return w
    parte = float((J(f'{ROOT}/config/laboratorio.json', {}) or {}).get('parte_laboratorio', .3))
    try:
        sys.path.insert(0, os.path.join(ROOT, 'formatos')); import rotacion
        lab = {k: v * rotacion.prioridad(dim, k) for k, v in w.items() if k != 'motor'}
    except Exception:
        lab = {k: v for k, v in w.items() if k != 'motor'}
    tl = sum(lab.values()) or 1
    m = max(w['motor'], 1 - parte); out = {k: (1 - m) * v / tl for k, v in lab.items()}; out['motor'] = m
    return {k: round(v, 4) for k, v in out.items()}


def update():
    lim = (dt.date.today() - dt.timedelta(days=2)).isoformat()      # solo posts con 2+ días (las vistas ya se asentaron)
    posts = [p for p in (J(f'{ROOT}/state/posts_last10d.json', []) or []) if not p.get('error') and p.get('date', '9') <= lim]
    ops = opciones(); st = {'actualizado': dt.date.today().isoformat(), 'nota': '~70% a lo que gana, ~30% parejo para seguir probando'}
    for dim, o in ops.items():
        w, why = pesos(dim, o, posts); st[dim] = {'pesos': lab_ajuste(dim, w), 'criterio': why}
    st['formatos_por_dia'] = cuotas(st['formato']['pesos'], 30)
    # laboratorio: de 30 guiones, cuántos se escriben para cada ficha (el resto, 'motor' = los 5 estilos de siempre)
    if len(st['ficha']['pesos']) > 1:
        q = cuotas(st['ficha']['pesos'], 30)
        for k in q:                                   # toda ficha prendida sigue en prueba: al menos 1 por día
            if k != 'motor' and q[k] == 0 and q.get('motor', 0) > 1: q[k] = 1; q['motor'] -= 1
        st['fichas_por_dia'] = q
    # curiosidad-2d: qué parte cierra vendiendo (al menos 1 de cada uno por día mientras se prueba)
    st['cierre_curiosidad'] = {'venta': round(st['cierre']['pesos'].get('venta', .5), 2), 'compartir': round(st['cierre']['pesos'].get('compartir', .5), 2),
                               'nota': 'de los guiones de curiosidad-2d del día, esta parte lleva "cta": "venta"; al menos uno de cada uno'}
    # cruces: guion de un formato con el visual de otro (formatos/cruces.py); salen del cupo del motor
    try:
        sys.path.insert(0, os.path.join(ROOT, 'formatos')); import cruces
        n = int((J(f'{ROOT}/config/laboratorio.json', {}) or {}).get('cruces_por_dia', 6))
        st['cruces_del_dia'] = cruces.elegir(n, dt.date.today().isoformat(), posts)
    except Exception as e:
        st['cruces_del_dia'] = []; print('cruces:', e)
    json.dump(st, open(P, 'w'), ensure_ascii=False, indent=1)
    print('mix:', {d: st[d]['criterio'] for d in ops})
    return st


def cuotas(w, n):
    """Reparte n lugares según los pesos, cada opción con al menos 1 si el peso lo permite."""
    ks = list(w); raw = {k: w[k] * n for k in ks}
    q = {k: int(raw[k]) for k in ks}
    for k in sorted(ks, key=lambda k: -(raw[k] - q[k]))[:n - sum(q.values())]: q[k] += 1
    return q


def asignar(dim, n, seed, evitar=None):
    """Lista de n valores para la dimensión, según los pesos actuales, mezclada sin repetir dos seguidos si se puede."""
    st = J(P, {}) or {}
    ops = opciones(dim)
    w = {k: v for k, v in (st.get(dim, {}).get('pesos') or {}).items() if k in ops} or {o: 1 / len(ops) for o in ops}
    for o in ops: w.setdefault(o, EXPLORE / len(ops))
    w = lab_ajuste(dim, w)
    q = cuotas({k: v / sum(w.values()) for k, v in w.items()}, n)
    bolsa = [k for k, c in q.items() for _ in range(c)]
    rnd = random.Random(seed); rnd.shuffle(bolsa); out = []
    while bolsa:
        k = next((i for i, x in enumerate(bolsa) if not out or x != out[-1]), 0)
        out.append(bolsa.pop(k))
    return out


if __name__ == '__main__':
    import sys; sys.path.insert(0, os.path.join(ROOT, 'engine')); update()
