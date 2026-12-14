"""Real-photo reels toolkit: blurred cover bg + photo cards w/ Ken Burns + whisper-synced karaoke captions."""
import sys, os, json, math, functools, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from lib import (W, H, FPS, NAVY, YEL, WHITE, INK, GRN, RED, text_img, emoji, paste, rrect, pill, prog, eo, eio, back, lerp, clamp, A, asset)
from motion import slam, burst, wave_wipe, circle_wipe, end_logo, music, SR

DARK = (6, 18, 36)

@functools.lru_cache(32)
def cover(name, crop=None, blur=28, dim=.55):
    im = Image.open(os.path.join(A, name)).convert('RGB')
    if crop: im = im.crop(crop)
    s = max(W / im.width, H / im.height) * 1.08
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    im = Image.blend(im, Image.new('RGB', (W, H), DARK), dim)
    return im.convert('RGBA')

@functools.lru_cache(32)
def card_img(name, w, h, crop=None, r=46, border=12):
    src = Image.open(os.path.join(A, name)).convert('RGB')
    if crop: src = src.crop(crop)
    s = max(w / src.width, h / src.height)
    src = src.resize((int(src.width * s) + 1, int(src.height * s) + 1), Image.LANCZOS)
    src = src.crop(((src.width - w) // 2, (src.height - h) // 2, (src.width - w) // 2 + w, (src.height - h) // 2 + h))
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    base = rrect(w + border * 2, h + border * 2, r + border, WHITE, 30).copy()
    base.paste(src, (60 + border, 60 + border), m)
    return base

def photo(fr, name, t, st, en, cx=W / 2, cy=880, w=940, h=1100, crop=None, frm='zoom', kb=.06, rot=0):
    """photo card entering at st, leaving at en (slide out up), slow Ken Burns zoom"""
    if t < st or t > en + .3: return
    p = prog(t, st, .4); q = prog(t, en, .3)
    im = card_img(name, w, h, crop)
    sc = 1 + kb * prog(t, st, max(.1, en - st))
    if frm == 'zoom': sc *= lerp(.6, 1, back(p, 1.3))
    ox = {'zoom': 0, 'right': 1200, 'left': -1200}[frm] * (1 - eo(p))
    paste(fr, im, cx + ox, cy - 1500 * eio(q), scale=sc, rot=rot * (1 - eo(p)), alpha=clamp(p * 3))

def load_words(i):
    return [tuple(x) for x in json.load(open(f'aud/t{i}.json'))]

class KW:
    def __init__(s, words): s.w = words
    def __call__(s, key, after=0.0, end=False):
        k = key.lower()
        for wd, a, b in s.w:
            if a >= after - .01 and k in wd.lower(): return b if end else a
        raise KeyError(key)

def chunks(words, maxw=3):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxw or w[0][-1] in '.,?!:':
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def captions(fr, t, CH, y=1560, size=70, hide=()):
    for a0, b0 in hide:
        if a0 <= t < b0: return
    for ch in CH:
        if ch[0][1] - .05 <= t < ch[-1][2] + .15:
            ims = []
            for (wd, a, b) in ch:
                act = a - .03 <= t < b + .05
                ims.append(text_img(wd, size, 'Black', GRN if act else WHITE))
            gap = 20; tw = sum(i.width for i in ims) + gap * (len(ims) - 1)
            p = prog(t, ch[0][1] - .05, .12)
            box = rrect(int(tw + 60), int(ims[0].height + 28), 26, (0, 0, 0, 150), 0)
            paste(fr, box, W / 2, y, scale=lerp(.9, 1, eo(p)))
            x = W / 2 - tw / 2
            for i, (wd, a, b) in enumerate(ch):
                pw = prog(t, a - .02, .1)
                paste(fr, ims[i], x + ims[i].width / 2, y - 4, scale=1 + .1 * (1 - eo(pw)) if a <= t else 1)
                x += ims[i].width + gap
            break

def shake(fr, t, st, amt=26, dur=.35):
    p = prog(t, st, dur)
    if p <= 0 or p >= 1: return fr
    a = amt * (1 - p)
    dx = int(math.sin(t * 90) * a); dy = int(math.cos(t * 70) * a)
    out = Image.new('RGBA', (W, H), DARK + (255,)); out.alpha_composite(fr, (dx, dy)) if dx >= 0 and dy >= 0 else out.paste(fr, (dx, dy))
    return out

def flash(fr, t, st, col=WHITE, dur=.18):
    p = prog(t, st, dur)
    if 0 < p < 1:
        fr.alpha_composite(Image.new('RGBA', (W, H), col + (int(200 * (1 - p)),)))

def vignette_top_bottom(fr):
    fr.alpha_composite(_vg())

@functools.lru_cache(1)
def _vg():
    y = np.linspace(0, 1, H)[:, None]
    a = (np.clip(1 - y / .22, 0, 1) ** 1.5 * 170 + np.clip((y - .72) / .28, 0, 1) ** 1.4 * 200).astype('uint8')
    arr = np.zeros((H, W, 4), 'uint8'); arr[..., :3] = DARK; arr[..., 3] = np.repeat(a, W, 1)
    return Image.fromarray(arr, 'RGBA')

def render(name, frame, dur, audio, accents, music_gain=.14):
    os.makedirs('out', exist_ok=True)
    n = int(round(dur * FPS)); tmp = f'out/{name}.v.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for f in range(n): p.stdin.write(frame(f / FPS).convert('RGB').tobytes())
    p.stdin.close(); p.wait(); assert p.returncode == 0
    music(dur, f'out/{name}_bed.wav', accents=accents)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'herramientas'))
    import comun
    if not comun.con_musica(): music_gain = 0.0          # Instagram: sin música (el tema se pone en la app)
    out = f'out/{name}.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-i', audio, '-i', f'out/{name}_bed.wav',
                    '-filter_complex', f'[1:a]aresample=44100,apad[v];[2:a]volume={music_gain}[m];[v][m]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.95[a]',
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True)
    os.remove(tmp)
    return out

def stills(frame, ts, path):
    ims = [frame(tt).convert('RGB').resize((270, 480)) for tt in ts]
    S = Image.new('RGB', (270 * len(ims), 480))
    for k, im in enumerate(ims): S.paste(im, (k * 270, 0))
    S.save(path, quality=80)
