"""Arma las escenas de un guion a partir de su FORMATO (así el guionista solo escribe gancho + voz + formato).

Formatos (campo "formato" del spec):
  lista      Top / 3 cosas: cada frase que arranca con un ordinal (uno, dos, primero, segundo, último…) abre un número
  mito       Mito o verdad: sellos MITO / VERDAD / FALSO
  vs         A vs B: pantalla partida con las dos opciones ("vs": ["jirafa","ballena"], "vs_labels": [...])
  pov        POV: toma real o foto a pantalla completa, texto arriba
  noticia    Último momento: zócalo rojo de noticiero + titulares
  quiz       Pregunta con opciones (A/B/C o ¿…?) y revelación con sello
  dato       Dato con número gigante (cada número del guion explota en pantalla)
  chat       Conversación tipo WhatsApp: cada frase es un mensaje ("chat_nombres": ["Mamá","Yo"])
  checklist  Lista que se va tildando
  historia   Storytime de cine: franjas negras, foto/toma nítida, texto chico
  ranking    Tragamonedas de modelos y revelación del elegido
  cartel     Tipografía cinética pura: una idea por pantalla, colores fuertes
Campos útiles del spec: "gancho" (texto de pantalla de los primeros 2 s, ≤6 palabras), "producto"
(jirafa / ballena / parque / rip / soak / combo / todos), "pantalla": {"palabra del guion": "texto que aparece"}.
Si hay tomas reales en assets/clips/index.json con la etiqueta del producto, las escenas "reales" las usan.
"""
import os, re, json, random
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from remix import phrases, keywords, lines_of, text_block, match, starts, norm, CROPS

FORMATOS = ['lista', 'mito', 'vs', 'pov', 'noticia', 'quiz', 'dato', 'chat', 'checklist', 'historia', 'ranking', 'cartel']
PROD = {  # recortes, fotos reales, nombre en pantalla
    'jirafa': (['jir.png', 'jir_top.png'], [], 'Jirafa'),
    'ballena': (['bal.png', 'bal2.png'], ['bal_box.jpg'], 'Ballena'),
    'parque': (['par_front.png'], ['par_life.jpg', 'par_box.jpg'], 'Parque acuático'),
    'rip': ([], ['rip_life.jpg', 'rip_box.jpg'], 'Rip Curve'),
    'soak': (['soak_cut.png'], ['soak_life.jpg'], 'Soak N Splash'),
}
ALL_CUT = ['jir.png', 'bal.png', 'par_front.png', 'soak_cut.png', 'bal2.png', 'jir_top.png']
ALL_PH = ['par_life.jpg', 'rip_life.jpg', 'soak_life.jpg', 'bal_box.jpg', 'par_box.jpg', 'rip_box.jpg']
ORD = r'^(uno|dos|tres|cuatro|cinco|primero|primera|segundo|segunda|tercero|tercera|cuarto|cuarta|quinto|quinta|último|ultimo|última|ultima|número|numero|\d+[.)°])\b'
STRONG = ['navy', 'red', 'yellow', 'dark', 'teal', 'plum']


def clips():
    try: return [c for c in json.load(open(f'{ROOT}/assets/clips/index.json')) if not {'cara', 'sinproducto'} & set(c.get('tags', []))]
    except Exception: return []


def _split(voice):
    out = []
    for p in [x for x in re.split(r'(?<=[.?!…])\s+', voice.strip()) if x]:
        if len(p.split()) <= 16: out.append(p); continue
        out += [x for x in re.split(r'(?<=[,:;])\s+', p) if x]
    return out


def frases(voice):
    out = []
    for ph in _split(voice):
        prev = out[-1] if out else ''
        if prev and ((len(prev.split()) <= 4 and prev.rstrip().endswith(':')) or (len(prev.split()) <= 2 and re.match(ORD, norm(prev.split()[0])))):
            out[-1] = prev + ' ' + ph                                            # "Uno:" + lo que sigue = una sola pantalla
        else: out.append(ph)
    return out


