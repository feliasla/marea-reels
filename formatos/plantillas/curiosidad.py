"""Curiosidad explicada "¿Por qué…?" (HyperFrames + SVG plano). Estilo de medición: curiosidad-2D.

Estructura (25–40 s, ver formatos/fichas/curiosidad-2d.json):
  1. gancho en el cuadro 0: la pregunta, en grande, arriba de una toma REAL de la pileta de Marea;
  2. historia corta con un dato real, contada como relato ("Hace 700 años…"), en escenas dibujadas en vector plano;
  3. remate con la respuesta clara (tarjeta "LA RESPUESTA" arriba de la toma real);
  4. CTA para compartir (no para vender): "Mandáselo a alguien que no lo sabía" + "¿Vos ya lo sabías? Te leo en comentarios".

Lo dibujado nunca es una pileta: el producto aparece SOLO en tomas reales (escena "real" y la pregunta del principio).
Cámara: cada 1–2 s la cámara se mueve a otro encuadre de la escena (zoom / paneo); entre escenas, transición
(barrido, círculo o zoom). Subtítulos palabra por palabra: blanco bold, la palabra activa con caja amarilla.

spec.json (además de lo de siempre):
  "pregunta": "¿Por qué las piletas inflables tienen anillos separados?"   (se ve en el cuadro 0; si falta, "gancho")
  "escenas":  una por oración del voice_text, en orden, SIN contar el CTA. Cada una es el nombre de una escena de ESCENAS
              o {"e": "<escena>", "rotulo": "AÑO 1298", "texto": "…" (escena "dato")}.
  "remate":   texto corto de la tarjeta "LA RESPUESTA" (aparece en la última escena "real").
  "cta": "compartir"   (la voz cierra con "Mandáselo a alguien que no lo sabía.")
"""
import re, random
import base as B

W, H = 1080, 1920
INK, CREMA, AZUL, CELESTE, AGUA = '#1B2440', '#FFF3DC', '#1F48C9', '#7FD3F7', '#3BA7E8'
NAR, AMA, ROJO, VERDE, ARENA, MADERA, PIEL = '#FF7A30', '#FFD23F', '#E8505B', '#2BB673', '#F2C66D', '#A0623A', '#E9B48A'
SUB_Y = 1478          # centro de los subtítulos: la caja termina arriba del 15% inferior (1632)
FOCO_Y = 700          # a dónde lleva la cámara el punto de interés (arriba de los subtítulos)


# ------------------------------------------------------------------ piezas reutilizables

def termo(p, x, y, alto=360, nivel=.3, color=ROJO, etiqueta=None):
    """Termómetro plano. El mercurio es #<p>m (se anima con scaleY desde la base)."""
    r = 34; base = y + alto
    lab = f'<text x="{x}" y="{base + r + 74}" text-anchor="middle" class="lb">{etiqueta}</text>' if etiqueta else ''
    return (f'<g><rect x="{x - 26}" y="{y}" width="52" height="{alto}" rx="26" fill="#fff" stroke="{INK}" stroke-width="8"/>'
            f'<rect id="{p}m" x="{x - 12}" y="{base - (alto - 14) * nivel:.0f}" width="24" height="{(alto - 14) * nivel:.0f}" rx="12" fill="{color}" '
            f'data-base="{base}" data-alto="{alto - 14}"/>'
            f'<circle cx="{x}" cy="{base}" r="{r + 8}" fill="{INK}"/><circle cx="{x}" cy="{base}" r="{r}" fill="{color}"/>'
            + ''.join(f'<path d="M{x + 30} {y + 40 + k * (alto - 80) / 5:.0f} h18" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>' for k in range(6))
            + f'{lab}</g>')


def sol(p, x, y, r=90, rayos=True, color=AMA):
    ry = ''.join(f'<rect x="{x - 9}" y="{y - r - 58}" width="18" height="40" rx="9" fill="{color}" transform="rotate({k * 30} {x} {y})"/>' for k in range(12)) if rayos else ''
    return f'<g id="{p}sol"><g id="{p}rayos">{ry}</g><circle cx="{x}" cy="{y}" r="{r + 18}" fill="{color}" opacity=".35"/><circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/></g>'


def nube(x, y, s=1, c='#fff'):
    return (f'<g transform="translate({x} {y}) scale({s})" fill="{c}"><ellipse cx="0" cy="0" rx="90" ry="46"/><ellipse cx="70" cy="-26" rx="70" ry="56"/>'
            f'<ellipse cx="140" cy="4" rx="80" ry="42"/><rect x="-60" y="0" width="260" height="44" rx="22"/></g>')


def olas(p, y, c1, c2, alto=1000):
    """Mar en capas; #<p>ola1/#<p>ola2 se balancean."""
    def ola(yy, c, i):
        d = f'M-200 {yy} ' + ' '.join(f'q 60 -34 120 0 t 120 0' for _ in range(13)) + f' V {yy + alto} H -200 Z'
        return f'<path id="{p}ola{i}" d="{d}" fill="{c}"/>'
    return ola(y, c1, 1) + ola(y + 46, c2, 2)


def gota(x, y, s=1, c=AGUA, extra=''):
    return f'<path d="M{x} {y - 60 * s} C {x + 44 * s} {y - 6 * s}, {x + 40 * s} {y + 40 * s}, {x} {y + 40 * s} C {x - 40 * s} {y + 40 * s}, {x - 44 * s} {y - 6 * s}, {x} {y - 60 * s} Z" fill="{c}" {extra}/>'


def tick(x, y, s=1, c=VERDE, id_=''):
    return (f'<g id="{id_}" transform="translate({x} {y}) scale({s})"><circle r="56" fill="{c}"/>'
            f'<path d="M-26 2 L-6 22 L28 -18" stroke="#fff" stroke-width="14" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')


def cruz(x, y, s=1, id_=''):
    return (f'<g id="{id_}" transform="translate({x} {y}) scale({s})"><circle r="56" fill="{ROJO}"/>'
            f'<path d="M-22 -22 L22 22 M22 -22 L-22 22" stroke="#fff" stroke-width="14" stroke-linecap="round"/></g>')


def cartel(x, y, texto, bg=INK, fg="#fff", size=52, pad=26, id_=''):
    w = int(len(texto) * size * .74 + pad * 2)
    return (f'<g id="{id_}"><rect x="{x - w / 2:.0f}" y="{y - size}" width="{w}" height="{size * 1.7:.0f}" rx="{size * .45:.0f}" fill="{bg}"/>'
            f'<text x="{x}" y="{y + size * .38:.0f}" text-anchor="middle" font-family="MareaBlack" font-size="{size}" fill="{fg}">{B.esc(texto)}</text></g>')


def persona(x, y, s=1, piel=PIEL, ropa=AZUL, pelo=INK, peluca=False, kilt=False, brazo=-20, id_=''):
    """Figura plana simple (de frente, 3/4). brazo: ángulo del brazo derecho."""
    cab = (f'<circle cx="0" cy="-330" r="72" fill="{piel}"/>'
           + (f'<g fill="#F4F1EA"><circle cx="-70" cy="-340" r="36"/><circle cx="70" cy="-340" r="36"/><circle cx="-62" cy="-290" r="30"/>'
              f'<circle cx="62" cy="-290" r="30"/><path d="M-74 -360 C -70 -430, 70 -430, 74 -360 C 40 -392, -40 -392, -74 -360 Z"/></g>' if peluca else
              f'<path d="M-74 -330 C -80 -420, 80 -420, 74 -330 C 50 -380, -50 -380, -74 -330 Z" fill="{pelo}"/>')
           + f'<circle cx="-24" cy="-330" r="8" fill="{INK}"/><circle cx="24" cy="-330" r="8" fill="{INK}"/>'
           f'<path d="M-20 -296 C -8 -286, 8 -286, 20 -296" stroke="{INK}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    cuerpo = (f'<rect x="-70" y="-260" width="140" height="190" rx="46" fill="{ropa}"/>'
              + (f'<path d="M-70 -90 L70 -90 L90 10 L-90 10 Z" fill="#F7F3E8"/><rect x="-50" y="0" width="34" height="140" rx="17" fill="{piel}"/><rect x="16" y="0" width="34" height="140" rx="17" fill="{piel}"/>' if kilt else
                 f'<rect x="-60" y="-80" width="52" height="220" rx="24" fill="{INK}"/><rect x="8" y="-80" width="52" height="220" rx="24" fill="{INK}"/>'))
    brL = f'<rect x="-104" y="-248" width="40" height="160" rx="20" fill="{ropa}" transform="rotate(12 -84 -240)"/>'
    brR = f'<g id="{id_}br" transform="rotate({brazo} 84 -240)"><rect x="64" y="-248" width="40" height="160" rx="20" fill="{ropa}"/><circle cx="84" cy="-86" r="22" fill="{piel}"/></g>'
    return f'<g id="{id_}" transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="146" rx="110" ry="18" fill="rgba(0,0,0,.18)"/>{cuerpo}{brL}{brR}{cab}</g>'


def defs():
    return ('<defs><linearGradient id="gcielo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7CCBFF"/><stop offset="1" stop-color="#D7F1FF"/></linearGradient>'
            '<linearGradient id="gtarde" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF9A6B"/><stop offset=".6" stop-color="#FFD39B"/><stop offset="1" stop-color="#FFE9C4"/></linearGradient>'
            '<linearGradient id="gdesierto" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFB25B"/><stop offset="1" stop-color="#FFE2A8"/></linearGradient>'
            '<linearGradient id="ghondo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#BFE9FF"/><stop offset=".35" stop-color="#3BA7E8"/><stop offset="1" stop-color="#0B2C7A"/></linearGradient>'
            '<linearGradient id="grojo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E8505B"/><stop offset="1" stop-color="#E8505B" stop-opacity="0"/></linearGradient>'
            '</defs>')


# ------------------------------------------------------------------ escenas
# Cada escena: f(p, v) -> dict(bg=css, svg=marcado (viewBox 1080x1920), focos=[(cx, cy, zoom)…], js=f(a, b) -> [líneas GSAP])
# Todo lo importante va entre y=180 y y=1380 (abajo van los subtítulos).

def merc(n, base, alto):
    """Nivel del mercurio (0–1) como atributos del rect (y, height) del termómetro con esa base y alto."""
    h = (alto - 14) * n
    return '{y: %.0f, height: %.0f}' % (base - h, h)


def _rep(a, b, d): return max(1, int((b - a) / d))


