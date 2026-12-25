"""Instagram Reels publishing (Instagram API with Facebook Login, resumable upload)."""
import os, json, time, urllib.request, urllib.parse

V = 'v25.0'
G = f'https://graph.facebook.com/{V}'

def _req(url, data=None, headers=None, method=None, raw=None):
    if data is not None: raw = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=raw, headers=headers or {}, method=method or ('POST' if raw is not None else 'GET'))
    try:
        with urllib.request.urlopen(req, timeout=300) as r: return json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{e.code} {url.split("?")[0]}: {e.read().decode()[:500]}')

def find_ig_id(token):
    """Instagram business account linked to the token's Pages (prefers a Page named Marea)."""
    d = _req(f'{G}/me/accounts?fields=name,instagram_business_account{{id,username}}&limit=100&access_token={token}')
    cands = [(p.get('name', ''), p['instagram_business_account']) for p in d.get('data', []) if p.get('instagram_business_account')]
    if not cands: raise RuntimeError('el token no ve ninguna página con Instagram conectado')
    for name, ig in cands:
        if 'marea' in name.lower() or 'marea' in ig.get('username', '').lower(): return ig['id']
    return cands[0][1]['id']

def ig_user_id(token):
    return os.environ.get('IG_USER_ID') or find_ig_id(token)

def publish_reel(path, caption, ig_id=None, token=None, thumb_ms=None, extra=None):
    token = token or os.environ['IG_TOKEN']; ig_id = ig_id or ig_user_id(token)
    params = {'media_type': 'REELS', 'upload_type': 'resumable', 'caption': caption, 'share_to_feed': 'false', 'access_token': token}
    if thumb_ms is not None: params['thumb_offset'] = str(int(thumb_ms))
    params.update(extra or {})   # opcional; Marea no lo usa
    cid = _req(f'{G}/{ig_id}/media', params)['id']
    size = os.path.getsize(path)
    up = _req(f'https://rupload.facebook.com/ig-api-upload/{V}/{cid}', raw=open(path, 'rb').read(),
              headers={'Authorization': f'OAuth {token}', 'offset': '0', 'file_size': str(size)})
    if not up.get('success'): raise RuntimeError(f'upload falló: {up}')
    for _ in range(20):
        st = _req(f'{G}/{cid}?fields=status_code,status&access_token={token}')
        if st.get('status_code') == 'FINISHED': break
        if st.get('status_code') in ('ERROR', 'EXPIRED'): raise RuntimeError(f'container {st}')
        time.sleep(30)
    else:
        raise RuntimeError('timeout procesando el video')
    mid = _req(f'{G}/{ig_id}/media_publish', {'creation_id': cid, 'access_token': token})['id']
    return mid

def quota(ig_id=None, token=None):
    token = token or os.environ['IG_TOKEN']; ig_id = ig_id or ig_user_id(token)
    return _req(f'{G}/{ig_id}/content_publishing_limit?fields=quota_usage,config&access_token={token}')

BASE = ['views', 'reach', 'likes', 'comments', 'shares', 'saved']
EXTRA = ['ig_reels_avg_watch_time', 'follows', 'profile_visits']   # retención y seguidores/visitas al perfil (si la API los da para reels)
_NO = set()

def insights(media_id, token=None):
    token = token or os.environ['IG_TOKEN']
    out = {}
    for grupo in (BASE, [m for m in EXTRA if m not in _NO]):
        while grupo:
            try:
                d = _req(f'{G}/{media_id}/insights?metric={",".join(grupo)}&access_token={token}')
                for m in d.get('data', []): out[m['name']] = (m.get('values') or [{}])[0].get('value', m.get('total_value', {}).get('value'))
                break
            except RuntimeError as e:
                msg = str(e); bad = [m for m in grupo if m in msg]
                if grupo is BASE or not bad:
                    if grupo is BASE: out['error'] = msg[:200]
                    break
                _NO.update(bad); grupo = [m for m in grupo if m not in bad]     # métrica no soportada: se saca y se reintenta
    return out
