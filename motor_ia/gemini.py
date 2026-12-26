"""Cliente mínimo de Gemini (cupo gratis de Google AI Studio): texto, visión, escucha y voz. Sin SDK.

Solo usa modelos que figuran como "Free of charge" en ai.google.dev/pricing. Los de imagen de Gemini son pagos: no se usan.
"""
import os, re, json, time, base64, urllib.request, urllib.error
from motor_ia.comun import SinServicio, registrar

G = 'https://generativelanguage.googleapis.com/v1beta'
TEXTO = ['gemini-3.8-flash', 'gemini-3.7-flash', 'gemini-3.6-flash', 'gemini-3.5-flash', 'gemini-3.5-flash-lite', 'gemini-3.1-flash-lite']
LIVIANO = ['gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', 'gemini-3.8-flash']
AGOTADOS = set()


def _post(modelo, cuerpo, t=120):
    k = os.environ.get('GEMINI_API_KEY')
    if not k: raise SinServicio('falta el secret GEMINI_API_KEY')
    r = urllib.request.Request(f'{G}/models/{modelo}:generateContent', data=json.dumps(cuerpo).encode(),
                               headers={'content-type': 'application/json', 'x-goog-api-key': k})
    with urllib.request.urlopen(r, timeout=t) as x: return json.loads(x.read())


def llamar(modelos, cuerpo, para):
    """Prueba los modelos en orden. 429 por minuto: espera y reintenta; 429 por día: pasa al siguiente modelo."""
    ult = 'sin modelos disponibles'
    for m in modelos:
        if m in AGOTADOS: continue
        for k in range(4):
            try: return m, _post(m, cuerpo)
            except urllib.error.HTTPError as e:
                det = e.read().decode(errors='replace'); ult = f'{m}: {e.code} {det[:300]}'
                if e.code == 400: raise ValueError(ult)
                if e.code in (401, 403): raise SinServicio(ult)
                if e.code == 404: break
                if e.code == 503 and k == 1 and m != modelos[-1]: print('saturado:', m, flush=True); break      # hay otro modelo gratis: no esperar
                if e.code == 429 and ('PerDay' in det or 'per_day' in det or k == 3):
                    AGOTADOS.add(m); registrar('cupo_agotado', modelo=m, para=para, limite=(re.findall(r'limit: (\d+)', det) or ['?'])[0], cual=(re.findall(r'"quotaId": "([^"]+)', det) or ['?'])[0]); break
                m2 = re.search(r'retry(?:Delay"?:\s*"| in )([\d.]+)', det); esp = min(65, float(m2.group(1)) + 1) if m2 else (25 if e.code == 429 else 6 * (k + 1))
                print(f'gemini {m} {e.code}, espero {esp:.0f} s · {re.findall(r'limit: .{0,60}|quotaId.{0,80}', det) or det[:220]}', flush=True); time.sleep(esp)
            except (urllib.error.URLError, TimeoutError) as e: ult = f'{m}: {e}'; print('sin respuesta:', ult, flush=True)
            if k and m != modelos[-1]: break
    raise SinServicio(f'{para}: {ult}')


def _texto(r):
    try: return ''.join(p.get('text', '') for p in r['candidates'][0]['content']['parts'] if not p.get('thought'))
    except (KeyError, IndexError): raise ValueError(f'respuesta vacía: {str(r)[:300]}')


def parte(ruta):
    tipos = {'.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.wav': 'audio/wav', '.mp3': 'audio/mp3'}
    return {'inlineData': {'mimeType': tipos[os.path.splitext(ruta)[1].lower()], 'data': base64.b64encode(open(ruta, 'rb').read()).decode()}}


def json_(prompt, partes=(), temp=1.0, para='texto', modelos=None):
    """Pide una respuesta JSON. Reintenta si vuelve rota."""
    for k in range(3):
        _, r = llamar(modelos or TEXTO, {'contents': [{'role': 'user', 'parts': [*partes, {'text': prompt}]}],
                                         'generationConfig': {'temperature': temp, 'responseMimeType': 'application/json'}}, para)
        try: return json.loads(_texto(r))
        except ValueError as e: print('JSON roto, reintento', str(e)[:120], flush=True)
    raise SinServicio(f'{para}: Gemini devolvió JSON roto 3 veces')


def buscar(prompt, para='verificar'):
    """Texto con búsqueda de Google (para verificar datos). Si no hay cupo de búsqueda, responde sin ella."""
    c = {'contents': [{'role': 'user', 'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': 0}}
    try: _, r = llamar(['gemini-2.5-flash', 'gemini-2.5-flash-lite'], {**c, 'tools': [{'google_search': {}}]}, para)
    except (SinServicio, ValueError): _, r = llamar(TEXTO, c, para)
    return _texto(r)


def voz(texto, voz_, estilo, modelos):
    """Devuelve (modelo, audio, mime). Prueba el formato nuevo (speech_metadata) y, si el modelo no lo acepta, el de siempre."""
    conf = {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voz_}}}}
    ult = None
    for partes in ([{'text': texto, 'speechMetadata': {'style': estilo}}], [{'text': f'{estilo}\n\n{texto}'}]):
        try: m, r = llamar(modelos, {'contents': [{'role': 'user', 'parts': partes}], 'generationConfig': conf}, 'voz')
        except ValueError as e: ult = e; continue
        try:
            d = next(p['inlineData'] for p in r['candidates'][0]['content']['parts'] if 'inlineData' in p)
            return m, base64.b64decode(d['data']), d['mimeType']
        except (KeyError, IndexError, StopIteration): ult = f'sin audio: {str(r)[:200]}'
    raise SinServicio(f'voz: {ult}')
