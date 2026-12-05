"""Guarda el estado del workflow en el repo sin pisar ni chocar con otro workflow que guardó antes.

Uso (último paso de cada workflow, con STATE_KEY en el entorno):
    python3 engine/guardar.py "mensaje del commit" state library

1. Anota qué cambió ESTE workflow: archivos privados en claro cuyo hash difiere del unlock (vault) y archivos
   públicos modificados dentro de las rutas pedidas. Guarda una copia de cada uno.
2. Intento: trae el último main, lo deja tal cual (reset), vuelve a descifrarlo, aplica encima solo nuestros
   cambios, cifra solo lo que cambió, commitea y pushea.
3. Si el push falla porque otro guardó en el medio, repite desde el paso 2 (hasta 6 veces, con espera creciente).
Para un archivo que cambiaron los dos, gana el nuestro (es lo último que pasó); el resto queda como lo dejó el otro.
"""
import os, sys, time, random, shutil, tempfile, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import vault

INTENTOS = int(os.environ.get('GUARDAR_INTENTOS', 6))
BRANCH = os.environ.get('GUARDAR_BRANCH', 'main')


def git(*a, check=True):
    r = subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode != 0: raise RuntimeError(f'git {" ".join(a)}: {(r.stderr or r.stdout).strip()[:400]}')
    return r


def bajo(f, rutas):
    return any(f == r or f.startswith(r.rstrip('/') + '/') for r in rutas)


def nuestros_cambios(rutas):
    priv = [f for f in vault.changed() if bajo(f, rutas)]
    privados = set(vault.private_files())
    pub = []
    out = git('status', '--porcelain', '-z', '--untracked-files=all', '--', *rutas).stdout
    ent = out.split('\0'); i = 0
    while i < len(ent):
        e = ent[i]; i += 1
        if not e: continue
        st, f = e[:2], e[3:]
        if st[0] == 'R': i += 1          # renombre: el nombre viejo viene después
        if f.endswith('.enc') or f in privados: continue
        pub.append((f, 'D' in st))
    return priv, pub


def main():
    msg, rutas = sys.argv[1], sys.argv[2:] or ['state']
    git('config', 'user.name', 'marea-bot'); git('config', 'user.email', 'bot@users.noreply.github.com')
    priv, pub = nuestros_cambios(rutas)
    if not priv and not pub: print('nada que guardar'); vault.lock(); return
    tmp = tempfile.mkdtemp()
    for f in priv + [f for f, borrado in pub if not borrado]:
        d = os.path.join(tmp, f); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(ROOT, f), d)
    print('cambios de este workflow:', priv + [f for f, _ in pub])
    for k in range(1, INTENTOS + 1):
        try:
            git('fetch', '-q', '--depth=1', 'origin', BRANCH)
            git('reset', '-q', '--hard', 'FETCH_HEAD')
            for f in vault.private_files():          # partir del estado privado de lo último que hay en main
                p = os.path.join(ROOT, f)
                if os.path.exists(p): os.remove(p)
            vault.unlock()
            for f in priv + [f for f, borrado in pub if not borrado]:
                d = os.path.join(ROOT, f); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(tmp, f), d)
            for f, borrado in pub:
                if borrado and os.path.exists(os.path.join(ROOT, f)): os.remove(os.path.join(ROOT, f))
            vault.lock()
            git('add', '-A', '--', *rutas)
            if git('diff', '--cached', '--quiet', check=False).returncode == 0:
                print('main ya tenía estos cambios: nada que commitear'); return
            git('commit', '-qm', msg)
            r = git('push', '-q', 'origin', f'HEAD:{BRANCH}', check=False)
            if r.returncode == 0: print(f'guardado en el intento {k}'); return
            print(f'intento {k}: push rechazado ({r.stderr.strip()[:160]}), reintento')
        except Exception as e:
            print(f'intento {k}: {e}')
        time.sleep(min(60, 2 ** k + random.random() * 3))
    sys.exit('no se pudo guardar el estado después de varios intentos')


if __name__ == '__main__':
    main()
