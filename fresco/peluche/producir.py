"""Motor "peluche" de FRESCO: reels 2D de perro peludo dibujados 100% por código. Sin Canva, sin créditos.

guiones.json (guion + escenas) -> voz de hombre (Qwen3-TTS, Apache 2.0) -> tiempos (Whisper) -> música y efectos
(sfx/, CC0 de wyzowl/sfx-kit) -> dibujo cuadro a cuadro en Chrome (lib.js + scenes.js) -> control -> fresco/cola.

uso: python fresco/peluche/producir.py 3            (próximos 3 guiones sin usar)
     python fresco/peluche/producir.py --id p01 --salida /tmp/x   (uno puntual, no toca la cola)
     python fresco/peluche/producir.py --validar    (revisa guiones.json sin generar nada)
Escenas, reglas y cómo escribir guiones: fresco/peluche/GUIONES.md
"""
import os, sys, re, json, wave, base64, shutil, difflib, subprocess, tempfile, threading, functools, unicodedata, gc, zlib, datetime as dt
import http.server
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); FRESCO = os.path.dirname(AQUI)
COLA = os.path.join(FRESCO, 'cola'); USADOS = os.path.join(AQUI, 'usados.json'); TR = os.path.join(AQUI, 'trabajo')
SR = 44100
nz = lambda s: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()))
leer = lambda p, d: json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d
def guardar(p, x): json.dump(x, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
def escenas(): return set(re.findall(r'^ ([a-zñ_]+)\(t,d,w,p\)\{', open(os.path.join(AQUI, 'scenes.js'), encoding='utf-8').read(), re.M))

PROHIBIDO = re.compile(r'gel refrigerante|baja \w+ grados|veinte veces|garantiz|veterinarios? recomiend|cura\b', re.I)
def validar(g, E):
    e = []; L = g.get('lineas', [])
    if not 7 <= len(L) <= 16: e.append(f'{len(L)} líneas (van de 7 a 16)')
    n = sum(len(x['t'].split()) for x in L)
    if not 55 <= n <= 115: e.append(f'{n} palabras (van de 55 a 115)')
    for x in L:
        if x['e'] not in E: e.append('escena desconocida: ' + x['e'])
        if PROHIBIDO.search(x['t']): e.append('afirmación prohibida: ' + x['t'])
        if re.search(r'\d', x['t']): e.append('números en letras: ' + x['t'])
    es = [x['e'] for x in L]
    if 'manta' not in es: e.append('falta la escena manta')
    elif not .25 <= es.index('manta') / len(es) <= .75: e.append('la manta tiene que aparecer hacia la mitad')
    if not es or es[-1] != 'cta' or 'quiero' not in L[-1]['t'].lower(): e.append('la última línea va en escena cta y dice QUIERO')
    if not g.get('caption') or not g.get('titulo'): e.append('falta titulo o caption')
    return e

# ---------- voz ----------
def whisper():
    from faster_whisper import WhisperModel
    return WhisperModel('small', device='cpu', compute_type='int8')
def oir(m, x, sr):
    y = np.interp(np.arange(0, len(x), sr / 16000), np.arange(len(x)), x).astype('float32')
    return [w for s in m.transcribe(y, language='es', word_timestamps=True, initial_prompt='La manta Fresco para tu perro.')[0] for w in s.words]
NUM = dict(zip('0 1 2 3 4 5 6 7 8 9 10 12 15 20 30 35 38 40'.split(), 'cero uno dos tres cuatro cinco seis siete ocho nueve diez doce quince veinte treinta treintaycinco treintayocho cuarenta'.split()))
def parecido(txt, ws):
    a = [nz(w) for w in txt.split()]; b = [NUM.get(nz(w.word), nz(w.word)) for w in ws]   # Whisper escribe "3" cuando oye "tres"
    if not b: return 0
    letras = difflib.SequenceMatcher(None, ''.join(a), ''.join(b), autojunk=False).ratio()
    ini = difflib.SequenceMatcher(None, ''.join(a[:2]), ''.join(b[:2])).ratio(); fin = difflib.SequenceMatcher(None, a[-1], b[-1]).ratio()
    return letras - .12 * (ini < .7) - .12 * (fin < .5)
def pausas(x, sr, mx=.44):
    """Recorta silencios largos (la IA respira de más) y las puntas."""
    f = int(sr * .02); env = np.array([np.sqrt(np.mean(x[i:i + f] ** 2)) for i in range(0, len(x) - f, f)]); on = env > max(.006, env.max() * .05)
    if not on.any(): return x
    i0 = np.argmax(on); i1 = len(on) - np.argmax(on[::-1]); out = []; q = 0
    for i in range(max(0, i0 - 2), min(len(on), i1 + 4)):
        q = 0 if on[i] else q + 1
        if q * .02 <= mx: out.append(x[i * f:(i + 1) * f])
    return np.concatenate(out)
def pasajes(L):
    P = []; cur = []
    for i, x in enumerate(L):
        if cur and sum(len(L[k]['t']) for k in cur) + len(x['t']) > 175: P.append(cur); cur = []
        cur.append(i)
    return P + [cur]
def voz(g, W):
    import torch
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(os.cpu_count() or 2)
    ref = leer(os.path.join(AQUI, 'voz_hombre.json'), None)
    w = wave.open(os.path.join(AQUI, 'voz_hombre.wav')); r = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype('float32') / 32768
    for k in range(4):
        try: m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.bfloat16); break
        except Exception as e:
            print('reintento modelo:', str(e)[:120]); import time; time.sleep(60 * (k + 1))
    pr = m.create_voice_clone_prompt(ref_audio=(r, w.getframerate()), ref_text=ref['texto'])
    out = []; notas = []
    for n, idx in enumerate(pasajes(g['lineas'])):
        txt = ' '.join(g['lineas'][i]['t'] for i in idx); best = None
        for k in range(6):
            torch.manual_seed(zlib.crc32(f"{g['id']}{n}{k}".encode()) % 10 ** 6)
            a, sr = m.generate_voice_clone(text=txt, language='Spanish', voice_clone_prompt=pr, max_new_tokens=int(12.5 * (len(txt) / 9 + 4)))
            x = pausas(np.asarray(a[0], 'float32'), sr); oido = oir(W, x, sr); q = parecido(txt, oido); lento = len(x) / sr / max(1, len(txt))
            if lento > .095: q -= .1
            print(f"  pasaje {n} toma {k}: {q:.2f} {len(x)/sr:.1f}s" + ('' if q >= .955 else ' · oí: ' + ' '.join(w.word.strip() for w in oido)), flush=True)
            if best is None or q > best[0]: best = (q, x, sr)
            if q >= .955: break
        notas.append(best[0]); out.append((idx, best[1], best[2]))
    del m; gc.collect()
    return out, min(notas)
