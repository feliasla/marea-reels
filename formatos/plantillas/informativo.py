"""Informativo con motion graphics (HyperFrames): número gigante que golpea en el gancho, contador 1/N, tarjetas
numeradas que entran con cada punto ("Uno:", "Dos:"…), detalle en renglones que se escriben, ventana con la toma real
que corta cada 1–2 s, barra de progreso y cierre con el checklist completo + CTA."""
import re, random
import base as B

ORD = {'uno': 1, 'una': 1, 'primero': 1, 'primera': 1, 'dos': 2, 'segundo': 2, 'segunda': 2, 'tres': 3, 'tercero': 3, 'tercera': 3,
       'cuatro': 4, 'cuarto': 4, 'cinco': 5, 'quinto': 5}
NUM = {'tres': 3, 'cuatro': 4, 'cinco': 5, 'dos': 2, '3': 3, '4': 4, '5': 5, '2': 2}
PALETAS = [dict(bg='#0E1B3D', ink='#F5F1E8', a1='#FFB21F', a2='#3FD07A', card='#16285A'),
           dict(bg='#F4EFE4', ink='#0E1B3D', a1='#FF5A1F', a2='#1F48C9', card='#FFFFFF'),
           dict(bg='#102A22', ink='#F2F7EE', a1='#FFD23F', a2='#55C1FF', card='#173A2F')]


def envolver(t, n):
    out, cur = [], ''
    for w in t.split():
        if cur and len(cur) + 1 + len(w) > n: out.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    return out + ([cur] if cur else [])


