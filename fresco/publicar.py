"""Publica el próximo reel de FRESCO de la cola (fresco/cola/<id>.mp4 + <id>.json).

Le quema los subtítulos (fresco/subs.py) y lo sube a:
  - Instagram @fresco.argentina (Reels, por API)          -> FRESCO_IG_TOKEN (+ FRESCO_IG_USER_ID opcional)
  - Facebook página Frescoarg (Reels de la página)          -> mismo token (+ FRESCO_PAGE_ID opcional)
  - TikTok y YouTube Shorts por Buffer (si hay canal)       -> BUFFER_API_KEY + FRESCO_BUFFER_TIKTOK / FRESCO_BUFFER_YOUTUBE
Cada red es independiente: si una falla, las otras salen igual y queda anotado en fresco/publicados.json.

uso: python fresco/publicar.py          (publica 1)
     python fresco/publicar.py check    (imprime cuántos hay en cola, para Actions)
     python fresco/publicar.py cuentas  (muestra qué páginas/IG ve el token, sin publicar)
"""
import os, sys, json, glob, time, datetime as dt, urllib.request, urllib.parse
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'engine')); sys.path.insert(0, AQUI)
import ig  # noqa: E402

COLA = os.path.join(AQUI, 'cola')
REG = os.path.join(AQUI, 'publicados.json')
G, V = ig.G, ig.V
DRY = os.environ.get('DRY_RUN', '0') == '1'
CTA = '\n\n🐾 FRESCO · manta refrescante para perros y gatos\nEnvío gratis a todo el país · 30% OFF llevando 2\nComprala en frescoarg.myshopify.com (link en la bio)'


def pendientes():
    p = sorted(glob.glob(os.path.join(COLA, '*.json')))
    try:                                   # fresco/primero.txt: id que tiene que salir antes que todos (forzar)
        prim = open(os.path.join(os.path.dirname(COLA), 'primero.txt')).read().strip()
        p.sort(key=lambda x: os.path.basename(x)[:-5] != prim)
    except Exception: pass
    return p


def token():
    # token propio de FRESCO; si no está cargado, prueba con el de Marea (sirve si su usuario del sistema
    # también tiene asignada la página Frescoarg y @fresco.argentina)
    return (os.environ.get('FRESCO_IG_TOKEN') or os.environ.get('IG_TOKEN') or '').strip()


def cuentas(tok):
    d = ig._req(f'{G}/me/accounts?fields=id,name,access_token,instagram_business_account{{id,username}}&limit=100&access_token={tok}')
    return d.get('data', [])


IG_FRESCO = os.environ.get('FRESCO_IG_USERNAME', 'fresco.argentina')


def pagina(tok):
    """(page_id, page_token, ig_id) de la página cuyo Instagram es EXACTAMENTE @fresco.argentina.
    Nunca elige otra cuenta (ojo: el IG de Marea antes se llamaba @frescoarg_)."""
    for p in cuentas(tok):
        igc = p.get('instagram_business_account') or {}
        if igc.get('username', '').lower() == IG_FRESCO and 'marea' not in p.get('name', '').lower():
            return p['id'], p.get('access_token', tok), igc['id']
    raise RuntimeError(f'el token no ve una página con el Instagram @{IG_FRESCO}; no publico nada')


def fb_reel(path, texto, pid, ptok):
    st = ig._req(f'{G}/{pid}/video_reels', {'upload_phase': 'start', 'access_token': ptok})
    vid = st['video_id']
    up = ig._req(f'https://rupload.facebook.com/video-upload/{V}/{vid}', raw=open(path, 'rb').read(),
                 headers={'Authorization': f'OAuth {ptok}', 'offset': '0', 'file_size': str(os.path.getsize(path))})
    if not up.get('success'): raise RuntimeError(f'subida FB falló: {up}')
    ig._req(f'{G}/{pid}/video_reels', {'upload_phase': 'finish', 'video_id': vid, 'video_state': 'PUBLISHED',
                                       'description': texto, 'access_token': ptok})
    return vid


def fb_source(path, pid, ptok, vid=None):
    """URL pública (CDN de Facebook) del video, para que Instagram lo baje con video_url.
    Si no hay un video ya subido a la página, lo sube sin publicar."""
    if not vid:
        import uuid
        b = uuid.uuid4().hex
        body = (f'--{b}\r\nContent-Disposition: form-data; name="published"\r\n\r\nfalse\r\n'
                f'--{b}\r\nContent-Disposition: form-data; name="access_token"\r\n\r\n{ptok}\r\n'
                f'--{b}\r\nContent-Disposition: form-data; name="source"; filename="v.mp4"\r\nContent-Type: video/mp4\r\n\r\n').encode() \
               + open(path, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
        vid = ig._req(f'https://graph-video.facebook.com/{V}/{pid}/videos', raw=body,
                      headers={'Content-Type': f'multipart/form-data; boundary={b}'})['id']
    for _ in range(20):
        src = ig._req(f'{G}/{vid}?fields=source&access_token={ptok}').get('source')
        if src: return src
        time.sleep(20)
    raise RuntimeError('Facebook no devolvió la URL del video')


def ig_por_url(url, texto, igid, tok):
    cid = ig._req(f'{G}/{igid}/media', {'media_type': 'REELS', 'video_url': url, 'caption': texto, 'is_ai_generated': 'true',
                                        'share_to_feed': 'true', 'access_token': tok})['id']
    for _ in range(20):
        st = ig._req(f'{G}/{cid}?fields=status_code,status&access_token={tok}')
        if st.get('status_code') == 'FINISHED': break
        if st.get('status_code') in ('ERROR', 'EXPIRED'): raise RuntimeError(f'container {st}')
        time.sleep(30)
    else:
        raise RuntimeError('timeout procesando el video')
    return ig._req(f'{G}/{igid}/media_publish', {'creation_id': cid, 'access_token': tok})['id']


def buffer_post(path, texto, titulo):
    canales = {k: os.environ.get(f'FRESCO_BUFFER_{k.upper()}', '').strip() for k in ('tiktok', 'youtube')}
    canales = {k: v for k, v in canales.items() if v}
    if not canales or not os.environ.get('BUFFER_API_KEY'): return {}
    import buffer as B
    org = os.environ.get('BUFFER_ORG_ID') or B.organizations()[0]['id']
    asset = B.upload_video(path, org)
    due = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=10)).isoformat(timespec='seconds').replace('+00:00', 'Z')
    out = {}
    for red, ch in canales.items():
        try:
            meta = {'youtube': {'title': titulo[:95], 'categoryId': '22'}} if red == 'youtube' else None
            out[red] = B.create_post(ch, texto, due, asset['id'], metadata=meta)['id']
        except Exception as e:
            out[red] = f'error: {str(e)[:200]}'
    return out


