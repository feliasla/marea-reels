"""Arma el reel: imágenes quietas → escenas con cámara, parallax por profundidad, agua que ondula, partículas, transiciones,
subtítulos palabra por palabra, gancho, cierre, efectos de sonido y música. Todo con OpenCV + PIL + FFmpeg, en CPU.

Cada cuadro es función de t (sin estado), así que los cuadros se reparten entre los núcleos.
"""
import os, re, sys, json, math, random, subprocess, multiprocessing as mp
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from motor_ia.comun import J, ROOT
from motor_ia import profundidad
sys.path.insert(0, f'{ROOT}/formatos')

cv2.setNumThreads(1)               # sin hilos propios: con fork se traban; el reparto va por procesos
W, H, FPS = 1080, 1920, 30
SUB_Y = 1335                       # centro de los subtítulos: arriba de los botones y del texto de Instagram
F_SUB = f'{ROOT}/fonts/Montserrat-ExtraBold.ttf'; F_TIT = f'{ROOT}/fonts/Montserrat-Black.ttf'
GX, GY = np.meshgrid(np.linspace(0, W - 1, W // 4, dtype=np.float32), np.linspace(0, H - 1, H // 4, dtype=np.float32))
S = {}                             # escena preparada (la heredan los procesos por fork)


def sal(x): return 1 - (1 - min(1, max(0, x))) ** 3                       # salida suave
def ida(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def rebote(x):
    x = min(1, max(0, x)); return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2
def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# ------------------------------------------------------------------ preparación

def preparar_imagen(ruta):
    im = cv2.imread(ruta); h, w = im.shape[:2]; k = max(W * 1.12 / w, H * 1.12 / h)
    im = cv2.resize(im, (round(w * k), round(h * k)), interpolation=cv2.INTER_LANCZOS4)
    b = cv2.GaussianBlur(im, (0, 0), 2.2); im = cv2.addWeighted(im, 1.45, b, -.45, 0)
    ch = im[:, :]; d = profundidad.mapa(im); hsv = cv2.cvtColor(cv2.resize(im, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV)
    agua = ((hsv[..., 0] > 82) & (hsv[..., 0] < 112) & (hsv[..., 1] > 70) & (hsv[..., 2] > 90)).astype(np.float32)
    alto = agua.shape[0]; agua[: int(alto * .36)] = 0                      # arriba es cielo
    agua = cv2.GaussianBlur(cv2.erode(agua, np.ones((5, 5))), (0, 0), 7)
    ds = cv2.resize(d, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    # foco del plano corto: lo más cercano y con más detalle, en la mitad de arriba-centro
    g = cv2.cvtColor(ch, cv2.COLOR_BGR2GRAY); det = cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.resize(g, (ds.shape[1], ds.shape[0])), cv2.CV_32F)), (0, 0), 14)
    yy, xx = np.mgrid[0:ds.shape[0], 0:ds.shape[1]].astype(np.float32); yy /= ds.shape[0]; xx /= ds.shape[1]
    p = (det / (det.max() + 1e-6)) * (ds + .15) * np.exp(-((xx - .5) / .28) ** 2 - ((yy - .42) / .22) ** 2); p = p ** 2; p /= p.sum() + 1e-9
    return {'im': im, 'd': ds, 'agua': agua, 'foco': (float((p * xx).sum()), float((p * yy).sum()))}


def planos(escenas, fin, rnd):
    """Dos encuadres por escena (abierto y corto) para que haya un corte cada ~2 s."""
    L = []; lado = 1
    for k, a in enumerate(escenas):
        b = escenas[k + 1] if k + 1 < len(escenas) else fin; n = 1 if b - a < 2.6 else 2 if b - a < 5.6 else 3
        for q in range(n):
            t0, t1 = a + (b - a) * q / n, a + (b - a) * (q + 1) / n; lado = -lado
            corto = (q % 2 == 1) if k % 3 != 2 else (q % 2 == 0 and k > 0)
            L.append({'e': k, 't0': t0, 't1': t1, 'corto': corto, 'lado': lado, 'entra': q == 0, 'acerca': rnd.random() < .7,
                      'tr': None if q else ('golpe' if k == 0 else rnd.choice(['ola', 'latigo', 'zoom', 'latigo']))})
    ola = [p for p in L if p['tr'] == 'ola']
    if not ola and len(escenas) > 3: next(p for p in L if p['e'] == 2 and p['entra'])['tr'] = 'ola'
    return L


def grupos(pal):
    """Subtítulos de 2 o 3 palabras, sin partir frases."""
    G, c = [], []
    for k, (w, s, e) in enumerate(pal):
        c.append(k); largo = sum(len(pal[i][0]) + 1 for i in c); sig = len(pal[k + 1][0]) if k + 1 < len(pal) else 99
        if re.search(r'[.,;:?!…]$', w) or len(c) >= 3 or largo + sig > 19 or (k + 1 < len(pal) and pal[k + 1][1] - e > .35): G.append(c); c = []
    if c: G.append(c)
    return [{'k': g, 't0': pal[g[0]][1] - .04, 't1': min(pal[g[-1]][2] + .30, pal[G[n + 1][0]][1] - .04 if n + 1 < len(G) else 1e9)} for n, g in enumerate(G)]


# ------------------------------------------------------------------ texto

def fuente(p, n): return ImageFont.truetype(p, n)


def lamina(w, h): return Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0))


