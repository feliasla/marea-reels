"""Cruces: el GUION de un formato con el VISUAL de otro. Cada formato es un visual; el texto se puede mover.

  guion  = cómo está escrito el texto: una ficha del laboratorio (sus reglas de guion) o un formato del motor ("motor:quiz").
  visual = cómo se ve: la plantilla de otra ficha, o "motor" (los 5 estilos de siempre).

Un guion cruzado es un spec normal con "ficha" (la del guion; "motor" si es del motor) + "visual": "<id de ficha>" | "motor".
  * El texto sigue las reglas de su ficha de guion (duración, CTA, palabras); la plantilla del visual lo dibuja.
  * adaptar() completa lo que el visual necesita y el guion no trae (ej. escenas/pregunta para curiosidad-2d).
  * Los ganadores también se re-renderizan con OTRO visual y la misma voz (voices.py prep): no gasta GPU.

Cuántos y cuáles por día: state/mix.json → cruces_del_dia (lo arma elegir(), lo escribe mix.update()).
  ~70% repite los cruces que ganan (puntaje de mix.py, con al menos MIN_N publicaciones) y ~30% prueba cruces nuevos,
  primero los que nunca salieron. Los viernes, el reporte trae el ranking por guion, por visual y por cruce.

uso: python formatos/cruces.py            -> catálogo (guiones, visuales, cantidad de cruces posibles)
     python formatos/cruces.py dia 6      -> los 6 cruces de hoy
"""
import os, re, sys, json, random, datetime as dt
AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import rotacion

# plantillas que necesitan material propio y no dibujan un guion ajeno
NO_VISUAL = {'comentarios', 'titeres', 'asmr', 'personajes', 'ugc_ia', 'maqueta'}   # maqueta: sus sets 3D son de cada historia
# guiones que solo tienen sentido con su visual (personaje en primera persona, comentario real, solo sonido)
NO_GUION = {'comentarios', 'titeres', 'asmr', 'personajes', 'ugc_ia'}
MIN_N = int(os.environ.get('CRUCE_MIN_N', 3)); EXPLORA = .3


def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def _plantilla(f): return f.get('plantilla_base') or f.get('plantilla')


def visuales():
    """Fichas activas cuya plantilla dibuja cualquier guion, + 'motor'."""
    return [f['id'] for f in rotacion.fichas_activas() if _plantilla(f) not in NO_VISUAL] + ['motor']


def guiones():
    """Fichas activas cuyo guion se puede mover + los formatos del motor."""
    sys.path.insert(0, f'{ROOT}/engine')
    try:
        import compose; fm = list(compose.FORMATOS)
    except Exception: fm = ['lista', 'mito', 'vs', 'pov', 'noticia', 'quiz', 'dato', 'chat', 'checklist', 'historia', 'ranking', 'cartel']
    return [f['id'] for f in rotacion.fichas_activas() if _plantilla(f) not in NO_GUION] + [f'motor:{x}' for x in fm]


def nativo(guion):
    return 'motor' if guion.startswith('motor') else guion


def combos():
    V = visuales(); return [(g, v) for g in guiones() for v in V if v != nativo(g)]


def clave(g, v): return f'{g}×{v}'


def tags(spec):
    """Etiquetas de medición: guion, visual, cruce (solo si está cruzado) y cierre (compartir/venta)."""
    fi = spec.get('ficha') or 'motor'
    g = fi if fi != 'motor' else f"motor:{(spec.get('formato') or 'cartel').lower()}"
    v = spec.get('visual') or nativo(g)
    t = {'guion': g, 'visual': v, 'cruce': clave(g, v) if v != nativo(g) else None}
    F = rotacion.fichas()
    if spec.get('cta') in ('compartir', 'venta') and any(((F.get(x) or {}).get('reglas') or {}).get('cta_variantes') for x in (fi, v)):
        t['cierre'] = spec['cta']                          # formatos con dos cierres (curiosidad-2d, historia-3d-maqueta)
    return t


def ficha_render(spec):
    """(ficha con la que se renderiza, cruzado?). El visual pone la plantilla; el guion pone las reglas (duración, CTA)."""
    F = rotacion.fichas(); v = spec.get('visual'); g = spec.get('ficha') or 'motor'
    if not v or v == 'motor' or v == g or v not in F: return None, False
    fv = dict(F[v]); fg = F.get(g) or {}
    reg = dict(fg.get('reglas') or {})                     # motor: reglas fijas de siempre (15–30 s, CTA Mercado Libre)
    fv['reglas'] = reg; fv['guion_de'] = g
    return fv, True


# ------------------------------------------------------------------ adaptar el guion al visual

def _frases(t): return [x for x in re.split(r'(?<=[.?!…])\s+', (t or '').strip()) if x]
STOP = set('el la los las un una unos unas de del al a y o que en con por para es son se su sus lo le les tu te mi me ya más mas muy como pero si no qué cuál cuando eso esto esta este hay tiene tenés vos'.split())