def publicar_uno():
    pend = pendientes()
    if not pend: print('cola vacía'); return
    js = pend[0]; g = json.load(open(js, encoding='utf-8'))
    mp4 = js[:-5] + '.mp4'
    final = os.path.join('/tmp', os.path.basename(mp4))
    try:
        if g.get('subs', True) is False:
            final = mp4                      # ya viene con subtítulos (videos del editor)
        else:
            import subs
            subs.quemar(mp4, g.get('lineas') or g.get('guion', ''), final)
    except Exception as e:
        print('subtítulos fallaron, sale sin subtítulos:', e); final = mp4
    texto = (g.get('caption') or g.get('titulo', 'FRESCO')).strip() + CTA
    reg = {'id': g.get('id', os.path.basename(js)[:-5]), 'titulo': g.get('titulo'), 'formato': g.get('formato'),
           'fecha': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'redes': {}}
    if DRY:
        print('DRY_RUN: no publico', final); return
    tok = token()
    try:
        pid, ptok, igid = pagina(tok)
    except Exception as e:
        hist = json.load(open(REG, encoding='utf-8')) if os.path.exists(REG) else []
        hist.append({**reg, 'redes': {'error_token': str(e)[:300]}})
        json.dump(hist, open(REG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('sin acceso a la página de FRESCO:', e); return
    solo = set(g.get('solo') or ['instagram', 'facebook', 'buffer'])
    if 'facebook' in solo:
        try: reg['redes']['facebook'] = fb_reel(final, texto, pid, ptok)
        except Exception as e: reg['redes']['facebook'] = f'error: {str(e)[:300]}'
    if 'instagram' in solo:
        # Instagram falla al azar con "2207076 / ProcessingFailedError" (mismo archivo sale bien otro rato):
        # se reintenta en la misma corrida con contenedor nuevo, esperando entre intentos.
        errores = []
        for intento in range(3):
            if intento: time.sleep(int(os.environ.get('FRESCO_IG_ESPERA', '240')))
            try:
                reg['redes']['instagram'] = ig.publish_reel(final, texto, ig_id=igid, token=tok, extra={'is_ai_generated': 'true'})
                break
            except Exception as e:
                errores.append(f'directa{intento+1}: {str(e)[-120:]}')
                print('IG intento', intento + 1, 'falló:', str(e)[-160:])
            if intento == 0:
                try:
                    fbv = reg['redes'].get('facebook')
                    fbv = fbv if fbv and not str(fbv).startswith('error') else None
                    reg['redes']['instagram'] = ig_por_url(fb_source(final, pid, ptok, fbv), texto, igid, tok)
                    break
                except Exception as e2:
                    errores.append(f'url: {str(e2)[-120:]}')
        else:
            reg['redes']['instagram'] = 'error: ' + ' | '.join(errores)[:400]
    if 'buffer' in solo:
        try: reg['redes'].update(buffer_post(final, texto, g.get('titulo', 'FRESCO')))
        except Exception as e: reg['redes']['buffer'] = f'error: {str(e)[:300]}'
    hist = json.load(open(REG, encoding='utf-8')) if os.path.exists(REG) else []
    hist.append(reg); json.dump(hist, open(REG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = [k for k, v in reg['redes'].items() if not str(v).startswith('error')]
    if ok:
        fallo_ig = 'instagram' in solo and 'instagram' not in ok
        if fallo_ig and g.get('intentos_ig', 0) < 4:
            # Instagram falló pero otra red salió: queda en la cola solo para IG, se reintenta en el próximo horario
            g['solo'] = ['instagram']; g['intentos_ig'] = g.get('intentos_ig', 0) + 1
            if final != mp4 and os.path.exists(final):
                import shutil; shutil.copy(final, mp4); g['subs'] = False
            nuevo = os.path.join(os.path.dirname(js), 'zz-reintento-' + os.path.basename(js))
            json.dump(g, open(nuevo, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            os.rename(mp4, nuevo[:-5] + '.mp4'); os.remove(js)
        else:
            os.remove(js); os.path.exists(mp4) and os.remove(mp4)     # salió en al menos una red: sale de la cola
    print(json.dumps(reg, ensure_ascii=False))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'run'
    if cmd == 'check':
        print(f'due={1 if pendientes() else 0}')
    elif cmd == 'cuentas':
        for p in cuentas(token()):
            print(p['id'], p.get('name'), (p.get('instagram_business_account') or {}))
    else:
        publicar_uno()
