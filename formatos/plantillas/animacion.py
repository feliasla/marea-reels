"""Animación de personas (HyperFrames + SVG): un personaje dibujado en vector plano (papá, mamá, abuela… según el guion)
actúa cada frase con poses (brazos cruzados, reposera y mate, sacarse las ojotas, abajo del rociador, festejo mojado),
con un reloj que corre ("Minuto uno…") y un globo de diálogo. La pileta y los chicos aparecen SOLO en la foto real
(una polaroid con la toma real que corta cada 1–2 s): lo dibujado nunca reemplaza al producto."""
import re, random
import base as B

PERS = {   # piel, pelo, remera, short, extra
    'papá': dict(piel='#F2C29B', pelo='#3B2A20', remera='#1F48C9', short='#FF5A1F', bigote=True, largo=False, canas=False),
    'mamá': dict(piel='#E8B38E', pelo='#5A2E1A', remera='#FF5A1F', short='#1F48C9', bigote=False, largo=True, canas=False),
    'abuela': dict(piel='#F0C6A8', pelo='#D9D9D9', remera='#8E44AD', short='#2C3E50', bigote=False, largo=False, canas=True),
    'abuelo': dict(piel='#EDBE98', pelo='#DADADA', remera='#16A085', short='#2C3E50', bigote=True, largo=False, canas=True),
}
POSES = [('abanico', r'abanic|calor|transpir|derrit'), ('pie', r'un pie|la punta|el dedo|prueba el agua|mete un'),
         ('rociador', r'rociador|abajo del agua|chorro'), ('mojado', r'moj|no se quiere ir|empapad|feliz|se tira'), ('mate', r'reposera|mate'),
         ('ojotas', r'ojotas|zapatillas|se saca'), ('chicos', r'chicos|nenes|hijos'), ('cruzado', r'no me meto|ni loco|no pienso|dijo')]
NUM = {'uno': 1, 'dos': 2, 'tres': 3, 'cuatro': 4, 'cinco': 5, 'seis': 6, 'siete': 7, 'ocho': 8, 'nueve': 9, 'diez': 10, 'once': 11, 'doce': 12,
       'quince': 15, 'veinte': 20, 'veinticinco': 25, 'treinta': 30, 'treinta y dos': 32, 'treinta y cuatro': 34, 'treinta y cinco': 35,
       'treinta y seis': 36, 'treinta y ocho': 38, 'cuarenta': 40}
DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
# variantes del formato (la ficha elige; si no, se deduce del guion)
ESCENAS = {
    'dia': dict(cielo='linear-gradient(#7CCBFF, #CDEEFF 62%)', astro='#FFD23F', halo='rgba(255,210,63,.25)', nube='#fff', cerco=('#E9D3A6', '#D4B983', '#C9A86B'), pasto=('#5BC46A', '#4AAE59'), luces=False),
    'atardecer': dict(cielo='linear-gradient(#FF8A5B, #FFC46B 48%, #FFE3A3 70%)', astro='#FFF1C1', halo='rgba(255,241,193,.35)', nube='#FFD9C2', cerco=('#D9A77A', '#BF8B5F', '#A8744A'), pasto=('#4FA85A', '#3F9049'), luces=False),
    'noche': dict(cielo='linear-gradient(#0E1B4D, #24346E 60%, #3A4C8C)', astro='#F4F1DE', halo='rgba(244,241,222,.18)', nube='#33467F', cerco=('#5B4B6E', '#4A3C5C', '#3B2F4A'), pasto=('#2F6B45', '#285C3B'), luces=True),
}


