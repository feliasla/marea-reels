"""Renderiza las pruebas de personajes IA (formatos/pruebas/ia*) en GPU gratis, hasta donde alcance la cuota del día.

Lo que ya salió no se repite; lo que no entró hoy sale en la próxima corrida (los movimientos quedan cacheados).
Deja cada video en out/pruebas_ia/<id>.mp4 y el gasto de GPU por video en out/pruebas_ia/gasto.json.
"""
import os, sys, json, glob, time, datetime as dt
AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI); sys.path.insert(0, os.path.dirname(AQUI))
import generar as G
import render as R

OUT = f'{ROOT}/out/pruebas_ia'; os.makedirs(OUT, exist_ok=True)
GASTO = f'{OUT}/gasto.json'
gasto = json.load(open(GASTO)) if os.path.exists(GASTO) else {}
for d in sorted(glob.glob(f'{ROOT}/formatos/pruebas/ia*/')):
    sid = os.path.basename(d.rstrip('/'))
    if os.path.exists(f'{OUT}/{sid}.mp4'): continue
    t0 = dt.datetime.utcnow().isoformat(timespec='seconds') + 'Z'; w = time.time()
    try:
        rep = R.render(d, f'{OUT}/{sid}.mp4')
        usos = G.gasto(t0)
        gasto[sid] = {'gpu_seg': round(sum(x['seg'] for x in usos if x['ok']), 1), 'por_paso': [(x['paso'], x['seg']) for x in usos],
                      'cpu_seg': round(time.time() - w, 1), 'reglas': (rep or {}).get('fallas')}
        print(sid, 'listo', gasto[sid], flush=True)
    except G.SinCuota as e:
        print(sid, 'sin cuota de GPU por hoy:', e, flush=True); break
    except Exception as e:
        print(sid, 'ERROR', repr(e)[:300], flush=True)
        gasto[sid] = {'error': repr(e)[:300], 'por_paso': [(x['paso'], x['seg'], x.get('error')) for x in G.gasto(t0)]}
    json.dump(gasto, open(GASTO, 'w'), ensure_ascii=False, indent=1)
json.dump(gasto, open(GASTO, 'w'), ensure_ascii=False, indent=1)
