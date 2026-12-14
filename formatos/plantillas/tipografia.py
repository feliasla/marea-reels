"""Formas geométricas y tipografía animada (HyperFrames): cada frase con una forma ("Un círculo: el aro") hace entrar
la forma llena de color y la convierte en máscara de la toma real; las frases sin forma son kinetic type palabra por
palabra sincronizado con la voz. Fondo de color plano que cambia con cada forma, contador 1/N y cierre con las formas."""
import re, math, random
import base as B

COL = ['#FF5A1F', '#1F48C9', '#FFD23F', '#F4EFE4', '#111111']
TXT = {'#FF5A1F': '#111111', '#1F48C9': '#FFFFFF', '#FFD23F': '#111111', '#F4EFE4': '#111111', '#111111': '#FFFFFF'}
CX, CY = 540, 860          # centro de las formas


def circulos(n, rnd, r0=120, r1=210):
    pts = []
    for _ in range(200):
        if len(pts) >= n: break
        r = rnd.uniform(r0, r1); x = rnd.uniform(140 + r * .3, 940 - r * .3); y = rnd.uniform(440 + r * .3, 1280 - r * .3)
        if all(math.hypot(x - a, y - b) > (r + c) * .82 for a, b, c in pts): pts.append((x, y, r))
    return ' '.join(f'M {x - r:.0f} {y:.0f} a {r:.0f} {r:.0f} 0 1 0 {2 * r:.0f} 0 a {r:.0f} {r:.0f} 0 1 0 {-2 * r:.0f} 0 Z' for x, y, r in pts)


