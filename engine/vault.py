"""Encrypt/decrypt private state (metrics) with STATE_KEY (AES-256 via openssl). Public repo stores only *.enc."""
import os, sys, glob, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ['state/metrics.json', 'state/posts_last10d.json', 'state/usage.json', 'state/ml_token.json', 'state/buffer/metrics.json',
         'state/report_history.json']
GLOBS = ['reports/*.md']   # reportes de los viernes (traen ventas): nunca en claro en el repo

def _files(enc=False):
    out = list(FILES)
    for g in GLOBS: out += [p[len(ROOT) + 1:] for p in glob.glob(os.path.join(ROOT, g + ('.enc' if enc else '')))]
    return [f[:-4] if f.endswith('.enc') else f for f in out]

def _ossl(args, key):
    return subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-pass', 'env:STATE_KEY'] + args,
                          env=dict(os.environ, STATE_KEY=key), check=True)

def lock():
    key = os.environ.get('STATE_KEY')
    if not key: print('sin STATE_KEY: no se guardan métricas ni reportes (quedan fuera del commit por .gitignore)'); return
    for f in _files():
        p = os.path.join(ROOT, f)
        if os.path.exists(p): _ossl(['-salt', '-in', p, '-out', p + '.enc'], key); os.remove(p)

def unlock():
    key = os.environ.get('STATE_KEY')
    if not key: return
    for f in _files(enc=True):
        p = os.path.join(ROOT, f)
        if os.path.exists(p + '.enc'):
            try: _ossl(['-d', '-in', p + '.enc', '-out', p], key)
            except subprocess.CalledProcessError: print('no se pudo desencriptar', f)

if __name__ == '__main__':
    {'lock': lock, 'unlock': unlock}[sys.argv[1]]()
