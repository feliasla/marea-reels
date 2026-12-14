"""HyperFrames (heygen-com/hyperframes, Apache-2.0): motion graphics en HTML/CSS/GSAP renderizado cuadro a cuadro.

Plantilla "manual": cada frase del guion es un paso numerado (número gigante + instrucción) y la toma REAL
del producto cambia en una ventana con barrido, punch-in y una flecha de anotación que se dibuja sola.
Cierre en azul Soak con el CTA fijo. Render 100% local (sin cuenta, sin claves): npx hyperframes render.

uso: python herramientas/hyperframes/render.py <spec_dir> <out.mp4> [--seed N]
"""
import os, re, sys, json, shutil, argparse, tempfile, random, html
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comun as C

AQUI = os.path.dirname(os.path.abspath(__file__))
PALETAS = [  # fondo, tinta, acento 1 (naranja Soak), acento 2 (azul Soak)
    dict(bg='#F2EDE2', ink='#111111', a1='#FF5A1F', a2='#1F48C9'),
    dict(bg='#111111', ink='#F5F1E8', a1='#FF6B2C', a2='#5A8CFF'),
    dict(bg='#E9F0FF', ink='#0E1B3D', a1='#FF5A1F', a2='#1F48C9'),
]


def frases(words):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r'[.?!…]$', w[0]): out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def esc(s): return html.escape(s, quote=True)


