"""Imágenes gratis: Cloudflare Workers AI (FLUX.2 klein, acepta referencia) → Space público de FLUX.2 klein → Pollinations.

Cada imagen lleva el estilo del reel, la descripción fija de la mascota y/o de la pileta, y hasta 2 fotos de referencia.
Gemini mira todas juntas (una sola consulta) y las que salieron mal se rehacen hasta 2 veces.
"""
import os, io, json, time, base64, uuid, zlib, urllib.request, urllib.parse, urllib.error
from PIL import Image
from motor_ia import gemini
from motor_ia.comun import J, ROOT, registrar, SinServicio

W, H = 752, 1328            # 0,998 MP: Cloudflare cobra el primer megapíxel entero, así que entra justo en uno
MODELO_CF = '@cf/black-forest-labs/flux-2-klein-4b'
CAIDOS = {}


def _ref(ruta, lado=504):
    """Foto de referencia: fondo blanco, menos de 512 px por lado (límite de Cloudflare)."""
    if ruta.startswith('http'):
        cache = f'/tmp/ref_{zlib.crc32(ruta.encode()):x}.img'
        if not os.path.exists(cache): open(cache, 'wb').write(urllib.request.urlopen(urllib.request.Request(ruta, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read())
        ruta = cache
    elif not ruta.startswith('/'): ruta = f'{ROOT}/{ruta}'
    im = Image.open(ruta).convert('RGBA'); f = Image.new('RGBA', im.size, 'white'); f.alpha_composite(im); im = f.convert('RGB'); im.thumbnail((lado, lado), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()


def cloudflare(prompt, refs, seed, w, h):
    cta, tok = os.environ.get('CLOUDFLARE_ACCOUNT_ID'), os.environ.get('CLOUDFLARE_API_TOKEN')
    if not (cta and tok): raise SinServicio('faltan CLOUDFLARE_ACCOUNT_ID y CLOUDFLARE_API_TOKEN')
    lim = uuid.uuid4().hex; c = b''
    for k, v in (('prompt', prompt), ('width', w), ('height', h), ('seed', seed)): c += f'--{lim}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for i, r in enumerate(refs[:4]): c += f'--{lim}\r\nContent-Disposition: form-data; name="input_image_{i}"; filename="{i}.png"\r\nContent-Type: image/png\r\n\r\n'.encode() + r + b'\r\n'
    c += f'--{lim}--\r\n'.encode()
    q = urllib.request.Request(f'https://api.cloudflare.com/client/v4/accounts/{cta.strip()}/ai/run/{MODELO_CF}', data=c,
                               headers={'Authorization': f'Bearer {tok.strip()}', 'Content-Type': f'multipart/form-data; boundary={lim}'})
    try: d = urllib.request.urlopen(q, timeout=180).read()
    except urllib.error.HTTPError as e:
        t = e.read().decode(errors='replace')[:300]
        if e.code in (401, 403, 404) or '4006' in t or 'neurons' in t.lower(): raise SinServicio(f'Cloudflare {e.code}: {t}')
        raise RuntimeError(f'Cloudflare {e.code}: {t}')
    return base64.b64decode(json.loads(d)['result']['image'])


_hf = None


def space(prompt, refs, seed, w, h):
    global _hf
    from gradio_client import Client, handle_file
    try:
        _hf = _hf or Client('black-forest-labs/FLUX.2-klein-4B', token=os.environ.get('HF_TOKEN') or None, verbose=False)
        G = []
        for i, r in enumerate(refs[:2]):
            p = f'/tmp/hfref_{zlib.crc32(r):x}.png'; open(p, 'wb').write(r); G.append({'image': handle_file(p), 'caption': None})
        r = _hf.predict(prompt=prompt, input_images=G, mode_choice='Distilled (4 steps)', seed=seed, randomize_seed=False, width=min(w, 1024), height=min(h, 1024) if h <= 1024 else 1024,
                        num_inference_steps=4, guidance_scale=1.0, prompt_upsampling=False, api_name='/infer')
        x = r[0]; return open(x if isinstance(x, str) else x['path'], 'rb').read()
    except Exception as e:
        if any(q in str(e).lower() for q in ('quota', 'runs limit', 'exceeded')): raise SinServicio(f'Space: {str(e)[:200]}')
        raise RuntimeError(f'Space: {str(e)[:250]}')


def pollinations(prompt, refs, seed, w, h):
    """Último respaldo. Sin clave ya no sirve (402 en Actions, baja calidad y marca de agua): necesita el secret POLLINATIONS_TOKEN, gratis."""
    tok = os.environ.get('POLLINATIONS_TOKEN')
    if not tok: raise SinServicio('falta POLLINATIONS_TOKEN (opcional)')
    u = f'https://gen.pollinations.ai/image/{urllib.parse.quote(prompt[:1500])}?width={w}&height={h}&seed={seed}&model=flux&nologo=true'
    try: d = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'reels', 'Authorization': f'Bearer {tok}'}), timeout=150).read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 402, 403): raise SinServicio(f'Pollinations {e.code}')
        raise
    if len(d) < 15000: raise RuntimeError('Pollinations devolvió una imagen vacía')
    return d


