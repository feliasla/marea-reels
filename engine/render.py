"""Render a Marea reel from a JSON spec + voice audio + word timings.

Usage: python engine/render.py <spec.json> <out.mp4> [--variant '<json>'] [--stills a,b,c]
Spec format: see SPEC.md
"""
import sys, os, json, math, random, subprocess, functools, argparse, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from lib import (W, H, FPS, NAVY, YEL, WHITE, INK, GRN, RED, ROOT, text_img, emoji, paste, rrect, pill, prog, eo, eio, back, lerp, clamp, asset, confetti)
from motion import slam, burst, ring, end_logo, music
import rr
from rr import cover, card_img, captions, chunks, shake, flash, vignette_top_bottom

COL = {'white': WHITE, 'yellow': YEL, 'navy': NAVY, 'red': RED, 'green': GRN, 'ink': INK, 'ml': (255, 230, 0), 'black': (0, 0, 0)}
PALETTES = {'navy': ((4, 22, 48), (9, 44, 86)), 'teal': ((3, 35, 40), (8, 85, 92)), 'plum': ((28, 10, 45), (70, 25, 95)),
            'red': ((70, 10, 14), (150, 25, 30)), 'night': ((10, 10, 14), (35, 38, 48))}
CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'

def col(c):
    if isinstance(c, (list, tuple)): return tuple(c)
    return COL.get(c, WHITE)

@functools.lru_cache(8)
def grad(pal):
    c1, c2 = (np.array(x) for x in PALETTES.get(pal, PALETTES['navy']))
    y = np.linspace(0, 1, H)[:, None]
    a = np.repeat((c1 * (1 - y) + c2 * y)[:, None, :], W, axis=1).astype('uint8')
    im = Image.fromarray(a).convert('RGBA')
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse((-300, 500, W + 300, 1700), fill=(255, 216, 75, 34))
    from PIL import ImageFilter
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(160)))
    return im

