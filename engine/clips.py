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
    r = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', p, '-vf', f"select='gt(scene,{thr})',showinfo", '-f', 'null', '-'], capture_output=True, text=True)
    return [float(m) for m in re.findall(r'pts_time:([\d.]+)', r.stderr)]

def cara(path):
    """¿Hay una persona hablando a cámara? (cara grande). Esas tomas no sirven de fondo: no coincide con nuestra voz."""
    try:
        import cv2
    except Exception:
        return None
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    cap = cv2.VideoCapture(path); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1); hits = 0
    for k in (.2, .5, .8):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * k)); ok, fr = cap.read()
        if not ok: continue
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        fs = casc.detectMultiScale(g, 1.1, 6, minSize=(int(g.shape[1] * .16), int(g.shape[1] * .16)))
        hits += len(fs) > 0
    return hits >= 2

def sin_producto(path):
    """Toma sin pileta ni patio (ej. living, regalos): casi nada de azul/naranja/verde saturado."""
    try:
        import cv2, numpy as np
    except Exception:
        return None
    cap = cv2.VideoCapture(path); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1); fr = []
    for k in (.3, .7):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * k)); ok, f = cap.read()
        if ok: fr.append(f)
    if not fr: return None
    hsv = cv2.cvtColor(np.concatenate(fr), cv2.COLOR_BGR2HSV); h, s_, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    viv = (s_ > 110) & (v > 70) & (((h >= 90) & (h <= 130)) | ((h >= 5) & (h <= 25)) | ((h >= 35) & (h <= 85)))
    blue = ((s_ > 100) & (v > 60) & (h >= 90) & (h <= 125)).mean(); org = ((s_ > 120) & (v > 90) & (h >= 5) & (h <= 22)).mean()
    return viv.mean() < .2 or (blue < .03 and org < .15)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', nargs='+'); ap.add_argument('--tags', default=''); ap.add_argument('--prefix', default='')
    ap.add_argument('--max', type=int, default=int(os.environ.get('CLIPS_MAX_POR_VIDEO', 14)))
    a = ap.parse_args(); os.makedirs(OUT, exist_ok=True)
    idx = json.load(open(IDX)) if os.path.exists(IDX) else []; have = {c['file'] for c in idx}
    files = [f for s in a.src for f in (sorted(glob.glob(os.path.join(s, '*'))) if os.path.isdir(s) else [s]) if f.lower().endswith(('.mp4', '.mov', '.m4v', '.webm'))]
    for f in files:
        name = (a.prefix + '_' + os.path.basename(f)).lower().strip('_.'); D = dur(f)
        tags = sorted({k for k, ws in TAGS.items() if any(w in name for w in ws)} | {t for t in a.tags.split(',') if t}
                      | ({'editor'} if re.search(r'(^|[_/ -])ad\d', name) else set()))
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
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{s + .08:.2f}', '-i', f, '-t', f'{e - s - .16:.2f}', '-an', '-vf',
                            'scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=30', '-c:v', 'libx264', '-crf', '27', '-preset', 'veryfast',
                            '-pix_fmt', 'yuv420p', f'{OUT}/{fn}'], check=True)
            c = cara(f'{OUT}/{fn}')
            idx.append({'file': fn, 'dur': round(e - s - .16, 2), 'src': os.path.basename(f), 'tags': tags + (['cara'] if c else [])}); have.add(fn)
        print(os.path.basename(f), len(segs), 'tomas', tags)
    for c in idx:                                   # tomas viejas: revisar caras y etiqueta del editor una vez
        if c.get('revisada'): continue
        if re.search(r'(^|[_/ -])ad\d', c['src'].lower()) and 'editor' not in c['tags']: c['tags'].append('editor')
        if cara(f'{OUT}/{c["file"]}') and 'cara' not in c['tags']: c['tags'].append('cara')
        c['revisada'] = True
    for c in idx:
        if c.get('revisada2'): continue
        if sin_producto(f'{OUT}/{c["file"]}') and 'sinproducto' not in c['tags']: c['tags'].append('sinproducto')
        c['revisada2'] = True
    os.makedirs(f'{OUT}/fotos', exist_ok=True)
    for c in idx:                                   # una foto fija de cada toma (para grillas, tarjetas, recuadros)
        jp = f'{OUT}/fotos/{c["file"][:-4]}.jpg'
        if not os.path.exists(jp):
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{c["dur"] / 2:.2f}', '-i', f'{OUT}/{c["file"]}', '-frames:v', '1', '-vf', 'crop=iw:ih*0.46:0:ih*0.12' if 'editor' in c['tags'] else 'crop=iw:ih*0.8:0:ih*0.2', '-q:v', '4', jp])   # sin títulos quemados (arriba) ni subtítulos del editor (abajo)
        if 'foto_ok' not in c:            # el cuadro fijo también tiene que mostrar producto (no un living o una caja)
            try:
                import cv2, numpy as np
                f = cv2.imread(jp); hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); h, s_, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
                blue = ((s_ > 100) & (v > 60) & (h >= 90) & (h <= 125)).mean(); org = ((s_ > 120) & (v > 90) & (h >= 5) & (h <= 22)).mean()
                c['foto_ok'] = bool(blue >= .08 or org >= .15)
            except Exception: c['foto_ok'] = True
    json.dump(idx, open(IDX, 'w'), ensure_ascii=False, indent=1)
    print(len(idx), 'tomas en el banco,', sum('cara' in c['tags'] for c in idx), 'con persona hablando (no se usan de fondo)')

if __name__ == '__main__':
    main()