PROVEEDORES = [('cloudflare', cloudflare), ('space', space), ('pollinations', pollinations)]


def crear(prompt, refs, seed, out, w=W, h=H):
    ult = ''
    for nom, f in PROVEEDORES:
        if nom in CAIDOS: continue
        for k in range(3):
            try:
                ww, hh = (576, 1024) if nom == 'space' and h > w else (w, h)
                d = f(prompt, refs, seed + k, ww, hh); Image.open(io.BytesIO(d)).convert('RGB').save(out, quality=95); return nom
            except SinServicio as e: CAIDOS[nom] = str(e); registrar('imagen_proveedor_caido', proveedor=nom, detalle=str(e)[:250]); break
            except Exception as e: ult = f'{nom}: {str(e)[:250]}'; print('imagen', ult, flush=True); time.sleep(6 * (k + 1))
        else: CAIDOS[nom] = ult; registrar('imagen_proveedor_caido', proveedor=nom, detalle=ult)
    raise SinServicio(f'ningún proveedor de imágenes respondió: {CAIDOS}')


def prompt_de(esc, estilo, producto, arreglo=''):
    """Estilo primero (manda en FLUX), después la acción, después las descripciones fijas."""
    E = J('config/estilos_ia.json'); M = J('config/mascota.json'); P = J('config/productos_ia.json')['productos'][producto]
    refs, t = [], [E['estilos'][estilo]['prompt'] + '.', esc['visual'].rstrip('. ') + '.']
    for k, v in E['elenco'].items():
        if k in esc['visual'].lower(): t.append(v)
    if esc.get('mascota'):
        t.append(f'The giraffe is {M["descripcion"]}.')
        if os.path.exists(f'{ROOT}/{M["hoja"]}'):
            t.append(f'Use image {len(refs)} only as the character design reference for the giraffe: same face, colors, spots and mane, redrawn in the art style described above, in a new pose.'); refs.append(M['hoja'])
    if esc.get('producto'):
        t.append(f'The pool in the scene is {P["dibujo"]}.')
        if P.get('ref'):
            t.append(f'Use image {len(refs)} only as the design reference for the pool: same shape and colors, redrawn in the art style described above, placed naturally in the scene.'); refs.append(P['ref'])
    if arreglo: t.append(f'Important: {arreglo}.')
    t.append(E['comun'] + '.')
    return ' '.join(t), [_ref(r) for r in refs]


def mirar(rutas, escenas, producto):
    """Control de calidad con visión. Devuelve {n: problema en inglés} de las que hay que rehacer."""
    P = J('config/productos_ia.json')['productos'][producto]; M = J('config/mascota.json'); partes = []
    for n, r in rutas.items():
        im = Image.open(r); im.thumbnail((640, 640)); p = f'{r}.mini.jpg'; im.save(p, quality=85)
        partes += [{'text': f'IMAGEN {n}. Tiene que mostrar: {escenas[n]["visual"]}. ' + (f'Tiene que estar la jirafa mascota ({M["chequeo"]}). ' if escenas[n].get('mascota') else '')
                    + (f'Tiene que verse esta pileta: {P["dibujo"]}.' if escenas[n].get('producto') else '')}, gemini.parte(p)]
    r = gemini.json_('Sos control de calidad de ilustraciones para una marca. Marcá mal=true SOLO si se nota a simple vista: letras o texto deforme; manos, patas o caras rotas o de más; '
                     'personas o chicos realistas; personajes de marcas conocidas; la jirafa no coincide con la descripción o hay dos iguales; la pileta es claramente otra cosa (otro tipo, otros colores principales); '
                     'o la imagen no muestra la idea principal. Detalles menores no importan. JSON: [{"n": número, "mal": true/false, "arreglo": "in English, one short instruction describing what the image must show instead"}]',
                     partes, temp=0, para='mirar', modelos=gemini.LIVIANO)
    return {int(x['n']): str(x.get('arreglo') or 'redo cleanly') for x in r if x.get('mal') and int(x.get('n', -1)) in rutas}


