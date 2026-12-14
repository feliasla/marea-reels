"""B-roll real con voz: solo tomas reales cortadas al ritmo de la voz (1–2 s), color cálido, zoom lento,
una cámara lenta en la pregunta final, título grande en el gancho y CTA sobre la última toma desenfocada."""
import random
import base as B


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'soak'); rnd = random.Random(seed)
    tmp = B.tmpdir('broll_')
    wav, words, D = B.voz(spec_dir, tmp, B.R.DUR_MAX[red])
    F = B.frases(words)
    cta_t = next((f[0][1] for f in F if 'ncontralo' in f[0][0]), D) - .05
    TOT = D + .2
    cuts = B.plan_cortes(cta_t, rnd, [f[0][1] - .04 for f in F]) + [TOT]
    segs = B.segmentos(cuts)
    clips = B.tomas(prod, len(segs), seed)
    # el gancho con la toma más movida (chicos usando el producto)
    acc = [c for c in clips if 'editor' in c['tags']]
    if acc: clips.remove(acc[0]); clips.insert(0, acc[0])
    lenta = max(range(1, len(segs) - 1), key=lambda i: segs[i][1] - segs[i][0]) if len(segs) > 3 else -1
    partes, fx = [], [(0, 'splash', .8)]
    grade = 'eq=saturation=1.14:contrast=1.06:brightness=0.01,colorbalance=rs=.04:gs=.01:bs=-.05:rm=.03:bm=-.03'
    for i, (a, b) in enumerate(segs):
        d = b - a; c = clips[i % len(clips)]; last = i == len(segs) - 1
        sp = .6 if i == lenta else 1.0
        src = B.toma(c, B.W, B.H, d + .15, rnd, speed=sp)
        z = (1.0, 1.10) if i % 2 == 0 else (1.12, 1.02)
        vf = B.zoom_vf(d, *z, cx=rnd.uniform(.35, .65), cy=rnd.uniform(.3, .6)) + ',' + grade
        if last: vf += ',boxblur=18:2,eq=brightness=-0.12'
        partes.append(B.seg(src, f'{tmp}/p{i:02d}.mp4', d, vf))
        if i and not last and i % 3 == 0: fx.append((a - .12, 'whoosh', .35))
    mudo = B.concat(partes, f'{tmp}/mudo0.mp4')
    A = B.ASS()
    A.estilo('G', 'Anton', 150, '#FFFFFF', borde=0, sombra=0).estilo('G2', 'Marea Sans Black', 54, '#FFFFFF')
    g = (spec.get('gancho') or F[0] and ' '.join(w[0] for w in F[0])).upper()
    partes_g = g.split(', ') if ', ' in g else [g]
    A.forma(0, cuts[1] + .6, B.rect(B.W, 620), '#000000', 0, 0, tags='\\fad(0,200)', alpha=0x70)
    A.txt(0, cuts[1] + .6, 'G', partes_g[0].rstrip(','), B.W // 2, 300, '\\fad(0,200)\\fscx120\\fscy120\\t(0,160,\\fscx100\\fscy100)')
    if len(partes_g) > 1: A.txt(.25, cuts[1] + .6, 'G', partes_g[1], B.W // 2, 470, '\\fad(80,200)\\c&H35E32B&')
    B.cierre_ass(cuts[-2], TOT, prod, A, paleta=('#0B0B0B', '#FFFFFF', '#FFE600'))
    fx.append((cuts[-2], 'pop', .5))
    mudo2 = B.quemar(mudo, A.guardar(f'{tmp}/g.ass'), f'{tmp}/mudo.mp4')
    B.cerrar(mudo2, wav, words, out, tmp, cama='lofi', cama_db=-15, sfx=fx, sin_subs_desde=cuts[-2])
    return B.informe(out, ficha, words, cuts, gancho_hasta=min(cuts[1], F[0][-1][2]), red=red)
