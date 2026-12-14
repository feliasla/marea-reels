"""Motion-graphics reels 15s, 120bpm. Navy + yellow."""
import sys, math, random, functools, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from lib import (W, H, FPS, NAVY, YEL, WHITE, INK, GRN, RED, text_img, emoji, asset, paste, rrect, pill,
                 prog, eo, eio, back, lerp, clamp, confetti, render_scene, concat, wordmark)

BPM = 120; BEAT = 60 / BPM
DEEP = (4, 22, 48); NAV2 = (9, 44, 86); SUN = (255, 140, 40)

# ---------------- background ----------------
@functools.lru_cache(4)
def dark_base(tone='navy'):
    y = np.linspace(0, 1, H)[:, None]
    if tone == 'navy': c1, c2 = np.array(DEEP), np.array(NAV2)
    elif tone == 'hot': c1, c2 = np.array([90, 20, 10]), np.array([200, 70, 20])
    else: c1, c2 = np.array([255, 216, 75]), np.array([255, 190, 40])
    a = np.repeat((c1 * (1 - y) + c2 * y)[:, None, :], W, axis=1).astype('uint8')
    im = Image.fromarray(a).convert('RGBA')
    # grain-free vignette glow
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    col = (255, 216, 75, 38) if tone == 'navy' else (255, 255, 255, 40)
    d.ellipse((-300, 500, W + 300, 1700), fill=col)
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(160)))
    return im

