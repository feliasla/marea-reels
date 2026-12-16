"""Historia en maqueta 3D (ficha historia-3d-maqueta, estilo historia-3D-maqueta).

Lo que explota es la HISTORIA con misterio, no el dato suelto:
  1. portada en el cuadro 0: 2–3 palabras enormes (blanco y amarillo) arriba del mundo en maqueta;
  2. cartel de lugar + fecha ("BUENOS AIRES · 29 de enero de 1957");
  3. relato tipo cuento en voz en off, con un giro; la cámara sigue la acción y cambia de tiro cada 1–2 s;
  4. círculo amarillo tipo lupa sobre el detalle clave (zoom de la cámara + máscara);
  5. remate que resuelve el misterio (tarjeta arriba del video REAL de la pileta) + cierre para compartir (o de venta).

Mundo: three.js dentro de HyperFrames (gratis, determinista: cada cuadro sale del tiempo, ver maqueta_js/mundo.js).
Personaje fijo de Marea: Tito, nene chibi con piluso amarillo y remera turquesa con raya blanca (aparece en todas).
La pileta NUNCA se dibuja: el producto sale solo en video real (escena "real").

Campos del spec (además de voice_text, producto, cta):
  "portada": ["43,3°", "¿EN SERIO?"]       2–3 palabras grandes (la segunda va en amarillo)
  "lugar":   "BUENOS AIRES · 29 de enero de 1957"
  "escenas": una por oración (sin el CTA): nombres de ESCENAS o "real"; {"e": "termometro", "lupa": "termometro"} pone la lupa
  "remate":  texto de la tarjeta final (≤12 palabras)
  "ficcion": true  -> pastilla "FICCIÓN" todo el video (historias inventadas, ej. de barrio)
"""
import os, re, sys, json, random, shutil
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, AQUI)
import base as B
import curiosidad as K

W, H = 1080, 1920
INK, AMA, ROJO = K.INK, K.AMA, K.ROJO

# escena -> (set, variante) del mundo 3D. "real" = tarjeta con video real de la pileta.
ESCENAS = {
    'ciudad_manana': ('ciudad', 'manana'), 'calle_calor': ('ciudad', 'calle_calor'), 'persianas': ('ciudad', 'persianas'),
    'sombra': ('ciudad', 'sombra'), 'record': ('ciudad', 'record'), 'observatorio': ('observatorio', ''), 'termometro': ('termometro', ''),
    'costanera': ('costanera', 'costanera'), 'balneario': ('costanera', 'balneario'), 'reglas': ('costanera', 'reglas'),
    'agua_turbia': ('costanera', 'agua_turbia'), 'vacio': ('costanera', 'vacio'), 'prohibido': ('costanera', 'prohibido'),
    'parque': ('parque', 'parque'), 'rulo': ('parque', 'rulo'), 'billete': ('parque', 'billete'), 'bajada': ('parque', 'bajada'),
    'golpe': ('parque', 'golpe'), 'abierto': ('parque', 'abierto'), 'cerrado': ('parque', 'cerrado'),
}
LUPAS = {'observatorio': 'termometro', 'termometro': 'termometro', 'record': 'termometro', 'reglas': 'cartel', 'prohibido': 'cartel',
         'billete': 'billete', 'golpe': 'nariz', 'rulo': 'rulo'}


def _assets(proj):
    nm = f'{B.HF}/node_modules/three'
    shutil.copy(f'{nm}/build/three.module.min.js', f'{proj}/assets/three.module.min.js')
    src = open(f'{nm}/examples/jsm/geometries/RoundedBoxGeometry.js').read()
    open(f'{proj}/assets/rbox.js', 'w').write(src)
    shutil.copy(f'{AQUI}/maqueta_js/mundo.js', f'{proj}/assets/mundo.js')


def portada_html(palabras):
    pal = [B.esc(p) for p in (palabras or [])[:3]]
    filas = ''.join(f'<div class="pw {"am" if i % 2 else "bl"}" id="pw{i}">{p}</div>' for i, p in enumerate(pal))
    return f'<div class="portada">{filas}</div>'