def tiempos(g, tomas, W):
    L = g['lineas']; t = .1; sr = 24000; pista = [np.zeros(int(sr * t), 'float32')]; words = []
    for idx, x, s0 in tomas:
        with tempfile.TemporaryDirectory() as d:
            x = x * (.11 / max(1e-4, np.sqrt(np.mean(x[np.abs(x) > .02] ** 2))))
            esc(f'{d}/a.wav', x[:, None], s0)
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{d}/a.wav', '-af', 'highpass=f=75,atempo=1.1,acompressor=threshold=-20dB:ratio=3:attack=5:release=90,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3800:t=q:w=1.2:g=2', '-ar', str(sr), '-ac', '1', f'{d}/b.wav'], check=True)
            w = wave.open(f'{d}/b.wav'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype('float32') / 32768
        h = oir(W, x, sr); ws = [(q, i) for i in idx for q in L[i]['t'].split()]; A = [None] * len(ws)
        for a, b, n in difflib.SequenceMatcher(None, [nz(q) for q, _ in ws], [NUM.get(nz(q.word), nz(q.word)) for q in h], autojunk=False).get_matching_blocks():
            for k in range(n): A[a + k] = (float(h[b + k].start), float(h[b + k].end))
        dur = len(x) / sr; i = 0
        while i < len(ws):
            if A[i]: i += 1; continue
            j = i
            while j < len(ws) and not A[j]: j += 1
            a = A[i - 1][1] if i else 0; b = A[j][0] if j < len(ws) else dur - .05; n = [len(q) for q, _ in ws[i:j]]; c = a
            for q in range(i, j): e = c + max(.01, b - a) * n[q - i] / sum(n); A[q] = (c, e); c = e
            i = j
        words += [dict(w=q, a=round(t + A[k][0], 3), b=round(t + A[k][1], 3), p=i) for k, (q, i) in enumerate(ws)]
        gap = .22; pista += [x, np.zeros(int(sr * gap), 'float32')]; t += dur + gap
    T = [next(w['a'] for w in words if w['p'] == i) for i in range(len(L))]; T[0] = 0
    return dict(T=T, words=words, end=round(t + 1.0, 2), lineas=L, perro=g.get('perro', 'caramelo')), np.concatenate(pista), sr
def esc(p, y, sr):
    with wave.open(p, 'wb') as f: f.setnchannels(y.shape[1]); f.setsampwidth(2); f.setframerate(sr); f.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())