def e_barco_chino(p, v):
    vela = lambda x, y, w, h, c: (f'<path d="M{x} {y} C {x + w * .35} {y - 26}, {x + w * .7} {y - 26}, {x + w} {y} L {x + w * .9} {y + h} L {x + w * .05} {y + h} Z" fill="{c}"/>'
                                  + ''.join(f'<path d="M{x + w * .02} {y + h * k / 6:.0f} H {x + w * .95}" stroke="#7A2E1A" stroke-width="6"/>' for k in range(1, 6)))
    barco = (f'<g id="{p}b"><path d="M150 900 C 260 1010, 820 1010, 930 880 L 900 860 L 180 870 Z" fill="{MADERA}"/>'
             f'<path d="M180 870 L900 860 L 930 880 C 830 970, 260 975, 165 895 Z" fill="#7A4524"/>'
             f'<path d="M120 860 L 230 880 L 220 840 Z M 960 840 L 880 870 L 900 830 Z" fill="{MADERA}"/>'
             f'<rect x="318" y="420" width="14" height="450" fill="#5A3418"/><rect x="560" y="330" width="16" height="540" fill="#5A3418"/><rect x="760" y="470" width="12" height="400" fill="#5A3418"/>'
             + vela(230, 470, 200, 330, '#D9482B') + vela(450, 380, 240, 420, '#E95C35') + vela(690, 520, 160, 280, '#D9482B')
             + '<circle cx="250" cy="905" r="16" fill="#FFF3DC"/><circle cx="250" cy="905" r="7" fill="#1B2440"/></g>')
    svg = (f'<rect width="1080" height="1920" fill="url(#gtarde)"/>{sol(p, 820, 300, 110, False, "#FFF1C1")}{nube(90, 250, .9, "#FFE0C2")}{nube(640, 520, .7, "#FFE0C2")}'
           f'{barco}{olas(p, 930, "#2A6FB8", "#1F4F9C")}')
    def js(a, b):
        n = _rep(a, b, 1.3)
        return [f'tl.fromTo("#{p}b", {{rotation: -2.5, y: 0}}, {{rotation: 2.5, y: 10, duration: 1.3, yoyo: true, repeat: {n}, ease: "sine.inOut", svgOrigin: "540 900"}}, {a:.2f});',
                f'tl.fromTo("#{p}ola1", {{x: 0}}, {{x: 60, duration: 1.1, yoyo: true, repeat: {n}, ease: "sine.inOut"}}, {a:.2f});',
                f'tl.fromTo("#{p}ola2", {{x: 0}}, {{x: -60, duration: 1.3, yoyo: true, repeat: {n}, ease: "sine.inOut"}}, {a:.2f});']
    return dict(bg='#FFD39B', svg=svg, focos=[(540, 760, 1.0), (500, 640, 1.35), (330, 900, 1.6), (700, 780, 1.25)], js=js)


def e_barco_corte(p, v):
    inunda = v == 'inunda'
    xs = [230, 370, 510, 650, 790]
    comp = ''.join(f'<rect x="{x}" y="740" width="130" height="250" fill="{"#C98A5A" if i % 2 else "#D49A6A"}"/>' for i, x in enumerate(xs))
    mamp = ''.join(f'<rect x="{x - 8}" y="730" width="16" height="270" fill="#5A3418"/>' for x in xs[1:])
    agua = (f'<rect id="{p}w" x="370" y="1015" width="130" height="0" fill="{AGUA}" opacity=".95"/>'
            f'<path id="{p}grieta" d="M420 1000 l 14 -26 l -10 -14 l 18 -24" stroke="{INK}" stroke-width="7" fill="none" opacity="0"/>') if inunda else ''
    nums = ''.join(f'<text x="{x + 65}" y="900" text-anchor="middle" font-family="Anton" font-size="70" fill="rgba(27,36,64,.35)">{i + 1}</text>' for i, x in enumerate(xs))
    casco = (f'<g id="{p}c"><path d="M150 730 L 930 730 C 900 960, 780 1040, 540 1040 C 300 1040, 180 960, 150 730 Z" fill="{MADERA}"/>'
             f'<clipPath id="{p}clip"><path d="M180 740 L 900 740 C 872 945, 770 1015, 540 1015 C 310 1015, 208 945, 180 740 Z"/></clipPath>'
             f'<g clip-path="url(#{p}clip)">{comp}{agua}{mamp}{nums}</g>{"" if not inunda else ""}'
             f'<rect x="130" y="700" width="820" height="40" rx="12" fill="#7A4524"/><rect x="530" y="300" width="20" height="400" fill="#5A3418"/>'
             f'<path d="M560 330 L 760 380 L 740 640 L 560 660 Z" fill="#E95C35"/></g>')
    linea = f'<rect x="0" y="960" width="1080" height="960" fill="#2A6FB8" opacity=".55"/><path d="M0 960 H1080" stroke="#fff" stroke-width="6" stroke-dasharray="24 18" opacity=".8"/>'
    extra = (tick(900, 420, 1.1, id_=f'{p}ok') + cartel(540, 1250, 'SIGUE A FLOTE', VERDE, id_=f'{p}lab')) if inunda else cartel(540, 1250, 'COMPARTIMENTOS SEPARADOS', INK, id_=f'{p}lab')
    svg = f'<rect width="1080" height="1920" fill="#CFEFFF"/>{nube(120, 260, .8)}{nube(700, 330, .6)}{casco}{linea}'
    def js(a, b):
        L = [f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + .5:.2f});']
        if inunda:
            L += [f'tl.to("#{p}grieta", {{opacity: 1, duration: .1}}, {a + .2:.2f});',
                  f'tl.to("#{p}w", {{attr: {{y: 760, height: 255}}, duration: 1.4, ease: "power1.inOut"}}, {a + .3:.2f});',
                  f'tl.to("#{p}c", {{rotation: 3, y: 26, duration: 1.2, ease: "sine.inOut", svgOrigin: "540 900"}}, {a + .4:.2f});',
                  f'tl.fromTo("#{p}ok", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1.1, duration: .4, ease: "back.out(2.6)"}}, {a + 1.6:.2f});']
        else:
            L += [f'tl.fromTo("#{p}c", {{y: 0}}, {{y: 10, duration: 1.2, yoyo: true, repeat: {_rep(a, b, 1.2)}, ease: "sine.inOut"}}, {a:.2f});']
        return L
    return dict(bg='#CFEFFF', svg=svg, ui=extra, focos=[(540, 820, 1.0), (435, 860, 1.6), (540, 900, 1.25), (700, 860, 1.4)], js=js)


def e_anillos(p, v):
    pinch = v == 'pinchado'
    cols = [('#FF7A30', '#FFA36B'), ('#1F48C9', '#4B73E6'), ('#FF7A30', '#FFA36B')]
    tubos = ''
    for i, (c, hi) in enumerate(cols):
        y = 560 + i * 190
        tubos += (f'<g id="{p}t{i}"><rect x="170" y="{y}" width="740" height="170" rx="85" fill="{c}"/>'
                  f'<rect x="230" y="{y + 26}" width="560" height="30" rx="15" fill="{hi}" opacity=".9"/>'
                  f'<g><rect x="132" y="{y + 60}" width="56" height="50" rx="12" fill="#fff" stroke="{INK}" stroke-width="7"/><circle cx="160" cy="{y + 85}" r="9" fill="{INK}"/></g>'
                  f'<circle cx="905" cy="{y + 85}" r="44" fill="#fff"/><text x="905" y="{y + 108}" text-anchor="middle" font-family="Anton" font-size="62" fill="{INK}">{i + 1}</text></g>')
    hiss = (f'<g id="{p}hiss" opacity="0" stroke="{INK}" stroke-width="8" stroke-linecap="round" fill="none">'
            f'<path d="M560 520 q 20 -30 0 -60"/><path d="M610 530 q 30 -30 10 -70"/><path d="M510 530 q -30 -30 -10 -70"/></g>'
            f'<g id="{p}pin" opacity="0"><path d="M548 460 L 572 600" stroke="{INK}" stroke-width="10" stroke-linecap="round"/><circle cx="546" cy="450" r="22" fill="{ROJO}"/></g>') if pinch else ''
    oks = (tick(990, 835, .7, id_=f'{p}ok1') + tick(990, 1025, .7, id_=f'{p}ok2') + cartel(540, 1250, 'LOS OTROS AGUANTAN', VERDE, size=44, id_=f'{p}lab')) if pinch else \
        cartel(540, 1250, 'CADA ANILLO, APARTE', INK, size=44, id_=f'{p}lab')
    svg = (f'<rect width="1080" height="1920" fill="{CREMA}"/><circle cx="540" cy="820" r="470" fill="#FFE6B8"/>'
           f'{tubos}{hiss}')
    ui = f'<text x="540" y="330" text-anchor="middle" font-family="MareaBlack" font-size="58" fill="{INK}">ASÍ, POR DENTRO</text>{oks}'
    def js(a, b):
        L = [f'tl.fromTo("#{p}t{i}", {{x: {-900 if i % 2 else 900}}}, {{x: 0, duration: .5, ease: "back.out(1.4)"}}, {a + .1 + i * .15:.2f});' for i in range(3)] if not pinch else []
        L.append(f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + .7:.2f});')
        if pinch:
            L += [f'tl.to("#{p}pin", {{opacity: 1, duration: .1}}, {a + .15:.2f});',
                  f'tl.fromTo("#{p}pin", {{y: -120}}, {{y: 0, duration: .25, ease: "power3.in", immediateRender: false}}, {a + .15:.2f});',
                  f'tl.to("#{p}hiss", {{opacity: 1, duration: .1}}, {a + .45:.2f});',
                  f'tl.fromTo("#{p}hiss", {{y: 0}}, {{y: -30, duration: .3, yoyo: true, repeat: 5}}, {a + .45:.2f});',
                  f'tl.to("#{p}t0", {{scaleY: .42, duration: 1.2, ease: "power2.inOut", svgOrigin: "540 730"}}, {a + .5:.2f});',
                  f'tl.to("#{p}hiss, #{p}pin", {{opacity: 0, duration: .2}}, {a + 2.2:.2f});',
                  f'tl.fromTo("#{p}ok1, #{p}ok2", {{scale: 0}}, {{scale: 1, duration: .35, ease: "back.out(2.6)", stagger: .12}}, {a + 1.3:.2f});']
        return L
    return dict(bg=CREMA, svg=svg, ui=ui, focos=[(540, 800, 1.0), (540, 700, 1.22), (380, 800, 1.3), (540, 880, 1.12)], js=js)


def e_cientifico(p, v):
    estante = ''.join(f'<rect x="{80 + k * 46}" y="{430 - (k % 3) * 18}" width="38" height="{150 + (k % 3) * 18}" rx="6" fill="{c}"/>'
                      for k, c in enumerate(['#8E44AD', AZUL, NAR, VERDE, ROJO, '#16A085', AMA]))
    svg = (f'<rect width="1080" height="1920" fill="#F6E6C8"/><rect x="0" y="1080" width="1080" height="840" fill="#C89B6D"/>'
           f'<rect x="640" y="300" width="330" height="420" rx="18" fill="#9FD8FF" stroke="{MADERA}" stroke-width="22"/><path d="M805 300 V720 M640 510 H970" stroke="{MADERA}" stroke-width="16"/>'
           f'<rect x="60" y="580" width="380" height="22" fill="{MADERA}"/>{estante}'
           f'{persona(400, 1060, 1.25, piel="#F2C9A8", ropa="#24346E", peluca=True, brazo=-70, id_=f"{p}pj")}'
           f'<rect x="120" y="1040" width="860" height="40" rx="10" fill="{MADERA}"/><rect x="160" y="1080" width="30" height="300" fill="#7A4524"/><rect x="910" y="1080" width="30" height="300" fill="#7A4524"/>'
           f'<g id="{p}vela"><rect x="760" y="920" width="44" height="120" rx="8" fill="#FFF8E7"/><path id="{p}llama" d="M782 860 C 806 890, 800 916, 782 920 C 764 916, 758 890, 782 860 Z" fill="{NAR}"/></g>'
           f'<path d="M600 1040 L 620 930 L 680 930 L 700 1040 Z" fill="#BFE9FF" stroke="{INK}" stroke-width="7"/><rect x="616" y="900" width="68" height="34" rx="6" fill="none" stroke="{INK}" stroke-width="7"/>'
           f'<path d="M604 1010 L 696 1010 L 700 1040 L 600 1040 Z" fill="{AGUA}"/>'
           f'<path d="M230 1030 l 120 -14 l 10 24 l -126 6 z" fill="#fff" stroke="{INK}" stroke-width="5"/>')
    def js(a, b):
        n = _rep(a, b, .25)
        return [f'tl.fromTo("#{p}llama", {{scaleY: .85, scaleX: 1.05}}, {{scaleY: 1.12, scaleX: .92, duration: .25, yoyo: true, repeat: {n}, ease: "sine.inOut", svgOrigin: "782 920"}}, {a:.2f});',
                f'tl.fromTo("#{p}pjbr", {{rotation: -70}}, {{rotation: -110, duration: .6, yoyo: true, repeat: {_rep(a, b, .6)}, ease: "sine.inOut", svgOrigin: "505 760"}}, {a:.2f});']
    return dict(bg='#F6E6C8', svg=svg, focos=[(540, 780, 1.0), (420, 680, 1.4), (700, 960, 1.6), (560, 820, 1.2)], js=js)


