"""Personajes con IA libre en GPU gratis (Hugging Face ZeroGPU; Kaggle cuando la cuenta lo permita).

Pasos y caché (todo lo caro se hace UNA vez por personaje y se reusa en todos los videos):
  1. imagen base       FLUX.1-schnell                      assets/personajes_ia/<id>/base.png         (una vez)
  2. movimientos       Wan 2.2 imagen→video (Lightning)    assets/personajes_ia/<id>/<accion>.mp4     (una vez por acción)
  3. boca              LatentSync (video + voz)            por video, solo caras humanas (bebés)
  4. recorte           rembg u2net (CPU, gratis)           cuadros RGBA → los compone formatos/titeres/motor.py

Cuota: cuenta gratis de Hugging Face = 5 min de GPU por día (sin cuenta, 2 min compartidos). Cada llamada queda
anotada en state/gpu_gratis.json (segundos de reloj: incluyen la cola, así que es un techo del uso real de GPU).
Necesita el secret HF_TOKEN (token gratis "read" de huggingface.co/settings/tokens).

python formatos/ia_libre/generar.py base <id>            imagen base
python formatos/ia_libre/generar.py clip <id> <accion>   movimiento
python formatos/ia_libre/generar.py todo <id>            base + habla + festeja + saluda
"""
import os, sys, json, time, shutil, subprocess, datetime as dt
AQUI = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(AQUI))
CAT = json.load(open(f'{AQUI}/personajes.json'))
DIR = f'{ROOT}/assets/personajes_ia'
LOG = f'{ROOT}/state/gpu_gratis.json'
SPACES = {'imagen': 'black-forest-labs/FLUX.1-schnell', 'video': 'Saravutw/WAN2.2_I2V_LIGHTNING_4-8step_custom', 'labios': 'fffiloni/LatentSync'}
DUR_ACCION = {'habla': 5.0, 'festeja': 3.5, 'saluda': 3.5}


class SinCuota(Exception): pass


def anotar(paso, pid, seg, ok=True, extra=None):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    L = json.load(open(LOG)) if os.path.exists(LOG) else []
    L.append({'fecha': dt.datetime.utcnow().isoformat(timespec='seconds') + 'Z', 'paso': paso, 'personaje': pid, 'seg': round(seg, 1), 'ok': ok, **(extra or {})})
    json.dump(L[-500:], open(LOG, 'w'), ensure_ascii=False, indent=1)


def cliente(clave):
    from gradio_client import Client
    tok = os.environ.get('HF_TOKEN') or None
    return Client(SPACES[clave], hf_token=tok, verbose=False)


def llamar(clave, pid, paso, **kw):
    t = time.time()
    try:
        r = cliente(clave).predict(**kw)
    except Exception as e:
        anotar(paso, pid, time.time() - t, ok=False, extra={'error': str(e)[:200]})
        if 'quota' in str(e).lower() or 'runs limit' in str(e).lower(): raise SinCuota(str(e)[:200])
        raise
    anotar(paso, pid, time.time() - t)
    return r


def ruta(x):
    if isinstance(x, (list, tuple)): x = x[0]
    if isinstance(x, dict): x = x.get('path') or x.get('video') or x.get('url')
    return x


def base(pid):
    out = f'{DIR}/{pid}/base.png'
    if os.path.exists(out): return out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    p = CAT['personajes'][pid]
    img, _ = llamar('imagen', pid, 'imagen', prompt=p['prompt'] + ', ' + CAT['fondo'], seed=7, randomize_seed=False, width=768, height=1024,
                    num_inference_steps=4, api_name='/infer')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', ruta(img), out], check=True)
    return out


def clip(pid, accion):
    out = f'{DIR}/{pid}/{accion}.mp4'
    if os.path.exists(out): return out
    from gradio_client import handle_file
    b = base(pid)
    r = llamar('video', pid, f'video:{accion}', input_image=handle_file(b), last_image=handle_file(b) if accion != 'festeja' else handle_file(b),
               prompt=CAT['acciones'][accion] + ', ' + CAT['personajes'][pid]['prompt'].split(',')[0], steps=4,
               negative_prompt='blurry, low quality, deformed, extra limbs, watermark, text, camera movement, background change',
               duration_seconds=DUR_ACCION[accion], seed=11, randomize_seed=False, api_name='/generate_video')
    shutil.copy(ruta(r), out)
    return out


def labios(pid, video, audio, out):
    """Sincroniza la boca con la voz (LatentSync). video: el 'habla' en bucle ida y vuelta, del largo de la voz."""
    from gradio_client import handle_file
    r = llamar('labios', pid, 'labios', input_video_path=handle_file(video), input_audio_path=handle_file(audio), api_name='/generate_lip_sync_video')
    shutil.copy(ruta(r), out)
    return out


def bucle(src, dur, out, fps=30):
    """Ida y vuelta del clip (sin salto) hasta cubrir dur."""
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-filter_complex', '[0:v]fps=%d,split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1[v]' % fps,
                    '-map', '[v]', '-an', f'{out}.pp.mp4'], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', f'{out}.pp.mp4', '-t', f'{dur:.3f}', '-c:v', 'libx264', '-crf', '16',
                    '-pix_fmt', 'yuv420p', out], check=True)
    os.remove(f'{out}.pp.mp4')
    return out


_ses = None


def recortar(video, carpeta, fps=30, alto=900):
    """Cuadros RGBA (PNG) sin fondo, con rembg. Cacheado por carpeta."""
    global _ses
    if os.path.exists(f'{carpeta}/listo'): return sorted(f'{carpeta}/{x}' for x in os.listdir(carpeta) if x.endswith('.png'))
    os.makedirs(carpeta, exist_ok=True)
    from rembg import remove, new_session
    from PIL import Image
    _ses = _ses or new_session('u2net')
    tmp = f'{carpeta}/_in'; os.makedirs(tmp, exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vf', f'fps={fps},scale=-2:{alto}', f'{tmp}/%05d.png'], check=True)
    for f in sorted(os.listdir(tmp)):
        im = Image.open(f'{tmp}/{f}').convert('RGB')
        remove(im, session=_ses, post_process_mask=True).save(f'{carpeta}/{f}')
    shutil.rmtree(tmp); open(f'{carpeta}/listo', 'w').write('ok')
    return sorted(f'{carpeta}/{x}' for x in os.listdir(carpeta) if x.endswith('.png'))


def gasto(desde=None):
    L = json.load(open(LOG)) if os.path.exists(LOG) else []
    return [x for x in L if not desde or x['fecha'] >= desde]


if __name__ == '__main__':
    cmd, pid = sys.argv[1], sys.argv[2]
    if cmd == 'base': print(base(pid))
    elif cmd == 'clip': print(clip(pid, sys.argv[3]))
    elif cmd == 'todo':
        print(base(pid))
        for a in DUR_ACCION: print(clip(pid, a))
