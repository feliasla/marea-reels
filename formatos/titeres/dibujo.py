"""Personajes dibujados por código (pycairo), originales de Marea. Cinco estilos:

  cubo    Cubi / Cuqui     cuerpo cuadrado redondeado, contorno grueso, malla
  bola    Burbu / Soli     cuerpo circular brillante (burbuja / solcito con rayos)
  pixel   Pixi / Patito    pixel art de verdad: se dibuja en una grilla chica sin suavizado y se agranda sin filtro
  animal  Carpi / Pingo    animalitos de cartoon plano (sin contorno, sombras planas): carpincho y pingüino
  bebe    Tomi / Lola      bebés estilo dibujito: cabeza grande, manguitos / colitas, pañal de agua o malla

Todos comparten el mismo esqueleto (Pose): boca con forma de vocal, parpadeo, mirada, cejas por emoción, brazos con
ángulo, aplastado/estirado, inclinación, mojado y accesorios. El origen (0, 0) es entre los pies; y negativo es arriba.
"""
import math, random
import cairo

TAU = math.tau
TINTA = '#1E1B2E'


def rgb(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def mezclar(h1, h2, k):
    a, b = rgb(h1), rgb(h2)
    return '#%02x%02x%02x' % tuple(int(255 * (a[i] + (b[i] - a[i]) * k)) for i in range(3))


def src(ctx, h, a=1.0): ctx.set_source_rgba(*rgb(h, a))


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -TAU / 4, 0); ctx.arc(x + w - r, y + h - r, r, 0, TAU / 4)
    ctx.arc(x + r, y + h - r, r, TAU / 4, TAU / 2); ctx.arc(x + r, y + r, r, TAU / 2, 3 * TAU / 4); ctx.close_path()


def ell(ctx, cx, cy, rx, ry):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(max(rx, .01), max(ry, .01)); ctx.new_sub_path(); ctx.arc(0, 0, 1, 0, TAU); ctx.restore()


def pintar(ctx, color, linea=TINTA, lw=9, alpha=1.0):
    src(ctx, color, alpha); ctx.fill_preserve()
    if linea and lw:
        src(ctx, linea); ctx.set_line_width(lw); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    else: ctx.new_path()


def grad_v(ctx, y0, y1, c0, c1):
    g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgba(0, *rgb(c0)); g.add_color_stop_rgba(1, *rgb(c1)); return g


class Pose:
    """Estado de un cuadro."""
    def __init__(self, **k):
        self.t = 0.0; self.abre = 0.0; self.vocal = 'm'; self.parpado = 0.0; self.mira = (0.0, 0.0); self.emo = 'normal'
        self.brazo_i = .25; self.brazo_d = .25; self.sq = 1.0; self.incl = 0.0; self.mojado = 0.0; self.extra = set()
        self.habla = False; self.respira = 0.0
        self.__dict__.update(k)


# ------------------------------------------------------------------ partes comunes

def ojos(ctx, cx, cy, sep, rx, ry, p, piel, iris='#2B2142', lw=6, linea=TINTA, brillo=True, cejas=True, ceja_col=None):
    sorpresa = p.emo == 'sorpresa'; feliz = p.emo == 'feliz'
    if sorpresa: rx, ry = rx * 1.12, ry * 1.15
    for s in (-1, 1):
        x = cx + s * sep
        if feliz and p.parpado < .5 and not p.habla:      # ojitos felices ^ ^
            ctx.set_line_width(lw * 1.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND); src(ctx, linea or TINTA)
            ctx.arc(x, cy + ry * .35, rx * .75, TAU / 2 + .35, TAU - .35); ctx.stroke(); continue
        ell(ctx, x, cy, rx, ry); pintar(ctx, '#FFFFFF', linea, lw)
        mx, my = p.mira
        pr = rx * (.42 if sorpresa else .6)
        ctx.save(); ell(ctx, x, cy, rx - lw / 2, ry - lw / 2); ctx.clip()
        ell(ctx, x + mx * rx * .32, cy + my * ry * .3 + ry * .08, pr, pr * 1.08); src(ctx, iris); ctx.fill()
        ell(ctx, x + mx * rx * .34, cy + my * ry * .3 + ry * .1, pr * .55, pr * .58); src(ctx, '#0E0B16'); ctx.fill()
        if brillo:
            ell(ctx, x + mx * rx * .32 - pr * .35, cy + my * ry * .3 - pr * .35, pr * .3, pr * .3); src(ctx, '#FFFFFF'); ctx.fill()
            ell(ctx, x + mx * rx * .32 + pr * .35, cy + my * ry * .3 + pr * .3, pr * .14, pr * .14); src(ctx, '#FFFFFF'); ctx.fill()
        k = p.parpado if p.emo != 'pillo' else max(p.parpado, .45)
        if p.emo == 'chill': k = max(k, .5)
        if k > .02:                                         # párpado de arriba
            ctx.rectangle(x - rx - lw, cy - ry - lw, 2 * rx + 2 * lw, (2 * ry + lw) * k + lw); src(ctx, piel); ctx.fill()
        ctx.restore()
        if k > .02 and linea:
            yl = cy - ry + 2 * ry * k
            ctx.set_line_width(lw); src(ctx, linea); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            hw = rx * math.sqrt(max(0, 1 - ((yl - cy) / ry) ** 2)) if abs(yl - cy) < ry else 0
            if hw > 1: ctx.move_to(x - hw, yl); ctx.line_to(x + hw, yl); ctx.stroke()
        if cejas:
            ang = {'preocupado': -.32, 'enojado': .35, 'sorpresa': 0, 'pregunta': (-.25 if s < 0 else .1)}.get(p.emo, -.05)
            alto = ry * (1.55 if sorpresa else 1.28) + (ry * .25 if p.emo == 'pregunta' and s > 0 else 0)
            ctx.save(); ctx.translate(x, cy - alto); ctx.rotate(ang * -s)
            ctx.set_line_width(lw * 1.5); ctx.set_line_cap(cairo.LINE_CAP_ROUND); src(ctx, ceja_col or linea or TINTA)
            ctx.move_to(-rx * .65, 3); ctx.curve_to(-rx * .2, -5, rx * .2, -5, rx * .65, 3); ctx.stroke(); ctx.restore()


