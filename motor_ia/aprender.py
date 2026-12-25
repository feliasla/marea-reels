"""Métricas semanales → informe → qué se hace la semana siguiente (70% lo que ganó, 30% pruebas).

python -m motor_ia.aprender [AAAA-MM-DD]      (workflow metricas-semana, los viernes; necesita IG_TOKEN)

state/metricas.json (con números) se guarda cifrado, igual que el resto de las métricas: el repo es público.
reportes/semana-*.md y state/aprendizaje.json van a la vista y comparan contra el promedio (×1,8), sin números absolutos.
"""
import os, sys, glob, datetime as dt
from motor_ia.comun import J, ROOT, ART, guardar, hoy
DIM = {'serie': 'Serie', 'estilo': 'Estilo', 'tipo_hook': 'Tipo de gancho', 'voz': 'Voz', 'producto': 'Producto'}
SERIES = {'A': 'Curiosidades del verano', 'B': 'La Jirafa responde'}
MIN_N = int(os.environ.get('APRENDER_MIN_N', 2))


def pistas(serie):
    a = J('state/aprendizaje.json', {}) or {}; return ' '.join(a.get('pistas', []) + a.get(f'pistas_{serie}', []))[:1500]


def repartir(dim, opciones, n, rnd):
    """n opciones: ~70% de las ganadoras, ~30% del resto, sin repetir mientras haya otras. Sin datos: rotación pareja según lo usado."""
    gan = [x for x in ((J('state/aprendizaje.json', {}) or {}).get('ganan', {}).get(dim) or []) if x in opciones]
    uso = [x.get(dim) for x in (J('state/reels_ia.json', []) or [])[-24:]]; out = []
    for _ in range(n):
        libres = [o for o in opciones if o not in out] or opciones; g = [o for o in libres if o in gan]
        base = g if g and rnd.random() < .7 else [o for o in libres if o not in gan] or libres
        mn = min(uso.count(o) for o in base); out.append(rnd.choice([o for o in base if uso.count(o) == mn])); uso.append(out[-1])
    return out


def puntaje(x):
    """Vistas ajustadas por lo que hace que Instagram lo muestre a gente nueva: compartidos, guardados y retención."""
    v = x.get('vistas') or 0; al = max(1, x.get('alcance') or v or 1); inter = 3 * (x.get('compartidos') or 0) + 2 * (x.get('guardados') or 0) + (x.get('comentarios') or 0)
    return v * (1 + min(1.0, 8 * inter / al)) * (.7 + .6 * min(1.0, x.get('retencion') or .5))


def bajar(desde, hasta):
    sys.path.insert(0, f'{ROOT}/engine'); from ig import insights
    F = {x['id']: x for x in J('state/reels_ia.json', []) or []}; L = []
    for p in sorted(glob.glob(f'{ROOT}/state/queue/*.json')):
        d = os.path.basename(p)[:10]
        if not desde <= d <= hasta: continue
        for it in J(p)['items']:
            if not it.get('media_id'): continue
            m = insights(it['media_id'])
            if m.get('views') is None: print('sin datos', it['id'], m.get('error', '')[:120]); continue
            f = F.get(it['id'], {}); seg = (m.get('ig_reels_avg_watch_time') or 0) / 1000
            L.append({'id': it['id'], 'fecha': d, 'hora': it['time'], 'motor': 'ia' if f else 'viejo', 'titulo': f.get('titulo') or it.get('caption', '').split('\n')[0][:80], **{k: f.get(k) for k in DIM}, 'hook': f.get('hook'),
                      'producto': f.get('producto') or it.get('producto'), 'vistas': m.get('views'), 'alcance': m.get('reach'), 'seg_promedio': round(seg, 1) or None, 'retencion': round(min(1, seg / f['dur']), 3) if f.get('dur') and seg else None,
                      'me_gusta': m.get('likes'), 'compartidos': m.get('shares'), 'guardados': m.get('saved'), 'comentarios': m.get('comments')})
    return L


def resumir(L):
    """Promedio de puntaje de cada opción contra el promedio general de la semana."""
    for x in L: x['puntaje'] = puntaje(x)
    prom = sum(x['puntaje'] for x in L) / len(L) or 1; R = {}
    for d in DIM:
        G = {}
        for x in L:
            if x.get(d): G.setdefault(x[d], []).append(x['puntaje'])
        R[d] = sorted(({'op': k, 'x': round(sum(v) / len(v) / prom, 2), 'n': len(v)} for k, v in G.items()), key=lambda r: -r['x'])
    return R, prom


