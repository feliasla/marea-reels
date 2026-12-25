"""Reloj: dispara los workflows por API (workflow_dispatch) a su hora, sin depender del cron de GitHub.

El cron de GitHub Actions se atrasa o directamente no corre en horas de carga. Este proceso corre dentro del
workflow `reloj` durante ~5 h 50 min, mira la hora cada 20 s y, cuando toca, hace `gh workflow run`.
Al terminar se relanza solo (workflow_dispatch de sí mismo); un cron cada hora de respaldo lo revive si la cadena se corta.

Antes de disparar, mira la última corrida de ese workflow: si hay una reciente (de cualquier origen), no duplica.
Env: GH_TOKEN (github.token del workflow, con actions: write) · RELOJ_MINUTOS (350) · RELOJ_DRY=1 (solo muestra)
"""
import os, sys, json, time, subprocess, datetime as dt

ART = dt.timezone(dt.timedelta(hours=-3))
DRY = os.environ.get('RELOJ_DRY') == '1'


def motor():
    """config/motor.json: 'ia' o 'viejo'. Si no se puede leer, 'viejo' (lo de siempre)."""
    try: return json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config', 'motor.json'))).get('motor', 'viejo')
    except Exception: return 'viejo'


FRESCO = [('fresco.yml', h, 50) for h in ('09:05', '11:05', '12:35', '14:05', '17:05', '18:35', '19:35', '21:35', '23:05')] \
    + [('fresco-motor.yml', '03:10', 300), ('fresco-reciclar.yml', '06:30', 180)]


def agenda_ia(day):
    """Motor IA: genera a las 05:30 (el cupo gratis de Gemini se renueva a la medianoche de California, 04:00 o 05:00 acá).
    Mismos horarios de publicación y de Buffer que siempre. Sin voces.yml ni plan.yml. FRESCO, igual."""
    a = [('metrics.yml', '04:00', 50), ('motor-ia.yml', '05:30', 6 * 60)]
    a += [('buffer.yml', h, 120) for h in ('09:40', '13:10', '16:40', '19:40')]
    a += [('publish.yml', f'{h:02d}:{m:02d}', 15) for h in range(7, 24) for m in (1, 21, 41)]
    a += FRESCO
    if day.weekday() == 4: a += [('report.yml', '08:40', 12 * 60), ('metricas-semana.yml', '09:20', 12 * 60)]
    return a


def agenda(day):
    """[(workflow, hora ART, ventana en min)] del día. Si se pasó la hora (reloj caído o cambio de turno), se dispara
    igual mientras siga dentro de la ventana. Si ese workflow ya corrió desde 5 min antes de la hora, no se repite."""
    if motor() == 'ia': return agenda_ia(day)
    a = [('voces.yml', '00:40', 16 * 60),                                 # voces de los 30 guiones del día (Chatterbox); si fallan, reintenta hasta las 16:40
         ('metrics.yml', '04:00', 50), ('plan.yml', '05:10', 17 * 60)]     # sin plan no sale nada en el día: se recupera hasta las 22
    a += [('buffer.yml', h, 120) for h in ('06:10', '09:40', '13:10', '16:40', '19:40')]
    a += [('publish.yml', f'{h:02d}:{m:02d}', 15) for h in range(7, 24) for m in (1, 21, 41)]
    a += [('fresco.yml', h, 50) for h in ('09:05', '11:05', '12:35', '14:05', '17:05', '18:35', '19:35', '21:35', '23:05')]   # reels de FRESCO (1 por turno si hay en fresco/cola; reciclados zz- van al final)
    a.append(('fresco-motor.yml', '03:10', 300))      # motor propio: 3 reels nuevos sin Canva
    a.append(('fresco-reciclar.yml', '06:30', 180))   # recicla ganadores + 1 mezcla por día (sin Canva)
    if day.weekday() == 4: a.append(('report.yml', '08:40', 12 * 60))   # viernes
    return a


def gh(*args):
    r = subprocess.run(['gh', *args], capture_output=True, text=True)
    if r.returncode != 0: raise RuntimeError(r.stderr.strip()[:300])
    return r.stdout


REINTENTOS = {'voces.yml': 2, 'plan.yml': 2, 'metrics.yml': 1, 'report.yml': 2, 'motor-ia.yml': 1, 'metricas-semana.yml': 1}   # si falló, se vuelve a disparar (dentro de su ventana)


