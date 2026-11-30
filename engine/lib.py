import math, os, subprocess, functools, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
NAVY = (7, 63, 112); NAVY2 = (11, 95, 165); YEL = (255, 216, 75); GRN = (34, 197, 94)
WHITE = (255, 255, 255); RED = (239, 68, 68); INK = (15, 30, 50); SKY = (226, 242, 255)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONT = os.path.join(ROOT, 'fonts', 'Montserrat.ttf')
EMO = os.path.join(ROOT, 'fonts', 'NotoColorEmoji.ttf')
A = os.path.join(ROOT, 'assets')

# ---------- easing ----------
def clamp(x, a=0, b=1): return max(a, min(b, x))
def prog(t, s, d): return clamp((t - s) / d) if d > 0 else (1.0 if t >= s else 0.0)
def eo(x): return 1 - (1 - x) ** 3
def eio(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def back(x, s=1.7):
    x -= 1; return x * x * ((s + 1) * x + s) + 1
def elastic(x):
    if x <= 0: return 0
    if x >= 1: return 1
    return 2 ** (-10 * x) * math.sin((x * 10 - .75) * 2 * math.pi / 3) + 1
def lerp(a, b, x): return a + (b - a) * x

# ---------- fonts / text ----------
@functools.lru_cache(None)
def font(size, w='ExtraBold'):
    f = ImageFont.truetype(MONT, size)
    try: f.set_variation_by_name(w)
    except Exception: pass
    return f

@functools.lru_cache(4096)
def text_img(txt, size, w='ExtraBold', color=INK):
    f = font(size, w)
    l, t, r, b = f.getbbox(txt)
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (r - l + 4, asc + desc + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2), txt, font=f, fill=color)
    return im

@functools.lru_cache(256)
def emoji(ch, size):
    f = ImageFont.truetype(EMO, 109)
    im = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    s = size / im.height
    return im.resize((max(1, int(im.width * s)), size), Image.LANCZOS)

@functools.lru_cache(None)
def asset(name, h=None, w=None):
    p = os.path.join(A, name)
    im = Image.open(p).convert('RGBA')
    if h: im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    elif w: im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    return im

# ---------- drawing primitives (operate on RGBA frame) ----------
def paste(fr, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    """paste RGBA image centered at cx,cy"""
    if alpha <= 0.01 or scale <= 0.01: return
    if abs(scale - 1) > .005:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if abs(rot) > .05:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < .999:
        a = im.getchannel('A').point(lambda v: int(v * alpha))
        im = im.copy(); im.putalpha(a)
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2))) if (cx - im.width / 2 >= 0 and cy - im.height / 2 >= 0 and cx + im.width / 2 <= W and cy + im.height / 2 <= H) else _safe(fr, im, int(cx - im.width / 2), int(cy - im.height / 2))

def _safe(fr, im, x, y):
    # crop to frame
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + im.width), min(H, y + im.height)
    if x1 <= x0 or y1 <= y0: return
    fr.alpha_composite(im.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))

@functools.lru_cache(512)
def rrect(w, h, r, fill, shadow=0, border=None, bw=0):
    pad = shadow * 2
    im = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + shadow // 2, pad + w, pad + h + shadow // 2), r, fill=(7, 40, 80, 70))
        im = sh.filter(ImageFilter.GaussianBlur(shadow * .6))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad, pad, pad + w, pad + h), r, fill=fill, outline=border, width=bw)
    return im

def card(fr, cx, cy, w, h, r=48, fill=WHITE, shadow=28, scale=1, alpha=1, rot=0, border=None, bw=0):
    paste(fr, rrect(int(w), int(h), r, fill, shadow, border, bw), cx, cy, scale, rot, alpha)

