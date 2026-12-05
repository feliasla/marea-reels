"""Cliente mínimo de la API de Buffer (GraphQL en api.buffer.com + subidas en uploads.buffer.com).

Docs: https://developers.buffer.com  ·  Env: BUFFER_API_KEY (clave personal, con assets:write y assets:read)
Plan gratis: 150 pedidos cada 15 min, 600 por día, 1.000 por canal cada 30 días. Este cliente cuenta lo que gasta.
"""
import os, json, time, base64, urllib.request, urllib.error

API = 'https://api.buffer.com'
UPLOADS = 'https://uploads.buffer.com/uploads'
CALLS = {'graphql': 0, 'upload': 0}
LAST_RATE = {}


class BufferError(RuntimeError):
    pass


def _key():
    k = os.environ.get('BUFFER_API_KEY', '').strip()
    if not k: raise BufferError('falta BUFFER_API_KEY')
    return k


def _open(req, timeout=120):
    for intento in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                if r.headers.get('RateLimit'): LAST_RATE['RateLimit'] = r.headers.get_all('RateLimit')
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors='replace')[:600]
            if e.code == 429:
                wait = int(e.headers.get('Retry-After') or 60)
                if wait > 120 or intento == 2: raise BufferError(f'429 límite de Buffer, reintentar en {wait}s: {body}')
                time.sleep(wait); continue
            if e.code >= 500 and intento < 2: time.sleep(5 * (intento + 1)); continue
            raise BufferError(f'{e.code} {req.full_url}: {body}')
        except urllib.error.URLError as e:
            if intento == 2: raise BufferError(f'red: {e}')
            time.sleep(5)


def gql(query, variables=None):
    body = json.dumps({'query': query, 'variables': variables or {}}).encode()
    req = urllib.request.Request(API, data=body, method='POST', headers={
        'Authorization': f'Bearer {_key()}', 'Content-Type': 'application/json', 'User-Agent': 'marea-reels'})
    CALLS['graphql'] += 1
    _, raw = _open(req)
    d = json.loads(raw)
    if d.get('errors'): raise BufferError('GraphQL: ' + '; '.join(e.get('message', '') for e in d['errors'])[:600])
    return d['data']


# ---------- lectura ----------

def organizations():
    return gql('query { account { organizations { id name } } }')['account']['organizations']


def channels(org_id):
    q = '''query($o: OrganizationId!) { channels(input: {organizationId: $o}) {
             id name displayName service type isQueuePaused isDisconnected externalLink } }'''
    return gql(q, {'o': org_id})['channels']


def discover():
    """-> {'org': id, 'tiktok': {...}, 'youtube': {...}} (primer canal conectado de cada servicio)."""
    org_id = os.environ.get('BUFFER_ORG_ID')
    orgs = [{'id': org_id}] if org_id else organizations()
    out = {}
    for o in orgs:
        for c in channels(o['id']):
            if c['service'] in ('tiktok', 'youtube') and c['service'] not in out and not c.get('isDisconnected'):
                out[c['service']] = c; out.setdefault('org', o['id'])
    return out


def posts(org_id, channel_ids, status, first=50, since=None, metrics=False, max_pages=4):
    """Lista posts de los canales con los estados pedidos (scheduled, sent, error, ...)."""
    sel = 'id status dueAt sentAt channelId channelService text externalLink error { message }'
    if metrics: sel += ' metrics { type value unit } metricsUpdatedAt'
    q = '''query($o: OrganizationId!, $f: PostsFiltersInput, $n: Int, $a: String) {
             posts(first: $n, after: $a, input: {organizationId: $o, filter: $f, sort: [{field: dueAt, direction: asc}]}) {
               edges { node { %s } } pageInfo { hasNextPage endCursor } } }''' % sel
    f = {'channelIds': channel_ids, 'status': status}
    if since: f['dueAt'] = {'start': since}
    out, after = [], None
    for _ in range(max_pages):
        d = gql(q, {'o': org_id, 'f': f, 'n': first, 'a': after})['posts']
        out += [e['node'] for e in d['edges']]
        if not d['pageInfo']['hasNextPage']: break
        after = d['pageInfo']['endCursor']
    return out


