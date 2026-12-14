"""Comentarios y preguntas REALES -> state/comentarios.json (para la familia "respuesta a comentarios").

Fuentes: comentarios de nuestros reels de Instagram (últimos 30 días) y preguntas de compradores en las publicaciones
de Mercado Libre (con la respuesta que dio Marea, que es lo único que se puede afirmar).
Sin nombres de usuario, sin teléfonos ni mails. Nunca se inventa ni se edita un comentario (solo se acorta con "…").
Corre con el workflow `formatos` (y los lunes con `resenas`).
"""
import os, re, sys, json, glob, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
OUT = f'{ROOT}/state/comentarios.json'
PREG = re.compile(r'\?|^(cu[aá]nto|cu[aá]l|c[oó]mo|d[oó]nde|tiene|trae|sirve|se puede|viene|es |hacen|hay|para qu[eé]|qu[eé])', re.I)
PII = re.compile(r'@\w+|https?://\S+|\b\d{6,}\b|\S+@\S+\.\w+', re.I)


def limpio(t):
    t = ' '.join((t or '').split())
    t = PII.sub('', t).strip(' ,.-')
    return (t[:137] + '…') if len(t) > 140 else t


def ig():
    tok = os.environ.get('IG_TOKEN')
    if not tok: return []
    from ig import _req, G
    ids = []
    cut = (dt.date.today() - dt.timedelta(days=30)).isoformat()
    for p in sorted(glob.glob(f'{ROOT}/state/queue/*.json')):
        if os.path.basename(p)[:10] < cut: continue
        for it in json.load(open(p)).get('items', []):
            if it.get('media_id'): ids.append((it['media_id'], it.get('producto')))
    out = []
    for mid, prod in ids[-150:]:
        try: d = _req(f'{G}/{mid}/comments?fields=text,timestamp,like_count&limit=50&access_token={tok}')
        except Exception as e: print('ig', mid, str(e)[:80]); continue
        for c in d.get('data', []):
            t = limpio(c.get('text'))
            if len(t) >= 8 and PREG.search(t):
                out.append({'fuente': 'instagram', 'texto': t, 'producto': prod, 'fecha': (c.get('timestamp') or '')[:10],
                            'likes': c.get('like_count', 0), 'respuesta': None})
    return out


def ml():
    import sales
    tok = sales.ml_token()
    if not tok: return []
    from sales import _get
    h = {'Authorization': f'Bearer {tok["access_token"]}'}
    seller = tok.get('user_id') or _get('https://api.mercadolibre.com/users/me', h)[0]['id']
    out, off = [], 0
    while off < 300:
        try: d, _ = _get(f'https://api.mercadolibre.com/questions/search?seller_id={seller}&api_version=4&sort_fields=date_created&sort_types=DESC&limit=50&offset={off}', h)
        except RuntimeError as e: print('ml', str(e)[:120]); break
        qs = d.get('questions', [])
        for q in qs:
            t = limpio(q.get('text')); a = limpio((q.get('answer') or {}).get('text'))
            if len(t) < 8: continue
            out.append({'fuente': 'mercadolibre', 'texto': t, 'item': q.get('item_id'), 'fecha': (q.get('date_created') or '')[:10],
                        'respuesta': a or None})
        off += 50
        if len(qs) < 50: break
    # producto por publicación
    tit = {}
    for x in out:
        iid = x.get('item')
        if iid and iid not in tit:
            try: tit[iid] = sales.product_of(_get(f'https://api.mercadolibre.com/items/{iid}?attributes=title', h)[0].get('title'))
            except Exception: tit[iid] = 'Otro'
        x['producto'] = tit.get(iid)
    return out


def main():
    prev = {}
    try: prev = json.load(open(OUT))
    except Exception: pass
    todos = (prev.get('comentarios') or [])
    vistos = {x['texto'].lower() for x in todos}
    for x in ig() + ml():
        if x['texto'].lower() not in vistos: vistos.add(x['texto'].lower()); todos.append(x)
    todos.sort(key=lambda x: x.get('fecha') or '', reverse=True)
    json.dump({'actualizado': dt.date.today().isoformat(), 'nota': 'comentarios y preguntas reales, sin usuarios; no editar el texto; '
               'usados = ya respondidos en un video', 'comentarios': todos[:400], 'usados': prev.get('usados', [])},
              open(OUT, 'w'), ensure_ascii=False, indent=1)
    print(len(todos), 'comentarios/preguntas reales')
    for x in todos[:25]: print('-', x['fuente'], x.get('producto'), '|', x['texto'], '|', (x.get('respuesta') or '')[:100])


if __name__ == '__main__':
    main()
