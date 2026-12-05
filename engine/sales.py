"""Ventas para el reporte: Mercado Libre (prioridad) y la web (Shopify).

Mercado Libre — secretos ML_CLIENT_ID, ML_CLIENT_SECRET y ML_REFRESH_TOKEN (el primero, una sola vez).
  ML rota el refresh token en cada uso: el nuevo se guarda encriptado en state/ml_token.json (vault.py).
Web (Shopify) — secretos SHOPIFY_STORE (tienda.myshopify.com) y SHOPIFY_TOKEN (Admin API, permiso read_orders).
Sin secretos, devuelve {'ok': False, 'motivo': ...} y el reporte lo dice en vez de inventar.
"""
import os, json, urllib.request, urllib.parse, urllib.error, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = dt.timezone(dt.timedelta(hours=-3))
TOKEN_FILE = f'{ROOT}/state/ml_token.json'
PRODUCTS = [('jirafa', 'Jirafa'), ('ballena', 'Ballena'), ('parque', 'Parque'), ('rip', 'Rip Curve'), ('curve', 'Rip Curve'),
            ('soak', 'Soak N Splash'), ('splash', 'Soak N Splash')]


def product_of(title):
    t = (title or '').lower()
    for k, name in PRODUCTS:
        if k in t: return name
    return 'Otro'


def _get(url, headers=None, data=None):
    req = urllib.request.Request(url, data=data, headers=dict({'User-Agent': 'marea-reels', 'Accept': 'application/json'}, **(headers or {})))
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read()), r.headers
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{e.code} {url.split("?")[0]}: {e.read().decode(errors="replace")[:300]}')


# ---------------- Mercado Libre ----------------

def ml_token():
    cid, sec = os.environ.get('ML_CLIENT_ID'), os.environ.get('ML_CLIENT_SECRET')
    if not (cid and sec): return None
    saved = {}
    try: saved = json.load(open(TOKEN_FILE))
    except Exception: pass
    refresh = saved.get('refresh_token') or os.environ.get('ML_REFRESH_TOKEN')
    if not refresh: return None
    body = urllib.parse.urlencode({'grant_type': 'refresh_token', 'client_id': cid, 'client_secret': sec, 'refresh_token': refresh}).encode()
    try:
        tok, _ = _get('https://api.mercadolibre.com/oauth/token', {'Content-Type': 'application/x-www-form-urlencoded'}, body)
    except RuntimeError as e:
        # el guardado pudo quedar viejo: probar una vez con el del secreto
        if saved.get('refresh_token') and os.environ.get('ML_REFRESH_TOKEN') and os.environ['ML_REFRESH_TOKEN'] != refresh:
            body = urllib.parse.urlencode({'grant_type': 'refresh_token', 'client_id': cid, 'client_secret': sec, 'refresh_token': os.environ['ML_REFRESH_TOKEN']}).encode()
            tok, _ = _get('https://api.mercadolibre.com/oauth/token', {'Content-Type': 'application/x-www-form-urlencoded'}, body)
        else: raise
    json.dump({'refresh_token': tok['refresh_token'], 'user_id': tok.get('user_id'), 'at': dt.datetime.now(ART).isoformat(timespec='minutes')}, open(TOKEN_FILE, 'w'))
    return tok


def ml_orders(start, end):
    """Órdenes pagadas de ML entre start y end (datetimes con zona). -> lista normalizada."""
    tok = ml_token()
    if not tok: return {'ok': False, 'motivo': 'faltan los secretos ML_CLIENT_ID / ML_CLIENT_SECRET / ML_REFRESH_TOKEN'}
    h = {'Authorization': f'Bearer {tok["access_token"]}'}
    seller = tok.get('user_id') or _get('https://api.mercadolibre.com/users/me', h)[0]['id']
    out, offset = [], 0
    while True:
        q = urllib.parse.urlencode({'seller': seller, 'order.status': 'paid', 'sort': 'date_asc', 'limit': 50, 'offset': offset,
                                    'order.date_created.from': start.strftime('%Y-%m-%dT%H:%M:%S.000%z')[:-2] + ':00',
                                    'order.date_created.to': end.strftime('%Y-%m-%dT%H:%M:%S.000%z')[:-2] + ':00'})
        d, _ = _get(f'https://api.mercadolibre.com/orders/search?{q}', h)
        for o in d.get('results', []):
            ship = (o.get('shipping') or {}).get('logistic_type') or ''
            for it in o.get('order_items', []):
                out.append({'canal': 'ML', 'fecha': o['date_created'][:10], 'hora': o['date_created'][11:16], 'orden': o['id'],
                            'producto': product_of(it['item'].get('title')), 'titulo': it['item'].get('title'),
                            'unidades': it.get('quantity', 1), 'monto': float(it.get('unit_price', 0)) * it.get('quantity', 1),
                            'flex': ship == 'self_service'})
        offset += 50
        if offset >= d.get('paging', {}).get('total', 0) or offset >= 1000: break
    return {'ok': True, 'items': out}


# ---------------- Web (Shopify) ----------------

def web_orders(start, end):
    store, token = os.environ.get('SHOPIFY_STORE'), os.environ.get('SHOPIFY_TOKEN')
    if not (store and token): return {'ok': False, 'motivo': 'faltan los secretos SHOPIFY_STORE / SHOPIFY_TOKEN'}
    store = store.replace('https://', '').strip('/')
    q = urllib.parse.urlencode({'status': 'any', 'financial_status': 'paid', 'limit': 250, 'created_at_min': start.isoformat(), 'created_at_max': end.isoformat(),
                                'fields': 'id,created_at,line_items,cancelled_at'})
    url = f'https://{store}/admin/api/2025-10/orders.json?{q}'; out = []
    for _ in range(20):
        d, hd = _get(url, {'X-Shopify-Access-Token': token})
        for o in d.get('orders', []):
            if o.get('cancelled_at'): continue
            c = dt.datetime.fromisoformat(o['created_at']).astimezone(ART)
            for it in o.get('line_items', []):
                out.append({'canal': 'Web', 'fecha': c.date().isoformat(), 'hora': c.strftime('%H:%M'), 'orden': o['id'],
                            'producto': product_of(it.get('title')), 'titulo': it.get('title'), 'unidades': it.get('quantity', 1),
                            'monto': float(it.get('price', 0)) * it.get('quantity', 1), 'flex': False})
        link = hd.get('Link') or ''
        nxt = [p.split(';')[0].strip(' <>') for p in link.split(',') if 'rel="next"' in p]
        if not nxt: break
        url = nxt[0]
    return {'ok': True, 'items': out}