def boca(ctx, cx, cy, w, p, lw=6, linea=TINTA, interior='#5B1730', lengua='#FF7D97', dientes=True):
    a = p.abre if p.habla else 0.0
    if p.emo == 'sorpresa' and not p.habla: a, v = .55, 'o'
    else: v = p.vocal
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if a < .1 or v == 'm':
        src(ctx, linea or TINTA); ctx.set_line_width(lw * 1.15)
        if p.emo in ('feliz', 'normal', 'pillo', 'chill'):
            k = .32 if p.emo == 'feliz' else .18
            ctx.move_to(cx - w * .4, cy - w * .05); ctx.curve_to(cx - w * .15, cy + w * k, cx + w * .15, cy + w * k, cx + w * .4, cy - w * .05)
            if p.emo == 'feliz':                              # sonrisa abierta
                ctx.close_path(); src(ctx, interior); ctx.fill_preserve(); src(ctx, linea or TINTA); ctx.stroke()
            else: ctx.stroke()
        else:
            ctx.move_to(cx - w * .3, cy + w * .08); ctx.curve_to(cx - w * .1, cy - w * .06, cx + w * .1, cy - w * .06, cx + w * .3, cy + w * .08); ctx.stroke()
        return
    dims = {'a': (.5, .5), 'e': (.56, .33), 'i': (.58, .22), 'o': (.34, .44), 'u': (.24, .3)}
    bw, bh = dims.get(v, (.45, .35))
    bw *= w; bh *= w * (.45 + .75 * a)
    ctx.save()
    ctx.move_to(cx - bw, cy - bh * .25)
    ctx.curve_to(cx - bw * .6, cy - bh * .7, cx + bw * .6, cy - bh * .7, cx + bw, cy - bh * .25)
    ctx.curve_to(cx + bw * .9, cy + bh * 1.1, cx - bw * .9, cy + bh * 1.1, cx - bw, cy - bh * .25)
    ctx.close_path()
    path = ctx.copy_path()
    src(ctx, interior); ctx.fill_preserve(); ctx.clip()
    ell(ctx, cx, cy + bh * .85, bw * .7, bh * .55); src(ctx, lengua); ctx.fill()
    if dientes and a > .3:
        ctx.rectangle(cx - bw, cy - bh, 2 * bw, bh * .5); src(ctx, '#FFFFFF'); ctx.fill()
    ctx.restore()
    if linea:
        ctx.append_path(path); src(ctx, linea); ctx.set_line_width(lw); ctx.stroke()


def brazo(ctx, x0, y0, largo, ang, grosor, color, mano_r, lado, p, linea=TINTA, lw=8, mano_col=None):
    """ang: 0 = colgando, π/2 = horizontal hacia afuera, π = arriba. Brazo fideo con curva."""
    a = ang * lado
    x1 = x0 + math.sin(a) * largo; y1 = y0 + math.cos(a) * largo
    bend = .22 * largo * math.sin(p.t * 3.1 + lado) * (.6 if p.habla else .3)
    mx = (x0 + x1) / 2 + math.cos(a) * bend * lado; my = (y0 + y1) / 2 - math.sin(a) * bend * lado
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if linea:
        ctx.move_to(x0, y0); ctx.curve_to(mx, my, mx, my, x1, y1); src(ctx, linea); ctx.set_line_width(grosor + lw * 2); ctx.stroke()
    ctx.move_to(x0, y0); ctx.curve_to(mx, my, mx, my, x1, y1); src(ctx, color); ctx.set_line_width(grosor); ctx.stroke()
    ell(ctx, x1, y1, mano_r, mano_r); pintar(ctx, mano_col or color, linea, lw)
    return x1, y1


