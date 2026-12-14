"""FFmpeg Skill (kajisho5/ffmpeg-skill, MIT) + FFmpeg: edición "cámara en mano" estilo UGC / POV.

- La voz se aprieta con silence.py del skill (saca los silencios y devuelve un timemap para mover los subtítulos).
- Cortes rápidos (≤1,5 s por toma) en cada frase y a mitad de las largas, punch-ins, temblor de mano,
  cámara lenta con speedramp en una toma de acción, flash en algunos cortes.
- Interfaz de cámara de celular generada (● REC, hora, esquinas): es efecto, nunca reemplaza la toma real.
- Corrección de color con color.py del skill (verano cálido).
- Cierre: congelado desenfocado de la última toma real + CTA fijo.

El skill se clona fijado a un commit en el workflow (FFMPEG_SKILL=ruta). Sin claves ni cuentas.
uso: python herramientas/ffmpeg/render.py <spec_dir> <out.mp4> [--seed N]
"""
import os, re, sys, json, random, argparse, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comun as C

SKILL = os.environ.get('FFMPEG_SKILL', os.path.expanduser('~/.cache/marea/ffmpeg-skill'))
FS = f'{SKILL}/scripts'
W, H, FPS = C.W, C.H, C.FPS
ANTON = f'{C.FONTS}/Anton-Regular.ttf'; XB = f'{C.FONTS}/Montserrat-ExtraBold.ttf'; BK = f'{C.FONTS}/Montserrat-Black.ttf'


def skill(tool, *a):
    C.sh(sys.executable, f'{FS}/{tool}.py', *a, '--overwrite', '--json-brief', stdout=open(os.devnull, 'w'))


def apretar(wav, words, tmp):
    """silence.py del skill: saca silencios > 0,22 s y remapea los tiempos de cada palabra."""
    out, tm = f'{tmp}/voz_apretada.wav', f'{tmp}/timemap.json'
    skill('silence', wav, '-o', out, '--min-silence', '0.22', '--margin', '0.07', '--timemap', tm)
    K = json.load(open(tm))['kept']
    def m(t):
        for k in K:
            if k['source_start'] - 1e-3 <= t <= k['source_end'] + 1e-3: return k['output_start'] + (t - k['source_start'])
            if t < k['source_start']: return k['output_start']
        return K[-1]['output_end']
    return out, [[w, round(m(a), 3), round(m(b), 3)] for w, a, b in words], C.dur(out)


def tomas(words, D, maxlen=1.5):
    """Cortes: en cada frase, y las largas partidas en tomas de ≤ maxlen."""
    cuts = [0.0]
    for i, w in enumerate(words[:-1]):
        if re.search(r'[.?!…,:]$', w[0]): cuts.append(round(words[i + 1][1] - .03, 3))
    cuts.append(D); seg = []
    for a, b in zip(cuts, cuts[1:]):
        if b - a < .35: continue
        n = max(1, round((b - a) / maxlen + .2))
        for k in range(n): seg.append((a + (b - a) * k / n, a + (b - a) * (k + 1) / n))
    return seg


def mano(seed, amp=14):
    """Temblor de mano: crop que se mueve con senos de frecuencias distintas."""
    r = random.Random(seed); f1, f2, p = r.uniform(1.1, 1.7), r.uniform(2.3, 3.1), r.uniform(0, 6)
    return (f"scale={int(W * 1.1)}:{int(H * 1.1)},crop={W}:{H}:"
            f"(iw-{W})/2+{amp}*sin(t*{f1:.2f}+{p:.2f})+{amp * .5}*sin(t*{f2:.2f}):(ih-{H})/2+{amp}*cos(t*{f1 * .8:.2f}+{p:.2f})")