def daily_limits(channel_ids, date_iso):
    q = '''query($c: [ChannelId!]!, $d: DateTime) { dailyPostingLimits(input: {channelIds: $c, date: $d}) {
             channelId isAtLimit limit scheduled sent } }'''
    return {x['channelId']: x for x in gql(q, {'c': channel_ids, 'd': date_iso})['dailyPostingLimits']}


# ---------- escritura ----------

def upload_video(path, org_id):
    """Sube un mp4 (<100 MB) en un solo pedido tus. Devuelve el asset (id, status, ...)."""
    size = os.path.getsize(path)
    if size > 100 * 1024 * 1024: raise BufferError(f'{path}: {size} bytes, más de 100 MB')
    b64 = lambda s: base64.b64encode(s.encode()).decode()
    meta = f'filename {b64(os.path.basename(path))},organizationId {b64(org_id)}'
    req = urllib.request.Request(UPLOADS, data=open(path, 'rb').read(), method='POST', headers={
        'Authorization': f'Bearer {_key()}', 'Tus-Resumable': '1.0.0', 'Content-Type': 'application/offset+octet-stream',
        'Upload-Length': str(size), 'Upload-Metadata': meta, 'User-Agent': 'marea-reels'})
    CALLS['upload'] += 1
    _, raw = _open(req, timeout=600)
    asset = json.loads(raw or b'{}')
    if not asset.get('id'): raise BufferError(f'subida sin id: {raw[:300]!r}')
    if asset.get('status') == 'processing': wait_assets(org_id, [asset['id']])
    return asset


def wait_assets(org_id, ids, max_wait=300):
    q = 'query($o: OrganizationId!, $i: [AssetId!]) { assets(input: {organizationId: $o, ids: $i}) { edges { node { id status } } } }'
    delay, t0 = 5, time.time()
    while time.time() - t0 < max_wait:
        time.sleep(delay)
        st = {e['node']['id']: e['node']['status'] for e in gql(q, {'o': org_id, 'i': ids})['assets']['edges']}
        if any(v == 'failed' for v in st.values()): raise BufferError(f'asset falló: {st}')
        if st and all(v == 'ready' for v in st.values()): return st
        delay = min(60, delay * 2)
    raise BufferError('timeout esperando el asset')


def create_post(channel_id, text, due_at_iso, asset_id, metadata=None, thumb_ms=None):
    """Post programado a una hora exacta (customScheduled). Devuelve {'id','dueAt','status'}."""
    video = {'id': asset_id}
    if thumb_ms is not None: video['metadata'] = {'thumbnailOffset': int(thumb_ms)}
    inp = {'text': text, 'channelId': channel_id, 'schedulingType': 'automatic', 'mode': 'customScheduled',
           'dueAt': due_at_iso, 'assets': [{'video': video}]}
    if metadata: inp['metadata'] = metadata
    q = '''mutation($i: CreatePostInput!) { createPost(input: $i) {
             ... on PostActionSuccess { post { id dueAt status } }
             ... on MutationError { message } } }'''
    r = gql(q, {'i': inp})['createPost']
    if 'post' not in r: raise BufferError('createPost: ' + r.get('message', str(r)))
    return r['post']


if __name__ == '__main__':
    # python engine/buffer.py  -> muestra organización y canales (sirve para probar la clave)
    d = discover()
    print(json.dumps({k: (v if k == 'org' else {x: v.get(x) for x in ('id', 'displayName', 'name', 'isQueuePaused')}) for k, v in d.items()}, ensure_ascii=False, indent=1))
    print('pedidos usados:', CALLS, LAST_RATE)
