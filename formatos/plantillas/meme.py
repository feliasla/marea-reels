"""Memes y trends: barra blanca arriba con el texto del meme en negro ("Nadie:", "Mi hijo a las 8 AM:",
"Expectativa:", "Realidad:"), la toma real abajo como reacción, zoom de golpe + boom en el remate, cuadro congelado,
efectos de meme sintetizados (sin audios de tendencia con derechos). Voz seca leyendo el meme."""
import re, random
import base as B

BAR = 600           # alto de la barra del meme


def etiqueta(f):
    """Texto de la barra: la frase hasta los dos puntos o la primera coma; números dichos -> cifras cortas."""
    t = ' '.join(w[0] for w in f).strip()
    m = re.match(r'^([^:]{2,40}):', t)
    t = (m.group(1) + ':') if m else re.split(r',', t)[0].rstrip('.') + ':'
    t = re.sub(r'\ba las ocho de la mañana\b', 'a las 8 AM', t, flags=re.I)
    return t[:1].upper() + t[1:]


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'parque'); rnd = random.Random(seed)
    tmp = B.tmpdir('meme_')
    wav, words, D = B.voz(spec_dir, tmp, B.R.DUR_MAX[red])
    F = B.frases(words)
    cta_i = next((i for i, f in enumerate(F) if 'ncontralo' in f[0][0]), len(F))
    cta_t = (F[cta_i][0][1] if cta_i < len(F) else D) - .05
    TOT = D + .5
    cuts = B.plan_cortes(cta_t, rnd, [f[0][1] - .04 for f in F], lo=1.0, hi=1.7) + [TOT]
    segs = B.segmentos(cuts)
    real_i = next((i for i, f in enumerate(F) if re.match(r'realidad', f[0][0], re.I)), None)
    real_t = F[real_i][0][1] if real_i is not None else None
    clips = B.tomas(prod, len(segs), seed + 7)
    VH = B.H - BAR
    partes, fx = [], [(0, 'scratch', .7)]
    for i, (a, b) in enumerate(segs):
        d = b - a; c = clips[i % len(clips)]; last = i == len(segs) - 1
        is_real = real_t is not None and a <= real_t + .05 < b + 1.0 and a >= real_t - .05
        src = B.toma(c, B.W, VH, d + .1, rnd, modo='recorte')
        if is_real:      # zoom de golpe + temblor
            vf = B.zoom_vf(d, 1.55, 1.7, cx=.5, cy=.45, shake=1.8, seed=i) + ',eq=saturation=1.3:contrast=1.12'
            fx.append((a, 'boom', .9))
        else:
            vf = B.zoom_vf(d, 1.0, 1.06, cx=.5, cy=.5) + ',eq=saturation=1.06'
        if last: vf += ',boxblur=12:1'
        p = B.seg(src, f'{tmp}/v{i:02d}.mp4', d, vf, w=B.W, h=VH)
        # barra blanca arriba + video abajo
        B.sh('ffmpeg', '-v', 'error', '-y', '-i', p, '-vf', f'pad={B.W}:{B.H}:0:{BAR}:white,setsar=1', '-c:v', 'libx264', '-crf', '17',
             '-preset', 'veryfast', '-pix_fmt', 'yuv420p', f'{tmp}/p{i:02d}.mp4')
        partes.append(f'{tmp}/p{i:02d}.mp4')
    mudo = B.concat(partes, f'{tmp}/mudo0.mp4')
    A = B.ASS()
    A.estilo('M', 'Marea Sans XB', 100, '#000000', borde=0).estilo('MB', 'Marea Sans Black', 150, '#000000')
    # una etiqueta por frase (hasta el CTA), se acumulan como en los memes "Nadie: / Absolutamente nadie: / Mi hijo…"
    oraciones, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r'[.?!…]$', w[0]): oraciones.append(cur); cur = []
    if cur: oraciones.append(cur)
    labels = [(f[0][1] - .03 if i else 0.0, etiqueta(f)) for i, f in enumerate(oraciones) if f[0][1] < cta_t - .1]
    grupos, cur = [], []
    for t, lb in labels:
        if re.match(r'(expectativa|realidad)', lb, re.I) or len(cur) >= 3: grupos.append(cur); cur = []
        cur.append((t, lb))
    if cur: grupos.append(cur)
    grupos = [g for g in grupos if g]
    for gi, g in enumerate(grupos):
        g_end = grupos[gi + 1][0][0] if gi + 1 < len(grupos) else cta_t
        n = len(g)
        for k, (t, lb) in enumerate(g):
            big = re.match(r'(expectativa|realidad)', lb, re.I)
            y = BAR // 2 if n == 1 else int(BAR * (k + .5) / n) + 10
            A.txt(t, g_end, 'MB' if big else 'M', lb.upper() if big else lb, B.W // 2, y,
                  '\\fad(0,0)' + ('\\fscx130\\fscy130\\t(0,120,\\fscx100\\fscy100)' if big else ''))
            if k: fx.append((t, 'pop', .4))
    # cierre estilo meme
    ct = cuts[-2]
    A.forma(ct, TOT, B.rect(B.W, BAR), '#FFFFFF', 0, 0, capa=3)
    A.txt(ct, TOT, 'M', 'Yo buscando dónde comprarla:', B.W // 2, BAR // 2, '\\fscx70\\fscy70', capa=4)
    B.cierre_ass(ct + .1, TOT, prod, A, paleta=('#FFFFFF', '#111111', '#FFE600'), y0=880)
    mudo2 = B.quemar(mudo, A.guardar(f'{tmp}/g.ass'), f'{tmp}/mudo.mp4')
    B.cerrar(mudo2, wav, words, out, tmp, cama='rebote', cama_db=-17, sfx=fx, sub_y=BAR + int(VH * sum(B.C.BANDA) / 2), sin_subs_desde=ct)
    return B.informe(out, ficha, words, cuts, gancho_hasta=min(cuts[1], F[0][-1][2]), red=red)