def informe(L, R, prom, fin, ant=None):
    n = lambda x: f"{x:.1f}".replace('.', ','); nom = lambda d, o: SERIES.get(o, o) if d == 'serie' else ((J('config/estilos_ia.json')['estilos'].get(o) or {}).get('nombre', o) if d == 'estilo' else str(o).replace('_', ' '))
    orden = sorted(L, key=lambda x: -x['puntaje']); T = [f'# Semana al {fin}', '', f'{len(L)} reels medidos. Todo se compara con el promedio de la semana (×1,0).', '']
    gan = {}
    for d in DIM:
        firmes = [r for r in R[d] if r['n'] >= MIN_N]
        if len(R[d]) > 1 and firmes and firmes[0]['x'] > 1.1: gan[d] = [r['op'] for r in firmes if r['x'] > 1.1][:2]
    T += ['## Qué ganó', ''] + [f"- **{DIM[d]}:** {nom(d, R[d][0]['op'])} (×{n(R[d][0]['x'])}, {R[d][0]['n']} reels)" + ('' if d in gan else ', todavía sin ventaja clara') for d in ('serie', 'estilo', 'tipo_hook') if R[d]]
    linea = lambda x: f"- {x['titulo']} (×{n(x['puntaje'] / prom)}). {nom('serie', x['serie'])}, {nom('estilo', x['estilo'])}. Gancho: “{x['hook']}”"
    T += ['', '## Los 3 mejores', ''] + [linea(x) for x in orden[:3]] + ['', '## Los 3 peores', ''] + [linea(x) for x in orden[-3:][::-1] if x not in orden[:3]]
    P = []
    for d, q in (('estilo', 'el estilo'), ('tipo_hook', 'el gancho de tipo')):
        if d in gan: P.append(f"Usar más {q} {' y '.join(nom(d, o) for o in gan[d])}.")
        if len(R[d]) > 2 and R[d][-1]['n'] >= MIN_N and R[d][-1]['x'] < .7: P.append(f"Bajar {q} {nom(d, R[d][-1]['op'])} (×{n(R[d][-1]['x'])}).")
    ret = [x['retencion'] for x in L if x.get('retencion')]
    if ret and sum(ret) / len(ret) < .4: P.append('La gente se va temprano: ganchos más cortos y la respuesta antes de la mitad.')
    if len(L) < 8: P.append('Son pocos reels: tomarlo como indicio y seguir probando parejo.')
    T += ['', '## Qué cambia la semana que viene', ''] + [f'- {p}' for p in P or ['Nada se destacó: se sigue rotando parejo.']] + ['', 'El guionista toma esto solo: cerca del 70% va a lo que ganó y el 30% a pruebas nuevas.', '']
    ap = {'semana': fin, 'ganan': gan, 'pistas': P + [f"Ganchos que mejor anduvieron (copiar el mecanismo, no el texto): {' / '.join(str(x['hook']) for x in orden[:3])}."] + ([f"Ganchos que no anduvieron: {' / '.join(str(x['hook']) for x in orden[-2:])}."] if len(orden) > 5 else [])}
    return '\n'.join(T), ap


def main():
    fin = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] else dt.datetime.now(ART).date(); ini = fin - dt.timedelta(days=7)
    L = bajar(ini.isoformat(), fin.isoformat()); M = J('state/metricas.json', {}) or {}; M[fin.isoformat()] = L; guardar('state/metricas.json', dict(sorted(M.items())[-26:]))
    ia = [x for x in L if x['motor'] == 'ia']; print(len(L), 'reels medidos,', len(ia), 'del motor IA')
    if not ia: print('sin reels del motor IA esta semana: no hay informe'); return
    R, prom = resumir(ia); txt, ap = informe(ia, R, prom, fin.isoformat()); os.makedirs(f'{ROOT}/reportes', exist_ok=True)
    open(f'{ROOT}/reportes/semana-{fin}.md', 'w', encoding='utf-8').write(txt); guardar('state/aprendizaje.json', ap); print(txt)


if __name__ == '__main__': main()
