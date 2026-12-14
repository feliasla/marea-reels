"""Animate (cth9191/animate, MIT): animación procedural en <canvas>, cuadro a cuadro, con banda sonora sintetizada.

Estilos de Marea sobre el kit de Animate (herramientas/animate/skill, copiado del repo original):
  recorte  -> cut-paper: papel, cinta, carteles y decorados de papel; las tomas reales en ventanas recortadas.
  pixel    -> pixel art 16 colores tipo arcade: la toma real dentro de una pantalla / marco de juego.
El canvas pinta las ventanas de verde puro y ffmpeg pone detrás el clip REAL (nunca se dibuja el producto ni a los chicos).
Render local: Node + Playwright (Chromium) + ffmpeg. Sin cuentas ni claves.

uso: python herramientas/animate/render.py <spec_dir> <out.mp4> --estilo recorte|pixel [--seed N]
"""
import os, re, sys, json, shutil, argparse, tempfile, random, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comun as C

AQUI = os.path.dirname(os.path.abspath(__file__)); SKILL = f'{AQUI}/skill'
FPS_A = 24
frases, clave = C.frases_escena, C.clave


HEAD = '''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>marea</title>
<style>
@font-face { font-family: "MareaHand"; src: url("Caveat.ttf"); }
@font-face { font-family: "MareaMarker"; src: url("PermanentMarker-Regular.ttf"); }
html, body { margin: 0; height: 100%; background: #1b1714; overflow: hidden; }
body { display: flex; align-items: center; justify-content: center; }
canvas { height: min(100vh, calc(100vw * 16 / 9)); width: auto; aspect-ratio: 9 / 16; display: block; }
</style></head><body>
<canvas id="c" width="1080" height="1920"></canvas>
<script>
"use strict";
const PIECE = __PIECE__;
const FPS = 24, W = 1080, H = 1920;
const BPM = __BPM__, BEAT = 60 / BPM, E8 = BEAT / 2, E16 = BEAT / 4;
const DURATION = __TOT__;
const NFRAMES = Math.round(DURATION * FPS);
const LOOP_T = NFRAMES / FPS;
const SAFE = { top: 240, bottom: 420, right: 140 };
const HAND = '"MareaHand", "Comic Neue", cursive';
const CX = 470;
const ERA_LIST = PIECE.phrases.map((p, i) => [p.t0, p.t1, () => scenePhrase(i)]).concat([[PIECE.dur, DURATION + 0.01, () => sceneEnd()]]);
const TIMELINE = {
  width: W, height: H, fps: FPS, bpm: BPM, duration: DURATION, frames: NFRAMES, loop: LOOP_T, safe: SAFE, format: 'beat-cut',
  shots: ERA_LIST.map(([t0, t1], i) => ({ id: i + 1, key: 's' + i, era: i, t0, t1, title: 's' + i })),
  cuts: ERA_LIST.slice(1).map(([t0]) => t0), morphs: [], cues: {}, acts: [], board: [], narration: [],
};
window.TIMELINE = TIMELINE;
'''

BRIDGES = '''
const ERA_BG = ERA_LIST.map(() => '#efe5cf');
function pieceCam(era, t) { return null; }
const BRIDGES = [];
'''

GATE = '''
// fuentes propias: renderFrame aparece cuando cargaron (export espera a renderFrame)
{ const rf = window.renderFrame; window.renderFrame = undefined;
  Promise.all(['80px MareaHand', '700 80px MareaHand', '80px MareaMarker'].map((f) => document.fonts.load(f))).then(() => { window.renderFrame = rf; }); }
'''