# ---------- sonido ----------
def cuando(c, a, b, ws):
    """momento de un efecto: 0.4 (s desde el inicio de la escena) · "f:.5+.1" (fracción de la escena) · "w:gel-.02" (palabra)"""
    if isinstance(c, (int, float)): return a + c
    k, r = c.split(':'); m = re.match(r'([^+-]+)([+-][.\d]+)?$', r); off = float(m[2] or 0)
    if k == 'f': return a + (b - a) * float(m[1]) + off
    h = [w['a'] for w in ws if nz(w['w']) == nz(m[1])]
    return (h[-1] if h else a + (b - a) * .6) + off
def sonido(tl, vz, vsr, g, sal):
    sys.path.insert(0, AQUI); import musica
    T = tl['T']; E = tl['end']; N = int(SR * E) + 1; fx = np.zeros((N, 2)); J = leer(os.path.join(AQUI, 'sfx', 'sfx.json'), {}); M = leer(os.path.join(AQUI, 'sfx_escenas.json'), {})
    def S(n, t, db=0, rate=1.0, pan=0):
        w = wave.open(os.path.join(AQUI, 'sfx', n + '.wav')); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype('float32').reshape(-1, w.getnchannels()).mean(1) / 32768
        k = int(len(x) * SR / w.getframerate() / rate); x = np.interp(np.linspace(0, len(x) - 1, k), np.arange(len(x)), x); s = t - J[n] / rate
        if s < 0: x = x[int(-s * SR):]; s = 0
        i = int(s * SR); x = x[:max(0, N - i)] * 10 ** (db / 20); fx[i:i + len(x), 0] += x * (1 - max(0, pan)); fx[i:i + len(x), 1] += x * (1 + min(0, pan))
    for i, L in enumerate(tl['lineas']):
        a = T[i] - .08 if i else 0; b = T[i + 1] - .08 if i + 1 < len(T) else E; ws = [w for w in tl['words'] if w['p'] == i]
        if i and L['e'] not in ('no_sacar',): S('whoosh-fast-soft', a, -7)
        for q in M.get(L['e'], []):
            t = cuando(q[1], a, b, ws)
            if t < b + .2: S(q[0], t, *q[2:])
    v = np.interp(np.arange(N) / SR, np.arange(len(vz)) / vsr, vz, right=0); env = np.clip(np.convolve(np.abs(v), np.ones(4410) / 4410, 'same') / .05, 0, 1)
    giro = next((T[i] for i, L in enumerate(tl['lineas']) if L['e'] == 'manta'), E / 2)
    mu = musica.pista(N, SR, E, giro, zlib.crc32(g['id'].encode()))
    fade = np.minimum(1, (E - np.arange(N) / SR) / .7)[:, None]
    y = (mu * .5 * (1 - .5 * env[:, None]) + fx * (1 - .25 * env[:, None])) * fade + v[:, None] * 1.2
    esc(sal, np.tanh(y * 1.05) * .9, SR)

# ---------- dibujo ----------
def dibujar(tl, wav, mp4, muestras=None):
    from playwright.sync_api import sync_playwright
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(s, *a): pass
    raiz = os.path.dirname(FRESCO); srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=raiz)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    chrome = next((p for p in ('/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium') if os.path.exists(p)), None)
    os.makedirs(TR, exist_ok=True); guardar(os.path.join(TR, 'timeline.json'), tl); n = int(tl['end'] * 30)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=['--no-sandbox']); pg = b.new_page()
        pg.goto(f'http://127.0.0.1:{srv.server_port}/fresco/peluche/page.html')
        pg.evaluate("Promise.all(['600 40px Fred','700 40px Fred','800 40px Mont','900 40px Mont'].map(f=>document.fonts.load(f)))"); pg.evaluate('init()')
        cuadro = lambda t: base64.b64decode(pg.evaluate("t=>{render(t);return c.toDataURL('image/jpeg',.95).slice(23)}", t))
        if muestras:
            for i, t in enumerate(muestras): open(os.path.join(TR, f'm{i:02d}.jpg'), 'wb').write(cuadro(t))
        else:
            ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', '30', '-i', '-', '-i', wav, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '44100', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', mp4], stdin=subprocess.PIPE)
            for i in range(n): ff.stdin.write(cuadro(i / 30))
            ff.stdin.close()
            if ff.wait(): raise RuntimeError('ffmpeg falló')
        b.close()
    srv.shutdown()