@functools.lru_cache(64)
def cjk_img(txt, size, c):
    try: f = ImageFont.truetype(CJK, size, index=0)
    except Exception: return text_img(txt, size, 'Black', c)
    l, t, r, b = f.getbbox(txt); im = Image.new('RGBA', (r - l + 10, b - t + 10), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((5 - l, 5 - t), txt, font=f, fill=c); return im

def txt_img(txt, size, c):
    if any(ord(ch) > 0x2E80 and ord(ch) < 0xFFFF and not (0x1F000 <= ord(ch)) for ch in txt) and all(ord(ch) > 0x2E80 or ch == ' ' for ch in txt):
        return cjk_img(txt, size, c)
    return text_img(txt, size, 'Black', c)

class Timeline:
    def __init__(s, words): s.w = words
    def find(s, key, after=0.0):
        if isinstance(key, (int, float)): return float(key)
        k = key.lower()
        for wd, a, b in s.w:
            if a >= after - .01 and k in wd.lower(): return a
        raise KeyError(f'palabra no encontrada en la voz: {key!r} (después de {after:.2f}s)')

def resolve(spec, words):
    tl = Timeline(words); D = words[-1][2] + .15
    scenes = []; prev = 0.0
    for i, sc in enumerate(spec['scenes']):
        st = 0.0 if i == 0 and sc.get('at') in (None, 0) else tl.find(sc['at'], prev) - .08
        st = max(0.0, st); scenes.append(dict(sc, _st=st)); prev = st + .05
    for i, sc in enumerate(scenes):
        sc['_en'] = scenes[i + 1]['_st'] if i + 1 < len(scenes) else D
        for it in sc.get('items', []):
            it['_st'] = tl.find(it['at'], sc['_st']) - .05 if 'at' in it else sc['_st']
            it['_en'] = tl.find(it['until'], it['_st']) if 'until' in it else (D if it.get('keep') else sc['_en'])
            if it['type'] == 'mlweb':
                try: it['_ml'] = tl.find('Mercado', sc['_st'])
                except KeyError: it['_ml'] = it['_st'] + .2
                try: it['_web'] = tl.find('web', sc['_st'])
                except KeyError: it['_web'] = it['_ml'] + 1.2
    return scenes, D

# ---------------- items ----------------
def draw_item(fr, t, it, V):
    st, en = it['_st'], it['_en']
    if t < st - .02 or t > en + .35: return
    p = prog(t, st, .3); q = 1 - prog(t, en - .12, .15)
    ty = it['type']
    swap = V.get('swap', {})
    if ty == 'photo':
        img = swap.get(it['img'], it['img'])
        crop = tuple(it['crop']) if it.get('crop') and img == it['img'] else (tuple(V['crops'][img]) if img in V.get('crops', {}) else None)
        rr.photo(fr, img, t, st, en, cy=it.get('cy', 820), w=it.get('w', 940), h=it.get('h', 900), crop=crop, frm=it.get('from', 'right'))
    elif ty == 'cutout':
        cy = it.get('cy', 820); dx = 1200 * (1 - eo(p)); yy = cy - 1500 * eio(prog(t, en, .3)); hh = it.get('panel_h', 960)
        paste(fr, rrect(940, hh, 50, col(it.get('panel', [120, 200, 245])), 30), W / 2 + dx, yy)
        paste(fr, rrect(940, hh // 2, 50, (175, 225, 250), 0), W / 2 + dx, yy - hh // 4)
        im = asset(swap.get(it['img'], it['img']), h=it.get('h', 520))
        if im.width > 860: im = im.resize((860, int(im.height * 860 / im.width)))
        paste(fr, im, W / 2 + dx, yy + 40 + math.sin(t * 2.4) * 10, scale=1 + .05 * prog(t, st, max(.1, en - st)))
    elif ty == 'text':
        im = txt_img(it['text'], it.get('size', 96), col(it.get('color', 'white')))
        x = it.get('x', W / 2); y = it.get('y', 400)
        sc = lerp(1.6, 1, eo(prog(t, st, .22)))
        if it.get('pulse'): sc *= 1 + .05 * math.sin(t * 9)
        if it.get('box'):
            paste(fr, rrect(im.width + 60, im.height + 20, 24, col(it.get('boxcolor', 'yellow')), 0), x, y, scale=sc, alpha=clamp(p * 4) * q)
        paste(fr, im, x, y, scale=sc, alpha=clamp(p * 4) * q)
    elif ty == 'pill':
        im = pill(it['text'], it.get('size', 56), col(it.get('fg', 'navy')), col(it.get('bg', 'yellow')), padx=36, pady=22, icon=it.get('icon'))
        paste(fr, im, it.get('x', W / 2), it.get('y', 1000), scale=lerp(.4, 1, back(prog(t, st, .35))) * (1 + .05 * math.sin(t * 9) if it.get('pulse') else 1), alpha=q)
    elif ty == 'stamp':
        c = col(it.get('color', 'red')); im = txt_img(it['text'], it.get('size', 110), c)
        b = Image.new('RGBA', (im.width + 60, im.height + 30), (0, 0, 0, 0))
        ImageDraw.Draw(b).rounded_rectangle((4, 4, b.width - 5, b.height - 5), 20, outline=c, width=max(6, it.get('size', 110) // 10))
        b.alpha_composite(im, (30, 15))
        pp = prog(t, st, .2)
        paste(fr, b, it.get('x', W / 2), it.get('y', 900), scale=lerp(2.2, 1, eo(pp)), rot=it.get('rot', -12), alpha=clamp(pp * 4) * q)
    elif ty == 'counter':
        v = lerp(it.get('from', 0), it['to'], eio(prog(t, st, it.get('dur', 1.6))))
        s = f"{int(round(v)):,}".replace(',', '.') + it.get('suffix', '')
        paste(fr, text_img(s, it.get('size', 230), 'Black', col(it.get('color', 'yellow'))), W / 2, it.get('y', 900), scale=lerp(.5, 1, back(p)), alpha=q)
    elif ty == 'emoji':
        paste(fr, emoji(it['char'], it.get('size', 140)), it.get('x', W / 2), it.get('y', 1100) + (20 * math.sin(t * 9) if it.get('bounce') else 0), scale=lerp(.3, 1, back(p)), alpha=q)
    elif ty == 'badge':
        sc = lerp(.3, 1, back(p))
        paste(fr, rrect(150, 150, 75, YEL, 10), it.get('x', 170), it.get('y', 300), scale=sc, alpha=q)
        paste(fr, text_img(str(it['n']), 100, 'Black', NAVY), it.get('x', 170), it.get('y', 300) - 2, scale=sc, alpha=q)
    elif ty == 'big_reveal':
        burst(fr, W / 2, it.get('y', 860), t, st, n=16, r0=260, r1=560, col=YEL, width=14)
        im = txt_img(it['text'], it.get('size', 400), col(it.get('color', 'yellow')))
        paste(fr, im, W / 2, it.get('y', 860), scale=lerp(2.4, 1, eo(prog(t, st, .22))), alpha=clamp(prog(t, st, .22) * 4) * q)
        if it.get('sub'):
            paste(fr, pill(it['sub'], 64, WHITE, RED), W / 2, it.get('y', 860) + it.get('size', 400) * .7, scale=lerp(.5, 1, back(prog(t, st + .25, .3))), alpha=q)
    elif ty == 'mlweb':
        pm = prog(t, it['_ml'] - .1, .35); pw = prog(t, it['_web'] - .25, .35); y = it.get('y', 560)
        if pm > 0: paste(fr, pill('Mercado Libre → buscá MAREA', 52, NAVY, (255, 230, 0), padx=40, pady=26, icon='🔎'), W / 2, y, scale=lerp(.4, 1, back(pm)))
        if pw > 0: paste(fr, pill('Web → link en el perfil', 52, WHITE, NAVY, padx=40, pady=26, icon='👆'), W / 2, y + 180, scale=lerp(.4, 1, back(pw)))
    elif ty == 'confetti':
        confetti(fr, t, st, it.get('x', W / 2), it.get('y', 700), n=it.get('n', 50))
    elif ty == 'ring':
        frac = prog(t, st, max(.1, en - st))
        ring(fr, W / 2, it.get('y', 1300), 110, 16, YEL, frac=1 - frac, rot=-90)
    elif ty == 'slot':  # fast cycling product cards (top)
        imgs = it.get('imgs', ['jir.png', 'bal.png', 'par_front.png', 'soak_cut.png'])
        k = int(t / it.get('every', .14)) % len(imgs)
        paste(fr, slot_card(imgs[k], it.get('labels', [''] * len(imgs))[k]), W / 2, it.get('y', 520))

@functools.lru_cache(16)
def slot_card(nm, lb):
    im = rrect(820, 640, 50, WHITE, 26).copy(); o = 52
    if nm.endswith('.jpg'):
        ph = card_img(nm, 560, 420, None, r=30, border=0); im.alpha_composite(ph, (int(o + 410 - ph.width / 2), o + 10))
    else:
        pr = asset(nm, h=430)
        if pr.width > 700: pr = pr.resize((700, int(pr.height * 700 / pr.width)))
        im.alpha_composite(pr, (int(o + 410 - pr.width / 2), o + 40))
    if lb:
        tl = text_img(lb, 64, 'Black', NAVY); im.alpha_composite(tl, (int(o + 410 - tl.width / 2), o + 520))
    return im

def bg_for(sc, V):
    b = sc.get('bg', 'navy'); swap = V.get('swap', {})
    if b.startswith('cover:'):
        img = swap.get(b[6:], b[6:]); crop = tuple(sc['crop']) if sc.get('crop') and img == b[6:] else (tuple(V['crops'][img]) if img in V.get('crops', {}) else None)
        return cover(img, crop).copy()
    if b.startswith('photo:'):
        img = swap.get(b[6:], b[6:]); return cover(img, None, blur=0, dim=.18).copy()
    if b == 'dark': return Image.new('RGBA', (W, H), rr.DARK + (255,))
    if b == 'yellow': return Image.new('RGBA', (W, H), YEL + (255,))
    pal = V.get('palette', 'navy') if b == 'navy' else b
    return grad(pal).copy()

# ---------------- build ----------------
def build(spec, words, V):
    scenes, D = resolve(spec, words)
    CH = chunks(words)
    tail = spec.get('tail', 1.5 if spec.get('end', True) is not False else .25)
    capcol = V.get('cap_color')
    if capcol: rr.GRN = col(capcol)
    shakes = [it['_st'] for sc in scenes for it in sc.get('items', []) if it.get('shake') or it['type'] in ('stamp', 'big_reveal')]
    hook_tag = V.get('hook_tag')
    def frame(t):
        sc = next((s for s in scenes if s['_st'] <= t < s['_en']), scenes[-1])
        fr = bg_for(sc, V)
        if sc.get('vignette') or sc.get('bg', '').startswith('photo:'): vignette_top_bottom(fr)
        for s in scenes:
            if s['_st'] - .1 <= t <= s['_en'] + .4:
                for it in s.get('items', []): draw_item(fr, t, it, V)
        if hook_tag and t < 2.6:
            paste(fr, pill(hook_tag, 46, NAVY, YEL, icon=V.get('hook_icon')), W / 2, 150, scale=lerp(.5, 1, back(prog(t, .1, .3))), alpha=1 - prog(t, 2.4, .2))
        if t < D + .05: captions(fr, t, CH, y=V.get('cap_y', 1560))
        if spec.get('end', True) is not False:
            end_logo(fr, t, D + .05, sub=(spec.get('end') or {}).get('sub', 'Buscá MAREA en Mercado Libre') if isinstance(spec.get('end'), dict) else 'Buscá MAREA en Mercado Libre')
        for s0 in shakes: fr = shake(fr, t, s0, 22, .35)
        return fr
    acc = [(s['_st'], 'whoosh') for s in scenes[1:]] + [(s0, 'hit') for s0 in shakes] + [(.05, 'whoosh')]
    if spec.get('end', True) is not False: acc.append((D + .05, 'whoosh'))
    return frame, D + tail, acc

def load_words(path, speed=1.0):
    w = json.load(open(path))
    return [(x, a / speed, b / speed) for x, a, b in w]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('spec'); ap.add_argument('out'); ap.add_argument('--variant', default='{}'); ap.add_argument('--stills', default=None)
    a = ap.parse_args()
    spec = json.load(open(a.spec)); V = json.loads(a.variant)
    base = os.path.dirname(os.path.abspath(a.spec))
    audio = os.path.join(base, spec.get('audio', 'voice.mp3')); wpath = os.path.join(base, spec.get('words', 'words.json'))
    speed = float(V.get('speed', 1.0))
    if speed != 1.0:
        fa = tempfile.mktemp(suffix='.mp3')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', audio, '-filter:a', f'atempo={speed}', fa], check=True); audio = fa
    words = load_words(wpath, speed)
    frame, dur, acc = build(spec, words, V)
    if a.stills:
        ts = [float(x) for x in a.stills.split(',')]
        rr.stills(frame, ts, a.out); print(a.out); return
    os.makedirs('out', exist_ok=True)
    name = os.path.splitext(os.path.basename(a.out))[0]
    res = rr.render(name, frame, dur, audio, acc, music_gain=V.get('music_gain', .14))
    if os.path.abspath(res) != os.path.abspath(a.out): os.replace(res, a.out)
    print(a.out, round(dur, 2))

if __name__ == '__main__':
    main()