def construir(spec_dir, proj, seed=1):
    spec = C.guion(spec_dir); prod = spec.get('producto', 'soak')
    tmp = proj; os.makedirs(f'{proj}/assets', exist_ok=True)
    wav, words, D, _ = C.voz(spec_dir, tmp)
    F = frases(words); rnd = random.Random(seed); P = PALETAS[seed % len(PALETAS)]
    END = 2.8; TOT = round(D + END, 2)
    clips = C.elegir(prod, len(F) + 1, seed)
    WW, WH = 940, 880                                       # ventana de la toma
    vids, steps, annots = [], [], []
    tl = []
    for i, f in enumerate(F):
        a = 0 if i == 0 else f[0][1] - .06
        b = (F[i + 1][0][1] - .06) if i + 1 < len(F) else D
        c = clips[i % len(clips)]
        src = C.clip_limpio(c, WW, WH, t=max(1.0, b - a + .3), ss=rnd.uniform(0, max(0, c['dur'] - (b - a) - .3)) if c['dur'] > b - a + .4 else 0)
        nm = f'v{i}.mp4'; shutil.copy(src, f'{proj}/assets/{nm}')
        vids.append(f'<video id="v{i}" class="clip vid" src="assets/{nm}" muted playsinline data-start="{a:.2f}" data-duration="{b - a:.2f}" data-track-index="1"></video>')
        txt = ' '.join(w[0] for w in f).strip()
        n = 'Nº' if i == 0 else f'{i:02d}'
        steps.append(f'<div id="s{i}" class="clip step" data-start="{a:.2f}" data-duration="{b - a:.2f}" data-track-index="2">'
                     f'<div class="num"><span>{n}</span></div><div class="ins"><span>{esc(txt)}</span></div></div>')
        side = 'L' if i % 2 else 'R'
        annots.append(f'<svg id="ar{i}" class="clip arrow {side}" data-start="{a:.2f}" data-duration="{b - a:.2f}" data-track-index="3" viewBox="0 0 220 160">'
                      f'<path d="M10 10 C 60 20, 120 40, 200 140" /><path d="M168 140 L200 140 L198 108" /></svg>')
        tl.append(f'''
  tl.fromTo("#s{i} .num span", {{yPercent: 110}}, {{yPercent: 0, duration: .42, ease: "expo.out"}}, {a + .02:.2f});
  tl.fromTo("#s{i} .ins span", {{yPercent: 105, opacity: 0}}, {{yPercent: 0, opacity: 1, duration: .5, ease: "power4.out"}}, {a + .10:.2f});
  tl.fromTo("#wipe", {{xPercent: {-101 if i % 2 else 101}}}, {{xPercent: 0, duration: .16, ease: "power2.in"}}, {max(0, a - .16):.2f});
  tl.to("#wipe", {{xPercent: {101 if i % 2 else -101}, duration: .22, ease: "power2.out"}}, {a:.2f});
  tl.fromTo("#win", {{scale: 1.07, rotation: {rnd.choice([-1.2, 1.2])}}}, {{scale: 1, rotation: 0, duration: .5, ease: "expo.out"}}, {a:.2f});
  tl.fromTo("#ar{i} path", {{strokeDashoffset: 400}}, {{strokeDashoffset: 0, duration: .45, ease: "power2.out", stagger: .25}}, {a + .35:.2f});
  tl.to("#bar", {{scaleX: {(i + 1) / len(F):.3f}, duration: .35, ease: "power3.out"}}, {a:.2f});''')
    nombre = C.NOMBRES.get(prod, prod.title())
    endc = C.clip_limpio(clips[-1], 760, 760, t=END + .2)
    shutil.copy(endc, f'{proj}/assets/vend.mp4')
    shutil.copy(f'{AQUI}/node_modules/gsap/dist/gsap.min.js', f'{proj}/assets/gsap.min.js')
    for fnt in ('Anton-Regular.ttf', 'Montserrat-ExtraBold.ttf', 'Montserrat-Black.ttf'):
        shutil.copy(f'{C.FONTS}/{fnt}', f'{proj}/assets/{fnt}')
    tl.append(f'''
  tl.fromTo("#end", {{yPercent: 100}}, {{yPercent: 0, duration: .5, ease: "expo.inOut"}}, {D - .1:.2f});
  tl.fromTo("#end .e1", {{y: 60, opacity: 0}}, {{y: 0, opacity: 1, duration: .45, ease: "power3.out"}}, {D + .25:.2f});
  tl.fromTo("#end .disc", {{scale: .6, opacity: 0}}, {{scale: 1, opacity: 1, duration: .6, ease: "back.out(1.6)"}}, {D + .15:.2f});
  tl.fromTo("#end .ml", {{scale: .4, rotation: -6}}, {{scale: 1, rotation: -2, duration: .5, ease: "back.out(2.2)"}}, {D + .55:.2f});
  tl.fromTo("#end .e3", {{y: 40, opacity: 0}}, {{y: 0, opacity: 1, duration: .4, ease: "power3.out"}}, {D + .75:.2f});''')
    doc = f'''<!doctype html>
<html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="assets/gsap.min.js"></script>
<style>
@font-face {{ font-family: "Anton"; src: url("assets/Anton-Regular.ttf"); }}
@font-face {{ font-family: "MareaXB"; src: url("assets/Montserrat-ExtraBold.ttf"); }}
@font-face {{ font-family: "MareaBlack"; src: url("assets/Montserrat-Black.ttf"); }}
:root {{ --bg: {P['bg']}; --ink: {P['ink']}; --a1: {P['a1']}; --a2: {P['a2']}; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: var(--bg); }}
#root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; background: var(--bg); font-family: MareaXB; color: var(--ink); }}
.grid {{ position: absolute; inset: 0; background-image: linear-gradient(var(--ink) 2px, transparent 2px), linear-gradient(90deg, var(--ink) 2px, transparent 2px);
        background-size: 135px 135px; opacity: .06; }}
.rule {{ position: absolute; left: 70px; right: 70px; height: 6px; background: var(--ink); }}
#hdr {{ position: absolute; left: 70px; right: 70px; top: 300px; display: flex; justify-content: space-between; font-family: MareaBlack; font-size: 30px; letter-spacing: .12em; text-transform: uppercase; }}
#hdr b {{ color: var(--a1); }}
.step {{ position: absolute; left: 70px; right: 70px; top: 360px; height: 300px; display: flex; gap: 34px; align-items: flex-start; }}
.num {{ font-family: Anton; font-size: 250px; line-height: 1; color: var(--a1); overflow: hidden; height: 262px; min-width: 260px; }}
.num span, .ins span {{ display: block; }}
.ins {{ font-family: MareaBlack; font-size: 62px; line-height: 1.04; letter-spacing: -.01em; overflow: hidden; padding-top: 30px; text-transform: uppercase; max-width: 640px; }}
#win {{ position: absolute; left: 70px; top: 680px; width: {WW}px; height: {WH}px; overflow: hidden; border: 6px solid var(--ink); background: #000; }}
.vid {{ position: absolute; left: 0; top: 0; width: {WW - 12}px; height: {WH - 12}px; object-fit: cover; }}
#wipe {{ position: absolute; inset: -2px; background: var(--a2); z-index: 5; }}
#tag {{ position: absolute; left: 70px; top: 1592px; font-family: MareaBlack; font-size: 26px; letter-spacing: .14em; text-transform: uppercase; color: var(--ink); opacity: .75; }}
#barw {{ position: absolute; left: 70px; right: 70px; top: 1640px; height: 10px; background: color-mix(in srgb, var(--ink) 14%, transparent); }}
#bar {{ position: absolute; left: 0; top: 0; width: 100%; height: 100%; background: var(--a1); transform-origin: 0 50%; }}
.arrow {{ position: absolute; top: 720px; width: 220px; height: 160px; z-index: 6; fill: none; stroke: var(--a1); stroke-width: 12; stroke-linecap: round; stroke-linejoin: round; }}
.arrow path {{ stroke-dasharray: 400; }}
.arrow.R {{ right: 40px; }} .arrow.L {{ left: 30px; }}
#end {{ position: absolute; inset: 0; background: var(--a2); z-index: 20; color: #fff; }}
#end .disc {{ position: absolute; left: 160px; top: 330px; width: 760px; height: 760px; border-radius: 50%; overflow: hidden; border: 10px solid #fff; }}
#end video {{ position: absolute; left: 0; top: 0; width: 740px; height: 740px; object-fit: cover; }}
#end .e1 {{ position: absolute; left: 0; right: 0; top: 1130px; text-align: center; font-family: Anton; font-size: 150px; line-height: 1; letter-spacing: .01em; }}
#end .e2 {{ position: absolute; left: 0; right: 0; top: 1300px; text-align: center; font-family: MareaBlack; font-size: 50px; }}
#end .ml {{ display: inline-block; background: #FFE600; color: #1b1b1b; padding: 10px 26px 14px; border-radius: 14px; margin: 0 8px; }}
#end .e3 {{ position: absolute; left: 0; right: 0; top: 1400px; text-align: center; font-family: MareaXB; font-size: 46px; opacity: .95; }}
</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOT}" data-width="1080" data-height="1920">
  <div class="grid"></div>
  <div id="hdr"><span>Manual <b>{esc(nombre)}</b></span><span>MAREA</span></div>
  <div class="rule" style="top:340px"></div>
  {''.join(steps)}
  <div id="win">{''.join(vids)}<div id="wipe"></div></div>
  {''.join(annots)}
  <div id="tag">Tomas reales · {esc(nombre)}</div>
  <div id="barw"><div id="bar"></div></div>
  <div id="end">
    <div class="disc"><video id="vend" class="clip" src="assets/vend.mp4" muted playsinline data-start="{D - .1:.2f}" data-duration="{END + .1:.2f}" data-track-index="4"></video></div>
    <div class="e1">{esc(nombre.upper())}</div>
    <div class="e2">Encontralo en <span class="ml">Mercado Libre</span></div>
    <div class="e3">(Marea) o en la web</div>
  </div>
</div>
<script>
  const tl = gsap.timeline({{ paused: true }});
  gsap.set("#bar", {{scaleX: 0}}); gsap.set("#end", {{yPercent: 100}}); gsap.set("#wipe", {{xPercent: 101}});
  {''.join(tl)}
  window.__timelines["main"] = tl;
  tl.seek(0);
</script>
</body></html>'''
    open(f'{proj}/index.html', 'w').write(doc)
    json.dump({'id': 'marea', 'name': 'marea'}, open(f'{proj}/meta.json', 'w'))
    return wav, words, D, TOT


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('out'); ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    proj = tempfile.mkdtemp(prefix='hf_')
    wav, words, D, TOT = construir(a.spec, proj, a.seed)
    env = dict(os.environ, DO_NOT_TRACK='1', HYPERFRAMES_NO_UPDATE_CHECK='1', HYPERFRAMES_NO_AUTO_INSTALL='1')
    cli = f'{AQUI}/node_modules/.bin/hyperframes'
    C.sh(cli, 'render', '--output', f'{proj}/mudo.mp4', '--fps', '30', '--quality', 'delivery', '--quiet', cwd=proj, env=env)
    C.cerrar(f'{proj}/mudo.mp4', wav, words, a.out, sub_y=1440, sub_size=62, sin_subs_desde=D, tmp=proj)
    print('ok', a.out, round(TOT, 1), 's')


if __name__ == '__main__':
    main()