def ultima_corrida(wf):
    out = gh('run', 'list', '--workflow', wf, '--limit', '4', '--json', 'createdAt,status,conclusion,event')
    runs = json.loads(out or '[]')
    if not runs: return None
    t = lambda r: dt.datetime.fromisoformat(r['createdAt'].replace('Z', '+00:00'))
    if runs[0].get('status') == 'completed' and runs[0].get('conclusion') == 'failure':
        hoy = t(runs[0]) - dt.timedelta(hours=12)
        fallas = sum(1 for r in runs if r.get('conclusion') == 'failure' and t(r) > hoy)
        if fallas <= REINTENTOS.get(wf, 0): return None        # falló: que el reloj lo vuelva a disparar
    return t(runs[0])


FILA = ('metricas', 'plan-diario', 'publicar-reel', 'buffer-tiktok-shorts', 'reporte-viernes', 'metricas-semana')   # `voces` no: corre aparte y guarda al final   # grupo marea-state


def fila_ocupada():
    """¿Hay algún workflow del grupo marea-state corriendo o esperando? GitHub deja UN solo run en espera por
    grupo y cancela el anterior si llega otro: por eso el reloj los manda de a uno."""
    runs = json.loads(gh('run', 'list', '--limit', '20', '--json', 'workflowName,status') or '[]')
    return next((r['workflowName'] for r in runs if r['workflowName'] in FILA and r['status'] != 'completed'), None)


def disparar(wf, motivo, *extra):
    if DRY: print('[dry]', wf, motivo, *extra, flush=True); return
    gh('workflow', 'run', wf, '--ref', os.environ.get('RELOJ_REF', 'main'), *extra)
    print(dt.datetime.now(ART).strftime('%H:%M:%S'), 'disparado', wf, motivo, flush=True)


def voces_tardias(now):
    """Si las voces de hoy terminaron bien DESPUÉS del plan (fallaron y se reintentaron), suma esos guiones a la
    cola con plan --add. Devuelve la hora de esas voces si disparó, para no repetir."""
    runs = lambda wf: json.loads(gh('run', 'list', '--workflow', wf, '--limit', '5', '--json', 'createdAt,updatedAt,status,conclusion') or '[]')
    t = lambda x: dt.datetime.fromisoformat(x.replace('Z', '+00:00')).astimezone(ART)
    hoy = now.replace(hour=0, minute=0, second=0, microsecond=0)
    ok = [r for r in runs('voces.yml') if r['conclusion'] == 'success' and t(r['createdAt']) >= hoy]
    plan = [r for r in runs('plan.yml') if t(r['createdAt']) >= hoy]
    if not ok or not plan: return None
    fin_voces = t(ok[0]['updatedAt'])
    if fin_voces <= t(plan[0]['createdAt']): return None            # el último plan ya vio estas voces
    if fila_ocupada(): return None
    disparar('plan.yml', '(voces tardías: suma los guiones a la cola)', '-f', 'add=1')
    return fin_voces


def main():
    fin = time.time() + 60 * int(os.environ.get('RELOJ_MINUTOS', 350))
    hechos = set(); esperando = None; vuelta = 0
    while time.time() < fin:
        now = dt.datetime.now(ART); vuelta += 1
        if motor() != 'ia' and vuelta % 15 == 0 and 5 <= now.hour < 22:                    # cada ~5 min
            try: voces_tardias(now)
            except Exception as e: print(now.strftime('%H:%M:%S'), 'ERROR voces tardías', e, flush=True)
        pendientes = []
        for day in (now.date() - dt.timedelta(days=1), now.date()):
            for wf, hm, win in agenda(day):
                h, m = map(int, hm.split(':'))
                due = dt.datetime(day.year, day.month, day.day, h, m, tzinfo=ART)
                if (wf, due.isoformat()) not in hechos and due <= now < due + dt.timedelta(minutes=win):
                    pendientes.append((due, wf, hm))
        # de a uno: el que tocaba antes primero (a igual hora, el orden de la agenda: métricas, plan, buffer, publicar)
        for due, wf, hm in sorted(pendientes, key=lambda x: x[0])[:1]:
            key = (wf, due.isoformat())
            try:
                last = ultima_corrida(wf)
                if last and last.astimezone(ART) >= due - dt.timedelta(minutes=5):
                    hechos.add(key); print(now.strftime('%H:%M:%S'), 'ya corrió', wf, 'a las', last.astimezone(ART).strftime('%H:%M'), flush=True); continue
                ocupado = fila_ocupada()
                if ocupado:
                    if esperando != (key, ocupado): print(now.strftime('%H:%M:%S'), 'espera', wf, f'({ocupado} en curso)', flush=True)
                    esperando = (key, ocupado); continue
                disparar(wf, f'(tocaba {hm})'); hechos.add(key); esperando = None
            except Exception as e:
                print(now.strftime('%H:%M:%S'), 'ERROR', wf, e, flush=True)   # reintenta en la próxima vuelta
        time.sleep(20)
    print('fin del turno', flush=True)


if __name__ == '__main__':
    main()