def e_experimento(p, v):
    def puesto(x, etiqueta, c):
        return (f'<g><path d="M{x - 110} 980 L {x - 70} 760 L {x + 70} 760 L {x + 110} 980 Z" fill="#E9F7FF" stroke="{INK}" stroke-width="8"/>'
                f'<path d="M{x - 104} 950 L {x + 104} 950 L {x + 110} 980 L {x - 110} 980 Z" fill="{c}"/>'
                f'<path d="M{x - 98} 900 L {x + 98} 900 L {x + 104} 950 L {x - 104} 950 Z" fill="{c}" opacity=".7"/>'
                f'<rect x="{x - 90}" y="990" width="180" height="30" rx="8" fill="#555"/><rect x="{x - 14}" y="1020" width="28" height="90" fill="#555"/>'
                f'<path id="{p}f{x}" d="M{x} 1000 C {x + 40} 1050, {x + 30} 1100, {x} 1110 C {x - 30} 1100, {x - 40} 1050, {x} 1000 Z" fill="{NAR}" transform="rotate(180 {x} 1055)"/>'
                f'<text x="{x}" y="700" text-anchor="middle" font-family="MareaBlack" font-size="52" fill="{INK}">{etiqueta}</text></g>')
    svg = (f'<rect width="1080" height="1920" fill="#E8F1F6"/><rect x="0" y="1110" width="1080" height="810" fill="#B7C7D3"/><rect x="60" y="1100" width="960" height="30" rx="10" fill="{MADERA}"/>'
           f'{puesto(300, "ARENA", ARENA)}{puesto(780, "AGUA", AGUA)}'
           f'{termo(p + "A", 450, 560, 400, .12, ROJO)}{termo(p + "B", 930, 560, 400, .12, ROJO)}'
           )
    ui = cartel(540, 1270, "EL MISMO FUEGO", INK, id_=f"{p}lab")
    def js(a, b):
        n = _rep(a, b, .22)
        return [f'tl.fromTo("#{p}f300, #{p}f780", {{scaleY: .9}}, {{scaleY: 1.15, duration: .22, yoyo: true, repeat: {n}, ease: "sine.inOut", transformOrigin: "50% 0%"}}, {a:.2f});',
                f'tl.to("#{p}Am", {{attr: {merc(.92, 960, 400)}, duration: {max(1.0, b - a - .4):.2f}, ease: "power2.out"}}, {a + .2:.2f});',
                f'tl.to("#{p}Bm", {{attr: {merc(.3, 960, 400)}, duration: {max(1.0, b - a - .4):.2f}, ease: "power1.in"}}, {a + .2:.2f});',
                f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + .3:.2f});']
    return dict(bg='#E8F1F6', svg=svg, ui=ui, focos=[(540, 860, 1.0), (360, 820, 1.45), (840, 820, 1.45), (540, 900, 1.15)], js=js)


def e_playa(p, v):
    ondas = ''.join(f'<path id="{p}o{k}" d="M{120 + k * 120} 1000 q 20 -30 0 -60 q -20 -30 0 -60" stroke="#FF9F43" stroke-width="10" fill="none" stroke-linecap="round" opacity=".8"/>' for k in range(3))
    svg = (f'<rect width="1080" height="1920" fill="url(#gcielo)"/>{sol(p, 860, 300, 100)}{nube(120, 300, .8)}'
           f'<path d="M0 1060 C 300 1000, 520 1020, 620 1060 L 620 1920 L 0 1920 Z" fill="{ARENA}"/>'
           f'<path d="M560 1060 C 760 1030, 900 1040, 1080 1020 L 1080 1920 L 560 1920 Z" fill="#2A8FD6"/>'
           f'<path d="M560 1060 C 600 1110, 640 1140, 700 1160" stroke="#fff" stroke-width="14" fill="none" opacity=".8"/>{ondas}'
           f'{termo(p + "A", 230, 600, 320, .2, ROJO, "QUEMA")}{termo(p + "B", 850, 600, 320, .2, AGUA, "FRESCO")}')
    def js(a, b):
        return [f'tl.fromTo("#{p}rayos", {{rotation: 0}}, {{rotation: 60, duration: {b - a:.2f}, ease: "none", svgOrigin: "860 300"}}, {a:.2f});',
                f'tl.fromTo("[id^={p}o]", {{y: 0, opacity: .9}}, {{y: -50, opacity: 0, duration: .9, stagger: .2, repeat: {_rep(a, b, 1.0)}, ease: "sine.out"}}, {a:.2f});',
                f'tl.to("#{p}Am", {{attr: {merc(.95, 920, 320)}, duration: 1.2, ease: "power2.out"}}, {a + .3:.2f});',
                f'tl.to("#{p}Bm", {{attr: {merc(.32, 920, 320)}, duration: 1.2, ease: "power2.out"}}, {a + .3:.2f});']
    return dict(bg='#9AD7FF', svg=svg, focos=[(540, 820, 1.0), (260, 860, 1.4), (820, 860, 1.4), (860, 420, 1.3)], js=js)


def e_cantidad(p, v):
    balde = (f'<g><path d="M150 860 L 190 1110 L 390 1110 L 430 860 Z" fill="{AZUL}"/><path d="M164 900 L 416 900 L 410 940 L 170 940 Z" fill="{AGUA}"/>'
             f'<path d="M150 860 C 170 740, 410 740, 430 860" stroke="{INK}" stroke-width="10" fill="none"/></g>')
    tanque = (f'<g><rect x="560" y="640" width="400" height="470" rx="30" fill="#9AA9B8"/><rect x="580" y="700" width="360" height="390" rx="20" fill="{AGUA}"/>'
              f'<path d="M560 760 H960 M560 900 H960 M560 1040 H960" stroke="#7D8C9B" stroke-width="10"/></g>')
    svg = (f'<rect width="1080" height="1920" fill="url(#gcielo)"/>{sol(p, 540, 300, 90)}<rect x="0" y="1110" width="1080" height="810" fill="#6CC46B"/>'
           f'{balde}{tanque}{termo(p + "A", 290, 560, 220, .2, ROJO)}{termo(p + "B", 760, 420, 220, .2, ROJO)}'
           f'<text x="290" y="1200" text-anchor="middle" class="lb">POCA AGUA</text><text x="760" y="1200" text-anchor="middle" class="lb">MUCHA AGUA</text>')
    def js(a, b):
        d = max(1.2, b - a - .5)
        return [f'tl.fromTo("#{p}rayos", {{rotation: 0}}, {{rotation: 45, duration: {b - a:.2f}, ease: "none", svgOrigin: "540 300"}}, {a:.2f});',
                f'tl.to("#{p}Am", {{attr: {merc(.9, 780, 220)}, duration: {d:.2f}, ease: "power2.out"}}, {a + .2:.2f});',
                f'tl.to("#{p}Bm", {{attr: {merc(.34, 640, 220)}, duration: {d:.2f}, ease: "power1.in"}}, {a + .2:.2f});']
    return dict(bg='#9AD7FF', svg=svg, focos=[(540, 820, 1.0), (290, 900, 1.45), (760, 860, 1.35), (540, 500, 1.2)], js=js)


def e_egipto(p, v):
    pint = v == 'pintura'
    piel, kilt = ('#B5651D', '#F7F3E8') if not pint else ('#9C4A1A', '#EADBB8')
    fondo = (f'<rect width="1080" height="1920" fill="url(#gdesierto)"/>{sol(p, 840, 330, 90, False, "#FFF1C1")}'
             f'<path d="M520 1000 L 700 640 L 880 1000 Z" fill="#E8B04A"/><path d="M700 640 L 880 1000 L 760 1000 Z" fill="#C98F2E"/>'
             f'<path d="M800 1000 L 920 780 L 1040 1000 Z" fill="#E8B04A"/>'
             f'<rect x="0" y="1000" width="1080" height="920" fill="#F1C97A"/>') if not pint else \
        (f'<rect width="1080" height="1920" fill="#E7C98F"/><rect x="40" y="260" width="1000" height="1080" fill="#EED7A6" stroke="#8A5A2B" stroke-width="16"/>'
         + ''.join(f'<g transform="translate({90 + k * 120} 300)" fill="#8A5A2B"><circle cx="0" cy="10" r="12"/><rect x="24" y="0" width="16" height="30"/><path d="M60 30 l 16 -30 l 16 30 z"/></g>' for k in range(8))
         + f'<rect x="40" y="1000" width="1000" height="16" fill="#8A5A2B"/>')
    trineo = (f'<g id="{p}tr"><rect x="380" y="760" width="360" height="230" rx="8" fill="#B9A58A"/><path d="M380 800 H740 M520 760 V990 M640 760 V990" stroke="#9C8A70" stroke-width="8"/>'
              f'<path d="M340 1000 H 790 C 820 1000, 830 1030, 800 1036 H 330 Z" fill="{MADERA}"/></g>')
    cuerda = f'<path d="M340 1010 C 260 1000, 200 990, 120 960" stroke="#7A5A2B" stroke-width="8" fill="none"/>'
    tirando = persona(170, 1000, .62, piel=piel, ropa=piel, kilt=True, brazo=60, id_=f'{p}a') + persona(270, 1006, .62, piel=piel, ropa=piel, kilt=True, brazo=60, id_=f'{p}b2')
    vierte = persona(880, 1006, .62, piel=piel, ropa=piel, kilt=True, brazo=-120, id_=f'{p}v')
    jarra = f'<g id="{p}jar"><path d="M780 760 C 760 720, 820 700, 830 740 L 820 790 C 800 800, 786 790, 780 760 Z" fill="#B5582A"/></g>'
    chorro = f'<path id="{p}ch" d="M786 770 C 760 820, 740 900, 736 1000" stroke="{AGUA}" stroke-width="14" fill="none" stroke-linecap="round" stroke-dasharray="20 16"/>'
    charco = f'<ellipse cx="720" cy="1030" rx="80" ry="12" fill="{AGUA}" opacity=".7"/>'
    lab = cartel(540, 1250, 'PINTURA DE LA ÉPOCA', '#8A5A2B', id_=f'{p}lab') if pint else ''
    svg = f'{fondo}{cuerda}{tirando}{trineo}{charco}{vierte}{jarra}{chorro}'
    def js(a, b):
        L = [f'tl.fromTo("#{p}ch", {{strokeDashoffset: 0}}, {{strokeDashoffset: -144, duration: {b - a:.2f}, ease: "none"}}, {a:.2f});',
             f'tl.fromTo("#{p}tr", {{x: 0}}, {{x: -40, duration: {b - a:.2f}, ease: "none"}}, {a:.2f});',
             f'tl.fromTo("#{p}a, #{p}b2", {{rotation: -4}}, {{rotation: 4, duration: .5, yoyo: true, repeat: {_rep(a, b, .5)}, ease: "sine.inOut", transformOrigin: "50% 100%"}}, {a:.2f});']
        if pint: L.append(f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + .4:.2f});')
        return L
    return dict(bg='#F1C97A', svg=svg, ui=lab, focos=[(540, 860, 1.0), (760, 860, 1.6), (250, 880, 1.5), (560, 840, 1.25)], js=js)


