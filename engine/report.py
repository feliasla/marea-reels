"""Reporte de los viernes: métricas de Buffer (TikTok, Shorts) y Meta (Instagram) cruzadas con las ventas de ML y la web.

Ventana: los 7 días completos antes del día del reporte (viernes a jueves, hora Argentina).
Sale en: reports/<fecha>.md (se guarda ENCRIPTADO: el repo es público) + Telegram y/o mail si están los secretos.
También deja state/ranking_semana.json SIN números (público) para quien escribe los guiones del próximo lote.

Atribución (aproximada, como dice la estrategia): las unidades vendidas de un producto el día de un video
que lo muestra y los 2 días siguientes se reparten entre los videos que mostraron ese producto en esa ventana.
Env opcionales: REPORT_END (AAAA-MM-DD, día del reporte) · TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID ·
                REPORT_EMAIL_USER + REPORT_EMAIL_PASS (+ REPORT_EMAIL_TO, REPORT_SMTP) · BUFFER_API_KEY · ML_* · SHOPIFY_*
"""
import os, sys, json, glob, html, re, datetime as dt
from collections import defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import sales

ART = dt.timezone(dt.timedelta(hours=-3))
ATTR_DAYS = 2
INTENT = ('saved', 'saves', 'shares', 'comments')
PRODUCT_KEYS = {'Jirafa': ('jir', 'jirafa'), 'Ballena': ('bal', 'ballena'), 'Parque': ('par_', 'parque'),
                'Rip Curve': ('rip', 'rip curve'), 'Soak N Splash': ('soak', 'soak n splash')}
DIAS = ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom']
SERV = {'ig': 'Instagram', 'tiktok': 'TikTok', 'youtube': 'Shorts'}


def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def spec_of(sid): return J(f'{ROOT}/library/{sid}/spec.json', {}) or {}


def rol_of(sid):
    s = spec_of(sid); return s.get('rol') or (J(f'{ROOT}/content/roles.json', {}) or {}).get(sid) or 'alcance'


def featured(sid):
    """Productos que muestra o nombra el video. Si muestra 3 o más, es un video de 'gama' y cuenta para todos."""
    s = spec_of(sid); blob = json.dumps(s.get('scenes', []), ensure_ascii=False).lower() + ' ' + (s.get('voice_text') or '').lower()
    return {p for p, keys in PRODUCT_KEYS.items() if any(k in blob for k in keys)}


def n(x): return f'{int(round(x)):,}'.replace(',', '.') if isinstance(x, (int, float)) else '–'


def money(x): return '$ ' + n(x)


def pct(a, b): return f'{100 * a / b:.0f}%' if b else '–'


# ---------------- datos ----------------

def meta_posts(start, end):
    out = []
    for p in J(f'{ROOT}/state/posts_last10d.json', []) or []:
        if not (start.isoformat() <= p.get('date', '') <= end.isoformat()): continue
        if p.get('error'): continue
        out.append({'service': 'ig', 'src': p['id'], 'date': p['date'], 'kind': p.get('kind'),
                    'views': p.get('views') or 0, 'intent': sum(p.get(k) or 0 for k in ('saved', 'shares', 'comments')),
                    'likes': p.get('likes') or 0, 'shares': p.get('shares') or 0, 'saves': p.get('saved') or 0, 'comments': p.get('comments') or 0,
                    **{k: p.get(k) for k in ('estilo', 'voz', 'formato', 'producto', 'apertura', 'ritmo', 'herramienta', 'familia', 'ficha', 'retencion', 'follows', 'profile_visits')}})
    return out


