"""UGC con IA realista: tomas image-to-video generadas DESDE LA FOTO REAL del producto (formatos/generadores.py: la IA
mueve cámara, agua y luz; el producto queda igual; sin gente ni chicos generados) intercaladas con tomas reales,
look de celular, texto nativo y rótulo fijo "Imágenes con IA a partir de fotos reales del producto".

Si no hay clave o se llegó al tope diario, las tomas IA se reemplazan por la foto real animada (zoom/paneo, sin IA)
y el video sale rotulado "sin IA"; el informe lo marca en `ia`."""
import os, random
import base as B
import generadores as G


def foto_animada(img, d, out, k):
    """Plan B sin IA: la misma foto real con zoom y paneo lento."""
    z = (1.0, 1.12) if k % 2 == 0 else (1.14, 1.02)
    B.sh('ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', img, '-t', f'{d:.3f}', '-vf',
         f'scale={B.W}:{B.H}:force_original_aspect_ratio=increase,crop={B.W}:{B.H},fps={B.FPS},' + B.zoom_vf(d, *z, cx=.5, cy=.6),
         '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out)
    return out


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'soak'); rnd = random.Random(seed)
    tmp = B.tmpdir('ugcia_')
    wav, words, D = B.voz(spec_dir, tmp, B.R.DUR_MAX[red])
    F = B.frases(words)
    cta_i = next((i for i, f in enumerate(F) if 'ncontralo' in f[0][0]), len(F)); cta_t = (F[cta_i][0][1] if cta_i < len(F) else D) - .05
    TOT = D + .2
    cuts = B.plan_cortes(cta_t, rnd, [f[0][1] - .04 for f in F]) + [TOT]
    segs = B.segmentos(cuts)
    # qué segmentos van con IA: el gancho y la "solución" (desde la frase que nombra el producto), alternando con reales
    nombre = B.NOMBRES.get(prod, prod).lower().split()[0]
    sol_t = next((f[0][1] for f in F if nombre in ' '.join(w[0] for w in f).lower()), cta_t * .6)
    ia_idx = [0] + [i for i, (a, b) in enumerate(segs[:-1]) if a >= sol_t - .05 and i % 2 == 0]
    ia_idx += [i for i in range(2, len(segs) - 1, 4) if i not in ia_idx]
    ia_idx = sorted(set(ia_idx))
    estado = {'ia': True, 'modelo': G.cfg().get('realista', {}).get('modelo'), 'motivo': None}
    try:
        gen = G.pedir(prod, n=min(4, max(2, len(ia_idx) // 2 + 1)), seed=seed)
    except (G.PresupuestoAgotado, G.SinClave) as e:
        estado.update(ia=False, motivo=str(e)); gen = []
        for k, c in enumerate(B.tomas(prod, 3, seed + 5)):
            if not G.FOTOS.get(prod): break
            bgk = f'{tmp}/bg{k}.png'      # fondo: una toma real del mismo producto, desenfocada
            B.sh('ffmpeg', '-v', 'error', '-y', '-ss', '0.5', '-i', f'{B.C.CLIPS}/{c["file"]}', '-frames:v', '1', '-vf', 'boxblur=30:3,eq=brightness=-0.05', bgk)
            try: img, _, _ = G.cuadro_inicial(prod, seed * 31 + k, f'{tmp}/ci{k}.png', fondo=bgk)
            except G.SinClave: img = None
            gen.append(img)
    clips = B.tomas(prod, len(segs), seed)
    look = 'eq=gamma=1.03:saturation=1.08:contrast=1.04,noise=alls=5:allf=t'
    partes, uso = [], {}
    for i, (a, b) in enumerate(segs):
        d = b - a; last = i == len(segs) - 1
        if i in ia_idx and gen and gen[0]:
            g = gen[len(uso) % len(gen)]; off = uso.get(g, 0.0); uso[g] = off + d
            if estado['ia']:
                src = g; vf = f'trim=start={off % max(.1, B.C.dur(g) - d):.2f},setpts=PTS-STARTPTS,' + B.zoom_vf(d, 1.0, 1.05) + ',' + look
                partes.append(B.seg(src, f'{tmp}/p{i:02d}.mp4', d, vf))
            else:
                partes.append(foto_animada(g, d, f'{tmp}/p{i:02d}.mp4', i))
        else:
            c = clips[i % len(clips)]
            src = B.toma(c, B.W, B.H, d + .1, rnd)
            vf = B.zoom_vf(d, 1.03, 1.1, cx=rnd.uniform(.4, .6), cy=.5, shake=.8, seed=i) + ',' + look
            if last: vf += ',boxblur=14:2,eq=brightness=-0.1'
            partes.append(B.seg(src, f'{tmp}/p{i:02d}.mp4', d, vf))
    mudo = B.concat(partes, f'{tmp}/mudo0.mp4')
    A = B.ASS()
    A.estilo('N', 'Marea Sans XB', 68, '#111111', caja=True, caja_col='#FFFFFF', caja_a=0).estilo('IA', 'Marea Sans XB', 30, '#FFFFFF', caja=True, caja_col='#000000', caja_a=0x70)
    g = (spec.get('gancho') or ' '.join(w[0] for w in F[0])).strip()
    A.txt(0, cuts[1] + 1.0, 'N', g[:1].upper() + g[1:].lower(), B.W // 2, 380, '\\fscx110\\fscy110\\t(0,120,\\fscx100\\fscy100)', capa=4)
    rot = 'Imágenes con IA a partir de fotos reales del producto' if estado['ia'] else 'Foto real animada (sin IA: falta clave o presupuesto)'
    for i in ia_idx:
        if i < len(segs) - 1: A.txt(segs[i][0], segs[i][1], 'IA', rot, B.W // 2, 1640 - 120, capa=4)
    B.cierre_ass(cuts[-2], TOT, prod, A, paleta=('#FFFFFF', '#111111', '#FFE600'))
    A.txt(cuts[-2], TOT, 'IA', rot, B.W // 2, 1460, capa=7)
    mudo2 = B.quemar(mudo, A.guardar(f'{tmp}/g.ass'), f'{tmp}/mudo.mp4')
    fx = [(0, 'whoosh', .5)] + [(segs[i][0], 'swish', .3) for i in ia_idx[1:] if i < len(segs)]
    B.cerrar(mudo2, wav, words, out, tmp, cama='pop', cama_db=-18, sfx=fx, sin_subs_desde=cuts[-2])
    return B.informe(out, ficha, words, cuts, gancho_hasta=min(cuts[1], F[0][-1][2]), red=red, extra={'ia': estado})
