"""Genera los reels del día con el motor IA.

python -m motor_ia.generar dia                     los de config/volumen.json
python -m motor_ia.generar muestra                 3 de prueba (A, A, B), cada uno en un estilo distinto
python -m motor_ia.generar uno <carpeta>           uno solo, con el pedido de <carpeta>/pedido.json
python -m motor_ia.generar voces | mascota | estilos    audición de voces | hoja de la mascota | una prueba por estilo

Deja en out/ia/<id>/: reel.mp4, ficha.json (todo lo que se mide), guion.json, hoja.jpg (cuadros) y voz.wav.
Nunca publica: publicar es de engine/publish.py, y solo con PUBLISH=true.
"""
import os, sys, json, random, shutil, subprocess, traceback, datetime as dt
from motor_ia import guion, voz, imagenes, armado, aprender
from motor_ia.comun import J, ROOT, guardar, hoy, registrar, SinServicio
SAL = f'{ROOT}/out/ia'


def hoja(mp4, out, D):
    """Hoja de contacto: 16 cuadros parejos, para revisar de un vistazo."""
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp4, '-vf', f'fps={16 / D:.4f},scale=270:-1,tile=8x2', '-frames:v', '1', '-q:v', '4', out], check=True)


def rehacer(run, rid, escenas):
    """Vuelve a armar un reel ya generado (baja el artifact de esa corrida) y rehace solo las imágenes pedidas. No gasta voz ni guion."""
    t = '/tmp/rehacer'; shutil.rmtree(t, ignore_errors=True); subprocess.run(['gh', 'run', 'download', run, '-n', 'reels-ia', '-D', t], check=True, cwd=ROOT)
    c = f'{SAL}/{rid}'; shutil.copytree(f'{t}/{rid}', c, dirs_exist_ok=True); g, f, V = J(f'{c}/guion.json'), J(f'{c}/ficha.json'), J(f'{c}/voz.json')
    for e in g['escenas']: e['texto'] = guion.nombres(e['texto'])
    V['palabras'] = [[w, *x[1:]] for w, x in zip(' '.join(e['texto'] for e in g['escenas']).split(), V['palabras'])]; g['caption'] = guion.nombres(g['caption'])
    I = imagenes.generar(g, f['estilo'], f'{c}/img', random.Random(rid + run).randrange(1, 10 ** 6), escenas); terminar(rid, g, f['estilo'], V, I, f['musica'], c)


def terminar(rid, g, estilo, V, I, musica, c):
    D = armado.armar({'id': rid, 'guion': g, 'estilo': estilo, 'imagenes': I['rutas'], 'voz': V, 'voz_wav': f'{c}/voz.wav', 'carpeta': c, 'musica': musica}, f'{c}/reel.mp4')
    hoja(f'{c}/reel.mp4', f'{c}/hoja.jpg', D); guardar(f'{c}/guion.json', g); guardar(f'{c}/voz.json', V)
    f = {'id': rid, 'motor': 'ia', 'fecha': hoy(), 'serie': g['serie'], 'tema': g['tema'], 'titulo': g['titulo'], 'estilo': estilo, 'voz': V['voz'], 'modelo_voz': V['modelo_voz'], 'tipo_hook': g['tipo_hook'],
         'hook': g['escenas'][0]['texto'], 'gancho_pantalla': g['gancho_pantalla'], 'producto': g['producto'], 'musica': musica, 'dur': round(D, 1), 'voz_coincide': V['coincide'],
         'imagenes': I['proveedor'], 'rehechas': I['rehechas'], 'dudosas': I['dudosas'], 'caption': caption(g)}
    guardar(f'{c}/ficha.json', f); registrar('reel_listo', **{k: f[k] for k in ('id', 'serie', 'tema', 'estilo', 'voz', 'dur', 'imagenes', 'rehechas', 'dudosas')}); return f


def uno(serie, tema, estilo, tipo_hook, rid, musica, voz_=None, listo=None):
    c = f'{SAL}/{rid}'; os.makedirs(c, exist_ok=True); sem = random.Random(rid).randrange(1, 10 ** 6)
    g = listo or guion.escribir(serie, tema, tipo_hook, aprender.pistas(serie)); guardar(f'{c}/guion.json', g)
    V = voz.generar([e['texto'] for e in g['escenas']], serie, c, voz_)               # la voz va antes: si no hay cupo, no se gastan imágenes
    guardar(f'{c}/voz.json', V)
    I = imagenes.generar(g, estilo, f'{c}/img', sem)
    return terminar(rid, g, estilo, V, I, musica, c)


def caption(g):
    tags = [h if h.startswith('#') else f'#{h}' for h in g.get('hashtags', [])][:5]; return f"{g['caption'].strip()}\n\n🌊 {J('config/productos_ia.json')['productos'][g['producto']]['encontra']} en la web de Marea: link en el perfil\n{' '.join(tags)}"


