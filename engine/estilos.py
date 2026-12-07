"""Estilos visuales de los reels. Cada video lleva uno (campo "estilo" del spec) y se rotan parejo para comparar.

REGLA FIJA: la pileta es siempre la foto o el video REAL (assets/*.png|jpg, assets/clips). Lo generado con IA
(assets/bg/ia, assets/bg/cartoon, assets/bg/personajes) va solo de fondo, gráfico o personaje.

Dos partes:
  skin(spec, scenes, rnd)   -> en compose: cambia fondos, marcos de fotos y suma decorados según el estilo
  render: text_img / photo / sticker / bg / draw / captions / post / transition -> los llama render.py
"""
import os, json, math, random, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from lib import W, H, FPS, NAVY, YEL, WHITE, INK, GRN, RED, A, ROOT, text_img as mont_img, emoji, paste, rrect, pill, prog, eo, eio, back, lerp, clamp, asset

F = f'{ROOT}/fonts'
FONTS = {'anton': 'Anton-Regular.ttf', 'play': 'PlayfairDisplay.ttf', 'vt': 'VT323-Regular.ttf', 'fred': 'Fredoka.ttf', 'marker': 'PermanentMarker-Regular.ttf',
         'mono': 'SpaceMono-Bold.ttf', 'bebas': 'BebasNeue-Regular.ttf', 'caveat': 'Caveat.ttf', 'mont': 'Montserrat.ttf'}
ORANGE = (255, 122, 26); SKYB = (120, 200, 245); CREAM = (246, 240, 228); BLK = (17, 17, 17)
BH = [(222, 56, 43), (247, 196, 38), (32, 86, 168), (17, 17, 17)]          # bauhaus

# ---------------------------------------------------------------- catálogo
STYLES = {
 'ia':        dict(nombre='IA surrealista', bg='ia', foto='sticker', txt='shadow', font='mont', cap='default', post='grain'),
 'ugc':       dict(nombre='Real / UGC', bg='clip', foto='full', txt='tiktok', font='mont', cap='tiktok'),
 'cartoon':   dict(nombre='Animado 3D infantil', bg='cartoon', foto='sticker', txt='outline', font='fred', cap='cartoon', personajes=True),
 'collage':   dict(nombre='Collage / glitch', bg='paper', foto='polaroid', txt='ransom', font='marker', cap='ransom', post='glitch', deco='collage'),
 'premium':   dict(nombre='Premium de marca', bg='premium', foto='card', txt='serif', font='play', cap='premium', no_emoji=True, trans='fade', deco='premium'),
 'recorte':   dict(nombre='Recortes reales', bg='solid', foto='sticker', txt='block', font='anton', cap='default'),
 'circular':  dict(nombre='Todo circular', bg='circles', foto='circle', txt='badge', font='fred', cap='round', trans='circle'),
 'bauhaus':   dict(nombre='Bauhaus / geométrico', bg='bauhaus', foto='circle', txt='bauhaus', font='bebas', cap='bauhaus', no_emoji=True),
 'minimal':   dict(nombre='Minimalista tipográfico', bg='mono', foto='none', txt='huge', font='anton', cap='minimal', no_emoji=True),
 'tv':        dict(nombre='Noticiero / TV', bg='tv', foto='tv', txt='tv', font='bebas', cap='tv', deco='tv'),
 'pantalla':  dict(nombre='Captura de pantalla', bg='ui', foto='gallery', txt='ui', font='mont', cap='ui', deco='pantalla'),
 'vhs':       dict(nombre='Retro VHS 90s', bg='retro', foto='full', txt='vhs', font='vt', cap='vhs', post='vhs', trans='vhs'),
 'album':     dict(nombre='Álbum de fotos', bg='cork', foto='polaroid', txt='hand', font='caveat', cap='hand'),
 'neon':      dict(nombre='Neón de verano', bg='neon', foto='neon', txt='neon', font='bebas', cap='neon', post='glow'),
}


def ACTIVOS():
    """Estilos que entran en la rotación ('clasico' = el look de siempre, sirve de referencia)."""
    v = os.environ.get('ESTILOS')
    return [s for s in (v.split(',') if v else ['clasico'] + list(STYLES)) if s in STYLES or s == 'clasico']


def encendido():
    return bool((J(f'{ROOT}/config/estilos.json', {}) or {}).get('activo'))


def get(name):
    return STYLES.get(name or '', None)


@functools.lru_cache(None)
def fnt(key, size):
    f = ImageFont.truetype(f'{F}/{FONTS[key]}', size)
    for w in ('Bold', 'SemiBold'):
        try: f.set_variation_by_name(w); break
        except Exception: pass
    if key == 'mont':
        try: f.set_variation_by_name('Black')
        except Exception: pass
    return f


def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


@functools.lru_cache(1)
def bgindex():
    idx = J(f'{A}/bg/index.json', []) or []
    return {g: [x['file'] for x in idx if x['grupo'] == g and os.path.exists(f'{A}/bg/{x["file"]}')] for g in ('ia', 'cartoon', 'personajes')}


