"""Entrada de referencias: cada link o video de referencias/ -> análisis + ficha nueva + plantilla nueva.

  referencias/*.mp4|*.mov|*.webm|*.m4v      videos subidos
  referencias/*.txt                         links (uno por renglón; opcional "link | familia" para forzar la familia)

Por cada referencia:
  1. baja el video si es un link (yt-dlp; si la red no lo deja, queda anotado y conviene subir el archivo)
  2. mide: duración, cortes (detección de escena), plano medio, gancho (lo que pasa en el primer 1,5 s), voz (faster-whisper:
     palabras/s y estructura de frases), música/silencio, colores dominantes, movimiento, caras (OpenCV) y texto en pantalla
     aproximado (bordes horizontales en franjas)
  3. clasifica la familia (o usa la que se forzó) y escribe:
       formatos/fichas/ref-<id>.json            ficha (gancho, beats con duración, planos, guion, subtítulos, sonido, cierre)
       formatos/plantillas_ref/ref-<id>.json    plantilla: parámetros para la plantilla de la familia (ritmo, paleta, cama, zoom)
       referencias/procesadas/<id>.json         el análisis completo
  4. el video original NO se guarda ni se republica (solo se usa para medir): `limpiar` lo borra del repo.
Las reglas fijas mandan sobre la referencia: si la referencia corta cada 3 s, la ficha igual queda en 1–2 s.

uso: python formatos/referencias.py pendientes | procesar | limpiar
"""
import os, re, sys, json, glob, math, shutil, hashlib, tempfile, subprocess, datetime as dt
AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import reglas as R
REF = f'{ROOT}/referencias'; PROC = f'{REF}/procesadas'
VID = ('.mp4', '.mov', '.webm', '.m4v', '.mkv')
FAMS = ['personajes', 'animacion', 'informativo', 'tipografia', 'broll', 'ugc', 'ugc_ia', 'asmr', 'meme', 'comentarios']


def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def entradas():
    out = []
    for p in sorted(glob.glob(f'{REF}/*')):
        n = os.path.basename(p)
        if n.lower().endswith(VID):
            fam = next((f for f in FAMS if n.lower().startswith(f + '_') or n.lower().startswith(f + '-')), None)
            out.append({'id': slug(n), 'tipo': 'video', 'src': p, 'familia': fam})
        elif n.lower().endswith('.txt') and n.lower() != 'readme.txt':
            for ln in open(p, encoding='utf-8', errors='ignore'):
                ln = ln.strip()
                if not ln or ln.startswith('#'): continue
                url, _, fam = (x.strip() for x in ln.partition('|'))
                if re.match(r'https?://', url): out.append({'id': slug(url), 'tipo': 'link', 'src': url, 'familia': fam if fam in FAMS else None, 'lista': p})
    return out


def slug(s):
    base = re.sub(r'[^a-z0-9]+', '-', os.path.splitext(os.path.basename(s.rstrip('/')))[0].lower()).strip('-')[:28] or 'ref'
    return f'{base}-{hashlib.md5(s.encode()).hexdigest()[:6]}'


def hechas():
    """Procesadas OK, o que fallaron 3 veces (las demás se reintentan en la próxima corrida)."""
    out = set()
    for p in glob.glob(f'{PROC}/*.json'):
        r = J(p, {}) or {}
        if r.get('estado') == 'ok' or r.get('intentos', 1) >= 3: out.add(os.path.basename(p)[:-5])
    return out


def pendientes():
    h = hechas(); return [e for e in entradas() if e['id'] not in h]


def sh(*a, **k):
    return subprocess.run([str(x) for x in a], capture_output=True, text=True, **k)


def bajar(url, tmp):
    out = f'{tmp}/ref.%(ext)s'
    r = sh('yt-dlp', '-q', '--no-playlist', '-f', 'bv*[height<=1280]+ba/b[height<=1280]/b', '--merge-output-format', 'mp4', '-o', out, url, timeout=600)
    fs = glob.glob(f'{tmp}/ref.*')
    if r.returncode != 0 or not fs: raise RuntimeError((r.stderr or r.stdout).strip()[-300:] or 'yt-dlp no bajó nada')
    return fs[0]


# ------------------------------------------------------------------ medición

def duracion(v):
    return float(sh('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', v).stdout.strip() or 0)


def cortes(v, umbral=.32):
    r = sh('ffmpeg', '-hide_banner', '-i', v, '-an', '-vf', f"scale=270:-2,select='gt(scene,{umbral})',showinfo", '-f', 'null', '-')
    return [round(float(m), 2) for m in re.findall(r'pts_time:([\d.]+)', r.stderr)]