def gotas(ctx, p, cx, cy, r, n=7, seed=3):
    """Gotitas de agua sobre el cuerpo cuando está mojado (y chorreando)."""
    if p.mojado <= .02: return
    rnd = random.Random(seed)
    for i in range(n):
        ang = rnd.uniform(0, TAU); d = rnd.uniform(.35, .9) * r
        x = cx + math.cos(ang) * d; y = cy + math.sin(ang) * d + (p.t * 40 * rnd.uniform(.5, 1.5)) % (r * .5)
        s = rnd.uniform(7, 13) * p.mojado
        ctx.move_to(x, y - s * 1.6); ctx.curve_to(x + s, y - s * .2, x + s, y + s, x, y + s)
        ctx.curve_to(x - s, y + s, x - s, y - s * .2, x, y - s * 1.6); ctx.close_path()
        src(ctx, '#BFE9FF', .9); ctx.fill_preserve(); src(ctx, '#FFFFFF', .9); ctx.set_line_width(2); ctx.stroke()


def sudor(ctx, p, x, y, s=16):
    if 'sudor' not in p.extra: return
    k = (p.t * 1.3) % 1
    yy = y + k * 60
    ctx.move_to(x, yy - s * 1.6); ctx.curve_to(x + s, yy - s * .2, x + s, yy + s, x, yy + s); ctx.curve_to(x - s, yy + s, x - s, yy - s * .2, x, yy - s * 1.6)
    src(ctx, '#8FD3FF', 1 - k * .6); ctx.fill_preserve(); src(ctx, TINTA, 1 - k * .6); ctx.set_line_width(4); ctx.stroke()


def antiparras(ctx, cx, cy, sep, r, ancho, lw=7):
    ctx.set_line_width(14); src(ctx, '#FF4FA3'); ctx.move_to(cx - ancho, cy + 4); ctx.line_to(cx + ancho, cy + 4); ctx.stroke()
    for s in (-1, 1):
        ell(ctx, cx + s * sep, cy, r, r * .85); pintar(ctx, '#7FE3FF', TINTA, lw, .95)
        ell(ctx, cx + s * sep - r * .3, cy - r * .3, r * .28, r * .2); src(ctx, '#FFFFFF', .85); ctx.fill()


def flotador(ctx, cx, cy, rx, ry, c1='#FF5A5F', c2='#FFFFFF', lw=8, linea=TINTA):
    """Salvavidas a rayas alrededor de la cintura (se dibuja en dos mitades: atrás y adelante)."""
    for i in range(8):
        a0 = i * TAU / 8; a1 = a0 + TAU / 8
        ctx.save(); ctx.translate(cx, cy); ctx.scale(1, ry / rx)
        ctx.arc(0, 0, rx, a0, a1); ctx.arc_negative(0, 0, rx * .62, a1, a0); ctx.close_path(); ctx.restore()
        src(ctx, c1 if i % 2 == 0 else c2); ctx.fill()
    ctx.save(); ctx.translate(cx, cy); ctx.scale(1, ry / rx)
    ctx.new_sub_path(); ctx.arc(0, 0, rx, 0, TAU); ctx.new_sub_path(); ctx.arc(0, 0, rx * .62, 0, TAU); ctx.restore()
    if linea: src(ctx, linea); ctx.set_line_width(lw); ctx.stroke()
    else: ctx.new_path()
    ctx.save(); ctx.translate(cx, cy); ctx.scale(1, ry / rx); ctx.arc(0, 0, rx * .82, TAU * .58, TAU * .7); ctx.restore()
    src(ctx, '#FFFFFF', .6); ctx.set_line_width(rx * .1); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()


def sombra(ctx, ancho, altura=0.0):
    k = max(.25, 1 - altura / 700)
    ell(ctx, 0, 0, ancho * k, ancho * .16 * k)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, ancho * k); g.add_color_stop_rgba(0, 0, 0, 0, .42 * k); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.save(); ctx.scale(1, .16); ctx.new_path(); ctx.arc(0, 0, ancho * k, 0, TAU); ctx.restore(); ctx.set_source(g); ctx.fill()


# ------------------------------------------------------------------ estilos

class Personaje:
    alto = 520           # alto aprox. a escala 1 (para encuadrar)
    cara = (0, -280)     # centro de la cara (para mirar, reacciones)
    ancho = 170          # medio ancho (sombra, flotador)
    cintura = -150       # altura del flotador
    pixel = 0            # >0: se dibuja en grilla de pixel (estilo pixel)
    voz = 'nena'
    nombre = ''

    def dibujar(self, ctx, p): raise NotImplementedError


