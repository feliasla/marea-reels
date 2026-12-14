"""Real / UGC nativo: celular en mano (temblor + zoom digital), jump cuts sobre la misma toma, grano de celular,
textos con la caja blanca nativa de la app, sin música (ambiente de patio). Tomas reales; la voz es de Marea, no de un cliente."""
import random
import base as B


def caja_nativa(A, a, b, texto, y, size=60, tags=''):
    """Texto negro en caja blanca redondeada, como los textos nativos de TikTok/Reels."""
    A.estilo(f'N{size}', 'Marea Sans XB', size, '#111111', caja=True, caja_col='#FFFFFF', caja_a=0x00)
    A.txt(a, b, f'N{size}', texto, B.W // 2, y, '\\fad(60,0)' + tags, capa=4)


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'rip'); rnd = random.Random(seed)
    tmp = B.tmpdir('ugc_')
    wav, words, D = B.voz(spec_dir, tmp, B.R.DUR_MAX[red])
    F = B.frases(words)
    cta_t = next((f[0][1] for f in F if 'ncontralo' in f[0][0]), D) - .05
    TOT = D + .45
    cuts = B.plan_cortes(cta_t, rnd, [f[0][1] - .04 for f in F], lo=1.0, hi=1.8) + [TOT]
    segs = B.segmentos(cuts)
    base_clips = B.tomas(prod, max(3, len(segs) // 2 + 1), seed)
    look = 'eq=gamma=1.04:saturation=1.06:contrast=1.03,noise=alls=7:allf=t,vignette=PI/5'
    partes, prev = [], None
    k = 0
    for i, (a, b) in enumerate(segs):
        d = b - a; last = i == len(segs) - 1
        jump = prev is not None and rnd.random() < .45 and not last
        if jump:            # jump cut: la misma toma, un poco más adelante y más cerca
            c, ss, z = prev[0], prev[1] + prev[2] + .25, (1.18, 1.26)
            if ss + d > c['dur']: jump = False
        if not jump:
            c = base_clips[k % len(base_clips)]; k += 1
            ss = rnd.uniform(0, max(0, c['dur'] - d - .3)); z = (1.04, 1.12)
        src = B.toma(c, B.W, B.H, d + .1, rnd, ss=ss)
        vf = B.zoom_vf(d, *z, cx=rnd.uniform(.4, .6), cy=rnd.uniform(.35, .6), shake=1.1, seed=i) + ',' + look
        if last: vf += ',boxblur=10:1'
        partes.append(B.seg(src, f'{tmp}/p{i:02d}.mp4', d, vf))
        prev = (c, ss, d)
    mudo = B.concat(partes, f'{tmp}/mudo0.mp4')
    A = B.ASS()
    gancho = (spec.get('gancho') or ' '.join(w[0] for w in F[0])).strip()
    caja_nativa(A, 0, cuts[1] + 1.2, gancho[:1].upper() + gancho[1:].lower(), 360, 70, '\\fscx110\\fscy110\\t(0,120,\\fscx100\\fscy100)')
    # remate: la palabra fuerte de la última frase antes del CTA, en caja nativa chica
    if len(F) > 3:
        f = F[-2]; caja_nativa(A, f[0][1], cta_t, B.C.clave(f).lower(), 470, 50)
    ct = cuts[-2]
    caja_nativa(A, ct, TOT, 'Encontralo en', 700, 62)
    A.estilo('ML', 'Marea Sans Black', 76, '#1B1B1B', caja=True, caja_col='#FFE600', caja_a=0)
    A.txt(ct + .15, TOT, 'ML', 'Mercado Libre', B.W // 2, 820, '\\fad(60,0)\\fscx80\\fscy80\\t(0,150,\\fscx100\\fscy100)', capa=5)
    caja_nativa(A, ct + .3, TOT, '(Marea) o en la web', 940, 62)
    caja_nativa(A, ct + .45, TOT, 'link en el perfil', 1050, 44)
    mudo2 = B.quemar(mudo, A.guardar(f'{tmp}/g.ass'), f'{tmp}/mudo.mp4')
    amb = B.sonido.ambiente(TOT + 1, f'{tmp}/amb.wav', 'patio')
    fx = [(a, 'click', .25) for a, _ in segs[1::3]]
    B.cerrar(mudo2, wav, words, out, tmp, cama=None, sfx=fx, ambiente=amb, ambiente_db=-20, sin_subs_desde=ct)
    return B.informe(out, ficha, words, cuts, gancho_hasta=min(cuts[1], F[0][-1][2]), red=red)
