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

def publish_reel(path, caption, ig_id=None, token=None, thumb_ms=None):
    ig_id = ig_id or os.environ['IG_USER_ID']; token = token or os.environ['IG_TOKEN']
    params = {'media_type': 'REELS', 'upload_type': 'resumable', 'caption': caption, 'share_to_feed': 'true', 'access_token': token}
    if thumb_ms is not None: params['thumb_offset'] = str(int(thumb_ms))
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
    ig_id = ig_id or os.environ['IG_USER_ID']; token = token or os.environ['IG_TOKEN']
    return _req(f'{G}/{ig_id}/content_publishing_limit?fields=quota_usage,config&access_token={token}')

def insights(media_id, token=None):
    token = token or os.environ['IG_TOKEN']
    out = {}
    try:
        d = _req(f'{G}/{media_id}/insights?metric=views,reach,likes,comments,shares,saved&access_token={token}')
        for m in d.get('data', []): out[m['name']] = (m.get('values') or [{}])[0].get('value', m.get('total_value', {}).get('value'))
    except RuntimeError as e:
        out['error'] = str(e)[:200]
    return out
