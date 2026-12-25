"""Motor propio de FRESCO: arma reels NUEVOS sin Canva ni créditos de nadie.

Cómo:
  1) Biblioteca: toma todos los reels originales de FRESCO que pasaron por fresco/cola (historial de git) y los
     corta en tomas de ~2,5 s. La primera mitad de cada reel = "problema" (calor, animal sufriendo); la segunda =
     "solución" (la manta: según GENERAR.md el producto aparece recién en el giro).
  2) Guion: el próximo de fresco/motor/guiones.json que no se haya usado (los agrega la tarea diaria de Claude).
  3) Voz: Chatterbox (gratis, corre en la máquina de GitHub), clonada de fresco/motor/voz.wav (voz de FRESCO).
  4) Armado: tomas de problema mientras se habla del problema y de solución desde que aparece "FRESCO",
     sin el audio original, gancho escrito los primeros 2,5 s, "Comentá QUIERO" al final y subtítulos (subs.py).
  Sale a fresco/cola con prefijo m-: se publica después de los originales de Canva y antes de los reciclados.

uso: python fresco/motor/motor.py [cantidad]        (default FRESCO_MOTOR_POR_DIA o 3)
     python fresco/motor/motor.py 1 --sin-voz       (prueba sin TTS: voz muda del largo estimado)
"""
import os, sys, json, glob, random, subprocess, tempfile, shutil, datetime as dt, re, wave
AQUI = os.path.dirname(os.path.abspath(__file__))
FRESCO = os.path.dirname(AQUI); RAIZ = os.path.dirname(FRESCO)
sys.path.insert(0, FRESCO)
COLA = os.path.join(FRESCO, 'cola')
GUIONES = os.path.join(AQUI, 'guiones.json')
USADOS = os.path.join(AQUI, 'usados.json')
FUENTE = os.path.join(RAIZ, 'fonts', 'Montserrat-Black.ttf')
TOMA = 2.4
HOY = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3)))


def sh(*a, **k):
    r = subprocess.run(a, capture_output=True, **k)
    if r.returncode != 0: raise RuntimeError((r.stderr or b'')[-400:])
    return r.stdout


