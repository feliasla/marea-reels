"""Banco de tomas reales: corta los videos del editor y las filmaciones crudas en tomas cortas para usar de fondo.

Uso: python engine/clips.py <carpeta-o-videos...> [--tags jirafa,editor]
  - detecta cortes de cámara, guarda tomas de 1,5–6 s en assets/clips/ (720x1280, sin audio, livianas)
  - las etiqueta por el nombre del archivo (jirafa, ballena, parque, rip, soak, combo, chicos, caja, inflado…) + --tags
  - suma todo a assets/clips/index.json; compose.py las usa solas en las escenas "reales" del producto que corresponde
Recomendado: videos del editor SIN subtítulos ni textos quemados (si los tienen, se ven debajo de los nuestros).
"""
import os, re, sys, json, glob, subprocess, argparse, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f'{ROOT}/assets/clips'; IDX = f'{OUT}/index.json'
TAGS = {'jirafa': ('jirafa', 'giraffe', 'jir'), 'ballena': ('ballena', 'whale', 'bal'), 'parque': ('parque', 'wild', 'waves', 'water park', 'par'),
        'rip': ('rip', 'curve'), 'soak': ('soak', 'splash', 'tobogan', 'tobogán'), 'combo': ('combo',), 'chicos': ('chicos', 'nene', 'kids'),
        'caja': ('caja', 'box', 'unboxing'), 'inflado': ('infla', 'inflado')}

def dur(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)

def cuts(p, thr=.32):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-vf', f"select='gt(scene,{thr})',showinfo", '-f', 'null', '-'], capture_output=True, text=True)
    return [float(m) for m in re.findall(r'pts_time:([\d.]+)', r.stderr)]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', nargs='+'); ap.add_argument('--tags', default=''); ap.add_argument('--prefix', default='')
    ap.add_argument('--max', type=int, default=int(os.environ.get('CLIPS_MAX_POR_VIDEO', 14)))
    a = ap.parse_args(); os.makedirs(OUT, exist_ok=True)
    idx = json.load(open(IDX)) if os.path.exists(IDX) else []; have = {c['file'] for c in idx}
    files = [f for s in a.src for f in (sorted(glob.glob(os.path.join(s, '*'))) if os.path.isdir(s) else [s]) if f.lower().endswith(('.mp4', '.mov', '.m4v', '.webm'))]
    for f in files:
        name = (a.prefix + '_' + os.path.basename(f)).lower().strip('_.'); D = dur(f)
        tags = sorted({k for k, ws in TAGS.items() if any(w in name for w in ws)} | {t for t in a.tags.split(',') if t})
        pts = [0.0] + [t for t in cuts(f) if 0 < t < D] + [D]
        segs = []
        for s, e in zip(pts, pts[1:]):
            while e - s > 6: segs.append((s, s + 4.5)); s += 4.5
            if e - s >= 1.5: segs.append((s, e))
        if len(segs) > a.max:                                   # repartidas a lo largo del video, no solo el principio
            segs = [segs[int(k * len(segs) / a.max)] for k in range(a.max)]
        h = hashlib.md5(name.encode()).hexdigest()[:6]
        for k, (s, e) in enumerate(segs):
            fn = f'{re.sub(r"[^a-z0-9]+", "-", os.path.splitext(os.path.basename(f).lower())[0])[:30]}-{h}-{k:02d}.mp4'
            if fn in have: continue
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{s + .08:.2f}', '-i', f, '-t', f'{e - s - .16:.2f}', '-an', '-vf',
                            'scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=30', '-c:v', 'libx264', '-crf', '27', '-preset', 'veryfast',
                            '-pix_fmt', 'yuv420p', f'{OUT}/{fn}'], check=True)
            idx.append({'file': fn, 'dur': round(e - s - .16, 2), 'src': os.path.basename(f), 'tags': tags}); have.add(fn)
        print(os.path.basename(f), len(segs), 'tomas', tags)
    json.dump(idx, open(IDX, 'w'), ensure_ascii=False, indent=1)
    print(len(idx), 'tomas en el banco')

if __name__ == '__main__':
    main()