@functools.lru_cache(128)
def photo_card(name, w, h, r=44, border=10):
    src = Image.open(os.path.join(A, name)).convert('RGB')
    s = max(w / src.width, h / src.height)
    src = src.resize((int(src.width * s) + 1, int(src.height * s) + 1), Image.LANCZOS)
    src = src.crop(((src.width - w) // 2, (src.height - h) // 2, (src.width - w) // 2 + w, (src.height - h) // 2 + h))
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    base = rrect(w + border * 2, h + border * 2, r + border, WHITE, 26).copy()
    pad = 26 * 2
    base.paste(src, (pad + border, pad + border), m)
    return base

def pill(txt, size=44, fg=INK, bg=WHITE, padx=34, pady=18, w='ExtraBold', icon=None):
    t = text_img(txt, size, w, fg)
    iw = 0
    if icon is not None:
        ic = emoji(icon, int(size * 1.05)); iw = ic.width + 14
    bw, bh = t.width + padx * 2 + iw, t.height + pady * 2
    im = rrect(bw, bh, bh // 2, bg, 14).copy()
    pad = 28
    x = pad + padx
    if icon is not None:
        im.alpha_composite(ic, (x, pad + (bh - ic.height) // 2)); x += iw
    im.alpha_composite(t, (x, pad + pady))
    return im

def words_line(fr, words, cx, cy, size, t, start, stagger=.07, w='Black', colors=None, hl=None, hl_color=YEL, hl_fg=None):
    """kinetic line: each word pops in. hl = index of word to highlight with a box"""
    ims = [text_img(wd, size, w, (colors[i] if colors else INK) if not (hl is not None and i == hl and hl_fg) else hl_fg) for i, wd in enumerate(words)]
    gap = int(size * .28)
    total = sum(i.width for i in ims) + gap * (len(ims) - 1)
    x = cx - total / 2
    for i, im in enumerate(ims):
        p = prog(t, start + i * stagger, .45)
        if p > 0:
            if hl is not None and i == hl:
                bp = eo(prog(t, start + i * stagger + .15, .35))
                bx = rrect(int(im.width + 36), int(im.height + 10), 22, hl_color, 0)
                bxs = bx.resize((max(1, int(bx.width * bp)), bx.height)) if bp > 0 else None
                if bxs: fr.alpha_composite(bxs, (int(x - 18), int(cy - im.height / 2 - 5)))
            s = back(p, 2.2)
            paste(fr, im, x + im.width / 2, cy + (1 - eo(p)) * 40, scale=lerp(.6, 1, s) if p < 1 else 1, alpha=clamp(p * 2.5))
        x += im.width + gap
    return total

# ---------- backgrounds ----------
@functools.lru_cache(4)
def bg_base(kind='sky'):
    rnd = random.Random(7)
    big = Image.new('RGB', (W, H + 600))
    a = np.zeros((H + 600, W, 3), np.float32)
    y = np.linspace(0, 1, H + 600)[:, None]
    if kind == 'sky':
        c1, c2 = np.array([170, 218, 255]), np.array([246, 251, 255])
    elif kind == 'navy':
        c1, c2 = np.array([7, 52, 96]), np.array([10, 90, 160])
    else:
        c1, c2 = np.array([255, 241, 196]), np.array([255, 252, 240])
    a = np.repeat((c1 * (1 - y) + c2 * y)[:, None, :], W, axis=1).astype(np.float32)
    big = Image.fromarray(a.astype('uint8'))
    blobs = Image.new('RGBA', big.size, (0, 0, 0, 0)); d = ImageDraw.Draw(blobs)
    cols = [(255, 216, 75, 90), (120, 200, 255, 110), (255, 255, 255, 120)] if kind != 'navy' else [(40, 140, 230, 120), (255, 216, 75, 50), (90, 180, 255, 90)]
    for i in range(9):
        r = rnd.randint(180, 380); x = rnd.randint(-100, W + 100); yy = rnd.randint(0, H + 600)
        d.ellipse((x - r, yy - r, x + r, yy + r), fill=cols[i % 3])
    blobs = blobs.filter(ImageFilter.GaussianBlur(120))
    big = big.convert('RGBA'); big.alpha_composite(blobs)
    # subtle dot grid
    g = Image.new('RGBA', big.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    dc = (7, 63, 112, 22) if kind != 'navy' else (255, 255, 255, 20)
    for yy in range(0, big.height, 54):
        for xx in range(27, W, 54): d.ellipse((xx - 2, yy - 2, xx + 2, yy + 2), fill=dc)
    big.alpha_composite(g)
    return big

def bg(t, kind='sky'):
    b = bg_base(kind)
    off = int((math.sin(t * .25) * .5 + .5) * 500)
    return b.crop((0, off, W, off + H)).copy()

# ---------- extras ----------
def confetti(fr, t, t0, cx, cy, n=60, seed=1):
    p = t - t0
    if p < 0 or p > 2.5: return
    rnd = random.Random(seed); d = ImageDraw.Draw(fr)
    cols = [YEL, GRN, (56, 160, 255), (255, 120, 120), NAVY]
    for i in range(n):
        ang = rnd.uniform(-math.pi, 0); sp = rnd.uniform(600, 1500)
        vx, vy = math.cos(ang) * sp, math.sin(ang) * sp
        x = cx + vx * p * .8; y = cy + vy * p * .8 + 900 * p * p
        s = rnd.randint(10, 20); a = int(255 * clamp(1 - p / 2.5))
        c = cols[i % 5] + (a,)
        rot = p * rnd.uniform(4, 10)
        dx, dy = math.cos(rot) * s, math.sin(rot) * s * .5
        d.polygon([(x - dx, y - dy), (x + dy, y - dx), (x + dx, y + dy), (x - dy, y + dx)], fill=c)

def finger(fr, x, y, press=0.0):
    """pointing hand with tap ripple; press 0..1 ripple progress"""
    if 0 < press < 1:
        d = ImageDraw.Draw(fr)
        r = 30 + 70 * eo(press); a = int(150 * (1 - press))
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, a), width=8)
        d.ellipse((x - r * .55, y - r * .55, x + r * .55, y + r * .55), fill=(7, 63, 112, int(a * .35)))
    s = 1 - .12 * math.sin(math.pi * clamp(press * 2))
    hand = emoji('👆', 120)
    paste(fr, hand, x + 20, y + 62, scale=s)

def progress_bar(fr, t, dur):
    d = ImageDraw.Draw(fr)
    d.rounded_rectangle((60, 120, W - 60, 132), 6, fill=(7, 63, 112, 40))
    d.rounded_rectangle((60, 120, 60 + (W - 120) * clamp(t / dur), 132), 6, fill=NAVY)

def wordmark(fr, cx, cy, scale=1.0, alpha=1.0, color=NAVY):
    t = text_img('marea', int(120 * scale), 'Black', color)
    paste(fr, t, cx, cy, alpha=alpha)
    # little wave under
    d = ImageDraw.Draw(fr)
    pts = [(cx - t.width / 2 + i * (t.width / 40), cy + t.height / 2 + 6 + 8 * math.sin(i / 40 * 4 * math.pi)) for i in range(41)]
    d.line(pts, fill=YEL + (int(255 * alpha),), width=int(10 * scale), joint='curve')

def end_card(fr, t, kind='sky', line2='Envío gratis a todo el país'):
    p = eo(prog(t, 0, .6))
    card(fr, W / 2, 900, 900, 760, r=60, scale=lerp(.85, 1, back(prog(t, 0, .6))), alpha=p)
    if p > .3:
        wordmark(fr, W / 2, 700, 1.25, alpha=eo(prog(t, .15, .4)))
        a = eo(prog(t, .3, .4))
        paste(fr, text_img('Piletas y toboganes', 50, 'Bold', INK), W / 2, 860, alpha=a)
        paste(fr, text_img('Banzai originales', 50, 'Bold', INK), W / 2, 925, alpha=a)
        pb = pill(line2, 42, NAVY, YEL, icon='🚚')
        paste(fr, pb, W / 2, 1070, scale=lerp(.7, 1, back(prog(t, .5, .5))), alpha=eo(prog(t, .5, .3)))
        pl = pill('Link en el perfil', 40, WHITE, NAVY, icon='👆')
        paste(fr, pl, W / 2, 1185, scale=lerp(.7, 1, back(prog(t, .7, .5))), alpha=eo(prog(t, .7, .3)))

# ---------- render ----------
def render_scene(fn, dur, out, kind='sky'):
    n = int(round(dur * FPS))
    tmp = out[:-4] + '.part.mp4'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        fr = bg(t + hash(out) % 7, kind)
        fn(fr, t)
        p.stdin.write(fr.convert('RGB').tobytes())
    p.stdin.close(); p.wait()
    assert p.returncode == 0
    os.replace(tmp, out)

def still(fn, t, path, kind='sky'):
    fr = bg(t, kind); fn(fr, t); fr.convert('RGB').save(path, quality=88)

def concat(files, out, audio=None):
    lst = out + '.txt'
    with open(lst, 'w') as f:
        for x in files: f.write(f"file '{os.path.abspath(x)}'\n")
    tmp = out[:-4] + '.v.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', tmp], check=True)
    if audio:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', out], check=True)
        os.remove(tmp)
    else:
        os.replace(tmp, out)

# ---------- sfx ----------
SR = 44100
def sfx_track(events, dur, path):
    """events: list of (time, kind)"""
    n = int(dur * SR); buf = np.zeros(n, np.float32)
    rnd = np.random.default_rng(3)
    def put(t, s):
        i = int(t * SR); j = min(n, i + len(s))
        if i < n: buf[i:j] += s[:j - i]
    for t, k in events:
        if k == 'pop':
            L = int(.09 * SR); x = np.arange(L) / SR
            f = 900 - 5000 * x
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 45) * .35
        elif k == 'tap':
            L = int(.05 * SR); x = np.arange(L) / SR
            s = (np.sin(2 * np.pi * 1800 * x) * .5 + rnd.normal(0, .3, L)) * np.exp(-x * 120) * .3
        elif k == 'whoosh':
            L = int(.35 * SR); x = np.arange(L) / SR
            nz = rnd.normal(0, 1, L).astype(np.float32)
            nz = np.convolve(nz, np.ones(30) / 30, 'same')
            env = np.sin(np.pi * x / x[-1]) ** 2
            s = nz * env * .5
        elif k == 'ding':
            L = int(.6 * SR); x = np.arange(L) / SR
            s = (np.sin(2 * np.pi * 1318 * x) + .5 * np.sin(2 * np.pi * 1976 * x)) * np.exp(-x * 6) * .22
        elif k == 'tick':
            L = int(.03 * SR); x = np.arange(L) / SR
            s = np.sin(2 * np.pi * 2600 * x) * np.exp(-x * 200) * .25
        else: continue
        put(t, s.astype(np.float32))
    buf = np.clip(buf, -1, 1)
    import wave
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((buf * 32767).astype('<i2').tobytes())
