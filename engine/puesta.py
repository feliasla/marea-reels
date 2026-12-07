"""Puesta en escena: CÓMO se cuenta cada escena (además del estilo, que es el "look").

Por video:  apertura (los primeros ~1,2 s), ritmo (cortes/cámara) y lugar de los subtítulos.
Por escena: composición (dónde va el texto, el producto, qué se muestra) + movimiento de cámara.
Cada video usa al menos 4 composiciones distintas y nunca dos seguidas iguales.

Composiciones:
  centro    texto arriba, producto abajo (la de siempre)
  abajo     producto arriba, texto abajo; subtítulos arriba
  lateral   texto alineado a la izquierda, producto chico a la derecha
  detras    texto gigante DETRÁS del producto (efecto profundidad)
  palabra   una palabra por vez, gigante, sincronizada con la voz
  flecha    foto/toma real a pantalla completa + círculo y flecha dibujados a mano señalando el producto
  split     mitad foto real, mitad bloque de color con el texto
  grilla    4 fotos reales que aparecen de a una + frase al centro
  zoom      foto real con zoom fuerte de cámara, casi sin texto
  pip       toma real de fondo + foto del producto en un recuadro chico
  sintexto  solo producto + cámara (los subtítulos cuentan)
  tarjetas  fotos reales como tarjetas que se deslizan una tras otra
Aperturas: slam, zoomout, blur, pausa, flash, escrito
Ritmo: rapido (cortes y saltos de cámara cada ~1 s), medio, lento (cámara suave, sin golpes)
"""
import os, json, math, random, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from lib import W, H, FPS, NAVY, YEL, WHITE, INK, GRN, RED, A, ROOT, text_img, emoji, paste, rrect, pill, prog, eo, eio, back, lerp, clamp, asset

LAYOUTS = ['centro', 'abajo', 'lateral', 'detras', 'palabra', 'flecha', 'split', 'grilla', 'zoom', 'pip', 'sintexto', 'tarjetas']
APERTURAS = ['slam', 'zoomout', 'blur', 'pausa', 'flash', 'escrito']
RITMOS = ['rapido', 'medio', 'lento']
PREF = {  # composiciones que mejor le quedan a cada estilo (se suman a las generales)
 'ugc': ['flecha', 'pip', 'zoom', 'abajo', 'sintexto'], 'vhs': ['zoom', 'flecha', 'pip', 'abajo'], 'tv': ['abajo', 'pip', 'split', 'grilla'],
 'premium': ['lateral', 'split', 'detras', 'sintexto'], 'minimal': ['palabra', 'detras', 'lateral', 'abajo'], 'collage': ['grilla', 'tarjetas', 'detras', 'flecha'],
 'album': ['tarjetas', 'grilla', 'lateral'], 'bauhaus': ['lateral', 'split', 'detras', 'palabra'], 'circular': ['detras', 'grilla', 'palabra', 'abajo'],
 'ia': ['detras', 'palabra', 'sintexto', 'abajo'], 'cartoon': ['abajo', 'detras', 'palabra', 'sintexto'], 'neon': ['palabra', 'detras', 'split', 'zoom'],
 'recorte': ['detras', 'lateral', 'grilla', 'palabra'], 'pantalla': ['abajo', 'lateral', 'grilla'], 'clasico': ['flecha', 'palabra', 'abajo', 'detras'],
}
SPECIAL = {'bubble', 'check', 'vs', 'ticker', 'search', 'mlweb', 'slot', 'headline', 'lower3'}   # escenas de formato: no se reacomodan
CAMS = {'rapido': ['punch', 'whip', 'shake', 'push'], 'medio': ['push', 'drift', 'punch', 'pull'], 'lento': ['drift', 'push', 'pull', 'tilt']}