# ---------------------------------------------------------------- compose: skin
TEXT_BG = {'navy', 'red', 'dark', 'plum', 'teal', 'yellow', 'night'}


def skin(spec, scenes, rnd, clips=()):
    S = get(spec.get('estilo'))
    if not S: return scenes
    k = spec['estilo']; pal = rnd.randrange(1000)
    ai = list(bgindex().get('ia', [])); cart = list(bgindex().get('cartoon', [])); pers = list(bgindex().get('personajes', []))
    rnd.shuffle(ai); rnd.shuffle(cart); rnd.shuffle(pers)
    for i, sc in enumerate(scenes):
        b = sc.get('bg', 'navy'); real = b.startswith(('photo:', 'clip:', 'cover:'))
        img = b.split(':', 1)[1].split('@')[0] if b.startswith(('photo:', 'cover:')) else None
        # 1) fondos
        if S['bg'] == 'clip':
            if not real and clips:
                c = clips[(i + pal) % len(clips)]; sc['bg'] = f'clip:{c["file"]}@{round(rnd.uniform(0, max(0, c.get("dur", 3) - 3)), 2)}'; sc['dim'] = .35
        elif S['bg'] in ('ia', 'cartoon'):
            pool = ai if S['bg'] == 'ia' else cart
            if pool and (not real or img):
                sc['bg'] = f'img:bg/{pool[i % len(pool)]}'
                if img: sc['items'].insert(0, _foto_item(img, S, rnd, i))
            elif not real: sc['bg'] = 'solid:%d' % (pal + i)
        elif S['bg'] in ('retro',):
            if not real: sc['bg'] = 'retro'
        elif S['bg'] == 'tv':
            if real and img: sc['bg'] = 'tv'; sc['items'].insert(0, _foto_item(img, S, rnd, i))
            elif not real: sc['bg'] = 'tv'
        else:  # fondos dibujados: la foto real pasa a ser un ítem enmarcado
            sc['bg'] = f'{S["bg"]}:{pal + i}'
            if b.startswith('clip:'):
                img = _foto_de(spec, i)
                if img and S['foto'] == 'none': sc['items'].insert(0, {'type': 'cutout', 'img': _recorte_de(spec, i), 'cy': 1080, 'h': 460, 'frame': 'sticker'})
            if img and S['foto'] != 'none':
                sc['items'].insert(0, _foto_item(img, S, rnd, i) if img.endswith('.jpg') else {'type': 'cutout', 'img': img, 'cy': 980, 'h': 520, 'frame': 'sticker'})
        sc.pop('vignette', None) if S['bg'] in ('premium', 'ui', 'mono', 'solid', 'bauhaus', 'circles') else None
        # 2) ítems
        out = []
        for it in sc.get('items', []):
            if S.get('no_emoji') and it['type'] == 'emoji': continue
            if S['foto'] == 'none' and it['type'] in ('cutout', 'photo') and i not in (0, len(scenes) - 1): continue
            if it['type'] == 'cutout': it['frame'] = 'sticker'
            if it['type'] == 'photo': it['frame'] = S['foto']
            if it['type'] == 'check' and k in ('premium', 'pantalla', 'collage', 'bauhaus', 'minimal'): it['tcolor'] = 'navy'
            if it['type'] == 'text' and S['txt'] in ('huge',):
                it['scolor'] = 'dark' if _solid_color((pal + i) // 100, 'minimal') == CREAM else 'light'
            out.append(it)
        sc['items'] = out
        # 3) decorados
        if S.get('personajes') and pers and i % 2 == 0:
            sc['items'].append({'type': 'personaje', 'img': f'bg/{pers[(i // 2) % len(pers)]}', 'side': 'left' if (i // 2) % 2 else 'right'})
        if S.get('deco') == 'collage':
            sc['items'] += [{'type': 'deco', 'kind': rnd.choice(['tape', 'star', 'scribble', 'circle']), 'x': rnd.choice([rnd.randint(90, 220), rnd.randint(860, 990)]), 'y': rnd.randint(170, 420), 'rot': rnd.randint(-30, 30)} for _ in range(2)]
    if k == 'pantalla' and scenes:   # el gancho escrito en un buscador
        g = (spec.get('gancho') or spec.get('title') or '').capitalize()
        scenes[0]['items'] = [x for x in scenes[0]['items'] if x['type'] not in ('text',)] + [{'type': 'search', 'text': g, 'y': 520}]
    if k == 'tv' and scenes:
        scenes[0]['items'].append({'type': 'lower3', 'text': (spec.get('gancho') or spec.get('title') or '').upper(), 'keep': True})
    return scenes


def _foto_de(spec, i):
    from compose import PROD, ALL_PH, ALL_CUT
    p = (spec.get('producto') or 'todos').lower(); ks = [k for k in PROD if k in p] or list(PROD)
    phs = [c for k in ks for c in PROD[k][1]]; cuts = [c for k in ks for c in PROD[k][0]]
    L = phs + cuts or ALL_PH
    return L[i % len(L)]


def _recorte_de(spec, i):
    from compose import PROD, ALL_CUT
    p = (spec.get('producto') or 'todos').lower(); ks = [k for k in PROD if k in p] or list(PROD)
    L = [c for k in ks for c in PROD[k][0]] or ALL_CUT
    return L[i % len(L)]


def _foto_item(img, S, rnd, i):
    it = {'type': 'photo', 'img': img, 'cy': 820 if S['foto'] != 'circle' else 860, 'h': 820, 'w': 900, 'from': rnd.choice(['zoom', 'right', 'left']), 'frame': S['foto']}
    try:
        from remix import CROPS
        if img in CROPS: it['crop'] = CROPS[img]
    except Exception: pass
    return it


# ---------------------------------------------------------------- render: texto
def _fit(im, maxw=W - 90):
    return im if im.width <= maxw else im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)


@functools.lru_cache(2048)
def text_img(txt, size, sname, color=None, salt=0):
    S = STYLES[sname]; mode = S['txt']; fk = S['font']
    up = mode in ('tv', 'bauhaus', 'huge', 'block', 'vhs', 'neon', 'outline', 'shadow', 'ransom')
    t = txt.upper() if up else txt
    if fk in ('anton', 'bebas'): size = int(size * 1.15)
    if fk == 'caveat': size = int(size * 1.25)
    f = fnt(fk, size); l, tp, r, b = f.getbbox(t); asc, desc = f.getmetrics()
    w, h = r - l + 24, asc + desc + 24

    def plain(fill, stroke=0, sfill=None):
        im = Image.new('RGBA', (w + 2 * stroke, h + 2 * stroke), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((12 - l + stroke, 12 + stroke), t, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
        return im

    if mode == 'shadow':
        core = plain(WHITE); sh = plain((0, 0, 0, 170)).filter(ImageFilter.GaussianBlur(10))
        out = Image.new('RGBA', core.size); out.alpha_composite(sh, (0, 6)); out.alpha_composite(core); return _fit(out)
    if mode == 'tiktok':
        core = plain(BLK); bx = rrect(core.width + 20, core.height + 6, 22, WHITE, 0).copy()
        bx.alpha_composite(core, ((bx.width - core.width) // 2, (bx.height - core.height) // 2)); return _fit(bx)
    if mode == 'outline':
        return _fit(plain(WHITE, stroke=max(6, size // 9), sfill=NAVY))
    if mode == 'block':
        core = plain(WHITE); sh = plain(NAVY); out = Image.new('RGBA', (core.width + 14, core.height + 14))
        out.alpha_composite(sh, (12, 12)); out.alpha_composite(core); return _fit(out)
    if mode == 'serif':
        return _fit(plain(NAVY if color != 'light' else WHITE))
    if mode == 'badge':
        core = plain(NAVY); bx = rrect(core.width + 70, core.height + 20, (core.height + 20) // 2, WHITE, 0).copy()
        bx.alpha_composite(core, (35, 10)); return _fit(bx)
    if mode == 'bauhaus':
        return _fit(plain(BLK))
    if mode == 'huge':
        return _fit(plain(BLK if color == 'dark' else WHITE))
    if mode == 'tv':
        core = plain(WHITE); bx = Image.new('RGBA', (core.width + 40, core.height), (190, 20, 30, 255))
        bx.alpha_composite(core, (20, 0)); return _fit(bx)
    if mode == 'ui':
        core = plain((28, 28, 30)); return _fit(core)
    if mode == 'vhs':
        core = plain((255, 255, 255)); r_ = plain((255, 40, 80, 180)); c_ = plain((40, 220, 255, 180))
        out = Image.new('RGBA', (core.width + 12, core.height)); out.alpha_composite(r_, (0, 0)); out.alpha_composite(c_, (12, 0)); out.alpha_composite(core, (6, 0)); return _fit(out)
    if mode == 'hand':
        return _fit(plain((30, 40, 70)))
    if mode == 'neon':
        c = (255, 80, 200) if salt % 2 else (60, 230, 255)
        glow = plain(c).filter(ImageFilter.GaussianBlur(14)); core = plain((255, 255, 255))
        out = Image.new('RGBA', core.size); out.alpha_composite(glow); out.alpha_composite(glow); out.alpha_composite(core); return _fit(out)
    if mode == 'ransom':   # cada palabra en un recorte distinto
        rnd = random.Random(txt); ims = []
        for wd in t.split():
            fk2 = rnd.choice(['marker', 'anton', 'play', 'mono']); f2 = fnt(fk2, int(size * rnd.uniform(.85, 1.1)))
            l2, t2, r2, b2 = f2.getbbox(wd); a2, d2 = f2.getmetrics()
            bgc, fg = rnd.choice([(WHITE, BLK), (BLK, WHITE), (ORANGE, WHITE), (SKYB, BLK), ((255, 230, 0), BLK)])
            im = Image.new('RGBA', (r2 - l2 + 30, a2 + d2 + 16), bgc + (255,)); ImageDraw.Draw(im).text((15 - l2, 8), wd, font=f2, fill=fg)
            ims.append(im.rotate(rnd.uniform(-5, 5), expand=True, resample=Image.BICUBIC))
        ww = sum(i.width for i in ims) + 8 * len(ims); hh = max(i.height for i in ims)
        out = Image.new('RGBA', (ww, hh)); x = 0
        for i in ims: out.alpha_composite(i, (x, (hh - i.height) // 2)); x += i.width + 8
        return _fit(out)
    return _fit(plain(WHITE))


# ---------------------------------------------------------------- render: fotos reales y recortes
@functools.lru_cache(64)
def framed(name, frame, w, h, crop=None):
    src = Image.open(os.path.join(A, name)).convert('RGBA')
    if crop: src = src.crop(crop)
    if frame == 'circle':
        d = min(w, h); s = max(d / src.width, d / src.height); src = src.resize((int(src.width * s) + 1, int(src.height * s) + 1), Image.LANCZOS)
        src = src.crop(((src.width - d) // 2, (src.height - d) // 2, (src.width - d) // 2 + d, (src.height - d) // 2 + d))
        m = Image.new('L', (d, d), 0); ImageDraw.Draw(m).ellipse((0, 0, d - 1, d - 1), fill=255)
        out = Image.new('RGBA', (d + 40, d + 40)); ImageDraw.Draw(out).ellipse((0, 0, d + 39, d + 39), fill=WHITE)
        out.paste(src, (20, 20), m); return out
    s = max(w / src.width, h / src.height); src = src.resize((int(src.width * s) + 1, int(src.height * s) + 1), Image.LANCZOS)
    src = src.crop(((src.width - w) // 2, (src.height - h) // 2, (src.width - w) // 2 + w, (src.height - h) // 2 + h))
    if frame == 'polaroid':
        out = Image.new('RGBA', (w + 60, h + 200), (252, 252, 248, 255)); out.paste(src, (30, 30))
        sh = Image.new('RGBA', (out.width + 60, out.height + 60)); ImageDraw.Draw(sh).rectangle((30, 40, out.width + 30, out.height + 40), fill=(0, 0, 0, 90))
        sh = sh.filter(ImageFilter.GaussianBlur(14)); sh.alpha_composite(out, (30, 30)); return sh
    if frame in ('card', 'gallery', 'tv', 'neon'):
        r = {'card': 40, 'gallery': 28, 'tv': 18, 'neon': 30}[frame]
        m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
        pad = 60; out = Image.new('RGBA', (w + pad * 2, h + pad * 2))
        if frame == 'neon':
            g = Image.new('RGBA', out.size); ImageDraw.Draw(g).rounded_rectangle((pad - 10, pad - 10, pad + w + 10, pad + h + 10), r + 10, outline=(255, 80, 200), width=16)
            out.alpha_composite(g.filter(ImageFilter.GaussianBlur(16))); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(4)))
        else:
            sh = Image.new('RGBA', out.size); ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 18, pad + w, pad + h + 18), r, fill=(0, 0, 0, 70 if frame == 'card' else 110))
            out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
        out.paste(src, (pad, pad), m)
        if frame == 'tv': ImageDraw.Draw(out).rounded_rectangle((pad, pad, pad + w, pad + h), r, outline=WHITE, width=6)
        return out
    return src


@functools.lru_cache(32)
def sticker(name, h):
    im = asset(name, h=h)
    if im.width > 880: im = im.resize((880, int(im.height * 880 / im.width)), Image.LANCZOS)
    a = im.getchannel('A'); big = a.filter(ImageFilter.MaxFilter(25))
    pad = 40; out = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2))
    sh = Image.new('RGBA', out.size); sh.paste((0, 0, 0, 120), (pad + 10, pad + 22), big); out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    wh = Image.new('RGBA', out.size); wh.paste((255, 255, 255, 255), (pad, pad), big); out.alpha_composite(wh)
    out.alpha_composite(im, (pad, pad)); return out


def draw_photo(fr, t, it, S):
    st, en = it['_st'], it['_en']; p = prog(t, st, .4); q = prog(t, en, .25)
    fm = it.get('frame') or S['foto']
    if fm == 'full': fm = 'card'
    w, h = (it.get('w', 900), it.get('h', 820))
    if fm == 'polaroid': w, h = 780, 760
    im = framed(it['img'], fm, w, h, tuple(it['crop']) if it.get('crop') else None)
    rot = {'polaroid': (-6 if hash(it['img']) % 2 else 5), 'gallery': 0}.get(fm, 0)
    ox = {'zoom': 0, 'right': 1200, 'left': -1200}.get(it.get('from', 'zoom'), 0) * (1 - eo(p))
    sc = (lerp(.7, 1, back(p, 1.3)) if it.get('from', 'zoom') == 'zoom' else 1) * (1 + .04 * prog(t, st, max(.1, en - st)))
    if S['trans'] if 'trans' in S else False: pass
    a = clamp(p * 3) * (1 - q) if S.get('trans') == 'fade' else clamp(p * 3)
    yy = it.get('cy', 820) - (0 if S.get('trans') == 'fade' else 1500 * eio(q))
    paste(fr, im, W / 2 + ox, yy + math.sin(t * 1.6) * 6, scale=sc, rot=rot, alpha=a)


def draw_sticker(fr, t, it, S):
    st, en = it['_st'], it['_en']; p = prog(t, st, .35); q = prog(t, en, .25)
    im = sticker(it['img'], it.get('h', 460))
    sc = lerp(2.4, 1, eo(prog(t, st, .22))) if it.get('slam') else lerp(.6, 1, back(p))
    dx = 0 if it.get('slam') else 900 * (1 - eo(p))
    paste(fr, im, it.get('cx', W / 2) + dx, it.get('cy', 1100) - 1500 * eio(q) + math.sin(t * 2.3) * 12, scale=sc, rot=math.sin(t * 1.3) * 3)


# ---------------------------------------------------------------- render: fondos
def _solid_color(n, S_name):
    pals = {'recorte': [ORANGE, SKYB, NAVY, (255, 214, 64), (255, 140, 170)], 'minimal': [CREAM, ORANGE, NAVY, BLK],
            'ia': [NAVY, ORANGE], 'cartoon': [SKYB, (255, 214, 64)]}
    L = pals.get(S_name, [NAVY, ORANGE, SKYB])
    return L[n % len(L)]


@functools.lru_cache(16)
def _img_cover(path):
    im = Image.open(f'{A}/{path}').convert('RGB'); im = im.crop((0, 0, im.width, int(im.height * .95)))   # fuera la marca de agua de abajo
    s = max(W / im.width, H / im.height) * 1.1
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    return im


@functools.lru_cache(64)
def _static(kind, n):
    rnd = random.Random(n)
    if kind == 'paper':
        a = np.random.default_rng(n).normal(0, 9, (H // 4, W // 4)).repeat(4, 0).repeat(4, 1)
        base = np.array(CREAM, float)[None, None, :] + a[..., None]
        im = Image.fromarray(np.clip(base, 0, 255).astype('uint8')).convert('RGBA'); d = ImageDraw.Draw(im)
        for y in range(220, H, 96): d.line((0, y, W, y), fill=(170, 190, 215, 120), width=2)
        return im
    if kind == 'cork':
        a = np.random.default_rng(n).normal(0, 22, (H // 3, W // 3)).repeat(3, 0).repeat(3, 1)
        base = np.array((190, 140, 90), float)[None, None, :] + a[..., None]
        return Image.fromarray(np.clip(base, 0, 255).astype('uint8')).convert('RGBA')
    if kind == 'premium':
        im = Image.new('RGBA', (W, H), (250, 248, 244, 255)); d = ImageDraw.Draw(im)
        d.rectangle((40, 40, W - 40, H - 40), outline=NAVY + (90,), width=3)
        d.ellipse((W - 260, -160, W + 160, 260), fill=ORANGE + (40,))
        return im
    if kind == 'ui':
        im = Image.new('RGBA', (W, H), (242, 242, 247, 255)); d = ImageDraw.Draw(im)
        f = fnt('mont', 38); d.text((70, 40), '9:41', font=f, fill=(28, 28, 30)); d.rounded_rectangle((W - 150, 52, W - 70, 86), 10, outline=(28, 28, 30), width=4)
        d.rectangle((W - 144, 58, W - 96, 80), fill=(28, 28, 30)); return im
    if kind == 'tv':
        y = np.linspace(0, 1, H)[:, None]; c1, c2 = np.array((8, 20, 60)), np.array((20, 60, 140))
        im = Image.fromarray(np.repeat((c1 * (1 - y) + c2 * y)[:, None, :], W, 1).astype('uint8')).convert('RGBA'); d = ImageDraw.Draw(im)
        for k in range(-10, 11): d.line((W / 2 + k * 60, H * .55, W / 2 + k * 260, H), fill=(80, 140, 255, 70), width=2)
        for k in range(8): yy = H * .55 + (k ** 1.7) * 18; d.line((0, yy, W, yy), fill=(80, 140, 255, 60), width=2)
        return im
    if kind == 'neon':
        im = Image.new('RGBA', (W, H), (14, 8, 34, 255)); g = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(g)
        for k in range(-12, 13): d.line((W / 2 + k * 40, H * .62, W / 2 + k * 240, H), fill=(255, 60, 200, 200), width=3)
        for k in range(9): yy = H * .62 + (k ** 1.8) * 14; d.line((0, yy, W, yy), fill=(60, 220, 255, 200), width=3)
        d.ellipse((W / 2 - 260, 260, W / 2 + 260, 780), outline=(255, 140, 60, 230), width=10)
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(6))); im.alpha_composite(g); return im
    if kind == 'retro':
        y = np.linspace(0, 1, H)[:, None]; c1, c2 = np.array((255, 120, 60)), np.array((120, 30, 120))
        im = Image.fromarray(np.repeat((c1 * (1 - y) + c2 * y)[:, None, :], W, 1).astype('uint8')).convert('RGBA'); d = ImageDraw.Draw(im)
        d.ellipse((W / 2 - 260, 980, W / 2 + 260, 1500), fill=(255, 220, 90))
        for k in range(7): yy = 1260 + k * 34; d.rectangle((0, yy, W, yy + 6 + k * 3), fill=tuple(int(v) for v in (c1 * .45 + c2 * .55)) + (255,))
        return im
    return Image.new('RGBA', (W, H), NAVY + (255,))


def bg(b, t, sc, sname):
    kind, _, arg = b.partition(':')
    st = sc.get('_st', 0); n = int(arg) if arg.isdigit() else 0
    if kind == 'img':
        im = _img_cover(arg); z = 1 + .06 * clamp((t - st) / 6)
        cw, ch = int(W / z * im.width / (W * 1.1)), int(H / z * im.height / (H * 1.1))
        x0, y0 = (im.width - cw) // 2, (im.height - ch) // 2
        out = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR).convert('RGBA')
        if sname == 'ia': out.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 40)))
        return out
    if kind in ('solid', 'mono'):
        c = _solid_color(n if kind == 'solid' else n // 100, sname); return Image.new('RGBA', (W, H), c + (255,))
    if kind == 'circles':
        base = [SKYB, ORANGE, (255, 214, 64), NAVY][n % 4]; im = Image.new('RGBA', (W, H), base + (255,)); d = ImageDraw.Draw(im)
        rnd = random.Random(n)
        for k in range(6):
            r = rnd.randint(140, 520); cx = rnd.randint(0, W) + math.sin(t * .6 + k) * 40; cy = rnd.randint(0, H) + math.cos(t * .5 + k) * 40
            c = rnd.choice([WHITE, NAVY, ORANGE, SKYB, (255, 214, 64)])
            if c == base: c = WHITE
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c + (70,) if k % 2 else None, outline=c + (160,), width=0 if k % 2 else 18)
        return im
    if kind == 'bauhaus':
        im = Image.new('RGBA', (W, H), CREAM + (255,)); d = ImageDraw.Draw(im); rnd = random.Random(n); p = eo(prog(t, st, .5))
        c = rnd.sample(BH, 4)
        d.ellipse((-260 - 300 * (1 - p), 1250, 520, 2030), fill=c[0])
        d.rectangle((W - 360, -40 - 300 * (1 - p), W + 40, 520), fill=c[1])
        d.pieslice((W - 520 + 400 * (1 - p), 1360, W + 200, 2080), 180, 360, fill=c[2])
        d.rectangle((60, 140, 60 + int(420 * p), 172), fill=BLK)
        return im
    if kind in ('paper', 'cork', 'premium', 'ui', 'tv', 'neon', 'retro'):
        return _static(kind, n % 7 if kind in ('paper', 'cork') else 0).copy()
    return None


# ---------------------------------------------------------------- render: ítems propios de estilo
@functools.lru_cache(32)
def _pers(name, h):
    return asset(name, h=h)


def draw(fr, t, it, S):
    ty = it['type']; st, en = it['_st'], it['_en']; p = prog(t, st, .35); q = 1 - prog(t, en - .1, .15)
    if ty == 'personaje':
        im = _pers(it['img'], 520); left = it.get('side') == 'left'
        x = (170 if left else W - 170) + (-500 if left else 500) * (1 - eo(p)); y = 1250 + abs(math.sin(t * 3.2)) * -40
        paste(fr, im, x, y, scale=.9, rot=math.sin(t * 2) * 4, alpha=q)
    elif ty == 'deco':
        k = it['kind']; im = Image.new('RGBA', (260, 260)); d = ImageDraw.Draw(im)
        if k == 'tape': d.rectangle((20, 100, 240, 160), fill=(255, 240, 160, 200))
        elif k == 'star': d.polygon([(130 + 110 * math.cos(a * math.pi / 5 - math.pi / 2) * (1 if a % 2 == 0 else .45), 130 + 110 * math.sin(a * math.pi / 5 - math.pi / 2) * (1 if a % 2 == 0 else .45)) for a in range(10)], fill=ORANGE)
        elif k == 'circle': d.ellipse((30, 30, 230, 230), outline=(230, 30, 60), width=12)
        else: d.line([(20, 200), (80, 60), (140, 190), (200, 50), (240, 160)], fill=NAVY, width=12, joint='curve')
        paste(fr, im, it['x'], it['y'], scale=lerp(1.6, 1, eo(p)), rot=it.get('rot', 0), alpha=q)
    elif ty == 'search':
        y = it.get('y', 520); n = int(len(it['text']) * clamp((t - st - .2) / 1.4))
        bar = rrect(960, 150, 75, WHITE, 26).copy(); d = ImageDraw.Draw(bar); f = fnt('mont', 50)
        d.ellipse((90, 75, 140, 125), outline=(120, 120, 130), width=7); d.line((132, 117, 156, 141), fill=(120, 120, 130), width=8)
        txt = it['text'][:n] + ('|' if int(t * 2.5) % 2 else ' ')
        d.text((180, 72), txt[:30], font=f, fill=(28, 28, 30))
        paste(fr, bar, W / 2, y, scale=lerp(.8, 1, eo(p)), alpha=q)
        if t > st + 1.7:
            for k in range(3):
                pk = prog(t, st + 1.7 + k * .15, .25); card = rrect(960, 120, 28, WHITE, 14)
                paste(fr, card, W / 2, y + 190 + k * 140, alpha=pk * q)
                paste(fr, rrect(int(600 - 120 * k), 26, 13, (200, 205, 215), 0), W / 2 - 120 + 60 * k, y + 175 + k * 140, alpha=pk * q)
                paste(fr, rrect(int(380 + 60 * k), 22, 11, (225, 228, 235), 0), W / 2 - 230 + 30 * k, y + 215 + k * 140, alpha=pk * q)
    elif ty == 'lower3':
        y = 1330; w0 = int(1000 * eo(prog(t, st + .2, .4)))
        if w0 > 10:
            fr.alpha_composite(Image.new('RGBA', (w0, 110), (190, 20, 30, 240)), (40, y)); fr.alpha_composite(Image.new('RGBA', (w0, 60), (250, 250, 250, 245)), (40, y + 110))
            im = text_img(it['text'][:26], 70, 'tv'); im2 = mont_img('MAREA TV · EN VIVO', 34, 'Black', INK)
            fr.alpha_composite(im.crop((0, 0, min(im.width, w0 - 10), im.height)), (50, y + (110 - im.height) // 2))
            fr.alpha_composite(im2.crop((0, 0, min(im2.width, w0 - 30), im2.height)), (70, y + 120))


def overlay(fr, t, S, sname, D):
    """Elementos fijos del estilo (encima de todo, debajo de los subtítulos)."""
    if sname == 'tv':
        b = mont_img('EN VIVO', 40, 'Black', WHITE); bx = rrect(b.width + 80, b.height + 16, 10, (200, 20, 30), 0)
        paste(fr, bx, 60 + bx.width / 2, 120); paste(fr, b, 60 + bx.width / 2 + 20, 118)
        if int(t * 2) % 2: ImageDraw.Draw(fr).ellipse((60 + 22, 108, 60 + 44, 130), fill=WHITE)
        lg = text_img('MAREA TV', 56, 'tv'); paste(fr, lg, W - 60 - lg.width / 2, 120)
    elif sname == 'vhs':
        f = fnt('vt', 64); d = ImageDraw.Draw(fr)
        d.polygon([(60, 86), (60, 126), (92, 106)], fill=(255, 255, 255)); d.text((106, 70), 'PLAY', font=f, fill=(255, 255, 255)); d.text((W - 380, H - 150), 'DIC 06 1996', font=f, fill=(255, 255, 255))
        d.text((W - 330, 70), f'SP {int(t // 60):01d}:{int(t % 60):02d}', font=f, fill=(255, 255, 255))
    elif sname == 'premium':
        lg = fnt('play', 46); d = ImageDraw.Draw(fr); d.text((W / 2 - 80, 92), 'MAREA', font=lg, fill=NAVY)


# ---------------------------------------------------------------- subtítulos por estilo
CAP = {  # fuente, tamaño, color, activo, caja
 'default': ('mont', 70, WHITE, GRN, (0, 0, 0, 150)), 'tiktok': ('mont', 68, WHITE, (255, 230, 0), 'stroke'),
 'cartoon': ('fred', 74, WHITE, (255, 214, 64), 'stroke'), 'ransom': ('marker', 66, BLK, (230, 30, 60), (255, 255, 255, 235)),
 'premium': ('play', 60, NAVY, ORANGE, None), 'round': ('fred', 66, NAVY, ORANGE, (255, 255, 255, 235)),
 'bauhaus': ('bebas', 84, BLK, (222, 56, 43), (246, 240, 228, 235)), 'minimal': ('mont', 54, None, None, None),
 'tv': ('bebas', 80, WHITE, (255, 214, 64), (20, 30, 60, 235)), 'ui': ('mont', 64, (28, 28, 30), (10, 132, 255), (255, 255, 255, 240)),
 'vhs': ('vt', 92, (255, 236, 120), WHITE, (0, 0, 0, 120)), 'hand': ('caveat', 84, (30, 40, 70), (230, 60, 40), (255, 250, 230, 235)),
 'neon': ('bebas', 86, WHITE, (60, 230, 255), 'stroke'),
}


@functools.lru_cache(4096)
def _cw(wd, key, size, color, stroke):
    f = fnt(key, size); l, tp, r, b = f.getbbox(wd); a, d = f.getmetrics(); s = 6 if stroke else 0
    im = Image.new('RGBA', (r - l + 8 + 2 * s, a + d + 8 + 2 * s))
    ImageDraw.Draw(im).text((4 - l + s, 4 + s), wd, font=f, fill=color, stroke_width=s, stroke_fill=(0, 0, 0) if stroke else None)
    return im


def captions(fr, t, CH, S, y=1560, bgcol=None):
    key, size, c, act, box = CAP.get(S.get('cap', 'default'), CAP['default'])
    if c is None:   # minimal: contraste con el fondo
        bc = tuple(bgcol or (0, 0, 0))
        c, act = ((BLK, ORANGE) if sum(bc) > 600 else (WHITE, NAVY) if bc[0] > 200 and bc[2] < 120 else (WHITE, ORANGE))
    for ch in CH:
        if ch[0][1] - .05 <= t < ch[-1][2] + .15:
            ims = [_cw(wd if key not in ('bebas', 'vt') else wd.upper(), key, size, act if a - .03 <= t < b + .05 else c, box == 'stroke') for (wd, a, b) in ch]
            gap = 18; tw = sum(i.width for i in ims) + gap * (len(ims) - 1); p = prog(t, ch[0][1] - .05, .12)
            if isinstance(box, tuple):
                paste(fr, rrect(int(tw + 60), int(ims[0].height + 20), 0 if S.get('cap') in ('tv', 'bauhaus') else 26, box, 0), W / 2, y, scale=lerp(.92, 1, eo(p)))
            x = W / 2 - tw / 2
            for i, (wd, a, b) in enumerate(ch):
                pw = prog(t, a - .02, .1)
                paste(fr, ims[i], x + ims[i].width / 2, y - 2, scale=1 + .08 * (1 - eo(pw)) if a <= t else 1)
                x += ims[i].width + gap
            break


# ---------------------------------------------------------------- post: filtros de todo el cuadro
_NOISE = [np.random.default_rng(k).integers(-14, 15, (H // 2, W // 2, 1), dtype=np.int16).repeat(2, 0).repeat(2, 1) for k in range(4)]


def post(fr, t, S, cuts):
    kind = S.get('post'); tr = S.get('trans')
    near = min((t - c for c in cuts if 0 <= t - c < .3), default=None)
    if not kind and tr not in ('vhs',): return fr
    a = np.asarray(fr.convert('RGB')).astype(np.int16)
    if kind == 'grain':
        a = a + _NOISE[int(t * FPS) % 4] // 2
    elif kind == 'vhs':
        a = a.copy(); a[..., 0] = np.roll(a[..., 0], 7, 1); a[..., 2] = np.roll(a[..., 2], -7, 1)
        a[::4] = (a[::4] * .78).astype(np.int16); a = a + _NOISE[int(t * FPS) % 4]
        a = (a * np.array([1.06, 1.0, .9])).astype(np.int16)
        yb = int((t * 260) % (H + 200)) - 100
        if 0 < yb < H - 40: a[yb:yb + 40] = np.roll(a[yb:yb + 40], 30, 1) + 25
    elif kind == 'glitch':
        a = a.copy(); a[..., 0] = np.roll(a[..., 0], 3, 1)
        if near is not None:
            rnd = random.Random(int(t * FPS)); k = 1 - near / .3
            a[..., 0] = np.roll(a[..., 0], int(30 * k), 1); a[..., 2] = np.roll(a[..., 2], -int(30 * k), 1)
            for _ in range(6):
                y0 = rnd.randrange(0, H - 120); hh = rnd.randrange(20, 120); a[y0:y0 + hh] = np.roll(a[y0:y0 + hh], rnd.randint(-120, 120), 1)
        a = a + _NOISE[int(t * FPS) % 4] // 2
    elif kind == 'glow':
        pass
    if tr == 'vhs' and near is not None and kind != 'vhs':
        a = np.roll(a, int(60 * (1 - near / .3)), 0)
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8')).convert('RGBA')


def transition(fr, t, S, cuts):
    tr = S.get('trans'); near = min((t - c for c in cuts if 0 <= t - c < .35), default=None)
    if near is None: return
    if tr == 'fade':
        fr.alpha_composite(Image.new('RGBA', (W, H), (250, 248, 244, int(255 * (1 - near / .35)))))
    elif tr == 'circle':
        p = near / .35; r = int(lerp(0, 1400, eo(p)))
        m = Image.new('RGBA', (W, H), ORANGE + (255,)); ImageDraw.Draw(m).ellipse((W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r), fill=(0, 0, 0, 0))
        fr.alpha_composite(m)
