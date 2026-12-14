"""Motor de personajes animados por código, compuestos ARRIBA de las tomas reales de la pileta.

Cada cuadro: la toma real (cortes cada 1–2 s) → sombra de contacto → personaje (pose del cuadro) → efectos
(salpicón, ondas, brillos, líneas de impacto) → textos (gancho, tarjetas, cierre) → subtítulos 1–2 palabras.

El personaje actúa según el guion, frase por frase:
  * habla a cámara (boca con la vocal que suena, parpadeo, mirada, cejas por emoción, gestos con los brazos)
  * se tira al agua ("me tiro", "chapuzón", "panzazo"…): se agacha, salta fuera de cuadro, salpicón, sale flotando
    con salvavidas y antiparras, mitad abajo del agua (máscara con oleaje)
  * cuando se nombra el producto, se corre a la esquina y señala: la toma real queda limpia
  * pregunta → ceja levantada; problema/calor → preocupado y transpirando; "!" → festeja

Formatos virales (spec['viral'] o spec['formato']):
  problema   el problema como gancho en los 2 primeros segundos (toma apagada + cartel "EL PROBLEMA"), y se prende
             el color con "LA SOLUCIÓN"
  pasos      "en 3 pasos": tarjetas numeradas que caen con cada paso (spec['pasos'])
  reaccion   el personaje reacciona a la toma real (zoom de golpe, líneas de impacto, "¿VISTE ESTO?")
  comenta    cierre "Comentá PILETA" (burbuja de comentario) y el link de Mercado Libre va por DM (engine/dm_pileta.py)
Sin música: la canción se elige en Instagram (config/laboratorio.json → musica). Voz + efectos.
"""
import os, re, sys, json, math, random, subprocess
import cairo
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, os.path.dirname(AQUI))
import base as B
import dibujo as Dj
import voz as V

W, H, FPS = B.W, B.H, B.FPS
ALTO = 560                 # alto del personaje en pantalla a escala 1
PISO = 1905                # y de los pies
AGUA = 1640                # línea de agua cuando flota
SUB_Y = 1150               # subtítulos: arriba de la cabeza del personaje (y arriba del 15% inferior)
PROD_RX = r'pileta|ballena|jirafa|tobog[aá]n|parque|rociador|curva|soak|rip|aro|arco|marea'
SALTO_RX = r'me tiro|me tir[oé]|al agua|chapuz|panzazo|me mando|salto|me zambull|adentro!'
PROBLEMA_RX = r'calor|horno|aburr|derrit|problema|no sab[eé]s|transpir|grados|sin nada|mirando el celu|pantalla'
POS = {'C': (540, 1.0), 'L': (330, .92), 'R': (750, .92), 'esquina': (860, .56), 'cierre': (215, .58)}


def ease_out_back(x, k=1.70158):
    x = min(1, max(0, x)) - 1; return 1 + (k + 1) * x ** 3 + k * x ** 2


def ease_io(x):
    x = min(1, max(0, x)); return x * x * (3 - 2 * x)


def lerp(a, b, k): return a + (b - a) * k


# ------------------------------------------------------------------ guion → acciones

def cierre_idx(words):
    return next((i for i, w in enumerate(words) if re.search(r'ncontralo|^coment[aá]', w[0].lower())), len(words))


def acciones(F, viral, rnd):
    """Una acción por frase: pos (C/L/R/esquina), gesto, emoción, salto."""
    out = []; lado = 'C'
    for i, f in enumerate(F):
        txt = ' '.join(w[0] for w in f).lower(); a, b = f[0][1], f[-1][2]
        ac = {'a': a, 'b': b, 'txt': txt, 'pos': lado, 'emo': 'normal', 'salto': False, 'gesto': rnd.choice(['uno', 'dos', 'saludo', 'cadera', 'uno']),
              'extra': set()}
        if '?' in txt: ac['emo'] = 'pregunta'
        if '!' in txt: ac['emo'] = 'feliz'; ac['gesto'] = 'festeja'
        if re.search(PROBLEMA_RX, txt): ac['emo'] = 'preocupado'; ac['extra'].add('sudor'); ac['gesto'] = 'cadera'
        if i == 0 and viral == 'reaccion': ac['emo'] = 'sorpresa'; ac['gesto'] = 'festeja'
        if re.search(SALTO_RX, txt): ac['salto'] = True; ac['emo'] = 'feliz'
        elif i > 0 and re.search(PROD_RX, txt) and rnd.random() < .75: ac['pos'] = 'esquina'; ac['gesto'] = 'señala'
        elif i > 0 and rnd.random() < .45: lado = rnd.choice([x for x in 'CLR' if x != lado]); ac['pos'] = lado
        out.append(ac)
    return out


