"""Une las partes de un reel de FRESCO (ej. A y B de 15 s de Canva) y lo deja en la cola.

uso: python fresco/armar.py <id> "<título>" <formato> parteA.mp4 [parteB.mp4 ...] --lineas "línea 1|línea 2|..." [--caption "texto"]
Deja fresco/cola/<fecha>-<id>.mp4 (720x1280, 30 fps, AAC) y fresco/cola/<fecha>-<id>.json.
"""
import sys, os, json, argparse, subprocess, tempfile, datetime as dt
AQUI = os.path.dirname(os.path.abspath(__file__))

ap = argparse.ArgumentParser()
ap.add_argument('id'); ap.add_argument('titulo'); ap.add_argument('formato'); ap.add_argument('partes', nargs='+')
ap.add_argument('--lineas', required=True); ap.add_argument('--caption', default='')
a = ap.parse_args()

nom = f"{dt.date.today():%Y%m%d}-{a.id}"
os.makedirs(os.path.join(AQUI, 'cola'), exist_ok=True)
out = os.path.join(AQUI, 'cola', nom + '.mp4')
tmp = tempfile.mkdtemp(); norm = []
for i, p in enumerate(a.partes):   # mismas medidas/fps/audio en todas las partes, así el concat no se rompe
    q = os.path.join(tmp, f'{i}.mp4'); norm.append(q)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', p, '-vf', 'scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=30',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-c:a', 'aac', '-ar', '44100', '-ac', '2', q], check=True)
lst = os.path.join(tmp, 'l.txt'); open(lst, 'w').write(''.join(f"file '{q}'\n" for q in norm))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', out], check=True)
json.dump({'id': nom, 'titulo': a.titulo, 'formato': a.formato, 'lineas': [l.strip() for l in a.lineas.split('|') if l.strip()],
           'caption': a.caption or a.titulo}, open(out[:-4] + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(out)