def personaje(p):
    q = PERS[p]
    hair = (f'<path d="M108 168 C 96 60, 304 60, 292 168 L 300 330 C 280 300, 270 220, 262 150 C 220 120, 180 120, 138 150 C 130 220, 120 300, 100 330 Z" fill="{q["pelo"]}"/>'
            if q['largo'] else
            f'<circle cx="200" cy="72" r="40" fill="{q["pelo"]}"/><path d="M110 160 C 110 70, 290 70, 290 160 C 260 110, 140 110, 110 160 Z" fill="{q["pelo"]}"/>' if q['canas'] else
            f'<path d="M106 165 C 100 66, 300 66, 294 165 C 270 120, 230 104, 200 112 C 170 104, 130 120, 106 165 Z" fill="{q["pelo"]}"/>')
    bigote = f'<path d="M160 205 C 175 192, 195 196, 200 204 C 205 196, 225 192, 240 205 C 222 214, 205 212, 200 206 C 195 212, 178 214, 160 205 Z" fill="{q["pelo"]}"/>' if q['bigote'] else ''
    lentes = '<g stroke="#222" stroke-width="5" fill="none"><circle cx="166" cy="168" r="24"/><circle cx="234" cy="168" r="24"/><path d="M190 168 L210 168"/></g>' if q['canas'] else ''
    return f'''<svg id="pj" viewBox="0 0 400 760" width="460" height="874">
  <ellipse cx="200" cy="742" rx="150" ry="16" fill="rgba(0,0,0,.18)"/>
  <g id="repo" opacity="0"><path d="M40 560 L360 520 L380 600 L60 640 Z" fill="#FFD23F" stroke="#C9A100" stroke-width="6"/><path d="M80 640 L50 740 M330 600 L360 740" stroke="#8a6d00" stroke-width="12" stroke-linecap="round"/></g>
  <g id="cuerpo">
    <g id="pierL"><rect x="136" y="440" width="58" height="250" rx="26" fill="{q['piel']}"/><rect x="128" y="430" width="74" height="120" rx="20" fill="{q['short']}"/><ellipse cx="160" cy="700" rx="44" ry="18" fill="#222"/></g>
    <g id="pierR"><rect x="206" y="440" width="58" height="250" rx="26" fill="{q['piel']}"/><rect x="198" y="430" width="74" height="120" rx="20" fill="{q['short']}"/><ellipse cx="244" cy="700" rx="44" ry="18" fill="#222"/></g>
    <rect x="108" y="250" width="184" height="215" rx="58" fill="{q['remera']}"/>
    <path d="M150 262 C 170 300, 230 300, 250 262" stroke="rgba(255,255,255,.35)" stroke-width="10" fill="none"/>
    <g id="brL"><rect x="78" y="262" width="52" height="205" rx="26" fill="{q['piel']}"/><rect x="74" y="256" width="60" height="70" rx="24" fill="{q['remera']}"/></g>
    <g id="brR"><rect x="270" y="262" width="52" height="205" rx="26" fill="{q['piel']}"/><rect x="266" y="256" width="60" height="70" rx="24" fill="{q['remera']}"/>
      <g id="mate" opacity="0"><ellipse cx="296" cy="486" rx="34" ry="40" fill="#7a4a24"/><rect x="270" y="440" width="52" height="16" rx="8" fill="#c0c0c0"/><path d="M300 446 L322 380" stroke="#d8d8d8" stroke-width="7" stroke-linecap="round"/></g></g>
    <g id="cabeza">
      <rect x="176" y="225" width="48" height="40" fill="{q['piel']}"/>
      <circle cx="200" cy="160" r="96" fill="{q['piel']}"/>
      <ellipse cx="104" cy="168" rx="16" ry="24" fill="{q['piel']}"/><ellipse cx="296" cy="168" rx="16" ry="24" fill="{q['piel']}"/>
      {hair}
      <g id="ojos"><ellipse cx="166" cy="166" rx="11" ry="14" fill="#222"/><ellipse cx="234" cy="166" rx="11" ry="14" fill="#222"/>
        <circle cx="170" cy="161" r="4" fill="#fff"/><circle cx="238" cy="161" r="4" fill="#fff"/></g>
      {lentes}
      <path id="cejaL" d="M146 136 L186 128" stroke="{q['pelo'] if not q['canas'] else '#888'}" stroke-width="9" stroke-linecap="round"/>
      <path id="cejaR" d="M214 128 L254 136" stroke="{q['pelo'] if not q['canas'] else '#888'}" stroke-width="9" stroke-linecap="round"/>
      {bigote}
      <path id="serio" d="M172 232 C 190 222, 210 222, 228 232" stroke="#6b2b1b" stroke-width="8" fill="none" stroke-linecap="round"/>
      <path id="risa" d="M164 222 C 180 262, 220 262, 236 222 Z" fill="#6b2b1b" opacity="0"/>
      <ellipse cx="146" cy="200" rx="18" ry="10" fill="#ff8a8a" opacity=".35"/><ellipse cx="254" cy="200" rx="18" ry="10" fill="#ff8a8a" opacity=".35"/>
    </g>
  </g>
  <g id="ojota" opacity="0"><ellipse cx="330" cy="640" rx="40" ry="16" fill="#FF5A1F"/><path d="M318 632 L330 616 L344 632" stroke="#fff" stroke-width="5" fill="none"/></g>
</svg>'''


