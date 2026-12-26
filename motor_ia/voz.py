"""Voz con Gemini TTS + tiempos por palabra con faster-whisper. Sin plan B robótico: si falla, no hay reel."""
import os, re, wave, difflib, subprocess
import numpy as np
from motor_ia import gemini
from motor_ia.comun import J, norm, registrar, SinServicio

SR = 48000
_W = None


def whisper():
    global _W
    if _W is None:
        from faster_whisper import WhisperModel
        _W = WhisperModel(os.environ.get('WHISPER_MODEL', 'small'), device='cpu', compute_type='int8')
    return _W


def oir(wav):
    # se decodifica acá y no en faster-whisper: su lector (PyAV) se rompe según la versión
    x = subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-f', 's16le', '-ar', '16000', '-ac', '1', '-'], capture_output=True, check=True).stdout
    segs, _ = whisper().transcribe(np.frombuffer(x, np.int16).astype(np.float32) / 32768, language='es', word_timestamps=True, beam_size=5, condition_on_previous_text=False,
                                   initial_prompt='Marea, Banzai, tobogán, pileta, carpincho, jirafa.')
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]


def alinear(guion, oidas, D):
    """Tiempos de whisper sobre las palabras del guion: en pantalla sale lo escrito, no lo que whisper creyó oír."""
    a = [norm(w) for w in guion]; b = [norm(w[0]) for w in oidas]
    t = [None] * len(a); iguales = 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == 'equal':
            iguales += i2 - i1
            for k in range(i2 - i1): t[i1 + k] = [oidas[j1 + k][1], oidas[j1 + k][2]]
        elif op == 'replace' and j2 > j1:                 # mismo tramo dicho, otra ortografía ("mil" / "1000"): se reparte por largo
            s, e = oidas[j1][1], oidas[j2 - 1][2]; L = [max(2, len(x)) for x in a[i1:i2]]; ac = 0
            for k in range(i1, i2):
                n = L[k - i1]; t[k] = [s + (e - s) * ac / sum(L), s + (e - s) * (ac + n) / sum(L)]; ac += n
    k = 0
    while k < len(t):                                      # palabras que whisper se comió: entre las vecinas
        if t[k] is None:
            m = k
            while m < len(t) and t[m] is None: m += 1
            s = t[k - 1][1] if k else 0.0; e = t[m][0] if m < len(t) else D; e = max(e, s + .05 * (m - k))
            for q in range(k, m): t[q] = [s + (e - s) * (q - k) / (m - k), s + (e - s) * (q - k + 1) / (m - k)]
            k = m
        else: k += 1
    for k in range(1, len(t)):
        t[k][0] = max(t[k][0], t[k - 1][0] + .02); t[k][1] = max(t[k][1], t[k][0] + .06)
    return [[w, round(float(x[0]), 3), round(float(x[1]), 3)] for w, x in zip(guion, t)], iguales / max(1, len(a))


def _wav(audio, mime, out):
    crudo = f'{out}.in'; open(crudo, 'wb').write(audio)
    m = re.search(r'rate=(\d+)', mime)
    ent = [] if audio[:4] == b'RIFF' else ['-f', 's16le', '-ar', m.group(1) if m else '24000', '-ac', '1']
    # sin silencios largos al principio ni al final, pausas de más de 0,45 s recortadas, volumen parejo
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ent, '-i', crudo, '-af',
                    'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03:stop_periods=-1:stop_duration=0.45:stop_threshold=-42dB:stop_silence=0.28,'
                    'highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-16:TP=-1.5:LRA=8,aresample=48000', '-ac', '1', out], check=True)
    os.remove(crudo)


def dur(p):
    with wave.open(p) as f: return f.getnframes() / f.getframerate()


def para_tts(texto):
    for a, b in J('config/voces_ia.json')['pronunciacion'].items(): texto = re.sub(rf'\b{re.escape(a)}\b', b, texto, flags=re.I)
    return texto


def generar(textos, serie, carpeta, voz=None):
    """textos: lo que se dice en cada escena. Devuelve dict con palabras, escenas (inicio), duración, voz y modelo."""
    V = J('config/voces_ia.json'); S = V['series'][serie]; voz = voz or S['elegida']; out = f'{carpeta}/voz.wav'
    guion = ' '.join(textos).split(); mejor = None
    for k in range(3):
        m, audio, mime = gemini.voz(para_tts('\n'.join(textos)), voz, S['estilo'], V['modelos'])
        _wav(audio, mime, out); D = dur(out)
        W, ok = alinear(guion, oir(out), D); print(f'voz {voz} {m}: {D:.1f} s, coincide {ok:.0%}', flush=True)
        if mejor is None or ok > mejor[0]: mejor = (ok, W, D, m); os.replace(out, f'{carpeta}/voz_ok.wav')
        if ok >= .86 and D <= 44: break
    ok, W, D, m = mejor; os.replace(f'{carpeta}/voz_ok.wav', out)
    if ok < .75: raise SinServicio(f'la voz no dice el guion (coincide {ok:.0%})')
    if D > 40.5:                                          # un poco larga: se acelera sin cambiar el tono (hasta 10%)
        f = min(1.10, D / 39.5); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-af', f'atempo={f:.3f}', f'{out}.wav'], check=True)
        os.replace(f'{out}.wav', out); D = dur(out); W = [[w, round(s / f, 3), round(e / f, 3)] for w, s, e in W]
    ini, k = [], 0
    for t in textos: ini.append(W[k][1]); k += len(t.split())
    return {'palabras': W, 'escenas': ini, 'dur': round(D, 3), 'voz': voz, 'modelo_voz': m, 'coincide': round(ok, 3)}


def audicion(carpeta, series='AB'):
    """Prueba las candidatas de cada serie con la misma frase; Gemini las escucha y puntúa. Deja los audios para elegir de oído."""
    V = J('config/voces_ia.json'); os.makedirs(carpeta, exist_ok=True); R = {}
    F = {'A': '¿Por qué el agua de la pileta se ve azul, si en un vaso es transparente? En Marea nos lo preguntan siempre. Mirá el tobogán de la Banzai: el truco está en el fondo.',
         'B': '¿Que si entro en tu patio? ¡Mi amor, soy inflable, no soy un colectivo! Soy la Jirafa de Banzai, vengo con tobogán, y me encontrás en la web de Marea.'}
    for s, S in V['series'].items():
        if s not in series: continue
        for v in S['candidatas']:
            f = f'{carpeta}/{s}-{v}.wav'
            try:
                m, a, mime = gemini.voz(para_tts(F[s]), v, S['estilo'], V['modelos']); _wav(a, mime, f)
                o = ' '.join(w[0] for w in oir(f)); dicho = [q for q in V['chequear'] if q in norm(o)]
                j = gemini.json_('Escuchá este audio de una locución para un video argentino. Puntuá de 1 a 10: "acento" (rioplatense de Buenos Aires, voseo, sh en ll/y), "natural" (humana, no robótica), '
                                 f'"personaje" ({"narradora cálida" if s == "A" else "personaje de dibujito gracioso"}), "pronunciacion" (Marea, Banzai, tobogán con acento en la última a). '
                                 'JSON: {"acento": n, "natural": n, "personaje": n, "pronunciacion": n, "nota": "una línea"}', [gemini.parte(f)], temp=0, para='escuchar', modelos=gemini.TEXTO)
                R[f'{s}-{v}'] = {**j, 'modelo': m, 'oido': o, 'palabras_ok': dicho}
            except Exception as e: R[f'{s}-{v}'] = {'error': str(e)[:300]}
            print(s, v, R[f'{s}-{v}'], flush=True)
    return R