def fotos(spec):
    """Fotos REALES del producto del video: las de catálogo + cuadros de las tomas reales de ese producto. Nunca de otro modelo."""
    from compose import PROD, ALL_PH, clips
    p = (spec.get('producto') or 'todos').lower(); ks = [k for k in PROD if k in p]
    todos = not ks; ks = ks or list(PROD)
    out = [c for k in ks for c in PROD[k][1]]
    out += [f'clips/fotos/{c["file"][:-4]}.jpg' for c in clips() if c.get('foto_ok', True) and (todos or (set(ks) & set(c.get('tags', [])) and ('combo' not in c.get('tags', []) or 'combo' in p))) and os.path.exists(f'{A}/clips/fotos/{c["file"][:-4]}.jpg')]
    r = random.Random(spec.get('id', '')); r.shuffle(out)
    return out or (ALL_PH if todos else recortes(spec))


def recortes(spec):
    from compose import PROD, ALL_CUT
    p = (spec.get('producto') or 'todos').lower(); ks = [k for k in PROD if k in p] or list(PROD)
    return [c for k in ks for c in PROD[k][0]] or ALL_CUT


def resenas(spec):
    """Reseñas reales (state/resenas.json) del producto del video. Sin reseñas, la composición 'resena' no se usa."""
    try: R = json.load(open(f'{ROOT}/state/resenas.json')).get('resenas', [])
    except Exception: return []
    p = (spec.get('producto') or '').lower()
    mine = [r for r in R if (r.get('producto') or '').lower().split()[0] in p] if p and p != 'todos' else R
    return mine or ([] if p and p != 'todos' else R)


def _txt(sc):
    return [it for it in sc['items'] if it['type'] == 'text']


def _frase(sc):
    return ' '.join(it['text'] for it in _txt(sc)) or next((it.get('text', '') for it in sc['items'] if it['type'] == 'pill'), '')


def arrange(spec, scenes, rnd, clips=()):
    """Reparte composiciones, cámaras, apertura y ritmo. Devuelve escenas nuevas y anota en spec qué se usó."""
    est = spec.get('estilo') or 'clasico'
    ritmo = spec.get('ritmo') or rnd.choice(RITMOS); spec['ritmo'] = ritmo
    ap = spec.get('apertura') or rnd.choice(APERTURAS); spec['apertura'] = ap
    pool = PREF.get(est, []) * 2 + LAYOUTS
    usados = []
    cuts, phs = recortes(spec), fotos(spec)
    rv = resenas(spec); rv_used = False
    for i, sc in enumerate(scenes):
        sc['cam'] = rnd.choice(CAMS[ritmo]) if i else ('pull' if ap == 'zoomout' else 'punch')
        if ritmo == 'rapido': sc['jump'] = True
        if i == 0 or i == len(scenes) - 1 or any(it['type'] in SPECIAL for it in sc['items']) or any(it['type'] in ('stamp', 'big_reveal') or 'at' in it for it in sc['items']):
            usados.append('formato'); continue
        prev = usados[-1] if usados else None
        cand = [l for l in pool if l != prev]
        if len(set(usados[-3:])) < 3: cand = [l for l in cand if l not in usados[-3:]] or cand
        lay = rnd.choice(cand)
        if rv and not rv_used and rnd.random() < .45: lay = 'resena'; rv_used = True
        usados.append(lay)
        aplicar(lay, sc, spec, rnd, i, cuts, phs, clips)
        sc['layout'] = lay
    # apertura
    s0 = scenes[0]
    if ap == 'blur': s0['blur_in'] = True
    elif ap == 'pausa': s0['items'].append({'type': 'pausa', 'at': 0})
    elif ap == 'flash': s0['items'].append({'type': 'flashin', 'at': 0})
    elif ap == 'slam':
        for it in s0['items']:
            if it['type'] in ('cutout',): it['slam'] = True
        s0['items'].append({'type': 'flashin', 'at': 0, 'soft': True})
    elif ap == 'escrito': s0['items'].append({'type': 'escrito', 'at': 0, 'text': (spec.get('gancho') or _frase(s0) or '').upper()[:40]})
    # recursos de retención (algunos videos)
    if rnd.random() < .5: scenes[0]['items'].append({'type': 'barra', 'at': 0, 'keep': True})
    if spec.get('formato') in ('lista', 'quiz', 'ranking', 'mito', 'dato') and rnd.random() < .6:
        scenes[0]['items'].append({'type': 'loop', 'at': 1.2, 'text': rnd.choice(['Mirá hasta el final 👀', 'La última es la mejor', 'Esperá la respuesta'])})
    spec['composiciones'] = [u for u in usados if u != 'formato']
    return scenes


