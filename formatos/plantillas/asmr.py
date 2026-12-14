"""ASMR y satisfactorio: macros del agua y del plástico (crop 1,8–2,4x con deriva lenta), cámara lenta, sonido de agua
al frente (chorro + gotas + burbujas sintetizados), casi sin texto. La voz dice solo el CTA, al final."""
import random
import base as B


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'rip'); rnd = random.Random(seed)
    tmp = B.tmpdir('asmr_')
    wav0, words0, Dv = B.voz(spec_dir, tmp, B.R.DUR_MAX[red])
    CUERPO = 15.5
    TOT = CUERPO + Dv + .5
    # la voz (solo CTA) entra al final
    wav = f'{tmp}/voz_d.wav'
    B.sh('ffmpeg', '-v', 'error', '-y', '-i', wav0, '-af', f'adelay={int(CUERPO * 1000)},apad=pad_dur=1', '-t', f'{TOT:.3f}', wav)
    words = [[w, round(a + CUERPO, 3), round(b + CUERPO, 3)] for w, a, b in words0]
    cuts = B.plan_cortes(CUERPO, rnd, lo=1.3, hi=1.95) + [TOT]
    segs = B.segmentos(cuts)
    clips = B.tomas(prod, len(segs) + 6, seed + 3)
    clips = sorted(clips, key=lambda c: 'editor' in c['tags'])[:len(segs)]       # primero las de producto solo (agua y plástico)
    random.Random(seed).shuffle(clips)
    grade = 'eq=saturation=1.18:contrast=1.08,unsharp=5:5:0.9'
    partes, fx = [], [(0, 'plip', 1.0), (.18, 'plip', .6)]
    for i, (a, b) in enumerate(segs):
        d = b - a; c = clips[i % len(clips)]; last = i == len(segs) - 1; climax = i == len(segs) - 2
        sp = .5 if (i % 2 == 0 and not last) else .75
        src = B.toma(c, B.W, B.H, d + .1, rnd, speed=sp, extra='tmix=frames=2' if sp < .6 else '', modo='recorte')
        z0 = rnd.uniform(1.7, 2.1); z1 = z0 + rnd.choice([.25, -.2])
        vf = B.zoom_vf(d, z0, z1, cx=rnd.uniform(.25, .75), cy=rnd.uniform(.3, .75)) + ',' + grade
        if last: vf = B.zoom_vf(d, 1.5, 1.6) + ',' + grade + ',boxblur=16:2,eq=brightness=-0.15'
        partes.append(B.seg(src, f'{tmp}/p{i:02d}.mp4', d, vf))
        for _ in range(rnd.randint(2, 5)): fx.append((a + rnd.uniform(0, d), rnd.choice(['plip', 'burbuja', 'burbuja']), rnd.uniform(.3, .7)))
        if climax: fx.append((a + .15, 'splash', 1.0))
    mudo = B.concat(partes, f'{tmp}/mudo0.mp4')
    A = B.ASS()
    A.estilo('G', 'Marea Sans Black', 76, '#FFFFFF', borde=0, sombra=3, spacing=12).estilo('g', 'Marea Sans XB', 46, '#FFFFFF', sombra=2, spacing=4)
    A.txt(0, 3.2, 'G', (spec.get('gancho') or 'SUBÍ EL VOLUMEN').upper(), B.W // 2, 420, '\\fad(0,300)\\blur0.6')
    A.forma(0, 3.2, B.rect(160, 6), '#FFFFFF', (B.W - 160) // 2, 475, tags='\\fad(0,300)')
    A.txt(.7, 3.6, 'g', 'esperá la última gota', B.W // 2, 545, '\\fad(250,300)\\alpha&H30&')
    B.cierre_ass(cuts[-2], TOT, prod, A, paleta=('#000000', '#FFFFFF', '#FFE600'), fuente='Marea Sans XB')
    mudo2 = B.quemar(mudo, A.guardar(f'{tmp}/g.ass'), f'{tmp}/mudo.mp4')
    amb = B.sonido.ambiente(TOT + 1, f'{tmp}/amb.wav', 'agua')
    B.cerrar(mudo2, wav, words, out, tmp, cama='pad', cama_db=-24, sfx=fx, ambiente=amb, ambiente_db=-9, sub_y=1500)
    return B.informe(out, ficha, words, cuts, gancho_hasta=0.0, red=red)
