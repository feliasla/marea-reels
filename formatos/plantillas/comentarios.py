"""Respuesta a comentarios: sticker con un comentario REAL (Instagram o pregunta de Mercado Libre, sin usuario) que entra
con rebote, se achica arriba y queda; la respuesta con tomas reales que cortan cada 1–2 s y un sello con la respuesta corta.

Solo comentarios reales: spec['comentario']['texto'] tiene que estar tal cual en state/comentarios.json.
Si no (por ejemplo un comentario de ejemplo para probar la plantilla), el video sale con la marca "EJEMPLO · NO SE PUBLICA"
y el informe de reglas lo marca como falla dura: publish no lo sube nunca."""
import os, re, json, random
import base as B


def es_real(texto):
    try: C = json.load(open(f'{B.ROOT}/state/comentarios.json'))['comentarios']
    except Exception: return None
    return next((x for x in C if x['texto'].strip() == (texto or '').strip()), None)


def envolver(t, n=26):
    out, cur = [], ''
    for w in t.split():
        if cur and len(cur) + 1 + len(w) > n: out.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    return out + ([cur] if cur else [])


def render(spec_dir, ficha, out, seed=1, red='ig'):
    spec = B.C.guion(spec_dir); prod = spec.get('producto', 'ballena'); rnd = random.Random(seed)
    com = spec.get('comentario') or {}
    real = es_real(com.get('texto'))
    tmp = B.tmpdir('com_')
    wav, words, D = B.voz(spec_dir, tmp, B.R.DUR_MAX[red])
    F = B.frases(words)
    cta_i = next((i for i, f in enumerate(F) if 'ncontralo' in f[0][0]), len(F)); cta_t = (F[cta_i][0][1] if cta_i < len(F) else D) - .05
    TOT = D + .5
    cuts = B.plan_cortes(cta_t, rnd, [f[0][1] - .04 for f in F]) + [TOT]
    segs = B.segmentos(cuts)
    clips = B.tomas(prod, len(segs), seed + 11)
    partes = []
    for i, (a, b) in enumerate(segs):
        d = b - a; c = clips[i % len(clips)]; last = i == len(segs) - 1
        src = B.toma(c, B.W, B.H, d + .1, rnd)
        vf = B.zoom_vf(d, 1.02, 1.1, cx=rnd.uniform(.4, .6), cy=rnd.uniform(.4, .6)) + ',eq=saturation=1.08:contrast=1.04'
        if i < 2: vf += ',boxblur=6:1,eq=brightness=-0.08'          # el sticker se lee mejor
        if last: vf += ',boxblur=16:2,eq=brightness=-0.12'
        partes.append(B.seg(src, f'{tmp}/p{i:02d}.mp4', d, vf))
    mudo = B.concat(partes, f'{tmp}/mudo0.mp4')
    A = B.ASS()
    fuente = (real or com).get('fuente') or 'instagram'
    etiqueta = {'mercadolibre': 'Pregunta en Mercado Libre', 'instagram': 'Respuesta a un comentario'}.get(fuente, 'Comentario de ejemplo')
    L = envolver(com.get('texto') or spec.get('gancho', ''), 26)[:4]
    SW = 900; SH = 150 + 70 * len(L); x0 = (B.W - SW) // 2
    A.estilo('SL', 'Marea Sans XB', 34, '#8A8A8A', align=7).estilo('ST', 'Marea Sans Black', 58, '#111111', align=7)
    # grande en el centro hasta la primera frase de respuesta, después chico arriba
    t_small = F[1][0][1] - .05 if len(F) > 1 else 2.0
    def sticker(a, b, y, sc, tags=''):
        A.forma(a, b, B.rect(SW, SH, 44), '#FFFFFF', x0, y, tags=f'\\org(540,{y})\\fscx{sc}\\fscy{sc}{tags}', capa=4)
        A.forma(a, b, B.circulo(26, 26, 26), '#D9D9D9', x0 + 40, y + 34, tags=f'\\org(540,{y})\\fscx{sc}\\fscy{sc}{tags}', capa=5)
        A.txt(a, b, 'SL', etiqueta, x0 + 112, y + 42, f'\\org(540,{y})\\fscx{sc}\\fscy{sc}{tags}', capa=5)
        for k, ln in enumerate(L):
            A.txt(a, b, 'ST', B.esc(ln) if False else ln, x0 + 44, y + 112 + 70 * k, f'\\org(540,{y})\\fscx{sc}\\fscy{sc}{tags}', capa=5)
    sticker(0, t_small, 620, 100, '\\fad(0,80)')
    sticker(t_small, cta_t, 200, 100, '\\fad(120,0)')
    # sello con la respuesta corta ("La respuesta corta: sí.")
    A.estilo('SE', 'Anton', 210, '#FFFFFF', borde=0).estilo('SE2', 'Marea Sans Black', 54, '#FFFFFF')
    fx = [(0, 'tecla', .8), (t_small, 'swish', .4)]
    for f in F[:cta_i]:
        t = ' '.join(w[0] for w in f)
        m = re.match(r'^(.{3,40}?):\s*(.{1,14})$', t)
        if m:
            a = next((w[1] for w in f if w[0].endswith(':')), f[0][1]) + .1; b = f[-1][2] + 1.0
            A.forma(a, b, B.circulo(230, 0, 0), '#2BE35A', 540, 900, tags='\\fscx40\\fscy40\\t(0,180,\\fscx100\\fscy100)\\frz-8', capa=6)
            A.txt(a, b, 'SE', m.group(2).rstrip('.').upper(), 540, 900, '\\fscx40\\fscy40\\t(0,180,\\fscx100\\fscy100)\\frz-8\\c&H111111&', capa=7)
            A.txt(a, b, 'SE2', m.group(1).upper(), 540, 1180, '\\fad(100,0)', capa=7)
            fx += [(a, 'pop', .6), (a + .05, 'boom', .35)]
    if not real:
        A.estilo('X', 'Marea Sans Black', 40, '#FFFFFF', caja=True, caja_col='#E53935', caja_a=0)
        A.txt(0, TOT, 'X', 'EJEMPLO · NO SE PUBLICA (en producción solo comentarios reales)', B.W // 2, 90, capa=9)
    # cierre: "¿otra pregunta?" + CTA
    B.cierre_ass(cuts[-2], TOT, prod, A, paleta=('#FFFFFF', '#111111', '#FFE600'))
    mudo2 = B.quemar(mudo, A.guardar(f'{tmp}/g.ass'), f'{tmp}/mudo.mp4')
    B.cerrar(mudo2, wav, words, out, tmp, cama='lofi', cama_db=-17, sfx=fx, sin_subs_desde=cuts[-2])
    extra = {} if real else {'fallas_extra': ['comentario no real: no se publica']}
    rep = B.informe(out, ficha, words, cuts, gancho_hasta=min(cuts[1], 1.2), red=red, extra=extra)
    if not real:
        rep['fallas'].append('comentario no real: no se publica'); rep['ok'] = False
        json.dump(rep, open(out + '.reglas.json', 'w'), ensure_ascii=False, indent=1)
    return rep
