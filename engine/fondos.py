"""Fondos y personajes con IA gratis (Pollinations, sin clave) para los estilos `ia` y `cartoon`.
REGLA: la IA nunca dibuja la pileta. Solo fondos, cielos, patios vacíos y personajes; la pileta siempre es foto/video real.
Corre en Actions (workflow `fondos`); deja assets/bg/<grupo>/*.jpg|png y assets/bg/index.json.
Después de bajar, revisar a ojo y borrar cualquier fondo donde aparezca algo parecido a una pileta o un inflable.
"""
import os, sys, json, time, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f'{ROOT}/assets/bg'
NOWATER = ', no people, no text, no letters, no logos, nothing in the foreground center, vertical 9:16 composition'
P = {
 'ia': [  # surrealista / hiperreal
  'hyperreal dreamy summer sky with gigantic pastel clouds and a huge glowing sun, cinematic lighting, ultra detailed',
  'surreal giant lemon slices floating in a bright blue sky over a green lawn, hyperreal, soft shadows',
  'surreal desert of pink sand with giant oranges and palm trees under a turquoise sky, dreamlike, 8k',
  'hyperreal close up of green grass with morning dew drops and sun flare, macro photography',
  'surreal staircase made of clouds rising into a cyan sky, golden hour, dreamy',
  'giant sunflowers towering over a tiny house under a bright summer sky, surreal, hyperreal',
  'surreal melting ice cream sun dripping over orange sunset sky, pop art hyperreal',
  'dreamy pastel landscape with floating islands of grass and tiny palm trees, soft clouds',
  'hyperreal tropical leaves and bright sunlight shadows on a white wall, summer mood',
  'surreal blue sky with giant soap bubbles reflecting rainbows over a garden, hyperreal',
  'surreal orange and blue gradient sky with geometric floating spheres, 3d render, minimal',
  'hyperreal summer garden with string lights at dusk, warm bokeh, cinematic',
 ],
 'cartoon': [  # fondos 3D infantiles / dibujo
  '3d cartoon render of a sunny backyard with a wooden fence, flowers and a tree, pixar style, empty lawn, soft light',
  '3d cartoon render of a bright blue summer sky with fluffy round clouds and a smiling sun, pixar style',
  'colorful childrens book illustration of a garden with butterflies and flowers, flat cute style, empty center',
  '3d cartoon render of a cozy house patio with plants and a hammock, pixar style, sunny afternoon',
  'cute flat illustration of rolling green hills and big clouds, kids cartoon style, pastel colors',
  '3d cartoon render of a summer park with trees and a path, pixar style, bright colors',
  '3d cartoon render of a christmas decorated garden in summer with a palm tree and fairy lights, pixar style',
  'cute crayon drawing style background of sun, clouds and grass, childlike, white paper texture',
 ],
 'personajes': [  # personajes para recortar (fondo blanco liso)
  '3d cartoon smiling sun mascot character with sunglasses, pixar style, full body, isolated on plain white background',
  '3d cartoon cute happy cloud character waving, pixar style, isolated on plain white background',
  '3d cartoon little girl in a swimsuit and sunglasses jumping with joy, pixar style, full body, isolated on plain white background',
  '3d cartoon little boy in swim shorts laughing with arms up, pixar style, full body, isolated on plain white background',
  '3d cartoon cute yellow duck toy character, pixar style, isolated on plain white background',
  '3d cartoon cute watermelon slice character smiling, pixar style, isolated on plain white background',
  '3d cartoon happy dad wearing a hawaiian shirt holding a cold drink, pixar style, full body, isolated on plain white background',
  '3d cartoon happy mom with sun hat and sunglasses, pixar style, full body, isolated on plain white background',
  '3d cartoon cute dog wearing sunglasses, pixar style, full body, isolated on plain white background',
  '3d cartoon ice cream cone character smiling, pixar style, isolated on plain white background',
 ],
}

def get(prompt, path, seed, w=1080, h=1920):
    q = urllib.parse.quote(prompt + ('' if 'isolated' in prompt else NOWATER))
    url = f'https://image.pollinations.ai/prompt/{q}?width={w}&height={h}&seed={seed}&nologo=true&model=flux'
    for k in range(4):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'marea-reels'}), timeout=180).read()
            if len(data) > 20000: open(path, 'wb').write(data); return True
        except Exception as e:
            print('  reintento', k, str(e)[:80], flush=True)
        time.sleep(8 + 10 * k)
    return False

def main():
    per = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    idx = []
    for g, ps in P.items():
        os.makedirs(f'{OUT}/{g}', exist_ok=True)
        for i, p in enumerate(ps):
            for v in range(per):
                fn = f'{OUT}/{g}/{g}-{i:02d}-{v}.jpg'
                if not os.path.exists(fn):
                    ok = get(p, fn, 1000 + 37 * i + v, *((1024, 1024) if g == 'personajes' else (1080, 1920)))
                    print(g, i, v, 'ok' if ok else 'FALLÓ', flush=True); time.sleep(4)
    if any(os.scandir(f'{OUT}/personajes')):
        from rembg import remove, new_session
        from PIL import Image
        ses = new_session('u2net')
        for f in sorted(os.listdir(f'{OUT}/personajes')):
            if not f.endswith('.jpg'): continue
            png = f'{OUT}/personajes/{f[:-4]}.png'
            if not os.path.exists(png):
                im = remove(Image.open(f'{OUT}/personajes/{f}'), session=ses); im = im.crop(im.getbbox()); im.save(png)
    for g in P:
        for f in sorted(os.listdir(f'{OUT}/{g}')):
            if g == 'personajes' and not f.endswith('.png'): continue
            idx.append({'grupo': g, 'file': f'{g}/{f}'})
    json.dump(idx, open(f'{OUT}/index.json', 'w'), indent=1); print(len(idx), 'imágenes')

if __name__ == '__main__':
    main()
