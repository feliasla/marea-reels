"""Reglas fijas del laboratorio de formatos (valen para todas las familias, fichas y plantillas).

  1. Gancho: resuelto en ≤1,5 s (texto en pantalla desde el cuadro 0; la primera frase dicha termina antes de 1,5 s
     o el primer corte llega antes de 1,5 s).
  2. Cortes cada 1–2 s (el cierre con CTA puede durar hasta 3 s).
  3. Subtítulos de 1–2 palabras, arriba del 15% inferior de la pantalla (ahí van los botones de la app).
  4. Duración: 15–30 s en Instagram y TikTok; hasta 60 s en YouTube Shorts.
  5. Loop abierto: el gancho promete algo que se paga al final (la tercera, el final, el capítulo dos, mirá…).
  6. CTA: "Encontralo en Mercado Libre (Marea) o en la web".
  7. Nada de testimonios inventados: ni "lo compré", ni "me llegó", ni reseñas o comentarios que no sean reales.
  8. La pileta nunca inventada: el producto sale de tomas o fotos reales; la IA solo anima o pone fondo/efectos.

uso: python formatos/reglas.py fichas          -> valida todas las fichas
     python formatos/reglas.py guion <spec.json> -> valida un guion
"""
import re, sys, json, glob, os

GANCHO_MAX = 1.5
CORTE_MIN, CORTE_MAX, CIERRE_MAX = 1.0, 2.0, 3.0
SUB_MAX_PALABRAS = 2
SUB_MARGEN_INF = .15
DUR_MIN = {'ig': 15, 'tiktok': 15, 'youtube': 15}
DUR_MAX = {'ig': 30, 'tiktok': 30, 'youtube': 60}
CTA = 'Encontralo en Mercado Libre (Marea) o en la web'
CTA_VOZ = 'Encontralo en Mercado Libre como Marea, o en la web.'

TESTIMONIO = re.compile(r'\b(lo|la|los|las) (compr[eé]|compramos|ped[ií]|pedimos)\b|\bme lleg[oó]\b|\bnos lleg[oó]\b|\blo recomiendo\b|'
                        r'\bnos encant[oó]\b|\bme encant[oó]\b|\bexcelente (producto|compra)\b|\b(cinco|5) estrellas\b|\bmi rese[nñ]a\b|'
                        r'\bsoy cliente\b|\bcomo cliente\b|\byo (la|lo) tengo\b|\bla tenemos hace\b', re.I)
LOOP = re.compile(r'\b(la (última|tercera|segunda|cuarta)|el (último|tercero|final)|al final|hasta el final|mirá|esperá|te cuento|'
                  r'cap[ií]tulo|lo que pas[oó]|nadie|casi nadie|cuánto (le )?dur[oó]|adiviná|spoiler|ojo con|lo único)\b|\?', re.I)
INVENTO = re.compile(r'\bquedan pocas\b|\bstock limitado\b|\búltimas unidades\b|\b\d+ ?(litros|minutos de inflado)\b', re.I)


def frases(t): return [p.strip() for p in re.split(r'(?<=[.?!…])\s+', (t or '').strip()) if p.strip()]


def verificar_guion(spec):
    """Fallas (duras) y avisos de un guion antes de generar la voz."""
    fallas, avisos = [], []
    t = spec.get('voice_text', '')
    fr = frases(t)
    if spec.get('familia') != 'comentarios' and TESTIMONIO.search(t):
        fallas.append(f'testimonio inventado: "{TESTIMONIO.search(t).group(0)}"')
    if INVENTO.search(t): fallas.append(f'dato o urgencia inventada: "{INVENTO.search(t).group(0)}"')
    if 'mercado libre' not in t.lower() and not re.search(r'coment[aá]\s+pileta', t.lower()): avisos.append('la voz no dice el CTA (se agrega solo: voices.py usa cta_voz)')
    if fr and spec.get('familia') not in ('asmr',):
        if len(fr[0].split()) > 6: avisos.append(f'gancho largo ({len(fr[0].split())} palabras): para 1,5 s conviene ≤5')
        if not LOOP.search(' '.join(fr[:2])): avisos.append('no se ve el loop abierto en las dos primeras frases')
    n = len(t.split())
    if n > 75: avisos.append(f'{n} palabras: se va de 30 s')
    if len((spec.get('gancho') or '').split()) > 6: avisos.append('gancho en pantalla de más de 6 palabras')
    return {'fallas': fallas, 'avisos': avisos}


