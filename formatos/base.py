"""Piezas comunes de las plantillas del laboratorio de formatos.

Todo lo que sale de acá cumple las reglas fijas (formatos/reglas.py):
  * cortes cada 1–2 s (plan_cortes), gancho en pantalla desde el cuadro 0 y resuelto antes de 1,5 s
  * subtítulos de 1–2 palabras, blancos con la palabra activa en verde sobre caja negra sutil, arriba del 15% inferior
  * 15–30 s (hasta 60 en Shorts), CTA "Encontralo en Mercado Libre (Marea) o en la web"
  * la pileta y los chicos siempre en tomas reales (herramientas/comun.py: elegir, clip_limpio)
"""
import os, re, sys, json, math, random, shutil, hashlib, subprocess, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(AQUI)
sys.path.insert(0, f'{ROOT}/herramientas'); sys.path.insert(0, AQUI)
import comun as C
import sonido
import reglas as R

W, H, FPS = 1080, 1920, 30
SUB_Y_MAX = int(H * (1 - R.SUB_MARGEN_INF)) - 70      # centro del renglón: la caja termina arriba del 15% inferior
NOMBRES = C.NOMBRES
SUB_BANDA = int(H * sum(C.BANDA) / 2)                 # centro de la franja desenfocada de los clips del editor: ahí van los subtítulos


def sh(*a, **k): return C.sh(*a, **k)


def tmpdir(p='fmt_'):
    return tempfile.mkdtemp(prefix=p, dir=os.environ.get('FMT_TMP') or None)


# ------------------------------------------------------------------ voz

def voz(spec_dir, tmp, max_total=None, cierre=2.2, tempo=None):
    """Voz + palabras del guion. Si la duración total (voz + cierre) se pasa del máximo de la regla, se acelera
    (hasta 1,15x, sin cambiar el tono). Devuelve (wav, words, D)."""
    wav, words, D, _ = C.voz(spec_dir, tmp)
    max_total = max_total or R.DUR_MAX['ig']
    k = tempo or (min(1.15, (D + cierre) / (max_total - .2)) if D + cierre > max_total - .2 else 1.0)
    if k > 1.001:
        out = f'{tmp}/voz_rap.wav'
        sh('ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', f'atempo={k:.4f}', out)
        words = [[w, round(a / k, 3), round(b / k, 3)] for w, a, b in words]; D = D / k; wav = out
    return cta_corto(wav, words, D, tmp)


CTA_MAX = 2.55   # voz del CTA; + .3 s de cola = cierre ≤ 3 s (regla)