def controlar(g, mp4, W):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, '<i2').astype('float32') / 32768; q = parecido(' '.join(l['t'] for l in g['lineas']), oir(W, x, 16000)); d = len(x) / 16000
    return q, d, q >= .88 and 18 <= d <= 58
def hacer(g, sal):
    W = whisper(); print('==', g['id'], g['titulo'], flush=True)
    tomas, q = voz(g, W); print('  voz', round(q, 2), flush=True)
    if q < .88: raise RuntimeError(f'la voz no salió clara ({q:.2f})')
    tl, vz, sr = tiempos(g, tomas, W); del W; gc.collect()
    os.makedirs(TR, exist_ok=True); wav = os.path.join(TR, 'mix.wav'); sonido(tl, vz, sr, g, wav); dibujar(tl, wav, sal)
    q, d, ok = controlar(g, sal, whisper()); print(f'  control {q:.2f} · {d:.1f}s · {"OK" if ok else "RECHAZADO"}', flush=True)
    if not ok: os.remove(sal); raise RuntimeError(f'no pasó el control ({q:.2f}, {d:.0f}s)')

def main():
    a = sys.argv[1:]; G = leer(os.path.join(AQUI, 'guiones.json'), []); E = escenas()
    if '--validar' in a:
        mal = 0; ids = [g['id'] for g in G]
        for n, g in enumerate(G):
            e = validar(g, E) + (['id repetido'] if ids.count(g['id']) > 1 else [])
            if n >= 10 and g.get('lineas'):          # variedad (los 10 primeros son la tanda inicial)
                prev = G[max(0, n - 4):n]
                if g['lineas'][0]['e'] in [x['lineas'][0]['e'] for x in prev]: e.append('repite arranque de los 4 anteriores')
                if g.get('formato') in [x.get('formato') for x in prev]: e.append('repite formato de los 4 anteriores')
                if not g.get('porque'): e.append('falta "porque" (qué motor viral usa)')
            if e: mal += 1; print(g['id'], e)
        print(len(G), 'guiones,', mal, 'con problemas,', len([g for g in G if g['id'] not in leer(USADOS, {})]), 'sin usar'); sys.exit(1 if mal else 0)
    if '--id' in a:
        g = next(g for g in G if g['id'] == a[a.index('--id') + 1]); d = a[a.index('--salida') + 1]; os.makedirs(d, exist_ok=True); hacer(g, f"{d}/{g['id']}.mp4"); return
    n = int(a[0]) if a else 3; U = leer(USADOS, {}); hechos = 0; fallas = 0; os.makedirs(COLA, exist_ok=True)
    for g in G:
        if hechos >= n or fallas >= 3: break
        if g['id'] in U or validar(g, E): continue
        hoy = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).strftime('%Y%m%d'); nom = f"{hoy}-{g['id']}"; tmp = os.path.join(TR, nom + '.mp4'); os.makedirs(TR, exist_ok=True)
        try:
            hacer(g, tmp); shutil.move(tmp, os.path.join(COLA, nom + '.mp4'))
            guardar(os.path.join(COLA, nom + '.json'), {'id': nom, 'titulo': 'FRESCO - ' + g['titulo'], 'formato': 'peluche/' + g.get('formato', 'otro'), 'lineas': [l['t'] for l in g['lineas']], 'caption': g['caption'], 'subs': False})
            U[g['id']] = {'fecha': hoy}; hechos += 1
        except Exception as e:
            fallas += 1; print('  FALLÓ', g['id'], str(e)[:300], flush=True); U[g['id']] = {'fecha': hoy, 'error': str(e)[:200]}
        guardar(USADOS, U)
    print('listos:', hechos, '· fallas:', fallas)
    if not hechos and fallas: sys.exit(1)
if __name__ == '__main__': main()
