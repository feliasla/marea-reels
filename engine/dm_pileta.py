"""'Comentá PILETA' → link de Mercado Libre por DM (respuesta privada de Instagram) + respuesta pública corta.

Mira los comentarios de nuestros reels publicados en los últimos 7 días (Instagram deja responder en privado hasta 7 días
después del comentario). A cada comentario con la palabra (config/dm.json) le manda UNA sola vez el link del producto de
ese reel (o el de la tienda). Guarda solo los ids de comentario ya respondidos (state/dm_enviados.json, en el vault).
No guarda nombres ni textos. Corre en cada turno del workflow publicar-reel.
Permisos del token: instagram_manage_comments + instagram_manage_messages (Instagram API con Facebook Login).
"""
import os, re, sys, json, glob, random, unicodedata, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
from ig import _req, G, ig_user_id

CFG = json.load(open(f'{ROOT}/config/dm.json'))
HECHOS = f'{ROOT}/state/dm_enviados.json'
NOMBRE = {'soak': 'el Soak N Splash', 'jirafa': 'la Jirafa', 'ballena': 'la Ballena', 'rip': 'la Rip Curve', 'parque': 'el Parque acuático'}


def sin_tildes(t): return ''.join(c for c in unicodedata.normalize('NFD', t or '') if unicodedata.category(c) != 'Mn').lower()


def pide(texto):
    return re.search(r'\b%s\b' % re.escape(sin_tildes(CFG['palabra'])), sin_tildes(texto)) is not None


def pagina(tok, ig_id):
    """Página de Facebook conectada a la cuenta de Instagram (los DMs salen desde la página) y su token."""
    d = _req(f'{G}/me/accounts?fields=id,access_token,instagram_business_account&limit=100&access_token={tok}')
    for p in d.get('data', []):
        if (p.get('instagram_business_account') or {}).get('id') == ig_id: return p['id'], p['access_token']
    raise RuntimeError('no encontré la página de Facebook conectada a la cuenta de Instagram')


def reels_recientes(dias=7):
    cut = (dt.date.today() - dt.timedelta(days=dias + 1)).isoformat(); out = []
    for p in sorted(glob.glob(f'{ROOT}/state/queue/*.json')):
        if os.path.basename(p)[:10] < cut: continue
        for it in json.load(open(p)).get('items', []):
            if it.get('media_id'): out.append((it['media_id'], it.get('producto')))
    return out


def main():
    tok = os.environ.get('IG_TOKEN')
    if not CFG.get('activo'): print('dm_pileta: apagado (config/dm.json → activo)'); return
    if not tok: print('dm_pileta: sin IG_TOKEN'); return
    hechos = set(json.load(open(HECHOS))) if os.path.exists(HECHOS) else set()
    ig_id = ig_user_id(tok); pid, ptok = pagina(tok, ig_id)
    lim = (dt.datetime.utcnow() - dt.timedelta(days=7)).isoformat()
    enviados = 0
    for mid, prod in reels_recientes():
        if enviados >= CFG.get('max_por_corrida', 30): break
        try: d = _req(f'{G}/{mid}/comments?fields=id,text,timestamp&limit=100&access_token={tok}')
        except Exception as e: print('comentarios', mid, str(e)[:120]); continue
        for c in d.get('data', []):
            if c['id'] in hechos or not pide(c.get('text')) or (c.get('timestamp') or '') < lim: continue
            link = CFG['links'].get(prod) or CFG.get('link_tienda')
            if not link: print('dm_pileta: falta el link (config/dm.json)'); return
            que = NOMBRE.get(prod, 'Marea') if CFG['links'].get(prod) else 'la tienda de Marea'
            try:
                _req(f'{G}/{pid}/messages?access_token={ptok}', raw=json.dumps({'recipient': {'comment_id': c['id']},
                     'message': {'text': CFG['dm'].format(que=que, link=link)}}).encode(), headers={'Content-Type': 'application/json'})
            except Exception as e:
                print('dm', c['id'][-6:], str(e)[:200]); continue
            hechos.add(c['id']); enviados += 1
            try: _req(f'{G}/{c["id"]}/replies', {'message': random.choice(CFG['respuesta_publica']), 'access_token': tok})
            except Exception as e: print('respuesta pública', str(e)[:120])
    json.dump(sorted(hechos)[-5000:], open(HECHOS, 'w'))
    print(f'dm_pileta: {enviados} DMs enviados')


if __name__ == '__main__':
    main()
