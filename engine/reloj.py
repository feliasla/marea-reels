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


def agenda(day):
    """[(workflow, hora ART, ventana en min)] del día. Si se pasó la hora (reloj caído o cambio de turno), se dispara
    igual mientras siga dentro de la ventana. Si ese workflow ya corrió desde 5 min antes de la hora, no se repite."""
    a = [('metrics.yml', '04:00', 50), ('plan.yml', '05:00', 17 * 60)]     # sin plan no sale nada en el día: se recupera hasta las 22
    a += [('buffer.yml', h, 120) for h in ('06:10', '13:10', '19:40')]
    a += [('publish.yml', f'{h:02d}:{m:02d}', 25) for h in range(8, 23) for m in (1, 31)]
    if day.weekday() == 4: a.append(('report.yml', '08:40', 12 * 60))   # viernes
    return a


def gh(*args):
    r = subprocess.run(['gh', *args], capture_output=True, text=True)
    if r.returncode != 0: raise RuntimeError(r.stderr.strip()[:300])
    return r.stdout


def ultima_corrida(wf):
    out = gh('run', 'list', '--workflow', wf, '--limit', '1', '--json', 'createdAt,status,event')
    runs = json.loads(out or '[]')
    if not runs: return None
    return dt.datetime.fromisoformat(runs[0]['createdAt'].replace('Z', '+00:00'))


def disparar(wf, motivo):
    if DRY: print('[dry]', wf, motivo, flush=True); return
    gh('workflow', 'run', wf, '--ref', os.environ.get('RELOJ_REF', 'main'))
    print(dt.datetime.now(ART).strftime('%H:%M:%S'), 'disparado', wf, motivo, flush=True)


def main():
    fin = time.time() + 60 * int(os.environ.get('RELOJ_MINUTOS', 350))
    hechos = set()
    while time.time() < fin:
        now = dt.datetime.now(ART)
        for day in (now.date() - dt.timedelta(days=1), now.date()):
            for wf, hm, win in agenda(day):
                h, m = map(int, hm.split(':'))
                due = dt.datetime(day.year, day.month, day.day, h, m, tzinfo=ART)
                key = (wf, due.isoformat())
                if key in hechos or not (due <= now < due + dt.timedelta(minutes=win)): continue
                hechos.add(key)
                try:
                    last = ultima_corrida(wf)
                    if last and last.astimezone(ART) >= due - dt.timedelta(minutes=5):
                        print(now.strftime('%H:%M:%S'), 'ya corrió', wf, 'a las', last.astimezone(ART).strftime('%H:%M'), flush=True); continue
                    disparar(wf, f'(tocaba {hm})')
                except Exception as e:
                    hechos.discard(key)   # reintenta en la próxima vuelta mientras siga dentro de la ventana
                    print(now.strftime('%H:%M:%S'), 'ERROR', wf, e, flush=True)
        time.sleep(20)
    print('fin del turno', flush=True)


if __name__ == '__main__':
    main()
