"""Encrypt/decrypt private state (metrics, reports) with STATE_KEY (AES-256 via openssl). Public repo stores only *.enc.

unlock: descifra y anota el hash de cada archivo en .vault_base.json (no se commitea).
lock:   vuelve a cifrar SOLO lo que cambió desde el unlock. Lo que no cambió conserva su .enc idéntico
        (si no, cada guardado tocaba todos los .enc con sal nueva y dos workflows siempre chocaban).
"""
import os, sys, glob, json, hashlib, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ['state/dm_enviados.json', 'state/metrics.json', 'state/posts_last10d.json', 'state/usage.json', 'state/ml_token.json', 'state/buffer/metrics.json',
         'state/report_history.json', 'state/metricas.json',
         'state/gasto_ia.json', 'state/formatos_estado.json']
GLOBS = ['reports/*.md']   # reportes de los viernes (traen ventas): nunca en claro en el repo
BASE = os.path.join(ROOT, '.vault_base.json')


def private_files(enc=False):
    out = list(FILES)
    for g in GLOBS:
        out += [p[len(ROOT) + 1:] for p in glob.glob(os.path.join(ROOT, g))]
        out += [p[len(ROOT) + 1:] for p in glob.glob(os.path.join(ROOT, g + '.enc'))]
    seen, res = set(), []
    for f in out:
        f = f[:-4] if f.endswith('.enc') else f
        if f not in seen: seen.add(f); res.append(f)
    return res


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None


def _ossl(args, key):
    return subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-pass', 'env:STATE_KEY'] + args,
                          env=dict(os.environ, STATE_KEY=key), check=True)


def base():
    try: return json.load(open(BASE))
    except Exception: return {}


def changed():
    """Archivos privados en claro que cambiaron (o son nuevos) desde el último unlock."""
    b = base()
    return [f for f in private_files() if os.path.exists(os.path.join(ROOT, f)) and sha(os.path.join(ROOT, f)) != b.get(f)]


def lock():
    key = os.environ.get('STATE_KEY')
    if not key: print('sin STATE_KEY: no se guardan métricas ni reportes (quedan fuera del commit por .gitignore)'); return
    ch = set(changed())
    for f in private_files():
        p = os.path.join(ROOT, f)
        if not os.path.exists(p): continue
        if f in ch or not os.path.exists(p + '.enc'):
            _ossl(['-salt', '-in', p, '-out', p + '.enc'], key)
        os.remove(p)
    if os.path.exists(BASE): os.remove(BASE)
    print('cifrados de nuevo:', sorted(ch) or 'ninguno')


def unlock():
    key = os.environ.get('STATE_KEY')
    if not key: return
    b = {}
    for f in private_files(enc=True):
        p = os.path.join(ROOT, f)
        if os.path.exists(p + '.enc'):
            try:
                _ossl(['-d', '-in', p + '.enc', '-out', p], key); b[f] = sha(p)
            except subprocess.CalledProcessError: print('no se pudo desencriptar', f)
    json.dump(b, open(BASE, 'w'), indent=1)


if __name__ == '__main__':
    {'lock': lock, 'unlock': unlock}[sys.argv[1]]()