def lugar_html(lugar):
    partes = [x.strip() for x in (lugar or '').split('·')]
    a = B.esc(partes[0]); b = B.esc(' · '.join(partes[1:]))
    return f'<div class="lugar" id="lugar"><div class="pin"></div><div class="l1">{a}</div><div class="l2">{b}</div></div>'


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'jirafa'); rnd = random.Random(seed)
    lim = (ficha.get('reglas') or {})
    proj = B.hf_proyecto(); tmp = proj; _assets(proj)
    wav, words, D = B.voz(spec_dir, tmp, min(lim.get('dur_max', B.R.DUR_MAX[red]), B.R.DUR_MAX['youtube']), cierre=.4)
    S = K.oraciones(words)
    venta = spec.get('cta') == 'venta'
    cta_i = next((i for i, s in enumerate(S) if i >= len(S) - 2 and re.search(K.CTA_RE, ' '.join(w[0] for w in s), re.I)), len(S))
    cta_t = (S[cta_i][0][1] - .08) if cta_i < len(S) else D
    TOT = min(round(max(D + .35, cta_t + 2.4), 2), cta_t + 3.0)       # cierre ≤ 3 s (regla)
    esc = [K._norm(e) for e in (spec.get('escenas') or [])] or [{'e': 'portada'}]
    while len(esc) < cta_i: esc.append(dict(esc[-1]))
    esc = esc[:cta_i]
    primero = next((e for e in esc if e['e'] in ESCENAS), {'e': 'ciudad_manana'})
    if esc[0]['e'] == 'portada': esc[0] = {**primero, 'portada': True}
    tramos = []
    for i in range(cta_i):
        a = 0.0 if i == 0 else S[i][0][1] - .12
        if tramos and esc[i] == tramos[-1]['esc'] and not esc[i].get('portada'): continue
        tramos.append({'esc': esc[i], 'a': a})
    for k, t in enumerate(tramos): t['b'] = tramos[k + 1]['a'] if k + 1 < len(tramos) else cta_t
    cuts = B.plan_cortes(cta_t, rnd, [t['a'] for t in tramos[1:]]) + [TOT]
    segs = B.segmentos(cuts)
    cuerpo = [(a, b) for a, b in segs if a < cta_t - .01]
    reales = [(a, b) for a, b in cuerpo if any(t['a'] - .01 <= a < t['b'] - .01 and t['esc']['e'] == 'real' for t in tramos)]
    clips = K.tomas(prod, max(1, len(reales)) + 2, seed)
    nombre = B.NOMBRES.get(prod, prod.title())
    remate_k = max([k for k, t in enumerate(tramos) if t['esc']['e'] == 'real'] or [-1])
    body, js, fx, cfg = [], [], [(0, 'whoosh', .35)], []
    ci = 0
    for k, t in enumerate(tramos):
        e = t['esc']; a, b = t['a'], t['b']; p = f's{k}_'
        mis = [(x, y) for x, y in cuerpo if a - .01 <= x < b - .01] or [(a, b)]
        if e['e'] == 'real':
            cfg.append({'set': None, 'a': a, 'b': b})
            vv = []
            for j, (x, y) in enumerate(mis):
                if j == 0: x = a
                c = clips[ci % len(clips)]; ci += 1
                src = B.toma(c, 900, 1130, y - x + .9, rnd, modo='recorte')
                rel = B.hf_video(proj, f'v{ci:02d}.mp4', src)
                vv.append(f'<video id="v{ci:02d}" class="clip vid" src="{rel}" muted playsinline data-start="{x:.2f}" data-duration="{min(y + .75, TOT) - x:.2f}" data-track-index="{2 + (ci % 2)}"></video>')
                js.append(f'tl.fromTo("#{p}cam", {{scale: 1.0}}, {{scale: 1.06, duration: {y - x:.2f}, ease: "none"}}, {x:.2f});')
            inner = (f'<div class="card"><div class="ph">{"".join(vv)}</div><div class="pill">VIDEO REAL · {B.esc(nombre.upper())}</div></div>'
                     f'<div class="deco d1"></div><div class="deco d2"></div>')
            if k == remate_k and spec.get('remate'):
                inner += f'<div class="rem" id="{p}rem"><div class="rt">CÓMO TERMINÓ</div><div class="rx">{B.esc(spec["remate"])}</div></div>'
                js.append(f'tl.fromTo("#{p}rem", {{y: -420, rotation: -4}}, {{y: 0, rotation: -2, duration: .55, ease: "back.out(1.5)"}}, {a + .35:.2f});')
                fx.append((a + .45, 'ding', .45))
            fin = min(b + .05, TOT)
            body.append(f'<div id="{p}root" class="clip esc" data-start="{a:.2f}" data-duration="{fin - a:.2f}" data-track-index="{10 + k}" style="z-index:{10 + k}">'
                        f'<div class="in" id="{p}in"><div class="cam" id="{p}cam" style="background:#2B1E16">{inner}</div></div></div>')
            js.append(K.transicion('circulo', f'{p}in', a)); fx.append((a, 'whoosh', .45))
        else:
            st, v = ESCENAS.get(e['e'], ESCENAS['ciudad_manana'])
            beats = [x for x, _ in mis]
            lupa = e.get('lupa') if e.get('lupa') else None
            cfg.append({'set': st, 'v': v, 'a': a, 'b': b, 'beats': beats, 'lupa': lupa})
            for x in beats[1:]: fx.append((x - .05, 'swish', .2))
            if lupa: fx.append((beats[-1] + (.3 if len(beats) > 1 else .75), 'ding', .35))
            if k:   # cambio de escena: destello crema en círculo (la maqueta de al lado)
                body.append(f'<div class="clip flash" id="fl{k}" data-start="{a - .12:.2f}" data-duration=".42" data-track-index="{60 + k}" style="z-index:{150}"></div>')
                js.append(f'tl.fromTo("#fl{k}", {{clipPath: "circle(0% at 50% 45%)", opacity: 1}}, {{clipPath: "circle(80% at 50% 45%)", duration: .16, ease: "power2.in"}}, {a - .12:.2f});')
                js.append(f'tl.to("#fl{k}", {{opacity: 0, duration: .2, ease: "power1.out"}}, {a + .06:.2f});')
                fx.append((a - .1, 'whoosh', .4))
    # portada (cuadro 0) y cartel de lugar + fecha
    pf = tramos[1]['a'] if len(tramos) > 1 else 2.0
    port_fin = max(1.4, min(pf, 2.2))
    body.append(f'<div class="clip" id="port" data-start="0" data-duration="{port_fin + .3:.2f}" data-track-index="80" style="z-index:120">{portada_html(spec.get("portada") or [spec.get("gancho", "")])}</div>')
    js.append('tl.set("#port .pw", {opacity: 1}, 0);')
    js.append(f'tl.fromTo("#port .pw", {{scale: 1.25}}, {{scale: 1, duration: {port_fin:.2f}, ease: "power1.out"}}, 0);')
    js.append(f'tl.to("#port .pw", {{y: -900, opacity: 0, duration: .3, stagger: .06, ease: "power3.in"}}, {port_fin - .1:.2f});')
    if spec.get('lugar'):
        la = port_fin - .05; lb = min(la + 2.8, cta_t - .2)
        body.append(f'<div class="clip" id="lug" data-start="{la:.2f}" data-duration="{lb - la:.2f}" data-track-index="81" style="z-index:121">{lugar_html(spec["lugar"])}</div>')
        js.append(f'tl.fromTo("#lugar", {{y: -420, rotation: -9}}, {{y: 0, rotation: -3, duration: .5, ease: "back.out(1.6)"}}, {la:.2f});')
        js.append(f'tl.to("#lugar", {{y: -420, duration: .3, ease: "power2.in"}}, {lb - .32:.2f});')
        fx.append((la + .3, 'boom', .3))
    if spec.get('ficcion'):
        body.append(f'<div class="clip fic" id="fic" data-start="0" data-duration="{cta_t:.2f}" data-track-index="82" style="z-index:122">FICCIÓN · historia inventada</div>')
    # lienzo 3D + lupa + desenfoque de maqueta (tilt-shift)
    body.insert(0, f'<div class="clip" id="mundo" data-start="0" data-duration="{TOT:.2f}" data-track-index="1" style="z-index:1">'
                   '<canvas id="c3d" width="1080" height="1920"></canvas><div class="ts arriba"></div><div class="ts abajo"></div>'
                   '<div id="lupamask"></div><div id="lupa"><div class="vidrio"></div><div class="mango"></div></div></div>')
    # cierre
    if venta:
        c = clips[ci % len(clips)]
        src = B.toma(c, 760, 600, TOT - cta_t + .5, rnd, modo='recorte')
        rel = B.hf_video(proj, 'vcta.mp4', src)
        vid = f'<video id="vcta" class="clip vid" src="{rel}" muted playsinline data-start="{cta_t:.2f}" data-duration="{TOT - cta_t:.2f}" data-track-index="91"></video>'
        body.append(f'<div id="cta" class="clip esc" data-start="{cta_t:.2f}" data-duration="{TOT - cta_t:.2f}" data-track-index="90" style="z-index:190">'
                    f'<div class="in" id="ctain">{K.cierre_venta_html(nombre, vid)}</div></div>')
        js += [f'tl.fromTo("#cta .vv", {{y: -700, rotation: -6}}, {{y: 0, rotation: -2, duration: .45, ease: "back.out(1.4)"}}, {cta_t + .02:.2f});',
               f'tl.fromTo("#cta .sello", {{scale: 3, rotation: -30, opacity: 0}}, {{scale: 1, rotation: -12, opacity: 1, duration: .28, ease: "power4.in"}}, {cta_t + .35:.2f});',
               f'tl.fromTo("#cta .v1", {{scale: .6, opacity: 0}}, {{scale: 1, opacity: 1, duration: .3, ease: "back.out(2)"}}, {cta_t + .3:.2f});',
               f'tl.fromTo("#cta .ml", {{y: 120, opacity: 0}}, {{y: 0, opacity: 1, duration: .32, ease: "back.out(1.8)"}}, {cta_t + .55:.2f});']
        fx += [(cta_t, 'whoosh', .5), (cta_t + .4, 'boom', .45), (cta_t + .6, 'pop', .5)]
    else:
        body.append(f'<div id="cta" class="clip esc" data-start="{cta_t:.2f}" data-duration="{TOT - cta_t:.2f}" data-track-index="90" style="z-index:190">'
                    f'<div class="in" id="ctain">{K.cierre_html()}</div></div>')
        js += [f'tl.fromTo("#avion", {{x: -700, y: 300, rotation: 20}}, {{x: 0, y: 0, rotation: -8, duration: .6, ease: "power3.out"}}, {cta_t + .05:.2f});',
               f'tl.fromTo("#cta .c1", {{scale: .6, opacity: 0}}, {{scale: 1, opacity: 1, duration: .35, ease: "back.out(2)"}}, {cta_t + .15:.2f});',
               f'tl.fromTo("#cta .c2", {{y: 80, opacity: 0}}, {{y: 0, opacity: 1, duration: .35, ease: "back.out(1.6)"}}, {cta_t + .55:.2f});',
               f'tl.fromTo("#cta .flecha", {{y: -20}}, {{y: 20, duration: .35, yoyo: true, repeat: 5, ease: "sine.inOut"}}, {cta_t + .7:.2f});']
        fx += [(cta_t, 'whoosh', .5), (cta_t + .15, 'pop', .5)]
    js.append(K.transicion('circulo', 'ctain', cta_t))
    body.append(K.subtitulos(words, cta_t, js))
    cfgjs = json.dumps({'tot': TOT, 'tramos': cfg}, ensure_ascii=False)
    body.append(f'<script>window.MAQUETA = {cfgjs};</script>'
                '<script type="importmap">{"imports": {"three": "./assets/three.module.min.js", "rbox": "./assets/rbox.js"}}</script>'
                '<script type="module" src="assets/mundo.js"></script>')
    mudo = B.hf_render(proj, B.hf_doc(TOT, K.CSS + CSS, '\n'.join(body), '\n'.join('  ' + l for l in js), '#2B1E16'))
    B.cerrar(mudo, wav, words, out, tmp, cama=B.cama_red(red, 'lofi'), cama_db=-20, sfx=fx, subs=False)
    cortes = sorted(set([0.0] + [a for a, _ in cuerpo] + [cta_t, TOT]))
    return B.informe(out, ficha, words, cortes, gancho_hasta=min(1.2, cortes[1] if len(cortes) > 1 else 1.2), red=red,
                     extra={'estilo': ficha.get('estilo'), 'cierre': 'venta' if venta else 'compartir', 'escenas': [t['esc']['e'] for t in tramos]})