GESTOS = {'uno': (.25, 2.5), 'dos': (2.1, 2.1), 'saludo': (.25, 2.7), 'cadera': (1.05, 1.05), 'festeja': (2.6, 2.6), 'señala': (2.35, .3), 'nada': (.25, .25)}


# ------------------------------------------------------------------ efectos

class Salpicon:
    def __init__(self, t0, x, y, rnd, pixel=False, n=46):
        self.t0, self.x, self.y, self.pixel = t0, x, y, pixel
        self.g = [(rnd.uniform(-650, 650), rnd.uniform(-1650, -700), rnd.uniform(10, 26), rnd.uniform(.75, 1.15)) for _ in range(n)]

    def dibujar(self, ctx, t):
        d = t - self.t0
        if d < 0 or d > 1.3: return
        for k in range(3):                                  # coronas que se abren
            dd = d - k * .1
            if dd <= 0: continue
            r = 90 + dd * 520; a = max(0, .7 - dd * .7)
            Dj.ell(ctx, self.x, self.y, r, r * .22); Dj.src(ctx, '#FFFFFF', a); ctx.set_line_width(14 - k * 3); ctx.stroke()
        if d < .35:                                         # espuma
            Dj.ell(ctx, self.x, self.y - 40 * (1 - d / .35), 160 * (.5 + d), 70 * (.5 + d)); Dj.src(ctx, '#FFFFFF', .85 * (1 - d / .35)); ctx.fill()
        for vx, vy, s, life in self.g:
            if d > life: continue
            x = self.x + vx * d; y = self.y + vy * d + 2600 * d * d / 2; a = 1 - d / life
            if self.pixel:
                q = Dj.PX; ctx.rectangle(round(x / q) * q, round(y / q) * q, q, q); Dj.src(ctx, '#DFF6FF', a); ctx.fill(); continue
            ang = math.atan2(vy + 2600 * d, vx)
            ctx.save(); ctx.translate(x, y); ctx.rotate(ang + math.pi / 2)
            ctx.move_to(0, -s * 1.8); ctx.curve_to(s, -s * .2, s, s, 0, s); ctx.curve_to(-s, s, -s, -s * .2, 0, -s * 1.8)
            Dj.src(ctx, '#E8FAFF', a); ctx.fill_preserve(); Dj.src(ctx, '#7CCBFF', a * .8); ctx.set_line_width(2.5); ctx.stroke(); ctx.restore()


def brillos(ctx, t, t0, x, y, rnd_seed=1, n=5, pixel=False):
    d = t - t0
    if d < 0 or d > 1.6: return
    r = random.Random(rnd_seed)
    for i in range(n):
        px, py = x + r.uniform(-300, 300), y + r.uniform(-260, 260); ph = d * 5 - i * .5
        s = max(0, math.sin(ph)) * r.uniform(22, 44)
        if s <= 1: continue
        if pixel:
            q = Dj.PX; X, Y = round(px / q) * q, round(py / q) * q
            for dx, dy in ((0, 0), (q, 0), (-q, 0), (0, q), (0, -q)): ctx.rectangle(X + dx, Y + dy, q, q)
            Dj.src(ctx, '#FFF6A8'); ctx.fill(); continue
        ctx.save(); ctx.translate(px, py)
        ctx.move_to(0, -s); ctx.curve_to(s * .12, -s * .12, s * .12, -s * .12, s, 0); ctx.curve_to(s * .12, s * .12, s * .12, s * .12, 0, s)
        ctx.curve_to(-s * .12, s * .12, -s * .12, s * .12, -s, 0); ctx.curve_to(-s * .12, -s * .12, -s * .12, -s * .12, 0, -s)
        Dj.src(ctx, '#FFFFFF', .95); ctx.fill(); ctx.restore()


def impacto(ctx, t, t0, t1, cx, cy, color='#FFFFFF'):
    """Líneas de impacto alrededor de la cabeza (reacción)."""
    if not (t0 <= t < t1): return
    k = min(1, (t - t0) / .12) * min(1, (t1 - t) / .2)
    r = random.Random(int(t * 12))
    for i in range(22):
        a = i / 22 * Dj.TAU + r.uniform(-.06, .06); r0 = r.uniform(250, 330); r1 = r0 + r.uniform(90, 220)
        ctx.move_to(cx + math.cos(a) * r0, cy + math.sin(a) * r0); ctx.line_to(cx + math.cos(a) * r1, cy + math.sin(a) * r1)
        Dj.src(ctx, color, .85 * k); ctx.set_line_width(r.uniform(5, 12)); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()


