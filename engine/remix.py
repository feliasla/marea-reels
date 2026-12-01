"""Variación creativa: arma un spec NUEVO a partir del audio de un video ya hecho.

Mismo audio y subtítulos, otra representación visual:
  - "animado": tipografía cinética + íconos + productos recortados, sin fotos reales
  - "real":    fotos reales distintas a las del original, en otro orden, con carteles de palabras clave
  - "mixto":   alterna animado y real escena por escena
El gancho de pantalla, el orden, los colores y los cierres cambian según la semilla.

Uso: python engine/remix.py library/<id>/spec.json out_spec.json --style animado --seed 7
"""
import sys, os, json, re, random, argparse

KEYMAP = [  # (palabras clave, emoji, producto recortado)
    (('jirafa',), '🦒', 'jir.png'), (('ballena',), '🐳', 'bal.png'), (('parque', 'wild', 'arco', 'básquet', 'basquet'), '🏀', 'par_front.png'),
    (('rip', 'curve', 'tobogán', 'tobogan'), '🛝', 'soak_cut.png'), (('soak', 'splash', 'deslizarse', 'panza'), '💦', 'soak_cut.png'),
    (('mercado', 'libre', 'comprar', 'compraron', 'vendo'), '🛒', None), (('web', 'perfil', 'link'), '👆', None),
    (('calor', 'sol', 'grados', 'verano', 'veranos'), '☀️', None), (('agua', 'pileta', 'piletas', 'mojarse'), '💧', None),
    (('hijo', 'hijos', 'chicos', 'nene', 'nenes'), '🧒', None), (('mentira', 'error', 'falso'), '❌', None),
    (('verdad', 'sí', 'si'), '✅', None), (('secreto', 'nadie', 'significa', 'pista'), '🤫', None),
    (('cero', 'nada'), '0️⃣', None), (('inflar', 'inflador', 'pulmón', 'pulmon'), '🎈', None), (('japón', 'japonesa', 'japon'), '🇯🇵', None),
    (('años', 'año'), '⏳', None), (('cuenta', 'número', 'numero'), '🧮', None), (('pausá', 'pausa', 'pausaste'), '⏸️', None),
]
PHOTOS = ['par_life.jpg', 'rip_life.jpg', 'soak_life.jpg', 'bal_box.jpg', 'par_box.jpg', 'rip_box.jpg']
CROPS = {'bal_box.jpg': [190, 128, 628, 370], 'par_box.jpg': [225, 120, 630, 330], 'rip_box.jpg': [215, 150, 640, 400]}
CUTOUTS = ['jir.png', 'jir_top.png', 'bal.png', 'bal2.png', 'par_front.png', 'soak_cut.png']
BGS = ['navy', 'red', 'yellow', 'dark', 'teal', 'plum']
STOP = set('el la los las un una unos unas de del al a y o que en con por para es son se su sus lo le les tu te mi me ya más mas muy como pero si no qué cuál'.split())
HOOK_TAGS = ['Esperá el final', 'Mirá esto', 'Nadie lo dice', 'Guardalo', 'Ojo con esto', 'Pará de scrollear']

def norm(w): return re.sub(r'[^\wáéíóúñü]', '', w.lower())

def phrases(voice):
    parts = re.split(r'(?<=[.?!:])\s+', voice.strip())
    out = []
    for p in parts:
        if len(p.split()) > 14:  # partir frases largas en la coma
            sub = re.split(r'(?<=,)\s+', p); out.extend(s for s in sub if s)
        elif p: out.append(p)
    return out

def keywords(ph, k=3):
    ws = [w.strip('¿?¡!.,:;"“”') for w in ph.split()]
    nums = [w for w in ws if re.search(r'\d', w)]
    cand = [w for w in ws if norm(w) and norm(w) not in STOP]
    cand.sort(key=lambda w: -len(w))
    pick = nums[:1] + [w for w in cand if w not in nums][:k - len(nums[:1])]
    order = [w for w in ws if w in pick]
    return ' '.join(dict.fromkeys(order)).upper()[:26]

FILL = set('y pero entonces así que bueno o sea'.split())
def lines_of(ph, maxw=7, width=13):
    ws = [w.strip('"“”') for w in ph.split()]
    while ws and norm(ws[0]) in FILL: ws = ws[1:]
    ws = ws[:maxw]
    if len(ph.split()) > maxw: ws[-1] = ws[-1].rstrip('.,:;') + '…'
    out, cur = [], ''
    for w in ws:
        if cur and len(cur) + 1 + len(w) > width: out.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    if cur: out.append(cur)
    return [l.upper() for l in out[:3]]