def e_laboratorio(p, v):
    svg = (f'<rect width="1080" height="1920" fill="#EAF2F8"/><rect x="0" y="1080" width="1080" height="840" fill="#C3D1DC"/><rect x="40" y="1060" width="1000" height="34" rx="10" fill="#FFFFFF"/>'
           f'<rect x="120" y="960" width="840" height="100" rx="14" fill="{ARENA}"/><rect id="{p}moj" x="560" y="960" width="400" height="100" rx="14" fill="#C9A04F" opacity="0"/>'
           f'<g id="{p}tr"><rect x="380" y="860" width="140" height="100" rx="10" fill="#8E9AA6"/><path d="M360 960 H540" stroke="{MADERA}" stroke-width="16" stroke-linecap="round"/></g>'
           f'<path d="M380 900 H 250" stroke="{INK}" stroke-width="6"/>'
           f'<g><circle cx="200" cy="760" r="120" fill="#fff" stroke="{INK}" stroke-width="10"/>'
           + ''.join(f'<path d="M200 760 m {90 * __import__("math").cos(__import__("math").radians(200 + k * 28)):.0f} {90 * __import__("math").sin(__import__("math").radians(200 + k * 28)):.0f} l {14 * __import__("math").cos(__import__("math").radians(200 + k * 28)):.0f} {14 * __import__("math").sin(__import__("math").radians(200 + k * 28)):.0f}" stroke="{INK}" stroke-width="6"/>' for k in range(6))
           + f'<path id="{p}ag" d="M200 760 L 200 670" stroke="{ROJO}" stroke-width="12" stroke-linecap="round"/><circle cx="200" cy="760" r="14" fill="{INK}"/>'
           f'<text x="200" y="930" text-anchor="middle" class="lb">FUERZA</text></g>'
           f'<g id="{p}got">{gota(760, 600, .8)}{gota(860, 540, .6)}{gota(680, 520, .5)}</g>'
           )
    ui = cartel(540, 1270, "ARENA MOJADA: LA MITAD DE FUERZA", INK, size=40, id_=f"{p}lab")
    def js(a, b):
        return [f'gsap.set("#{p}ag", {{rotation: 60, svgOrigin: "200 760"}});',
                f'tl.fromTo("#{p}got", {{y: -200, opacity: 0}}, {{y: 280, opacity: 1, duration: .7, ease: "power2.in"}}, {a + .2:.2f});',
                f'tl.to("#{p}moj", {{opacity: 1, duration: .3}}, {a + .8:.2f});',
                f'tl.to("#{p}got", {{opacity: 0, duration: .1}}, {a + .9:.2f});',
                f'tl.to("#{p}ag", {{rotation: -30, svgOrigin: "200 760", duration: .6, ease: "back.out(2)"}}, {a + 1.0:.2f});',
                f'tl.to("#{p}tr", {{x: 260, duration: 1.2, ease: "power2.inOut"}}, {a + 1.1:.2f});',
                f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + 1.2:.2f});']
    return dict(bg='#EAF2F8', svg=svg, ui=ui, focos=[(540, 860, 1.0), (220, 800, 1.5), (700, 920, 1.4), (540, 980, 1.15)], js=js)


def e_friccion(p, v):
    seco = v == 'seco'
    capa = '' if seco else (f'<rect x="0" y="880" width="1080" height="70" fill="{CELESTE}"/>'
                            + ''.join(f'<path id="{p}fl{k}" d="M{k * 220 - 100} 915 q 40 -18 80 0 t 80 0" stroke="#fff" stroke-width="8" fill="none" stroke-linecap="round"/>' for k in range(6)))
    choque = (f'<path d="M0 880 ' + ' '.join(f'l 30 {-26 if k % 2 else 26}' for k in range(36)) + ' V 1300 H 0 Z" fill="#4B73E6"/>'
              + ''.join(f'<path id="{p}ch{k}" d="M{200 + k * 260} 860 l 20 -40 l 10 30 l 26 -40" stroke="{AMA}" stroke-width="10" fill="none" stroke-linecap="round" opacity="0"/>' for k in range(3))) if seco else ''
    piel = f'<g id="{p}piel"><rect x="-200" y="560" width="1480" height="{320 if not seco else 330}" fill="#F2B892"/><circle cx="300" cy="700" r="8" fill="#D9956A"/><circle cx="700" cy="660" r="8" fill="#D9956A"/><circle cx="520" cy="780" r="8" fill="#D9956A"/></g>'
    plast = f'<rect x="0" y="{950 if not seco else 880}" width="1080" height="400" fill="#4B73E6"/>'
    labs = (f'<text x="80" y="640" class="lb2">PIEL</text><text x="80" y="1120" class="lb2" fill="#fff">PLÁSTICO</text>'
            + ('' if seco else f'<text x="620" y="926" class="lb3">CAPA DE AGUA</text>'))
    ui = cartel(540, 1270, '¡FRENA Y TIRA!', ROJO, size=52, id_=f'{p}lab') if seco else cartel(540, 1270, 'DESLIZA', VERDE, size=52, id_=f'{p}lab')
    flecha = f'<g id="{p}fx"><path d="M300 470 H 760" stroke="{INK}" stroke-width="18" stroke-linecap="round"/><path d="M730 430 L 790 470 L 730 510" stroke="{INK}" stroke-width="18" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>'
    svg = f'<rect width="1080" height="1920" fill="{CREMA}"/>{plast}{choque}{capa}{piel}{labs}{flecha}'
    def js(a, b):
        L = [f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + .5:.2f});']
        if seco:
            L += [f'tl.fromTo("#{p}piel", {{x: 0}}, {{x: 24, duration: .08, yoyo: true, repeat: {_rep(a, b, .16)}, ease: "none"}}, {a:.2f});',
                  f'tl.fromTo("[id^={p}ch]", {{opacity: 0}}, {{opacity: 1, duration: .1, yoyo: true, repeat: {_rep(a, b, .2)}, stagger: .07}}, {a:.2f});',
                  f'tl.fromTo("#{p}fx", {{x: 0}}, {{x: 30, duration: .12, yoyo: true, repeat: {_rep(a, b, .24)}}}, {a:.2f});']
        else:
            L += [f'tl.fromTo("#{p}piel", {{x: 0}}, {{x: 420, duration: {b - a:.2f}, ease: "none"}}, {a:.2f});',
                  f'tl.fromTo("[id^={p}fl]", {{x: 0}}, {{x: 220, duration: .8, repeat: {_rep(a, b, .8)}, ease: "none"}}, {a:.2f});']
        return L
    return dict(bg=CREMA, svg=svg, ui=ui, focos=[(540, 840, 1.0), (600, 900, 1.55), (300, 760, 1.35), (540, 980, 1.2)], js=js)