SCORE = '''
  // banda sonora generada: acordes por frase, un pluck en cada corte, swish de papel antes de cada corte, campanita al final
  const PH = PIECE.phrases, CH = [['C3', 'G3', 'E4'], ['A2', 'E3', 'C4'], ['F2', 'C3', 'A3'], ['G2', 'D3', 'B3']];
  to = 'm';
  PH.forEach((p, i) => {
    pad(p.t0, p.t1 + 0.05, CH[i % 4], 0.04, { type: 'triangle', cut: 1100, att: 0.04, rel: 0.25, send: 0.3 });
    bass(p.t0, nz(CH[i % 4][0]), 0.5);
    for (let b = p.t0; b < p.t1 - 0.05; b += BEAT) pluck(b + E8, nz(CH[i % 4][2].replace(/\\d/, (d) => String(+d + 1))), 0.06, ((i % 2) ? 0.3 : -0.3), 0.3, 3000, 0.25);
  });
  pad(PIECE.dur, DURATION, ['C3', 'G3', 'E4', 'G4'], 0.06, { cut: 1600, att: 0.1, rel: 0.4, send: 0.5 });
  to = 's';
  PH.slice(1).forEach((p) => { sweep(p.t0 - 0.22, p.t0 + 0.02, 0.012, 500, 2800, 0); pluck(p.t0, nz('G5'), 0.12, 0, 0.5, 4200, 0.3); });
  chime(PIECE.dur + 0.55, [nz('C6'), nz('E6'), nz('G6')], 0.08);
'''


def construir(spec_dir, piece, estilo, seed):
    spec = C.guion(spec_dir); prod = spec.get('producto', 'soak')
    wav, words, D, _ = C.voz(spec_dir, piece)
    F = frases(words); END = 3.0; TOT = round(D + END, 3)
    rnd = random.Random(seed)
    sets = {'recorte': ['patio', 'cielo', 'soga', 'flores', 'globos', 'tarde'], 'pixel': ['nivel', 'pregunta', 'opciones', 'jefe', 'puntos']}[estilo]
    rnd.shuffle(sets)
    ph = []
    for i, f in enumerate(F):
        t0 = 0 if i == 0 else round(f[0][1] - .06, 3)
        t1 = round(F[i + 1][0][1] - .06, 3) if i + 1 < len(F) else D
        ph.append({'i': i, 't0': t0, 't1': t1, 'txt': ' '.join(w[0] for w in f), 'key': clave(f)})
    opts, ans = {}, None
    for p in ph:
        m = re.match(r'^([A-C])\)\s*(.+?)[,.]?$', p['txt'])
        if m: opts[m.group(1)] = m.group(2); p['opt'] = m.group(1)
        m2 = re.search(r'correcta es la ([A-C])', p['txt'], re.I)
        if m2: ans = m2.group(1).upper(); p['resp'] = 1
    if estilo == 'pixel':
        for p in ph:
            if 'opt' in p: p['set'] = 'opciones'
            elif p.get('resp'): p['set'] = 'respuesta'
        if ans and ans in opts: ans = f"{ans}) {opts[ans]}"
    data = {'dur': D, 'phrases': ph, 'sets': sets, 'nombre': C.NOMBRES.get(prod, prod.title()), 'opts': opts, 'ans': (ans or '').split(')')[0]}
    os.makedirs(f'{piece}/src', exist_ok=True)
    open(f'{piece}/src/head.html', 'w').write(HEAD.replace('__PIECE__', json.dumps(data, ensure_ascii=False)).replace('__BPM__', '112').replace('__TOT__', str(TOT)))
    shutil.copy(f'{AQUI}/piezas/{estilo}.js', f'{piece}/src/scenes.js')
    open(f'{piece}/src/bridges.js', 'w').write(BRIDGES + (open(f'{AQUI}/piezas/{estilo}_bridges.js').read() if os.path.exists(f'{AQUI}/piezas/{estilo}_bridges.js') else ''))
    open(f'{piece}/src/gate.js', 'w').write(GATE)
    open(f'{piece}/src/score.js', 'w').write(SCORE)
    for fnt in ('Caveat.ttf', 'PermanentMarker-Regular.ttf'): shutil.copy(f'{C.FONTS}/{fnt}', f'{piece}/{fnt}')
    style = {'recorte': 'cut-paper', 'pixel': 'pixel'}[estilo]
    json.dump({'name': 'marea', 'title': 'marea', 'style': style,
               'format': {'width': 1080, 'height': 1920, 'fps': FPS_A, 'bpm': 112, 'duration': TOT, 'frames': round(TOT * FPS_A)},
               'build': ['src/head.html', 'kit/core.js', 'style', 'src/scenes.js', 'src/bridges.js', 'kit/morph.js', 'kit/board.js', 'src/gate.js',
                         'kit/score-head.js', 'src/score.js', 'kit/score-tail.js']}, open(f'{piece}/piece.json', 'w'), indent=1)
    return wav, words, D, TOT, ph, prod


