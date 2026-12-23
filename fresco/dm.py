"""'Comentá QUIERO' → DM automático con el link de FRESCO + respuesta pública corta.

Mira los comentarios de los reels de @fresco.argentina publicados en los últimos 7 días (Instagram deja responder en
privado hasta 7 días después). A cada comentario con alguna palabra de fresco/dm.json le manda UNA sola vez el DM.
Guarda solo los ids de comentario ya respondidos (fresco/dm_enviados.json). Corre en cada turno de fresco.yml.
Permisos del token: instagram_manage_comments + instagram_manage_messages.
"""
import os, re, sys, json, random, unicodedata, datetime as dt
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'engine'))
from ig import _req, G
CFG = json.load(open(os.path.join(AQUI, 'dm.json'), encoding='utf-8'))
HECHOS = os.path.join(AQUI, 'dm_enviados.json')


def norm(t): return ''.join(c for c in unicodedata.normalize('NFD', t or '') if unicodedata.category(c) != 'Mn').lower()


def pide(texto):
    t = norm(texto)
    return any(re.search(r'\b%s\b' % re.escape(norm(p)), t) for p in CFG['palabras'])


def main():
    tok = os.environ.get('FRESCO_IG_TOKEN', '').strip()
    if not CFG.get('activo'): print('dm: apagado (fresco/dm.json → activo)'); return
    if not tok: print('dm: sin token'); return
    import publicar
    pid, ptok, ig_id = publicar.pagina(tok)
    hechos = set(json.load(open(HECHOS))) if os.path.exists(HECHOS) else set()
    lim = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)
    reels = {}
    for p in json.load(open(os.path.join(AQUI, 'publicados.json'), encoding='utf-8')):
        mid = str((p.get('redes') or {}).get('instagram') or '')
        if mid.isdigit() and dt.datetime.fromisoformat(p['fecha']) > lim - dt.timedelta(days=1): reels[mid] = p.get('reciclado_de') or p.get('id')
    enviados = 0
    PR = os.path.join(AQUI, 'dm_por_reel.json')
    por = json.load(open(PR)) if os.path.exists(PR) else {}
    for mid, rid in reels.items():
        if enviados >= CFG.get('max_por_corrida', 40): break
        try: d = _req(f'{G}/{mid}/comments?fields=id,text,timestamp&limit=100&access_token={tok}')
        except Exception as e: print('comentarios', mid, str(e)[:150]); continue
        for c in d.get('data', []):
            if c['id'] in hechos or not pide(c.get('text')): continue
            ts = dt.datetime.fromisoformat((c.get('timestamp') or '1970-01-01T00:00:00+0000').replace('+0000', '+00:00'))
            if ts < lim: continue
            try:
                _req(f'{G}/{pid}/messages?access_token={ptok}', raw=json.dumps({'recipient': {'comment_id': c['id']},
                     'message': {'text': CFG['dm'].format(link=CFG['link'] + f'?utm_source=instagram&utm_medium=dm&utm_campaign=organico&utm_content={rid}')}}).encode(), headers={'Content-Type': 'application/json'})
            except Exception as e:
                print('dm', c['id'][-6:], str(e)[:200]); continue
            hechos.add(c['id']); enviados += 1; por[rid] = por.get(rid, 0) + 1
            try: _req(f'{G}/{c["id"]}/replies', {'message': random.choice(CFG['respuesta_publica']), 'access_token': tok})
            except Exception as e: print('respuesta pública', str(e)[:150])
    json.dump(sorted(hechos)[-5000:], open(HECHOS, 'w'))
    json.dump(por, open(PR, 'w'), ensure_ascii=False, indent=1)
    print(f'dm: {enviados} DMs enviados')


if __name__ == '__main__':
    main()
