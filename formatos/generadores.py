"""Generadores de video por API (image-to-video SIEMPRE desde fotos reales del producto) con tope de gasto diario.

Proveedores (config/generadores.json):
  * veo   — Google Veo 3.1 / 3.1 Fast / 3.1 Lite por la Gemini API (GEMINI_API_KEY). Marca de agua SynthID.
  * fal   — Kling 3.0 Turbo, Seedance 2.0 y Kling AI Avatar (personajes) por fal.ai (FAL_KEY).
Reglas:
  * El cuadro inicial es una foto REAL del producto (recorte sobre un patio real sin gente): la IA solo mueve cámara, agua y luz.
  * El pedido prohíbe gente, chicos y texto; el producto tiene que quedar igual (forma, colores, logos).
  * Antes de cada pedido se estima el costo; si el gasto del día + el pedido pasa el tope, no se pide (PresupuestoAgotado).
  * Lo generado se guarda en assets/generados/<hash>.mp4 con su ficha en index.json (modelo, foto de origen, pedido, costo)
    y se reusa: la misma foto + el mismo pedido no se paga dos veces.

uso: python formatos/generadores.py estado
     python formatos/generadores.py pedir <producto> [--n 3] [--proveedor veo] [--seco]   (genera y guarda; --seco no gasta)
"""
import os, re, sys, glob, json, time, base64, random, hashlib, argparse, subprocess, datetime as dt, urllib.request, urllib.error
AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(AQUI)
CFG = f'{ROOT}/config/generadores.json'
GEN = f'{ROOT}/assets/generados'
GASTO = f'{ROOT}/state/gasto_ia.json'          # privado (vault): cuánto se gastó por día
ART = dt.timezone(dt.timedelta(hours=-3))
FOTOS = {   # recortes reales del producto (sin gente) para el cuadro inicial
    'soak': ['soak_cut.png'], 'jirafa': ['jir.png', 'jir_top.png'], 'ballena': ['bal.png', 'bal2.png'], 'parque': ['par_front.png'], 'rip': [],
}
MOVS = [
    'slow handheld smartphone push-in toward the inflatable, gentle natural camera shake',
    'slow cinematic orbit around the inflatable, low angle, shallow depth of field',
    'static tripod shot, water sprinkler spraying droplets that sparkle in the sun, wet plastic glistening',
    'slow vertical tilt up from the wet grass to the inflatable, bright summer afternoon light',
]
REGLA = ('Keep the inflatable product exactly as in the image: same shape, colors, printed graphics and proportions; do not add or '
         'remove parts. No people, no children, no hands, no text, no logos added. Realistic backyard, natural colors, sunny day.')


class PresupuestoAgotado(Exception): pass
class SinClave(Exception): pass


def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def cfg(): return J(CFG, {})


def hoy(): return dt.datetime.now(ART).date().isoformat()


def gastado(dia=None):
    g = J(GASTO, {}) or {}; return round(sum(x['usd'] for x in g.get(dia or hoy(), [])), 3)


def anotar(usd, que):
    g = J(GASTO, {}) or {}; g.setdefault(hoy(), []).append({'usd': round(usd, 3), 'que': que, 'hora': dt.datetime.now(ART).strftime('%H:%M')})
    for k in sorted(g)[:-60]: g.pop(k)          # 60 días
    os.makedirs(os.path.dirname(GASTO), exist_ok=True); json.dump(g, open(GASTO, 'w'), ensure_ascii=False, indent=1)


def autorizar(usd, que):
    c = cfg(); tope = float(os.environ.get('IA_TOPE_DIARIO_USD') or c.get('tope_diario_usd', 3))
    if not c.get('activo', True): raise PresupuestoAgotado('generadores apagados en config/generadores.json')
    if gastado() + usd > tope + 1e-6: raise PresupuestoAgotado(f'tope diario USD {tope}: gastado {gastado()}, pedido {usd:.2f} ({que})')


