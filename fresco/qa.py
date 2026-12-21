"""Control de calidad de un reel armado: transcribe el audio y lo compara con el guion.
uso: python fresco/qa.py fresco/cola/<id>.mp4   -> imprime OK o la lista de frases que no coinciden (palabras mal dichas / cortadas)."""
import sys, json, subprocess, difflib, re, unicodedata
import numpy as np
from faster_whisper import WhisperModel

def norm(t):
    t = unicodedata.normalize('NFD', t.lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9 ]', ' ', t).split()

def main(mp4):
    g = json.load(open(mp4[:-4] + '.json', encoding='utf-8'))
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    segs, _ = WhisperModel('small', device='cpu', compute_type='int8').transcribe(audio, language='es')
    oido = norm(' '.join(s.text for s in segs if 'amara' not in s.text.lower() and 'subtitul' not in s.text.lower()))
    malas = []
    for l in g.get('lineas', []):
        w = norm(l)
        best = max((difflib.SequenceMatcher(None, w, oido[i:i + len(w)]).ratio() for i in range(max(1, len(oido) - len(w) + 1))), default=0)
        if best < 0.7: malas.append((round(best, 2), l))
    if malas:
        print('REVISAR'); [print(f'  {r}  {l}') for r, l in malas]; print('  oído:', ' '.join(oido)); sys.exit(1)
    print('OK'); 

if __name__ == '__main__':
    main(sys.argv[1])
