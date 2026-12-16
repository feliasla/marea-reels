"""Piezas comunes a todas las herramientas de video (HyperFrames, Animate, FFmpeg Skill, Blender).

Reglas fijas para todos los videos:
  * El producto y los chicos son SIEMPRE tomas reales (assets/clips). Lo generado (IA, 3D, dibujo en código)
    va solo de fondo, marco o efecto, nunca reemplaza a la pileta ni a los chicos.
  * Subtítulos: blancos, la palabra que suena en verde, sobre una caja negra sutil (subs_ass()).
  * Cierre: CTA = "Encontralo en Mercado Libre (Marea) o en la web".
  * Los clips del editor traen textos quemados: se usan recortados a su zona limpia (clip_limpio()).
"""
import os, re, json, math, random, subprocess, hashlib, functools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIPS = f'{ROOT}/assets/clips'
FONTS = f'{ROOT}/fonts'
CACHE = os.environ.get('HERR_CACHE', f'{ROOT}/out/_herr')
W, H, FPS = 1080, 1920, 30

CTA = 'Encontralo en Mercado Libre (Marea) o en la web'
CTA_CORTO = ('Encontralo en', 'Mercado Libre', '(Marea) o en la web')
CTA_VOZ = 'Encontralo en Mercado Libre como Marea, o en la web.'
NOMBRES = {'soak': 'Soak N Splash', 'jirafa': 'Jirafa', 'ballena': 'Ballena', 'rip': 'Rip Curve', 'parque': 'Parque acuático'}

VERDE = (43, 227, 90)        # palabra activa
BLANCO = (255, 255, 255)


def sh(*a, **k):
    k.setdefault('check', True)
    return subprocess.run([str(x) for x in a], **k)


