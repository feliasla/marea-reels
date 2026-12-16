"""Rotación del laboratorio: qué familias y fichas entran al reparto, cómo se renderiza cada guion y qué se apaga los viernes.

  config/laboratorio.json      {"en_rotacion": bool, "parte_laboratorio": 0.3, ...}  (interruptor general; los 5 estilos del motor siguen siempre)
  formatos/familias.json       activo por familia (lo decide la persona)
  formatos/fichas/*.json       estado: prueba | activa | apagada
  state/formatos_estado.json   (privado, en el vault) historial semanal por familia/ficha y apagados automáticos

Reglas del viernes (semana()):
  * puntaje = vistas medianas por publicación + envíos (x30) y guardados (x15), con retención y seguidores (igual que mix.py)
  * fichas con "apagado_auto": false (curiosidad-2d) nunca se apagan solas: si no rinden se quedan en el 30% de pruebas
  * "no rinde" = queda debajo del 70% de la mediana de todo lo publicado esa semana, con al menos MIN_N publicaciones
  * 2 semanas seguidas sin rendir -> la ficha (o la familia entera) pasa a apagada; la persona la puede volver a prender
  * el reparto 70/30 lo hace mix.py con las dimensiones 'familia' y 'ficha'
"""
import os, sys, json, glob, subprocess, datetime as dt
AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(AQUI)
CFG = f'{ROOT}/config/laboratorio.json'; EST = f'{ROOT}/state/formatos_estado.json'
MIN_N = int(os.environ.get('LAB_MIN_N', 3)); UMBRAL = .7; SEMANAS_APAGAR = 2


def J(p, d=None):
    try: return json.load(open(p))
    except Exception: return d


def cfg(): return J(CFG, {}) or {}
def en_rotacion(): return bool(cfg().get('en_rotacion'))
def estado(): return J(EST, {}) or {}


def fichas():
    out = {}
    for p in sorted(glob.glob(f'{AQUI}/fichas/*.json')):
        f = J(p)
        if f and f.get('id'): out[f['id']] = f
    return out


def familias_activas():
    if not en_rotacion(): return []
    fam = (J(f'{AQUI}/familias.json', {}) or {}).get('familias', {})
    fam = fam if isinstance(fam, dict) else {f['id']: f for f in fam}
    ap = estado().get('apagadas', {})
    ok = {f['familia'] for f in fichas_activas(todas=True)}
    return [k for k, v in fam.items() if v.get('activo') and k not in ap.get('familias', {}) and k in ok]


def fichas_activas(familia=None, todas=False):
    ap = estado().get('apagadas', {}).get('fichas', {})
    fs = [f for f in fichas().values() if f.get('estado') != 'apagada' and f['id'] not in ap]
    if not todas:
        act = set(familias_activas()); fs = [f for f in fs if f['familia'] in act]
    pr = cfg().get('prioridad') or {}
    fs = [f for f in fs if pr.get(f['familia'], 1) > 0 and (f['familia'] != 'comentarios' or hay_comentario_real())]
    return [f for f in fs if familia in (None, f['familia'])]


def hay_comentario_real():
    C = J(f'{ROOT}/state/comentarios.json', {}) or {}
    usados = set(C.get('usados') or [])
    return any(c.get('id') not in usados for c in C.get('comentarios') or [])


def prioridad(dim, k):
    """Multiplicador del reparto (config/laboratorio.json → prioridad, por familia)."""
    if k == 'motor': return 1
    fam = k if dim == 'familia' else (fichas().get(k) or {}).get('familia')
    return float((cfg().get('prioridad') or {}).get(fam, 1))


def opciones(dim):
    """Opciones para mix.py. 'motor' = los 5 estilos actuales (siempre presentes)."""
    if dim == 'familia': return ['motor'] + familias_activas()
    if dim == 'ficha': return ['motor'] + [f['id'] for f in fichas_activas()]
    return []