class Cubo(Personaje):
    alto, cara, ancho, cintura = 400, (0, -275), 175, -120

    def __init__(self, nombre='Cubi', color='#3DD6A0', malla='#2F6BFF', voz='cubo', moño=False):
        self.nombre, self.color, self.malla, self.voz, self.moño = nombre, color, malla, voz, moño

    def dibujar(self, ctx, p):
        c = self.color; osc = mezclar(c, '#000000', .28); cla = mezclar(c, '#FFFFFF', .35)
        for s in (-1, 1):   # piernas
            rrect(ctx, s * 70 - 26, -80, 52, 78, 22); pintar(ctx, osc)
            ell(ctx, s * 76, -6, 44, 17); pintar(ctx, osc)
        lw_ang = (p.brazo_i, p.brazo_d)
        for s, ang in ((-1, lw_ang[0]), (1, lw_ang[1])):
            brazo(ctx, s * 160, -215, 125, ang, 24, c, 27, s, p)
        rrect(ctx, -170, -395, 340, 325, 74); ctx.set_source(grad_v(ctx, -395, -70, cla, c)); ctx.fill_preserve()
        ctx.save(); ctx.clip()
        ctx.rectangle(-180, -150, 360, 90); src(ctx, self.malla); ctx.fill()                       # malla
        for y in (-128, -100):
            ctx.rectangle(-180, y, 360, 7); src(ctx, '#FFFFFF', .85); ctx.fill()
        ell(ctx, 110, -110, 120, 260); src(ctx, '#000000', .08); ctx.fill()                         # sombra lateral
        rrect(ctx, -140, -380, 120, 40, 20); src(ctx, '#FFFFFF', .35); ctx.fill()                     # brillo
        ctx.restore()
        rrect(ctx, -170, -395, 340, 325, 74); src(ctx, TINTA); ctx.set_line_width(10); ctx.stroke()
        for s in (-1, 1):
            ell(ctx, s * 112, -205, 30, 18); src(ctx, '#FF6F91', .45); ctx.fill()
        ojos(ctx, 0, -278, 64, 44, 52, p, c)
        boca(ctx, 0, -190, 120, p)
        if self.moño:
            for s in (-1, 1):
                ctx.move_to(118, -398); ctx.line_to(118 + s * 52, -428); ctx.line_to(118 + s * 52, -368); ctx.close_path(); pintar(ctx, '#FFD23F', TINTA, 7)
            ell(ctx, 118, -398, 17, 17); pintar(ctx, '#FF8A3D', TINTA, 7)
        if 'antiparras' in p.extra: antiparras(ctx, 0, -360, 62, 36, 172)
        sudor(ctx, p, 150, -380)
        gotas(ctx, p, 0, -240, 160)


class Bola(Personaje):
    alto, cara, ancho, cintura = 420, (0, -235), 175, -150

    def __init__(self, nombre='Burbu', color='#4FC3F7', voz='bola', rayos=False, rulo=True):
        self.nombre, self.color, self.voz, self.rayos, self.rulo = nombre, color, voz, rayos, rulo

    def dibujar(self, ctx, p):
        c = self.color; osc = mezclar(c, '#000000', .3); cla = mezclar(c, '#FFFFFF', .55)
        cy, r = -205, 178
        if self.rayos:                                  # solcito: rayos que giran despacio
            ctx.save(); ctx.translate(0, cy); ctx.rotate(p.t * .6)
            for i in range(12):
                ctx.save(); ctx.rotate(i * TAU / 12)
                ctx.move_to(-22, -r - 8); ctx.line_to(0, -r - 62 - 10 * math.sin(p.t * 4 + i)); ctx.line_to(22, -r - 8); ctx.close_path()
                pintar(ctx, '#FFB020', TINTA, 7); ctx.restore()
            ctx.restore()
        for s in (-1, 1):
            ell(ctx, s * 62, -14, 52, 24); pintar(ctx, osc)
        for s, ang in ((-1, p.brazo_i), (1, p.brazo_d)):
            brazo(ctx, s * 165, -190, 110, ang, 20, c, 25, s, p)
        ell(ctx, 0, cy, r, r)
        g = cairo.RadialGradient(-60, cy - 80, 10, 0, cy, r * 1.05); g.add_color_stop_rgba(0, *rgb(cla)); g.add_color_stop_rgba(.55, *rgb(c)); g.add_color_stop_rgba(1, *rgb(osc))
        ctx.set_source(g); ctx.fill_preserve(); src(ctx, TINTA); ctx.set_line_width(10); ctx.stroke()
        ell(ctx, -75, cy - 105, 48, 26); src(ctx, '#FFFFFF', .65); ctx.fill()                         # brillo de burbuja
        ell(ctx, -30, cy - 128, 13, 9); src(ctx, '#FFFFFF', .75); ctx.fill()
        if self.rulo:
            ctx.set_line_width(13); ctx.set_line_cap(cairo.LINE_CAP_ROUND); src(ctx, TINTA)
            ctx.move_to(0, cy - r + 4); ctx.curve_to(-8, cy - r - 60, 60, cy - r - 70, 40, cy - r - 30); ctx.curve_to(26, cy - r - 8, 8, cy - r - 30, 22, cy - r - 44); ctx.stroke()
        for s in (-1, 1):
            ell(ctx, s * 108, -160, 30, 18); src(ctx, '#FF5C8A', .4); ctx.fill()
        ojos(ctx, 0, -238, 62, 46, 56, p, mezclar(c, '#FFFFFF', .1))
        boca(ctx, 0, -140, 112, p)
        if 'antiparras' in p.extra: antiparras(ctx, 0, -310, 62, 38, 176)
        sudor(ctx, p, 140, -330)
        gotas(ctx, p, 0, cy, r)