def dur(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


# ------------------------------------------------------------------ voz y CTA

def cta_voz(texto, cta=None):
    """Reemplaza la última frase que nombra Mercado Libre por el CTA fijo (la usa voices.py antes de generar).
    Los cierres que no venden (cta "compartir" o "comentario": "Mandáselo a…", "Comentá PILETA…") quedan como están.
    cta "venta" (cierre agresivo de curiosidad-2d, ej. "Pedila hoy: buscá MAREA en Mercado Libre.") también queda tal cual
    si la última frase ya nombra Mercado Libre."""
    if cta == 'venta' and re.search(r'mercado\s*libre', re.split(r'(?<=[.?!…])\s+', texto.strip())[-1], re.I): return texto.strip()
    if cta in ('compartir', 'comentario') or re.search(r'(mand|envi)[aá]selo a|coment[aá]\s+pileta', texto[-140:], re.I): return texto.strip()
    fr = re.split(r'(?<=[.?!…])\s+', texto.strip())
    for i in range(len(fr) - 1, max(-1, len(fr) - 3), -1):
        if re.search(r'mercado\s*libre|buscá\s+marea', fr[i], re.I):
            pre = re.split(r'[,:]', fr[i])[0].strip()          # "La Soak N Splash, buscá…" -> se queda el nombre
            keep = pre if len(pre.split()) <= 5 and not re.search(r'mercado|buscá|marea|web', pre, re.I) else ''
            fr[i] = (keep + '. ' if keep else '') + CTA_VOZ; return ' '.join(fr)
    return texto.strip() + ' ' + CTA_VOZ


def voz(spec_dir, tmp):
    """voice.mp3 + words.json del guion. Si la voz es vieja (termina en "buscá Marea en Mercado Libre"), se corta
    esa última frase y el CTA nuevo queda en pantalla. Devuelve (wav, words, dur, dijo_cta)."""
    words = [list(w) for w in json.load(open(f'{spec_dir}/words.json'))]
    txt = ' '.join(w[0] for w in words)
    dijo = 'encontralo en mercado libre' in txt.lower() and 'web' in txt.lower()[-60:]
    try: cta = json.load(open(f'{spec_dir}/spec.json')).get('cta')
    except Exception: cta = None
    if cta in ('venta', 'compartir', 'comentario'): dijo = True      # cierre propio del formato ("Pedila hoy: buscá MAREA…"): no se corta
    cut = None
    if not dijo:
        idx = [i for i, w in enumerate(words) if re.search(r'mercado|marea', w[0], re.I) and i > len(words) - 14]
        if idx:
            s = idx[0]
            while s > 0 and not re.search(r'[.?!…]$', words[s - 1][0]): s -= 1
            cut = words[s][1] - .04; words = words[:s]
    out = f'{tmp}/voz.wav'
    af = 'afade=t=out:st={:.2f}:d=0.06'.format(cut - .06) if cut else 'anull'
    sh('ffmpeg', '-v', 'error', '-y', '-i', f'{spec_dir}/voice.mp3', *(['-t', f'{cut:.3f}'] if cut else []), '-af', af, '-ar', '48000', '-ac', '1', out)
    return out, words, (cut or words[-1][2] + .1), dijo


def grupos(words, maxw=3, maxc=16):
    """Agrupa las palabras en renglones cortos para subtítulos (corta en puntuación)."""
    G, cur = [], []
    for w in words:
        cur.append(w)
        n = sum(len(x[0]) + 1 for x in cur)
        if len(cur) >= maxw or n >= maxc or re.search(r'[.?!…,:;]$', w[0]):
            G.append(cur); cur = []
    if cur: G.append(cur)
    return G


STOP = set('el la los las un una unos unas de del y a al en con por para que se te tu tus su sus mi es era fue lo le les ya no si más muy hay pero como cuando'.split())


def frases_escena(words, maxd=3.4):
    """Frases del guion para cortar escenas: en . ? ! (y en coma si la frase es larga); en un quiz, cada opción A) B) C) aparte."""
    out, cur = [], []
    for w in words:
        if cur and re.match(r'^[A-C]\)$', w[0]): out.append(cur); cur = []
        cur.append(w)
        if re.search(r'[.?!…]$', w[0]) or (re.search(r'[,;:]$', w[0]) and cur[-1][2] - cur[0][1] > maxd): out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def clave(f):
    """La palabra fuerte de una frase (para carteles): la última de 4+ letras que no sea de relleno."""
    ws = [re.sub(r'[^\wáéíóúñü]', '', w[0]) for w in f]
    c = [w for w in ws if len(w) >= 4 and w.lower() not in STOP]
    return (c[-1] if c else ws[-1]).upper()


# ------------------------------------------------------------------ subtítulos (regla fija)

def _ass_col(rgb, a=0):
    r, g, b = rgb; return f'&H{a:02X}{b:02X}{g:02X}{r:02X}'


def _t(s):
    s = max(0, s); h = int(s // 3600); m = int(s % 3600 // 60); return f'{h}:{m:02d}:{s % 60:05.2f}'


def subs_ass(words, path, y=1340, size=66, maxw=3, upper=False, hasta=None):
    """Blanco + palabra activa en verde, sobre caja negra sutil (BorderStyle 3 = caja por renglón).
    y = centro vertical del renglón en px (1080x1920). Un evento por palabra: el renglón entero, la que suena en verde."""
    st = (f'Style: S,Marea Sans XB,{size},{_ass_col(BLANCO)},{_ass_col(BLANCO)},{_ass_col((0, 0, 0), 0x80)},{_ass_col((0, 0, 0), 0x80)},'
          f'0,0,0,0,100,100,0,0,3,18,0,5,60,60,0,1')
    st2 = (f'Style: T,Marea Sans XB,{size},{_ass_col(BLANCO)},{_ass_col(BLANCO)},{_ass_col((0, 0, 0), 0xFF)},{_ass_col((0, 0, 0), 0xFF)},'
           f'0,0,0,0,100,100,0,0,1,0,0,5,60,60,0,1')
    L = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 2', 'ScaledBorderAndShadow: yes', '',
         '[V4+ Styles]', 'Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,'
         'ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding', st, st2, '',
         '[Events]', 'Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text']
    G = grupos(words, maxw)
    for gi, g in enumerate(G):
        g_end = (G[gi + 1][0][1] if gi + 1 < len(G) else g[-1][2] + .35)
        if hasta: g_end = min(g_end, hasta)
        for k, (wd, a, b) in enumerate(g):
            a0 = g[0][1] if k == 0 else a
            b0 = g[k + 1][1] if k + 1 < len(g) else g_end
            parts = []
            for j, (w2, _, _) in enumerate(g):
                t = (w2.upper() if upper else w2).replace('{', '(').replace('}', ')')
                parts.append(('{\\c' + _ass_col(VERDE) + '}' + t + '{\\c' + _ass_col(BLANCO) + '}') if j == k else t)
            pop = '{\\fscx104\\fscy104\\t(0,90,\\fscx100\\fscy100)}' if k == 0 else ''
            plano = ' '.join((w2.upper() if upper else w2).replace('{', '(').replace('}', ')') for w2, _, _ in g)
            L.append(f'Dialogue: 0,{_t(a0)},{_t(b0)},S,,0,0,0,,{{\\pos({W // 2},{y})\\1a&HFF&}}{pop}' + plano)   # caja de una pieza
            L.append(f'Dialogue: 1,{_t(a0)},{_t(b0)},T,,0,0,0,,{{\\pos({W // 2},{y})}}{pop}' + ' '.join(parts))   # texto + palabra en verde
    open(path, 'w').write('\n'.join(L) + '\n')
    return path


# ------------------------------------------------------------------ clips reales

def indice(todas=False):
    """Tomas reales. Sin las borrosas o movidas (herramientas/nitidez.py): ningún video sale con el producto fuera de foco."""
    idx = json.load(open(f'{CLIPS}/index.json'))
    return idx if todas else [c for c in idx if not c.get('borrosa')]


def zona_limpia(c):
    """Recorte vertical (y0, y1 en fracción) sin los textos quemados del clip de origen."""
    if 'editor' in c['tags']: return (0.0, 0.57)       # subtítulos del editor a ~62–68% de la altura
    return (0.30, 1.0)                                  # títulos de los clips numerados arriba (15–28%)


def elegir(producto, n, seed, con_chicos=True, evitar=()):
    """n clips reales del producto, mezclando producto solo y chicos usándolo (si hay)."""
    otros = {'soak', 'jirafa', 'ballena', 'rip', 'parque', 'combo'} - {producto}
    C = [c for c in indice() if producto in c['tags'] and not (otros & set(c['tags']))      # solo ese producto (sin combos)
         and c['file'] not in evitar and c.get('revisada', True) is not False]
    rnd = random.Random(seed)
    con = [c for c in C if 'sinproducto' not in c['tags']]
    rnd.shuffle(con)
    acc = [c for c in con if 'editor' in c['tags']]       # tomas con chicos usando la pileta
    prod = [c for c in con if 'editor' not in c['tags']]   # producto armado
    out = []
    while len(out) < n and (acc or prod):
        src = acc if (con_chicos and acc and (len(out) % 3 != 1 or not prod)) else (prod or acc)
        out.append(src.pop(0))
    return out


BANDA = (0.575, 0.715)   # franja de subtítulos quemados en los clips del editor (fracción de la altura)


def clip_limpio(c, w, h, t=None, ss=0.0, speed=1.0, extra='', modo='recorte'):
    """Clip real sin los textos quemados, encuadrado a w×h (cover), 30 fps, sin audio. Cacheado.
    modo='recorte': se queda con la zona limpia (ventanas, tarjetas).
    modo='completo': cuadro entero; en los clips del editor la franja de subtítulos viejos se desenfoca
                     (ahí van nuestros subtítulos, ver BANDA). Los numerados vuelven a 'recorte'."""
    if modo == 'completo' and 'editor' not in c['tags']: modo = 'recorte'
    y0, y1 = zona_limpia(c) if modo == 'recorte' else (0.0, 1.0)
    key = hashlib.md5(json.dumps([c['file'], w, h, t, ss, speed, extra, y0, y1, modo]).encode()).hexdigest()[:10]
    os.makedirs(CACHE, exist_ok=True); out = f'{CACHE}/{key}.mp4'
    if os.path.exists(out): return out
    pre = f'crop=iw:ih*{y1 - y0:.3f}:0:ih*{y0:.3f}'
    if modo == 'completo':
        b0, b1 = BANDA
        pre = (f'split[a][b];[b]crop=iw:ih*{b1 - b0:.3f}:0:ih*{b0:.3f},boxblur=22:3,eq=brightness=-0.05[bb];'
               f'[a][bb]overlay=0:H*{b0:.3f}')
    vf = (f'{pre},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},'
          f'setpts={1 / speed:.4f}*PTS,fps={FPS}' + (',' + extra if extra else ''))
    a = ['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-ss', f'{ss:.2f}', '-i', f'{CLIPS}/{c["file"]}']
    a += ['-t', f'{t if t else c["dur"] / speed:.3f}', '-an', '-filter_complex' if modo == 'completo' else '-vf', vf,
          '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out]
    sh(*a); return out


def frames_jpg(c, w, h, t, carpeta, fps=FPS, ss=0.0):
    """Cuadros JPG de un clip limpio (para Blender y para los motores de canvas)."""
    os.makedirs(carpeta, exist_ok=True)
    src = clip_limpio(c, w, h, t=t, ss=ss)
    sh('ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', f'fps={fps}', '-q:v', '3', f'{carpeta}/%04d.jpg')
    return sorted(os.listdir(carpeta))


# ------------------------------------------------------------------ cierre común

def con_musica(red=None):
    """¿Lleva cama musical este destino? config/musica.json; el destino sale de MAREA_RED (ig / buffer)."""
    red = red or os.environ.get('MAREA_RED', 'ig')
    try: return bool(json.load(open(f'{ROOT}/config/musica.json')).get(red, True))
    except Exception: return True


def silencio(d, path):
    sh('ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-t', f'{d:.3f}', path)
    return path


def musica(d, path, seed=1, bpm=None):
    """Cama musical sintetizada (la misma que usa el motor), sin licencias."""
    import sys; sys.path.insert(0, f'{ROOT}/engine')
    from motion import music
    music(d, path)
    return path


def cerrar(video, voz_wav, words, out, sub_y=1340, sub_size=66, musica_db=-17, upper=False, sin_subs_desde=None, tmp=None, musica_path=None):
    """video mudo (1080x1920) + voz + música → subtítulos con la regla fija → out.mp4 (h264, AAC, -14 LUFS)."""
    tmp = tmp or os.path.dirname(out)
    D = dur(video)
    ass = subs_ass(words, f'{tmp}/subs.ass', y=sub_y, size=sub_size, upper=upper, hasta=sin_subs_desde)
    mus = (musica_path or musica(D, f'{tmp}/musica.wav')) if con_musica() else silencio(D, f'{tmp}/musica.wav')
    fc = (f'[1:a]aresample=48000,apad,atrim=0:{D:.3f},asplit[v][vs];[2:a]aresample=48000,aformat=channel_layouts=mono,apad,volume={musica_db}dB,atrim=0:{D:.3f}[m];'
          f'[m][vs]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[md];[v][md]amix=inputs=2:normalize=0,'
          f'loudnorm=I=-14:TP=-1.2:LRA=9[a];'
          f"[0:v]subtitles='{ass}':fontsdir='{FONTS}',format=yuv420p[vo]")
    sh('ffmpeg', '-v', 'error', '-y', '-i', video, '-i', voz_wav, '-i', mus, '-filter_complex', fc, '-map', '[vo]', '-map', '[a]',
       '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-profile:v', 'high', '-r', str(FPS), '-c:a', 'aac', '-b:a', '160k', '-ar', '48000',
       '-movflags', '+faststart', '-t', f'{D:.3f}', out)
    return out


def guion(spec_dir):
    s = json.load(open(f'{spec_dir}/spec.json'))
    return s