def render(spec_dir, out, seed=1):
    spec = C.guion(spec_dir); prod = spec.get('producto', 'soak'); nombre = C.NOMBRES.get(prod, prod.title())
    tmp = tempfile.mkdtemp(prefix='ff_'); rnd = random.Random(seed)
    wav0, words0, _, _ = C.voz(spec_dir, tmp)
    wav, words, D = apretar(wav0, words0, tmp)
    END = 2.6
    S = tomas(words, D); pool = C.elegir(prod, 30, seed)
    acc = [c for c in pool if 'editor' in c['tags']] or pool
    lista = []
    slow_i = max(range(len(S)), key=lambda i: S[i][1] - S[i][0]) if S else -1
    for i, (a, b) in enumerate(S):
        c = acc[i % len(acc)]
        d = b - a; speed = .62 if i == slow_i else 1.0
        need = d * speed
        ss = rnd.uniform(0, max(0, c['dur'] - need - .1)) if c['dur'] > need + .2 else 0
        punch = rnd.random() < .45
        z = f",scale=iw*{1.18 if punch else 1}:ih*{1.18 if punch else 1},crop={W}:{H}" if punch else ''
        src = C.clip_limpio(c, W, H, t=need + .05, ss=ss, modo='completo')
        seg = f'{tmp}/t{i:02d}.mp4'
        vf = f"setpts={1 / speed:.3f}*PTS,{mano(seed * 31 + i)}{z},fps={FPS}"
        if i and rnd.random() < .3: vf += ",fade=t=in:st=0:d=0.12:color=white"
        C.sh('ffmpeg', '-v', 'error', '-y', '-i', src, '-t', f'{d:.3f}', '-vf', vf, '-an', '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', seg)
        lista.append(seg)
    # cierre: congelado desenfocado + CTA
    last = lista[-1]
    C.sh('ffmpeg', '-v', 'error', '-y', '-sseof', '-0.05', '-i', last, '-frames:v', '1', f'{tmp}/fin.png')
    endv = f'{tmp}/zfin.mp4'
    cta = (f"boxblur=26:2,eq=brightness=-0.12:saturation=1.2,"
           f"drawtext=fontfile={ANTON}:text='{nombre.upper()}':fontsize=150:fontcolor=white:x=(w-tw)/2:y=640:borderw=0,"
           f"drawtext=fontfile={BK}:text='Encontralo en':fontsize=60:fontcolor=white:x=(w-tw)/2:y=860,"
           f"drawbox=x=170:y=960:w=740:h=120:color=0xFFE600@1:t=fill,"
           f"drawtext=fontfile={BK}:text='Mercado Libre':fontsize=76:fontcolor=0x1b1b1b:x=(w-tw)/2:y=978,"
           f"drawtext=fontfile={XB}:text='(Marea) o en la web':fontsize=58:fontcolor=white:x=(w-tw)/2:y=1130,"
           f"fade=t=in:st=0:d=0.25:color=white")
    C.sh('ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', f'{tmp}/fin.png', '-t', f'{END}', '-vf', f'{cta},fps={FPS},format=yuv420p', '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', endv)
    lista.append(endv)
    open(f'{tmp}/l.txt', 'w').write(''.join(f"file '{p}'\n" for p in lista))
    C.sh('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/l.txt', '-c', 'copy', f'{tmp}/corte.mp4')
    # color del skill (verano cálido) sobre el corte
    skill('color', f'{tmp}/corte.mp4', '-o', f'{tmp}/color.mp4', '--correct', '--temperature', '5200', '--saturation', '1.12', '--contrast', '1.06')
    # interfaz de cámara (generada) + gancho grande los primeros 2,2 s
    hook = ' '.join(w[0] for w in words[:next((i + 1 for i, w in enumerate(words) if re.search(r'[.?!]$', w[0])), 4)])
    hook = hook.replace(':', '').replace("'", '’')
    L = 70; ui = [
        f"drawbox=x={L}:y=300:w=80:h=8:color=white@0.9:t=fill:enable='lt(t,{D})'", f"drawbox=x={L}:y=300:w=8:h=80:color=white@0.9:t=fill:enable='lt(t,{D})'",
        f"drawbox=x={W - L - 80}:y=300:w=80:h=8:color=white@0.9:t=fill:enable='lt(t,{D})'", f"drawbox=x={W - L - 8}:y=300:w=8:h=80:color=white@0.9:t=fill:enable='lt(t,{D})'",
        f"drawbox=x={L}:y=1540:w=80:h=8:color=white@0.9:t=fill:enable='lt(t,{D})'", f"drawbox=x={L}:y=1468:w=8:h=80:color=white@0.9:t=fill:enable='lt(t,{D})'",
        f"drawbox=x={W - L - 80}:y=1540:w=80:h=8:color=white@0.9:t=fill:enable='lt(t,{D})'", f"drawbox=x={W - L - 8}:y=1468:w=8:h=80:color=white@0.9:t=fill:enable='lt(t,{D})'",
        f"drawtext=fontfile={BK}:text='●':fontsize=44:fontcolor=0xFF2D2D:x={L + 40}:y=402:enable='lt(mod(t,1),0.6)*lt(t,{D})'",
        f"drawtext=fontfile={BK}:text='REC':fontsize=40:fontcolor=white:x={L + 96}:y=404:enable='lt(t,{D})'",
        f"drawtext=fontfile={XB}:text='%{{eif\\:14+floor(t/60)\\:d\\:2}}\\:%{{eif\\:mod(floor(t),60)\\:d\\:2}}':fontsize=40:fontcolor=white:x={W - L - 180}:y=404:enable='lt(t,{D})'",
    ]
    lines, cur = [], ''
    for wd in hook.upper().split():
        if cur and len(cur + ' ' + wd) > 13: lines.append(cur); cur = wd
        else: cur = (cur + ' ' + wd).strip()
    lines.append(cur)
    for k, ln in enumerate(lines[:3]):
        ui.append(f"drawtext=fontfile={ANTON}:text='{ln}':fontsize=112:fontcolor=white:borderw=9:bordercolor=black:x=(w-tw)/2:y={520 + k * 128}:enable='lt(t,2.4)'")
    C.sh('ffmpeg', '-v', 'error', '-y', '-i', f'{tmp}/color.mp4', '-vf', ','.join(ui) + ',format=yuv420p', '-an', '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', f'{tmp}/mudo.mp4')
    C.cerrar(f'{tmp}/mudo.mp4', wav, words, out, sub_y=1238, sub_size=72, sin_subs_desde=D, tmp=tmp)
    # control del skill: hoja de contacto con la zona segura de Reels
    if os.environ.get('HERR_QA'):
        try: skill('look', out, '-o', out.replace('.mp4', '_qa.png'), '--tiles', '4x2', '--safe', 'reels')
        except Exception as e: print('qa look:', e)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('out'); ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args(); render(a.spec, a.out, a.seed); print('ok', a.out)