def assets_for(spec, rnd):
    p = (spec.get('producto') or 'todos').lower()
    if spec.get('vs') and p in ('todos', 'combo'): p = ' '.join(spec['vs']).lower()
    keys = [k for k in PROD if k in p] or list(PROD)
    cuts = [c for k in keys for c in PROD[k][0]] or ALL_CUT[:]
    phs = [c for k in keys for c in PROD[k][1]] or ALL_PH[:]
    cl = [c for c in clips() if any(k in c.get('tags', []) for k in keys) and ('combo' not in c.get('tags', []) or 'combo' in p or len(keys) > 1)] or ([c for c in clips()] if p == 'todos' else [])
    if len(phs) < 3 or True:   # sumar cuadros reales de las tomas de ESE producto (nunca de otro modelo)
        phs = phs + [f'clips/fotos/{c["file"][:-4]}.jpg' for c in cl if c.get('foto_ok', True) and os.path.exists(f'{ROOT}/assets/clips/fotos/{c["file"][:-4]}.jpg')][:6]
    cl = [c for c in cl if 'editor' not in c.get('tags', [])] or []   # de fondo solo tomas sin subtítulos quemados (las del editor van en recuadros)
    rnd.shuffle(cuts); rnd.shuffle(phs); rnd.shuffle(cl)
    return keys, cuts, phs, cl


def real_bg(i, phs, cl, rnd, cuts=None):
    if cl:
        c = cl[i % len(cl)]; off = round(rnd.uniform(0, max(0, c.get('dur', 3) - 3)), 2)
        return {'bg': f'clip:{c["file"]}@{off}'}
    img = (phs or ALL_PH)[i % len(phs or ALL_PH)]
    return {'bg': 'photo:' + img}


def photo_item(img, rnd, cy=760):
    it = {'type': 'photo', 'img': img, 'cy': cy, 'h': 820, 'from': rnd.choice(['right', 'zoom'])}
    if img in CROPS: it['crop'] = CROPS[img]
    return it


def cut_item(img, cy=1100, h=380):
    return {'type': 'cutout', 'img': img, 'cy': cy, 'h': h, 'panel_h': 540}


def recortar(t, n):
    return t if len(t) <= n else t[:n].rsplit(' ', 1)[0].rstrip(',;:') + '…'


def short(ph, n=6, width=26):
    return ' '.join(lines_of(ph, maxw=n, width=width))