def grid(fr, t, alpha=40):
    d = ImageDraw.Draw(fr); off = (t * 60) % 90
    for x in range(0, W + 90, 90): d.line((x - off * .0, 0, x, H), fill=(255, 255, 255, alpha // 3), width=1)
    for y in range(-90, H + 90, 90): d.line((0, y + off, W, y + off), fill=(255, 255, 255, alpha // 3), width=1)

# ---------------- fx ----------------
def slam(fr, txt, cx, cy, size, t, st, col=WHITE, w='Black', dur=.22, hold=99, out=.15, box=None, boxcol=YEL):
    p = prog(t, st, dur)
    if p <= 0 or t > st + hold + out: return
    a = 1 - prog(t, st + hold, out)
    im = text_img(txt, size, w, col)
    if box:
        b = rrect(im.width + 50, im.height + 16, 18, boxcol, 0)
        paste(fr, b, cx, cy, scale=lerp(1.5, 1, eo(p)), alpha=clamp(p * 3) * a)
    paste(fr, im, cx, cy, scale=lerp(1.7, 1, eo(p)), alpha=clamp(p * 3) * a)

def typewords(fr, words, cx, cy, size, t, st, step=BEAT / 2, col=WHITE, hl=None):
    ims = [text_img(x, size, 'Black', NAVY if i == hl else col) for i, x in enumerate(words)]
    gap = size * .25; tot = sum(i.width for i in ims) + gap * (len(ims) - 1); x = cx - tot / 2
    for i, im in enumerate(ims):
        p = prog(t, st + i * step, .18)
        if p > 0:
            if i == hl:
                b = rrect(im.width + 36, im.height + 12, 18, YEL, 0)
                paste(fr, b, x + im.width / 2, cy, scale=lerp(1.4, 1, eo(p)))
            paste(fr, im, x + im.width / 2, cy - (1 - eo(p)) * 60, alpha=clamp(p * 3))
        x += im.width + gap

def ring(fr, cx, cy, r, width, col, frac=1.0, rot=0):
    d = ImageDraw.Draw(fr)
    if frac >= .999: d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=width)
    elif frac > 0: d.arc((cx - r, cy - r, cx + r, cy + r), rot, rot + 360 * frac, fill=col, width=width)

def burst(fr, cx, cy, t, st, n=12, r0=200, r1=420, col=YEL, width=10):
    p = prog(t, st, .45)
    if p <= 0 or p >= 1: return
    d = ImageDraw.Draw(fr)
    a = lerp(r0, r1, eo(p)); b = lerp(r0, r1, eo(clamp(p * 1.6)))
    for i in range(n):
        an = i / n * 2 * math.pi
        d.line((cx + math.cos(an) * a, cy + math.sin(an) * a, cx + math.cos(an) * b, cy + math.sin(an) * b), fill=col + (int(255 * (1 - p)),), width=width)

def circle_wipe(fr, cx, cy, p, col):
    if p <= 0: return
    r = eio(p) * 2300; d = ImageDraw.Draw(fr)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)

def wave_wipe(fr, p, col, t, up=True):
    """water wave rising from bottom covering the frame"""
    if p <= 0: return
    lvl = H - eio(p) * (H + 200)
    pts = [(x, lvl + 40 * math.sin(x / 140 + t * 9) + 20 * math.sin(x / 60 - t * 6)) for x in range(0, W + 20, 20)]
    d = ImageDraw.Draw(fr)
    d.polygon(pts + [(W, H), (0, H)], fill=col)
    pts2 = [(x, y - 26) for x, y in pts]
    d.line(pts2, fill=(255, 255, 255, 120), width=10)

def counter(fr, val, unit, cx, cy, size, col):
    s = f'{int(val)}{unit}'
    paste(fr, text_img(s, size, 'Black', col), cx, cy)

def product(fr, name, cx, cy, h, t, st, frm='bottom', spin=0, dur=.45, float_=True):
    p = prog(t, st, dur)
    if p <= 0: return
    im = asset(name, h=h)
    fl = math.sin(t * 2.5) * 10 if float_ else 0
    ox, oy = {'bottom': (0, 1300), 'left': (-1300, 0), 'right': (1300, 0), 'top': (0, -1400), 'zoom': (0, 0)}[frm]
    sc = lerp(.2, 1, back(p, 1.4)) if frm == 'zoom' else 1
    paste(fr, im, cx + ox * (1 - eo(p)), cy + oy * (1 - eo(p)) + fl, scale=sc, rot=spin * (1 - eo(p)))

def label(fr, title, sub, cx, cy, t, st):
    p = prog(t, st, .3)
    if p <= 0: return
    tt = text_img(title, 96, 'Black', WHITE)
    paste(fr, tt, cx, cy, alpha=clamp(p * 3), scale=lerp(1.3, 1, eo(p)))
    d = ImageDraw.Draw(fr)
    lw = tt.width * eo(prog(t, st + .1, .3))
    d.rectangle((cx - lw / 2, cy + tt.height / 2 + 8, cx + lw / 2, cy + tt.height / 2 + 18), fill=YEL)
    if sub:
        ps = prog(t, st + .2, .3)
        if ps > 0: paste(fr, text_img(sub, 46, 'SemiBold', (190, 210, 235)), cx, cy + tt.height / 2 + 70, alpha=eo(ps))

def end_logo(fr, t, st, sub='Envío gratis a todo el país'):
    p = prog(t, st, .4)
    if p <= 0: return
    circle_wipe(fr, W / 2, H / 2, p * 1.0, YEL)
    if p > .6:
        q = prog(t, st + .25, .35)
        im = text_img('marea', 210, 'Black', NAVY)
        paste(fr, im, W / 2, 880, scale=lerp(1.4, 1, eo(q)), alpha=clamp(q * 3))
        d = ImageDraw.Draw(fr)
        lw = im.width * eo(prog(t, st + .45, .4))
        pts = [(W / 2 - im.width / 2 + i * lw / 40, 1010 + 12 * math.sin(i / 40 * 4 * math.pi + t * 5)) for i in range(41)]
        if lw > 5: d.line(pts, fill=NAVY, width=14, joint='curve')
        ps = prog(t, st + .6, .3)
        if ps > 0:
            paste(fr, pill(sub, 46, YEL, NAVY, icon='🛒' if 'Mercado' in sub else '🚚'), W / 2, 1150, scale=lerp(.6, 1, back(ps)))
        pl = prog(t, st + .8, .3)
        if pl > 0:
            paste(fr, text_img('o en la web · link en el perfil', 44, 'Bold', NAVY), W / 2, 1270, alpha=eo(pl))

def punch(fr, t, beats):
    """camera punch: zoom 1.04 on given beat times decaying"""
    amt = 0
    for b in beats:
        if 0 <= t - b < .25: amt = max(amt, (1 - (t - b) / .25) * .045)
    if amt <= .001: return fr
    s = 1 + amt
    big = fr.resize((int(W * s), int(H * s)), Image.BILINEAR)
    x = (big.width - W) // 2; y = (big.height - H) // 2
    return big.crop((x, y, x + W, y + H))

# ---------------- music ----------------
SR = 44100
def music(dur, path, accents=(), drop=None, riser=None):
    n = int(dur * SR); buf = np.zeros(n, np.float32); rng = np.random.default_rng(1)
    def put(t, s, g=1.0):
        i = int(t * SR); j = min(n, i + len(s))
        if 0 <= i < n: buf[i:j] += s[:j - i] * g
    def kick():
        L = int(.35 * SR); x = np.arange(L) / SR; f = 50 + 120 * np.exp(-x * 35)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 9) * .9
    def clap():
        L = int(.2 * SR); x = np.arange(L) / SR; nz = rng.normal(0, 1, L)
        return nz * (np.exp(-x * 30) + .5 * np.exp(-((x - .012) * 400) ** 2)) * .28
    def hat():
        L = int(.05 * SR); x = np.arange(L) / SR; nz = rng.normal(0, 1, L); nz = nz - np.convolve(nz, np.ones(4) / 4, 'same')
        return nz * np.exp(-x * 90) * .14
    def bass(freq, L):
        L = int(L * SR); x = np.arange(L) / SR
        s = np.sign(np.sin(2 * np.pi * freq * x)) * .5 + np.sin(2 * np.pi * freq * x) * .5
        s = np.convolve(s, np.ones(40) / 40, 'same')
        return s * np.minimum(1, x * 80) * np.exp(-x * 2.5) * .22
    def chord(fs, L):
        L = int(L * SR); x = np.arange(L) / SR
        s = sum(np.sin(2 * np.pi * f * x) + .3 * np.sin(4 * np.pi * f * x) for f in fs) / len(fs)
        return s * np.minimum(1, x * 30) * np.exp(-x * 3) * .12
    prog_ = [(55.0, [220, 277.2, 329.6]), (46.25, [185, 233.1, 277.2]), (61.74, [246.9, 311.1, 370]), (49.0, [196, 246.9, 293.7])]
    nb = int(dur / BEAT) + 1
    for b in range(nb):
        t = b * BEAT
        silent = drop and drop[0] <= t < drop[1]
        if not silent:
            put(t, kick())
            if b % 2 == 1: put(t, clap())
            put(t + BEAT / 2, hat()); put(t, hat(), .6)
        if b % 4 == 0:
            root, ch = prog_[(b // 4) % 4]
            if not silent: put(t, bass(root, BEAT * 4)); put(t, chord(ch, BEAT * 4))
        if not silent and b % 2 == 0: put(t + BEAT * .75, bass(prog_[(b // 4) % 4][0] * 2, BEAT * .25), .7)
    if riser:
        a, b2 = riser; L = int((b2 - a) * SR); x = np.arange(L) / SR
        nz = rng.normal(0, 1, L); s = nz * (x / x[-1]) ** 2 * .25
        put(a, s.astype(np.float32))
    for t, k in accents:
        if k == 'whoosh':
            L = int(.4 * SR); x = np.arange(L) / SR; nz = np.convolve(rng.normal(0, 1, L), np.ones(25) / 25, 'same')
            put(t - .2, nz * np.sin(np.pi * x / x[-1]) ** 2 * .9)
        elif k == 'hit':
            L = int(.8 * SR); x = np.arange(L) / SR
            put(t, (rng.normal(0, 1, L) * np.exp(-x * 7) * .25 + np.sin(2 * np.pi * 45 * x) * np.exp(-x * 4) * .7))
        elif k == 'tick':
            L = int(.03 * SR); x = np.arange(L) / SR
            put(t, np.sin(2 * np.pi * 2600 * x) * np.exp(-x * 200) * .3)
        elif k == 'splash':
            L = int(1.0 * SR); x = np.arange(L) / SR; nz = rng.normal(0, 1, L)
            nz = nz - np.convolve(nz, np.ones(8) / 8, 'same')
            put(t, nz * np.exp(-x * 3.5) * .45)
        elif k == 'ding':
            L = int(.7 * SR); x = np.arange(L) / SR
            put(t, (np.sin(2 * np.pi * 1318 * x) + .5 * np.sin(2 * np.pi * 1976 * x)) * np.exp(-x * 5) * .25)
    # master: soft limit + fade out
    fo = int(.6 * SR); buf[-fo:] *= np.linspace(1, 0, fo)
    buf = np.tanh(buf * 1.2) * .9
    import wave
    st = np.stack([buf, buf], 1)
    with wave.open(path, 'w') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())

# ---------------- render ----------------
def render(name, fn, dur, tone_fn, beats, mus_kw):
    import subprocess
    os.makedirs('out/m', exist_ok=True)
    n = int(round(dur * FPS)); tmp = f'out/m/{name}.part.mp4'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        fr = dark_base(tone_fn(t)).copy()
        fn(fr, t)
        fr = punch(fr, t, beats)
        p.stdin.write(fr.convert('RGB').tobytes())
    p.stdin.close(); p.wait(); assert p.returncode == 0
    os.replace(tmp, f'out/m/{name}.mp4')
    music(dur, f'out/m/{name}.wav', **mus_kw)
    concat([f'out/m/{name}.mp4'], f'out/Marea_{name}.mp4', f'out/m/{name}.wav')

def stills(name, fn, ts, tone_fn, beats):
    os.makedirs('out/m', exist_ok=True)
    ims = []
    for t in ts:
        fr = dark_base(tone_fn(t)).copy(); fn(fr, t); fr = punch(fr, t, beats)
        ims.append(fr.convert('RGB').resize((360, 640)))
    S = Image.new('RGB', (360 * len(ims), 640))
    for i, im in enumerate(ims): S.paste(im, (i * 360, 0))
    S.save(f'/tmp/{name}_st.jpg', quality=80)