CSS = f'''
#mundo {{ position: absolute; inset: 0; }}
#c3d {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; }}
.ts {{ position: absolute; left: 0; right: 0; height: 520px; backdrop-filter: blur(7px); pointer-events: none; }}
.ts.arriba {{ top: 0; -webkit-mask-image: linear-gradient(#000 20%, transparent); mask-image: linear-gradient(#000 20%, transparent); }}
.ts.abajo {{ bottom: 0; -webkit-mask-image: linear-gradient(transparent, #000 80%); mask-image: linear-gradient(transparent, #000 80%); }}
#lupamask {{ position: absolute; inset: 0; opacity: 0; }}
#lupa {{ position: absolute; left: 0; top: 0; width: 460px; height: 460px; opacity: 0; transform-origin: 50% 50%; }}
#lupa .vidrio {{ position: absolute; inset: 0; border-radius: 50%; border: 24px solid {AMA}; box-shadow: 0 0 0 8px {INK}, inset 0 0 0 6px rgba(255,255,255,.5), 0 18px 40px rgba(0,0,0,.35); }}
#lupa .mango {{ position: absolute; left: 380px; top: 380px; width: 64px; height: 210px; border-radius: 32px; background: {AMA}; border: 8px solid {INK}; transform: rotate(-45deg); transform-origin: 32px 0; }}
.flash {{ position: absolute; inset: 0; background: #FFF4E0; }}
.portada {{ position: absolute; left: 0; right: 0; top: 330px; text-align: center; }}
.pw {{ font-family: Anton; font-size: 250px; line-height: .98; letter-spacing: 2px; opacity: 0;
  -webkit-text-stroke: 12px {INK}; paint-order: stroke fill; text-shadow: 0 18px 0 rgba(27,36,64,.55); }}
.pw.bl {{ color: #FFFFFF; }} .pw.am {{ color: {AMA}; font-size: 190px; }}
.lugar {{ position: absolute; left: 90px; right: 90px; top: 250px; background: {INK}; border: 10px solid {AMA}; border-radius: 26px; padding: 34px 30px 38px; text-align: center; box-shadow: 0 22px 0 rgba(0,0,0,.25); }}
.lugar .pin {{ position: absolute; left: 50%; top: -30px; width: 52px; height: 52px; margin-left: -26px; border-radius: 50%; background: {ROJO}; border: 8px solid #fff; }}
.lugar .l1 {{ font-family: Anton; font-size: 104px; line-height: 1; color: #fff; letter-spacing: 3px; }}
.lugar .l2 {{ font-family: MareaXB; font-size: 52px; color: {AMA}; margin-top: 14px; }}
.fic {{ position: absolute; left: 40px; top: 60px; background: #fff; color: {INK}; font-family: MareaBlack; font-size: 30px; padding: 10px 22px; border-radius: 30px; border: 4px solid {INK}; }}
'''