def e_ciudad(p, v):
    edif = ''.join(f'<rect x="{x}" y="{y}" width="{w}" height="{1100 - y}" fill="{c}"/>' + ''.join(
        f'<rect x="{x + 20 + i * 46}" y="{y + 30 + j * 70}" width="26" height="38" fill="#FFE8A8"/>' for i in range(max(1, (w - 30) // 46)) for j in range((1000 - y) // 70))
        for x, y, w, c in ((40, 640, 200, '#B5553C'), (250, 520, 170, '#8E3B2B'), (690, 600, 190, '#A2492F'), (890, 700, 160, '#8E3B2B')))
    torre = (f'<g id="{p}tor"><rect x="470" y="420" width="160" height="200" rx="20" fill="#7A4524"/><path d="M450 420 L 550 340 L 650 420 Z" fill="#5A3418"/>'
             f'<path d="M490 620 L 470 1100 M 610 620 L 630 1100 M 480 860 L 620 860 M 476 980 L 624 980" stroke="#5A3418" stroke-width="16"/>'
             f'<path d="M550 620 V 1060 H 760" stroke="#6D7B88" stroke-width="22" fill="none"/></g>')
    botella = (f'<g id="{p}bot"><rect x="500" y="200" width="100" height="150" rx="18" fill="#fff" stroke="{INK}" stroke-width="7"/><rect x="530" y="170" width="40" height="34" rx="6" fill="{VERDE}"/>'
               f'<text x="550" y="300" text-anchor="middle" font-family="Anton" font-size="56" fill="{VERDE}">Cl</text></g>')
    svg = (f'<rect width="1080" height="1920" fill="#BFE3F5"/>{nube(100, 300, .8)}{nube(760, 240, .6)}{edif}{torre}{botella}'
           f'<rect x="0" y="1100" width="1080" height="820" fill="#8A8F96"/><rect x="0" y="1100" width="1080" height="30" fill="#6E737A"/>'
           f'<g><rect x="740" y="1030" width="60" height="40" rx="8" fill="#6D7B88"/>{gota(790, 1110, .5, AGUA, f"id=\'{p}g\'")}</g>')
    def js(a, b):
        return [f'tl.fromTo("#{p}bot", {{y: -260, rotation: 0}}, {{y: 0, rotation: 30, duration: .7, ease: "back.out(1.6)", svgOrigin: "550 280"}}, {a + .2:.2f});',
                f'tl.fromTo("#{p}g", {{y: 0, opacity: 1}}, {{y: 90, opacity: 0, duration: .6, repeat: {_rep(a, b, .7)}, repeatDelay: .1, ease: "power2.in"}}, {a:.2f});']
    return dict(bg='#BFE3F5', svg=svg, focos=[(540, 760, 1.0), (550, 420, 1.5), (760, 1040, 1.6), (400, 800, 1.2)], js=js)


def e_microbios(p, v):
    bichos = ''.join(f'<g id="{p}m{k}" transform="translate({x} {y})"><circle r="{r}" fill="#7BC043"/>'
                     + ''.join(f'<path d="M0 0 l {r * 1.35 * __import__("math").cos(t):.0f} {r * 1.35 * __import__("math").sin(t):.0f}" stroke="#5A9E2E" stroke-width="8" stroke-linecap="round"/>' for t in (0, 1.2, 2.4, 3.6, 4.8))
                     + f'<circle cx="{-r * .3:.0f}" cy="{-r * .2:.0f}" r="{r * .16:.0f}" fill="{INK}"/><circle cx="{r * .3:.0f}" cy="{-r * .2:.0f}" r="{r * .16:.0f}" fill="{INK}"/></g>'
                     for k, (x, y, r) in enumerate(((420, 760, 50), (640, 700, 40), (540, 900, 56), (380, 960, 36), (700, 900, 44))))
    svg = (f'<rect width="1080" height="1920" fill="#E4F6FF"/>{gota(540, 900, 6.2, "#9FDcFF".upper())}{gota(540, 900, 5.6, "#BDE8FF")}{bichos}'
           f'{tick(540, 840, 1.6, id_=f"{p}ok")}')
    ui = cartel(540, 1290, "MENOS ENFERMEDADES", VERDE, id_=f"{p}lab")
    def js(a, b):
        L = [f'tl.fromTo("[id^={p}m]", {{rotation: -8}}, {{rotation: 8, duration: .3, yoyo: true, repeat: 3, ease: "sine.inOut"}}, {a:.2f});']
        L += [f'tl.to("#{p}m{k}", {{scale: 0, opacity: 0, duration: .25, ease: "back.in(2)"}}, {a + .6 + k * .18:.2f});' for k in range(5)]
        L += [f'tl.fromTo("#{p}ok", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .45, ease: "back.out(2.6)"}}, {a + 1.6:.2f});',
              f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + 1.7:.2f});']
        return L
    return dict(bg='#E4F6FF', svg=svg, ui=ui, focos=[(540, 860, 1.0), (500, 820, 1.35), (540, 900, 1.15)], js=js)


def e_ojo(p, v):
    venas = ''.join(f'<path d="M{x} {y} q {dx / 2} {dy / 3} {dx} {dy}" stroke="{ROJO}" stroke-width="7" fill="none" stroke-linecap="round" class="{p}v"/>'
                    for x, y, dx, dy in ((250, 760, 110, 30), (260, 840, 120, -20), (830, 770, -120, 40), (820, 860, -110, -30), (300, 700, 90, 50), (780, 700, -90, 60)))
    svg = (f'<rect width="1080" height="1920" fill="#FFE9E2"/>'
           f'<path d="M180 800 C 340 560, 740 560, 900 800 C 740 1040, 340 1040, 180 800 Z" fill="#fff" stroke="{INK}" stroke-width="12"/>{venas}'
           f'<g id="{p}iris"><circle cx="540" cy="800" r="150" fill="#5B8C5A"/><circle cx="540" cy="800" r="70" fill="{INK}"/><circle cx="590" cy="750" r="26" fill="#fff"/></g>'
           f'<path id="{p}par" d="M170 800 C 340 560, 740 560, 910 800 L 910 520 L 170 520 Z" fill="#F2B892" opacity="0"/>'
           )
    ui = cartel(540, 1270, "¿LA CULPA ES DEL CLORO?", INK, id_=f"{p}lab")
    def js(a, b):
        return [f'tl.fromTo(".{p}v", {{opacity: 0}}, {{opacity: 1, duration: .5, stagger: .1}}, {a + .3:.2f});',
                f'tl.set("#{p}par", {{opacity: 1, scaleY: 0, svgOrigin: "540 520"}}, {a + 1.19:.2f});',
                f'tl.to("#{p}par", {{scaleY: 1, duration: .12, yoyo: true, repeat: 1, ease: "power2.in", svgOrigin: "540 520"}}, {a + 1.2:.2f});',
                f'tl.fromTo("#{p}iris", {{x: -40}}, {{x: 40, duration: .9, yoyo: true, repeat: {_rep(a, b, .9)}, ease: "sine.inOut"}}, {a:.2f});',
                f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + .4:.2f});']
    return dict(bg='#FFE9E2', svg=svg, ui=ui, focos=[(540, 760, 1.0), (540, 800, 1.45), (300, 790, 1.6), (540, 600, 1.2)], js=js)


def e_cloramina(p, v):
    svg = (f'<rect width="1080" height="1920" fill="#EEF7EF"/><circle cx="540" cy="800" r="420" fill="#DDF0DF"/>'
           f'<g id="{p}mol"><path d="M420 800 L 640 800 M 640 800 L 760 690 M 640 800 L 760 910" stroke="{INK}" stroke-width="22" stroke-linecap="round"/>'
           f'<circle cx="400" cy="800" r="130" fill="{VERDE}"/><text x="400" y="836" text-anchor="middle" font-family="Anton" font-size="110" fill="#fff">Cl</text>'
           f'<circle cx="640" cy="800" r="96" fill="{AZUL}"/><text x="640" y="832" text-anchor="middle" font-family="Anton" font-size="90" fill="#fff">N</text>'
           f'<circle cx="770" cy="680" r="56" fill="#fff" stroke="{INK}" stroke-width="8"/><text x="770" y="702" text-anchor="middle" font-family="Anton" font-size="60" fill="{INK}">H</text>'
           f'<circle cx="770" cy="920" r="56" fill="#fff" stroke="{INK}" stroke-width="8"/><text x="770" y="942" text-anchor="middle" font-family="Anton" font-size="60" fill="{INK}">H</text></g>'
           )
    ui = cartel(540, 1290, "CLORAMINAS", VERDE, size=60, id_=f"{p}lab")
    def js(a, b):
        return [f'tl.fromTo("#{p}mol", {{rotation: -8, scale: .6}}, {{rotation: 0, scale: 1, duration: .6, ease: "back.out(1.8)", svgOrigin: "560 800"}}, {a + .1:.2f});',
                f'tl.to("#{p}mol", {{rotation: 10, duration: 1.4, yoyo: true, repeat: {_rep(a, b, 1.4)}, ease: "sine.inOut", svgOrigin: "560 800"}}, {a + .7:.2f});',
                f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + .5:.2f});']
    return dict(bg='#EEF7EF', svg=svg, ui=ui, focos=[(540, 820, 1.0), (420, 800, 1.5), (700, 800, 1.45)], js=js)


def e_mezcla(p, v):
    tubo = (f'<rect x="485" y="560" width="110" height="230" rx="24" fill="#fff" stroke="{INK}" stroke-width="8"/><rect x="505" y="520" width="70" height="50" rx="10" fill="{NAR}"/>'
            f'{sol("x", 540, 680, 30, False)}')
    svg = (f'<rect width="1080" height="1920" fill="{CREMA}"/>'
           f'<g id="{p}i0">{gota(190, 690, 1.6, "#BFE8FF")}<text x="190" y="860" text-anchor="middle" class="lb3">TRANSPIRACIÓN</text></g>'
           f'<g id="{p}i1">{tubo}<text x="540" y="860" text-anchor="middle" class="lb3">PROTECTOR</text></g>'
           f'<g id="{p}i2">{gota(890, 690, 1.6, AMA)}<text x="890" y="860" text-anchor="middle" class="lb3">PIS</text></g>'
           f'<text x="540" y="1000" text-anchor="middle" font-family="Anton" font-size="110" fill="{INK}">+</text>'
           f'<g id="{p}cl"><circle cx="540" cy="1150" r="90" fill="{VERDE}"/><text x="540" y="1182" text-anchor="middle" font-family="Anton" font-size="90" fill="#fff">Cl</text></g>'
           )
    ui = cartel(540, 330, "= OJOS ROJOS", ROJO, size=60, id_=f"{p}lab")
    def js(a, b):
        L = [f'tl.fromTo("#{p}i{k}", {{y: -300, opacity: 0}}, {{y: 0, opacity: 1, duration: .45, ease: "back.out(1.8)"}}, {a + .15 + k * .25:.2f});' for k in range(3)]
        L += [f'tl.fromTo("#{p}cl", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.4)"}}, {a + .95:.2f});',
              f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + 1.3:.2f});']
        return L
    return dict(bg=CREMA, svg=svg, ui=ui, focos=[(540, 900, 1.0), (330, 760, 1.3), (760, 760, 1.3), (540, 1080, 1.25)], js=js)


def e_barco_vapor(p, v):
    humo = ''.join(f'<circle id="{p}h{k}" cx="640" cy="520" r="{40 + k * 8}" fill="#D8DDE3"/>' for k in range(4))
    barco = (f'<g id="{p}b"><path d="M140 880 L 940 880 L 880 1010 L 210 1010 Z" fill="{INK}"/><rect x="140" y="860" width="800" height="26" fill="{ROJO}"/>'
             f'<rect x="280" y="760" width="460" height="100" rx="10" fill="#F7F3E8"/><rect x="340" y="690" width="300" height="80" rx="10" fill="#F7F3E8"/>'
             + ''.join(f'<circle cx="{320 + k * 70}" cy="810" r="16" fill="{AZUL}"/>' for k in range(6))
             + f'<rect x="600" y="560" width="80" height="140" fill="{ROJO}"/><rect x="600" y="560" width="80" height="26" fill="{INK}"/>{humo}</g>')
    svg = (f'<rect width="1080" height="1920" fill="url(#gcielo)"/>{sol(p, 200, 300, 80)}{nube(620, 260, .7)}'
           f'{barco}{olas(p, 960, "#1E7FD0", "#1559B0")}')
    def js(a, b):
        n = _rep(a, b, 1.4)
        L = [f'tl.fromTo("#{p}b", {{rotation: -1.5}}, {{rotation: 1.5, duration: 1.4, yoyo: true, repeat: {n}, ease: "sine.inOut", svgOrigin: "540 900"}}, {a:.2f});',
             f'tl.fromTo("#{p}ola1", {{x: 0}}, {{x: 60, duration: 1.1, yoyo: true, repeat: {n}, ease: "sine.inOut"}}, {a:.2f});',
             f'tl.fromTo("#{p}ola2", {{x: 0}}, {{x: -60, duration: 1.3, yoyo: true, repeat: {n}, ease: "sine.inOut"}}, {a:.2f});']
        L += [f'tl.fromTo("#{p}h{k}", {{y: 0, x: 0, opacity: .9}}, {{y: -260, x: -120, opacity: 0, duration: 1.6, repeat: {_rep(a, b, 1.6)}, ease: "sine.out"}}, {a + k * .4:.2f});' for k in range(4)]
        return L
    return dict(bg='#9AD7FF', svg=svg, focos=[(540, 800, 1.0), (520, 760, 1.4), (640, 560, 1.5), (540, 1000, 1.25)], js=js)


def e_cielo_espejo(p, v):
    svg = (f'<rect width="1080" height="1920" fill="url(#gcielo)"/>{sol(p, 830, 300, 80)}{nube(120, 280, .8)}'
           f'<rect x="0" y="960" width="1080" height="960" fill="#1E7FD0"/>{olas(p, 960, "#1E7FD0", "#1559B0")}'
           f'<g id="{p}fl" stroke="#fff" stroke-width="14" fill="none" stroke-linecap="round" stroke-linejoin="round">'
           f'<path d="M300 420 L 520 940 L 740 420"/><path d="M700 450 L 740 420 L 760 470"/></g>'
           f'{cruz(540, 700, 2.2, id_=f"{p}x")}')
    ui = cartel(540, 1270, "¿ES EL REFLEJO DEL CIELO?", INK, size=42, id_=f"{p}lab")
    def js(a, b):
        return [f'tl.fromTo("#{p}fl", {{strokeDasharray: 1400, strokeDashoffset: 1400}}, {{strokeDashoffset: 0, duration: .8, ease: "power2.out"}}, {a + .1:.2f});',
                f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + .4:.2f});',
                f'tl.fromTo("#{p}x", {{scale: 0, rotation: -40, transformOrigin: "50% 50%"}}, {{scale: 1, rotation: 0, duration: .4, ease: "back.out(2.6)"}}, {max(a + 1.2, b - 1.0):.2f});']
    return dict(bg='#9AD7FF', svg=svg, ui=ui, focos=[(540, 760, 1.0), (520, 700, 1.3), (540, 1000, 1.25)], js=js)