def hook_scene(spec, ph, fmt, cuts, phs, cl, rnd):
    g = (spec.get('gancho') or keywords(ph, 4)).upper()
    if fmt in ('pov', 'historia'):
        sc = real_bg(0, phs, cl, rnd)
        items = [{'type': 'pill', 'text': 'POV' if fmt == 'pov' else 'STORYTIME', 'y': 260, 'size': 46, 'fg': 'white', 'bg': 'navy'}]
        items += [dict(x, y=x['y']) for x in text_block(g, 520, 'dark', rnd)]
        if fmt == 'historia': items.append({'type': 'bars', 'keep': True})
        return dict(sc, at=0, items=items)
    if fmt == 'noticia':
        return {'at': 0, 'bg': 'red', 'items': [{'type': 'ticker', 'y': 240, 'text': spec.get('title', g), 'keep': True},
                                                 {'type': 'headline', 'text': g[:24], 'y': 640, 'size': 80},
                                                 {'type': 'emoji', 'char': '🚨', 'y': 1000, 'size': 220, 'bounce': True}]}
    if fmt == 'vs':
        a, b = (spec.get('vs') or ['jirafa', 'ballena'])[:2]
        ia = (PROD.get(a, ([ALL_CUT[0]], [], a))[0] or PROD.get(a, ([], [ALL_PH[0]], a))[1])[0]
        ib = (PROD.get(b, ([ALL_CUT[1]], [], b))[0] or PROD.get(b, ([], [ALL_PH[1]], b))[1])[0]
        lab = spec.get('vs_labels') or [PROD.get(a, (0, 0, a.title()))[2], PROD.get(b, (0, 0, b.title()))[2]]
        return {'at': 0, 'bg': 'navy', 'items': [{'type': 'text', 'text': g[:22], 'y': 330, 'size': 88, 'color': 'navy', 'box': True},
                                                  {'type': 'vs', 'imgs': [ia, ib], 'labels': lab, 'y': 900}]}
    if fmt == 'ranking':
        return {'at': 0, 'bg': 'navy', 'items': text_block(g, 300, 'navy', rnd)[:2] + [{'type': 'slot', 'y': 900}]}
    if fmt == 'chat':
        names = spec.get('chat_nombres') or ['Mamá', 'Yo']
        return {'at': 0, 'bg': 'teal', 'items': [{'type': 'pill', 'text': spec.get('chat_grupo', 'Familia'), 'icon': '💬', 'y': 170, 'size': 46, 'fg': 'white', 'bg': [7, 94, 84]}]
                + text_block(g, 360, 'teal', rnd)[:2] + [{'type': 'bubble', 'text': ph, 'side': 'left', 'name': names[0], 'y': 640}]}
    bg = rnd.choice(['navy', 'red', 'dark', 'plum'] if fmt != 'cartel' else ['yellow', 'red', 'navy'])
    num = re.search(r'\b\d[\d.,]*\b', ph)
    if fmt == 'dato' and num:
        return {'at': 0, 'bg': 'dark', 'items': [{'type': 'big_reveal', 'text': num.group(0), 'size': 360, 'y': 640}] + text_block(g, 1120, 'dark', rnd)[:2]}
    items = text_block(g, 600, bg, rnd)
    if fmt == 'mito': items.append({'type': 'stamp', 'text': '¿MITO?', 'color': 'red', 'y': 1080, 'size': 120})
    elif fmt == 'quiz': items.append({'type': 'emoji', 'char': '🤔', 'y': 1120, 'size': 230, 'bounce': True})
    elif cuts: items.append(cut_item(cuts[0], 1140, 400))
    else:
        emo, _ = match(ph); items.append({'type': 'emoji', 'char': emo or '☀️', 'y': 1120, 'size': 220, 'bounce': True})
    return {'at': 0, 'bg': bg, 'items': items}