class Carpincho(Personaje):
    """Cartoon plano: sin contorno, formas sólidas y sombras planas."""
    alto, cara, ancho, cintura, voz, nombre = 500, (0, -395), 180, -170, 'carpincho', 'Carpi'

    def dibujar(self, ctx, p):
        c, osc, cla, hocico = '#A0704A', '#7E5434', '#C89B73', '#8A5C3B'
        for s in (-1, 1):
            rrect(ctx, s * 82 - 40, -60, 80, 60, 26); pintar(ctx, osc, None)
        for s, ang in ((-1, p.brazo_i), (1, p.brazo_d)):
            brazo(ctx, s * 150, -230, 95, ang, 38, osc, 24, s, p, linea=None)
        ell(ctx, 0, -195, 180, 200); pintar(ctx, c, None)
        ctx.save(); ell(ctx, 0, -195, 180, 200); ctx.clip(); ell(ctx, 120, -150, 110, 230); src(ctx, osc, .55); ctx.fill(); ctx.restore()
        ell(ctx, 0, -150, 105, 120); pintar(ctx, cla, None)                                          # panza
        for s in (-1, 1):
            ell(ctx, s * 112, -478, 30, 24); pintar(ctx, osc, None); ell(ctx, s * 112, -474, 15, 11); pintar(ctx, '#5C3A22', None)
        rrect(ctx, -148, -500, 296, 230, 104); pintar(ctx, c, None)                                   # cabeza
        ctx.save(); rrect(ctx, -148, -500, 296, 230, 104); ctx.clip(); ell(ctx, 130, -380, 70, 160); src(ctx, osc, .45); ctx.fill(); ctx.restore()
        rrect(ctx, -118, -372, 236, 118, 58); pintar(ctx, hocico, None)                               # hocico
        rrect(ctx, -46, -364, 92, 40, 20); pintar(ctx, '#2A1A10', None)                               # nariz
        for s in (-1, 1): ell(ctx, s * 20, -346, 8, 6); pintar(ctx, '#5C3A22', None)
        ojos(ctx, 0, -415, 70, 20, 22, p, c, iris='#1A0F08', lw=0, linea=None, cejas=True, ceja_col='#5C3A22')
        boca(ctx, 0, -292, 74, p, lw=0, linea=None, interior='#3A1414', lengua='#E86A7E', dientes=False)
        if 'mandarina' in p.extra:                                                                    # el clásico: algo en la cabeza
            ell(ctx, 30, -526, 40, 34); pintar(ctx, '#FF9F1C', None); ell(ctx, 18, -540, 12, 8); src(ctx, '#FFFFFF', .4); ctx.fill()
            ctx.move_to(32, -558); ctx.curve_to(52, -590, 80, -580, 70, -560); ctx.close_path(); pintar(ctx, '#3BB273', None)
        if 'antiparras' in p.extra: antiparras(ctx, 0, -440, 70, 30, 150, lw=0)
        sudor(ctx, p, 150, -470)
        gotas(ctx, p, 0, -250, 170)