def generar(g, estilo, carpeta, semilla, solo=None):
    """solo: rehacer nada más que esas escenas (las otras ya están en la carpeta)."""
    os.makedirs(carpeta, exist_ok=True); E = g['escenas']; R, prov, rehechas, dudosas = {n: f'{carpeta}/{n:02d}.jpg' for n in range(len(E))} if solo is not None else {}, {}, 0, []
    def una(n, arreglo='', v=0):
        p, refs = prompt_de(E[n], estilo, g['producto'], arreglo); f = f'{carpeta}/{n:02d}.jpg'
        prov[n] = crear(p, refs, semilla + n * 101 + v * 7919, f); R[n] = f; print('imagen', n, prov[n], arreglo[:80], flush=True)
    for n in (range(len(E)) if solo is None else solo): una(n)
    pend = {n: R[n] for n in prov}
    if not pend: return {'rutas': [R[n] for n in range(len(E))], 'proveedor': 'cloudflare', 'rehechas': 0, 'dudosas': []}
    for v in (1, 2, 3):
        try: malas = mirar(pend, E, g['producto'])
        except SinServicio as e: registrar('sin_control_de_imagenes', detalle=str(e)[:200]); break
        if v == 3: dudosas = sorted(malas); break          # ya se rehicieron 2 veces
        if not malas: break
        for n, a in malas.items(): una(n, a, v); rehechas += 1
        pend = {n: R[n] for n in malas}
    if len(dudosas) > 3: raise SinServicio(f'{len(dudosas)} imágenes no pasaron el control después de rehacerlas')
    buenas = [n for n in range(len(E)) if n not in dudosas]
    for n in dudosas:                                     # antes que mostrar una pileta que no es, se repite la buena más cercana (con otro encuadre)
        R[n] = R[min(buenas, key=lambda b: (bool(E[b].get('producto')) != bool(E[n].get('producto')), abs(b - n)))]
    return {'rutas': [R[n] for n in range(len(E))], 'proveedor': max(set(prov.values()), key=list(prov.values()).count), 'rehechas': rehechas, 'dudosas': dudosas}


def limpiar_productos(carpeta):
    """Fotos de producto con gente → la misma pileta sola, sobre un patio: referencia sin chicos reales. Se guardan en assets/ref_ia/."""
    os.makedirs(carpeta, exist_ok=True); P = J('config/productos_ia.json')['productos']
    for k, foto in (('parque', 'assets/par_life.jpg'), ('rip', 'assets/rip_life.jpg'), ('soak', 'assets/soak_life.jpg')):
        for v in (0, 1): crear(f'Product photo of the exact same inflatable product shown in image 0, empty, with no people at all, on a green lawn. Keep the same shape, structure, colors and printed patterns. It is {P[k]["dibujo"]}. Whole product visible, three-quarter view. No people, no children, no text.',
                               [_ref(foto)], 900 + v, f'{carpeta}/{k}{v}.jpg', 1024, 976)


def hoja_mascota(cuantas=4, carpeta='out/mascota'):
    """Opciones de hoja de referencia de La Jirafa. La elegida se guarda en assets/mascota/hoja.png."""
    M = J('config/mascota.json'); os.makedirs(carpeta, exist_ok=True)
    p = (f'Character design sheet of {M["descripcion"]}. Full body, standing, facing the viewer with a slight three-quarter turn, one arm waving, cheerful expression. '
         'Glossy 3D vinyl toy render, soft studio light, plain pure white background, single character, centered. Use the giraffe head in image 0 as inspiration for colors, spots, mane and eyes; '
         'only the giraffe, no pool, no slide. No text, no letters.')
    refs = [_ref(M['referencia_producto'])]
    return [crear(p, refs, 100 + k * 37, f'{carpeta}/op{k}.png', 1024, 1024) for k in range(cuantas)]