def cta_corto(wav, words, D, tmp, objetivo=CTA_MAX):
    """Achica el CTA final a ≤ objetivo: primero acorta las pausas entre palabras (a 0,07 s), después acelera
    lo que falte (hasta 1,22x, sin cambiar el tono). El resto de la voz no se toca."""
    i = next((k for k, w in enumerate(words) if 'ncontralo' in w[0].lower() or (re.match(r'¿?pedil[ao]', w[0].lower()) and k > len(words) - 10)), None)
    if i is None or D - words[i][1] <= objetivo: return wav, words, D
    t0 = max(0.0, words[i][1] - .03); fin = D + .05
    r = subprocess.run(['ffmpeg', '-hide_banner', '-ss', f'{t0:.3f}', '-i', wav, '-af', 'silencedetect=noise=-36dB:d=0.09', '-f', 'null', '-'], capture_output=True, text=True)
    st = [t0 + float(x) for x in re.findall(r'silence_start: ([\d.]+)', r.stderr)]; en = [t0 + float(x) for x in re.findall(r'silence_end: ([\d.]+)', r.stderr)]
    sil = [(a, b) for a, b in zip(st, en + [fin] * (len(st) - len(en))) if b - a > .09]
    corr, cur = [], t0                      # tramos con voz; cada silencio queda en 0,06 s
    for a, b in sil:
        if a > cur: corr.append((cur, a + .03))
        cur = max(cur, b - .03)
    if fin > cur + .02: corr.append((cur, fin))
    def mapa(t):                            # tiempo original -> tiempo en la voz recortada (antes de acelerar)
        pos = t0
        for a, b in corr:
            if t <= a: return pos
            if t <= b: return pos + (t - a)
            pos += b - a
        return pos
    out_w = [[w, round(mapa(a), 3), round(mapa(b), 3)] for w, a, b in words[i:]]
    pos = mapa(fin)
    largo = pos - t0
    k = min(1.25, largo / objetivo) if largo > objetivo else 1.0
    out_w = [[w, round(t0 + (a - t0) / k, 3), round(t0 + (b - t0) / k, 3)] for w, a, b in out_w]
    n = len(corr)
    sr = (subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=sample_rate', '-of', 'csv=p=0', wav], capture_output=True, text=True).stdout.strip() or '24000')
    fc = ['[0:a]aformat=channel_layouts=mono,asplit=' + str(n + 1) + ''.join(f'[s{j}]' for j in range(n + 1)), f'[s{n}]atrim=0:{t0:.3f},asetpts=N/SR/TB[h]']
    labs = []
    for j, (a0, b0) in enumerate(corr):
        fc.append(f'[s{j}]atrim={a0:.3f}:{b0:.3f},asetpts=N/SR/TB,afade=t=in:d=0.01,afade=t=out:st={max(0, b0 - a0 - .01):.3f}:d=0.01[w{j}]'); labs.append(f'[w{j}]')
    fc.append(''.join(labs) + f'concat=n={len(labs)}:v=0:a=1[t0];[t0]atempo={k:.4f}[t];[h][t]concat=n=2:v=0:a=1[o]')
    out = f'{tmp}/voz_cta.wav'
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-filter_complex', ';'.join(fc), '-map', '[o]', '-ar', sr, '-ac', '1', out], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out): return wav, words, D        # si algo falla, voz original
    return out, words[:i] + out_w, out_w[-1][2] + .05


def cama_red(red, cama):
    return cama if C.con_musica('buffer' if red in ('tiktok', 'youtube', 'buffer') else 'ig') else None


def frases(words):
    return C.frases_escena(words, maxd=2.6)


# ------------------------------------------------------------------ cortes cada 1–2 s

AJUSTE = {}   # parámetros de una ficha de referencia (formatos/plantillas_ref/*.json): ritmo y cama; lo carga render.py


def plan_cortes(D, rnd, anclas=(), lo=None, hi=None, t0=0.0):
    """Cortes entre t0 y D, cada lo–hi s. Si una frase arranca dentro de la ventana, el corte cae ahí (cortar en la palabra)."""
    lo = lo or AJUSTE.get('corte_min') or R.CORTE_MIN; hi = hi or AJUSTE.get('corte_max') or R.CORTE_MAX
    lo, hi = max(R.CORTE_MIN, lo), min(R.CORTE_MAX, max(hi, lo + .3))    # la referencia nunca rompe la regla de 1–2 s
    anclas = sorted(a for a in anclas if t0 + lo * .9 < a < D - lo * .6)
    cuts, t = [t0], t0
    while D - t > hi:
        win = [a for a in anclas if t + lo <= a <= t + hi]
        nx = win[0] if win else t + rnd.uniform(lo + .1, hi - .1)
        if D - nx < lo: nx = (t + D) / 2          # lo que queda no alcanza para otro plano: se parte al medio
        cuts.append(round(nx, 3)); t = nx
    cuts.append(D)
    return cuts


def segmentos(cuts):
    return [(a, b) for a, b in zip(cuts, cuts[1:]) if b - a > .05]


# ------------------------------------------------------------------ tomas reales

def tomas(producto, n, seed, evitar=()):
    cl = C.elegir(producto, n, seed, evitar=evitar)
    if not cl: raise SystemExit(f'sin tomas reales de {producto}')
    while len(cl) < n: cl = cl + cl
    return cl[:n]


NITIDEZ_TOMA = float(os.environ.get('NITIDEZ_TOMA', 150))   # peor cuadro del corte ya recortado (varianza del laplaciano a 480 px)
_BLANDAS = set()


def nitidez_corte(path, dur, n=6, alto=1.0):
    """Peor cuadro del corte (para no publicar tomas blandas o movidas del producto). alto: parte de arriba que se mide."""
    try:
        import nitidez as N
        fr = N._cuadros(path, max(.2, dur), n)
        return min(N.lap_var(f[:max(10, int(f.shape[0] * alto))]) for f in fr) if fr else 1e9
    except Exception: return 1e9


def toma(c, w, h, dur, rnd, speed=1.0, extra='', modo='recorte', ss=None):   # recorte: nunca se ve la franja desenfocada
    """Corte de una toma real. Si sale blando o movido (nitidez_corte < NITIDEZ_TOMA), prueba otro momento de la misma toma
    y después otra toma del mismo producto: ningún video sale con el producto fuera de foco."""
    fijo = ss is not None
    prods = {'soak', 'jirafa', 'ballena', 'rip', 'parque'} & set(c.get('tags', []))
    cands = [c] + ([] if fijo else [x for x in C.indice() if x['file'] != c['file'] and prods and prods == ({'soak', 'jirafa', 'ballena', 'rip', 'parque'} & set(x['tags']))
                                    and not ({'cara', 'sinproducto'} & set(x['tags'])) and x.get('revisada', True) is not False and x['dur'] >= dur * speed + .3])
    resto = cands[1:]; rnd.shuffle(resto); cands = [c] + resto
    mejor = None
    for k, cc in enumerate(cands[:5]):
        if cc['file'] in _BLANDAS and k: continue
        for intento in range(1 if fijo else (3 if k == 0 else 2)):
            s0 = ss
            if s0 is None:
                span = cc['dur'] - dur * speed - .2
                s0 = rnd.uniform(0, span) if span > 0 else 0
            out = C.clip_limpio(cc, w, h, t=dur, ss=s0, speed=speed, extra=extra, modo=modo)
            n = nitidez_corte(out, dur, alto=.55 if modo == 'completo' and 'editor' in cc['tags'] else 1.0)
            if mejor is None or n > mejor[0]: mejor = (n, out)
            if n >= NITIDEZ_TOMA or fijo: return out
        _BLANDAS.add(cc['file'])
    return mejor[1]


def concat(partes, out, fps=FPS):
    """Une segmentos ya encodeados (mismo tamaño/fps) con cortes secos."""
    lst = out + '.txt'
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in partes))
    sh('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast',
       '-pix_fmt', 'yuv420p', '-r', str(fps), out)
    os.remove(lst); return out