class Pinguino(Personaje):
    alto, cara, ancho, cintura, voz, nombre = 470, (0, -360), 165, -170, 'pinguino', 'Pingo'

    def dibujar(self, ctx, p):
        negro, blanco, nar = '#22304A', '#F7F9FC', '#FF9F1C'
        for s in (-1, 1):
            ell(ctx, s * 62, -12, 54, 20); pintar(ctx, nar, None)
        for s, ang in ((-1, p.brazo_i), (1, p.brazo_d)):           # aletas
            ctx.save(); ctx.translate(s * 150, -250); ctx.rotate(-ang * s * .9 + s * .15)
            ell(ctx, 0, 70, 30, 85); pintar(ctx, negro, None); ctx.restore()
        ell(ctx, 0, -235, 165, 235); pintar(ctx, negro, None)
        ell(ctx, 0, -200, 118, 185); pintar(ctx, blanco, None)
        ctx.save(); ell(ctx, 0, -235, 165, 235); ctx.clip(); ell(ctx, 150, -200, 60, 260); src(ctx, '#000000', .18); ctx.fill(); ctx.restore()
        for s in (-1, 1): ell(ctx, s * 92, -300, 26, 15); src(ctx, '#FF7FA8', .45); ctx.fill()
        ojos(ctx, 0, -372, 52, 30, 34, p, negro, iris='#111827', lw=0, linea=None, ceja_col='#111827')
        a = (p.abre if p.habla else (.5 if p.emo == 'sorpresa' else 0)) * 42
        ctx.move_to(-46, -318); ctx.curve_to(-20, -350, 20, -350, 46, -318); ctx.curve_to(20, -304 - a * .2, -20, -304 - a * .2, -46, -318); pintar(ctx, nar, None)
        if a > 2:
            ell(ctx, 0, -312 + a * .45, 30, a * .45); pintar(ctx, '#7A1F2B', None)
        ctx.move_to(-38, -314 + a); ctx.curve_to(-14, -300 + a, 14, -300 + a, 38, -314 + a); ctx.curve_to(14, -292 + a, -14, -292 + a, -38, -314 + a); pintar(ctx, '#E07B00', None)
        if 'anteojos' in p.extra:                                 # anteojos de sol en la frente
            ctx.set_line_width(8); src(ctx, '#111827'); ctx.move_to(-92, -430); ctx.line_to(92, -430); ctx.stroke()
            for s in (-1, 1): rrect(ctx, s * 52 - 38, -452, 76, 44, 16); pintar(ctx, '#111827', None); ell(ctx, s * 52 - 14, -440, 10, 6); src(ctx, '#FFFFFF', .5); ctx.fill()
        if 'antiparras' in p.extra: antiparras(ctx, 0, -440, 56, 30, 150, lw=0)
        sudor(ctx, p, 132, -440)
        gotas(ctx, p, 0, -260, 160)


class Bebe(Personaje):
    alto, cara, ancho, cintura = 500, (0, -330), 150, -120

    def __init__(self, nombre='Tomi', piel='#FFD1B0', malla='#36B5F0', pelo='#7A4A2A', voz='bebe', colitas=False, manguitos=True):
        self.nombre, self.piel, self.malla, self.pelo, self.voz, self.colitas, self.manguitos = nombre, piel, malla, pelo, voz, colitas, manguitos

    def dibujar(self, ctx, p):
        pl = self.piel; osc = mezclar(pl, '#B5654A', .35); lw = 7
        for s in (-1, 1):
            ell(ctx, s * 52, -40, 44, 42); pintar(ctx, pl, TINTA, lw)
            ell(ctx, s * 60, -6, 36, 16); pintar(ctx, osc, TINTA, lw)
        for s, ang in ((-1, p.brazo_i), (1, p.brazo_d)):
            x1, y1 = brazo(ctx, s * 92, -175, 82, ang, 34, pl, 22, s, p, lw=lw)
            if self.manguitos:
                xm = s * 92 + (x1 - s * 92) * .45; ym = -175 + (y1 + 175) * .45
                ell(ctx, xm, ym, 33, 26); pintar(ctx, '#FF8A3D', TINTA, lw); ell(ctx, xm - 8, ym - 8, 10, 6); src(ctx, '#FFFFFF', .6); ctx.fill()
        ell(ctx, 0, -125, 108, 108); pintar(ctx, pl, TINTA, lw)
        ctx.save(); ell(ctx, 0, -125, 108, 108); ctx.clip()
        if self.colitas:                                    # malla enteriza con volado
            ctx.rectangle(-120, -175, 240, 200); src(ctx, self.malla); ctx.fill()
            for i in range(7): ell(ctx, -96 + i * 32, -175, 18, 12); src(ctx, '#FFFFFF', .9); ctx.fill()
            for x, y in ((-40, -110), (30, -70), (55, -140), (-60, -50)): ell(ctx, x, y, 9, 9); src(ctx, '#FFFFFF', .8); ctx.fill()
        else:                                               # pañal de agua
            ctx.rectangle(-120, -95, 240, 120); src(ctx, self.malla); ctx.fill()
            for x in (-60, 0, 60): ell(ctx, x, -60, 12, 12); src(ctx, '#FFE066'); ctx.fill()
        ctx.restore()
        ell(ctx, 0, -125, 108, 108); src(ctx, TINTA); ctx.set_line_width(lw); ctx.stroke()
        cy, R = -335, 150
        for s in (-1, 1): ell(ctx, s * 147, cy + 10, 26, 32); pintar(ctx, pl, TINTA, lw)
        if self.colitas:
            for s in (-1, 1):
                ell(ctx, s * 128, cy - 112, 38, 34); pintar(ctx, self.pelo, TINTA, lw)
                for k in (-1, 1):
                    ctx.move_to(s * 128, cy - 140); ctx.line_to(s * 128 + k * 34, cy - 160); ctx.line_to(s * 128 + k * 34, cy - 120); ctx.close_path(); pintar(ctx, '#FF5FA2', TINTA, 6)
                ell(ctx, s * 128, cy - 140, 11, 11); pintar(ctx, '#FF2E88', TINTA, 5)
        ell(ctx, 0, cy, R, R * .96); ctx.set_source(grad_v(ctx, cy - R, cy + R, mezclar(pl, '#FFFFFF', .25), pl)); ctx.fill_preserve()
        src(ctx, TINTA); ctx.set_line_width(lw); ctx.stroke()
        ctx.save(); ell(ctx, 0, cy, R, R * .96); ctx.clip()           # flequillo / pelito
        ell(ctx, 0, cy - R * 1.02, R * .95, R * .42); src(ctx, self.pelo); ctx.fill(); ctx.restore()
        if not self.colitas:                                             # el rulito
            ctx.set_line_width(12); ctx.set_line_cap(cairo.LINE_CAP_ROUND); src(ctx, self.pelo)
            ctx.move_to(0, cy - R + 6); ctx.curve_to(-10, cy - R - 55, 55, cy - R - 60, 38, cy - R - 22); ctx.curve_to(26, cy - R - 4, 10, cy - R - 26, 24, cy - R - 36); ctx.stroke()
        for s in (-1, 1): ell(ctx, s * 88, cy + 52, 32, 21); src(ctx, '#FF6F8E', .5); ctx.fill()
        ojos(ctx, 0, cy + 2, 56, 36, 44, p, pl, iris='#3B2A1E', lw=6)
        ell(ctx, 0, cy + 40, 9, 6); src(ctx, osc); ctx.fill()                         # naricita
        boca(ctx, 0, cy + 82, 84, p, lw=6)
        if 'antiparras' in p.extra: antiparras(ctx, 0, cy - 70, 56, 34, 150)
        sudor(ctx, p, 130, cy - 80)
        gotas(ctx, p, 0, cy, R * .9)