def body_scene(i, ph, fmt, spec, ctx, rnd):
    keys, cuts, phs, cl = ctx['a']
    low = ph.lower(); emo, cut = match(ph)
    if re.search(r'\b(mercado|web)\b', low):
        if not (phs or cl) and cuts: return {'bg': 'navy', 'items': [{'type': 'mlweb', 'y': 480}, cut_item(cuts[i % len(cuts)], 1150, 400)]}
        sc = real_bg(i, phs, cl, rnd); return dict(sc, items=[{'type': 'mlweb', 'y': 560}])
    over = next((v for k, v in (spec.get('pantalla') or {}).items() if norm(k) and norm(k) in {norm(w) for w in ph.split()}), None)
    txt = over or short(ph)
    if fmt == 'lista' and re.match(ORD, norm(ph.split()[0]) or ph.split()[0].lower()):
        ctx['n'] += 1; n = ctx['n']; bg = STRONG[n % len(STRONG)]
        items = [{'type': 'badge', 'n': n, 'x': 170, 'y': 300}] + text_block(over or ph, 560, bg, rnd)
        if n % 2 and (phs or cl): return dict(real_bg(i, phs, cl, rnd), items=[{'type': 'badge', 'n': n, 'x': 170, 'y': 300}, {'type': 'pill', 'text': recortar(txt.capitalize(), 34), 'y': 1340, 'size': 50, 'icon': emo}])
        items.append(cut_item((cuts or ALL_CUT)[n % len(cuts or ALL_CUT)]) if (cuts or cut) else {'type': 'emoji', 'char': emo or '✨', 'y': 1120, 'size': 220, 'bounce': True})
        return {'bg': bg, 'items': items}
    if fmt == 'mito':
        w0 = norm(ph.split()[0])
        if w0 in ('mito', 'falso', 'mentira'): return {'bg': 'red', 'items': [{'type': 'stamp', 'text': 'MITO', 'color': 'red', 'y': 420, 'size': 150}] + text_block(over or ph, 950, 'red', rnd)}
        if w0 in ('verdad', 'cierto', 'real'): return {'bg': 'teal', 'items': [{'type': 'stamp', 'text': 'VERDAD', 'color': 'green', 'y': 420, 'size': 150}] + text_block(over or ph, 950, 'teal', rnd)}
    if fmt == 'quiz':
        opts = re.findall(r'\b([ABC])\b[),:]?\s*([^,.?]+)', ph)
        if len(opts) >= 2:
            return {'bg': 'navy', 'items': [{'type': 'pill', 'text': f'{l}) {t.strip()[:22]}', 'y': 560 + 200 * k, 'size': 58, 'fg': 'navy', 'bg': 'white', 'at': t.split()[0]} for k, (l, t) in enumerate(opts[:3])]}
        if re.search(r'\b(respuesta|correcta|era la)\b', low):
            return {'bg': 'teal', 'items': [{'type': 'stamp', 'text': '¡CORRECTA!', 'color': 'green', 'y': 500, 'size': 120}] + ([cut_item(cuts[0], 1060)] if cuts else [])}
    if fmt == 'dato':
        m = re.search(r'\b\d[\d.,]*\b', ph)
        if m: return {'bg': rnd.choice(['dark', 'navy', 'plum']), 'items': [{'type': 'big_reveal', 'text': m.group(0), 'size': 330, 'y': 700}] + text_block(over or ph, 1180, 'dark', rnd)[:2]}
    if fmt == 'chat':
        names = spec.get('chat_nombres') or ['Mamá', 'Yo']
        ctx['y'] = ctx.get('y', 840)
        if ctx['y'] > 1350: ctx['y'] = 600; ctx['clear'] = True
        side = 'left' if ctx.setdefault('k', 1) % 2 == 0 else 'right'; ctx['k'] += 1
        it = {'type': 'bubble', 'text': over or ph, 'side': side, 'name': names[0] if side == 'left' else '', 'y': ctx['y'], 'at': ctx['t']}
        ctx['y'] += 190 + 60 * (len(ph) // 28)
        if ctx.pop('clear', False): return {'bg': 'teal', 'items': [it]}
        ctx['last']['items'].append(it); return None
    if fmt == 'checklist':
        ctx['y'] = ctx.get('y', 420) + 160
        it = {'type': 'check', 'text': (over or short(ph, 4, 18)).capitalize()[:22], 'y': ctx['y'], 'keep': True, 'at': ctx['t']}
        if ctx['y'] > 1350: ctx['y'] = 420
        if i == 1 or ctx['y'] == 590: return {'bg': 'navy', 'items': [{'type': 'text', 'text': (spec.get('gancho') or 'CHECKLIST').upper()[:20], 'y': 320, 'size': 68, 'color': 'navy', 'box': True}, it]}
        ctx['last']['items'].append(it); return None
    if fmt in ('pov', 'historia'):
        sc = real_bg(i, phs, cl, rnd)
        ls = lines_of(over or ph, maxw=10, width=20); y0 = 420 if fmt == 'pov' else 1280 - 80 * (len(ls) - 1)
        items = [{'type': 'text', 'text': l.lower().capitalize() if fmt == 'historia' else l, 'y': y0 + k * 92, 'size': 70 if fmt == 'historia' else 80, 'color': 'white' if k else ('yellow' if fmt == 'pov' else 'white')} for k, l in enumerate(ls)]
        if fmt == 'historia': items.append({'type': 'bars'})
        return dict(sc, items=items)
    if fmt == 'noticia':
        if i % 2: return dict(real_bg(i, phs, cl, rnd), items=[{'type': 'ticker', 'y': 240, 'text': txt}, {'type': 'headline', 'text': short(ph, 4, 18)[:20], 'y': 1300, 'size': 60}])
        return {'bg': 'dark', 'items': [{'type': 'ticker', 'y': 240, 'text': txt}, photo_item((phs or ALL_PH)[i % len(phs or ALL_PH)], rnd, 820)]}
    if fmt == 'ranking' and (cut or re.search(r'\b(ganador|ganadora|mejor|primero)\b', low)):
        img = cut or (cuts or ALL_CUT)[0]
        if re.search(r'\b(ganador|ganadora|mejor|primero)\b', low):
            return {'bg': 'yellow', 'items': [{'type': 'big_reveal', 'text': '#1', 'size': 260, 'y': 380, 'color': 'navy'}, cut_item(img, 1000, 460), {'type': 'confetti', 'y': 600}]}
        name = next((v[2] for v in PROD.values() if img in v[0]), '').upper()
        return {'bg': STRONG[i % len(STRONG)], 'items': text_block(over or ph, 420, 'navy', rnd)[:2] + [cut_item(img, 1050, 440)] + ([{'type': 'pill', 'text': name, 'y': 1360, 'size': 56}] if name else [])}
    # por defecto: alterna tipografía con producto / toma real
    if fmt == 'cartel' or i % 2 == 0 or not (phs or cl):
        bg = STRONG[(i + ctx['seed']) % len(STRONG)]
        items = text_block(over or ph, 640, bg, rnd)
        if cut and fmt != 'cartel': items.append(cut_item(cut))
        elif emo: items.append({'type': 'emoji', 'char': emo, 'y': 1140, 'size': 220, 'bounce': True})
        return {'bg': bg, 'items': items}
    sc = real_bg(i, phs, cl, rnd)
    if sc['bg'].startswith('photo:') and rnd.random() < .5:
        img = sc['bg'][6:]; sc = {'bg': 'cover:' + img}
        if img in CROPS: sc['crop'] = CROPS[img]
        return dict(sc, items=[photo_item(img, rnd), {'type': 'pill', 'text': recortar(txt.capitalize(), 34), 'y': 1340, 'size': 50, 'icon': emo}])
    return dict(sc, items=[{'type': 'pill', 'text': recortar(txt.capitalize(), 34), 'y': 1300, 'size': 54, 'icon': emo}])


def build(spec, words):
    fmt = (spec.get('formato') or 'cartel').lower()
    if fmt not in FORMATOS: fmt = 'cartel'
    rnd = random.Random(spec.get('id', 'x'))
    phs = frases(spec['voice_text']); T = starts(phs, words or [])
    ctx = {'a': assets_for(spec, rnd), 'n': 0, 'seed': rnd.randrange(6), 'last': None}
    keys, cuts, pho, cl = ctx['a']
    scenes = [hook_scene(spec, phs[0], fmt, cuts, pho, cl, rnd)]; ctx['last'] = scenes[0]
    if fmt == 'lista' and re.match(ORD, norm(phs[0].split()[0])): ctx['n'] = 0
    for i, ph in enumerate(phs[1:], 1):
        ctx['t'] = round(max(0.0, T[i] - .05), 2) if words else ph.split()[0]
        sc = body_scene(i, ph, fmt, spec, ctx, rnd)
        if sc is None: continue
        sc['at'] = round(max(0.0, T[i] - .05), 2) if words else ph.split()[0]
        scenes.append(sc); ctx['last'] = sc
    if fmt == 'historia':
        for sc in scenes:
            if not any(it['type'] == 'bars' for it in sc['items']): sc['items'].append({'type': 'bars'})
    if spec.get('estilo'):
        import estilos
        scenes = estilos.skin(spec, scenes, random.Random(spec.get('id', 'x') + spec['estilo']), cl)
    import estilos as _e
    if spec.get('puesta') or (spec.get('puesta') is None and spec.get('estilo') and _e.encendido()):
        import puesta
        scenes = puesta.arrange(spec, scenes, random.Random(spec.get('id', 'x') + str(spec.get('estilo')) + 'puesta'), cl)
    return scenes


if __name__ == '__main__':
    import sys
    s = json.load(open(sys.argv[1])); d = os.path.dirname(os.path.abspath(sys.argv[1]))
    w = json.load(open(f'{d}/words.json')) if os.path.exists(f'{d}/words.json') else None
    s['scenes'] = build(s, w); json.dump(s, open(sys.argv[2] if len(sys.argv) > 2 else sys.argv[1], 'w'), ensure_ascii=False, indent=1)