def e_luz(p, v):
    colores = ['#E8505B', '#FF7A30', '#FFD23F', '#2BB673', '#3BA7E8', '#1F48C9']
    barras = ''.join(f'<rect id="{p}c{k}" x="{560 + k * 70}" y="420" width="56" height="780" fill="{c}"/>' for k, c in enumerate(colores))
    svg = (f'<rect width="1080" height="1920" fill="#101833"/>'
           f'<path d="M0 560 L 470 520 L 470 640 L 0 600 Z" fill="#FFFDF0" opacity=".9"/>'
           f'<rect x="520" y="360" width="480" height="880" rx="24" fill="rgba(59,167,232,.25)" stroke="#BFE9FF" stroke-width="8"/>{barras}'
           f'<rect id="{p}som" x="560" y="420" width="56" height="780" fill="url(#grojo)" opacity="0"/>'
           f'<text x="1010" y="820" text-anchor="middle" font-family="MareaBlack" font-size="34" fill="#BFE9FF" transform="rotate(90 1010 820)">MÁS AGUA →</text>'
           )
    ui = cartel(540, 1290, "EL AGUA SE COME EL ROJO", ROJO, size=44, id_=f"{p}lab")
    def js(a, b):
        L = [f'tl.fromTo("[id^={p}c]", {{scaleY: 0, transformOrigin: "50% 0%"}}, {{scaleY: 1, duration: .6, stagger: .06, ease: "power3.out"}}, {a + .2:.2f});',
             f'tl.to("#{p}c0", {{scaleY: .25, duration: .9, ease: "power2.inOut", transformOrigin: "50% 0%"}}, {a + 1.1:.2f});',
             f'tl.to("#{p}c1", {{scaleY: .55, duration: .9, ease: "power2.inOut", transformOrigin: "50% 0%"}}, {a + 1.2:.2f});',
             f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + 1.3:.2f});']
        return L
    return dict(bg='#101833', svg=svg, ui=ui, focos=[(540, 800, 1.0), (760, 700, 1.4), (640, 1000, 1.45)], js=js)


def e_profundidad(p, v):
    svg = (f'<rect width="1080" height="1920" fill="{CREMA}"/>'
           f'<g><path d="M150 820 L 180 1160 L 340 1160 L 370 820 Z" fill="rgba(191,233,255,.55)" stroke="{INK}" stroke-width="9"/>'
           f'<path d="M156 880 L 364 880 L 340 1160 L 180 1160 Z" fill="rgba(191,233,255,.9)"/><text x="260" y="1260" text-anchor="middle" class="lb">UN VASO</text></g>'
           f'<g><rect x="560" y="260" width="360" height="900" rx="20" fill="url(#ghondo)" stroke="{INK}" stroke-width="9"/>'
           + ''.join(f'<path d="M920 {300 + k * 170} h 40" stroke="{INK}" stroke-width="7"/><text x="975" y="{315 + k * 170}" font-family="MareaBlack" font-size="34" fill="{INK}">{k * 2}m</text>' for k in range(6))
           + f'<text x="740" y="1260" text-anchor="middle" class="lb">MUCHOS METROS</text></g>'
           f'<path id="{p}buzo" d="M740 340 c 30 0 40 30 20 50 l 40 60 l -60 -20 l -50 40 l 10 -60 c -30 -20 -10 -70 40 -70 z" fill="{AMA}"/>')
    def js(a, b):
        return [f'tl.fromTo("#{p}buzo", {{y: 0}}, {{y: 700, duration: {b - a:.2f}, ease: "sine.inOut"}}, {a:.2f});']
    return dict(bg=CREMA, svg=svg, focos=[(540, 760, 1.0), (260, 980, 1.55), (740, 700, 1.3), (740, 1000, 1.4)], js=js)


def e_moleculas(p, v):
    frio = v == 'frio'
    r = random.Random(7)
    pts = [(r.uniform(330, 750), r.uniform(560, 960)) for _ in range(14)]
    bolitas = ''.join(f'<circle id="{p}q{k}" cx="{x:.0f}" cy="{y:.0f}" r="20" fill="{AZUL if frio else NAR}"/>' for k, (x, y) in enumerate(pts))
    globo = f'<g id="{p}gl"><ellipse cx="540" cy="760" rx="300" ry="330" fill="rgba(255,255,255,.55)" stroke="{INK}" stroke-width="10"/><path d="M520 1090 l 20 30 l 20 -30 z" fill="{INK}"/>{bolitas}</g>'
    cielo = ('<rect width="1080" height="1920" fill="#14204A"/>' + ''.join(f'<circle cx="{r.uniform(0, 1080):.0f}" cy="{r.uniform(150, 500):.0f}" r="4" fill="#fff"/>' for _ in range(30))
             + f'<circle cx="860" cy="280" r="80" fill="#F4F1DE"/><circle cx="890" cy="260" r="70" fill="#14204A"/>') if frio else f'<rect width="1080" height="1920" fill="url(#gcielo)"/>{sol(p, 860, 300, 80)}'
    lab = cartel(540, 1290, 'AIRE FRÍO: OCUPA MENOS' if frio else 'AIRE CALIENTE: EMPUJA MÁS', INK, size=40, id_=f'{p}lab')
    svg = f'{cielo}{globo}'
    def js(a, b):
        amp, d = (14, .5) if frio else (60, .18)
        L = [f'tl.fromTo("#{p}q{k}", {{x: {-amp if k % 2 else amp}, y: {amp if k % 3 else -amp}}}, {{x: {amp if k % 2 else -amp}, y: {-amp if k % 3 else amp}, duration: {d + (k % 4) * .04:.2f}, yoyo: true, repeat: {_rep(a, b, d)}, ease: "sine.inOut"}}, {a:.2f});' for k in range(len(pts))]
        if frio: L.append(f'tl.to("#{p}gl", {{scaleX: .9, scaleY: .86, duration: 1.4, ease: "power2.inOut", svgOrigin: "540 1090"}}, {a + .3:.2f});')
        L.append(f'tl.fromTo("#{p}lab", {{scale: 0, transformOrigin: "50% 50%"}}, {{scale: 1, duration: .4, ease: "back.out(2.2)"}}, {a + .5:.2f});')
        return L
    return dict(bg='#14204A' if frio else '#9AD7FF', svg=svg, ui=lab, focos=[(540, 800, 1.0), (540, 760, 1.35), (540, 1000, 1.2)], js=js)


def e_dato(p, v, texto=''):
    t = B.esc(texto or '')
    svg = (f'<rect width="1080" height="1920" fill="{AZUL}"/><circle cx="540" cy="800" r="440" fill="#2B57DB"/>'
           f'<foreignObject x="120" y="560" width="840" height="520"><div xmlns="http://www.w3.org/1999/xhtml" class="dato">{t}</div></foreignObject>')
    def js(a, b):
        return [f'tl.fromTo("#{p}root .dato", {{scale: .5, opacity: 0}}, {{scale: 1, opacity: 1, duration: .45, ease: "back.out(2)"}}, {a + .1:.2f});']
    return dict(bg=AZUL, svg=svg, focos=[(540, 820, 1.0), (540, 820, 1.2)], js=js)


ESCENAS = {
    'barco_chino': (e_barco_chino, None), 'barco_corte': (e_barco_corte, None), 'barco_inunda': (e_barco_corte, 'inunda'),
    'anillos': (e_anillos, None), 'anillos_pinchado': (e_anillos, 'pinchado'),
    'cientifico': (e_cientifico, None), 'experimento': (e_experimento, None), 'playa': (e_playa, None), 'cantidad': (e_cantidad, None),
    'egipto': (e_egipto, None), 'egipto_pintura': (e_egipto, 'pintura'), 'laboratorio': (e_laboratorio, None),
    'friccion': (e_friccion, None), 'friccion_seco': (e_friccion, 'seco'),
    'ciudad': (e_ciudad, None), 'microbios': (e_microbios, None), 'ojo': (e_ojo, None), 'cloramina': (e_cloramina, None), 'mezcla': (e_mezcla, None),
    'barco_vapor': (e_barco_vapor, None), 'cielo_espejo': (e_cielo_espejo, None), 'luz': (e_luz, None), 'profundidad': (e_profundidad, None),
    'aire_calor': (e_moleculas, 'calor'), 'aire_frio': (e_moleculas, 'frio'),
    'dato': (e_dato, None), 'real': (None, None),
}
TRANS = ['barrido', 'circulo', 'zoom', 'barrido_v']


# ------------------------------------------------------------------ tomas reales

def tomas(prod, n, seed):
    """Tomas reales donde se ve la pileta (sin caras en primer plano ni tomas sin producto; primero las de pileta entera)."""
    otros = {'soak', 'jirafa', 'ballena', 'rip', 'parque'} - {prod}
    ok = [c for c in B.C.indice() if prod in c['tags'] and not (otros & set(c['tags'])) and c.get('revisada', True) is not False
          and not ({'cara', 'sinproducto'} & set(c['tags']))]
    if len(ok) < 3: return B.tomas(prod, n, seed)
    if sum(1 for c in ok if c.get('foto_ok')) >= 4: ok = [c for c in ok if c.get('foto_ok')]
    r = random.Random(seed); r.shuffle(ok)
    out = []
    while len(out) < n: out += ok
    out = out[:n]
    for i in range(1, len(out)):
        if out[i]['file'] == out[i - 1]['file']:
            j = next((k for k in range(i + 1, len(out)) if out[k]['file'] != out[i]['file']), None)
            if j: out[i], out[j] = out[j], out[i]
    if out and 'nogancho' in out[0]['tags']:
        j = next((k for k in range(1, len(out)) if 'nogancho' not in out[k]['tags']), None)
        if j: out[0], out[j] = out[j], out[0]
    return out


# ------------------------------------------------------------------ render

def _norm(e):
    if isinstance(e, str): return {'e': e}
    return dict(e)


