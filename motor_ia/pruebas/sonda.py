"""Sonda: qué servicios gratis responden con las claves cargadas. No imprime claves. No llama a ningún modelo pago."""
import os, json, base64, time, urllib.request, urllib.parse, pathlib
O = pathlib.Path('out/sonda'); O.mkdir(parents=True, exist_ok=True)
for k in ('GEMINI_API_KEY', 'HF_TOKEN', 'CLOUDFLARE_ACCOUNT_ID', 'CLOUDFLARE_API_TOKEN', 'POLLINATIONS_TOKEN', 'IG_TOKEN', 'STATE_KEY'):
    print('SECRET', k, 'cargado' if os.environ.get(k) else 'FALTA', flush=True)

def req(url, body=None, h=None, t=180):
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers={'content-type': 'application/json', 'User-Agent': 'reels', **(h or {})})
    try:
        with urllib.request.urlopen(r, timeout=t) as x: return x.status, dict(x.headers), x.read()
    except urllib.error.HTTPError as e: return e.code, dict(e.headers), e.read()
    except Exception as e: return 0, {}, repr(e).encode()

K = os.environ.get('GEMINI_API_KEY'); G = 'https://generativelanguage.googleapis.com/v1beta'
if K:
    H = {'x-goog-api-key': K}
    s, _, b = req(G + '/models?pageSize=1000', h=H); print('models', s)
    if s == 200:
        for m in json.loads(b)['models']: print('  ', m['name'], ','.join(m.get('supportedGenerationMethods', [])))
    else: print(b[:600].decode())
    for m in ('gemini-3.8-flash', 'gemini-3.5-flash-lite'):
        s, _, b = req(f'{G}/models/{m}:generateContent', {'contents': [{'parts': [{'text': 'Decí hola en rioplatense.'}]}]}, H); print('texto', m, s, b[:500].decode())
    for m in ('gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts', 'gemini-3.1-flash-tts-preview', 'gemini-2.5-flash-preview-tts'):
        s, _, b = req(f'{G}/models/{m}:generateContent', {'contents': [{'parts': [{'text': 'Contá con calidez y acento rioplatense de Buenos Aires: ¿Sabías que el tobogán de la Banzai, en la web de Marea, se infla solo con aire?'}]}],
            'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': 'Sulafat'}}}}}, H)
        print('tts', m, s, b[:700].decode() if s != 200 else 'OK')
        if s == 200:
            p = json.loads(b)['candidates'][0]['content']['parts'][0]['inlineData']; print('   ', p['mimeType']); (O / f'{m}.pcm').write_bytes(base64.b64decode(p['data']))
    s, _, b = req(G + '/interactions', {'model': 'gemini-3.8-flash-tts', 'input': 'Hola, soy la Jirafa.', 'response_format': {'type': 'audio'}, 'generation_config': {'speech_config': [{'voice': 'Puck'}]}}, H)
    print('interactions', s, b[:400].decode())

P = 'cute inflatable giraffe pool toy character, yellow vinyl with brown spots, big friendly eyes, in a sunny backyard pool, 3D toy render, vertical, no text'
for u in (f'https://image.pollinations.ai/prompt/{urllib.parse.quote(P)}?width=768&height=1344&model=flux&nologo=true&seed=3',
          f'https://gen.pollinations.ai/image/{urllib.parse.quote(P)}?width=768&height=1344&model=flux&seed=3'):
    s, h, b = req(u); print('pollinations', u[:32], s, h.get('Content-Type') or h.get('content-type'), len(b), '' if s == 200 else b[:300])
    if s == 200: (O / ('poll_' + u[8:11] + '.jpg')).write_bytes(b)

from gradio_client import Client
for sp in ('black-forest-labs/FLUX.2-klein-4B', 'black-forest-labs/FLUX.1-schnell', 'Tongyi-MAI/Z-Image-Turbo', 'black-forest-labs/FLUX.1-Kontext-Dev'):
    try:
        c = Client(sp, token=os.environ.get('HF_TOKEN') or None, verbose=False); print('HF', sp, 'conecta')
        api = c.view_api(return_format='dict')['named_endpoints']
        for n, e in api.items(): print('   ', n, [(p['parameter_name'], p.get('parameter_default')) for p in e['parameters']])
        if sp.endswith('schnell'):
            t = time.time(); r = c.predict(prompt=P, seed=3, randomize_seed=False, width=768, height=1344, num_inference_steps=4, api_name='/infer'); print('    img', round(time.time() - t, 1), 's', r)
            import shutil; q = r[0] if isinstance(r[0], str) else r[0]['path']; shutil.copy(q, O / ('hf_schnell' + os.path.splitext(q)[1]))
    except Exception as e: print('HF', sp, 'ERROR', str(e)[:300])
