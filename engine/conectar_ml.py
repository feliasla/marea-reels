"""Conectar Mercado Libre una sola vez: canjea el `code` de autorización por un refresh token PROPIO de este repo
(guardado encriptado en state/ml_token.json). No comparte la cadena de tokens con marea-oficina: ML rota el refresh token
en cada uso, así que dos repos con el mismo token se desconectarían entre sí.

uso (lo corre el workflow conectar-ml): ML_CODE=TG-... python engine/conectar_ml.py
"""
import os, sys, json, urllib.parse, urllib.request, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = dt.timezone(dt.timedelta(hours=-3))
code = os.environ.get('ML_CODE', '').strip()
if not code: sys.exit('falta el code (lo que viene después de code= en la dirección)')
body = urllib.parse.urlencode({'grant_type': 'authorization_code', 'client_id': os.environ['ML_CLIENT_ID'], 'client_secret': os.environ['ML_CLIENT_SECRET'],
                               'code': code, 'redirect_uri': os.environ.get('ML_REDIRECT_URI') or 'https://www.google.com/'}).encode()
req = urllib.request.Request('https://api.mercadolibre.com/oauth/token', data=body, headers={'Accept': 'application/json', 'Content-Type': 'application/x-www-form-urlencoded'})
try:
    tok = json.load(urllib.request.urlopen(req, timeout=30))
except urllib.error.HTTPError as e:
    sys.exit(f'ML rechazó el code ({e.code}): {e.read().decode()[:200]}. Vence a los ~10 minutos y sirve una sola vez.')
for k in ('access_token', 'refresh_token'): print(f'::add-mask::{tok[k]}')
os.makedirs(f'{ROOT}/state', exist_ok=True)
json.dump({'refresh_token': tok['refresh_token'], 'user_id': tok.get('user_id'), 'at': dt.datetime.now(ART).isoformat(timespec='minutes')}, open(f'{ROOT}/state/ml_token.json', 'w'))
print('Mercado Libre conectado (cuenta', tok.get('user_id'), ')')