def gotas(n, rnd):
    return ''.join(f'<div class="gt" style="left:{rnd.uniform(-20, 440):.0f}px;top:{rnd.uniform(-200, 120):.0f}px;transform:scale({rnd.uniform(.6, 1.2):.2f})"></div>' for _ in range(n))


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'rip'); rnd = random.Random(seed)
    proj = B.hf_proyecto(); tmp = proj
    wav, words, D = B.voz(spec_dir, tmp, B.R.DUR_MAX[red])
    F = B.frases(words)
    cta_i = next((i for i, f in enumerate(F) if 'ncontralo' in f[0][0]), len(F)); cta_t = (F[cta_i][0][1] if cta_i < len(F) else D) - .05
    TOT = D + .2
    txt = lambda f: ' '.join(w[0] for w in f)
    full = spec.get('voice_text', '').lower()
    V = dict(ficha.get('variante') or {}); V.update(spec.get('variante') or {})
    quien = V.get('personaje') or next((p for p in ('abuela', 'abuelo', 'mamá', 'papá') if p in full), 'papá')
    escena = V.get('escena') or ('noche' if re.search(r'de noche|las once|medianoche|luna', full) else 'atardecer' if re.search(r'atardecer|las siete|las ocho de la tarde|se va el sol', full) else 'dia')
    E = ESCENAS[escena]
    contador = V.get('contador') or ('termo' if re.search(r'\bgrados\b', full) else 'cal' if re.search(r'^(lunes|martes)|\. (lunes|martes)', full) else 'reloj')
    m = re.search(r'dijo:?\s*([^.!?]+[.!?]?)', spec.get('voice_text', ''), re.I)
    frase_globo = (m.group(1).strip() if m else (spec.get('gancho') or '').strip('"')).strip().rstrip('.')
    cuts = B.plan_cortes(cta_t, rnd, [f[0][1] - .04 for f in F]) + [TOT]
    segs = B.segmentos(cuts)[:-1]
    FW, FH = 712, 760
    clips = B.tomas(prod, len(segs), seed)
    vids = B.hf_clips(proj, segs, clips, FW, FH, rnd)
    js = ['  gsap.set("#bub", {scale: 0, transformOrigin: "0% 100%"}); gsap.set(".gt", {opacity: 0});']
    js.append('''
  tl.fromTo("#bub", {scale: 0, rotation: -10}, {scale: 1, rotation: 0, duration: .35, ease: "back.out(2.4)"}, 0);
  tl.fromTo("#pjw", {y: 260}, {y: 0, duration: .35, ease: "back.out(1.6)"}, 0);
  tl.fromTo("#frame", {y: -900, rotation: -12}, {y: 0, rotation: 3, duration: .55, ease: "back.out(1.3)"}, .15);''')
    fx = [(0, 'pop', .6), (.15, 'whoosh', .4)]
    pose_prev = None; reloj = None
    for i, f in enumerate(F[:cta_i]):
        a = 0.0 if i == 0 else f[0][1] - .05
        t = txt(f).lower(); pose = next((p for p, rx in POSES if re.search(rx, t)), pose_prev or 'cruzado')
        lab, ang, nivel = contar(t)
        if lab:
            js.append(f'''  tl.set("#rtxt", {{innerText: "{lab}"}}, {a + .05:.2f}); tl.fromTo("#reloj", {{rotationX: 90}}, {{rotationX: 0, duration: .3, ease: "back.out(2)"}}, {a:.2f});''')
            if contador == 'reloj': js.append(f'  tl.to("#aguja", {{rotation: {ang}, duration: .5, ease: "back.out(2)", svgOrigin: "60 60"}}, {a:.2f});')
            if contador == 'termo': js.append(f'  tl.to("#merc", {{scaleY: {nivel:.2f}, duration: .5, ease: "back.out(1.6)", svgOrigin: "60 104"}}, {a:.2f});')
            if contador == 'cal': js.append(f'  tl.fromTo("#hoja", {{rotationX: 0}}, {{rotationX: -90, duration: .25, ease: "power2.in", transformOrigin: "50% 0%"}}, {a:.2f}); tl.set("#hoja", {{rotationX: 0}}, {a + .26:.2f});')
            fx.append((a, 'tick', .6)); reloj = True
        if i == 1 and not reloj:
            js.append(f'  tl.fromTo("#reloj", {{scale: 0}}, {{scale: 1, duration: .3, ease: "back.out(2)"}}, {a:.2f});')
        if i == 1: js.append(f'  tl.to("#bub", {{scale: 0, duration: .2, ease: "power2.in"}}, {a + .2:.2f});')
        if pose != pose_prev:
            js.append(pose_js(pose, a))
            fx.append((a, 'swish', .35))
            if pose in ('rociador', 'mojado'): fx.append((a + .1, 'splash', .5))
        pose_prev = pose
    # remate: el globo vuelve tachado
    if len(F) > 2:
        a = F[cta_i - 1][0][1] - .05 if cta_i >= 2 else F[-1][0][1]
        js.append(f'''  tl.to("#bub", {{scale: 1, duration: .3, ease: "back.out(2)"}}, {a:.2f});
  tl.fromTo("#tach", {{scaleX: 0}}, {{scaleX: 1, duration: .3, ease: "power3.out"}}, {a + .3:.2f});''')
        fx.append((a + .3, 'scratch', .4))
    for a, _ in segs[1:]:
        js.append(f'  tl.fromTo("#frame .ph", {{scale: 1.05}}, {{scale: 1, duration: .35, ease: "expo.out"}}, {a:.2f});')
    nombre = B.NOMBRES.get(prod, prod.title()).upper()
    js.append(f'''
  tl.fromTo("#end", {{yPercent: -100}}, {{yPercent: 0, duration: .45, ease: "expo.inOut"}}, {cta_t - .1:.2f});
  tl.to("#brR", {{rotation: -150, svgOrigin: "296 272", duration: .25, ease: "power2.out"}}, {cta_t:.2f});
  tl.to("#brR", {{rotation: -120, svgOrigin: "296 272", duration: .25, ease: "sine.inOut", yoyo: true, repeat: 5}}, {cta_t + .25:.2f});
  tl.fromTo("#end .ml", {{scale: .4}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {cta_t + .4:.2f});''')
    css = f'''
#sky {{ position: absolute; inset: 0; background: {E['cielo']}; }}
#sun {{ position: absolute; left: 70px; top: 90px; width: 180px; height: 180px; border-radius: 50%; background: {E['astro']}; box-shadow: 0 0 0 26px {E['halo']}; }}
.cl {{ position: absolute; height: 70px; border-radius: 40px; background: {E['nube']}; }}
#fence {{ position: absolute; left: 0; right: 0; top: 1040px; height: 200px; background: repeating-linear-gradient(90deg, {E['cerco'][0]} 0 54px, {E['cerco'][1]} 54px 62px); border-top: 10px solid {E['cerco'][2]}; }}
#grass {{ position: absolute; left: 0; right: 0; top: 1230px; bottom: 0; background: {E['pasto'][0]}; }}
#grass::after {{ content: ""; position: absolute; left: 0; right: 0; top: 0; height: 26px; background: {E['pasto'][1]}; }}
#luces {{ position: absolute; left: -20px; right: -20px; top: 990px; height: 90px; }}
.lz {{ position: absolute; width: 26px; height: 26px; border-radius: 50%; background: #FFE08A; box-shadow: 0 0 22px 8px rgba(255,224,138,.55); }}
.st {{ position: absolute; width: 5px; height: 5px; border-radius: 50%; background: #fff; }}
#abanico {{ position: absolute; left: 330px; top: 1260px; width: 0; height: 0; border-left: 70px solid transparent; border-right: 70px solid transparent; border-top: 120px solid #FF5A1F; border-radius: 50%; opacity: 0; }}
#hoja {{ position: absolute; inset: 0; }}
#frame {{ position: absolute; left: 270px; top: 150px; width: {FW + 48}px; height: {FH + 140}px; background: #fff; padding: 24px; box-shadow: 0 26px 50px rgba(0,0,0,.25); transform: rotate(3deg); }}
#frame .ph {{ position: relative; width: {FW}px; height: {FH}px; overflow: hidden; background: #000; }}
#frame .cap {{ font-family: Hand; font-size: 56px; color: #333; text-align: center; margin-top: 14px; }}
#reloj {{ position: absolute; left: 60px; top: 330px; width: 220px; height: 220px; border-radius: 50%; background: #fff; border: 12px solid #111; display: flex; align-items: center; justify-content: center; }}
#reloj svg {{ position: absolute; left: 35px; top: 30px; }}
#rtxt {{ position: absolute; bottom: -78px; left: -40px; right: -40px; text-align: center; font-family: Anton; font-size: 64px; color: #111; background: #FFD23F; border-radius: 14px; }}
#pjw {{ position: absolute; left: 40px; top: 1030px; width: 460px; height: 874px; }}
#bub {{ position: absolute; left: 430px; top: 1110px; width: 600px; padding: 34px 40px; background: #fff; border: 8px solid #111; border-radius: 50px; font-family: Marker; font-size: 76px; line-height: 1.05; color: #111; text-align: center; }}
#bub::after {{ content: ""; position: absolute; left: -46px; bottom: 40px; border-top: 30px solid transparent; border-bottom: 30px solid transparent; border-right: 46px solid #111; }}
#tach {{ position: absolute; left: 20px; right: 20px; top: 48%; height: 14px; background: #E53935; transform-origin: 0 50%; transform: rotate(-6deg); border-radius: 7px; }}
#gts {{ position: absolute; left: 40px; top: 1000px; width: 460px; height: 300px; }}
.gt {{ position: absolute; width: 22px; height: 34px; background: #3BA7FF; border-radius: 50% 50% 50% 50% / 60% 60% 40% 40%; }}
#end {{ position: absolute; left: 0; right: 0; top: 0; height: 1000px; background: #111; color: #fff; z-index: 20; border-radius: 0 0 60px 60px; padding-top: 240px; text-align: center; }}
#end .e1 {{ font-family: Anton; font-size: 140px; line-height: 1; }}
#end .e2 {{ font-family: MareaBlack; font-size: 62px; margin-top: 40px; }}
#end .ml {{ display: inline-block; background: #FFE600; color: #1b1b1b; padding: 10px 28px 16px; border-radius: 18px; margin-top: 18px; }}
#end .e3 {{ font-family: MareaXB; font-size: 52px; margin-top: 22px; }}
'''
    estrellas = ''.join(f'<div class="st" style="left:{rnd.uniform(0, 1080):.0f}px;top:{rnd.uniform(0, 900):.0f}px;opacity:{rnd.uniform(.4, 1):.2f}"></div>' for _ in range(60)) if escena == 'noche' else ''
    luces = ('<svg id="luces" viewBox="0 0 1120 90" preserveAspectRatio="none"><path d="M0 10 Q 280 90 560 20 T 1120 14" stroke="#222" stroke-width="4" fill="none"/></svg>'
             + ''.join(f'<div class="lz" style="left:{x}px;top:{1000 + int(40 * abs(((x / 560) % 1) - .5) * -2 + 40)}px"></div>' for x in range(30, 1080, 92))) if E['luces'] else ''
    nubes = ''.join(f'<div class="cl" style="left:{x}px;top:{y}px;width:{w}px"></div>' for x, y, w in ((300, 80, 220), (760, 140, 260), (520, 40, 160)))
    body = f'''
  <div id="sky"></div>{estrellas}<div id="sun"></div>{nubes}<div id="fence"></div>{luces}<div id="grass"></div>
  <div id="frame"><div class="ph">{''.join(vids)}</div><div class="cap">{B.esc(B.NOMBRES.get(prod, prod))} · foto real</div></div>
  <div id="reloj">{widget(contador)}<div id="rtxt">{ {'reloj': 'MIN 0', 'termo': '25°', 'cal': 'HOY'}[contador] }</div></div>
  <div id="pjw">{personaje(quien)}<div id="gts">{gotas(26, rnd)}</div></div><div id="abanico"></div>
  <div id="bub">"{B.esc(frase_globo)}"<div id="tach"></div></div>
  <div id="end"><div class="e1">{B.esc(nombre)}</div><div class="e2">Encontralo en<br><span class="ml">Mercado Libre</span></div><div class="e3">(Marea) o en la web</div></div>'''
    js.insert(1, '  gsap.set("#tach", {scaleX: 0}); gsap.set("#end", {yPercent: -100}); gsap.set("#reloj", {transformPerspective: 600});')
    if contador == 'reloj': js.insert(1, '  gsap.set("#aguja", {rotation: 0, svgOrigin: "60 60"});')
    if contador == 'termo': js.insert(1, '  gsap.set("#merc", {scaleY: .15, svgOrigin: "60 104"});')
    mudo = B.hf_render(proj, B.hf_doc(TOT, css, body, '\n'.join(js), '#7CCBFF'))
    B.cerrar(mudo, wav, words, out, tmp, cama='rebote', cama_db=-18, sfx=fx, sub_y=1560, sin_subs_desde=cta_t)
    cortes = sorted(set([0.0] + [a for a, _ in segs] + [cta_t, TOT]))
    rep = B.informe(out, ficha, words, cortes, gancho_hasta=min(1.0, F[0][-1][2]), red=red)
    if isinstance(rep, dict): rep['variante'] = {'personaje': quien, 'escena': escena, 'contador': contador}
    return rep