def fondo(ph, D, TOT, prod, seed, tmp):
    """Las tomas reales detrás de las ventanas, cortadas en los mismos tiempos que las escenas."""
    pool = C.elegir(prod, len(ph) + 1, seed); rnd = random.Random(seed); segs = []
    tramos = [(p['t0'], p['t1']) for p in ph] + [(D, TOT)]
    for i, (a, b) in enumerate(tramos):
        c = pool[i % len(pool)]; d = b - a
        ss = rnd.uniform(0, max(0, c['dur'] - d - .1)) if c['dur'] > d + .2 else 0
        src = C.clip_limpio(c, C.W, C.H, t=d + .1, ss=ss, modo='completo')
        o = f'{tmp}/bg{i:02d}.mp4'
        C.sh('ffmpeg', '-v', 'error', '-y', '-i', src, '-t', f'{d:.3f}', '-an', '-vf', f'fps={C.FPS}', '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', o)
        segs.append(o)
    open(f'{tmp}/bg.txt', 'w').write(''.join(f"file '{s}'\n" for s in segs))
    C.sh('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/bg.txt', '-c', 'copy', f'{tmp}/bg.mp4')
    return f'{tmp}/bg.mp4'


def render(spec_dir, out, estilo='recorte', seed=1, workers=4):
    tmp = tempfile.mkdtemp(prefix='an_'); piece = f'{tmp}/piece'; os.makedirs(piece)
    wav, words, D, TOT, ph, prod = construir(spec_dir, piece, estilo, seed)
    C.sh('node', f'{SKILL}/tools/build.mjs', piece)
    C.sh('node', f'{SKILL}/tools/export.mjs', piece, '--no-mux', '--no-captions', '--workers', str(workers), stdout=subprocess.DEVNULL)
    bg = fondo(ph, D, TOT, prod, seed, tmp)
    score = next((p for p in (f'{piece}/renders/audio.wav', f'{piece}/audio.wav') if os.path.exists(p)), None)   # banda sonora de Animate
    # el canvas arriba, con las ventanas verdes vaciadas: detrás aparece la toma real
    fc = (f'[1:v]fps={C.FPS},colorkey=0x00FF00:0.30:0.06,format=yuva420p[fg];'
          f'[0:v][fg]overlay=0:0:shortest=1,format=yuv420p[v]')
    C.sh('ffmpeg', '-v', 'error', '-y', '-i', bg, '-framerate', str(FPS_A), '-i', f'{piece}/frames/f%04d.png', '-filter_complex', fc,
         '-map', '[v]', '-t', f'{TOT:.3f}', '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', f'{tmp}/mudo.mp4')
    sub_y = 1460
    C.cerrar(f'{tmp}/mudo.mp4', wav, words, out, sub_y=sub_y, sub_size=62, sin_subs_desde=D, tmp=tmp, musica_path=score, musica_db=-9)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('out')
    ap.add_argument('--estilo', default='recorte', choices=['recorte', 'pixel']); ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args(); render(a.spec, a.out, a.estilo, a.seed, a.workers); print('ok', a.out)
