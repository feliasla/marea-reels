"""Personajes en serie: Gotita (3D tipo Pixar, Blender sin interfaz) habla a cámara con la voz del guion, compuesta
con transparencia sobre las tomas REALES (que cortan cada 1–2 s). Cuando el guion nombra el producto, Gotita se corre a
la esquina y la toma real queda limpia a pantalla completa. Placa de capítulo arriba y gancho al capítulo siguiente.

Generador opcional (config/generadores.json → personajes): si hay clave y presupuesto, Kling AI Avatar puede animar a Gotita
desde su render fijo con la misma voz; si no, sale este render 3D propio (gratis)."""
import os, re, json, wave, random, subprocess
import numpy as np
import base as B

BL = f'{B.ROOT}/herramientas/blender/gotita.py'
BPY = os.environ.get('BPY_PYTHON') or ('python3.13' if subprocess.run(['which', 'python3.13'], capture_output=True).returncode == 0 else 'python3')
PROD_RX = r'pileta|ballena|jirafa|tobog[aá]n|patio|chicos|parque|rociador|curva|soak|rip'
FPS_B, STEP = 24, 2


def boca(wav, dur, fps):
    """Apertura de boca 0..1 por cuadro, del volumen de la voz."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, '<i2').astype(np.float32) / 32768
    hop = int(16000 / fps); n = int(dur * fps) + 1
    r = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(x) else 0 for i in range(n)])
    r = r / (np.percentile(r[r > 0], 95) if (r > 0).any() else 1)
    r = np.clip((r - .08) / .8, 0, 1)
    r = np.convolve(r, [.25, .5, .25], 'same')
    return [round(float(v), 3) for v in r]


def render(spec_dir, ficha, out, seed=1, red='ig', res=None, samples=None):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'ballena'); rnd = random.Random(seed)
    tmp = B.tmpdir('pj_')
    wav, words, D = B.voz(spec_dir, tmp, B.R.DUR_MAX[red])
    F = B.frases(words)
    cta_i = next((i for i, f in enumerate(F) if 'ncontralo' in f[0][0]), len(F)); cta_t = (F[cta_i][0][1] if cta_i < len(F) else D) - .05
    TOT = D + .5
    estados = [{'t': 0, 'modo': 'centro'}]; prev = 'centro'; limpio = []
    for i, f in enumerate(F[:cta_i]):
        if i == 0: continue
        t = ' '.join(w[0] for w in f).lower(); a = f[0][1] - .05
        m = 'salto' if re.search(r'me tir[eé]|salt[eé]|ahí voy|me lanc', t) else ('esquina' if re.search(PROD_RX, t) else 'centro')
        if m == 'salto': estados.append({'t': a, 'modo': 'salto'}); continue
        if m != prev: estados.append({'t': a, 'modo': m}); prev = m
        if m == 'esquina': limpio.append((a, (F[i + 1][0][1] - .05) if i + 1 < len(F) else cta_t))
    estados.append({'t': cta_t, 'modo': 'cierre'})
    res = res or [int(x) for x in os.environ.get('PJ_RES', '540x960').split('x')]
    plan = {'dur': TOT, 'fps': FPS_B, 'step': STEP, 'res': res, 'samples': samples or int(os.environ.get('PJ_SAMPLES', 10)),
            'boca': boca(wav, TOT, FPS_B / STEP), 'estados': estados, 'seed': seed}
    json.dump(plan, open(f'{tmp}/plan.json', 'w'))
    B.sh(BPY, BL, f'{tmp}/plan.json', f'{tmp}/fr', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # fondo: tomas reales; desenfocadas mientras Gotita habla en el centro, nítidas cuando se corre
    cuts = B.plan_cortes(cta_t, rnd, [f[0][1] - .04 for f in F]) + [TOT]
    segs = B.segmentos(cuts)
    clips = B.tomas(prod, len(segs), seed)
    partes = []
    for i, (a, b) in enumerate(segs):
        d = b - a; c = clips[i % len(clips)]
        nitido = any(x - .05 <= a < y for x, y in limpio)
        src = B.toma(c, B.W, B.H, d + .1, rnd, modo='recorte')   # sin franja desenfocada
        vf = B.zoom_vf(d, 1.04, 1.1, cx=rnd.uniform(.4, .6), cy=.45) + ',eq=saturation=1.12:contrast=1.04'
        if not nitido: vf += ',boxblur=9:2,eq=brightness=-0.04'
        if i == len(segs) - 1: vf += ',boxblur=14:2,eq=brightness=-0.1'
        partes.append(B.seg(src, f'{tmp}/p{i:02d}.mp4', d, vf))
    bg = B.concat(partes, f'{tmp}/bg.mp4')
    fs = sorted(x for x in os.listdir(f'{tmp}/fr') if x.endswith('.png'))
    open(f'{tmp}/fr.txt', 'w').write(''.join(f"file '{tmp}/fr/{x}'\nduration {STEP / FPS_B:.5f}\n" for x in fs))
    cap = int(spec.get('capitulo') or re.search(r'cap[ií]tulo\s+(\d+)', spec.get('title', ''), re.I) and re.search(r'cap[ií]tulo\s+(\d+)', spec.get('title', ''), re.I).group(1) or 1)
    A = B.ASS()
    A.estilo('CAP', 'Marea Sans Black', 40, '#FFFFFF', spacing=6).estilo('LOGO', 'Anton', 120, '#FFFFFF').estilo('HK', 'Anton', 128, '#FFFFFF', borde=6, borde_col='#0B2A5B')
    A.forma(0, cta_t, B.rect(360, 76, 38), '#2E9BFF', 60, 110, capa=3)
    A.txt(0, cta_t, 'CAP', f'CAPÍTULO {cap}', 240, 148, capa=4)
    A.txt(0, cta_t, 'LOGO', 'GOTITA', 860, 150, '\\fscx70\\fscy70\\c&HFFD6A0&', capa=4)
    hk = (spec.get('gancho') or ' '.join(w[0] for w in F[0])).upper()
    A.txt(.05, max(1.6, F[0][-1][2] + .4), 'HK', hk, B.W // 2, 420, '\\fad(0,150)\\fscx60\\fscy60\\t(0,160,\\fscx100\\fscy100)', capa=4)
    # gancho al capítulo siguiente
    sig = next((f for f in F[:cta_i] if re.search(r'cap[ií]tulo|mañana|próximo|te cuento', ' '.join(w[0] for w in f), re.I)), None)
    if sig:
        a = sig[0][1]; A.forma(a, cta_t, B.rect(560, 96, 48), '#FFD23F', 260, 300, tags='\\fad(120,0)', capa=5)
        A.estilo('NX', 'Marea Sans Black', 52, '#111111'); A.txt(a, cta_t, 'NX', f'CAPÍTULO {cap + 1} →', 540, 348, '\\fad(120,0)', capa=6)
    B.cierre_ass(cta_t, TOT, prod, A, paleta=('#0B2A5B', '#FFFFFF', '#FFE600'), y0=300)
    fc = (f'[1:v]fps={B.FPS},scale={B.W}:{B.H}:flags=lanczos,format=rgba[fg];[0:v][fg]overlay=0:0:shortest=1,'
          f"subtitles='{A.guardar(f'{tmp}/o.ass')}':fontsdir='{B.C.FONTS}',format=yuv420p[v]")
    B.sh('ffmpeg', '-v', 'error', '-y', '-i', bg, '-f', 'concat', '-safe', '0', '-i', f'{tmp}/fr.txt', '-filter_complex', fc, '-map', '[v]',
         '-t', f'{TOT:.3f}', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', f'{tmp}/mudo.mp4')
    fx = [(0, 'whoosh', .6), (.44, 'pop', .7)] + [(e['t'], 'swish' if e['modo'] != 'salto' else 'boom', .4) for e in estados[1:]]
    B.cerrar(f'{tmp}/mudo.mp4', wav, words, out, tmp, cama='pop', cama_db=-18, sfx=fx, sub_y=1530, sin_subs_desde=cta_t)
    return B.informe(out, ficha, words, cuts, gancho_hasta=min(1.2, F[0][-1][2]), red=red)