def aplicar(lay, sc, spec, rnd, i, cuts, phs, clips):
    T = _txt(sc); frase = _frase(sc)
    import re as _re
    frase = _re.sub(r'^(uno|dos|tres|cuatro|cinco|primero|segundo|tercero|último|ultimo)\W*\s*', '', frase, flags=_re.I) or frase
    prod = next((it for it in sc['items'] if it['type'] in ('cutout', 'photo')), None)
    others = [it for it in sc['items'] if it not in T and it is not prod and it['type'] not in ('emoji',)]
    real_bg = sc.get('bg', '').startswith(('photo:', 'clip:', 'cover:'))
    def cut_item(cy, h, cx=W / 2): return {'type': 'cutout', 'img': (prod or {}).get('img') if (prod or {}).get('type') == 'cutout' else cuts[i % len(cuts)], 'cy': cy, 'h': h, 'cx': cx, 'frame': 'sticker', 'panel_h': 0}
    def lines(y0, size, step, align=None, x=None):
        out = []
        from remix import lines_of
        for k, l in enumerate(lines_of(frase, maxw=12, width=16 if align else 20)[:4]):
            it = {'type': 'text', 'text': l, 'y': y0 + k * step, 'size': size, 'color': 'white'}
            if align: it.update(align='left', x=x)
            out.append(it)
        return out
    if lay == 'resena':
        r = resenas(spec); r = r[(i * 3 + len(frase)) % len(r)]
        sc['items'] = [x for x in others if x['type'] not in ('cutout', 'photo', 'pill')] + [{'type': 'resena', 'estrellas': r['estrellas'], 'titulo': r.get('titulo', ''), 'texto': r['texto']}]
        return
    if lay == 'centro' or not frase and lay in ('abajo', 'lateral', 'detras', 'palabra', 'split'):
        return
    if lay == 'abajo':
        sc['items'] = others + ([dict(prod, cy=620)] if prod else [cut_item(620, 520)]) + lines(1150, 84, 96); sc['cap_y'] = 300
    elif lay == 'lateral':
        sc['items'] = others + [cut_item(1180, 380, W * .7)] + lines(560, 78, 92, 'left', 70)
    elif lay == 'detras':
        from remix import keywords
        kw = [w for w in keywords(frase, 2).split() if len(w) > 2][:2] or frase.split()[:2]
        big = [{'type': 'text', 'text': w.upper(), 'y': 640 + k * 250, 'size': 220, 'color': 'white', 'behind': True} for k, w in enumerate(kw)]
        sc['items'] = big + others + [cut_item(1000, 640)]
    elif lay == 'palabra':
        sc['items'] = others + [{'type': 'kinetic', 'n': len(frase.split())}] + ([cut_item(1250, 300)] if rnd.random() < .4 else [])
    elif lay == 'flecha':
        if not real_bg:
            if clips: c = clips[(i * 7) % len(clips)]; sc['bg'] = f'clip:{c["file"]}@{round(rnd.uniform(0, max(0, c.get("dur", 3) - 3)), 2)}'; sc['dim'] = .1
            else: sc['bg'] = 'photo:' + phs[i % len(phs)]
        sc['items'] = [x for x in others if x['type'] not in ('cutout', 'photo')] + [{'type': 'anotar', 'x': rnd.choice([380, 540, 700]), 'y': rnd.choice([820, 950, 1050]), 'text': ' '.join(frase.split()[:4])}]
    elif lay == 'split':
        sc['items'] = others + [{'type': 'mitad', 'img': phs[i % len(phs)], 'color': rnd.choice(['navy', 'orange', 'sky', 'cream'])}] + lines(1120, 74, 88); sc['cap_y'] = 1640
    elif lay == 'grilla':
        g = (phs * 4)[i % len(phs): i % len(phs) + 4] if len(phs) >= 2 else (phs + recortes(spec) * 4)[:4]
        sc['items'] = others + [{'type': 'grilla', 'imgs': g}, {'type': 'pill', 'text': ' '.join(frase.split()[:5]), 'y': 960, 'size': 52}]
    elif lay == 'zoom':
        if not real_bg: sc['bg'] = 'photo:' + phs[i % len(phs)]
        sc['cam'] = 'zoomfuerte'; sc['items'] = others + [{'type': 'pill', 'text': ' '.join(frase.split()[:5]), 'y': 300, 'size': 54}]
    elif lay == 'pip':
        if not real_bg and clips: c = clips[(i * 5) % len(clips)]; sc['bg'] = f'clip:{c["file"]}@0'; sc['dim'] = .15
        elif not real_bg: sc['bg'] = 'photo:' + phs[(i + 1) % len(phs)]
        sc['items'] = others + [{'type': 'pip', 'img': phs[i % len(phs)]}, {'type': 'pill', 'text': ' '.join(frase.split()[:5]), 'y': 1340, 'size': 50}]
    elif lay == 'sintexto':
        sc['items'] = others + ([dict(prod, cy=880)] if prod else [cut_item(880, 680)]); sc['cam'] = 'orbit'; sc['cap_y'] = 1500
    elif lay == 'tarjetas':
        sc['items'] = others + [{'type': 'tarjetas', 'imgs': (phs * 3)[:3]}, {'type': 'pill', 'text': ' '.join(frase.split()[:5]), 'y': 1380, 'size': 50}]