def herramienta(ficha_id):
    f = fichas().get(ficha_id) or {}
    return f.get('herramienta') or 'ffmpeg'


def instalar(ficha_id):
    """Qué tiene que instalar el runner (herramientas/instalar.sh) para esta ficha."""
    h = herramienta(ficha_id)
    return {'hyperframes': 'hyperframes', 'blender-personaje': 'blender'}.get(h, 'motor')


def render(spec_dir, out, ficha_id, red='ig'):
    """Renderiza con la plantilla de la ficha. True si salió y pasó las reglas; si no, el que llama usa el motor."""
    r = subprocess.run([sys.executable, f'{AQUI}/render.py', spec_dir, out, '--ficha', ficha_id, '--red', red], cwd=ROOT)
    return r.returncode == 0 and os.path.exists(out)


# ------------------------------------------------------------------ viernes

def _med(v):
    v = sorted(v); return v[len(v) // 2] if v else 0


def semana(posts, hoy=None):
    """Ranking por familia y por ficha de la semana + apagado tras 2 semanas seguidas sin rendir. Devuelve el bloque para el reporte."""
    sys.path.insert(0, f'{ROOT}/engine'); from mix import puntaje
    hoy = hoy or dt.date.today(); desde = (hoy - dt.timedelta(days=7)).isoformat()
    P = [p for p in posts if not p.get('error') and p.get('date', '') >= desde]
    ref = _med([puntaje(p) for p in P]) or 0
    st = estado(); hist = st.setdefault('semanas', {}); ap = st.setdefault('apagadas', {'familias': {}, 'fichas': {}})
    out = {}
    for dim, clave in (('familia', 'familias'), ('ficha', 'fichas')):
        by = {}
        for p in P: by.setdefault(p.get(dim) or 'motor', []).append(puntaje(p))
        filas = []
        for k, v in sorted(by.items(), key=lambda kv: -_med(kv[1])):
            m = _med(v); malo = k != 'motor' and len(v) >= MIN_N and ref and m < UMBRAL * ref
            h = hist.setdefault(dim, {}).setdefault(k, []); h.append({'semana': hoy.isoformat(), 'n': len(v), 'malo': bool(malo)}); del h[:-8]
            seguidas = 0
            for x in reversed(h):
                if not x['malo']: break
                seguidas += 1
            fija = dim == 'ficha' and (fichas().get(k) or {}).get('apagado_auto') is False or dim == 'familia' and k in {f['familia'] for f in fichas().values() if f.get('apagado_auto') is False}
            apagar = seguidas >= SEMANAS_APAGAR and k not in ap[clave] and not fija      # las fijas no se apagan: se quedan en el 30% de pruebas
            if apagar: ap[clave][k] = hoy.isoformat()
            filas.append({'id': k, 'n': len(v), 'mediana': m, 'vs_mediana': round(m / ref, 2) if ref else None,
                          'semanas_sin_rendir': seguidas, 'apagada': k in ap[clave], 'apagada_hoy': apagar})
        out[dim] = filas
    json.dump(st, open(EST, 'w'), ensure_ascii=False, indent=1)
    # versión pública (sin vistas ni ventas): solo el orden, cuántas publicaciones y la relación con la mediana
    pub = {'semana_hasta': hoy.isoformat(), 'fuente': 'Instagram, publicaciones con 2+ días', 'publicaciones': len(P),
           **{dim: [{k: x[k] for k in ('id', 'n', 'vs_mediana', 'semanas_sin_rendir', 'apagada', 'apagada_hoy')} for x in filas] for dim, filas in out.items()}}
    json.dump(pub, open(f'{ROOT}/state/laboratorio_ranking.json', 'w'), ensure_ascii=False, indent=1)
    return out


if __name__ == '__main__':
    print(json.dumps({'en_rotacion': en_rotacion(), 'familias': opciones('familia'), 'fichas': opciones('ficha')}, ensure_ascii=False, indent=1))