def texto(f): return ' '.join(w[0] for w in f).strip()


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'jirafa'); rnd = random.Random(seed); P = PALETAS[seed % len(PALETAS)]
    proj = B.hf_proyecto(); tmp = proj
    wav, words, D = B.voz(spec_dir, tmp, B.R.DUR_MAX[red])
    F = B.frases(words)
    cta_i = next((i for i, f in enumerate(F) if 'ncontralo' in f[0][0]), len(F)); cta_t = (F[cta_i][0][1] if cta_i < len(F) else D) - .05
    TOT = D + .5
    # puntos: frase que empieza con un ordinal -> tarjeta; las frases siguientes son su detalle
    items = []
    for i, f in enumerate(F[:cta_i]):
        w0 = re.sub(r'[^\wáéíóú]', '', f[0][0].lower())
        if i == 0: continue                    # la primera frase es el gancho ("Tres cosas antes de..."), no un punto
        if w0 in ORD and (len(f) > 1 or f[0][0].endswith(':')):
            items.append({'n': ORD[w0], 't': f[0][1] - .05, 'titulo': re.sub(r'^\S+\s*', '', texto(f)).rstrip('.').strip(), 'det': []})
        elif items:
            items[-1]['det'].append((f[0][1], texto(f)))
    total = max([NUM.get(re.sub(r'\W', '', F[0][0][0].lower()), 0)] + [x['n'] for x in items]) or len(items) or 3
    cuts = B.plan_cortes(cta_t, rnd, [f[0][1] - .04 for f in F]) + [TOT]
    segs = B.segmentos(cuts)[:-1]
    WW, WH = 940, 760
    clips = B.tomas(prod, len(segs), seed)
    vids = B.hf_clips(proj, segs, clips, WW, WH, rnd)
    hook_end = items[0]['t'] if items else cuts[2]
    js, cards = [], []
    # gancho: número que golpea + título
    titulo = (spec.get('gancho') or texto(F[0])).upper()
    t_rest = re.sub(r'^\d+\s*', '', titulo)
    js.append(f'''
  tl.fromTo("#big", {{scale: 2.6, opacity: 0}}, {{scale: 1, opacity: 1, duration: .32, ease: "expo.out"}}, 0);
  tl.fromTo("#hk .l", {{yPercent: 110}}, {{yPercent: 0, duration: .4, ease: "power4.out", stagger: .08}}, .12);
  tl.to("#hook", {{yPercent: -100, duration: .45, ease: "expo.inOut"}}, {hook_end - .3:.2f});
  tl.fromTo("#win", {{scale: .9, opacity: 0}}, {{scale: 1, opacity: 1, duration: .5, ease: "expo.out"}}, {max(.6, hook_end - .5):.2f});''')
    lines = ''.join(f'<div class="ln"><span class="l">{B.esc(x)}</span></div>' for x in envolver(t_rest, 13)[:3])
    for k, it in enumerate(items):
        b_ = items[k + 1]['t'] if k + 1 < len(items) else cta_t
        det = ''.join(f'<div class="det" id="d{k}_{j}">{B.esc(t)}</div>' for j, (_, t) in enumerate(it['det'][:2]))
        hot = ' hot' if it['n'] == total else ''
        cards.append(f'<div id="c{k}" class="card{hot}"><div class="n">{it["n"]}</div><div class="tx"><div class="tt">{B.esc(it["titulo"].upper())}</div>{det}</div></div>')
        js.append(f'''
  tl.fromTo("#c{k}", {{xPercent: 110}}, {{xPercent: 0, duration: .45, ease: "expo.out"}}, {it['t']:.2f});
  tl.to("#c{k}", {{xPercent: -110, duration: .35, ease: "power3.in"}}, {b_ - .3:.2f});
  tl.to("#cnt", {{innerText: {it['n']}, duration: .01, snap: {{innerText: 1}}}}, {it['t']:.2f});
  tl.fromTo("#cnt", {{scale: 1.6}}, {{scale: 1, duration: .35, ease: "back.out(2)"}}, {it['t']:.2f});
  tl.to("#bar", {{scaleX: {it['n'] / total:.3f}, duration: .4, ease: "power3.out"}}, {it['t']:.2f});
  tl.fromTo("#ck{k}", {{scale: 0}}, {{scale: 1, duration: .3, ease: "back.out(2.4)"}}, {b_ - .45:.2f});''')
        for j, (t, _) in enumerate(it['det'][:2]):
            js.append(f'  tl.fromTo("#d{k}_{j}", {{opacity: 0, y: 24}}, {{opacity: 1, y: 0, duration: .35, ease: "power3.out"}}, {t - .05:.2f});')
    for i, (a, b) in enumerate(segs):
        js.append(f'  tl.fromTo("#win", {{scale: 1.035}}, {{scale: 1, duration: .4, ease: "expo.out"}}, {a:.2f});')
    checks = ''.join(f'<div class="ckrow"><div class="ck" id="ck{k}">✓</div><span>{B.esc(it["titulo"])}</span></div>' for k, it in enumerate(items))
    nombre = B.NOMBRES.get(prod, prod.title())
    js.append(f'''
  tl.fromTo("#end", {{yPercent: 100}}, {{yPercent: 0, duration: .5, ease: "expo.inOut"}}, {cta_t - .1:.2f});
  tl.fromTo("#end .row", {{x: -40, opacity: 0}}, {{x: 0, opacity: 1, duration: .35, stagger: .08, ease: "power3.out"}}, {cta_t + .25:.2f});
  tl.fromTo("#end .ml", {{scale: .4, rotation: -8}}, {{scale: 1, rotation: -2, duration: .45, ease: "back.out(2.2)"}}, {cta_t + .55:.2f});''')
    end_rows = ''.join(f'<div class="row">✓ {B.esc(it["titulo"])}</div>' for it in items)
    css = f'''
#root {{ background: {P['bg']}; color: {P['ink']}; font-family: MareaXB; }}
.dots {{ position: absolute; inset: 0; background-image: radial-gradient({P['ink']} 2px, transparent 2px); background-size: 54px 54px; opacity: .07; }}
#hdr {{ position: absolute; left: 70px; right: 70px; top: 150px; display: flex; justify-content: space-between; align-items: center; font-family: MareaBlack; font-size: 30px; letter-spacing: .14em; }}
#hdr .pill {{ background: {P['a1']}; color: {P['bg']}; padding: 8px 20px; border-radius: 40px; }}
#cntw {{ font-family: Anton; font-size: 64px; letter-spacing: 0; }} #cnt {{ display: inline-block; color: {P['a1']}; }}
#hook {{ position: absolute; left: 0; right: 0; top: 0; height: 1920px; background: {P['bg']}; z-index: 10; }}
#big {{ position: absolute; left: 0; right: 0; top: 330px; text-align: center; font-family: Anton; font-size: 620px; line-height: 1; color: {P['a1']}; }}
#hk {{ position: absolute; left: 0; right: 0; top: 1060px; text-align: center; font-family: MareaBlack; font-size: 96px; line-height: 1.02; }}
.ln {{ overflow: hidden; }} .l {{ display: inline-block; }}
#win {{ position: absolute; left: 70px; top: 620px; width: {WW}px; height: {WH}px; border-radius: 34px; overflow: hidden; background: #000; box-shadow: 0 30px 60px rgba(0,0,0,.35); }}
.card {{ position: absolute; left: 70px; right: 70px; top: 250px; height: 330px; display: flex; gap: 30px; align-items: center; background: {P['card']}; border-radius: 34px; padding: 30px 40px; }}
.card .n {{ font-family: Anton; font-size: 230px; line-height: 1; color: {P['a1']}; min-width: 150px; text-align: center; }}
.card .tt {{ font-family: MareaBlack; font-size: 70px; line-height: 1; margin-bottom: 14px; }}
.card .det {{ font-size: 36px; line-height: 1.2; opacity: .9; }}
.card.hot {{ background: {P['a1']}; color: {P['bg']}; }} .card.hot .n {{ color: {P['bg']}; }}
#barw {{ position: absolute; left: 70px; right: 70px; top: 1610px; height: 12px; border-radius: 6px; background: color-mix(in srgb, {P['ink']} 16%, transparent); }}
#bar {{ position: absolute; inset: 0; border-radius: 6px; background: {P['a2']}; transform-origin: 0 50%; }}
#cks {{ position: absolute; left: 70px; top: 1400px; display: flex; gap: 18px; }}
.ckrow {{ display: flex; align-items: center; gap: 10px; font-size: 24px; opacity: .85; }}
.ck {{ width: 44px; height: 44px; border-radius: 50%; background: {P['a2']}; color: {P['bg']}; font-family: MareaBlack; font-size: 30px; display: flex; align-items: center; justify-content: center; }}
#end {{ position: absolute; inset: 0; background: {P['a1']}; color: {P['bg']}; z-index: 20; padding: 330px 90px 0; }}
#end .h {{ font-family: Anton; font-size: 130px; line-height: 1; margin-bottom: 40px; }}
#end .row {{ font-family: MareaBlack; font-size: 54px; margin: 18px 0; }}
#end .e2 {{ margin-top: 70px; font-family: MareaBlack; font-size: 58px; }}
#end .ml {{ display: inline-block; background: #FFE600; color: #1b1b1b; padding: 10px 26px 16px; border-radius: 16px; border: 5px solid #1b1b1b; }}
#end .e3 {{ font-family: MareaXB; font-size: 50px; margin-top: 18px; }}
'''
    body = f'''
  <div class="dots"></div>
  <div id="hdr"><span class="pill">GUÍA MAREA</span><span id="cntw"><span id="cnt">0</span>/{total}</span></div>
  <div id="win">{''.join(vids)}</div>
  {''.join(cards)}
  <div id="barw"><div id="bar"></div></div>
  <div id="hook"><div id="big">{total}</div><div id="hk">{lines}</div></div>
  <div id="end"><div class="h">{B.esc(nombre.upper())}</div>{end_rows}
    <div class="e2">Encontralo en <span class="ml">Mercado Libre</span></div><div class="e3">(Marea) o en la web · link en el perfil</div></div>'''
    js.insert(0, '  gsap.set("#bar", {scaleX: 0}); gsap.set("#end", {yPercent: 100}); gsap.set(".card", {xPercent: 110});')
    mudo = B.hf_render(proj, B.hf_doc(TOT, css, body, '\n'.join(js), P['bg']))
    fx = [(0, 'boom', .6), (.12, 'swish', .4)] + [(it['t'], 'swish', .45) for it in items] + [(it['t'] + .1, 'pop', .3) for it in items]
    fx += [(cta_t - .1, 'whoosh', .4), (cta_t + .55, 'ding', .35)]
    B.cerrar(mudo, wav, words, out, tmp, cama='pulso', cama_db=-18, sfx=fx, sub_y=1500, sin_subs_desde=cta_t)
    cortes = sorted(set([0.0] + [a for a, _ in segs] + [it['t'] for it in items] + [cta_t, TOT]))
    return B.informe(out, ficha, words, cortes, gancho_hasta=min(1.2, F[0][-1][2]), red=red)