def verificar_video(D, cortes, words, gancho_hasta, red='ig', ficha=None):
    """Mide un render terminado. cortes = tiempos de corte (incluye 0 y D)."""
    fallas, avisos = [], []
    if D < DUR_MIN[red] - .3: fallas.append(f'dura {D:.1f} s (mínimo {DUR_MIN[red]})')
    if D > DUR_MAX[red] + .3: fallas.append(f'dura {D:.1f} s (máximo {DUR_MAX[red]})')
    gaps = [round(b - a, 2) for a, b in zip(cortes, cortes[1:])]
    cuerpo = gaps[:-1] if len(gaps) > 1 else gaps
    largos = [g for g in cuerpo if g > CORTE_MAX + .25]
    cortos = [g for g in cuerpo if g < CORTE_MIN - .35]
    if largos: fallas.append(f'{len(largos)} planos de más de 2 s ({max(largos)} s)')
    if cortos: avisos.append(f'{len(cortos)} planos de menos de 1 s')
    if gaps and gaps[-1] > CIERRE_MAX + .05: avisos.append(f'cierre de {gaps[-1]} s')
    if gancho_hasta > GANCHO_MAX + .05: fallas.append(f'gancho resuelto a los {gancho_hasta:.2f} s (máx 1,5)')
    return {'duracion': round(D, 2), 'planos': len(gaps), 'plano_medio': round(sum(cuerpo) / max(1, len(cuerpo)), 2),
            'gancho_s': round(gancho_hasta, 2), 'subs_palabras_max': SUB_MAX_PALABRAS, 'fallas': fallas, 'avisos': avisos, 'ok': not fallas}


def verificar_ficha(f):
    fallas = []
    for k in ('id', 'familia', 'nombre', 'gancho', 'beats', 'planos', 'guion', 'subtitulos', 'sonido', 'cierre', 'plantilla'):
        if k not in f: fallas.append(f'falta "{k}"')
    g = f.get('gancho', {})
    if g.get('dur', 9) > GANCHO_MAX: fallas.append('gancho de más de 1,5 s')
    tot = sum(b.get('dur', 0) for b in f.get('beats', []))
    lo, hi = f.get('duracion', [15, 30])
    if not (DUR_MIN['ig'] <= lo <= hi <= DUR_MAX['youtube']): fallas.append(f'duración {lo}–{hi} fuera de 15–60')
    if tot and not (lo - 2 <= tot <= hi + 2): fallas.append(f'los beats suman {tot} s y la ficha dice {lo}–{hi}')
    if f.get('subtitulos', {}).get('palabras', 2) > SUB_MAX_PALABRAS: fallas.append('subtítulos de más de 2 palabras')
    p = f.get('planos', {})
    if p and not (CORTE_MIN <= p.get('corte_min', 1) and p.get('corte_max', 2) <= CORTE_MAX): fallas.append('cortes fuera de 1–2 s')
    if 'mercado libre' not in json.dumps(f.get('cierre', {}), ensure_ascii=False).lower(): fallas.append('el cierre no tiene el CTA')
    if not f.get('loop_abierto'): fallas.append('falta "loop_abierto"')
    return fallas


if __name__ == '__main__':
    AQUI = os.path.dirname(os.path.abspath(__file__))
    if sys.argv[1:2] == ['fichas']:
        malas = 0
        for p in sorted(glob.glob(f'{AQUI}/fichas/*.json')):
            fl = verificar_ficha(json.load(open(p)))
            print('OK ' if not fl else 'MAL', os.path.basename(p), '; '.join(fl)); malas += bool(fl)
        sys.exit(1 if malas else 0)
    elif sys.argv[1:2] == ['guion']:
        print(json.dumps(verificar_guion(json.load(open(sys.argv[2]))), ensure_ascii=False, indent=1))