def numero(w):
    w = w.strip(' .,:;').lower()
    return int(w) if w.isdigit() else NUM.get(w)


def contar(t):
    """Frase -> (etiqueta del contador, ángulo de aguja, nivel del termómetro 0–1)."""
    t = t.strip().lower()
    m = re.match(r'(minuto|hora)s?\s+([\w ]+?)[:,.]', t + ':')
    if m:
        n = numero(m.group(2))
        if n is not None: return (('MIN ' if m.group(1) == 'minuto' else 'HORA ') + str(n), n * (24 if m.group(1) == 'minuto' else 30), 0)
    m = re.match(r'([\w ]+?)\s+grados', t)
    if m:
        n = numero(m.group(1))
        if n is not None: return (f'{n}°', 0, max(.15, min(1, (n - 20) / 22)))
    m = re.match(r'(lunes|martes|miércoles|jueves|viernes|sábado|domingo)', t)
    if m: return (m.group(1).upper()[:3], 0, 0)
    return (None, 0, 0)


def widget(c):
    if c == 'termo':
        return ('<svg width="130" height="150" viewBox="0 0 120 140" style="top:18px"><rect x="48" y="8" width="24" height="96" rx="12" fill="#eee" stroke="#111" stroke-width="5"/>'
                '<rect id="merc" x="54" y="14" width="12" height="90" rx="6" fill="#E53935"/><circle cx="60" cy="112" r="20" fill="#E53935" stroke="#111" stroke-width="5"/></svg>')
    if c == 'cal':
        return ('<svg width="130" height="130" viewBox="0 0 120 120"><rect x="14" y="20" width="92" height="86" rx="12" fill="#fff" stroke="#111" stroke-width="6"/>'
                '<rect x="14" y="20" width="92" height="26" rx="10" fill="#E53935"/><g id="hoja"><path d="M30 64 H90 M30 82 H74" stroke="#111" stroke-width="7" stroke-linecap="round"/></g>'
                '<path d="M38 10 V30 M82 10 V30" stroke="#111" stroke-width="7" stroke-linecap="round"/></svg>')
    return '<svg width="130" height="130" viewBox="0 0 120 120"><circle cx="60" cy="60" r="6" fill="#111"/><path id="aguja" d="M60 60 L60 14" stroke="#E53935" stroke-width="10" stroke-linecap="round"/></svg>'