# ---------------------------------------------------------------- render
@functools.lru_cache(64)
def _photo(name, w, h, r=30):
    from rr import card_img
    return card_img(name, w, h, None, r=r, border=8)


def draw(fr, t, it, V):
    ty = it['type']; st, en = it['_st'], it['_en']; p = prog(t, st, .3); q = 1 - prog(t, en - .1, .15)
    if ty == 'kinetic':
        ws = [w for w in V['_words'] if st - .05 <= w[1] < en - .02][:it.get('n', 20)]
        cur = next((w for w in reversed(ws) if w[1] - .02 <= t), None)
        if cur:
            k = ws.index(cur); pw = prog(t, cur[1] - .02, .12)
            S = V.get('_S'); sn = V.get('_sn')
            if S:
                import estilos; im = estilos.text_img(cur[0].strip('.,;:!?¿¡'), 200, sn, 'light', k)
            else:
                im = text_img(cur[0].strip('.,;:!?¿¡').upper(), 200, 'Black', YEL if k % 3 == 2 else WHITE)
            if im.width > W - 80: im = im.resize((W - 80, int(im.height * (W - 80) / im.width)))
            paste(fr, im, W / 2, 820 + (k % 2) * 40, scale=lerp(1.5, 1, eo(pw)), rot=(-3 if k % 2 else 3) * (1 - eo(pw)))
    elif ty == 'anotar':
        x, y = it['x'], it['y']; pc = eo(prog(t, st + .15, .45)); d = ImageDraw.Draw(fr)
        r = 230; pts = [(x + r * math.cos(a) * (1 + .05 * math.sin(a * 3)), y + r * .8 * math.sin(a)) for a in np.linspace(-1.2, -1.2 + 2 * math.pi * 1.05 * pc, 60)]
        if len(pts) > 1: d.line(pts, fill=(230, 30, 40), width=14, joint='curve')
        pa = eo(prog(t, st + .5, .35))
        if pa > 0:
            ax, ay = x - 60, y - r * .8 - 40; bx, by = lerp(ax, 160, pa), lerp(ay, 330, pa)
            d.line([(ax, ay), (bx, by)], fill=(230, 30, 40), width=12)
            if pa > .9: d.polygon([(ax, ay), (ax - 34, ay - 50), (ax + 30, ay - 40)], fill=(230, 30, 40))
            lab = text_img(it['text'].upper(), 58, 'Black', WHITE); bx2 = rrect(lab.width + 40, lab.height + 18, 18, (230, 30, 40), 0)
            paste(fr, bx2, max(bx2.width / 2 + 30, 160), 300, alpha=pa * q); paste(fr, lab, max(bx2.width / 2 + 30, 160), 298, alpha=pa * q)
    elif ty == 'mitad':
        c = {'navy': NAVY, 'orange': (255, 122, 26), 'sky': (120, 200, 245), 'cream': (246, 240, 228)}[it['color']]
        hh = int(H * .52); y0 = int(H - hh * eo(prog(t, st, .35)))
        fr.alpha_composite(Image.new('RGBA', (W, H - y0), c + (255,)), (0, y0))
        ph = _photo(it['img'], W - 80, int(H * .46) - 60)
        paste(fr, ph, W / 2 - 1200 * (1 - eo(prog(t, st, .4))), H * .25)
    elif ty == 'grilla':
        imgs = it['imgs']; cw, ch = 470, 600
        for k, im in enumerate(imgs[:4]):
            pk = prog(t, st + k * .18, .3)
            if pk <= 0: continue
            cx = W / 2 + (-1 if k % 2 == 0 else 1) * 250; cy = 600 + (k // 2) * 680
            paste(fr, _photo(im, cw, ch), cx, cy, scale=lerp(.5, 1, back(pk)), rot=(-3 + 2 * k) * (1 - eo(pk)), alpha=q)
    elif ty == 'pip':
        pk = prog(t, st + .2, .35); ph = _photo(it['img'], 420, 520, 26)
        paste(fr, ph, W - 270 + 500 * (1 - eo(pk)), 520 + math.sin(t * 1.5) * 8, rot=4, alpha=q)
    elif ty == 'tarjetas':
        imgs = it['imgs']; n = len(imgs); dur = max(.6, (en - st) / n)
        for k in reversed(range(n)):
            a = st + k * dur; pk = prog(t, a + dur * .7, .3)
            if t > a + dur + .3 and k < n - 1: continue
            off = (k - min(n - 1, int((t - st) / dur)))
            if off < 0: continue
            paste(fr, _photo(imgs[k], 860, 1000), W / 2 - 1400 * eio(pk) + off * 30, 820 + off * 40, rot=(-14 * eio(pk)) + off * 2, scale=1 - off * .05, alpha=q)
    elif ty == 'resena':   # reseña REAL de Mercado Libre, texto tal cual (acortado con … si es larga)
        from remix import lines_of
        import textwrap
        txt = it['texto'] if len(it['texto']) <= 170 else it['texto'][:167].rsplit(' ', 1)[0] + '…'
        ls = textwrap.wrap(f'“{txt}”', 30)[:6]; hh = 250 + 70 * len(ls)
        card = rrect(940, hh, 36, WHITE, 26).copy(); d = ImageDraw.Draw(card)
        for k in range(5):
            cx = 120 + k * 64; cy = 120; c = (255, 184, 0) if k < int(it['estrellas']) else (220, 220, 220)
            d.polygon([(cx + 28 * math.cos(a * math.pi / 5 - math.pi / 2) * (1 if a % 2 == 0 else .45), cy + 28 * math.sin(a * math.pi / 5 - math.pi / 2) * (1 if a % 2 == 0 else .45)) for a in range(10)], fill=c)
        y = 175
        for l in ls:
            card.alpha_composite(text_img(l, 46, 'Bold', INK), (95, y)); y += 66
        card.alpha_composite(text_img('Opinión real de un comprador · Mercado Libre', 30, 'Bold', (120, 125, 135)), (95, y + 12))
        paste(fr, card, W / 2, 840, scale=lerp(.7, 1, back(p)), rot=-2 * (1 - eo(p)), alpha=q)
    elif ty == 'pausa':
        if t < st + 1.0:
            a = 1 - prog(t, st + .8, .2)
            fr.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, int(110 * a))))
            for dx in (-60, 60): paste(fr, rrect(70, 240, 18, WHITE, 0), W / 2 + dx, 760, alpha=a)
            lab = text_img('PARÁ UN SEGUNDO', 76, 'Black', WHITE); paste(fr, lab, W / 2, 1000, scale=lerp(1.3, 1, eo(prog(t, st, .2))), alpha=a)
    elif ty == 'flashin':
        pa = prog(t, st, .25 if not it.get('soft') else .18)
        if pa < 1: fr.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int((150 if it.get('soft') else 240) * (1 - pa)))))
    elif ty == 'escrito':
        if t < st + 1.1:
            a = 1 - prog(t, st + .95, .15); fr.alpha_composite(Image.new('RGBA', (W, H), (8, 10, 16, int(255 * a))))
            n = int(len(it['text']) * clamp((t - st) / .75)); from remix import lines_of
            for k, l in enumerate(lines_of(it['text'][:n] or ' ', maxw=4, width=14)[:4]):
                im = text_img(l, 96, 'Black', WHITE); paste(fr, im, W / 2, 760 + k * 120, alpha=a)
    elif ty == 'barra':
        D = V.get('_D', 30); w = int(W * clamp(t / max(1, D)))
        fr.alpha_composite(Image.new('RGBA', (W, 14), (0, 0, 0, 90)), (0, 0)); fr.alpha_composite(Image.new('RGBA', (max(1, w), 14), (255, 122, 26, 255)), (0, 0))
    elif ty == 'loop':
        if st <= t < st + 2.2:
            pk = prog(t, st, .3); a = 1 - prog(t, st + 1.9, .3)
            p_ = pill(it['text'], 46, INK, YEL); paste(fr, p_, W / 2, 230, scale=lerp(.4, 1, back(pk)), rot=-3, alpha=a)