def cuadros(v, D, n, tmp, w=270):
    os.makedirs(f'{tmp}/c', exist_ok=True); out = []
    for i in range(n):
        t = .2 + (D - .4) * i / max(1, n - 1); p = f'{tmp}/c/{i:02d}.png'
        sh('ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', v, '-frames:v', '1', '-vf', f'scale={w}:-2', p)
        if os.path.exists(p): out.append((t, p))
    return out


def colores(frames, k=5):
    from PIL import Image
    acc = {}
    for _, p in frames:
        im = Image.open(p).convert('RGB').resize((64, 112)).quantize(k)
        pal = im.getpalette()[:3 * k]; cnt = sorted(im.getcolors(), reverse=True)
        for c, idx in cnt:
            rgb = tuple(pal[3 * idx:3 * idx + 3]); key = tuple(x // 32 for x in rgb)
            a = acc.setdefault(key, [0, rgb]); a[0] += c
    top = sorted(acc.values(), key=lambda x: -x[0])[:k]
    return ['#%02X%02X%02X' % tuple(rgb) for _, rgb in top]


def imagen_stats(frames):
    import numpy as np
    from PIL import Image
    sat, luz, mov, texto, prev = [], [], [], [], None
    for _, p in frames:
        a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255
        mx, mn = a.max(2), a.min(2); sat.append(float(np.mean((mx - mn) / (mx + 1e-4)))); luz.append(float(a.mean()))
        g = a.mean(2)
        if prev is not None and prev.shape == g.shape: mov.append(float(np.abs(g - prev).mean()))
        prev = g
        # texto en pantalla: franjas con muchos bordes verticales fuertes y alto contraste
        dx = np.abs(np.diff(g, axis=1)); rows = (dx > .35).mean(1)
        texto.append(float((rows > .08).mean()))
    m = lambda v: round(sum(v) / len(v), 3) if v else 0
    return {'saturacion': m(sat), 'luz': m(luz), 'movimiento': m(mov), 'texto_pantalla': m(texto)}


def caras(frames):
    try:
        import cv2
        det = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    except Exception: return None
    n = 0; grande = 0
    for _, p in frames:
        im = cv2.imread(p, cv2.IMREAD_GRAYSCALE); fs = det.detectMultiScale(im, 1.15, 5, minSize=(24, 24))
        if len(fs): n += 1; grande += any(w * h > .04 * im.shape[0] * im.shape[1] for (x, y, w, h) in fs)
    return {'con_cara': round(n / max(1, len(frames)), 2), 'cara_grande': round(grande / max(1, len(frames)), 2)}


def voz(v, tmp):
    wav = f'{tmp}/a.wav'; sh('ffmpeg', '-v', 'error', '-y', '-i', v, '-vn', '-ac', '1', '-ar', '16000', wav)
    if not os.path.exists(wav): return {'hay_audio': False}
    out = {'hay_audio': True}
    try:
        from faster_whisper import WhisperModel
        m = WhisperModel(os.environ.get('WHISPER_MODEL', 'base'), device='cpu', compute_type='int8')
        segs, info = m.transcribe(wav, word_timestamps=True, vad_filter=True)
        words = [(w.word.strip(), round(w.start, 2), round(w.end, 2)) for s in segs for w in (s.words or [])]
        out.update(idioma=info.language, palabras=words)
    except Exception as e:
        out.update(palabras=[], error_voz=str(e)[:160])
    # música: energía cuando no hay voz
    r = sh('ffmpeg', '-hide_banner', '-i', wav, '-af', 'silencedetect=noise=-38dB:d=0.4', '-f', 'null', '-')
    sil = sum(float(x) for x in re.findall(r'silence_duration: ([\d.]+)', r.stderr))
    out['silencio_s'] = round(sil, 2)
    return out


def medir(v, tmp):
    D = duracion(v); C = cortes(v); fr = cuadros(v, D, 12, tmp)
    planos = [b - a for a, b in zip([0] + C, C + [D]) if b - a > .05]
    V = voz(v, tmp); ws = V.get('palabras', [])
    habla = sum(b - a for _, a, b in ws)
    texto = ' '.join(w for w, _, _ in ws)
    frases = [x.strip() for x in re.split(r'(?<=[.?!…])\s+', texto) if x.strip()]
    g_words = [w for w, a, _ in ws if a < R.GANCHO_MAX]
    return {'duracion': round(D, 2), 'cortes': C, 'n_planos': len(planos), 'plano_medio': round(sum(planos) / max(1, len(planos)), 2),
            'plano_min': round(min(planos), 2) if planos else None, 'plano_max': round(max(planos), 2) if planos else None,
            'cortes_gancho': sum(1 for c in C if c < R.GANCHO_MAX), 'gancho_texto': ' '.join(g_words),
            'voz_ratio': round(habla / max(.1, D), 2), 'palabras_s': round(len(ws) / max(.1, D), 2), 'frases': frases[:20], 'n_frases': len(frases),
            'texto': texto[:1200], 'colores': colores(fr), **imagen_stats(fr), 'caras': caras(fr), 'audio': {k: v for k, v in V.items() if k != 'palabras'}}


# ------------------------------------------------------------------ clasificación y ficha

def familia(m, forzada=None):
    if forzada: return forzada, 'forzada en el nombre o en el link'
    t = (m.get('texto') or '').lower(); c = m.get('caras') or {}
    if m['voz_ratio'] < .12 and m['plano_medio'] >= 1.0: return 'asmr', 'casi sin voz y planos lentos'
    if re.search(r'nadie:|nadie\.|expectativa|realidad|pov|cuando tu|cuando te', t): return 'meme', 'plantilla de meme en el texto'
    if re.search(r'(me|nos) preguntaron|comentario|respondo|pregunta de', t): return 'comentarios', 'responde un comentario'
    if re.search(r'cap[ií]tulo|episodio|parte \d', t): return 'personajes', 'serie por capítulos'
    if re.search(r'\b(uno|dos|tres|primero|segundo|\d+)\b.*\b(cosas|tips|errores|datos|pasos|razones)\b', t) or m['texto_pantalla'] > .25:
        return 'informativo', 'lista/datos con mucho texto en pantalla'
    if m['plano_medio'] < .9 and m['texto_pantalla'] > .15 and m['saturacion'] > .45: return 'tipografia', 'cortes muy rápidos con texto grande y color plano'
    if c.get('cara_grande', 0) >= .4: return 'ugc', 'persona hablando a cámara'
    if m['saturacion'] > .55 and m['movimiento'] < .05: return 'animacion', 'colores planos y poco movimiento de cámara (animación)'
    return 'broll', 'tomas con voz en off'


def cama(m):
    sil = (m.get('audio') or {}).get('silencio_s', 0) / max(1, m['duracion'])
    if m['voz_ratio'] < .12: return 'pad'
    if m['plano_medio'] < 1.0: return 'rebote' if sil < .1 else 'pop'
    return 'lofi' if m['palabras_s'] < 2.4 else 'pop'


def ficha(e, m, fam, por):
    base_f = next((J(p) for p in sorted(glob.glob(f'{AQUI}/fichas/*.json')) if (J(p) or {}).get('familia') == fam and (J(p) or {}).get('origen') == 'catalogo'), {})
    D = min(max(m['duracion'], 15), 30)
    lo = max(R.CORTE_MIN, min(R.CORTE_MAX - .3, (m['plano_min'] or 1.2))); hi = min(R.CORTE_MAX, max(lo + .4, m['plano_medio'] * 1.2))
    k = D / max(1, m['duracion'])
    # beats: frases de la referencia escaladas a la duración objetivo (estructura, no texto)
    beats = [{'id': 'gancho', 'dur': min(R.GANCHO_MAX, 1.2), 'que': f'como la referencia: {m["cortes_gancho"]} corte(s) en el primer 1,5 s; texto: "{m["gancho_texto"][:60]}"'}]
    n = max(2, min(6, m['n_frases'] - 1 if m['n_frases'] else 4)); cuerpo = D - 1.2 - 2.4
    for i in range(n): beats.append({'id': f'beat_{i + 1}', 'dur': round(cuerpo / n, 1), 'que': f'frase {i + 2} de la referencia (misma función, otro texto)'})
    beats.append({'id': 'cierre', 'dur': 2.4, 'que': 'CTA fijo'})
    f = {
        'id': f'ref-{e["id"]}', 'familia': fam, 'nombre': f'Referencia {e["id"]}', 'plantilla': base_f.get('plantilla', fam),
        'descripcion': f'Ficha generada de una referencia ({e["tipo"]}). Familia: {fam} ({por}). Copia la ESTRUCTURA (ritmo, gancho, beats, sonido), nunca el texto ni las imágenes.',
        'duracion': [15, 30], 'redes': ['ig', 'tiktok', 'youtube'], 'origen': f'referencia:{e["id"]}', 'fuente': e['src'] if e['tipo'] == 'link' else os.path.basename(e['src']),
        'estado': 'prueba', 'version': 1, 'creada': dt.date.today().isoformat(),
        'gancho': {'dur': min(R.GANCHO_MAX, 1.2), 'visual': f'{m["cortes_gancho"]} corte(s) antes de 1,5 s', 'texto': m['gancho_texto'][:80] or '(sin voz en el gancho)', 'sonido': 'golpe al inicio'},
        'beats': beats,
        'planos': {'corte_min': round(lo, 2), 'corte_max': round(hi, 2), 'referencia_plano_medio': m['plano_medio'], 'tipos': base_f.get('planos', {}).get('tipos', [])},
        'guion': {'palabras': [int(m['palabras_s'] * D * .8), int(m['palabras_s'] * D * 1.05) + 1] if m['palabras_s'] else [0, 12],
                  'estructura': f'{m["n_frases"]} frases en la referencia, {m["palabras_s"]} palabras/s', 'ejemplo': ' / '.join(m['frases'][:3])[:300],
                  'prohibido': 'copiar el texto de la referencia; testimonios inventados'},
        'subtitulos': {'palabras': 2, 'estilo': 'blanco, palabra activa en verde, caja negra sutil', 'zona': 'arriba del 15% inferior'},
        'sonido': {'cama': cama(m), 'cama_ref': cama(m), 'voz': 'sí' if m['voz_ratio'] > .12 else 'solo CTA', 'efectos': base_f.get('sonido', {}).get('efectos', [])},
        'cierre': {'dur': 2.4, 'cta': R.CTA, 'voz': R.CTA_VOZ},
        'loop_abierto': base_f.get('loop_abierto') or 'promesa en el gancho que se paga al final',
        'requiere': base_f.get('requiere', {'voz': True}),
        'parametros': f'formatos/plantillas_ref/ref-{e["id"]}.json',
    }
    plantilla = {'id': f'ref-{e["id"]}', 'familia': fam, 'plantilla_base': f['plantilla'], 'paleta': m['colores'], 'corte_min': f['planos']['corte_min'],
                 'corte_max': f['planos']['corte_max'], 'cama': f['sonido']['cama'], 'zoom': round(min(.2, .04 + m['movimiento'] * 2), 3),
                 'texto_pantalla': m['texto_pantalla'], 'saturacion': m['saturacion']}
    return f, plantilla


def procesar():
    os.makedirs(PROC, exist_ok=True); os.makedirs(f'{AQUI}/plantillas_ref', exist_ok=True)
    for e in pendientes():
        prev = J(f'{PROC}/{e["id"]}.json', {}) or {}
        tmp = tempfile.mkdtemp(prefix='ref_'); rec = {'intentos': prev.get('intentos', 0) + 1,'id': e['id'], 'tipo': e['tipo'], 'fuente': e['src'] if e['tipo'] == 'link' else os.path.basename(e['src']),
                                                       'fecha': dt.date.today().isoformat()}
        try:
            v = bajar(e['src'], tmp) if e['tipo'] == 'link' else e['src']
            m = medir(v, tmp); fam, por = familia(m, e.get('familia'))
            f, pl = ficha(e, m, fam, por)
            if os.path.basename(e.get('lista') or e['src']).lower().startswith('prueba'): f['estado'] = 'apagada'   # prueba del sistema: no entra a la rotación
            fl = R.verificar_ficha(f)
            json.dump(f, open(f'{AQUI}/fichas/{f["id"]}.json', 'w'), ensure_ascii=False, indent=1)
            json.dump(pl, open(f'{AQUI}/plantillas_ref/{pl["id"]}.json', 'w'), ensure_ascii=False, indent=1)
            rec.update(estado='ok', familia=fam, por=por, ficha=f['id'], medicion=m, fallas_ficha=fl)
            print('ok', e['id'], fam, por, fl or '')
        except Exception as ex:
            ayuda = ('TikTok no deja bajar desde los servidores de GitHub: guardá el video y subilo a referencias/'
                     if 'tiktok' in e['src'] else 'si el link no baja, subí el video a referencias/')
            rec.update(estado='error', error=str(ex)[:400], ayuda=ayuda)
            print('ERROR', e['id'], ex)
        json.dump(rec, open(f'{PROC}/{e["id"]}.json', 'w'), ensure_ascii=False, indent=1)
        shutil.rmtree(tmp, ignore_errors=True)


def limpiar():
    """Borra los videos ya procesados (el repo es público: la referencia no se guarda) y saca los links procesados de las listas."""
    h = hechas()
    for e in entradas():
        if e['id'] not in h: continue
        if e['tipo'] == 'video' and os.path.exists(e['src']): os.remove(e['src']); print('borrado', os.path.basename(e['src']))
    for p in glob.glob(f'{REF}/*.txt'):
        L = [ln for ln in open(p, encoding='utf-8', errors='ignore') if not (re.match(r'https?://', ln.strip()) and slug(ln.strip().partition('|')[0].strip()) in h)]
        if any(re.match(r'https?://', ln.strip()) for ln in L): open(p, 'w').write(''.join(L))
        else: os.remove(p)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'pendientes'
    if cmd == 'pendientes': print(len(pendientes()))
    elif cmd == 'procesar': procesar()
    elif cmd == 'limpiar': limpiar()