def arr(im):
    a = np.asarray(im).copy(); a[..., :3] = a[..., [2, 1, 0]]; return a            # RGBA → BGRA


def img_sub(pal, act, acento):
    """Palabras blancas, la activa en color y apenas más grande, sobre una cajita negra ajustada al texto."""
    n = 80; ws = [re.sub(r'^[¿¡"]+(?=\w)|["]+$', lambda m: m.group(0).replace('"', ''), w) for w in pal]
    while True:
        f = fuente(F_SUB, n); esp = n * .33; an = [f.getlength(w) for w in ws]; tot = sum(an) + esp * (len(ws) - 1)
        if tot < 850 or n < 48: break
        n -= 4
    px, py = 34, 20; asc, desc = f.getmetrics(); h = asc + desc
    im = lamina(tot + 2 * px + 40, h + 2 * py + 40); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + tot + 2 * px, 20 + h + 2 * py), 30, fill=(8, 10, 16, 150)); x = 20 + px
    for k, w in enumerate(ws):
        if k == act:
            f2 = fuente(F_SUB, round(n * 1.07)); dw = f2.getlength(w) - an[k]
            d.text((x - dw / 2, 20 + py - n * .045), w, font=f2, fill=(*rgb(acento), 255), stroke_width=3, stroke_fill=(8, 10, 16, 235))
        else: d.text((x, 20 + py), w, font=f, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(8, 10, 16, 200))
        x += an[k] + esp
    return arr(im)


def partir(t, f, ancho):
    L, c = [], ''
    for w in t.split():
        if c and f.getlength(f'{c} {w}') > ancho: L.append(c); c = w
        else: c = f'{c} {w}'.strip()
    return L + [c]


def img_gancho(texto, acento, chip):
    t = texto.upper(); n = 128
    while True:
        f = fuente(F_TIT, n); L = partir(t, f, 900)
        if len(L) <= 3 and max(f.getlength(x) for x in L) <= 920: break
        n -= 6
    lh = n * 1.06; im = lamina(W, lh * len(L) + 170); d = ImageDraw.Draw(im); fc = fuente(F_SUB, 34); cw = fc.getlength(chip)
    d.rounded_rectangle((W / 2 - cw / 2 - 28, 12, W / 2 + cw / 2 + 28, 74), 31, fill=(255, 255, 255, 245)); d.text((W / 2, 43), chip, font=fc, fill=(12, 74, 140, 255), anchor='mm')
    for k, l in enumerate(L):
        y = 100 + lh * k + lh / 2; col = rgb(acento) if k == len(L) - 1 else (255, 255, 255)
        d.text((W / 2 + 5, y + 9), l, font=f, anchor='mm', fill=(6, 18, 40, 150), stroke_width=16, stroke_fill=(6, 18, 40, 150))
        d.text((W / 2, y), l, font=f, anchor='mm', fill=(*col, 255), stroke_width=13, stroke_fill=(8, 28, 62, 255))
    return arr(im.rotate(2.2, resample=Image.BICUBIC, expand=True))