def ondas(ctx, t, x, y, ancho):
    for k in range(3):
        f = ((t * .9) + k / 3) % 1
        Dj.ell(ctx, x, y + 6, ancho * (1 + f * .9), ancho * .2 * (1 + f * .9)); Dj.src(ctx, '#FFFFFF', .55 * (1 - f)); ctx.set_line_width(6); ctx.stroke()


# ------------------------------------------------------------------ dibujo del personaje en el cuadro

class PersonajeIA(Dj.Personaje):
    """Personaje hecho con IA libre (formatos/ia_libre): pistas de cuadros RGBA en vez de dibujo vectorial."""
    alto, cara, ancho, cintura = 1000, (0, -800), 300, -420

    def __init__(self, pid):
        sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'ia_libre'))
        import generar as G
        self.G, self.pid = G, pid; self.cfg = G.CAT['personajes'][pid]
        self.nombre, self.voz = pid.title(), self.cfg['voz']
        self.pistas = {}; self._cache = {}

    def preparar(self, wav, TOT, tmp):
        G = self.G
        for a in G.DUR_ACCION: G.clip(self.pid, a)                    # cacheados: GPU solo la primera vez
        habla = G.bucle(f'{G.DIR}/{self.pid}/habla.mp4', TOT, f'{tmp}/habla_bucle.mp4')
        if self.cfg.get('labios'): habla = G.labios(self.pid, habla, wav, f'{tmp}/habla_labios.mp4')
        self.pistas['habla'] = G.recortar(habla, f'{tmp}/fr_habla')
        for a in ('festeja', 'saluda'):
            self.pistas[a] = G.recortar(f'{G.DIR}/{self.pid}/{a}.mp4', f'{G.DIR}/{self.pid}/rgba_{a}')
        im = cairo.ImageSurface.create_from_png(self.pistas['habla'][0])           # caja del cuerpo (para apoyar los pies)
        import numpy as np
        a = np.frombuffer(im.get_data(), np.uint8).reshape(im.get_height(), im.get_stride() // 4, 4)[:, :im.get_width(), 3]
        ys, xs = np.where(a > 40)
        self.caja = (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else (0, 0, im.get_width(), im.get_height())

    def cuadro(self, pista, i):
        L = self.pistas[pista]; f = L[i % len(L)] if pista != 'habla' else L[min(i, len(L) - 1)]
        if f not in self._cache:
            if len(self._cache) > 40: self._cache.clear()
            self._cache[f] = cairo.ImageSurface.create_from_png(f)
        return self._cache[f]

    def dibujar(self, ctx, p):
        im = self.cuadro(p.pista, p.cuadro)
        x0, y0, x1, y1 = self.caja; k = self.alto / max(1, (y1 - y0))
        ctx.scale(k, k); ctx.set_source_surface(im, -(x0 + x1) / 2, -y1); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint()


class Titere:
    def __init__(self, per):
        self.per = per; self.S0 = ALTO / per.alto
        if per.pixel:
            self.low = cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 52)

    def pintar(self, ctx, pose, x, y, s, rot=0.0, sq=1.0):
        ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s * self.S0 * sq, s * self.S0 / sq)
        if self.per.pixel:
            lc = cairo.Context(self.low); lc.set_operator(cairo.OPERATOR_CLEAR); lc.paint(); lc.set_operator(cairo.OPERATOR_OVER)
            lc.translate(32, 48); self.per.dibujar(lc, pose)
            ctx.scale(Dj.PX, Dj.PX); ctx.set_source_surface(self.low, -32, -48); ctx.get_source().set_filter(cairo.FILTER_NEAREST); ctx.paint()
        else:
            self.per.dibujar(ctx, pose)
        ctx.restore()

    def en_agua(self, ctx, pose, x, y, s, t, rot=0.0):
        """Flotando: arriba de la línea de agua se ve normal; abajo, tenue y azulado; ondas alrededor."""
        ctx.push_group(); self.pintar(ctx, pose, x, y, s, rot); grupo = ctx.pop_group()
        def ola(arriba):
            ctx.new_path(); ctx.move_to(0, -10 if arriba else H)
            for xx in range(0, W + 41, 40): ctx.line_to(xx, AGUA + 7 * math.sin(xx / 45 + t * 4))
            ctx.line_to(W, -10 if arriba else H); ctx.close_path()
        ctx.save(); ola(True); ctx.clip(); ctx.set_source(grupo); ctx.paint(); ctx.restore()
        ctx.save(); ola(False); ctx.clip(); ctx.set_source(grupo); ctx.paint_with_alpha(.38)
        ctx.restore()
        ondas(ctx, t, x, AGUA, self.per.ancho * self.S0 * s * 1.15)