def dur(p):
    return float(sh('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p).strip() or 0)


def limpio(t):
    t = re.sub(r'[^\w\s¿?¡!.,:°%…+\-]', '', t)             # sin emojis (la fuente no los tiene)
    return t.replace(':', '\\:').replace("'", '\u2019').replace('%', '\\%').strip()


def cartel(t, y, size, desde=None, hasta=None):
    out = []
    for i, l in enumerate(t.split('\n')):
        en = f":enable='between(t,{desde or 0},{hasta or 999})'" if (desde is not None or hasta is not None) else ''
        out.append(f"drawtext=fontfile={FUENTE}:text='{limpio(l)}':fontsize={size}:fontcolor=white:box=1:"
                   f"boxcolor=black@0.6:boxborderw=20:x=(w-text_w)/2:y={y}+{i}*{int(size*1.35)}{en}")
    return ','.join(out)


def partir(t, n=22):
    """Corta el gancho en 2 líneas si es largo."""
    if len(t) <= n: return t
    w = t.split(); a = ''
    while w and len(a + ' ' + w[0]) <= len(t) / 2 + 3: a = (a + ' ' + w.pop(0)).strip()
    return a + '\n' + ' '.join(w)


# ---------- 1) biblioteca ----------
def estilos():
    """Estilo de cada reel de Canva. Solo entran reels marcados con "habla": false en ideas_usadas.json
    (narrador en off, el animal NO mueve la boca): así la voz nueva del motor nunca queda desfasada de una boca.
    Todo lo demás queda 'excluir'."""
    e = json.load(open(os.path.join(AQUI, 'estilos.json'), encoding='utf-8'))
    out = {k: 'excluir' for k in e if not k.startswith('_')}
    try:
        for x in json.load(open(os.path.join(FRESCO, 'ideas_usadas.json'), encoding='utf-8')):
            r = (x.get('render') or '').lower()
            if x.get('id') and x.get('habla') is False and r:
                out[x['id']] = 'real' if 'real' in r else '3d' if '3d' in r else 'animado'
    except Exception: pass
    return out


def manta(src, t):
    """¿Se ve la manta FRESCO (azul saturado con dibujo de agua) en el cuadro? True / False / None si no se pudo."""
    import numpy as np, cv2
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', src, '-frames:v', '1', '-vf', 'scale=180:320',
                        '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True)
    if len(r.stdout) != 180 * 320 * 3: return None
    hsv = cv2.cvtColor(np.frombuffer(r.stdout, np.uint8).reshape(320, 180, 3), cv2.COLOR_BGR2HSV)
    azul = (hsv[..., 0] >= 95) & (hsv[..., 0] <= 125) & (hsv[..., 1] > 120) & (hsv[..., 2] > 90)
    piso = azul[110:, :]                                   # la manta está en el piso, no en el cielo
    return bool(piso.mean() > 0.07)


def biblioteca(tmp):
    log = sh('git', 'log', '--diff-filter=D', '--format=%H', '--name-only', '--', 'fresco/cola/*.mp4', cwd=RAIZ).decode()
    vistos, fuentes, h = set(), [], None
    for l in log.splitlines():
        l = l.strip()
        if re.fullmatch(r'[0-9a-f]{40}', l): h = l; continue
        if not l.endswith('.mp4'): continue
        rid = os.path.basename(l)[:-4]
        if rid in vistos or not re.match(r'^\d{8}-', rid): continue       # solo originales de Canva (no zz-, no m-)
        js = subprocess.run(['git', 'show', f'{h}^:{l[:-4]}.json'], cwd=RAIZ, capture_output=True).stdout
        try:
            if json.loads(js or b'{}').get('subs') is False: continue      # ya tenía subtítulos quemados: no sirve
        except Exception: pass
        vistos.add(rid); fuentes.append((rid, h, l))
    for p in glob.glob(os.path.join(COLA, '2*.mp4')):                       # los que están en la cola todavía
        rid = os.path.basename(p)[:-4]
        try: quemado = json.load(open(p[:-4] + '.json')).get('subs') is False
        except Exception: quemado = False
        if rid not in vistos and not quemado: vistos.add(rid); fuentes.append((rid, None, p))
    prob, sol = [], []
    est = estilos()
    for rid, h, ruta in fuentes:
        if est.get(rid, 'excluir') == 'excluir': continue
        src = os.path.join(tmp, rid + '.mp4')
        if h: open(src, 'wb').write(sh('git', 'show', f'{h}^:{ruta}', cwd=RAIZ))
        else: shutil.copy(ruta, src)
        d = dur(src)
        if d < 10: continue
        t = 0.6
        while t + TOMA < d - 1.2:
            m = manta(src, t + TOMA / 2)
            if m is not None: (sol if m else prob).append((src, round(t, 2), rid, est.get(rid)))
            t += TOMA + 0.4
    return prob, sol


# ---------- 2) guion ----------
GANADOR_VISTAS = int(os.environ.get('FRESCO_MOTOR_GANADOR', '1000'))


def ganador(reel):
    try: v = json.load(open(os.path.join(FRESCO, 'reciclados.json'))).get('_vistas', {}).get(reel, {}).get('vistas', 0)
    except Exception: v = 0
    try: q = json.load(open(os.path.join(FRESCO, 'dm_por_reel.json'))).get(reel, 0)
    except Exception: q = 0
    return v >= GANADOR_VISTAS or q >= 3


def proximo_guion(usados, hechos_hoy):
    """(guion, estilos ya usados). Guion nuevo primero. Si no hay, un guion GANADOR se rehace en OTRO estilo
    (si salió en real, ahora en 3D o animado). Un guion que no ganó no vuelve nunca."""
    gs = json.load(open(GUIONES, encoding='utf-8'))
    for g in gs:
        if g['id'] not in usados and g['id'] not in hechos_hoy: return g, []
    for g in gs:
        u = usados.get(g['id']) or {}
        if g['id'] in hechos_hoy or not any(ganador(r) for r in u.get('reels', [u.get('reel')])): continue
        if len(u.get('estilos', [])) < 3: return g, u.get('estilos', [])
    return None, []


# ---------- 3) voz ----------
_M = None


def voz(lineas, salida, sin_voz=False):
    """Devuelve [(t0, t1, linea)] y escribe el wav completo."""
    import numpy as np
    sr = 24000; partes = []; marcas = []; t = 0.3
    partes.append(np.zeros(int(sr * 0.3), dtype=np.float32))
    global _M
    if not sin_voz and _M is None:
        import torch
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        torch.manual_seed(7)
        _M = ChatterboxMultilingualTTS.from_pretrained(device='cpu')
    for ln in lineas:
        if sin_voz:
            x = np.zeros(int(sr * max(1.2, len(ln.split()) * 0.36)), dtype=np.float32)
        else:
            w = _M.generate(ln, language_id='es', audio_prompt_path=os.path.join(AQUI, 'voz.wav'),
                            exaggeration=0.55, cfg_weight=0.4)
            x = w.squeeze().cpu().numpy().astype(np.float32)
            nz = np.where(np.abs(x) > 0.01)[0]
            if len(nz): x = x[max(0, nz[0] - 600): nz[-1] + 1200]
        marcas.append((t, t + len(x) / sr, ln)); t += len(x) / sr + 0.25
        partes += [x, np.zeros(int(sr * 0.25), dtype=np.float32)]
    a = np.concatenate(partes + [np.zeros(int(sr * 0.8), dtype=np.float32)])
    a = (np.clip(a / max(1e-6, np.abs(a).max()) * 0.9, -1, 1) * 32767).astype('<i2')
    with wave.open(salida, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes(a.tobytes())
    return marcas, len(a) / sr


# ---------- 4) armado ----------
ENFRIAR = 14   # días antes de volver a usar una toma


def disponibles(pool, tomas_usadas, estilo=None):
    """Tomas nunca usadas primero; si no alcanzan, las usadas hace más de ENFRIAR días. Solo del estilo pedido."""
    if estilo: pool = [x for x in pool if x[3] == estilo]
    lim = (HOY - dt.timedelta(days=ENFRIAR)).isoformat()
    nuevas = [x for x in pool if f'{x[2]}@{x[1]}' not in tomas_usadas]
    viejas = [x for x in pool if tomas_usadas.get(f'{x[2]}@{x[1]}', '9') < lim]
    random.shuffle(nuevas); random.shuffle(viejas)
    return nuevas + viejas


def elegir_estilo(prob, sol, tomas_usadas, evitar, D, giro):
    """El estilo (real / 3d / animado) con más tomas libres que alcance para todo el reel, sin los de 'evitar'."""
    op = []
    for e in ('real', '3d', 'animado'):
        if e in evitar: continue
        p, s = len(disponibles(prob, tomas_usadas, e)), len(disponibles(sol, tomas_usadas, e))
        if p >= int(giro / TOMA) + 1 and s >= int((D - giro) / TOMA) + 1: op.append((min(p, s), e))
    return max(op)[1] if op else None


def armar(g, prob, sol, tmp, nid, sin_voz=False, tomas_usadas=None, evitar=()):
    wav = os.path.join(tmp, nid + '.wav')
    marcas, D = voz(g['lineas'], wav, sin_voz)
    giro = next((m[0] for m in marcas if 'fresco' in m[2].lower()), D * 0.55)
    tomas_usadas = {} if tomas_usadas is None else tomas_usadas
    estilo = elegir_estilo(prob, sol, tomas_usadas, evitar, D, giro)
    if not estilo: raise RuntimeError('no hay tomas nuevas suficientes de un mismo estilo (hacen falta más videos de Canva)')
    P, S = disponibles(prob, tomas_usadas, estilo), disponibles(sol, tomas_usadas, estilo)
    necesito_p = int(giro / TOMA) + 1; necesito_s = int((D - giro) / TOMA) + 1
    if len(P) < necesito_p or len(S) < necesito_s:
        raise RuntimeError('no hay tomas nuevas suficientes (hacen falta más videos de Canva)')
    tomas, t, ultimo = [], 0.0, None
    while t < D:
        pool = P if t < giro else S
        c = next((x for x in pool if x[2] != ultimo), pool[0])       # no repetir el mismo reel seguido
        pool.remove(c)
        tomas.append(c); ultimo = c[2]; t += TOMA
        tomas_usadas[f'{c[2]}@{c[1]}'] = HOY.isoformat()
    look = random.choice(['', 'hflip,', 'eq=saturation=1.12:contrast=1.04,', 'hflip,eq=saturation=1.08,'])
    lst = []
    for i, (src, t0, _, _e) in enumerate(tomas):
        o = os.path.join(tmp, f'{nid}-{i}.mp4')
        sh('ffmpeg', '-v', 'error', '-y', '-ss', str(t0), '-t', str(TOMA), '-i', src, '-an', '-vf',
           look + 'scale=1150:2044:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', o)
        lst.append(o)
    cat = os.path.join(tmp, nid + '-cat.mp4')
    open(cat + '.txt', 'w').write(''.join(f"file '{p}'\n" for p in lst))
    sh('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', cat + '.txt', '-c', 'copy', cat)
    vf = cartel(partir(g['gancho']), 'h*0.12', 66, hasta=2.6) + ',' + cartel('Comentá QUIERO', 'h*0.80', 70, desde=D - 3.2)
    crudo = os.path.join(tmp, nid + '-crudo.mp4')
    sh('ffmpeg', '-v', 'error', '-y', '-i', cat, '-i', wav, '-vf', vf, '-map', '0:v', '-map', '1:a', '-t', f'{D:.2f}',
       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-c:a', 'aac', '-b:a', '160k', '-shortest', crudo)
    final = os.path.join(COLA, nid + '.mp4')
    try:
        import subs
        subs.quemar(crudo, g['lineas'], final)
        con_subs = True
    except Exception as e:
        print('subtítulos: no se pudieron poner, sale sin', str(e)[:150]); shutil.copy(crudo, final); con_subs = False
    json.dump({'id': nid, 'titulo': f"FRESCO motor - {g['gancho']}", 'formato': f"motor/{g.get('prueba', 'propio')}",
               'lineas': g['lineas'], 'caption': g['caption'], 'subs': False, 'motor': g['id'], 'estilo': estilo,
               'fuentes': sorted({x[2] for x in tomas})},
              open(os.path.join(COLA, nid + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return nid, estilo


def main():
    n = int(next((a for a in sys.argv[1:] if a.isdigit()), os.environ.get('FRESCO_MOTOR_POR_DIA', '3')))
    sin_voz = '--sin-voz' in sys.argv
    usados = json.load(open(USADOS)) if os.path.exists(USADOS) else {}
    usados.setdefault('_tomas', {})
    tmp = tempfile.mkdtemp()
    prob, sol = biblioteca(tmp)
    print(f'biblioteca: {len(prob)} tomas de problema, {len(sol)} de solución')
    if len(prob) < 6 or len(sol) < 6: print('muy pocas tomas todavía'); return
    hechos, hoy = [], set()
    for k in range(n):
        g, evitar = proximo_guion(usados, hoy)
        if not g: print('no hay guiones nuevos ni ganadores para rehacer: hoy el motor no arma más (no repite)'); break
        hoy.add(g['id'])
        nid = f"m-{HOY:%Y%m%d}-{k+1}"
        try:
            r = armar(g, prob, sol, tmp, nid, sin_voz, usados.setdefault('_tomas', {}), evitar)
        except Exception as e:
            print('falló', g['id'], str(e)[:300]); continue
        u = usados.setdefault(g['id'], {'reels': [], 'estilos': []})
        u['fecha'] = HOY.isoformat(); u['reels'] = u.get('reels', []) + [nid]; u['estilos'] = u.get('estilos', []) + [r[1]]
        u.pop('reel', None); hechos.append(r)
        json.dump(usados, open(USADOS, 'w'), ensure_ascii=False, indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    print('armados:', hechos)


if __name__ == '__main__':
    main()