def img_pregunta(texto, acento):
    """Cartel de la serie B. Dice que es una pregunta típica: no simula el comentario de una persona real."""
    f = fuente(F_SUB, 58); L = partir(texto, f, 700); lh = 72; h = 92 + lh * len(L) + 34; im = lamina(940, h + 60); d = ImageDraw.Draw(im)
    d.rounded_rectangle((26, 32, 926, 32 + h), 46, fill=(6, 18, 40, 70)); d.rounded_rectangle((20, 20, 920, 20 + h), 46, fill=(255, 255, 255, 250))
    d.polygon([(120, 18 + h), (190, 18 + h), (120, 58 + h)], fill=(255, 255, 255, 250))
    d.ellipse((52, 48, 142, 138), fill=(*rgb(acento), 255)); d.text((97, 93), '?', font=fuente(F_TIT, 64), fill=(8, 28, 62, 255), anchor='mm')
    d.text((172, 44), 'La pregunta de siempre', font=fuente(F_SUB, 34), fill=(110, 122, 140, 255))
    for k, l in enumerate(L): d.text((172, 92 + lh * k), l, font=f, fill=(12, 22, 40, 255))
    return arr(im.rotate(-1.6, resample=Image.BICUBIC, expand=True))


def img_cta(acento, verbo='Encontrala'):
    im = lamina(860, 220); d = ImageDraw.Draw(im); d.rounded_rectangle((16, 22, 850, 206), 92, fill=(6, 18, 40, 90)); d.rounded_rectangle((10, 10, 844, 194), 92, fill=(*rgb(acento), 255))
    d.text((427, 76), f'{verbo.upper()} EN LA WEB', font=fuente(F_TIT, 52), fill=(8, 28, 62, 255), anchor='mm'); d.text((427, 142), 'MAREA  ·  link en el perfil', font=fuente(F_SUB, 42), fill=(8, 28, 62, 255), anchor='mm')
    return arr(im)