# ------------------------------------------------------------------ tomas

def tomas(prod, n, seed):
    """Tomas reales donde se ve la pileta: sin caras en primer plano (el personaje las taparía) y con producto."""
    otros = {'soak', 'jirafa', 'ballena', 'rip', 'parque'} - {prod}
    ok = [c for c in B.C.indice() if prod in c['tags'] and not (otros & set(c['tags'])) and c.get('revisada', True) is not False
          and not ({'cara', 'sinproducto'} & set(c['tags']))]
    if len(ok) < 3: return B.tomas(prod, n, seed)
    if sum(1 for c in ok if c.get('foto_ok')) >= 4: ok = [c for c in ok if c.get('foto_ok')]   # se ve la pileta entera
    r = random.Random(seed); r.shuffle(ok)
    ok.sort(key=lambda c: (not c.get('foto_ok'), r.random()))          # primero las que muestran la pileta entera
    out = []
    while len(out) < n: out += ok[:max(1, n - len(out))] if len(out) else ok
    r.shuffle(out)
    for i in range(1, len(out)):                                         # nunca la misma toma dos veces seguidas
        if out[i]['file'] == out[i - 1]['file']:
            j = next((k for k in range(i + 1, len(out)) if out[k]['file'] != out[i]['file']), None)
            if j: out[i], out[j] = out[j], out[i]
    if out and 'nogancho' in out[0]['tags']:                              # el gancho nunca arranca con la caja/puerta
        j = next((k for k in range(1, len(out)) if 'nogancho' not in out[k]['tags']), None)
        if j: out[0], out[j] = out[j], out[0]
    return out[:n]


# ------------------------------------------------------------------ render

