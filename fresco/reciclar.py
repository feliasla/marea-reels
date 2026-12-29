"""Recicla los reels de FRESCO que mejor anduvieron y arma mezclas, sin gastar Canva.

Corre una vez por día en Actions (workflow `fresco-reciclar`, lo dispara `reloj`). Necesita el historial de git
completo (checkout con fetch-depth 0): los mp4 originales salen de los commits donde estaban en fresco/cola.

1) Reciclar: busca en Instagram las vistas de cada reel publicado hace 3+ días. Los que pasan el umbral
   (FRESCO_RECIC_UMBRAL, 1000 por defecto) vuelven a la cola con:
     - otro gancho escrito arriba los primeros 2,5 s (de GANCHOS, rota),
     - un leve zoom y color distinto (para que no sea el mismo archivo),
     - otro caption (gancho nuevo + el caption original).
   Cada reel se recicla como máximo 3 veces y nunca antes de 7 días del último reciclado.
2) Mezclar: 1 por día, si hay 3+ reels medidos. Une el arranque (problema) de 3 reels distintos y el final
   (la manta) del mejor, con carteles "1 · 2 · 3". Sin subtítulos de guion (los cortes cortan frases).

Todo lo que arma va a fresco/cola con prefijo zz-: sale en los horarios que quedan libres, después de los nuevos.
Registro en fresco/reciclados.json.

uso: python fresco/reciclar.py            (mide + arma)
     python fresco/reciclar.py --dry      (mide y muestra qué haría)
Env: FRESCO_IG_TOKEN (solo el de FRESCO, nunca el de Marea), FRESCO_RECIC_UMBRAL, FRESCO_RECIC_POR_DIA (2)
"""
import os, re, sys, json, glob, subprocess, datetime as dt, random, tempfile, shutil
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, 'engine'))
COLA = os.path.join(AQUI, 'cola')
REG = os.path.join(AQUI, 'publicados.json')
RECIC = os.path.join(AQUI, 'reciclados.json')
FUENTE = os.path.join(RAIZ, 'fonts', 'Montserrat-Black.ttf')
UMBRAL = int(os.environ.get('FRESCO_RECIC_UMBRAL', '1000'))
POR_DIA = int(os.environ.get('FRESCO_RECIC_POR_DIA', '2'))
DRY = '--dry' in sys.argv
HOY = dt.datetime.now(dt.timezone.utc)

GANCHOS = [
    '¿Sabías que tu perro\nsufre así el calor?',
    'Si tu perro hace esto,\ntiene calor',
    'Puede ser mucho peor…\ny es tu perro',
    'Imaginate vos con un\nabrigo de piel a 38°',
    'Nadie habla de esto\nen verano',
    'Mirá hasta el final 👀',
    'El truco de los dueños\nque saben',
    'Tu gato también\nla pasa mal',
]


def cargar(p, d):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return d


def guardar(p, d):
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def vistas(media_id, tok):
    import ig
    for met in ('views', 'plays', 'ig_reels_aggregated_all_plays_count'):
        try:
            d = ig._req(f'{ig.G}/{media_id}/insights?metric={met}&access_token={tok}')
            v = d['data'][0]['values'][0]['value']
            if v is not None: return int(v)
        except Exception:
            continue
    return None


def original(rid, ext):
    """Devuelve el contenido del archivo fresco/cola/<rid>.<ext> sacándolo del historial de git."""
    ruta = f'fresco/cola/{rid}.{ext}'
    h = subprocess.run(['git', 'log', '--diff-filter=D', '--format=%H', '-1', '--', ruta], cwd=RAIZ,
                       capture_output=True, text=True).stdout.strip()
    if not h: return None
    r = subprocess.run(['git', 'show', f'{h}^:{ruta}'], cwd=RAIZ, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def ff(*a):
    r = subprocess.run(['ffmpeg', '-y', '-v', 'error', *a], capture_output=True, text=True)
    if r.returncode != 0: raise RuntimeError(r.stderr[-400:])


def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True).stdout.strip() or 0)


def texto(t, y, size, hasta=None, desde=None):
    """drawtext con caja negra suave; t con \n para dos líneas."""
    lineas = t.split('\n'); out = []
    for i, l in enumerate(lineas):
        l = re.sub(r'[^\w\s¿?¡!.,:°%…+\-]', '', l).strip()
        l = l.replace(':', '\\:').replace("'", '\u2019').replace('%', '\\%')
        en = ''
        if desde is not None or hasta is not None:
            en = f":enable='between(t,{desde or 0},{hasta or 999})'"
        out.append(f"drawtext=fontfile={FUENTE}:text='{l}':fontsize={size}:fontcolor=white:box=1:boxcolor=black@0.55:"
                   f"boxborderw=18:x=(w-text_w)/2:y={y}+{i}*{int(size*1.35)}{en}")
    return ','.join(out)


