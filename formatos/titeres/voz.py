"""Voces de los personajes: Piper (TTS libre, corre en CPU) con un timbre por personaje.

Base: es_AR-daniela-high (rioplatense) y es_MX-ald-medium (masculina). Cada personaje cambia tono y velocidad con
rubberband (sin efecto ardilla en los grandes) o con asetrate (bebés y animalitos: el efecto dibujito es el buscado).
Las palabras salen del texto del guion: el tiempo de cada frase es exacto y adentro se reparte por largo de palabra.

python formatos/titeres/voz.py "<texto>" <voz> <salida.wav>   (prueba)
"""
import os, re, sys, json, wave, subprocess
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(AQUI))
MODELOS = os.environ.get('PIPER_DIR') or f'{ROOT}/assets/voces_piper'
HF = 'https://huggingface.co/rhasspy/piper-voices/resolve/main/es'
BASES = {'daniela': 'es_AR/daniela/high/es_AR-daniela-high', 'ald': 'es_MX/ald/medium/es_MX-ald-medium'}

# base, semitonos, velocidad (length_scale <1 = más rápido), modo de tono
VOCES = {
    'nena':      ('daniela', 3.0, .95, 'rb'),
    'nene':      ('ald', 4.0, .92, 'rb'),
    'bebe':      ('daniela', 6.5, .98, 'rate'),
    'beba':      ('daniela', 7.0, 1.0, 'rate'),
    'cubo':      ('ald', 2.0, .9, 'rb'),
    'cuba':      ('daniela', 1.5, .9, 'rb'),
    'bola':      ('daniela', 4.5, .92, 'rate'),
    'pixel':     ('ald', 3.0, .88, 'rate'),
    'carpincho': ('ald', -3.0, 1.08, 'rb'),
    'pinguino':  ('daniela', 5.0, .9, 'rate'),
    'rana':      ('ald', 1.0, .9, 'rate'),
    'pato':      ('daniela', 5.5, .88, 'rate'),
}


def modelo(base):
    rel = BASES[base]; p = f'{MODELOS}/{os.path.basename(rel)}.onnx'
    if not os.path.exists(p):
        os.makedirs(MODELOS, exist_ok=True)
        for ext in ('.onnx', '.onnx.json'):
            subprocess.run(['curl', '-sfL', '--retry', '3', '-o', p.replace('.onnx', ext), f'{HF}/{rel}{ext}'], check=True)
    return p


_cache = {}


def _voz(base):
    if base not in _cache:
        from piper import PiperVoice
        _cache[base] = PiperVoice.load(modelo(base))
    return _cache[base]


def _sintetizar(texto, base, ls):
    from piper import SynthesisConfig
    v = _voz(base); cfg = SynthesisConfig(length_scale=ls, noise_scale=.6, noise_w_scale=.75)
    chunks = [c.audio_int16_array for c in v.synthesize(texto, syn_config=cfg)]
    return (np.concatenate(chunks) if chunks else np.zeros(1, np.int16)), v.config.sample_rate


def _recortar(x, sr, umbral=350):
    idx = np.where(np.abs(x) > umbral)[0]
    if not len(idx): return x
    a = max(0, idx[0] - int(.015 * sr)); b = min(len(x), idx[-1] + int(.03 * sr))
    return x[a:b]


def numeros(t):
    try: from num2words import num2words
    except ImportError: return t          # Piper (espeak) también lee los números
    return re.sub(r'\d+', lambda m: num2words(int(m.group()), lang='es'), t)


def frases_texto(texto):
    """Frases por puntuación; la pausa depende del signo."""
    out = []
    for p in re.split(r'(?<=[.!?…])\s+|(?<=[,;:])\s+', texto):
        p = p.strip()
        if not p: continue
        fin = p[-1]
        pausa = .34 if fin in '.!?…' else (.16 if fin in ',;:' else .2)
        out.append((p, pausa))
    return out


def generar(texto, voz, out_wav, words_json=None):
    """Genera la voz del personaje. Devuelve (wav 48 kHz mono, words [[palabra, a, b]], duración)."""
    base, semi, ls, modo = VOCES.get(voz, VOCES['nena'])
    piezas, words, t = [], [], 0.0
    sr = None
    for frase, pausa in frases_texto(texto):
        dicho = numeros(frase)
        x, sr = _sintetizar(dicho, base, ls)
        x = _recortar(x, sr)
        d = len(x) / sr
        ws = frase.split()
        L = [max(2, len(re.sub(r'\W', '', w))) + 1.2 for w in ws]; tot = sum(L); a = t
        for w, l in zip(ws, L):
            b = a + d * l / tot; words.append([w, round(a, 3), round(b - .02, 3)]); a = b
        piezas.append(x); piezas.append(np.zeros(int(pausa * sr), np.int16))
        t += d + pausa
    raw = np.concatenate(piezas)
    tmp = out_wav + '.raw.wav'
    with wave.open(tmp, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes(raw.tobytes())
    k = 2 ** (semi / 12)
    if modo == 'rate':   # tono + formantes (dibujito): se acelera k y se compensa la duración con atempo
        af = f'asetrate={int(sr * k)},aresample=48000,atempo={1 / k:.5f}'
    else:
        af = f'aresample=48000,rubberband=pitch={k:.5f}:formant=preserved'
    af += ',highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-16:TP=-1.5:LRA=7'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af', af, '-ac', '1', '-ar', '48000', out_wav], check=True)
    os.remove(tmp)
    D = round(t - pausa + .05, 3)
    if words_json: json.dump(words, open(words_json, 'w'), ensure_ascii=False)
    return out_wav, words, D


def boca(wav, dur, fps, words=None):
    """Por cuadro: (apertura 0..1, forma) con forma en a/e/i/o/u/m, del volumen de la voz y la letra que suena."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, '<i2').astype(np.float32) / 32768
    hop = int(16000 / fps); n = int(dur * fps) + 2
    r = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) if (i + 1) * hop <= len(x) else 0 for i in range(n)])
    r = r / (np.percentile(r[r > 0], 95) if (r > 0).any() else 1)
    r = np.clip((r - .07) / .75, 0, 1)
    r = np.convolve(r, [.2, .6, .2], 'same')
    formas = []
    for i in range(n):
        t = i / fps; f = 'm'
        if words:
            w = next((w for w in words if w[1] <= t <= w[2]), None)
            if w:
                letras = re.sub(r'[^a-záéíóúü]', '', w[0].lower()) or 'a'
                c = letras[min(len(letras) - 1, int((t - w[1]) / max(.01, w[2] - w[1]) * len(letras)))]
                c = {'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u', 'ü': 'u'}.get(c, c)
                f = c if c in 'aeiou' else ('m' if c in 'mbp' else ('i' if c in 'sztcdnl' else 'e'))
        formas.append(f)
    return [(round(float(v), 3), f) for v, f in zip(r, formas)]


if __name__ == '__main__':
    w, words, D = generar(sys.argv[1], sys.argv[2], sys.argv[3])
    print(D, words[:6])