def forma_de(t, rnd):
    t = t.lower()
    if 'círculo' in t or 'circulo' in t or 'aro' in t.split(':')[0]: return 'circle(390px at 540px 860px)'
    if 'cuadrado' in t: return 'inset(470px 150px 470px 150px round 30px)'
    if 'rectángulo' in t or 'rectangulo' in t: return 'polygon(90px 560px, 990px 520px, 990px 1180px, 90px 1220px)'
    if 'triángulo' in t or 'triangulo' in t: return 'polygon(540px 420px, 980px 1240px, 100px 1240px)'
    if 'curva' in t or 'ola' in t:
        return ("path('M 60 760 C 260 520, 420 520, 540 760 S 820 1000, 1020 760 L 1020 1080 C 820 1320, 660 1320, 540 1080 "
                "S 260 840, 60 1080 Z')")
    if 'gota' in t: return f"path('{circulos(7, rnd)}')"
    if 'sonrisa' in t:
        return "path('M 110 720 C 220 1180, 860 1180, 970 720 L 860 700 C 760 1020, 320 1020, 220 700 Z M 300 470 a 70 70 0 1 0 140 0 a 70 70 0 1 0 -140 0 Z M 640 470 a 70 70 0 1 0 140 0 a 70 70 0 1 0 -140 0 Z')"
    if 'línea' in t or 'linea' in t: return 'polygon(0px 760px, 1080px 700px, 1080px 960px, 0px 1020px)'
    return None


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'parque'); rnd = random.Random(seed)
    proj = B.hf_proyecto(); tmp = proj
    wav, words, D = B.voz(spec_dir, tmp, B.R.DUR_MAX[red])
    F = B.frases(words)
    cta_i = next((i for i, f in enumerate(F) if 'ncontralo' in f[0][0]), len(F)); cta_t = (F[cta_i][0][1] if cta_i < len(F) else D) - .05
    TOT = D + .5
    cuts = B.plan_cortes(cta_t, rnd, [f[0][1] - .04 for f in F], hi=1.8) + [TOT]
    formas = [(i, forma_de(' '.join(w[0] for w in f), rnd)) for i, f in enumerate(F[:cta_i])]
    n_formas = sum(1 for _, fm in formas if fm)
    clips = B.tomas(prod, 16, seed)
    body, js, fx = [], [], [(0, 'swish', .5)]
    ci = 0; k_forma = 0
    # gancho: número gigante con formas orbitando
    m = re.match(r'(\d+|uno|dos|tres|cuatro|cinco|seis)', (spec.get('gancho') or F[0][0][0]).lower())
    numtxt = {'dos': '2', 'tres': '3', 'cuatro': '4', 'cinco': '5', 'seis': '6', 'uno': '1'}.get(m.group(1), m.group(1)) if m else str(n_formas)
    resto = re.sub(r'^\S+\s*', '', spec.get('gancho') or 'FORMAS').upper() or 'FORMAS'
    body.append(f'''<div id="hook" class="scn" style="background:#111"><div class="orb o1"></div><div class="orb o2"></div><div class="orb o3"></div>
      <div id="hnum">{numtxt}</div><div id="hword">{B.esc(resto)}</div></div>''')
    h_end = F[1][0][1] - .05 if len(F) > 1 else 1.5
    js.append(f'''
  tl.fromTo("#hnum", {{scale: 0, rotation: -25}}, {{scale: 1, rotation: 0, duration: .45, ease: "back.out(2)"}}, 0);
  tl.fromTo("#hword", {{y: 120, opacity: 0}}, {{y: 0, opacity: 1, duration: .35, ease: "power4.out"}}, .2);
  tl.fromTo(".orb", {{scale: 0}}, {{scale: 1, duration: .4, stagger: .07, ease: "back.out(2.5)"}}, .05);
  tl.to(".o1", {{rotation: 360, duration: {h_end:.2f}, ease: "none"}}, 0); tl.to(".o2", {{rotation: -300, duration: {h_end:.2f}, ease: "none"}}, 0);
  tl.to(".o3", {{rotation: 200, duration: {h_end:.2f}, ease: "none"}}, 0);''')
    for x in [x for x in cuts if .4 < x < h_end - .3]:          # cortes dentro del gancho: flash de color + número que salta
        js.append(f'  tl.set("#hook", {{backgroundColor: "#1F48C9"}}, {x:.2f}); tl.fromTo("#hnum", {{scale: 1.18}}, {{scale: 1, duration: .3, ease: "expo.out", immediateRender: false}}, {x:.2f});')
    for i, f in enumerate(F[:cta_i]):
        if i == 0: continue
        a = f[0][1] - .05; b = (F[i + 1][0][1] - .05) if i + 1 < len(F) else cta_t
        fm = formas[i][1]; bg = COL[(i - 1) % len(COL)]; ink = TXT[bg]
        txt = ' '.join(w[0] for w in f)
        sid = f's{i}'
        if fm:
            k_forma += 1
            izq, der = (txt.split(':', 1) + [''])[:2]
            fill = COL[(i + 1) % len(COL)] if COL[(i + 1) % len(COL)] != bg else COL[(i + 2) % len(COL)]
            sub = [(x, y) for x, y in zip(cuts, cuts[1:]) if x < b - .05 and y > a + .05]
            vids = []
            for j, (x, y) in enumerate(sub):
                x0, y0 = max(a, x), min(b, y); c = clips[ci % len(clips)]; ci += 1
                src = B.toma(c, 1080, 1920, y0 - x0 + .3, rnd, modo='recorte')
                rel = B.hf_video(proj, f'{sid}_{j}.mp4', src)
                vids.append(f'<video class="clip vid" src="{rel}" muted playsinline data-start="{x0:.2f}" data-duration="{y0 - x0:.2f}" data-track-index="{2 + j % 2}"></video>')
            body.append(f'''<div id="{sid}" class="clip scn" data-start="{a:.2f}" data-duration="{b - a:.2f}" data-track-index="5" style="background:{bg};color:{ink}">
      <div class="mask" style="clip-path:{fm}">{''.join(vids)}<div class="fill" style="background:{fill}"></div></div>
      <div class="lbl"><span>{B.esc(izq.strip().upper())}</span></div><div class="lbl2" style="color:{fill if fill != bg else ink}{';font-size:140px' if len(der.strip()) > 11 else ''}"><span>{B.esc(der.strip().rstrip('.').upper())}</span></div>
      <div class="cnt">{k_forma}/{n_formas}</div></div>''')
            js.append(f'''
  tl.fromTo("#{sid} .mask", {{scale: 0, rotation: {rnd.choice([-30, 30, -15, 15])}, transformOrigin: "540px 860px"}}, {{scale: 1, rotation: 0, duration: .5, ease: "back.out(1.7)"}}, {a:.2f});
  tl.to("#{sid} .fill", {{opacity: 0, duration: .3, ease: "power2.out"}}, {a + .45:.2f});
  tl.fromTo("#{sid} .lbl span", {{yPercent: 110}}, {{yPercent: 0, duration: .35, ease: "power4.out"}}, {a + .05:.2f});
  tl.fromTo("#{sid} .lbl2 span", {{xPercent: 120}}, {{xPercent: 0, duration: .45, ease: "expo.out"}}, {(next((w[1] for w in f if w[0].endswith(':')), a) + .25):.2f});
  tl.fromTo("#{sid} .mask", {{scale: 1}}, {{scale: 1.06, duration: {b - a:.2f}, ease: "none", immediateRender: false}}, {a + .5:.2f});''')
            fx += [(a, 'swish', .45), (a + .45, 'pop', .35)]
        else:       # kinetic type palabra por palabra
            ws = ''.join(f'<span class="kw" id="{sid}w{j}" style="color:{COL[(i + j + 1) % len(COL)] if COL[(i + j + 1) % len(COL)] != bg else ink}">{B.esc(w[0].upper())}</span> ' for j, w in enumerate(f))
            body.append(f'<div id="{sid}" class="clip scn" data-start="{a:.2f}" data-duration="{b - a:.2f}" data-track-index="5" style="background:{bg};color:{ink}"><div class="kin">{ws}</div></div>')
            for j, w in enumerate(f):
                js.append(f'  tl.fromTo("#{sid}w{j}", {{y: 140, opacity: 0, rotation: {rnd.choice([-8, 8, -4, 4])}}}, {{y: 0, opacity: 1, rotation: 0, duration: .28, ease: "back.out(2.2)"}}, {w[1] - .04:.2f});')
            fx.append((a, 'whoosh', .3))
            for x in [x for x in cuts if a + .3 < x < b - .3]:        # corte: el fondo cambia de color
                nb = COL[(COL.index(bg) + 2) % len(COL)]
                js.append(f'  tl.set("#{sid}", {{backgroundColor: "{nb}"}}, {x:.2f});'); bg = nb
    # cierre: las formas chicas alrededor del CTA
    nombre = B.NOMBRES.get(prod, prod.title()).upper()
    body.append(f'''<div id="end" class="clip scn" data-start="{cta_t:.2f}" data-duration="{TOT - cta_t:.2f}" data-track-index="6" style="background:#111;color:#fff">
      <div class="sh c1"></div><div class="sh c2"></div><div class="sh c3"></div><div class="sh c4"></div>
      <div class="e1">{B.esc(nombre)}</div><div class="e2">Encontralo en</div><div class="e2"><span class="ml">Mercado Libre</span></div><div class="e3">(Marea) o en la web</div></div>''')
    js.append(f'''
  tl.fromTo("#end .sh", {{scale: 0, rotation: -90}}, {{scale: 1, rotation: 0, duration: .5, stagger: .07, ease: "back.out(2)"}}, {cta_t:.2f});
  tl.fromTo("#end .e1, #end .e2, #end .e3", {{y: 60, opacity: 0}}, {{y: 0, opacity: 1, duration: .35, stagger: .08, ease: "power3.out"}}, {cta_t + .15:.2f});''')
    fx.append((cta_t, 'whoosh', .4))
    css = '''
.scn { position: absolute; inset: 0; overflow: hidden; }
.mask { position: absolute; inset: 0; }
.fill { position: absolute; inset: 0; }
.lbl { position: absolute; left: 70px; right: 70px; top: 200px; overflow: hidden; font-family: Anton; font-size: 150px; line-height: 1.05; }
.lbl span, .lbl2 span { display: inline-block; }
.lbl2 { position: absolute; left: 70px; right: 40px; top: 1130px; overflow: hidden; font-family: Anton; font-size: 200px; line-height: 1.05; text-align: right; }
.cnt { position: absolute; right: 70px; top: 120px; font-family: MareaBlack; font-size: 44px; letter-spacing: .08em; }
.kin { position: absolute; left: 70px; right: 70px; top: 420px; font-family: Anton; font-size: 190px; line-height: 1.02; }
.kw { display: inline-block; }
#hook { z-index: 0; color: #fff; }
#hnum { position: absolute; left: 0; right: 0; top: 330px; text-align: center; font-family: Anton; font-size: 820px; line-height: 1; color: #FF5A1F; }
#hword { position: absolute; left: 0; right: 0; top: 1150px; text-align: center; font-family: Anton; font-size: 210px; }
.orb { position: absolute; left: 540px; top: 760px; width: 0; height: 0; }
.orb::after { content: ""; position: absolute; }
.o1::after { left: 330px; top: -60px; width: 120px; height: 120px; border-radius: 50%; background: #1F48C9; }
.o2::after { left: -460px; top: 120px; width: 130px; height: 130px; background: #FFD23F; }
.o3::after { left: 80px; top: 420px; width: 0; height: 0; border-left: 80px solid transparent; border-right: 80px solid transparent; border-bottom: 140px solid #F4EFE4; }
#end .sh { position: absolute; }
.c1 { left: 80px; top: 200px; width: 220px; height: 220px; border-radius: 50%; background: #FF5A1F; }
.c2 { right: 90px; top: 260px; width: 200px; height: 200px; background: #1F48C9; transform: rotate(12deg); }
.c3 { left: 120px; bottom: 260px; width: 0; height: 0; border-left: 110px solid transparent; border-right: 110px solid transparent; border-bottom: 190px solid #FFD23F; }
.c4 { right: 110px; bottom: 300px; width: 180px; height: 180px; border-radius: 50%; border: 28px solid #F4EFE4; }
#end .e1 { position: relative; margin-top: 620px; text-align: center; font-family: Anton; font-size: 150px; line-height: 1; }
#end .e2 { text-align: center; font-family: MareaBlack; font-size: 64px; margin-top: 24px; }
#end .ml { display: inline-block; background: #FFE600; color: #1b1b1b; padding: 10px 30px 16px; border-radius: 18px; }
#end .e3 { text-align: center; font-family: MareaXB; font-size: 54px; margin-top: 20px; }
'''
    mudo = B.hf_render(proj, B.hf_doc(TOT, css, '\n'.join(body), '\n'.join(js), '#111'))
    B.cerrar(mudo, wav, words, out, tmp, cama='pop', cama_db=-17, sfx=fx, sub_y=1540, sin_subs_desde=cta_t)
    cortes = sorted(set([0.0] + [x for x in cuts if x < cta_t] + [f[0][1] - .05 for f in F[1:cta_i]] + [cta_t, TOT]))
    return B.informe(out, ficha, words, cortes, gancho_hasta=min(1.0, F[0][-1][2]), red=red)