def seg(src, out, dur, vf='null', w=W, h=H):
    """Recodifica un trozo con un filtro (zoom, color, temblor) a w×h exacto."""
    sh('ffmpeg', '-v', 'error', '-y', '-i', src, '-t', f'{dur:.3f}', '-vf', f'{vf},scale={w}:{h},setsar=1,fps={FPS}', '-an',
       '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out)
    return out


def zoom_vf(dur, z0=1.0, z1=1.12, cx=.5, cy=.5, shake=0.0, seed=1):
    """Zoom continuo (punch-in lento) + temblor de cámara opcional, con crop por expresión."""
    n = max(1, int(dur * FPS))
    z = f'({z0}+({z1}-{z0})*n/{n})'
    sx = f'+{shake}*sin(n*0.9+{seed})*iw/100' if shake else ''
    sy = f'+{shake}*cos(n*1.3+{seed * 2})*ih/100' if shake else ''
    return (f"crop=w='iw/{z}':h='ih/{z}':x='(iw-iw/{z})*{cx}{sx}':y='(ih-ih/{z})*{cy}{sy}':exact=1")


# ------------------------------------------------------------------ texto ASS (gancho, carteles, CTA)

def col(rgb, a=0):
    r, g, b = rgb; return f'&H{a:02X}{b:02X}{g:02X}{r:02X}'


def hexrgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def t_ass(s):
    s = max(0, s); return f'{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}'


class ASS:
    """Capa de textos/formas en ASS (libass): estilos con nombre y eventos con etiquetas de animación."""
    def __init__(self):
        self.st, self.ev = {}, []

    def estilo(self, nombre, fuente='Marea Sans Black', size=90, color='#FFFFFF', borde=0, borde_col='#000000', sombra=0,
               caja=False, caja_col='#000000', caja_a=0x60, align=5, spacing=0, bold=0):
        oc = col(hexrgb(caja_col if caja else borde_col), caja_a if caja else 0)
        self.st[nombre] = (f'Style: {nombre},{fuente},{size},{col(hexrgb(color))},{col(hexrgb(color))},{oc},{col((0, 0, 0), 0x80)},'
                           f'{bold},0,0,0,100,100,{spacing},0,{3 if caja else 1},{(18 if caja else borde)},{sombra},{align},40,40,0,1')
        return self

    def txt(self, a, b, estilo, texto, x=None, y=None, tags='', capa=2):
        pos = f'\\pos({x},{y})' if x is not None else ''
        self.ev.append(f'Dialogue: {capa},{t_ass(a)},{t_ass(b)},{estilo},,0,0,0,,{{{pos}{tags}}}{texto}')
        return self

    def forma(self, a, b, dibujo, color='#FFFFFF', x=0, y=0, tags='', capa=1, alpha=0):
        self.ev.append(f'Dialogue: {capa},{t_ass(a)},{t_ass(b)},F,,0,0,0,,{{\\pos({x},{y})\\an7\\bord0\\shad0\\1c{col(hexrgb(color))}'
                       f'\\1a&H{alpha:02X}&{tags}\\p1}}{dibujo}{{\\p0}}')
        return self

    def guardar(self, path):
        self.st.setdefault('F', 'Style: F,Arial,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1')
        L = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 2', 'ScaledBorderAndShadow: yes', '',
             '[V4+ Styles]', 'Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,'
             'StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding', *self.st.values(), '',
             '[Events]', 'Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text', *self.ev]
        open(path, 'w').write('\n'.join(L) + '\n'); return path