def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'ballena'); rnd = random.Random(seed)
    pj = spec.get('personaje') or {}
    estilo = pj.get('estilo') or (ficha.get('variante') or {}).get('estilo') or 'cubo'
    quien = pj.get('quien') or (ficha.get('variante') or {}).get('quien')
    per = PersonajeIA(quien) if estilo == 'ia' else Dj.crear(estilo, quien)
    es_ia = estilo == 'ia'
    pixel = bool(per.pixel)
    viral = spec.get('viral') or ''
    comenta = viral == 'comenta' or spec.get('cta') == 'comentario'
    tmp = B.tmpdir('tt_')
    wav, words, D = V.generar(spec['voice_text'], pj.get('voz') or per.voz, f'{tmp}/voz.wav')
    if D + .4 > B.R.DUR_MAX[red]:                                     # se pasa: un poco más rápido (sin cambiar el tono)
        k = min(1.18, (D + .4) / (B.R.DUR_MAX[red] - .3))
        B.sh('ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', f'atempo={k:.4f}', f'{tmp}/voz2.wav'); wav = f'{tmp}/voz2.wav'
        words = [[w, round(a / k, 3), round(b / k, 3)] for w, a, b in words]; D /= k
    if D + .25 < B.R.DUR_MIN[red] + .3:                               # corto: un poco más lento (hasta 0,85x, sin cambiar el tono)
        k = max(.85, (D + .25) / (B.R.DUR_MIN[red] + .4))
        B.sh('ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', f'atempo={k:.4f}', f'{tmp}/voz3.wav'); wav = f'{tmp}/voz3.wav'
        words = [[w, round(a / k, 3), round(b / k, 3)] for w, a, b in words]; D /= k
    wav, words, D = B.cta_corto(wav, words, D, tmp)                  # cierre ≤ 3 s
    F = B.frases(words)
    ci = cierre_idx(words); cta_t = (words[ci][1] - .05) if ci < len(words) else D
    TOT = round(D + .25, 3)
    AC = acciones(F, viral, rnd)
    BOCA = V.boca(wav, TOT, FPS, words)
    if es_ia: per.preparar(wav, TOT, tmp)
    gancho_fin = max(1.5, F[0][-1][2] + .35)
    t_sol = min(2.0, F[1][0][1] - .05) if viral == 'problema' and len(F) > 1 else None

    # --- fondo: tomas reales, cortes cada 1–2 s en las palabras
    cuts = B.plan_cortes(cta_t, rnd, [f[0][1] - .04 for f in F] + ([t_sol] if t_sol else [])) + [TOT]
    segs = B.segmentos(cuts)
    clips = tomas(prod, len(segs), seed)
    partes = []
    for i, (a, b) in enumerate(segs):
        d = b - a; c = clips[i % len(clips)]
        srcv = B.toma(c, W, H, d + .1, rnd, modo='recorte')
        if viral == 'reaccion' and i == 0: vf = B.zoom_vf(d, 1.0, 1.28, cx=.5, cy=.45, shake=.6)
        else: vf = B.zoom_vf(d, 1.03, 1.1, cx=rnd.uniform(.4, .6), cy=.42)
        vf += ',eq=saturation=1.15:contrast=1.05'
        if t_sol and a < t_sol - .05: vf += ',eq=saturation=0.12:brightness=-0.06,colorbalance=bs=.12:bm=.06'
        if i == len(segs) - 1: vf += ',boxblur=16:2,eq=brightness=-0.12'
        partes.append(B.seg(srcv, f'{tmp}/p{i:02d}.mp4', d, vf))
    bg = B.concat(partes, f'{tmp}/bg.mp4')

    # --- tiempos de parpadeo, mirada, saltos
    parp = []; t = rnd.uniform(.8, 1.8)
    while t < TOT: parp.append(t); t += rnd.uniform(2.0, 4.2)
    miradas = []; t = 0
    while t < TOT: miradas.append((t, (rnd.uniform(-.35, .35), rnd.uniform(-.2, .15)))); t += rnd.uniform(1.0, 2.2)
    saltos = [ac['a'] + .05 for ac in AC if ac['salto'] and ac['a'] < cta_t - 1.4]
    x_salto = {ts: rnd.choice([430, 540, 650]) for ts in saltos}
    salp = [Salpicon(ts + .55, x_salto[ts], AGUA - 30, rnd, pixel) for ts in saltos]
    flota_hasta = {}
    for ts in saltos:
        sig = [ac['a'] for ac in AC if ac['a'] > ts + .9]
        flota_hasta[ts] = min(sig[1] if len(sig) > 1 else cta_t, cta_t, ts + 6.5)
    onsets = [w[1] for w in words]
    titere = Titere(per)

    def accion_en(t):
        cur = AC[0]
        for ac in AC:
            if ac['a'] - .08 <= t: cur = ac
        return cur

    def pos_en(t):
        """Posición base (x, escala) con transición suave entre frases; cierre abajo a la izquierda."""
        if t >= cta_t: dest = 'cierre'
        else: dest = accion_en(t)['pos']
        prev = AC[0]['pos']; t_cambio = 0
        for ac in AC:
            if ac['a'] - .08 > t or ac['a'] >= cta_t: break
            if ac['pos'] != prev: t_cambio = ac['a'] - .08
            prev = ac['pos']
        if t >= cta_t: t_cambio = cta_t
        ant = 'C'
        for ac in AC:
            if ac['a'] - .08 >= t_cambio - 1e-6: break
            ant = ac['pos']
        if t >= cta_t: ant = prev
        k = ease_io((t - t_cambio) / .38)
        (x0, s0), (x1, s1) = POS[ant], POS[dest]
        return lerp(x0, x1, k), lerp(s0, s1, k), k

    fx = [(0, 'bip' if pixel else 'pop', .7)]
    if viral == 'reaccion': fx += [(0, 'scratch', .5)]
    if t_sol: fx += [(max(0, t_sol - 1.2), 'riser', .5), (t_sol, 'moneda' if pixel else 'ding', .55)]
    for ts in saltos: fx += [(ts, 'boing', .6), (ts + .55, 'splash', .8)]

    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', f'{tmp}/mudo0.mp4'], stdin=subprocess.PIPE)
    dec = subprocess.Popen(['ffmpeg', '-v', 'quiet', '-i', bg, '-f', 'rawvideo', '-pix_fmt', 'bgra', '-'], stdout=subprocess.PIPE)
    N = int(TOT * FPS); fsize = W * H * 4; last = None
    viz_cache = {}
    for n in range(N):
        raw = dec.stdout.read(fsize)
        if len(raw) < fsize: raw = last
        last = raw
        buf = bytearray(raw)
        surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, W, H, W * 4)
        ctx = cairo.Context(surf)
        t = n / FPS
        tq = (math.floor(t * 12) / 12) if pixel else t           # pixel art: la pose se mueve a 12 cuadros por segundo
        # degradé abajo para separar al personaje de la toma
        g = cairo.LinearGradient(0, H * .58, 0, H); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .42)
        ctx.rectangle(0, H * .58, W, H * .42); ctx.set_source(g); ctx.fill()
        ac = accion_en(t)
        x, s, kpos = pos_en(tq)
        y = PISO; rot = 0.0; sq = 1.0
        p = Dj.Pose(t=tq)
        # boca
        ab, voc = BOCA[min(n, len(BOCA) - 1)]
        p.abre, p.vocal, p.habla = ab, voc, ab > .06
        # emoción y extras de la frase
        p.emo = 'feliz' if t >= cta_t else ac['emo']
        if t < cta_t: p.extra |= ac['extra']
        if per.__class__.__name__ == 'Carpincho': p.extra.add('mandarina'); p.emo = p.emo if p.emo != 'normal' else 'chill'
        if per.__class__.__name__ == 'Pinguino' and 'sudor' not in p.extra: p.extra.add('anteojos')
        # brazos: gesto de la frase, con transición
        gi, gd = GESTOS['señala' if t < cta_t and ac['pos'] == 'esquina' else ('festeja' if t >= cta_t else ac['gesto'])]
        if t >= cta_t: gi, gd = .3, 2.3
        kk = ease_io((t - ac['a'] + .08) / .22)
        p.brazo_i = lerp(.25, gi, kk) + .12 * math.sin(tq * 2.3); p.brazo_d = lerp(.25, gd, kk) + .12 * math.sin(tq * 2.0 + 1)
        if ac['gesto'] == 'saludo' and t < cta_t: p.brazo_d += .35 * math.sin(tq * 9)
        # parpadeo y mirada
        for tb in parp:
            if 0 <= t - tb < .14: p.parpado = math.sin((t - tb) / .14 * math.pi)
        mira = (0, 0)
        for tm, m in miradas:
            if tm <= t: mira = m
        if ac['pos'] == 'esquina' and t < cta_t: mira = (-.9, -.6)
        if t >= cta_t: mira = (.7, -.5)
        p.mira = mira
        # rebote en cada palabra + respiración
        on = max([o for o in onsets if o <= t] or [-9])
        sq = 1 + .065 * math.exp(-(t - on) / .09) if t - on < .4 else 1.0
        sq *= 1 + .012 * math.sin(Dj.TAU * t / 2.3)
        rot = .045 * math.sin(tq * 1.6) + (.1 if p.emo == 'pregunta' else 0)
        # entrada (rebota desde abajo)
        if t < .5:
            k = ease_out_back(t / .45, 2.2); y = PISO + (1 - k) * 900
            if viral == 'reaccion': s *= 1.18
        # transición de posición: pequeño salto
        if kpos < 1: y -= math.sin(kpos * math.pi) * 90; rot += (1 - kpos) * .08
        # salto al agua: se agacha → sale volando fuera de cuadro → salpicón → aparece flotando (hasta 2 frases después)
        modo = 'piso'
        js = [j for j in saltos if j <= t]
        if js:
            ts = js[-1]; d = t - ts; fin_flota = flota_hasta[ts]
            if d < .14: sq = 1.28; y = PISO
            elif d < .55:
                k = (d - .14) / .41; y = PISO - 2300 * k * (1.2 - .2 * k); sq = .84; rot = k * 2.4 * (1 if x < 540 else -1)
                p.brazo_i = p.brazo_d = 2.8; modo = 'aire'; p.emo = 'feliz'
            elif d < .8: modo = 'oculto'
            elif t < fin_flota:
                modo = 'agua'; p.extra |= {'antiparras'}; p.mojado = 1.0; p.emo = 'feliz' if p.emo == 'normal' else p.emo
                x = x_salto[ts]; s = POS['C'][1] * .95
                emerge = ease_out_back((d - .8) / .42, 1.7)
            else:
                p.mojado = max(0.0, 1 - (t - fin_flota) / 3.5)
        if es_ia:                                                      # qué pista de video usa el personaje IA
            p.pista, p.cuadro = 'habla', n
            if modo in ('aire', 'agua'): p.pista, p.cuadro = 'festeja', int((t - js[-1]) * FPS)
            if t >= cta_t: p.pista, p.cuadro = 'saluda', int((t - cta_t) * FPS)
        # dibujar
        if t_sol and abs(t - t_sol) < .12: ctx.rectangle(0, 0, W, H); Dj.src(ctx, '#FFFFFF', .55 * (1 - abs(t - t_sol) / .12)); ctx.fill()
        if viral == 'reaccion': impacto(ctx, t, .05, gancho_fin, x, PISO - ALTO * s * .62)
        if modo == 'piso':
            ctx.save(); ctx.translate(x, PISO + 4); ctx.scale(s * titere.S0, s * titere.S0)
            Dj.sombra(ctx, per.ancho * 1.15, PISO - y); ctx.restore()
            titere.pintar(ctx, p, x, y, s, rot, sq)
        elif modo == 'aire':
            titere.pintar(ctx, p, x, y, s, rot, sq)
        elif modo == 'agua':
            yy = AGUA - per.cintura * titere.S0 * s + 16 * math.sin(t * 2.6) + (1 - emerge) * 420
            if pixel: yy = round(yy / Dj.PX) * Dj.PX
            titere.en_agua(ctx, p, x, yy, s, t, rot * .5)
        for sp in salp: sp.dibujar(ctx, t)
        if ac['pos'] == 'esquina' and t < cta_t: brillos(ctx, t, ac['a'], 520, 760, n=5, rnd_seed=int(ac['a'] * 10), pixel=pixel)
        if t >= cta_t: brillos(ctx, t, cta_t, 540, 640, n=6, rnd_seed=3, pixel=pixel)
        surf.flush()
        enc.stdin.write(bytes(buf))
    enc.stdin.close(); enc.wait(); dec.stdout.close(); dec.wait()
    if enc.returncode != 0: raise RuntimeError('encoder del personaje falló')

    # --- textos: gancho, tarjetas de pasos, cartel problema/solución, cierre
    A = B.ASS()
    fuente = 'VT323' if pixel else 'Anton'
    A.estilo('HK', fuente, 150 if pixel else 124, '#FFFFFF', borde=7, borde_col='#141021').estilo('TAG', 'Marea Sans Black', 58, '#FFFFFF')
    hk = (spec.get('gancho') or ' '.join(w[0] for w in F[0])).upper()
    lim = 13 if pixel else 16                                         # que no se salga del ancho: dos renglones
    if len(hk) > lim and ' ' in hk:
        ps = hk.split(); mejor = min(range(1, len(ps)), key=lambda i: abs(len(' '.join(ps[:i])) - len(' '.join(ps[i:]))))
        hk = ' '.join(ps[:mejor]) + '\\N' + ' '.join(ps[mejor:])
    A.txt(0, gancho_fin, 'HK', hk, W // 2, 380, '\\fad(0,120)\\fscx70\\fscy70\\t(0,140,\\fscx100\\fscy100)' + ('\\frz-3' if viral == 'reaccion' else ''), capa=4)
    if t_sol:
        A.forma(0, t_sol, B.rect(500, 100, 50), '#E5383B', 290, 205, tags='\\t(0,1500,\\frz0)', capa=3); A.txt(0, t_sol, 'TAG', 'EL PROBLEMA', 540, 257, capa=4)
        A.forma(t_sol, min(t_sol + 2.2, cta_t), B.rect(520, 100, 50), '#2BB673', 280, 205, tags='\\fad(80,200)', capa=3)
        A.txt(t_sol, min(t_sol + 2.2, cta_t), 'TAG', 'LA SOLUCIÓN', 540, 257, '\\fad(80,200)\\fscx70\\fscy70\\t(0,160,\\fscx100\\fscy100)', capa=4)
    if viral == 'pasos':
        pasos = spec.get('pasos') or []
        tiempos = []; desde = 0.0                                        # cada paso, en orden, en la frase que lo nombra al principio
        for k in range(len(pasos)):
            num = ['uno|primero|1', 'dos|segundo|2', 'tres|tercero|3', 'cuatro|cuarto|4'][min(k, 3)]
            rx = re.compile(r'^[¡¿]?(nivel |paso )?(%s)\b' % num)
            ta = next((f[0][1] for f in F[1:] if f[0][1] > desde and rx.search(' '.join(w[0] for w in f).lower())), None)
            if ta is None: ta = next((f[0][1] for f in F[1:] if f[0][1] > desde + .3), desde + 1.2)
            tiempos.append(ta); desde = ta
        A.estilo('PN', 'Anton', 84, '#FFFFFF').estilo('PT', 'Marea Sans Black', 58, '#141021')
        colores = ('#FF5A5F', '#FFB400', '#2BB673')
        for k, (txt, ta) in enumerate(zip(pasos, tiempos)):
            y0 = 520 + k * 168; fin = cta_t
            A.forma(ta, fin, B.rect(900, 146, 36), '#FFFFFF', 90, y0, tags='\\fad(60,0)\\move(90,%d,90,%d,0,180)' % (y0 - 60, y0), capa=3, alpha=0x08)
            A.forma(ta, fin, B.circulo(56, 56, 56), colores[k % 3], 112, y0 + 17, tags='\\fad(60,0)', capa=4)
            A.txt(ta, fin, 'PN', str(k + 1), 168, y0 + 74, '\\fad(60,0)', capa=5)
            A.txt(ta, fin, 'PT', txt, 610, y0 + 74, '\\fad(60,0)\\fscx70\\fscy70\\t(0,160,\\fscx100\\fscy100)', capa=5)
            fx.append((ta, 'moneda' if pixel else 'pop', .6))
    if es_ia and per.cfg.get('ia_visible'):
        A.estilo('IA', 'Marea Sans XB', 30, '#FFFFFF', caja=True, caja_col='#000000', caja_a=0x70)
        A.txt(0, TOT, 'IA', 'Personaje creado con IA', 880, 120, capa=8)
    if comenta: cierre_comenta(cta_t, TOT, A, pixel)
    else: B.cierre_ass(cta_t, TOT, prod, A, paleta=('#0B2A5B', '#FFFFFF', '#FFE600'), y0=300)
    fx += [(e['a'], 'swish', .35) for e in AC[1:] if not e['salto']] + [(cta_t, 'whoosh', .5)]
    if comenta: fx.append((cta_t + .35, 'tecla', .6))
    B.quemar(f'{tmp}/mudo0.mp4', A.guardar(f'{tmp}/o.ass'), f'{tmp}/mudo.mp4')
    B.cerrar(f'{tmp}/mudo.mp4', wav, words, out, tmp, cama=B.cama_red(red, 'pop'), sfx=fx, sub_y=SUB_Y, sub_size=78, sin_subs_desde=cta_t)
    return B.informe(out, ficha, words, cuts, gancho_hasta=min(1.2, F[0][-1][2]), red=red,
                     extra={'personaje': f'{estilo}:{per.nombre}', 'viral': viral or None, 'voz_tts': 'piper'})


def cierre_comenta(a, b, A, pixel=False):
    """Cierre "Comentá PILETA": burbuja de comentario que se escribe sola + link de Mercado Libre por DM."""
    A.estilo('CC', 'Anton', 120, '#FFFFFF', borde=6, borde_col='#141021').estilo('CB', 'Marea Sans Black', 64, '#141021')
    A.estilo('CS', 'Marea Sans XB', 46, '#FFFFFF', borde=4, borde_col='#141021').estilo('CML', 'Marea Sans Black', 54, '#1B1B1B')
    A.txt(a, b, 'CC', 'COMENTÁ', W // 2, 380, '\\fad(100,0)\\fscx70\\fscy70\\t(0,160,\\fscx100\\fscy100)', capa=6)
    A.forma(a + .15, b, B.rect(760, 150, 75), '#FFFFFF', 160, 470, tags='\\fad(80,0)', capa=5)
    A.forma(a + .15, b, B.circulo(44, 44, 44), '#FF5FA2', 190, 501, capa=6)
    letras = 'PILETA'
    for i in range(1, len(letras) + 1):
        A.txt(a + .25 + i * .07, b if i == len(letras) else a + .25 + (i + 1) * .07, 'CB', letras[:i] + ('|' if i < len(letras) else ''), 300, 545, '\\an4', capa=7)
    A.forma(a + .8, b, B.rect(640, 96, 26), '#FFE600', 220, 680, tags='\\fad(80,0)', capa=5)
    A.txt(a + .8, b, 'CML', 'link de Mercado Libre', 540, 728, '\\fad(80,0)', capa=6)
    A.txt(a + .95, b, 'CS', 'te lo mando por DM', 540, 830, '\\fad(100,0)', capa=6)
    A.txt(a + 1.1, b, 'CS', 'o buscá MAREA en Mercado Libre', 540, 905, '\\fad(100,0)\\fscx82\\fscy82', capa=6)
    return A