# ------------------------------------------------------------------ pixel art

PX = 14   # tamaño del pixel en pantalla


class Pixel(Personaje):
    """Se dibuja en una grilla chica (1 unidad = 1 pixel) sin suavizado; motor.py la agranda por PX sin filtro."""
    pixel = PX
    alto, cara, ancho, cintura = 40 * PX, (0, -31 * PX), 9 * PX, -12 * PX

    def __init__(self, nombre='Pixi', tipo='nene', voz='pixel'):
        self.nombre, self.tipo, self.voz = nombre, tipo, voz

    @staticmethod
    def r(ctx, x, y, w, h, c):
        ctx.rectangle(round(x), round(y), max(1, round(w)), max(1, round(h))); src(ctx, c); ctx.fill()

    def contorno(self, ctx, partes):
        for x, y, w, h, c in partes: self.r(ctx, x - 1, y - 1, w + 2, h + 2, '#141021')
        for x, y, w, h, c in partes: self.r(ctx, x, y, w, h, c)

    def brazo_px(self, ctx, x0, y0, ang, lado, c, L=8):
        pts = []
        a = ang * lado
        for i in range(L):
            pts.append((x0 + math.sin(a) * i, y0 + math.cos(a) * i))
        for x, y in pts: self.r(ctx, x - 2, y - 2, 4, 4, '#141021')
        for x, y in pts: self.r(ctx, x - 1, y - 1, 2, 2, c)
        x, y = pts[-1]; self.r(ctx, x - 2, y - 2, 4, 4, '#141021'); self.r(ctx, x - 1.5, y - 1.5, 3, 3, c)

    def dibujar(self, ctx, p):
        ctx.set_antialias(cairo.ANTIALIAS_NONE)
        if self.tipo == 'pato': return self.pato(ctx, p)
        piel, gorra, gorra2, malla = '#F2B27E', '#E43B44', '#A82432', '#2F7BFF'
        for s, ang in ((-1, p.brazo_i), (1, p.brazo_d)): self.brazo_px(ctx, s * 7, -20, ang, s, piel)
        self.contorno(ctx, [(-5, -7, 3, 7, piel), (2, -7, 3, 7, piel), (-6, -1, 4, 1, '#FFFFFF'), (2, -1, 4, 1, '#FFFFFF'),
                            (-6, -21, 12, 10, piel), (-6, -12, 12, 5, malla), (-7, -35, 14, 14, piel), (-8, -38, 16, 5, gorra), (1, -34, 11, 2, gorra2)])
        self.r(ctx, -6, -10, 12, 1, '#FFFFFF')                                       # raya de la malla
        self.r(ctx, -6, -21, 3, 10, '#D99464')                                       # sombra pixel
        mx = round(p.mira[0])
        if p.parpado > .5: self.r(ctx, -4 + mx, -28, 3, 1, '#141021'); self.r(ctx, 2 + mx, -28, 3, 1, '#141021')
        else:
            h = 4 if p.emo == 'sorpresa' else 3
            for x in (-4, 2):
                self.r(ctx, x + mx, -30, 2, h, '#141021'); self.r(ctx, x + mx, -30, 1, 1, '#FFFFFF')
        self.r(ctx, -6, -25, 2, 1, '#FF7F9E'); self.r(ctx, 5, -25, 2, 1, '#FF7F9E')
        self.boca_px(ctx, p, 0, -24)
        if 'antiparras' in p.extra:
            self.r(ctx, -7, -33, 14, 1, '#FF4FA3'); self.r(ctx, -5, -34, 3, 3, '#7FE3FF'); self.r(ctx, 2, -34, 3, 3, '#7FE3FF')
        if 'sudor' in p.extra:
            k = int(p.t * 8) % 6; self.r(ctx, 8, -34 + k, 2, 2, '#8FD3FF')
        if p.mojado > .1:
            for i, (x, y) in enumerate(((-8, -26), (7, -18), (-3, -36), (5, -8))):
                self.r(ctx, x, y + int(p.t * 10 + i * 3) % 4, 1, 2, '#BFE9FF')

    def boca_px(self, ctx, p, cx, cy):
        a = p.abre if p.habla else (.6 if p.emo == 'sorpresa' else 0)
        if a < .15:
            if p.emo in ('feliz', 'normal', 'pillo'):
                self.r(ctx, cx - 2, cy, 4, 1, '#141021'); self.r(ctx, cx - 3, cy - 1, 1, 1, '#141021'); self.r(ctx, cx + 2, cy - 1, 1, 1, '#141021')
            else: self.r(ctx, cx - 2, cy, 4, 1, '#141021')
            return
        w = 2 if p.vocal in 'ou' else 4; h = 1 + round(a * 3)
        self.r(ctx, cx - w / 2 - 1, cy - 1, w + 2, h + 2, '#141021'); self.r(ctx, cx - w / 2, cy, w, h, '#7A1F3D')
        if h > 2: self.r(ctx, cx - w / 2, cy + h - 1, w, 1, '#FF7D97')

    def pato(self, ctx, p):
        am, am2, nar = '#FFD23F', '#E8A817', '#FF8A1F'
        for s, ang in ((-1, p.brazo_i), (1, p.brazo_d)): self.brazo_px(ctx, s * 8, -16, ang * .8, s, am, L=6)
        self.contorno(ctx, [(-4, -2, 3, 2, nar), (1, -2, 3, 2, nar), (-9, -19, 18, 17, am), (-6, -33, 12, 14, am)])
        self.r(ctx, 3, -19, 6, 17, am2); self.r(ctx, 2, -33, 4, 14, am2)
        a = p.abre if p.habla else 0
        h = round(a * 3)
        self.contorno(ctx, [(-3, -25, 9, 2, nar), (-3, -23 + h, 8, 2, '#E06A00')])
        if h: self.r(ctx, -2, -23, 6, h, '#7A1F3D')
        mx = round(p.mira[0])
        if p.parpado > .5: self.r(ctx, -3 + mx, -29, 3, 1, '#141021')
        else: self.r(ctx, -2 + mx, -30, 2, 3 if p.emo == 'sorpresa' else 2, '#141021'); self.r(ctx, -2 + mx, -30, 1, 1, '#FFFFFF')
        self.r(ctx, -5, -32, 2, 1, '#141021') if p.emo == 'preocupado' else None
        # flotador pixel
        for i, x in enumerate(range(-12, 12, 3)):
            self.r(ctx, x, -11, 3, 4, '#E43B44' if i % 2 == 0 else '#FFFFFF')
        self.r(ctx, -13, -12, 26, 1, '#141021'); self.r(ctx, -13, -7, 26, 1, '#141021')
        if 'sudor' in p.extra:
            k = int(p.t * 8) % 6; self.r(ctx, 8, -34 + k, 2, 2, '#8FD3FF')


# ------------------------------------------------------------------ catálogo

def crear(estilo, quien=None):
    cat = {
        'cubo': {'cubi': lambda: Cubo('Cubi', '#3DD6A0', '#2F6BFF', 'cubo'), 'cuqui': lambda: Cubo('Cuqui', '#FF8FA3', '#7B4DFF', 'cuba', moño=True)},
        'bola': {'burbu': lambda: Bola('Burbu', '#53C7F5', 'bola'), 'soli': lambda: Bola('Soli', '#FFD23F', 'nena', rayos=True, rulo=False)},
        'pixel': {'pixi': lambda: Pixel('Pixi', 'nene', 'pixel'), 'patito': lambda: Pixel('Patito', 'pato', 'pato')},
        'animal': {'carpi': lambda: Carpincho(), 'pingo': lambda: Pinguino()},
        'bebe': {'tomi': lambda: Bebe('Tomi', voz='bebe'), 'lola': lambda: Bebe('Lola', malla='#FF6FB5', pelo='#3B2416', voz='beba', colitas=True, manguitos=False)},
    }
    opciones = cat[estilo]
    return opciones[quien]() if quien in opciones else list(opciones.values())[0]


ESTILOS = ('cubo', 'bola', 'pixel', 'animal', 'bebe')