def pedidos(modo):
    """[(serie, estilo, tipo_hook, música)] del día, con el 70/30 de motor_ia/aprender.py."""
    V = J('config/volumen.json'); series = ['A', 'A', 'B'] if modo == 'muestra' else ['A'] * V['serie_a'] + ['B'] * V['serie_b']
    rnd = random.Random(f'{hoy()}{modo}'); est = aprender.repartir('estilo', list(J('config/estilos_ia.json')['estilos']), len(series), rnd); hk = aprender.repartir('tipo_hook', list(guion.HOOKS), len(series), rnd)
    mus = ['patio-ukelele', 'siesta-marimba', 'curiosidad-pizzicato', 'chapuzon-saltarin']; rnd.shuffle(mus)
    return [(s, est[k], hk[k], 'chapuzon-saltarin' if s == 'B' and k % 2 == 0 else mus[k % 4]) for k, s in enumerate(series)]


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else 'dia'; os.makedirs(SAL, exist_ok=True)
    if ',' in modo:                                         # varios modos de prueba en una corrida: mascota,voces
        for m in modo.split(','):
            sys.argv[1] = m
            try: main()
            except Exception as x: traceback.print_exc(); print(f'::error::{m}: {str(x)[:300]}')
        return
    if modo.startswith('rehacer:'):                         # rehacer:<corrida>:<id>:<escenas con puntos, o vacío>
        _, run, rid, n = modo.split(':'); rehacer(run, rid, [int(x) for x in n.split('.') if x]); return
    if modo.startswith('solo:'):                            # solo:<serie>:<estilo>:<tema>:<gancho>:<música>
        _, s, e, t, h, m = modo.split(':'); T = J(guion.TEMAS)['temas' if s == 'A' else 'preguntas_b']
        uno(s, next(x for x in T if x['id'] == t), e, h, f'ia-{hoy()}-{t}', m); return
    if modo == 'voces_b': guardar(f'{SAL}/voces_b.json', voz.audicion(f'{SAL}/voces', 'B')); return
    if modo == 'productos': imagenes.limpiar_productos(f'{SAL}/productos'); return
    if modo == 'voces': guardar(f'{SAL}/voces.json', voz.audicion(f'{SAL}/voces')); return
    if modo == 'mascota': print(imagenes.hoja_mascota(4, f'{SAL}/mascota')); return
    if modo == 'estilos':                                   # una escena con mascota y pileta por estilo: para ver el aspecto sin gastar voz ni guion
        for k, e in enumerate(J('config/estilos_ia.json')['estilos']):
            for q, (vis, m, p) in enumerate((('The giraffe leans over the edge of the pool in a sunny backyard, laughing and spraying water at a surprised capybara wearing swim shorts, medium shot', True, 'jirafa'),
                                             ('A capybara family in swimsuits carrying a very long line of blue buckets of water toward the pool, wide shot from above', False, 'lona'))):
                f = f'{SAL}/estilos/{e}-{q}.jpg'; os.makedirs(os.path.dirname(f), exist_ok=True); P, refs = imagenes.prompt_de({'visual': vis, 'mascota': m, 'producto': True}, e, p)
                try: print(e, q, imagenes.crear(P, refs, 50 + k * 10 + q, f), flush=True)
                except SinServicio as x: print(x); return
        return
    if modo == 'uno':
        p = J(os.path.abspath(sys.argv[2]) + '/pedido.json'); g = p.get('guion')
        uno(p['serie'], None, p['estilo'], p.get('tipo_hook'), p['id'], p.get('musica', 'patio-ukelele'), listo=g); return
    L, rnd = [], random.Random(f'{hoy()}{modo}temas')
    for k, (s, e, h, m) in enumerate(pedidos(modo), 1):
        rid = f"ia-{hoy()}-{'m' if modo == 'muestra' else ''}{k}{s.lower()}"
        try:
            t = guion.elegir_tema(s, rnd); f = uno(s, t, e, h, rid, m); L.append(f); guion.anotar_uso(J(f'{SAL}/{rid}/guion.json'), rid)
        except SinServicio as x: registrar('sin_reel', id=rid, serie=s, motivo=str(x)[:300]); print(f'::warning::{rid}: hoy no sale ({str(x)[:200]})')
        except Exception as x: traceback.print_exc(); registrar('error', id=rid, serie=s, motivo=f'{type(x).__name__}: {str(x)[:300]}'); print(f'::error::{rid}: {str(x)[:200]}')
    guardar(f'{SAL}/tanda.json', {'fecha': hoy(), 'modo': modo, 'run_id': os.environ.get('GITHUB_RUN_ID'), 'reels': L}); print(len(L), 'reels listos')


if __name__ == '__main__': main()