def camera(fr, t, sc, V):
    """Movimiento de cámara sobre el cuadro de la escena."""
    cam = sc.get('cam'); st, en = sc['_st'], sc['_en']; u = clamp((t - st) / max(.3, en - st)); z, dx, dy, rot = 1.0, 0, 0, 0
    if cam == 'push': z = 1 + .07 * eio(u)
    elif cam == 'pull': z = lerp(1.9 if t < 1.5 and st == 0 else 1.12, 1, eo(clamp((t - st) / (0.9 if st == 0 else max(.3, en - st)))))
    elif cam == 'zoomfuerte': z = 1 + .35 * eio(u)
    elif cam == 'drift': dx = lerp(-30, 30, u); z = 1.06
    elif cam == 'tilt': rot = lerp(-2, 2, u); z = 1.08
    elif cam == 'orbit': rot = math.sin((t - st) * 1.2) * 2.5; z = 1.06 + .04 * u
    elif cam == 'punch': z = 1 + .12 * (1 - eo(prog(t, st, .25)))
    elif cam == 'whip': dx = -W * .6 * (1 - eo(prog(t, st, .22)))
    elif cam == 'shake': z = 1.04; dx = math.sin(t * 60) * 10 * (1 - prog(t, st, .4)); dy = math.cos(t * 50) * 10 * (1 - prog(t, st, .4))
    if sc.get('jump') and t > (st + en) / 2: z *= 1.1
    if abs(z - 1) < .003 and not dx and not dy and not rot: out = fr
    else:
        im = fr
        if rot: im = im.rotate(rot, resample=Image.BILINEAR)
        if z != 1:
            cw, ch = int(W / z), int(H / z); x0 = int((W - cw) / 2 - dx / z); y0 = int((H - ch) / 2 - dy / z)
            x0 = max(0, min(W - cw, x0)); y0 = max(0, min(H - ch, y0))
            im = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)
        elif dx or dy:
            o = Image.new('RGBA', (W, H), (0, 0, 0, 255)); o.alpha_composite(im, (int(max(0, dx)), int(max(0, dy)))) if dx >= 0 and dy >= 0 else o.paste(im, (int(dx), int(dy))); im = o
        out = im
    if sc.get('blur_in') and t < st + .8:
        out = out.filter(ImageFilter.GaussianBlur(28 * (1 - eo(prog(t, st, .8)))))
    return out
