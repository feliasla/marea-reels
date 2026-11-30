"""Encrypt/decrypt private state (metrics) with STATE_KEY (AES-256 via openssl). Public repo stores only *.enc."""
import os, sys, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ['state/metrics.json', 'state/posts_last10d.json', 'state/usage.json']

def _ossl(args, key):
    return subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-pass', 'env:STATE_KEY'] + args,
                          env=dict(os.environ, STATE_KEY=key), check=True)

def lock():
    key = os.environ.get('STATE_KEY')
    if not key: print('sin STATE_KEY: no se guardan métricas'); return
    for f in FILES:
        p = os.path.join(ROOT, f)
        if os.path.exists(p): _ossl(['-salt', '-in', p, '-out', p + '.enc'], key); os.remove(p)

def unlock():
    key = os.environ.get('STATE_KEY')
    if not key: return
    for f in FILES:
        p = os.path.join(ROOT, f)
        if os.path.exists(p + '.enc'):
            try: _ossl(['-d', '-in', p + '.enc', '-out', p], key)
            except subprocess.CalledProcessError: print('no se pudo desencriptar', f)

if __name__ == '__main__':
    {'lock': lock, 'unlock': unlock}[sys.argv[1]]()