def pegar(f, s, cx, cy, k=1.0, a=1.0):
    """Pega una lámina BGRA centrada en (cx, cy) con escala k y opacidad a."""
    if k != 1.0: s = cv2.resize(s, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR if k > .6 else cv2.INTER_AREA)
    h, w = s.shape[:2]; x, y = int(round(cx - w / 2)), int(round(cy - h / 2)); x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    s = s[y0 - y:y1 - y, x0 - x:x1 - x]; al = s[..., 3:].astype(np.uint16) * int(a * 256) >> 8; z = f[y0:y1, x0:x1]
    z[:] = ((z * (255 - al) + s[..., :3] * al) // 255).astype(np.uint8)


# ------------------------------------------------------------------ partículas

def gota(n, plana):
    k = 4; m = n * k; im = lamina(m, m); d = ImageDraw.Draw(im); q = m * .12
    if plana: d.ellipse((q, q, m - q, m - q), fill=(120, 214, 255, 245), outline=(255, 255, 255, 255), width=max(2, int(m * .07)))
    else:
        d.ellipse((q, q, m - q, m - q), fill=(150, 222, 255, 120)); d.ellipse((q, q, m - q, m - q), outline=(235, 250, 255, 215), width=max(2, int(m * .06)))
        d.ellipse((m * .52, m * .56, m * .8, m * .82), fill=(255, 255, 255, 90))
    d.ellipse((m * .26, m * .22, m * .46, m * .42), fill=(255, 255, 255, 250)); return arr(im.resize((n, n), Image.LANCZOS))


def burbuja(n):
    k = 4; m = n * k; im = lamina(m, m); d = ImageDraw.Draw(im); q = m * .06
    d.ellipse((q, q, m - q, m - q), fill=(210, 242, 255, 46), outline=(255, 255, 255, 220), width=max(2, int(m * .035))); d.arc((m * .2, m * .2, m * .8, m * .8), 195, 260, fill=(255, 255, 255, 255), width=max(2, int(m * .06)))
    return arr(im.resize((n, n), Image.LANCZOS))


def destello(n, col=(255, 246, 200)):
    y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; r = np.hypot(x, y); a = np.clip(np.exp(-r * 5) + .8 * np.exp(-np.abs(x) * 34 - np.abs(y) * 4) + .8 * np.exp(-np.abs(y) * 34 - np.abs(x) * 4), 0, 1) * np.clip(1.25 - r, 0, 1)
    s = np.zeros((n, n, 4), np.uint8); s[..., :3] = col[::-1]; s[..., 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8); return s


def particulas(tipo, t0, t1, rnd):
    L = []
    if tipo == 'splash':
        for _ in range(46):
            lado = rnd.choice((-1, 1)); L.append(('gota', t0 + rnd.uniform(0, .22), W / 2 + lado * rnd.uniform(60, 430), H * rnd.uniform(.74, .86), lado * rnd.uniform(60, 620), -rnd.uniform(900, 2150), rnd.choice((26, 34, 46, 64, 92)), rnd.uniform(1., 1.5)))
    elif tipo == 'burbujas':
        for _ in range(26): L.append(('burbuja', rnd.uniform(t0 - .6, t1), rnd.uniform(40, W - 40), H * rnd.uniform(.7, 1.08), rnd.uniform(10, 34), -rnd.uniform(240, 620), rnd.choice((30, 44, 62, 96, 140)), rnd.uniform(1.8, 3.4)))
    elif tipo in ('sol', 'frio'):
        for _ in range(16): L.append(('destello' if tipo == 'sol' else 'hielo', rnd.uniform(t0 - .3, t1), rnd.uniform(60, W - 60), H * rnd.uniform(.06, .72), rnd.uniform(-12, 12), rnd.uniform(-20, 8) if tipo == 'sol' else rnd.uniform(60, 170), rnd.choice((54, 84, 130)), rnd.uniform(.6, 1.2)))
    return L


def pintar(f, t):
    for tp, ti, x, y, vx, vy, n, vida in S['part']:
        q = t - ti
        if not 0 <= q < vida: continue
        s = S['spr'][(tp, n)]; a = min(1, (vida - q) / (.35 * vida))
        if tp == 'gota': pegar(f, s, x + vx * q, y + vy * q + 1750 * q * q, 1.0, a)
        elif tp == 'burbuja': pegar(f, s, x + vx * math.sin(q * 3 + x), y + vy * q, 1.0, min(a, q / .2))
        else: pegar(f, s, x + vx * q, y + vy * q, .35 + .75 * math.sin(math.pi * q / vida), math.sin(math.pi * q / vida))


# ------------------------------------------------------------------ cuadro

def vista(p, t):
    """La escena del plano p en el instante t: cámara + parallax + agua + el personaje que rebota con la voz."""
    E = S['esc'][p['e']]; im = E['im']; ih, iw = im.shape[:2]; u = (t - p['t0']) / max(.2, p['t1'] - p['t0']); v = u if p['acerca'] else 1 - u
    base = 1 / (min(iw / W, ih / H)); z = (1.30 + .09 * v) if p['corto'] else (1.015 + .11 * v); fx, fy = E['foco'] if p['corto'] else (.5, .5); lado = p['lado']
    if p['tr'] == 'golpe' and t - p['t0'] < .55: z *= 1 + .5 * (1 - sal((t - p['t0']) / .5))
    esc = 1 / (z * base); hw, hh = W * esc / 2, H * esc / 2                       # medio cuadro, en píxeles de la imagen
    cx = min(max(fx * iw + lado * (u - .5) * 34, hw), iw - hw); cy = min(max(fy * ih + (.5 - u) * 14, hh), ih - hh)
    if t < .5: k = (1 - t / .5) ** 2; cx += 22 * k * math.sin(t * 95); cy += 26 * k * math.sin(t * 78 + 1)
    mx, my = (GX - W / 2) * esc + cx, (GY - H / 2) * esc + cy
    mx, my = mx.astype(np.float32), my.astype(np.float32); d = cv2.remap(E['d'], mx / 4, my / 4, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); amp = (46 if p['corto'] else 58)
    par = (d - .45) * amp; mx = mx + par * lado * (u - .5) * -1; my = my + (d - .45) * 26 * (v - .5)
    tq = math.floor(t * 12) / 12 if S['estilo'] == 'papel' else t                  # papel: el muñeco se mueve a 12 cuadros, como stop motion
    env = S['env'][min(len(S['env']) - 1, int(tq * FPS))]; b = (.030 if E['masc'] else .009) * env + .006 * math.sin(tq * 3.1 + p['e'])
    cerca = np.clip((d - .5) * 3, 0, 1); my = my + cerca * b * np.clip(ih * .9 - my, 0, None); mx = mx + cerca * (.006 if E['masc'] else .003) * math.sin(tq * 5.2) * np.clip(ih * .9 - my, 0, None)
    mx, my = mx.astype(np.float32), my.astype(np.float32); a = cv2.remap(E['agua'], mx / 4, my / 4, cv2.INTER_LINEAR)
    mx = mx + a * 7 * np.sin(my / 19 + t * 5.2) ; my = my + a * 5 * np.sin(mx / 27 + t * 4.1 + my / 40)
    f = cv2.remap(im, cv2.resize(mx.astype(np.float32), (W, H)), cv2.resize(my.astype(np.float32), (W, H)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return f


def correr(f, dx, blur):
    M = np.float32([[1, 0, dx], [0, 1, 0]]); f = cv2.warpAffine(f, M, (W, H), borderMode=cv2.BORDER_REFLECT_101)
    return cv2.blur(f, (int(blur) | 1, 1)) if blur > 2 else f


def acercar(f, k):
    if k <= 1.001: return f
    s = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA); ac = np.zeros(s.shape, np.float32); c = (W / 4, H / 4)
    for q in range(5): ac += cv2.warpAffine(s, cv2.getRotationMatrix2D(c, 0, 1 + (k - 1) * (.6 + .1 * q)), (W // 2, H // 2), borderMode=cv2.BORDER_REFLECT_101)
    return cv2.resize((ac / 5).astype(np.uint8), (W, H))


def cuadro(n):
    t = n / FPS; P = S['pl']; i = max(k for k, p in enumerate(P) if p['t0'] <= t + 1e-6 or k == 0); p = P[i]; f = vista(p, t); q = t - p['t0']
    sig = P[i + 1] if i + 1 < len(P) else None
    # transiciones: la mitad sale del plano que termina y la mitad entra en el nuevo
    if sig and sig['tr'] in ('latigo', 'zoom') and sig['t0'] - t < .1:
        k = ida(1 - (sig['t0'] - t) / .1); f = correr(f, -sig['lado'] * W * .34 * k, 190 * k) if sig['tr'] == 'latigo' else acercar(f, 1 + .5 * k)
    if p['tr'] == 'latigo' and q < .2: k = 1 - sal(q / .2); f = correr(f, p['lado'] * W * .34 * k, 190 * k)
    if p['tr'] == 'zoom' and q < .18: f = acercar(f, 1 + .35 * (1 - sal(q / .18)))
    if p['tr'] == 'ola' and q < .5:
        ant = vista(P[i - 1], min(t, P[i - 1]['t1'] + .5)); X = np.arange(W, dtype=np.float32); fr = H * (1.12 - 1.34 * ida(q / .5)) + 46 * np.sin(X / 118 + t * 9) + 22 * np.sin(X / 47 - t * 13)
        dist = np.arange(H, dtype=np.float32)[:, None] - fr[None]; m = np.clip(dist / 3, 0, 1)[..., None]; ban = np.clip(1 - np.abs(dist - 60) / 62, 0, 1)[..., None]; esp = np.clip(1 - np.abs(dist - 7) / 9, 0, 1)[..., None]
        x = ant + (f - ant.astype(np.float32)) * m; x += (np.float32((255, 214, 96)) - x) * ban * .72; x += (255 - x) * esp; f = x.astype(np.uint8)
    f = np.ascontiguousarray(f); f = (f.astype(np.uint16) * S['vin'] >> 8).astype(np.uint8); pintar(f, t)
    if 0 < t < .13: k = .42 * (1 - t / .13); f = cv2.addWeighted(f, 1 - k, np.full_like(f, 255), k, 0)      # el cuadro 0 queda limpio: es la tapa
    # cartel del gancho (visible desde el cuadro 0: es la tapa)
    g0, g1 = S['gan_t']
    if t < g1:
        k = 1.0 if t < .02 else 1 + .16 * (1 - sal(t / .22)); sale = ida((t - g1 + .22) / .22); pegar(f, S['gan'], W / 2, S['gan_y'] - 420 * sale, k * (1 + .012 * math.sin(t * 6)), 1 - sale)
    c0, c1 = S['cta_t']
    if c0 <= t < c1: pegar(f, S['cta'], W / 2, 330, max(.05, rebote((t - c0) / .34)) * (1 + .018 * math.sin((t - c0) * 7)), min(1, (t - c0) / .08))
    for k, g in enumerate(S['gr']):
        if g['t0'] <= t < g['t1']:
            act = max((j for j, w in enumerate(g['k']) if S['pal'][w][1] - .03 <= t), default=0); pegar(f, S['sub'][(k, act)], W / 2, SUB_Y, .86 + .14 * rebote((t - g['t0']) / .13)); break
    return f


def _tramo(a):
    ini, fin, out = a
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-pix_fmt', 'yuv420p', '-g', '60', out], stdin=subprocess.PIPE)
    for n in range(ini, fin): p.stdin.write(cuadro(n).tobytes())
    p.stdin.close(); assert p.wait() == 0; return out


# ------------------------------------------------------------------ sonido y salida

def envolvente(wav, D):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-f', 's16le', '-ar', '8000', '-ac', '1', '-'], capture_output=True, check=True).stdout, np.int16).astype(np.float32); m = 8000 // FPS
    e = np.array([np.sqrt(np.mean(x[i * m:(i + 1) * m] ** 2)) if len(x[i * m:(i + 1) * m]) else 0 for i in range(int(D * FPS) + 2)]); e /= np.percentile(e, 95) + 1e-6
    return np.convolve(np.clip(e, 0, 1.1), [.2, .3, .3, .2], 'same')


def preparar(R):
    """R: guion + rutas de imágenes + voz (palabras, escenas, dur)."""
    g = R['guion']; V = R['voz']; E = J('config/estilos_ia.json')['estilos'][R['estilo']]; rnd = random.Random(R['id']); D = V['dur'] + .55; S.clear(); esc = [0.0] + V['escenas'][1:]
    S.update(estilo=R['estilo'], esc=[{**preparar_imagen(r), 'masc': bool(e.get('mascota'))} for r, e in zip(R['imagenes'], g['escenas'])], pl=planos(esc, D, rnd), pal=V['palabras'], gr=grupos(V['palabras']), env=envolvente(R['voz_wav'], D), D=D)
    for p in S['pl']:
        if p['entra'] and p['e']: p['t0'] = max(0, p['t0'] - .06)                       # el corte llega un pelo antes que la palabra
    S['sub'] = {(k, a): img_sub([S['pal'][w][0] for w in gr['k']], a, E['acento']) for k, gr in enumerate(S['gr']) for a in range(len(gr['k']))}
    if g['serie'] == 'B': S['gan'] = img_pregunta(g['pregunta'], E['acento']); S['gan_t'] = (0, min(esc[2] if len(esc) > 2 else 4, 4.6)); S['gan_y'] = 300
    else: S['gan'] = img_gancho(g['gancho_pantalla'], E['acento'], 'CURIOSIDADES DEL VERANO'); S['gan_t'] = (0, max(1.9, min(3.4, esc[1]))); S['gan_y'] = 400
    kc = next((k for k, e in enumerate(g['escenas']) if re.search(r'web de marea|link en el perfil', e['texto'], re.I)), len(esc) - 1)
    S['cta'] = img_cta(E['acento'], J('config/productos_ia.json')['productos'][g['producto']]['encontra']); S['cta_t'] = (esc[kc] + .25, D + 1); part = particulas('splash', 0.0, 1, rnd)
    for k, e in enumerate(g['escenas']):
        if k: part += particulas(e.get('efecto', 'ninguno'), esc[k], esc[k + 1] if k + 1 < len(esc) else D, rnd)
    for p in S['pl']:
        if p['tr'] == 'ola': part += particulas('splash', p['t0'] + .12, 0, rnd)[:22]
    plana = R['estilo'] in ('cartoon2d', 'papel'); S['part'] = part
    S['spr'] = {(tp, n): gota(n, plana) if tp == 'gota' else burbuja(n) if tp == 'burbuja' else destello(n, (255, 240, 170) if tp == 'destello' else (225, 246, 255)) for tp, n in {(x[0], x[6]) for x in part}}
    y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]; v = 1 - .20 * np.clip(np.hypot(x * .8, y) - .62, 0, 1) - .14 * np.exp(-((y - .39) / .16) ** 2); S['vin'] = (v * 256).astype(np.uint16)[..., None]
    return D


def sonidos(R):
    import sonido
    ev = [(0.0, 'boom', .7), (0.04, 'splash', .55)]
    for p in S['pl']:
        if p['tr'] in ('latigo', 'zoom'): ev.append((max(0, p['t0'] - .16), 'whoosh', .34))
        elif p['tr'] == 'ola': ev += [(max(0, p['t0'] - .05), 'splash', .55)]
        elif p['tr'] is None and p['e'] % 2: ev.append((p['t0'], 'pop', .16))
    for k, e in enumerate(R['guion']['escenas']):
        if k and e.get('efecto') == 'burbujas': ev.append((R['voz']['escenas'][k] + .1, 'burbuja', .35))
    ev.append((S['cta_t'][0], 'ding', .35)); return sonido.pista(ev, S['D'], f"{R['carpeta']}/sfx.wav")


def armar(R, out):
    D = preparar(R); N = int(round(D * FPS)); nuc = max(1, min(8, os.cpu_count() or 2)); tr = nuc * 2; cor = [round(N * k / tr) for k in range(tr + 1)]
    with mp.get_context('fork').Pool(nuc) as po: seg = po.map(_tramo, [(cor[k], cor[k + 1], f"{R['carpeta']}/s{k:02d}.mp4") for k in range(tr)], chunksize=1)
    open(f"{R['carpeta']}/l.txt", 'w').write(''.join(f"file '{os.path.abspath(s)}'\n" for s in seg)); fx = sonidos(R); mus = f"{ROOT}/assets/musica_cc0/{R['musica']}.mp3"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f"{R['carpeta']}/l.txt", '-i', R['voz_wav'], '-i', fx, '-stream_loop', '-1', '-i', mus, '-filter_complex',
                    f'[1:a]aresample=48000,apad,atrim=0:{D:.3f},asplit[v][k];[2:a]aresample=48000,apad,atrim=0:{D:.3f},volume=-7dB[f];'
                    f'[3:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:{D:.3f},volume=-11dB,afade=t=out:st={D - .7:.2f}:d=0.7[m];[m][k]sidechaincompress=threshold=0.02:ratio=5:attack=15:release=280[md];'
                    '[v][f][md]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]',
                    '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '12M', '-bufsize', '20M', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-c:a', 'aac', '-b:a', '160k', '-ac', '2',
                    '-movflags', '+faststart', '-t', f'{D:.3f}', out], check=True)
    for s in seg: os.remove(s)
    return D
