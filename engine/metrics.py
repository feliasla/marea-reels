"""Pull Reels insights for posts of the last 10 days -> state/metrics.json (avg views per source video)."""
import os, sys, json, glob, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
from ig import insights

def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def main():
    cut = (dt.date.today() - dt.timedelta(days=10)).isoformat()
    per, posts = {}, []
    for p in sorted(glob.glob(f'{ROOT}/state/queue/*.json')):
        if os.path.basename(p)[:10] < cut: continue
        Q = json.load(open(p))
        for it in Q['items']:
            if it.get('media_id'):
                m = insights(it['media_id'])
                sp = J(f'{ROOT}/library/{it["id"]}/spec.json', {}); w = J(f'{ROOT}/library/{it["id"]}/words.json', [])
                dur = (w[-1][2] if w else 25) / float((it.get('variant') or {}).get('speed', 1)) + 1.5
                if isinstance(m.get('ig_reels_avg_watch_time'), (int, float)): m['retencion'] = round(min(1.0, m['ig_reels_avg_watch_time'] / 1000 / dur), 3)
                tags = {k: sp.get(k) for k in ('estilo', 'voz', 'formato', 'producto', 'rol', 'apertura', 'ritmo', 'herramienta', 'familia', 'ficha')}
                tags['herramienta'] = it.get('herramienta') or sp.get('herramienta') or 'motor'   # la que de verdad renderizó
                tags['ficha'] = it.get('ficha') or 'motor'; tags['familia'] = it.get('familia') or 'motor'   # laboratorio de formatos
                if tags['herramienta'] != 'motor': tags.update(estilo=None, apertura=None, ritmo=None)   # esas dimensiones son del motor
                if tags['ficha'] != 'motor' and sp.get('estilo_lab'): tags['estilo'] = sp['estilo_lab']   # estilo propio de la ficha (curiosidad-2D)
                try:                                                                 # guion × visual (cruces) y cierre compartir/venta
                    sys.path.insert(0, f'{ROOT}/formatos'); import cruces
                    tags.update(cruces.tags({**sp, 'ficha': tags['ficha'], 'visual': it.get('visual') or sp.get('visual')}))
                except Exception as e: print('cruces.tags', e)
                posts.append({'date': Q['date'], 'time': it['time'], 'id': it['id'], 'kind': it['kind'], 'variant': it.get('variant'), **tags, **m})
                if isinstance(m.get('views'), (int, float)): per.setdefault(it['id'], []).append(m['views'])
        json.dump(Q, open(p, 'w'), ensure_ascii=False, indent=1)
    out = {k: {'avg_views': sum(v) / len(v), 'n': len(v), 'max': max(v)} for k, v in per.items()}
    json.dump(out, open(f'{ROOT}/state/metrics.json', 'w'), indent=1)
    json.dump(posts, open(f'{ROOT}/state/posts_last10d.json', 'w'), ensure_ascii=False, indent=1)
    # ranking público SIN números (para que el guionista aprenda qué funciona): tercios por promedio de vistas
    ids = sorted(out, key=lambda k: -out[k]['avg_views']); n = len(ids)
    def info(k):
        sp = {}
        try: sp = json.load(open(f'{ROOT}/library/{k}/spec.json'))
        except Exception: pass
        return {'id': k, 'title': sp.get('title'), 'hook': (sp.get('voice_text') or '').split('.')[0][:120], 'hipotesis': sp.get('hipotesis')}
    rk = {'actualizado': dt.date.today().isoformat(), 'nota': 'ordenado de mejor a peor por vistas promedio; sin números',
          'arriba': [info(k) for k in ids[:max(1, n // 3)]], 'medio': [info(k) for k in ids[n // 3: 2 * n // 3]], 'abajo': [info(k) for k in ids[2 * n // 3:]] if n > 2 else []}
    json.dump(rk, open(f'{ROOT}/state/ranking.json', 'w'), ensure_ascii=False, indent=1)
    print(len(posts), 'posts medidos')
    try:
        import mix; mix.update()
    except Exception as e: print('no se pudo actualizar el reparto de pruebas:', e)

if __name__ == '__main__':
    main()
