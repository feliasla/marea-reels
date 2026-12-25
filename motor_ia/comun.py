"""Rutas, JSON y registro compartidos por el motor IA."""
import os, json, datetime as dt, unicodedata, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = dt.timezone(dt.timedelta(hours=-3))
REGISTRO = f'{ROOT}/state/motor_ia_registro.json'


class SinServicio(Exception):
    """Un servicio gratis no respondió o se quedó sin cupo: hoy no se publica con esto."""


def J(p, d=None):
    try: return json.load(open(p if p.startswith('/') else f'{ROOT}/{p}', encoding='utf-8'))
    except FileNotFoundError: return d


def guardar(p, x):
    p = p if p.startswith('/') else f'{ROOT}/{p}'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(x, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def hoy(): return dt.datetime.now(ART).date().isoformat()


def ahora(): return dt.datetime.now(ART).isoformat(timespec='seconds')


def registrar(evento, **k):
    """Bitácora pública (sin claves ni métricas): qué salió, qué falló y por qué. Últimos 300 eventos."""
    L = J(REGISTRO, []) or []
    L.append({'cuando': ahora(), 'evento': evento, **k}); guardar(REGISTRO, L[-300:])
    print(f'[{evento}]', json.dumps(k, ensure_ascii=False)[:600], flush=True)


def norm(s):
    s = unicodedata.normalize('NFD', s.lower()); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '', s)