def oraciones(words):
    """Palabras -> oraciones (corta en . ? ! …)."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r'[.?!…]["»”]?$', w[0]): out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def camara(cam, f, dur, a, ease='power3.inOut'):
    cx, cy, z = f
    x = min(0, max(W - W * z, W / 2 - cx * z)); y = min(0, max(H - H * z, FOCO_Y - cy * z))
    return f'tl.to("#{cam}", {{x: {x:.0f}, y: {y:.0f}, scale: {z:.3f}, duration: {dur:.2f}, ease: "{ease}"}}, {a:.2f});'


def camara_set(cam, f, a):
    cx, cy, z = f
    x = min(0, max(W - W * z, W / 2 - cx * z)); y = min(0, max(H - H * z, FOCO_Y - cy * z))
    return f'tl.set("#{cam}", {{x: {x:.0f}, y: {y:.0f}, scale: {z:.3f}}}, {a:.2f});'


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'jirafa'); rnd = random.Random(seed)
    lim = (ficha.get('reglas') or {})
    proj = B.hf_proyecto(); tmp = proj
    wav, words, D = B.voz(spec_dir, tmp, min(lim.get('dur_max', B.R.DUR_MAX[red]), B.R.DUR_MAX['youtube']), cierre=.4)
    S = oraciones(words)
    venta = (spec.get('cta') == 'venta')
    cta_i = next((i for i, s in enumerate(S) if i >= len(S) - 2 and re.search(CTA_RE, ' '.join(w[0] for w in s), re.I)), len(S))
    cta_t = (S[cta_i][0][1] - .08) if cta_i < len(S) else D
    TOT = round(max(D + .35, cta_t + 2.4), 2)
    TOT = min(TOT, cta_t + 3.0)                                   # cierre ≤ 3 s (regla)
    esc = [_norm(e) for e in (spec.get('escenas') or [])]
    if not esc: esc = [{'e': 'real'}]
    while len(esc) < cta_i: esc.append(dict(esc[-1]))
    esc = esc[:cta_i]
    esc[0] = {**esc[0], 'e': 'pregunta'} if esc[0]['e'] not in ('pregunta',) else esc[0]
    # tramos de escena: una escena por oración; dos oraciones seguidas con la misma escena se juntan
    tramos = []
    for i in range(cta_i):
        a = 0.0 if i == 0 else S[i][0][1] - .12
        if tramos and esc[i] == tramos[-1]['esc'] and esc[i]['e'] != 'pregunta': continue
        tramos.append({'esc': esc[i], 'a': a})
    for k, t in enumerate(tramos): t['b'] = tramos[k + 1]['a'] if k + 1 < len(tramos) else cta_t
    # cortes cada 1–2 s (cambio de encuadre o de escena); los arranques de escena son anclas
    cuts = B.plan_cortes(cta_t, rnd, [t['a'] for t in tramos[1:]]) + [TOT]
    segs = B.segmentos(cuts)
    cuerpo = [(a, b) for a, b in segs if a < cta_t - .01]
    # tomas reales: una por corte dentro de las escenas reales y de la pregunta
    reales = [(a, b) for a, b in cuerpo if any(t['a'] - .01 <= a < t['b'] - .01 and t['esc']['e'] in ('real', 'pregunta') for t in tramos)]
    clips = tomas(prod, max(1, len(reales)) + 1, seed)
    vids = []; ci = 0
    css, body, js, fx = [], [], [], [(0, 'whoosh', .35)]
    nombre = B.NOMBRES.get(prod, prod.title())
    remate_k = max([k for k, t in enumerate(tramos) if t['esc']['e'] == 'real'] or [-1])
    for k, t in enumerate(tramos):
        e = t['esc']; p = f's{k}_'; a, b = t['a'], t['b']
        z = 10 + k; fin = min(b + .7, TOT)
        trans = TRANS[(k + seed) % len(TRANS)] if k else None
        mis = [(x, y) for x, y in cuerpo if a - .01 <= x < b - .01] or [(a, b)]
        if e['e'] in ('real', 'pregunta'):
            card = e['e'] == 'real'
            vv = []
            for j, (x, y) in enumerate(mis):
                if j == 0: x = a
                c = clips[ci % len(clips)]; ci += 1
                fw, fh = (900, 1130) if card else (W, H)
                src = B.toma(c, fw, fh, y - x + .9, rnd, modo='recorte' if card else 'completo')   # pantalla entera: se ve la pileta (franja vieja desenfocada)
                rel = B.hf_video(proj, f'v{ci:02d}.mp4', src)
                vv.append(f'<video id="v{ci:02d}" class="clip vid" src="{rel}" muted playsinline data-start="{x:.2f}" data-duration="{min(y + .75, TOT) - x:.2f}" data-track-index="{2 + (ci % 2)}"></video>')
                js.append(f'tl.fromTo("#{p}cam", {{scale: 1.0}}, {{scale: {1.06 if card else 1.1}, duration: {y - x:.2f}, ease: "none"}}, {x:.2f});')
            if card:
                inner = (f'<div class="card"><div class="ph">{"".join(vv)}</div><div class="pill">VIDEO REAL · {B.esc(nombre.upper())}</div></div>'
                         f'<div class="deco d1"></div><div class="deco d2"></div>')
                if k == remate_k and spec.get('remate'):
                    inner += f'<div class="rem" id="{p}rem"><div class="rt">LA RESPUESTA</div><div class="rx">{B.esc(spec["remate"])}</div></div>'
                    js.append(f'tl.fromTo("#{p}rem", {{y: -420, rotation: -4}}, {{y: 0, rotation: -2, duration: .55, ease: "back.out(1.5)"}}, {a + .35:.2f});')
                    fx.append((a + .45, 'ding', .45))
                body.append(f'<div id="{p}root" class="clip esc" data-start="{a:.2f}" data-duration="{fin - a:.2f}" data-track-index="{z}" style="z-index:{z}">'
                            f'<div class="in" id="{p}in"><div class="cam" id="{p}cam" style="background:{INK}">{inner}</div></div></div>')
            else:
                preg = spec.get('pregunta') or spec.get('gancho') or ''
                body.append(f'<div id="{p}root" class="clip esc" data-start="{a:.2f}" data-duration="{fin - a:.2f}" data-track-index="{z}" style="z-index:{z}">'
                            f'<div class="in" id="{p}in"><div class="cam" id="{p}cam">{"".join(vv)}<div class="oscuro"></div></div>'
                            f'<div class="preg" id="{p}preg">{titulo(preg)}</div>'
                            f'<div class="qm q1">?</div><div class="qm q2">?</div><div class="pill top">VIDEO REAL · {B.esc(nombre.upper())}</div></div></div>')
                js.append(f'tl.fromTo("#{p}preg .ln", {{y: 60, opacity: 0}}, {{y: 0, opacity: 1, duration: .32, stagger: .08, ease: "back.out(1.8)"}}, 0);')
                js.append(f'tl.fromTo("#{p}root .q1", {{rotation: -18, scale: .6}}, {{rotation: 8, scale: 1, duration: 1.1, yoyo: true, repeat: {_rep(a, b, 1.1)}, ease: "sine.inOut"}}, 0);')
                js.append(f'tl.fromTo("#{p}root .q2", {{rotation: 14, scale: .8}}, {{rotation: -10, scale: 1.1, duration: 1.3, yoyo: true, repeat: {_rep(a, b, 1.3)}, ease: "sine.inOut"}}, 0);')
                js.append('tl.set(".preg .ln", {opacity: 1}, .01);')
        else:
            fn, var = ESCENAS.get(e['e'], (e_dato, None))
            sc = fn(p, var, e.get('texto', '')) if fn is e_dato else fn(p, var)
            body.append(f'<div id="{p}root" class="clip esc" data-start="{a:.2f}" data-duration="{fin - a:.2f}" data-track-index="{z}" style="z-index:{z}">'
                        f'<div class="in" id="{p}in" style="background:{sc["bg"]}"><div class="cam" id="{p}cam">'
                        f'<svg viewBox="0 0 1080 1920" width="1080" height="1920">{defs()}{sc["svg"]}</svg></div>'
                        + (f'<svg class="ui" viewBox="0 0 1080 1920" width="1080" height="1920">{sc["ui"]}</svg>' if sc.get('ui') else '') + '</div></div>')
            fo = sc['focos']
            js.append(camara_set(f'{p}cam', fo[0], a))
            for j, (x, y) in enumerate(mis[1:], 1):
                js.append(camara(f'{p}cam', fo[j % len(fo)], .55, x - .05))
                fx.append((x - .05, 'swish', .22))
            js += sc['js'](a, b)
        if e.get('rotulo'):
            body.append(f'<div class="clip rot" id="{p}rot" data-start="{a + .15:.2f}" data-duration="{max(.6, b - a - .2):.2f}" data-track-index="{40 + k}" style="z-index:{60 + k}">'
                        f'<span>{B.esc(e["rotulo"])}</span></div>')
            js.append(f'tl.fromTo("#{p}rot span", {{scale: 2.4, rotation: -14, opacity: 0}}, {{scale: 1, rotation: -4, opacity: 1, duration: .32, ease: "power4.in"}}, {a + .15:.2f});')
            fx.append((a + .45, 'boom', .3))
        if trans:
            js.append(transicion(trans, f'{p}in', a))
            fx.append((a, 'whoosh', .45))
    if venta:      # cierre de venta: la pileta real + "Pedila hoy" + Mercado Libre
        c = clips[ci % len(clips)]
        src = B.toma(c, 760, 600, TOT - cta_t + .5, rnd, modo='recorte')
        rel = B.hf_video(proj, 'vcta.mp4', src)
        vid = f'<video id="vcta" class="clip vid" src="{rel}" muted playsinline data-start="{cta_t:.2f}" data-duration="{TOT - cta_t:.2f}" data-track-index="91"></video>'
        body.append(f'<div id="cta" class="clip esc" data-start="{cta_t:.2f}" data-duration="{TOT - cta_t:.2f}" data-track-index="90" style="z-index:90">'
                    f'<div class="in" id="ctain">{cierre_venta_html(nombre, vid)}</div></div>')
        js.append(transicion('circulo', 'ctain', cta_t))
        js.append(f'tl.fromTo("#cta .vv", {{y: -700, rotation: -6}}, {{y: 0, rotation: -2, duration: .45, ease: "back.out(1.4)"}}, {cta_t + .02:.2f});')
        js.append(f'tl.fromTo("#cta .sello", {{scale: 3, rotation: -30, opacity: 0}}, {{scale: 1, rotation: -12, opacity: 1, duration: .28, ease: "power4.in"}}, {cta_t + .35:.2f});')
        js.append(f'tl.fromTo("#cta .v1", {{scale: .6, opacity: 0}}, {{scale: 1, opacity: 1, duration: .3, ease: "back.out(2)"}}, {cta_t + .3:.2f});')
        js.append(f'tl.fromTo("#cta .ml", {{y: 120, opacity: 0}}, {{y: 0, opacity: 1, duration: .32, ease: "back.out(1.8)"}}, {cta_t + .55:.2f});')
        js.append(f'tl.fromTo("#cta .ml", {{scale: 1}}, {{scale: 1.06, duration: .28, yoyo: true, repeat: 5, ease: "sine.inOut"}}, {cta_t + .9:.2f});')
        js.append(f'tl.fromTo("#cta .v3", {{opacity: 0}}, {{opacity: 1, duration: .3}}, {cta_t + .8:.2f});')
        js.append(f'tl.fromTo("#cta .dedo", {{y: -18}}, {{y: 18, duration: .3, yoyo: true, repeat: 5, ease: "sine.inOut"}}, {cta_t + .9:.2f});')
        fx += [(cta_t, 'whoosh', .5), (cta_t + .4, 'boom', .45), (cta_t + .6, 'pop', .5)]
    else:          # cierre: compartir
        body.append(f'<div id="cta" class="clip esc" data-start="{cta_t:.2f}" data-duration="{TOT - cta_t:.2f}" data-track-index="90" style="z-index:90">'
                    f'<div class="in" id="ctain">{cierre_html()}</div></div>')
        js.append(transicion('circulo', 'ctain', cta_t))
    if not venta: js.append(f'tl.fromTo("#avion", {{x: -700, y: 300, rotation: 20}}, {{x: 0, y: 0, rotation: -8, duration: .6, ease: "power3.out"}}, {cta_t + .05:.2f});')
    if not venta: js.append(f'tl.fromTo("#cta .c1", {{scale: .6, opacity: 0}}, {{scale: 1, opacity: 1, duration: .35, ease: "back.out(2)"}}, {cta_t + .15:.2f});')
    if not venta: js.append(f'tl.fromTo("#cta .c2", {{y: 80, opacity: 0}}, {{y: 0, opacity: 1, duration: .35, ease: "back.out(1.6)"}}, {cta_t + .55:.2f});')
    if not venta: js.append(f'tl.fromTo("#cta .flecha", {{y: -20}}, {{y: 20, duration: .35, yoyo: true, repeat: 5, ease: "sine.inOut"}}, {cta_t + .7:.2f});')
    if not venta: fx += [(cta_t, 'whoosh', .5), (cta_t + .15, 'pop', .5)]
    # subtítulos palabra por palabra (1–2 palabras por renglón; la activa con caja)
    body.append(subtitulos(words, cta_t, js))
    css = CSS
    mudo = B.hf_render(proj, B.hf_doc(TOT, css, '\n'.join(body), '\n'.join('  ' + l for l in js), INK))
    B.cerrar(mudo, wav, words, out, tmp, cama=B.cama_red(red, 'lofi'), cama_db=-20, sfx=fx, subs=False)
    cortes = sorted(set([0.0] + [a for a, _ in cuerpo] + [cta_t, TOT]))
    rep = B.informe(out, ficha, words, cortes, gancho_hasta=min(1.2, cortes[1] if len(cortes) > 1 else 1.2), red=red,
                    extra={'estilo': ficha.get('estilo'), 'cierre': 'venta' if venta else 'compartir', 'escenas': [t['esc']['e'] for t in tramos]})
    return rep


def titulo(preg):
    """Pregunta en 2–4 renglones; la palabra clave (la más larga después de "por qué") en caja amarilla."""
    pal = preg.split()
    clave = max((w for w in pal[2:] if len(w.strip('¿?.,')) > 4), key=lambda w: len(w.strip('¿?.,')), default='')
    lineas, cur = [], ''
    for w in pal:
        if cur and len(cur + ' ' + w) > 19: lineas.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    if cur: lineas.append(cur)
    def mk(l):
        return ' '.join(f'<span class="k">{B.esc(w)}</span>' if w == clave else B.esc(w) for w in l.split())
    return ''.join(f'<div class="ln">{mk(l)}</div>' for l in lineas)


def transicion(tipo, el, a):
    if tipo == 'barrido':
        return f'tl.fromTo("#{el}", {{xPercent: 100}}, {{xPercent: 0, duration: .45, ease: "expo.out"}}, {a:.2f});'
    if tipo == 'barrido_v':
        return f'tl.fromTo("#{el}", {{yPercent: 100}}, {{yPercent: 0, duration: .45, ease: "expo.out"}}, {a:.2f});'
    if tipo == 'circulo':
        return f'tl.fromTo("#{el}", {{clipPath: "circle(0% at 50% 42%)"}}, {{clipPath: "circle(75% at 50% 42%)", duration: .5, ease: "power3.out"}}, {a:.2f});'
    return f'tl.fromTo("#{el}", {{scale: 1.6, opacity: 0}}, {{scale: 1, opacity: 1, duration: .45, ease: "expo.out"}}, {a:.2f});'


CTA_RE = r'(mand|envi)[aá]selo a|busc[aá]\s+marea|mercado\s+libre|pedil[ao] hoy'


def cierre_venta_html(nombre, vid):
    """Cierre de venta (≤3 s): la pileta real en una tarjeta, sello "PEDILA HOY" y la pastilla de Mercado Libre."""
    return ('<div class="vbg"></div>'
            f'<div class="vv"><div class="vph">{vid}</div><div class="pill vp">VIDEO REAL · {B.esc(nombre.upper())}</div></div>'
            '<div class="sello">PEDILA<br>HOY</div>'
            f'<div class="v1">¿Querés la <span class="k">{B.esc(nombre)}</span>?</div>'
            '<div class="ml"><span class="mlb">Buscá</span> MAREA <span class="mlb">en</span><br>Mercado Libre</div>'
            '<div class="v3"><span class="dedo">↑</span> o en la web · link en el perfil</div>')


def cierre_html():
    return ('<div class="ctabg"></div>'
            '<svg id="avion" class="avion" viewBox="0 0 200 200" width="300" height="300"><path d="M20 96 L 180 24 L 132 176 L 96 116 Z" fill="#fff"/>'
            '<path d="M96 116 L 180 24 L 110 130 Z" fill="#D6E2FF"/><path d="M96 116 L 100 160 L 118 132 Z" fill="#AFC3F5"/></svg>'
            '<div class="c1">Mandáselo a alguien<br>que <span class="k">no lo sabía</span></div>'
            '<div class="c2"><div class="burb">¿Vos ya lo sabías?</div><div class="c3">Te leo en comentarios</div><div class="flecha">↓</div></div>'
            '<div class="marca">MAREA</div>')


def subtitulos(words, hasta, js):
    """Renglones de 1–2 palabras; cada palabra se enciende (caja amarilla) mientras se dice."""
    ws = [w for w in words if w[1] < hasta - .05]
    grupos, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) == 2 or re.search(r'[.,;:?!…]$', w[0]): grupos.append(cur); cur = []
    if cur: grupos.append(cur)
    html = []
    for g, gr in enumerate(grupos):
        a = gr[0][1] - .04; b = (grupos[g + 1][0][1] - .04) if g + 1 < len(grupos) else min(gr[-1][2] + .3, hasta)
        spans = ''.join(f'<span class="w" id="w{g}_{i}">{B.esc(w[0])}</span>' for i, w in enumerate(gr))
        html.append(f'<div class="clip cap" id="cg{g}" data-start="{a:.2f}" data-duration="{max(.08, b - a):.2f}" data-track-index="99"><div class="cw2">{spans}</div></div>')
        js.append(f'tl.fromTo("#cg{g} .cw2", {{scale: .86}}, {{scale: 1, duration: .14, ease: "back.out(3)"}}, {a:.2f});')
        for i, w in enumerate(gr):
            js.append(f'tl.set("#w{g}_{i}", {{backgroundColor: "#FFD23F", color: "#1B2440"}}, {max(a, w[1] - .03):.2f});')
            if i + 1 < len(gr): js.append(f'tl.set("#w{g}_{i}", {{backgroundColor: "rgba(0,0,0,0)", color: "#FFFFFF"}}, {gr[i + 1][1] - .03:.2f});')
    return '\n'.join(html)


CSS = f'''
.esc {{ position: absolute; inset: 0; overflow: hidden; }}
.in {{ position: absolute; inset: 0; overflow: hidden; }}
.cam {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; transform-origin: 0 0; }}
.cam svg, svg.ui {{ position: absolute; left: 0; top: 0; }}
.lb {{ font-family: MareaBlack; font-size: 44px; fill: {INK}; }}
.lb2 {{ font-family: MareaBlack; font-size: 54px; fill: {INK}; }}
.lb3 {{ font-family: MareaBlack; font-size: 34px; fill: {INK}; }}
.oscuro {{ position: absolute; inset: 0; background: linear-gradient(rgba(10,16,40,.78), rgba(10,16,40,.35) 55%, rgba(10,16,40,.6)); }}
.preg {{ position: absolute; left: 50px; right: 50px; top: 290px; text-align: center; font-family: MareaBlack; font-size: 86px; line-height: 1.08; color: #fff; text-shadow: 0 6px 0 rgba(0,0,0,.35); }}
.preg .ln {{ margin-bottom: 8px; opacity: 0; }}
.k {{ background: {AMA}; color: {INK}; padding: 0 14px; border-radius: 14px; text-shadow: none; }}
.qm {{ position: absolute; font-family: Anton; color: {AMA}; text-shadow: 0 8px 0 rgba(0,0,0,.3); }}
.q1 {{ left: 70px; top: 960px; font-size: 220px; }}
.q2 {{ right: 80px; top: 1020px; font-size: 160px; color: #fff; }}
.pill {{ position: absolute; left: 50%; transform: translateX(-50%); bottom: 26px; background: rgba(255,255,255,.95); color: {INK}; font-family: MareaBlack; font-size: 30px; padding: 10px 26px; border-radius: 40px; white-space: nowrap; }}
.pill.top {{ top: 170px; bottom: auto; }}
.card {{ position: absolute; left: 90px; top: 210px; width: 900px; height: 1130px; border-radius: 48px; overflow: hidden; background: #000; box-shadow: 0 30px 0 rgba(0,0,0,.25); border: 12px solid #fff; }}
.card .ph {{ position: absolute; inset: 0; }}
.deco {{ position: absolute; border-radius: 50%; }}
.d1 {{ left: -120px; top: 1180px; width: 360px; height: 360px; background: {NAR}; }}
.d2 {{ right: -90px; top: 120px; width: 260px; height: 260px; background: {AMA}; }}
.rem {{ position: absolute; left: 70px; right: 70px; top: 120px; background: {AMA}; border-radius: 34px; padding: 26px 36px 32px; box-shadow: 0 16px 0 rgba(0,0,0,.25); transform: rotate(-2deg); }}
.rem .rt {{ font-family: Anton; font-size: 46px; color: {ROJO}; letter-spacing: 2px; }}
.rem .rx {{ font-family: MareaBlack; font-size: 50px; line-height: 1.12; color: {INK}; }}
.rot {{ position: absolute; left: 0; right: 0; top: 190px; text-align: center; }}
.rot span {{ display: inline-block; font-family: Anton; font-size: 84px; color: #fff; background: {ROJO}; padding: 6px 34px 10px; border-radius: 16px; letter-spacing: 3px; box-shadow: 0 10px 0 rgba(0,0,0,.25); }}
.dato {{ font-family: MareaBlack; font-size: 96px; line-height: 1.05; color: #fff; text-align: center; }}
.cap {{ position: absolute; left: 0; right: 0; top: {SUB_Y - 62}px; height: 124px; display: flex; justify-content: center; align-items: center; z-index: 200; }}
.cw2 {{ display: flex; gap: 14px; }}
.w {{ font-family: MareaBlack; font-size: 74px; color: #fff; padding: 2px 18px 8px; border-radius: 18px;
     text-shadow: 0 0 2px #000, 0 4px 0 rgba(0,0,0,.55), 3px 3px 0 rgba(0,0,0,.4), -3px 3px 0 rgba(0,0,0,.4); }}
.ctabg {{ position: absolute; inset: 0; background: radial-gradient(circle at 50% 38%, #2F62F0, {AZUL} 60%, #16379E); }}
.avion {{ position: absolute; left: 390px; top: 210px; }}
#cta .c1 {{ position: absolute; left: 60px; right: 60px; top: 560px; text-align: center; font-family: MareaBlack; font-size: 86px; line-height: 1.1; color: #fff; }}
#cta .c2 {{ position: absolute; left: 0; right: 0; top: 900px; text-align: center; }}
.burb {{ display: inline-block; background: #fff; color: {INK}; font-family: MareaBlack; font-size: 64px; padding: 22px 40px; border-radius: 40px; position: relative; }}
.c3 {{ font-family: MareaXB; font-size: 58px; color: #fff; margin-top: 30px; }}
.flecha {{ font-family: MareaBlack; font-size: 90px; color: {AMA}; margin-top: 4px; }}
.vbg {{ position: absolute; inset: 0; background: radial-gradient(circle at 50% 30%, #FFE15A, {AMA} 55%, #F2B705); }}
.vv {{ position: absolute; left: 160px; top: 150px; width: 760px; height: 600px; border-radius: 40px; border: 12px solid #fff; overflow: hidden; box-shadow: 0 30px 60px rgba(27,36,64,.35); background: {INK}; }}
.vph {{ position: absolute; inset: 0; }}
.vph video {{ width: 760px; height: 600px; object-fit: cover; }}
.vp {{ left: 24px; top: 24px; bottom: auto; transform: none; }}
.sello {{ position: absolute; right: 70px; top: 640px; width: 250px; height: 250px; border-radius: 50%; background: {ROJO}; color: #fff; border: 8px solid #fff;
  font-family: Anton, MareaBlack; font-size: 64px; line-height: 1.0; display: flex; align-items: center; justify-content: center; text-align: center; box-shadow: 0 14px 30px rgba(0,0,0,.25); }}
#cta .v1 {{ position: absolute; left: 60px; right: 60px; top: 840px; text-align: center; font-family: MareaBlack; font-size: 84px; line-height: 1.1; color: {INK}; }}
#cta .v1 .k {{ background: {INK}; color: #fff; }}
#cta .ml {{ position: absolute; left: 110px; right: 110px; top: 1010px; text-align: center; background: #fff; color: {INK}; border-radius: 46px; padding: 30px 20px;
  font-family: MareaBlack; font-size: 92px; line-height: 1.05; box-shadow: 0 18px 0 {INK}; }}
.mlb {{ font-family: MareaXB; font-size: 64px; }}
#cta .v3 {{ position: absolute; left: 0; right: 0; top: 1300px; text-align: center; font-family: MareaXB; font-size: 48px; color: {INK}; }}
.dedo {{ display: inline-block; }}
.marca {{ position: absolute; left: 0; right: 0; top: 1330px; text-align: center; font-family: MareaBlack; font-size: 40px; letter-spacing: 10px; color: rgba(255,255,255,.75); }}
'''