def text_block(ph, y0, bg, rnd):
    ls = lines_of(ph); n = len(ls); mx = max(len(l) for l in ls)
    size = max(64, min(124, int(930 / (0.68 * mx))))
    gap = int(size * 1.22); y = y0 - gap * (n - 1) / 2
    longest = max(range(n), key=lambda i: max(len(norm(w)) for w in ls[i].split()))
    base = 'navy' if bg == 'yellow' else 'white'
    items = []
    for i, l in enumerate(ls):
        it = {'type': 'text', 'text': l, 'y': int(y + i * gap), 'size': size, 'color': base}
        if i == longest:
            it.update({'color': 'navy', 'box': True, 'boxcolor': 'white' if bg == 'yellow' else 'yellow'})
        items.append(it)
    return items

def match(ph):
    t = ' ' + ' '.join(norm(w) for w in ph.split()) + ' '
    for keys, emo, img in KEYMAP:
        if any(f' {k} ' in t for k in keys): return emo, img
    return None, None

def first_word(ph):
    for w in ph.split():
        if norm(w): return w.strip('"“”')
    return ph.split()[0]

def starts(phs, words):
    # tiempo de inicio de cada frase, contando palabras (no buscando texto, que se repite)
    out, k = [], 0
    for ph in phs:
        out.append(words[min(k, len(words) - 1)][1] if words else 0.0); k += len(ph.split())
    return out

def build(spec, style, seed, words=None):
    rnd = random.Random(seed)
    voice = spec['voice_text']; phs = phrases(voice); T = starts(phs, words or [])
    photos = PHOTOS[:]; rnd.shuffle(photos)
    used_orig = {it.get('img') for sc in spec.get('scenes', []) for it in sc.get('items', [])} | {sc.get('bg', '')[6:] for sc in spec.get('scenes', [])}
    photos.sort(key=lambda p: p in used_orig)  # primero fotos que el original NO usó
    bgs = BGS[:]; rnd.shuffle(bgs)
    scenes = []
    for i, ph in enumerate(phs):
        at = 0 if i == 0 else (round(max(0.0, T[i] - .05), 2) if words else first_word(ph))
        kw = keywords(ph); emo, cut = match(ph)
        mode = style if style != 'mixto' else ('animado' if i % 2 == rnd.randint(0, 1) else 'real')
        items = []
        if i == 0:  # gancho de pantalla nuevo: palabras clave de la primera frase, enormes
            b0 = bgs[0] if bgs[0] != 'yellow' else 'navy'
            items += text_block(ph, 620, b0, rnd)
            if emo: items.append({'type': 'emoji', 'char': emo, 'y': 1130, 'size': 220, 'bounce': True})
            items.append({'type': 'pill', 'text': rnd.choice(HOOK_TAGS), 'y': 230, 'size': 46})
            sc = {'at': at, 'bg': b0, 'items': items}
            if spec.get('_tag'): pass
            scenes.append(sc); continue
        if re.search(r'\b(mercado|web)\b', ph.lower()):
            scenes.append({'at': at, 'bg': 'photo:' + photos[i % len(photos)], 'items': [{'type': 'mlweb', 'y': 560}]}); continue
        if mode == 'animado':
            bg = bgs[i % len(bgs)]
            col = 'navy' if bg == 'yellow' else 'white'
            items += text_block(ph, 560, bg, rnd)
            if cut: items.append({'type': 'cutout', 'img': cut, 'cy': 1110, 'h': 360, 'panel_h': 520})
            elif emo: items.append({'type': 'emoji', 'char': emo, 'y': 1120, 'size': 240, 'bounce': True})
            else: items.append({'type': 'emoji', 'char': rnd.choice(['💦', '👀', '✨', '🤔', '🔥']), 'y': 1120, 'size': 200, 'bounce': True})
            num = re.search(r'\b\d[\d.]*\b', ph)
            if num and not cut:
                items = [{'type': 'big_reveal', 'text': num.group(0), 'size': 360, 'y': 700}] + text_block(ph, 1150, bg, rnd)[:2]
            scenes.append({'at': at, 'bg': bg, 'items': items})
        else:
            img = photos[i % len(photos)]
            it = {'type': 'photo', 'img': img, 'cy': 760, 'h': 860, 'from': rnd.choice(['right', 'zoom'])}
            if img in CROPS: it['crop'] = CROPS[img]
            short = ' '.join(lines_of(ph, maxw=5, width=30)).capitalize()
            items += [it, {'type': 'pill', 'text': short, 'y': 1340, 'size': 52 if len(short) < 24 else 44, 'icon': emo}]
            sc = {'at': at, 'bg': 'cover:' + img, 'items': items}
            if img in CROPS: sc['crop'] = CROPS[img]
            scenes.append(sc)
    out = {k: v for k, v in spec.items() if k not in ('scenes',)}
    out['scenes'] = scenes; out['remix_of'] = spec.get('id'); out['remix_style'] = style
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('out'); ap.add_argument('--style', default='animado'); ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args(); spec = json.load(open(a.spec))
    wp = os.path.join(os.path.dirname(os.path.abspath(a.spec)), spec.get('words', 'words.json'))
    words = json.load(open(wp)) if os.path.exists(wp) else None
    json.dump(build(spec, a.style, a.seed, words), open(a.out, 'w'), ensure_ascii=False, indent=1); print(a.out)