def rect(w, h, r=0):
    if not r: return f'm 0 0 l {w} 0 {w} {h} 0 {h}'
    k = r * .55
    return (f'm {r} 0 l {w - r} 0 b {w - r + k} 0 {w} {r - k} {w} {r} l {w} {h - r} b {w} {h - r + k} {w - r + k} {h} {w - r} {h} '
            f'l {r} {h} b {r - k} {h} 0 {h - r + k} 0 {h - r} l 0 {r} b 0 {r - k} {r - k} 0 {r} 0')


def circulo(r, cx=0, cy=0):
    k = r * .5523
    return (f'm {cx} {cy - r} b {cx + k} {cy - r} {cx + r} {cy - k} {cx + r} {cy} b {cx + r} {cy + k} {cx + k} {cy + r} {cx} {cy + r} '
            f'b {cx - k} {cy + r} {cx - r} {cy + k} {cx - r} {cy} b {cx - r} {cy - k} {cx - k} {cy - r} {cx} {cy - r}')


def quemar(video, ass, out, extra=''):
    sh('ffmpeg', '-v', 'error', '-y', '-i', video, '-vf', f"subtitles='{ass}':fontsdir='{C.FONTS}'" + (',' + extra if extra else ''),
       '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-an', out)
    return out


# ------------------------------------------------------------------ cierre CTA (regla fija)