def reciclar_uno(rid, n, gancho):
    mp4 = original(rid, 'mp4'); js = original(rid, 'json')
    if not mp4 or not js: return None
    g = json.loads(js)
    tmp = tempfile.mkdtemp()
    src = os.path.join(tmp, 'in.mp4'); open(src, 'wb').write(mp4)
    nid = f'zz-recic-{rid}-{n}'
    dst = os.path.join(COLA, nid + '.mp4')
    vf = ("scale=iw*1.06:ih*1.06,crop=iw/1.06:ih/1.06,eq=saturation=1.08:contrast=1.03,"
          + texto(gancho, 'h*0.12', 64, hasta=2.5))
    ff('-i', src, '-vf', vf, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-c:a', 'copy', dst)
    g['id'] = nid
    g['titulo'] = g.get('titulo', '') + f' (reciclado {n})'
    g['formato'] = (g.get('formato') or '') + ' / reciclado'
    g['caption'] = gancho.replace('\n', ' ') + ' 👇\n\n' + (g.get('caption') or '')
    g['reciclado_de'] = rid
    g.pop('solo', None); g.pop('intentos_ig', None)
    if not str(g.get('formato', '')).startswith('peluche'): g.pop('subs', None)   # los peluche ya traen subtítulos dibujados
    guardar(os.path.join(COLA, nid + '.json'), g)
    shutil.rmtree(tmp, ignore_errors=True)
    return nid


def mezclar(ids):
    """Arranque (0–5 s) de 3 reels + final (últimos 9 s) del mejor, con carteles 1·2·3."""
    tmp = tempfile.mkdtemp(); partes = []
    for i, rid in enumerate(ids[:3]):
        b = original(rid, 'mp4')
        if not b: return None
        p = os.path.join(tmp, f'{i}.mp4'); open(p, 'wb').write(b)
        o = os.path.join(tmp, f'p{i}.mp4')
        vf = ('scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,'
              + texto('Señal 1 de que tu\nperro tiene calor' if i == 0 else f'Señal {i+1}', 'h*0.10', 58))
        ff('-i', p, '-t', '5', '-vf', vf, '-af', 'aresample=44100', '-ac', '2',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-c:a', 'aac', o)
        partes.append(o)
    best = os.path.join(tmp, '0.mp4'); d = dur(best)
    fin = os.path.join(tmp, 'fin.mp4')
    vf = ('scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,'
          + texto('La solución que no\nusa enchufe ni agua', 'h*0.10', 58, hasta=3)
          + ',' + texto('Comentá QUIERO 👇', 'h*0.78', 66, desde=max(0, 9 - 3.5)))
    ff('-ss', str(max(0, d - 9)), '-i', best, '-vf', vf, '-af', 'aresample=44100', '-ac', '2',
       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-c:a', 'aac', fin)
    partes.append(fin)
    lst = os.path.join(tmp, 'l.txt'); open(lst, 'w').write(''.join(f"file '{p}'\n" for p in partes))
    nid = f'zz-mezcla-{HOY:%Y%m%d}'
    ff('-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', os.path.join(COLA, nid + '.mp4'))
    guardar(os.path.join(COLA, nid + '.json'), {
        'id': nid, 'titulo': 'FRESCO - 3 señales de que tu perro tiene calor (mezcla)', 'formato': 'mezcla',
        'subs': False, 'mezcla_de': ids[:3],
        'caption': 'Si tu perro hace alguna de estas 3 cosas, tiene calor y no te lo está diciendo 🥵 '
                   'Comentá QUIERO y te mando el precio con envío gratis 💙 #perros #gatos #calor #argentina'})
    shutil.rmtree(tmp, ignore_errors=True)
    return nid


def main():
    tok = os.environ.get('FRESCO_IG_TOKEN', '').strip()
    pub = cargar(REG, []); rec = cargar(RECIC, {})
    medidos = {}
    for p in pub:
        rid = p.get('id', '')
        mid = str((p.get('redes') or {}).get('instagram') or '')
        if not mid.isdigit() or rid.startswith('zz-') or rid in medidos: continue
        f = dt.datetime.fromisoformat(p['fecha'])
        if (HOY - f).days < 3: continue
        v = vistas(mid, tok) if tok else None
        if v is not None: medidos[rid] = v
    print('vistas:', json.dumps(dict(sorted(medidos.items(), key=lambda x: -x[1])), ensure_ascii=False))
    rec.setdefault('_vistas', {}).update({k: {'vistas': v, 'medido': HOY.isoformat()} for k, v in medidos.items()})

    cand = []
    for rid, v in sorted(medidos.items(), key=lambda x: -x[1]):
        r = rec.get(rid, {})
        if v < UMBRAL or r.get('veces', 0) >= 3: continue
        if r.get('ultimo') and (HOY - dt.datetime.fromisoformat(r['ultimo'])).days < 7: continue
        cand.append(rid)
    hechos = []
    for rid in cand[:POR_DIA]:
        r = rec.setdefault(rid, {'veces': 0})
        n = r['veces'] + 1
        gancho = GANCHOS[(len(rec) + n + sum(map(ord, rid))) % len(GANCHOS)]
        if DRY: print('[dry] reciclaría', rid, n, repr(gancho)); continue
        try:
            nid = reciclar_uno(rid, n, gancho)
        except Exception as e:
            print('no se pudo reciclar', rid, e); continue
        if nid:
            r['veces'] = n; r['ultimo'] = HOY.isoformat(); hechos.append(nid)

    top = [k for k, _ in sorted(medidos.items(), key=lambda x: -x[1])][:6]
    if os.environ.get('FRESCO_MEZCLA') == '1' and len(top) >= 3 and not glob.glob(os.path.join(COLA, f'zz-mezcla-{HOY:%Y%m%d}*')):
        elegidos = random.sample(top, 3)
        elegidos.sort(key=lambda k: -medidos[k])
        if DRY: print('[dry] mezclaría', elegidos)
        else:
            try:
                nid = mezclar(elegidos)
                if nid: hechos.append(nid)
            except Exception as e:
                print('no se pudo mezclar', e)
    if not DRY: guardar(RECIC, rec)
    print('armados:', hechos)


if __name__ == '__main__':
    main()
