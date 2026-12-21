"""Subtítulos quemados para los reels de FRESCO.

Blanco con la palabra que suena en verde, sobre una cajita negra sutil, de a 2-3 palabras.
Los tiempos salen de Whisper (faster-whisper, modelo small, CPU) y el texto del guion
(así no aparecen las palabras que la IA pronuncia mal ni las alucinaciones de Whisper).

uso: python fresco/subs.py entrada.mp4 guion.json salida.mp4
"""
import sys, os, re, json, difflib, subprocess, tempfile
import numpy as np

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
BASURA = re.compile(r'amara|subt[ií]tulos|suscr[ií]bete|gracias por ver', re.I)


def _audio(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


def _norm(t):
    return re.sub(r'[^a-záéíóúñü0-9 ]', '', t.lower())


def tiempos(path):
    from faster_whisper import WhisperModel
    m = WhisperModel(os.environ.get('WHISPER_MODEL', 'small'), device='cpu', compute_type='int8')
    segs, _ = m.transcribe(_audio(path), language='es', word_timestamps=True, vad_filter=True)
    out = []
    for s in segs:
        if BASURA.search(s.text) or not s.words:
            continue
        out.append({'t0': s.words[0].start, 't1': s.words[-1].end, 'texto': s.text.strip(),
                    'palabras': [(w.start, w.end, w.word.strip()) for w in s.words]})
    return out


def alinear(segs, lineas):
    """A cada segmento de Whisper le asigna la línea del guion que más se le parece (en orden)."""
    res, j = [], 0
    for s in segs:
        mejor, puntaje = None, 0.0
        for k in range(j, min(j + 3, len(lineas))):
            p = difflib.SequenceMatcher(None, _norm(s['texto']), _norm(lineas[k])).ratio()
            if p > puntaje:
                mejor, puntaje = k, p
        if mejor is not None and puntaje >= 0.45:
            txt, j = lineas[mejor], mejor + 1
            ws = txt.split()
            dur = s['t1'] - s['t0']
            pesos = [len(w) + 2 for w in ws]
            tot, acc, pal = sum(pesos), s['t0'], []
            for w, pz in zip(ws, pesos):
                d = dur * pz / tot
                pal.append((acc, acc + d, w)); acc += d
            res.append(pal)
        else:
            res.append(s['palabras'])          # sin línea parecida: lo que entendió Whisper
    return res


def _ts(t):
    t = max(t, 0); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'


def ass(grupos, w=720, h=1280):
    fs = int(h * 0.044)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S,Montserrat ExtraBold,{fs},&H00FFFFFF,&H00FFFFFF,&H64000000,&H64000000,0,0,0,0,100,100,0,0,3,{max(6, fs // 5)},0,2,60,60,{int(h * 0.26)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for pal in grupos:
        # bloques cortos (hasta 3 palabras y ~14 letras) para que nunca se salgan de la pantalla
        bloques, cur = [], []
        for p in pal:
            if cur and (len(cur) == 3 or len(' '.join(x for _, _, x in cur + [p])) > 14):
                bloques.append(cur); cur = []
            cur.append(p)
        if cur: bloques.append(cur)
        for blk in bloques:
            for k, (a, b, _) in enumerate(blk):
                fin = blk[k + 1][0] if k + 1 < len(blk) else b
                txt = ' '.join(('{\\c&H5FE35F&}' + x.upper() + '{\\c&HFFFFFF&}') if n == k else x.upper()
                               for n, (_, _, x) in enumerate(blk))
                ev.append(f'Dialogue: 0,{_ts(a)},{_ts(fin)},S,,0,0,0,,{txt}')
    return head + '\n'.join(ev) + '\n'


def quemar(entrada, guion, salida):
    lineas = guion if isinstance(guion, list) else [l for l in re.split(r'(?<=[.!?¿¡])\s+|\n', guion) if l.strip()]
    lineas = [re.sub(r'\s+', ' ', l).strip() for l in lineas if l.strip()]
    pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                    'stream=width,height', '-of', 'json', entrada], capture_output=True).stdout)['streams'][0]
    grupos = alinear(tiempos(entrada), lineas)
    with tempfile.NamedTemporaryFile('w', suffix='.ass', delete=False, encoding='utf-8') as f:
        f.write(ass(grupos, pr['width'], pr['height'])); a = f.name
    # corta la música muerta del final: termina 1,5 s después de la última palabra (sube la retención)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', entrada],
                               capture_output=True, text=True).stdout)
    ult = max((p[1] for g in grupos for p in g), default=dur)
    corte = []
    if dur - ult > 2.5:
        fin = ult + 1.5
        corte = ['-t', f'{fin:.2f}', '-af', f'afade=t=out:st={fin - 0.8:.2f}:d=0.8']
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', entrada, *corte, '-vf', f"ass={a}:fontsdir={FONTS}",
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', salida],
                   check=True)
    os.unlink(a)


if __name__ == '__main__':
    g = json.load(open(sys.argv[2], encoding='utf-8'))
    quemar(sys.argv[1], g.get('lineas') or g['guion'], sys.argv[3])