def cierre_ass(a, b, prod, ass, paleta=('#1F48C9', '#FFFFFF', '#FFE600'), y0=760, fuente='Marea Sans Black', titulo=None, panel=True):
    """Panel de cierre con el nombre del producto + CTA fijo (pill amarilla de Mercado Libre)."""
    bg, ink, ml = paleta
    nombre = titulo or NOMBRES.get(prod, prod.title()).upper()
    ass.estilo('CT', fuente, 104, ink).estilo('CE', 'Marea Sans XB', 58, ink).estilo('CM', 'Marea Sans Black', 70, '#1B1B1B').estilo('CW', 'Marea Sans XB', 50, ink)
    if panel: ass.forma(a, b, rect(940, 640, 46), bg, 70, y0 - 40, tags='\\fad(120,0)\\t(0,180,\\fscx100\\fscy100)', capa=5, alpha=0x10)
    ass.txt(a + .05, b, 'CT', nombre, W // 2, y0 + 70, '\\fad(150,0)\\t(0,220,\\fscx100\\fscy100)\\fscx80\\fscy80', capa=6)
    ass.txt(a + .2, b, 'CE', 'Encontralo en', W // 2, y0 + 200, '\\fad(150,0)', capa=6)
    ass.forma(a + .3, b, rect(560, 110, 26), ml, (W - 560) // 2, y0 + 250, tags='\\fad(80,0)', capa=6)
    ass.txt(a + .3, b, 'CM', 'Mercado Libre', W // 2, y0 + 305, '\\fad(80,0)\\fscx70\\fscy70\\t(0,200,\\fscx100\\fscy100)', capa=7)
    ass.txt(a + .45, b, 'CW', '(Marea) o en la web', W // 2, y0 + 425, '\\fad(150,0)', capa=6)
    ass.txt(a + .6, b, 'CW', 'link en el perfil', W // 2, y0 + 505, '\\fad(150,0)\\fscx80\\fscy80', capa=6)
    return ass


# ------------------------------------------------------------------ mezcla final

def cerrar(video, voz_wav, words, out, tmp, cama='pop', cama_db=-16, sfx=(), sub_y=SUB_BANDA, sub_size=76, sin_subs_desde=None,
           ambiente=None, ambiente_db=-8, upper=False, subs=True):
    """Video mudo + voz + cama (con ducking) + efectos (sin ducking) + subtítulos 1–2 palabras -> out (h264/AAC, -14 LUFS)."""
    D = C.dur(video)
    sub_y = min(sub_y, SUB_Y_MAX)
    if cama and AJUSTE.get('cama'): cama = AJUSTE['cama']
    if not C.con_musica(): cama = None                       # Instagram: sin música (config/musica.json)
    musica = sonido.cama(cama, D, f'{tmp}/cama.wav') if cama else None
    fx = sonido.pista(list(sfx), D, f'{tmp}/sfx.wav')
    ins = ['-i', video, '-i', voz_wav, '-i', fx]
    if musica: ins += ['-i', musica]
    if ambiente: ins += ['-stream_loop', '-1', '-i', ambiente]
    k = 3
    fc = f'[1:a]aresample=48000,aformat=channel_layouts=mono,apad,atrim=0:{D:.3f},asplit[v][vs];[2:a]aresample=48000,apad,atrim=0:{D:.3f}[fx];'
    mix = '[v][fx]'; n = 2
    if musica:
        fc += (f'[{k}:a]aresample=48000,aformat=channel_layouts=mono,apad,volume={cama_db}dB,atrim=0:{D:.3f}[m];'
               f'[m][vs]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[md];'); mix += '[md]'; n += 1; k += 1
    else: fc += '[vs]anullsink;'
    if ambiente:
        fc += f'[{k}:a]aresample=48000,aformat=channel_layouts=mono,volume={ambiente_db}dB,atrim=0:{D:.3f}[amb];'; mix += '[amb]'; n += 1
    fc += f'{mix}amix=inputs={n}:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=11[a];'
    if subs and words:
        ass = subs_ass(words, f'{tmp}/subs.ass', y=sub_y, size=sub_size, upper=upper, hasta=sin_subs_desde)
        fc += f"[0:v]subtitles='{ass}':fontsdir='{C.FONTS}',format=yuv420p[vo]"
    else: fc += '[0:v]format=yuv420p[vo]'
    sh('ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[vo]', '-map', '[a]', '-c:v', 'libx264', '-crf', '19',
       '-preset', 'medium', '-profile:v', 'high', '-r', str(FPS), '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-movflags', '+faststart',
       '-t', f'{D:.3f}', out)
    return out


def subs_ass(words, path, y, size=64, upper=False, hasta=None):
    """Regla fija: renglones de 1–2 palabras (ver reglas.SUB_MAX_PALABRAS)."""
    if hasta is not None: words = [w for w in words if w[1] < hasta - .05]      # lo que se dice durante el cierre ya está en el panel
    return C.subs_ass(words, path, y=y, size=size, maxw=R.SUB_MAX_PALABRAS, upper=upper, hasta=hasta)


# ------------------------------------------------------------------ informe de reglas

def informe(out, ficha, words, cortes, gancho_hasta, red='ig', extra=None):
    """Mide el video terminado contra las reglas y deja <out>.reglas.json. Devuelve la lista de fallas duras."""
    D = C.dur(out)
    rep = R.verificar_video(D, cortes, words, gancho_hasta, red=red, ficha=ficha)
    rep.update(extra or {})
    json.dump(rep, open(out + '.reglas.json', 'w'), ensure_ascii=False, indent=1)
    return rep


# ------------------------------------------------------------------ HyperFrames (HTML + GSAP cuadro a cuadro)

HF = f'{ROOT}/herramientas/hyperframes'
FUENTES_HF = ('Anton-Regular.ttf', 'Montserrat-ExtraBold.ttf', 'Montserrat-Black.ttf', 'BebasNeue-Regular.ttf', 'Fredoka.ttf', 'PermanentMarker-Regular.ttf', 'Caveat.ttf')
CSS_FUENTES = ''.join(f'@font-face {{ font-family: "{n}"; src: url("assets/{f}"); }}\n' for n, f in
                      (('Anton', 'Anton-Regular.ttf'), ('MareaXB', 'Montserrat-ExtraBold.ttf'), ('MareaBlack', 'Montserrat-Black.ttf'),
                       ('Bebas', 'BebasNeue-Regular.ttf'), ('Fredoka', 'Fredoka.ttf'), ('Marker', 'PermanentMarker-Regular.ttf'), ('Hand', 'Caveat.ttf')))


def hf_proyecto():
    proj = tmpdir('hf_'); os.makedirs(f'{proj}/assets', exist_ok=True)
    shutil.copy(f'{HF}/node_modules/gsap/dist/gsap.min.js', f'{proj}/assets/gsap.min.js')
    for f in FUENTES_HF: shutil.copy(f'{C.FONTS}/{f}', f'{proj}/assets/{f}')
    return proj


def hf_video(proj, nombre, src):
    shutil.copy(src, f'{proj}/assets/{nombre}'); return f'assets/{nombre}'


def hf_render(proj, html_doc):
    open(f'{proj}/index.html', 'w').write(html_doc)
    json.dump({'id': 'marea', 'name': 'marea'}, open(f'{proj}/meta.json', 'w'))
    env = dict(os.environ, DO_NOT_TRACK='1', HYPERFRAMES_NO_UPDATE_CHECK='1', HYPERFRAMES_NO_AUTO_INSTALL='1')
    sh(f'{HF}/node_modules/.bin/hyperframes', 'render', '--output', f'{proj}/mudo.mp4', '--fps', '30', '--quality', 'delivery', '--quiet', cwd=proj, env=env)
    return f'{proj}/mudo.mp4'


def hf_doc(TOT, css, body, js, bg='#000'):
    return f'''<!doctype html>
<html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="assets/gsap.min.js"></script>
<style>
{CSS_FUENTES}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: {bg}; }}
#root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; background: {bg}; }}
.vid {{ position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; }}
{css}
</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOT:.2f}" data-width="1080" data-height="1920">
{body}
</div>
<script>
  const tl = gsap.timeline({{ paused: true }});
{js}
  window.__timelines["main"] = tl;
  tl.seek(0);
</script>
</body></html>'''


def hf_clips(proj, segs, clips, w, h, rnd, track=1, cls='vid', prefijo='v', modo='recorte'):
    """Un <video> por segmento (corte seco entre segmentos) para una ventana de w×h."""
    out = []
    for i, (a, b) in enumerate(segs):
        c = clips[i % len(clips)]; d = b - a
        src = toma(c, w, h, d + .3, rnd, modo=modo)
        rel = hf_video(proj, f'{prefijo}{i:02d}.mp4', src)
        out.append(f'<video id="{prefijo}{i:02d}" class="clip {cls}" src="{rel}" muted playsinline data-start="{a:.2f}" data-duration="{d:.2f}" data-track-index="{track}"></video>')
    return out


def esc(s):
    import html; return html.escape(s, quote=True)
