"""Reseñas REALES de las publicaciones de Mercado Libre de Marea -> state/resenas.json (para el formato/estilo "reseña").
Solo se usan tal cual las dejaron los compradores (4–5 estrellas, con texto), sin nombres. Nunca se inventan ni se editan
(se pueden acortar con "…" si son largas). Corre los lunes (workflow `resenas`).
"""
import os, sys, json, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import sales
from sales import _get


def main():
    tok = sales.ml_token()
    if not tok: print('faltan secretos de Mercado Libre'); return
    h = {'Authorization': f'Bearer {tok["access_token"]}'}
    seller = tok.get('user_id') or _get('https://api.mercadolibre.com/users/me', h)[0]['id']
    ids, off = [], 0
    while True:
        d, _ = _get(f'https://api.mercadolibre.com/users/{seller}/items/search?status=active&limit=50&offset={off}', h)
        ids += d.get('results', []); off += 50
        if off >= d.get('paging', {}).get('total', 0) or off >= 500: break
    out, vistos = [], set()
    for iid in ids:
        try:
            it, _ = _get(f'https://api.mercadolibre.com/items/{iid}?attributes=title', h)
            rv, _ = _get(f'https://api.mercadolibre.com/reviews/item/{iid}?limit=50', h)
        except RuntimeError as e:
            print('no pude leer', iid, str(e)[:80]); continue
        prod = sales.product_of(it.get('title'))
        for r in rv.get('reviews', []):
            txt = ' '.join((r.get('content') or '').split())
            if (r.get('rate') or 0) < 4 or len(txt) < 12 or txt.lower() in vistos: continue
            vistos.add(txt.lower())
            out.append({'producto': prod, 'estrellas': r.get('rate'), 'titulo': (r.get('title') or '').strip(), 'texto': txt,
                        'fecha': (r.get('date_created') or '')[:10], 'item': iid})
    out.sort(key=lambda x: x['fecha'], reverse=True)
    json.dump({'actualizado': dt.date.today().isoformat(), 'nota': 'reseñas reales de Mercado Libre, sin nombres; no editar el texto', 'resenas': out},
              open(f'{ROOT}/state/resenas.json', 'w'), ensure_ascii=False, indent=1)
    print(len(ids), 'publicaciones,', len(out), 'reseñas útiles')


if __name__ == '__main__':
    main()