def pruebas_md(posts):
    """Ranking por estilo, voz, formato y producto (Instagram), y cuánto lugar le da el sistema la semana que viene."""
    ig = [p for p in posts if p['service'] == 'ig']
    mix = J(f'{ROOT}/state/mix.json', {}) or {}
    def med(v):
        v = sorted(v); return v[len(v) // 2] if v else None
    L = ['## Pruebas: qué estilo, voz y formato rinde', '',
         'Solo Instagram (es donde la API da retención y seguidores). Vistas = mediana por publicación. Retención = tiempo promedio mirado / duración. '
         'Clics: Instagram no da clics por reel; "visitas al perfil" es lo más cercano (el link de la web y Mercado Libre están ahí). '
         'Peso = qué parte de los videos le toca la próxima semana (~70% a lo que gana, ~30% parejo para seguir probando).', '']
    hay = False
    for dim, nombre in (('familia', 'Familia de formato (laboratorio)'), ('ficha', 'Ficha de formato (laboratorio)'), ('herramienta', 'Herramienta de video'), ('estilo', 'Estilo'), ('apertura', 'Apertura (primer segundo)'), ('ritmo', 'Ritmo'), ('voz', 'Voz'), ('formato', 'Formato'), ('producto', 'Producto')):
        G = defaultdict(list)
        for p in ig:
            if p.get(dim): G[p[dim]].append(p)
        if not G: continue
        hay = True; pesos = (mix.get(dim) or {}).get('pesos', {})
        rows = []
        for k, P in G.items():
            ret = [x['retencion'] for x in P if isinstance(x.get('retencion'), (int, float))]
            fol = [x['follows'] for x in P if isinstance(x.get('follows'), (int, float))]
            pv = [x['profile_visits'] for x in P if isinstance(x.get('profile_visits'), (int, float))]
            vw = sum(x['views'] for x in P); it = sum(x['intent'] for x in P)
            rows.append((med([x['views'] for x in P]) or 0, [k, n(len(P)), n(med([x['views'] for x in P])), f'{100 * sum(ret) / len(ret):.0f}%' if ret else '–',
                         n(sum(fol)) if fol else '–', n(sum(pv)) if pv else '–', f'{1000 * it / vw:.1f}' if vw else '–',
                         f'{100 * pesos[k]:.0f}%' if k in pesos else '–']))
        rows.sort(key=lambda r: -r[0])
        L += [f'**{nombre}**', '', table([nombre, 'Posts', 'Vistas (mediana)', 'Retención', 'Seguidores', 'Visitas al perfil', 'Int./1000', 'Peso próx.'], [r[1] for r in rows]), '']
    if not hay: L += ['Todavía no hay publicaciones con etiquetas medidas (empiezan a contarse desde que arrancan los estilos).', '']
    L += laboratorio_md()
    return L


def laboratorio_md():
    """Viernes: apagados automáticos del laboratorio (2 semanas seguidas debajo del 70% de la mediana)."""
    try:
        sys.path.insert(0, f'{ROOT}/formatos'); import rotacion
        R = rotacion.semana(J(f'{ROOT}/state/posts_last10d.json', []) or [])
    except Exception as e:
        return ['_Laboratorio: no se pudo calcular el ranking (' + str(e)[:120] + ')._', '']
    L = ['### Laboratorio de formatos', '', 'Interruptor general: ' + ('**prendido**' if rotacion.en_rotacion() else '**apagado** (solo publican los 5 estilos del motor; se prende en config/laboratorio.json)') + '.', '']
    for dim in ('familia', 'ficha'):
        off = [f"{x['id']}" for x in R.get(dim, []) if x['apagada_hoy']]
        warn = [f"{x['id']} ({x['semanas_sin_rendir']} sem.)" for x in R.get(dim, []) if x['semanas_sin_rendir'] == 1]
        if off: L.append(f'- Se apaga ({dim}): ' + ', '.join(off) + ' — 2 semanas seguidas debajo del 70% de la mediana.')
        if warn: L.append(f'- En capilla ({dim}): ' + ', '.join(warn) + ' — si la semana que viene tampoco rinde, se apaga.')
    return L + [''] + estilo_lab_md() + estilo_lab_md('historia-3D-maqueta', 'historia-3d-maqueta') + cierres_md() + cruces_md()


def estilo_lab_md(estilo='curiosidad-2D', fid='curiosidad-2d'):
    """Viernes: cómo le fue al estilo de una ficha (vistas, envíos y guardados) contra el resto, y si sube al 70% o sigue en pruebas."""
    P = [p for p in J(f'{ROOT}/state/posts_last10d.json', []) or [] if not p.get('error')]
    yo = [p for p in P if p.get('estilo') == estilo]
    if not yo: return [f'_{estilo}: todavía sin publicaciones medidas._', '']
    otros = [p for p in P if p.get('estilo') != estilo]
    med = lambda v: sorted(v)[len(v) // 2] if v else 0
    def fila(G):
        return {k: med([float(p.get(k) or (p.get('saves') if k == 'saved' else 0) or 0) for p in G]) for k in ('views', 'shares', 'saved')}
    a, o = fila(yo), fila(otros)
    rel = lambda k: f" ({a[k] / o[k]:.1f}x el resto)" if o[k] else ''
    st = J(f'{ROOT}/state/mix.json', {}) or {}
    w = ((st.get('ficha') or {}).get('pesos') or {}).get(fid)
    crit = (st.get('ficha') or {}).get('criterio', '')
    gana = fid in crit
    return [f'### Estilo {estilo}', '',
            f'- {len(yo)} publicaciones · mediana: {int(a["views"])} vistas{rel("views")}, {int(a["shares"])} envíos{rel("shares")}, {int(a["saved"])} guardados{rel("saved")}.',
            f'- Reparto: ' + ('**sube con los ganadores (70%)**' if gana else 'sigue en el 30% de pruebas (no se apaga solo)') + (f' · peso de hoy {w:.0%}.' if isinstance(w, (int, float)) else '.'), '']


def _grupos_md(titulo, dim, P, extra=()):
    med = lambda v: sorted(v)[len(v) // 2] if v else 0
    by = {}
    for p in P:
        if p.get(dim): by.setdefault(p[dim], []).append(p)
    if not by: return [f'_{titulo}: todavía sin publicaciones medidas._', '']
    k_ = ('views', 'shares', 'saved') + tuple(extra)
    filas = sorted(by.items(), key=lambda kv: -med([float(p.get('views') or 0) for p in kv[1]]))
    L = [f'### {titulo}', '', '| | n | vistas | envíos | guardados' + ''.join(f' | {x}' for x in extra) + ' |', '|---|---|---|---|---' + '|---' * len(extra) + '|']
    for k, G in filas[:12]:
        L.append(f'| {k} | {len(G)} | ' + ' | '.join(str(int(med([float(p.get(x) or (p.get("saves") if x == "saved" else 0) or 0) for p in G]))) for x in k_) + ' |')
    return L + ['']


def cierres_md():
    """curiosidad-2d: cierre para compartir vs cierre de venta (venta suma visitas al perfil y seguidores)."""
    P = [p for p in J(f'{ROOT}/state/posts_last10d.json', []) or [] if not p.get('error')]
    return _grupos_md('Cierre: compartir vs venta', 'cierre', P, extra=('profile_visits', 'follows'))


def cruces_md():
    """Guion de un formato con el visual de otro: qué cruces rinden (los que ganan vuelven más seguido; formatos/cruces.py)."""
    P = [p for p in J(f'{ROOT}/state/posts_last10d.json', []) or [] if not p.get('error')]
    st = J(f'{ROOT}/state/mix.json', {}) or {}
    hoy = st.get('cruces_del_dia') or []
    L = _grupos_md('Cruces (guion × visual)', 'cruce', P) + _grupos_md('Por visual', 'visual', P)
    if hoy: L += ['Cruces de hoy: ' + ', '.join(f"{c['guion']} × {c['visual']} ({c['por']})" for c in hoy), '']
    return L


def buffer_posts(start, end, notes):
    if not os.environ.get('BUFFER_API_KEY'): notes.append('Buffer: falta BUFFER_API_KEY, sin métricas de TikTok y Shorts.'); return [], []
    import buffer as B
    ch = J(f'{ROOT}/state/buffer/channels.json') or B.discover()
    ids = {ch[s]['id']: s for s in ('tiktok', 'youtube') if s in ch}
    log = {x['post_id']: x for x in J(f'{ROOT}/state/buffer/log.json', []) or []}
    since = dt.datetime.combine(start - dt.timedelta(days=21), dt.time(), ART).isoformat()
    try:
        sent = B.posts(ch['org'], list(ids), ['sent'], since=since, metrics=True)
        errs = B.posts(ch['org'], list(ids), ['error'], since=dt.datetime.combine(start, dt.time(), ART).isoformat())
    except Exception as e:
        notes.append(f'Buffer: no pude leer métricas ({str(e)[:150]}).'); return [], []
    out = []; allm = []
    for p in sent:
        m = {x['type']: x['value'] for x in (p.get('metrics') or [])}
        d = (p.get('sentAt') or p.get('dueAt') or '')
        day = dt.datetime.fromisoformat(d.replace('Z', '+00:00')).astimezone(ART).date().isoformat() if d else ''
        src = (log.get(p['id']) or {}).get('src', 'manual')
        row = {'service': ids.get(p['channelId'], p.get('channelService')), 'src': src, 'date': day, 'post_id': p['id'],
               'views': m.get('views') or m.get('impressions') or 0, 'intent': sum(m.get(k) or 0 for k in ('saves', 'shares', 'comments')),
               'likes': m.get('reactions') or 0, 'shares': m.get('shares') or 0, 'saves': m.get('saves') or 0, 'comments': m.get('comments') or 0,
               'avg_watch': m.get('averageTimeWatched'), 'link': p.get('externalLink')}
        allm.append(row)
        if start.isoformat() <= day <= end.isoformat(): out.append(row)
    # puntaje por video para el alimentador (todas las métricas disponibles, no solo la semana)
    per = defaultdict(list)
    for r in allm:
        if r['src'] != 'manual' and r['views']: per[r['src']].append(r['views'])
    json.dump({'actualizado': end.isoformat(), 'por_video': {k: {'avg_views': sum(v) / len(v), 'n': len(v)} for k, v in per.items()}},
              open(f'{ROOT}/state/buffer/metrics.json', 'w'), indent=1)
    errors = [{'service': ids.get(p['channelId']), 'due': p.get('dueAt'), 'msg': ((p.get('error') or {}).get('message') or '')[:160],
               'src': (log.get(p['id']) or {}).get('src', 'manual')} for p in errs]
    return out, errors


# ---------------- análisis ----------------

def attribute(posts, sold):
    """unidades atribuidas por video (src) y por canal de venta."""
    shows = defaultdict(set)  # (producto, día) -> videos que lo mostraron en la ventana
    for p in posts:
        d0 = dt.date.fromisoformat(p['date'])
        for prod in featured(p['src']):
            for k in range(ATTR_DAYS + 1): shows[(prod, (d0 + dt.timedelta(days=k)).isoformat())].add(p['src'])
    attr = defaultdict(lambda: {'ML': 0.0, 'Web': 0.0}); unattr = {'ML': 0, 'Web': 0}
    for s in sold:
        vids = shows.get((s['producto'], s['fecha']))
        if not vids: unattr[s['canal']] += s['unidades']; continue
        for v in vids: attr[v][s['canal']] += s['unidades'] / len(vids)
    return attr, unattr


def classify(by_video, attr):
    vids = [v for v in by_video if by_video[v]['views'] > 0]
    if not vids: return {}, 0, 0
    avg_int = sum(by_video[v]['intent'] for v in vids) / sum(by_video[v]['views'] for v in vids) * 1000
    avg_views = sum(by_video[v]['views'] / by_video[v]['posts'] for v in vids) / len(vids)
    out = {}
    for v in vids:
        b = by_video[v]; ipm = b['intent'] / b['views'] * 1000; vpp = b['views'] / b['posts']
        units = attr.get(v, {}).get('ML', 0) + attr.get(v, {}).get('Web', 0)
        if ipm >= avg_int and units >= 1: c = 'ganador'
        elif ipm < avg_int and vpp < avg_views: c = 'flojo'
        else: c = 'neutro'
        out[v] = {'clase': c, 'ipm': ipm, 'vpp': vpp, 'units': units, 'exploto': vpp >= 3 * avg_views}
    return out, avg_int, avg_views


def build(start, end):
    notes = []
    ig = meta_posts(start, end)
    if not ig: notes.append('Instagram: sin posts medidos en la semana (¿corrió el workflow metricas con IG_TOKEN y STATE_KEY?).')
    bf, bf_err = buffer_posts(start, end, notes)
    posts = ig + bf
    a = dt.datetime.combine(start, dt.time(), ART); b = dt.datetime.combine(end, dt.time(23, 59, 59), ART)
    S = {}
    for canal, fn in (('ML', sales.ml_orders), ('Web', sales.web_orders)):
        try: S[canal] = fn(a, b)
        except Exception as e: S[canal] = {'ok': False, 'motivo': str(e)[:200]}
        if not S[canal]['ok']: notes.append(f'Ventas {canal}: {S[canal]["motivo"]}.')
    sold = [x for c in S.values() if c['ok'] for x in c['items']]
    attr, unattr = attribute(posts, sold)
    by_video = defaultdict(lambda: {'posts': 0, 'views': 0, 'intent': 0, 'serv': set()})
    for p in posts:
        if p['src'] == 'manual': continue
        v = by_video[p['src']]; v['posts'] += 1; v['views'] += p['views']; v['intent'] += p['intent']; v['serv'].add(p['service'])
    cls, avg_int, avg_views = classify(by_video, attr) if by_video else ({}, 0, 0)
    return dict(start=start, end=end, posts=posts, bf_err=bf_err, S=S, sold=sold, attr=attr, unattr=unattr,
                by_video=by_video, cls=cls, avg_int=avg_int, avg_views=avg_views, notes=notes)


# ---------------- salida ----------------

def table(head, rows):
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows])


def render_md(R, hist):
    s, e = R['start'], R['end']; days = [(s + dt.timedelta(days=k)).isoformat() for k in range((e - s).days + 1)]
    sold = R['sold']; ml = [x for x in sold if x['canal'] == 'ML']; web = [x for x in sold if x['canal'] == 'Web']
    u = lambda L: sum(x['unidades'] for x in L); m = lambda L: sum(x['monto'] for x in L)
    ordenes = lambda L: len({x['orden'] for x in L})
    views = sum(p['views'] for p in R['posts']); intent = sum(p['intent'] for p in R['posts'])
    L = [f'# Reporte semanal Marea · {s.strftime("%d/%m")} al {e.strftime("%d/%m/%Y")}', '']
    # titular
    tot_u = u(sold)
    head = (f'Ventas: **{n(u(ml))} unidades en Mercado Libre** ({money(m(ml))}) y {n(u(web))} en la web ({money(m(web))}); '
            f'ML se llevó el {pct(u(ml), tot_u)} de las unidades. Contenido: {len(R["posts"])} publicaciones, {n(views)} vistas, '
            f'{n(intent)} señales de intención (guardados + compartidos + comentarios).')
    L += [head, '']
    if R['notes']: L += ['**Datos que faltan:** ' + ' '.join(R['notes']), '']
    # decisiones primero
    win = [v for v, c in R['cls'].items() if c['clase'] == 'ganador']
    flojo = [v for v, c in R['cls'].items() if c['clase'] == 'flojo']
    cortar = [v for v in flojo if hist.get(v) == 'flojo']
    boom = [v for v, c in R['cls'].items() if c['exploto']]
    title = lambda v: spec_of(v).get('title') or v
    L += ['## Decisiones de la semana', '']
    L += ['- **Pautar (ganadores con ventas atribuibles):** ' + (', '.join(f'{title(v)} ({R["cls"][v]["units"]:.1f} u.)' for v in sorted(win, key=lambda v: -R['cls'][v]['units'])) or 'ninguno todavía')]
    L += ['- **Repetir y variar:** ' + (', '.join(title(v) for v in win + [v for v in boom if v not in win]) or 'sin ganadores claros: seguir probando ganchos')]
    L += ['- **Cortar (flojos dos semanas seguidas):** ' + (', '.join(title(v) for v in cortar) or 'nada')]
    L += ['- **En observación (flojos esta semana):** ' + (', '.join(title(v) for v in flojo if v not in cortar) or 'nada')]
    if R['bf_err']: L += [f'- **Revisar en Buffer:** {len(R["bf_err"])} posts con error (' + '; '.join(f'{SERV.get(x["service"], x["service"])}: {x["msg"]}' for x in R['bf_err'][:3]) + ')']
    L += ['']
    # ventas
    L += ['## Ventas: Mercado Libre primero', '']
    L += [table(['Canal', 'Órdenes', 'Unidades', 'Facturación', 'Con Flex'],
                [['Mercado Libre', n(ordenes(ml)), n(u(ml)), money(m(ml)), pct(sum(x['unidades'] for x in ml if x['flex']), u(ml))],
                 ['Web', n(ordenes(web)), n(u(web)), money(m(web)), '–']]), '']
    prods = sorted({x['producto'] for x in sold})
    if prods:
        L += [table(['Producto', 'ML (u.)', 'Web (u.)', 'Posts que lo mostraron'],
                    [[p, n(u([x for x in ml if x['producto'] == p])), n(u([x for x in web if x['producto'] == p])),
                      n(sum(1 for q in R['posts'] if p in featured(q['src'])))] for p in prods]), '']
    # cruce diario
    L += ['## Día por día: publicaciones contra ventas', '']
    rows = []
    for d in days:
        P = [p for p in R['posts'] if p['date'] == d]
        rows.append([DIAS[dt.date.fromisoformat(d).weekday()] + dt.date.fromisoformat(d).strftime(' %d/%m'), n(len(P)), n(sum(p['views'] for p in P)), n(sum(p['intent'] for p in P)),
                     n(u([x for x in ml if x['fecha'] == d])), n(u([x for x in web if x['fecha'] == d]))])
    L += [table(['Día', 'Posts', 'Vistas', 'Intención', 'ML (u.)', 'Web (u.)'], rows), '']
    # plataformas
    L += ['## Plataformas', '']
    rows = []
    for sv in ('ig', 'tiktok', 'youtube'):
        P = [p for p in R['posts'] if p['service'] == sv]
        if not P: rows.append([SERV[sv], '0', '–', '–', '–']); continue
        v = sum(p['views'] for p in P); i = sum(p['intent'] for p in P)
        rows.append([SERV[sv], n(len(P)), n(v), n(i), f'{1000 * i / v:.1f}' if v else '–'])
    L += [table(['Plataforma', 'Posts', 'Vistas', 'Intención', 'Intención c/1000 vistas'], rows), '']
    # videos
    L += ['## Videos de la semana', '', f'Promedio de la semana: {R["avg_int"]:.1f} señales de intención cada 1000 vistas y {n(R["avg_views"])} vistas por publicación. '
          'Ganador = intención sobre el promedio y al menos 1 unidad atribuible; flojo = intención y vistas bajo el promedio.', '']
    rows = []
    for v, c in sorted(R['cls'].items(), key=lambda kv: (-kv[1]['units'], -kv[1]['ipm'])):
        b = R['by_video'][v]
        rows.append([title(v), rol_of(v), '/'.join(SERV[x] for x in sorted(b['serv'])), n(b['posts']), n(b['views']), f'{c["ipm"]:.1f}',
                     f'{R["attr"].get(v, {}).get("ML", 0):.1f}', f'{R["attr"].get(v, {}).get("Web", 0):.1f}', c['clase'] + (' · explotó' if c['exploto'] else '')])
    L += [table(['Video', 'Rol', 'Dónde', 'Posts', 'Vistas', 'Int./1000', 'ML atrib.', 'Web atrib.', 'Clase'], rows) if rows else 'Sin videos medidos.', '']
    if sold: L += [f'Unidades sin video que las explique (ningún video mostró ese producto en los {ATTR_DAYS + 1} días previos): ML {n(R["unattr"]["ML"])}, web {n(R["unattr"]["Web"])}.', '']
    L += pruebas_md(R['posts'])
    # roles
    L += ['## Funnel: cómo rindió cada rol', '']
    rows = []
    for rol in ('alcance', 'confianza', 'conversion'):
        V = [v for v in R['by_video'] if rol_of(v) == rol]
        vw = sum(R['by_video'][v]['views'] for v in V); it = sum(R['by_video'][v]['intent'] for v in V)
        un = sum(R['attr'].get(v, {}).get('ML', 0) + R['attr'].get(v, {}).get('Web', 0) for v in V)
        rows.append([rol, n(sum(R['by_video'][v]['posts'] for v in V)), n(vw), f'{1000 * it / vw:.1f}' if vw else '–', f'{un:.1f}'])
    L += [table(['Rol', 'Posts', 'Vistas', 'Int./1000', 'Unidades atrib.'], rows), '']
    L += ['La atribución es aproximada: cruza día y producto, no clics. Con pocas ventas por semana, una sola orden mueve mucho los números.', '']
    return '\n'.join(L)


def md_to_html(md):
    out, rows = [], []
    def flush():
        if rows:
            h, *body = rows
            out.append('<table style="border-collapse:collapse;font-size:13px">' + '<tr>' + ''.join(f'<th style="background:#0b2d56;color:#fff;padding:6px 8px;text-align:left">{c}</th>' for c in h) + '</tr>'
                       + ''.join('<tr>' + ''.join(f'<td style="border-bottom:1px solid #e3e8ef;padding:6px 8px">{c}</td>' for c in r) + '</tr>' for r in body) + '</table>')
            rows.clear()
    for line in md.split('\n'):
        if line.startswith('|'):
            cells = [html.escape(c.strip()) for c in line.strip('|').split('|')]
            if not all(set(c) <= set('-') for c in cells): rows.append(cells)
            continue
        flush(); t = html.escape(line); t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
        if line.startswith('# '): out.append(f'<h1 style="color:#0b2d56">{t[2:]}</h1>')
        elif line.startswith('## '): out.append(f'<h2 style="color:#f28c28;margin-top:22px">{t[3:]}</h2>')
        elif line.startswith('- '): out.append(f'<p style="margin:4px 0">• {t[2:]}</p>')
        elif line.strip(): out.append(f'<p>{t}</p>')
    flush()
    return '<div style="font-family:Arial,sans-serif;max-width:860px;color:#1b2430">' + '\n'.join(out) + '</div>'


def deliver(md, subject):
    import urllib.request, urllib.parse
    tok, chat = os.environ.get('TELEGRAM_BOT_TOKEN'), os.environ.get('TELEGRAM_CHAT_ID')
    if tok and chat:
        txt = md.replace('**', '')
        for k in range(0, len(txt), 3800):
            body = urllib.parse.urlencode({'chat_id': chat, 'text': txt[k:k + 3800], 'disable_web_page_preview': 'true'}).encode()
            urllib.request.urlopen(urllib.request.Request(f'https://api.telegram.org/bot{tok}/sendMessage', data=body), timeout=60)
        print('enviado por Telegram')
    user, pw = os.environ.get('REPORT_EMAIL_USER'), os.environ.get('REPORT_EMAIL_PASS')
    if user and pw:
        import smtplib, ssl
        from email.mime.multipart import MIMEMultipart
        from email.mime.text import MIMEText
        msg = MIMEMultipart('alternative'); msg['Subject'] = subject; msg['From'] = user; msg['To'] = os.environ.get('REPORT_EMAIL_TO') or user
        msg.attach(MIMEText(md, 'plain', 'utf-8')); msg.attach(MIMEText(md_to_html(md), 'html', 'utf-8'))
        with smtplib.SMTP_SSL(os.environ.get('REPORT_SMTP', 'smtp.gmail.com'), 465, context=ssl.create_default_context()) as s:
            s.login(user, pw); s.send_message(msg)
        print('enviado por mail a', msg['To'])


def main():
    end_day = dt.date.fromisoformat(os.environ['REPORT_END']) if os.environ.get('REPORT_END') else dt.datetime.now(ART).date()
    start, end = end_day - dt.timedelta(days=7), end_day - dt.timedelta(days=1)
    if os.path.exists(f'{ROOT}/reports/{end_day.isoformat()}.md') and os.environ.get('REPORT_FORCE') != '1':
        print('el reporte de', end_day, 'ya estaba hecho: no se repite (REPORT_FORCE=1 para rehacerlo)'); return
    hp = f'{ROOT}/state/report_history.json'; hist = J(hp, {}) or {}
    R = build(start, end)
    md = render_md(R, hist.get('ultima', {}))
    os.makedirs(f'{ROOT}/reports', exist_ok=True)
    path = f'{ROOT}/reports/{end_day.isoformat()}.md'; open(path, 'w').write(md)
    hist['ultima'] = {v: c['clase'] for v, c in R['cls'].items()}; hist[end_day.isoformat()] = hist['ultima']
    json.dump(hist, open(hp, 'w'), ensure_ascii=False, indent=1)
    # público, sin números: para el que escribe los guiones del próximo lote
    pub = {'semana': f'{start} a {end}', 'nota': 'sin números; ganador = intención alta + ventas atribuibles',
           **{k: [{'id': v, 'title': spec_of(v).get('title'), 'rol': rol_of(v), 'hipotesis': spec_of(v).get('hipotesis')}
                  for v, c in R['cls'].items() if c['clase'] == k] for k in ('ganador', 'neutro', 'flojo')}}
    json.dump(pub, open(f'{ROOT}/state/ranking_semana.json', 'w'), ensure_ascii=False, indent=1)
    print(md)
    try: deliver(md, f'Marea · reporte semanal {start.strftime("%d/%m")}–{end.strftime("%d/%m")}')
    except Exception as e: print('no se pudo enviar:', e)


if __name__ == '__main__':
    main()