# ------------------------------------------------------------------ cuadro inicial: foto real del producto sobre patio real

def cuadro_inicial(producto, seed, out, fondo=None):
    """Recorte REAL del producto (PNG con fondo blanco) sobre un cuadro de un patio real sin gente (clips 'sinproducto')."""
    from PIL import Image, ImageFilter, ImageOps
    fotos = FOTOS.get(producto) or []
    if not fotos: raise SystemExit(f'no hay foto recortada sin gente de {producto}: usar otro producto o sumar una en assets/')
    rnd = random.Random(seed); foto = rnd.choice(fotos)
    fondo = fondo or fondo_patio(rnd); bg = out + '.bg.png'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', fondo, '-frames:v', '1', '-vf', 'scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280', bg], check=True)
    c = {'file': os.path.relpath(fondo, ROOT)}
    B = Image.open(bg).convert('RGB'); P = Image.open(f'{ROOT}/assets/{foto}').convert('RGBA')
    # fondo blanco -> transparente (los recortes vienen sobre blanco)
    px = P.load(); w, h = P.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if r > 238 and g > 238 and b > 238: px[x, y] = (r, g, b, 0)
    P = P.crop(P.getbbox()); k = min(620 / P.width, 700 / P.height); P = P.resize((int(P.width * k), int(P.height * k)), Image.LANCZOS)
    x0 = (720 - P.width) // 2; y0 = 1280 - P.height - rnd.randint(120, 220)
    sombra = Image.new('RGBA', (P.width, P.height // 5), (0, 0, 0, 0))
    m = ImageOps.colorize(P.split()[3].resize(sombra.size).convert('L'), (0, 0, 0), (0, 0, 0)).convert('RGBA'); m.putalpha(P.split()[3].resize(sombra.size).point(lambda v: v * .45))
    B.paste(m.filter(ImageFilter.GaussianBlur(14)), (x0, y0 + P.height - sombra.height // 2), m.filter(ImageFilter.GaussianBlur(14)))
    B.paste(P, (x0, y0), P); B.save(out); os.remove(bg)
    return out, foto, c['file']


FONDOS_REALES = f'{ROOT}/assets/fondos_patio'      # fotos reales de un patio vacío (lo mejor: sin IA)
FONDOS_IA = f'{GEN}/fondos'                        # patios vacíos generados (solo fondo: el producto es la foto real)
PROMPT_FONDO = ('Photorealistic empty suburban backyard in Buenos Aires in summer, flat green lawn in the foreground occupying the lower half, '
                'low hedge and fence in the background, bright sunny afternoon, vertical smartphone photo, nothing on the grass, '
                'no people, no pool, no toys, no text')


def fondo_patio(rnd):
    reales = sorted(glob.glob(f'{FONDOS_REALES}/*.jpg') + glob.glob(f'{FONDOS_REALES}/*.png'))
    if reales: return rnd.choice(reales)
    ias = sorted(glob.glob(f'{FONDOS_IA}/*.png'))
    if len(ias) >= int(cfg().get('fondos_ia', 6)): return rnd.choice(ias)
    return fondo_ia(len(ias))


def fondo_ia(k):
    """Un patio vacío con Imagen (Gemini API). Solo fondo: el producto se pega encima desde la foto real."""
    key = os.environ.get('GEMINI_API_KEY')
    if not key: raise SinClave('falta GEMINI_API_KEY (o subí fotos reales de un patio vacío a assets/fondos_patio/)')
    M = cfg().get('fondo', {'modelo': 'imagen-4.0-fast-generate-001', 'usd': 0.02})
    autorizar(M['usd'], 'fondo ' + M['modelo'])
    r = _http(f'https://generativelanguage.googleapis.com/v1beta/models/{M["modelo"]}:predict',
              {'instances': [{'prompt': PROMPT_FONDO + f' (variation {k})'}], 'parameters': {'sampleCount': 1, 'aspectRatio': '9:16'}},
              {'x-goog-api-key': key})
    b = (r.get('predictions') or [{}])[0].get('bytesBase64Encoded')
    if not b: raise RuntimeError(f'Imagen no devolvió imagen: {json.dumps(r)[:200]}')
    os.makedirs(FONDOS_IA, exist_ok=True); out = f'{FONDOS_IA}/patio-{k:02d}.png'
    open(out, 'wb').write(base64.b64decode(b)); anotar(M['usd'], 'fondo ' + M['modelo'])
    return out


# ------------------------------------------------------------------ proveedores

def _http(url, data=None, headers=None, method=None, timeout=120):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method or ('POST' if body else 'GET'),
                                 headers=dict({'Content-Type': 'application/json', 'User-Agent': 'marea-reels'}, **(headers or {})))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read(); return json.loads(raw) if raw[:1] in (b'{', b'[') else raw
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{e.code} {url.split("?")[0]}: {e.read().decode(errors="replace")[:400]}')


def veo(modelo, imagen, prompt, dur, out):
    key = os.environ.get('GEMINI_API_KEY')
    if not key: raise SinClave('falta GEMINI_API_KEY')
    H = {'x-goog-api-key': key}; base = 'https://generativelanguage.googleapis.com/v1beta'
    img = base64.b64encode(open(imagen, 'rb').read()).decode()
    op = _http(f'{base}/models/{modelo}:predictLongRunning', {
        'instances': [{'prompt': prompt, 'image': {'bytesBase64Encoded': img, 'mimeType': 'image/png'}}],
        'parameters': {'aspectRatio': '9:16', 'durationSeconds': int(dur), 'negativePrompt': 'people, person, child, kid, hands, text, watermark, logo, cartoon'}}, H)
    for _ in range(90):
        time.sleep(10)
        st = _http(f'{base}/{op["name"]}', headers=H)
        if st.get('done'): break
    else: raise RuntimeError('Veo: timeout')
    if st.get('error'): raise RuntimeError(f'Veo: {st["error"]}')
    r = st.get('response', {}); s = (r.get('generateVideoResponse') or r).get('generatedSamples') or (r.get('generateVideoResponse') or r).get('generatedVideos') or []
    if not s: raise RuntimeError(f'Veo no devolvió video (¿filtro de seguridad?): {json.dumps(r)[:300]}')
    uri = s[0]['video']['uri']
    raw = _http(uri + ('&' if '?' in uri else '?') + 'alt=media', headers=H, timeout=300)
    open(out, 'wb').write(raw if isinstance(raw, bytes) else json.dumps(raw).encode())
    return out


def fal(modelo, imagen, prompt, dur, out, extra=None):
    key = os.environ.get('FAL_KEY')
    if not key: raise SinClave('falta FAL_KEY')
    H = {'Authorization': f'Key {key}'}
    uri = 'data:image/png;base64,' + base64.b64encode(open(imagen, 'rb').read()).decode()
    body = {'prompt': prompt, 'image_url': uri, 'duration': str(int(dur)), 'aspect_ratio': '9:16', 'negative_prompt': 'people, child, hands, text, blur, distortion'}
    body.update(extra or {})
    q = _http(f'https://queue.fal.run/{modelo}', body, H)
    for _ in range(120):
        time.sleep(8)
        st = _http(q['status_url'], headers=H)
        if st.get('status') == 'COMPLETED': break
        if st.get('status') in ('FAILED', 'ERROR'): raise RuntimeError(f'fal: {st}')
    else: raise RuntimeError('fal: timeout')
    r = _http(q['response_url'], headers=H)
    url = (r.get('video') or {}).get('url')
    if not url: raise RuntimeError(f'fal no devolvió video: {json.dumps(r)[:300]}')
    urllib.request.urlretrieve(url, out); return out


# ------------------------------------------------------------------ pedido con caché y presupuesto

def indice():
    return J(f'{GEN}/index.json', []) or []


def pedir(producto, n=3, proveedor=None, seed=1, seco=False, tipo='realista'):
    """n tomas realistas del producto (cacheadas). Devuelve [ruta mp4]. Lanza PresupuestoAgotado / SinClave."""
    c = cfg(); M = c[tipo] if not proveedor else c['opciones'][proveedor]
    os.makedirs(GEN, exist_ok=True); idx = indice(); outs = []
    rnd = random.Random(f'{producto}{seed}')
    usados = [x for x in idx if x['producto'] == producto and x['modelo'] == M['modelo'] and os.path.exists(f'{GEN}/{x["file"]}')]
    rnd.shuffle(usados)
    reuso = int(c.get('reusar_hasta', 4))
    for x in usados:          # primero lo ya pagado (hasta `reusar_hasta` usos cada uno)
        if len(outs) >= n: break
        if x.get('usos', 0) < reuso: x['usos'] = x.get('usos', 0) + 1; outs.append(f'{GEN}/{x["file"]}')
    k = 0
    while len(outs) < n:
        mov = MOVS[(seed + k) % len(MOVS)]; k += 1
        prompt = f'{mov}. {REGLA}'
        img = f'{GEN}/_cuadro_{producto}_{seed}_{k}.png'
        img, foto, fondo = cuadro_inicial(producto, seed * 31 + k, img)
        h = hashlib.md5(open(img, 'rb').read() + prompt.encode() + M['modelo'].encode()).hexdigest()[:12]
        f = f'{producto}-{h}.mp4'
        if os.path.exists(f'{GEN}/{f}'): outs.append(f'{GEN}/{f}'); os.remove(img); continue
        usd = M['usd_por_s'] * M['dur_s']
        autorizar(usd, f'{producto} {M["modelo"]}')
        if seco: print('SECO: pediría', M['modelo'], foto, fondo, f'USD {usd:.2f}'); os.remove(img); break
        crudo = f'{GEN}/_{f}'
        (veo if M['proveedor'] == 'veo' else fal)(M['modelo'], img, prompt, M['dur_s'], crudo)
        anotar(usd, f'{producto} {M["modelo"]} {f}')
        # 1080x1920, 30 cps, sin audio (el audio del modelo no se usa)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', crudo, '-an', '-vf', 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30',
                        '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-pix_fmt', 'yuv420p', f'{GEN}/{f}'], check=True)
        os.remove(crudo); os.rename(img, f'{GEN}/{f[:-4]}.inicio.png')
        idx.append({'file': f, 'producto': producto, 'modelo': M['modelo'], 'proveedor': M['proveedor'], 'foto_real': foto, 'fondo_real': fondo,
                    'prompt': prompt, 'usd': round(usd, 3), 'fecha': hoy(), 'usos': 1, 'ia': True})
        json.dump(idx, open(f'{GEN}/index.json', 'w'), ensure_ascii=False, indent=1)
        outs.append(f'{GEN}/{f}')
    json.dump(idx, open(f'{GEN}/index.json', 'w'), ensure_ascii=False, indent=1)
    return outs


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('producto', nargs='?'); ap.add_argument('--n', type=int, default=3)
    ap.add_argument('--proveedor'); ap.add_argument('--seed', type=int, default=1); ap.add_argument('--seco', action='store_true'); a = ap.parse_args()
    if a.cmd == 'estado':
        c = cfg(); print(json.dumps({'activo': c.get('activo'), 'tope_diario_usd': c.get('tope_diario_usd'), 'gastado_hoy': gastado(),
                                     'realista': c.get('realista', {}).get('modelo'), 'claves': {k: bool(os.environ.get(k)) for k in ('GEMINI_API_KEY', 'FAL_KEY')},
                                     'tomas_guardadas': len(indice())}, ensure_ascii=False, indent=1))
    elif a.cmd == 'pedir':
        try: print('\n'.join(pedir(a.producto, a.n, a.proveedor, a.seed, a.seco)))
        except (PresupuestoAgotado, SinClave) as e: print('NO:', e); sys.exit(2)
