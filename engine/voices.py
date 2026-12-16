"""Voces gratis con Chatterbox (clonadas de voices/*.wav). Reemplaza a ElevenLabs.

Corre de madrugada en GitHub Actions (workflow `voces`), repartido en varias máquinas a la vez:
  python engine/voices.py prep <fecha>                 -> asigna voz a cada guion del día, suma repeticiones de ganadores,
                                                         imprime matrix=... para el workflow
  python engine/voices.py gen <fecha> --shard i --of N -> genera voice.mp3 + words.json de su parte
  python engine/voices.py one <dir-con-spec.json>      -> prueba local de un guion

Cada guion se genera por frases cortas (1–2 oraciones), se recorta el silencio de cada frase y se unen con 0,25 s.
words.json sale del texto del guion (no de un reconocedor): el tiempo de cada frase es exacto y adentro de la frase
se reparte por sílabas, así los subtítulos muestran exactamente lo que dice el guion.
"""
import os, shutil, sys, re, json, glob, random, subprocess, argparse, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VDIR = f'{ROOT}/voices'
CFG = json.load(open(f'{VDIR}/voces.json'))['voces']
ORDER = ['mujer', 'hombre-A', 'mujer-E', 'hombre-C']          # rotación del día: dos videos seguidos nunca tienen la misma voz
GAP = .25
SR_OUT = 44100

# ---------------- texto ----------------

def frases(text):
    parts = [p.strip() for p in re.split(r'(?<=[.?!…])\s+', text.strip()) if p.strip()]
    out = []
    for p in parts:
        if len(p.split()) <= 18: out.append(p); continue
        cur = ''
        for sub in re.split(r'(?<=[,;:])\s+', p):
            if cur and len((cur + ' ' + sub).split()) > 16: out.append(cur); cur = sub
            else: cur = (cur + ' ' + sub).strip()
        if cur: out.append(cur)
    # frases de 1–3 palabras sueltas suenan cortadas: se pegan a la siguiente
    res = []
    for p in out:
        if res and len(res[-1].split()) <= 3: res[-1] = res[-1] + ' ' + p
        else: res.append(p)
    return res

def _n2w(n):
    try:
        from num2words import num2words
        return num2words(n, lang='es')
    except Exception:
        return str(n)

def para_voz(t):
    """El guion se dice como está escrito; acá solo se pasan a palabras los números y símbolos."""
    t = t.replace('MAREA', 'Marea').replace('ML ', 'Mercado Libre ')
    t = re.sub(r'\$\s?(\d[\d.]*)', lambda m: _n2w(int(m.group(1).replace('.', ''))) + ' pesos', t)
    t = re.sub(r'(\d+)\s?°', lambda m: _n2w(int(m.group(1))) + ' grados', t)
    t = re.sub(r'(\d+)\s?%', lambda m: _n2w(int(m.group(1))) + ' por ciento', t)
    t = re.sub(r'(\d+)\s?x\s?(\d+)', lambda m: _n2w(int(m.group(1))) + ' por ' + _n2w(int(m.group(2))), t)
    t = re.sub(r'\b(\d{1,3}(?:\.\d{3})+|\d+)\b', lambda m: _n2w(int(m.group(1).replace('.', ''))), t)
    t = t.replace('&', ' y ').replace('/', ' ').replace('"', '').replace('“', '').replace('”', '')
    return re.sub(r'\s+', ' ', t).strip()

def silabas(w):
    w = para_voz(w).lower()
    n = len(re.findall(r'[aeiouáéíóúü]+', w))
    return max(1, n)

# ---------------- audio ----------------
_MODEL = None

def model():
    global _MODEL
    if _MODEL is None:
        import torch
        torch.set_num_threads(max(1, os.cpu_count() or 2))
        _orig = torch.load
        def _load(*a, **k):
            k.setdefault('map_location', 'cpu'); return _orig(*a, **k)
        torch.load = _load
        import perth                                             # marca de agua: si su dependencia falta, la de prueba
        if getattr(perth, 'PerthImplicitWatermarker', None) is None: perth.PerthImplicitWatermarker = perth.DummyWatermarker
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        _MODEL = ChatterboxMultilingualTTS.from_pretrained(device='cpu')
    return _MODEL

def trim(x, sr, thr=.012, pad=.06):
    import numpy as np
    a = np.abs(x); f = int(sr * .02)
    if len(a) < f * 3: return x
    env = np.array([a[i:i + f].max() for i in range(0, len(a) - f, f)])
    lim = max(thr, env.max() * .04)
    on = np.where(env > lim)[0]
    if not len(on): return x
    s = max(0, on[0] * f - int(pad * sr)); e = min(len(x), (on[-1] + 1) * f + int(pad * sr))
    return x[s:e]