def pose_js(pose, a):
    """Transiciones de pose del personaje (todas en .35 s)."""
    base = (f'  tl.to("#brL", {{rotation: 0, svgOrigin: "104 272", duration: .3}}, {a:.2f}); tl.to("#brR", {{rotation: 0, svgOrigin: "296 272", duration: .3}}, {a:.2f});'
            f' tl.to("#cuerpo", {{y: 0, rotation: 0, svgOrigin: "200 700", duration: .3}}, {a:.2f}); tl.to("#repo, #mate, #ojota, #abanico", {{opacity: 0, duration: .15}}, {a:.2f}); tl.to("#pierR", {{rotation: 0, svgOrigin: "235 440", duration: .2}}, {a:.2f});'
            f' tl.to("#risa", {{opacity: 0, duration: .1}}, {a:.2f}); tl.to("#serio", {{opacity: 1, duration: .1}}, {a:.2f});'
            f' tl.to("#cejaL", {{rotation: 0, svgOrigin: "166 132", duration: .2}}, {a:.2f}); tl.to("#cejaR", {{rotation: 0, svgOrigin: "234 132", duration: .2}}, {a:.2f});'
            f' tl.to(".gt", {{opacity: 0, duration: .15}}, {a:.2f}); tl.to("#pjw", {{x: 0, scale: 1, duration: .35, ease: "power3.out"}}, {a:.2f});')
    a2 = a + .05
    if pose == 'cruzado':
        return base + (f'\n  tl.to("#brL", {{rotation: -62, svgOrigin: "104 272", duration: .35, ease: "back.out(2)"}}, {a2:.2f});'
                       f' tl.to("#brR", {{rotation: 62, svgOrigin: "296 272", duration: .35, ease: "back.out(2)"}}, {a2:.2f});'
                       f' tl.to("#cejaL", {{rotation: 14, svgOrigin: "166 132", duration: .2}}, {a2:.2f}); tl.to("#cejaR", {{rotation: -14, svgOrigin: "234 132", duration: .2}}, {a2:.2f});')
    if pose == 'mate':
        return base + (f'\n  tl.to("#repo", {{opacity: 1, duration: .2}}, {a2:.2f}); tl.to("#cuerpo", {{y: 70, duration: .35, ease: "back.out(2)"}}, {a2:.2f});'
                       f' tl.to("#mate", {{opacity: 1, duration: .15}}, {a2:.2f}); tl.to("#brR", {{rotation: -120, svgOrigin: "296 272", duration: .4, ease: "back.out(1.8)"}}, {a2:.2f});'
                       f' tl.to("#brR", {{rotation: -105, svgOrigin: "296 272", duration: .5, yoyo: true, repeat: 3, ease: "sine.inOut"}}, {a2 + .4:.2f});')
    if pose == 'ojotas':
        return base + (f'\n  tl.to("#cuerpo", {{rotation: 16, svgOrigin: "200 700", duration: .35, ease: "back.out(2)"}}, {a2:.2f});'
                       f' tl.to("#brR", {{rotation: 30, svgOrigin: "296 272", duration: .3}}, {a2:.2f}); tl.to("#ojota", {{opacity: 1, duration: .1}}, {a2 + .3:.2f});'
                       f' tl.fromTo("#ojota", {{x: 0, y: 0, rotation: 0}}, {{x: 260, y: -320, rotation: 540, duration: .9, ease: "power2.out", svgOrigin: "330 640", immediateRender: false}}, {a2 + .3:.2f});')
    if pose in ('rociador', 'mojado'):
        jump = pose == 'mojado'
        s = base + (f'\n  tl.to("#brL", {{rotation: 150, svgOrigin: "104 272", duration: .35, ease: "back.out(2)"}}, {a2:.2f});'
                    f' tl.to("#brR", {{rotation: -150, svgOrigin: "296 272", duration: .35, ease: "back.out(2)"}}, {a2:.2f});'
                    f' tl.to("#risa", {{opacity: 1, duration: .1}}, {a2:.2f}); tl.to("#serio", {{opacity: 0, duration: .1}}, {a2:.2f});'
                    f' tl.to(".gt", {{opacity: 1, duration: .1}}, {a2:.2f});'
                    f' tl.fromTo(".gt", {{y: 0}}, {{y: 460, duration: .7, ease: "power1.in", stagger: {{each: .05, repeat: 4}}, immediateRender: false}}, {a2:.2f});')
        if jump: s += f'\n  tl.to("#cuerpo", {{y: -60, duration: .25, ease: "power2.out", yoyo: true, repeat: 5}}, {a2:.2f});'
        return s
    if pose == 'abanico':
        return base + (f'\n  tl.to("#abanico", {{opacity: 1, duration: .15}}, {a2:.2f}); tl.to("#brR", {{rotation: -70, svgOrigin: "296 272", duration: .3}}, {a2:.2f});'
                       f' tl.fromTo("#abanico", {{rotation: -20}}, {{rotation: 20, duration: .18, yoyo: true, repeat: 9, ease: "sine.inOut", transformOrigin: "50% 100%", immediateRender: false}}, {a2:.2f});'
                       f' tl.to("#abanico", {{opacity: 0, duration: .15}}, {a2 + 1.9:.2f});'
                       f' tl.to("#cejaL", {{rotation: -10, svgOrigin: "166 132", duration: .2}}, {a2:.2f}); tl.to("#cejaR", {{rotation: 10, svgOrigin: "234 132", duration: .2}}, {a2:.2f});')
    if pose == 'pie':
        return base + (f'\n  tl.to("#pierR", {{rotation: -38, svgOrigin: "235 440", duration: .35, ease: "back.out(2)"}}, {a2:.2f});'
                       f' tl.to("#brL", {{rotation: 40, svgOrigin: "104 272", duration: .3}}, {a2:.2f}); tl.to("#brR", {{rotation: -40, svgOrigin: "296 272", duration: .3}}, {a2:.2f});'
                       f' tl.to("#pierR", {{rotation: 0, svgOrigin: "235 440", duration: .3, ease: "power2.inOut"}}, {a2 + 1.2:.2f});')
    if pose == 'chicos':
        return base + (f'\n  tl.to("#pjw", {{x: -120, scale: .82, duration: .4, ease: "power3.out"}}, {a2:.2f});'
                       f' tl.to("#risa", {{opacity: 1, duration: .1}}, {a2:.2f}); tl.to("#serio", {{opacity: 0, duration: .1}}, {a2:.2f});')
    return base