def _clave_frase(f, n=6):
    """Texto de pantalla para una escena 'dato': la frase si es corta; si no, hasta la primera coma (máx. n palabras)."""
    f = re.sub(r'^(uno|dos|tres|cuatro|cinco|primero|último|mito|verdad)\s*:\s*', '', f.strip(), flags=re.I)
    corto = re.split(r'[,;:]', f)[0] if len(f.split()) > n else f
    ws = re.findall(r'[\wáéíóúñü0-9%°$]+', corto)[:n]
    while ws and ws[-1].lower() in STOP: ws.pop()
    return ' '.join(ws).upper()


def _rotulo(f):
    m = re.match(r'^(uno|dos|tres|cuatro|cinco|primero|último|mito|verdad)\b', f.strip(), re.I)
    return m.group(1).upper() if m else None


def adaptar(spec, visual_id):
    """Completa lo que necesita la plantilla del visual. Devuelve el spec (no toca lo que ya trae)."""
    f = rotacion.fichas().get(visual_id) or {}
    if _plantilla(f) == 'curiosidad':
        fr = _frases(spec.get('voice_text'))
        cta = re.compile(r'(mand|envi)[aá]selo a|busc[aá]\s+marea|mercado\s+libre|coment[aá]\s+pileta', re.I)
        cuerpo = [x for i, x in enumerate(fr) if not (i >= len(fr) - 2 and cta.search(x))]
        if not spec.get('pregunta'): spec['pregunta'] = cuerpo[0] if cuerpo and len(cuerpo[0].split()) <= 14 else (spec.get('gancho') or '').capitalize()
        if not spec.get('escenas'):
            esc = ['pregunta']
            for i, x in enumerate(cuerpo[1:], 1):
                d = {'e': 'dato', 'texto': _clave_frase(x)}
                if _rotulo(x): d['rotulo'] = _rotulo(x)
                esc.append('real' if (i % 2 == 0 and not _rotulo(x)) or i == len(cuerpo) - 1 else d)
            if len(esc) > 1 and esc[-1] != 'real': esc[-1] = 'real'
            spec['escenas'] = esc
        if not spec.get('remate') and len(cuerpo) > 2:
            cand = [x for x in cuerpo[1:] if len(x.split()) <= 12]
            if cand: spec['remate'] = cand[-1].rstrip('.')
        if spec.get('cta') not in ('compartir', 'venta'):
            spec['cta'] = 'venta' if fr and re.search(r'mercado\s+libre', fr[-1], re.I) else spec.get('cta')
    return spec


# ------------------------------------------------------------------ elegir los cruces del día

def _med(v):
    v = sorted(v); return v[len(v) // 2] if v else 0


def elegir(n, seed=None, posts=None):
    """Lista de n cruces [{"guion", "visual", "por"}]: ~70% ganadores, ~30% nuevos (primero los nunca probados)."""
    if n <= 0: return []
    sys.path.insert(0, f'{ROOT}/engine')
    from mix import puntaje
    C = combos()
    if not C: return []
    posts = posts if posts is not None else []
    by = {}
    for p in posts:
        if p.get('cruce'): by.setdefault(p['cruce'], []).append(puntaje(p))
    ref = _med([puntaje(p) for p in posts]) or 0
    ganan = sorted([k for k, v in by.items() if len(v) >= MIN_N and ref and _med(v) > ref], key=lambda k: -_med(by[k]))
    rnd = random.Random(seed or dt.date.today().isoformat())
    ok = {clave(g, v): (g, v) for g, v in C}
    out = []
    n_gan = min(len([k for k in ganan if k in ok]), round(n * (1 - EXPLORA)))
    for k in [k for k in ganan if k in ok][:n_gan]: out.append({'guion': ok[k][0], 'visual': ok[k][1], 'por': 'gana'})
    usados = {c['guion'] + c['visual'] for c in out}
    nunca = [c for c in C if clave(*c) not in by]; rnd.shuffle(nunca)
    resto = [c for c in C if clave(*c) in by and clave(*c) not in ganan]; rnd.shuffle(resto)
    vis_hoy, gui_hoy = {}, {}
    for g, v in nunca + resto:                                     # variedad: no repetir visual ni guion en el mismo día si se puede
        if len(out) >= n: break
        if g + v in usados or vis_hoy.get(v, 0) >= 1 + len(out) // max(1, len(visuales())) or gui_hoy.get(g, 0) >= 1: continue
        out.append({'guion': g, 'visual': v, 'por': 'nuevo' if clave(g, v) not in by else 'prueba'}); usados.add(g + v)
        vis_hoy[v] = vis_hoy.get(v, 0) + 1; gui_hoy[g] = gui_hoy.get(g, 0) + 1
    return out


def otro_visual(spec, seed):
    """Para re-renderizar un ganador con otro visual (misma voz)."""
    t = tags(spec); V = [v for v in visuales() if v not in (t['visual'], nativo(t['guion']))]
    return random.Random(seed).choice(V) if V else None


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'dia':
        print(json.dumps(elegir(int(sys.argv[2]) if len(sys.argv) > 2 else 6), ensure_ascii=False, indent=1))
    else:
        print(json.dumps({'guiones': guiones(), 'visuales': visuales(), 'cruces_posibles': len(combos())}, ensure_ascii=False, indent=1))