def gen_frase(m, txt, ref, ex, cfg, seed):
    import torch, numpy as np
    exp = sum(silabas(w) for w in txt.split()) / 5.8           # segundos esperables (~5,8 sílabas/s)
    best = None
    for k in range(3):
        torch.manual_seed(seed + k * 7919)
        wav = m.generate(para_voz(txt), language_id='es', audio_prompt_path=ref, exaggeration=ex, cfg_weight=cfg)
        x = trim(wav.squeeze(0).cpu().numpy().astype('float32'), m.sr)
        d = len(x) / m.sr
        ok = .5 * exp <= d <= 2.1 * exp + .6                       # ni cortada ni con relleno/alucinación
        if best is None or abs(d - exp) < abs(best[1] - exp): best = (x, d)
        if ok: return x
        print(f'  reintento ({d:.1f}s, esperaba ~{exp:.1f}s): {txt[:50]}', flush=True)
    return best[0]

def voz_de(spec, i):
    v = spec.get('voz')
    return v if v in CFG else ORDER[i % len(ORDER)]

def generar(d, voz, seed=1):
    import numpy as np
    spec = json.load(open(f'{d}/spec.json'))
    m = model(); c = CFG[voz]; ref = f'{VDIR}/{c["ref"]}'
    sr = m.sr; parts, words, t = [], [], 0.0
    sys.path.insert(0, f'{os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}/herramientas')
    from comun import cta_voz
    for k, fr in enumerate(frases(cta_voz(spec['voice_text'], spec.get('cta')))):
        x = gen_frase(m, fr, ref, c['exaggeration'], c['cfg_weight'], seed * 101 + k)
        dur = len(x) / sr
        toks = fr.split()
        wts = [silabas(w) + (.7 if re.search(r'[,;:]$', w) else 0) for w in toks]
        tot = sum(wts); a = t + .03; span = max(.1, dur - .1)
        for w, wt in zip(toks, wts):
            b = a + span * wt / tot
            pause = .7 / tot * span if re.search(r'[,;:]$', w) else 0
            words.append([w, round(a, 3), round(b - pause, 3)]); a = b
        parts.append(x); parts.append(np.zeros(int(sr * GAP), 'float32')); t += dur + GAP
    audio = np.concatenate(parts[:-1])
    wav = f'{d}/_voz.wav'
    import wave
    with wave.open(wav, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((np.clip(audio, -1, 1) * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', 'highpass=f=70,loudnorm=I=-15:TP=-1.5:LRA=9', '-ar', str(SR_OUT),
                    '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '80k', f'{d}/voice.mp3'], check=True)
    os.remove(wav)
    json.dump(words, open(f'{d}/words.json', 'w'), ensure_ascii=False)
    spec['voz'] = voz; json.dump(spec, open(f'{d}/spec.json', 'w'), ensure_ascii=False, indent=1)
    print(os.path.basename(d), voz, len(words), 'palabras', round(words[-1][2], 1), 's', flush=True)

# ---------------- ganadores ----------------

def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d

def raiz(sid):
    s = J(f'{ROOT}/library/{sid}/spec.json', {}) or {}
    return s.get('repite_de') or sid

def ganadores(date, cupo):
    """Videos con buen indicio (para repetir con otra voz). Sin métricas no se repite nada."""
    if cupo <= 0: return []
    met = J(f'{ROOT}/state/metrics.json', {}) or {}
    last = J(f'{ROOT}/state/last_posted.json', {}) or {}
    D = dt.date.fromisoformat(date)
    vals = sorted(v['avg_views'] for v in met.values() if isinstance(v.get('avg_views'), (int, float)))
    if len(vals) < 5: return []
    med = vals[len(vals) // 2]; p80 = vals[int(len(vals) * .8)]
    umbral = max(float(os.environ.get('WIN_MIN_VIEWS', 400)), 1.4 * med, p80)
    # agrupar por video original (una repetición que rinde cuenta para su original)
    por = {}
    for sid, v in met.items():
        if not isinstance(v.get('avg_views'), (int, float)): continue
        r = raiz(sid); por.setdefault(r, []).append((sid, v['avg_views']))
    out = []
    for r, lst in por.items():
        best = max(x[1] for x in lst)
        if best < umbral: continue
        ult = max((last.get(s, '0000') for s, _ in lst), default='0000')
        if ult > (D - dt.timedelta(days=int(os.environ.get('WIN_GAP_DAYS', 4)))).isoformat(): continue
        if len(lst) > int(os.environ.get('WIN_MAX_REPEATS', 3)): continue
        if not os.path.exists(f'{ROOT}/library/{r}/spec.json'): continue
        out.append((best, r, len(lst)))
    out.sort(reverse=True)
    return [(r, n) for _, r, n in out[:cupo]]

# ---------------- comandos ----------------

def specs_del_dia(date):
    return sorted(os.path.dirname(p) for p in glob.glob(f'{ROOT}/specs/{date}/*/spec.json'))

def prep(date, shards):
    sys.path.insert(0, f'{ROOT}/engine')
    import ramp
    import mix
    nuevos = [d for d in specs_del_dia(date) if not J(f'{d}/spec.json', {}).get('repite_de')]
    vz = mix.asignar('voz', len(nuevos), date)               # parejo hasta tener datos; después ~70% a la que gana
    for i, d in enumerate(nuevos):
        s = J(f'{d}/spec.json')
        if s.get('voz') not in CFG: s['voz'] = vz[i] if vz[i] in CFG else ORDER[i % len(ORDER)]; json.dump(s, open(f'{d}/spec.json', 'w'), ensure_ascii=False, indent=1)
    cupo = ramp.cap('ig', date) - len(nuevos)
    cupo = min(cupo, int(os.environ.get('WIN_MAX_PER_DAY', 8)))
    for r, n in ganadores(date, cupo):
        s = J(f'{ROOT}/library/{r}/spec.json'); sid = f'{date}-r-{r}'[:60]
        d = f'{ROOT}/specs/{date}/{sid}'
        if os.path.exists(d): continue
        os.makedirs(d, exist_ok=True)
        viejo = s.get('voz') or 'mujer'
        otro = None
        if n % 2 == 1:                     # repeticiones impares: misma voz, OTRO visual (formatos/cruces.py) -> no gasta GPU
            try:
                sys.path.insert(0, f'{ROOT}/formatos'); import cruces
                if cruces.tags(s)['guion'] in cruces.guiones(): otro = cruces.otro_visual(s, sid)
            except Exception as e: print('cruces', e, file=sys.stderr)
        if otro and os.path.exists(f'{ROOT}/library/{r}/voice.mp3'):
            s.update({'id': sid, 'repite_de': r, 'visual': otro})
            for nm in ('voice.mp3', 'words.json'): shutil.copy(f'{ROOT}/library/{r}/{nm}', f'{d}/{nm}')
            json.dump(s, open(f'{d}/spec.json', 'w'), ensure_ascii=False, indent=1)
            print('repite ganador', r, 'con otro visual:', otro, file=sys.stderr); continue
        s.update({'id': sid, 'repite_de': r, 'voz': ORDER[(ORDER.index(viejo) + 1 + n) % len(ORDER)] if viejo in ORDER else 'hombre-A'})
        json.dump(s, open(f'{d}/spec.json', 'w'), ensure_ascii=False, indent=1)
        print('repite ganador', r, 'con voz', s['voz'], file=sys.stderr)
    falta = [d for d in specs_del_dia(date) if not os.path.exists(f'{d}/voice.mp3')]
    n = max(1, min(shards, len(falta)))
    print(f'{len(falta)} guiones sin voz, {n} máquinas', file=sys.stderr)
    print('matrix=' + json.dumps([i for i in range(n)] if falta else []))
    print(f'shards={n}')

def gen(date, shard, of):
    todo = [d for d in specs_del_dia(date) if not os.path.exists(f'{d}/voice.mp3')]
    mine = [d for i, d in enumerate(todo) if i % of == shard]
    print(f'máquina {shard}/{of}: {len(mine)} guiones', flush=True)
    errs = 0
    for d in mine:
        s = J(f'{d}/spec.json', {})
        try: generar(d, s.get('voz') if s.get('voz') in CFG else 'mujer', seed=random.Random(d).randrange(10**6))
        except Exception as e:
            errs += 1; print('ERROR', os.path.basename(d), str(e)[:300], flush=True)
    if errs and errs == len(mine): sys.exit(1)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('arg')
    ap.add_argument('--shard', type=int, default=0); ap.add_argument('--of', type=int, default=1); ap.add_argument('--shards', type=int, default=10)
    ap.add_argument('--voz', default=None)
    a = ap.parse_args()
    if a.cmd == 'prep': prep(a.arg, a.shards)
    elif a.cmd == 'gen': gen(a.arg, a.shard, a.of)
    elif a.cmd == 'dir':          # carpeta con subcarpetas <id>/spec.json (pruebas de formatos): genera las que no tienen voz
        todo = sorted(os.path.dirname(p) for p in glob.glob(f'{os.path.abspath(a.arg)}/*/spec.json') if not os.path.exists(os.path.join(os.path.dirname(p), 'voice.mp3'))
                      and not (J(p, {}) or {}).get('personaje'))      # los títeres usan su propia voz (Piper, formatos/titeres/voz.py)
        if a.cmd == 'dir' and a.shard < 0: print(json.dumps(list(range(len(todo))))); sys.exit(0)
        for i, d in enumerate(todo):
            if i % a.of != a.shard: continue
            s = J(f'{d}/spec.json', {})
            if not (s.get('voice_text') or '').strip(): continue
            generar(d, s.get('voz') if s.get('voz') in CFG else 'mujer', seed=random.Random(d).randrange(10**6))
    elif a.cmd == 'one':
        s = J(f'{a.arg}/spec.json', {}); generar(a.arg, a.voz or s.get('voz') or 'mujer')
