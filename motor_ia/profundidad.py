"""Mapa de profundidad por imagen (Depth Anything V2 small, Apache 2.0, CPU): separa el personaje del fondo para el parallax."""
import os, urllib.request
import cv2, numpy as np
URL = 'https://github.com/fabio-sim/Depth-Anything-ONNX/releases/download/v2.0.0/depth_anything_v2_vits.onnx'
RUTA = os.environ.get('DEPTH_ONNX', os.path.expanduser('~/.cache/marea/depth_v2s.onnx'))
_S = None


def mapa(img):
    """img BGR -> float32 0..1 (1 = cerca), mismo alto/ancho. Si el modelo no está, degradé vertical (sin romper el reel)."""
    global _S
    h, w = img.shape[:2]
    try:
        if _S is None:
            import onnxruntime as ort
            if not os.path.exists(RUTA):
                os.makedirs(os.path.dirname(RUTA), exist_ok=True); urllib.request.urlretrieve(URL, RUTA + '.part'); os.replace(RUTA + '.part', RUTA)
            _S = ort.InferenceSession(RUTA, providers=['CPUExecutionProvider'])
        W, H = 518, 518
        x = cv2.cvtColor(cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        x = ((x - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
        d = np.squeeze(_S.run(None, {_S.get_inputs()[0].name: x})[0]).astype(np.float32)
        lo, hi = np.percentile(d, 2), np.percentile(d, 98); d = np.clip((d - lo) / (hi - lo + 1e-6), 0, 1)
    except Exception as e:
        print('profundidad: sin modelo,', str(e)[:120], flush=True); d = np.repeat(np.linspace(.1, .9, 518, dtype=np.float32)[:, None], 518, 1)
    d = cv2.dilate(d, np.ones((7, 7))); d = cv2.GaussianBlur(d, (0, 0), 4)      # el borde se estira hacia el fondo, no corta al personaje
    return cv2.resize(d, (w, h), interpolation=cv2.INTER_LINEAR)
