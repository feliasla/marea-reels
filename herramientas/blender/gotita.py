"""Gotita: personaje 3D tipo Pixar (bpy sin interfaz) para la familia "personajes en serie".

python gotita.py plan.json salida/   -> PNG con transparencia (RGBA), uno cada `step` cuadros a 24 cps.
plan: {dur, fps:24, step:2, res:[540,960], samples, boca:[0..1 por cuadro], estados:[{t, modo:'centro'|'esquina'|'salto'|'cierre'}], seed}
La gota se arma de una esfera deformada (punta arriba), material azul brillante con capa (coat) y algo de SSS, ojos grandes
con brillo, cejas, boca que se abre con la voz, cachetes; cae del cielo al empezar (squash & stretch al tocar el piso),
respira, parpadea y salta. Sombra sobre un plano "shadow catcher" para que asiente sobre la toma real.
"""
import bpy, sys, json, math, os, random
from mathutils import Vector

plan = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
FPS = plan.get('fps', 24); STEP = plan.get('step', 2); RX, RY = plan.get('res', [540, 960])
rnd = random.Random(plan.get('seed', 1))
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; S.render.fps = FPS
D = plan['dur']; S.frame_start = 1; S.frame_end = int(D * FPS) + 1; S.frame_step = STEP
fr = lambda t: 1 + round(t * FPS)


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def mat(name, hexcol, rough=.4, coat=0.0, sss=0.0, emit=0.0, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(hexcol), 1); b.inputs['Roughness'].default_value = rough
    for k, v in (('Coat Weight', coat), ('Subsurface Weight', sss), ('Specular IOR Level', spec)):
        if k in b.inputs: b.inputs[k].default_value = v
    if sss and 'Subsurface Radius' in b.inputs: b.inputs['Subsurface Radius'].default_value = (.3, .6, 1.0)
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(hexcol), 1); b.inputs['Emission Strength'].default_value = emit
    return m


def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
    return o


def esfera(name, r, loc, m, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.object; o.name = name; o.data.materials.append(m); return smooth(o)


AZUL = mat('agua', '#2E9BFF', rough=.12, coat=1.0, sss=.25, spec=.6)
BLANCO = mat('ojo', '#FFFFFF', rough=.25, coat=.5)
NEGRO = mat('pupila', '#101522', rough=.2, coat=1.0)
BRILLO = mat('brillo', '#FFFFFF', emit=6.0)
BOCA = mat('boca', '#3A0E22', rough=.5)
LENGUA = mat('lengua', '#FF6F91', rough=.5)
ROSA = mat('cachete', '#FF7FA8', rough=.6)
CEJA = mat('ceja', '#123A7A', rough=.5)

# ---- cuerpo: esfera deformada en gota (punta arriba, base redonda)
root = bpy.data.objects.new('gotita', None); S.collection.objects.link(root)
body = esfera('cuerpo', 1.0, (0, 0, 1.0), AZUL, 96)
for v in body.data.vertices:
    z = v.co.z                         # -1..1
    if z > 0:
        k = (1 - z) ** 1.15            # se afina hacia arriba
        v.co.x *= .35 + .65 * k; v.co.y *= .35 + .65 * k; v.co.z = z * (1 + .75 * z ** 2)
    else:
        v.co.x *= 1.04; v.co.y *= 1.04; v.co.z = z * .92
body.parent = root
sub = body.modifiers.new('s', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2

cara = bpy.data.objects.new('cara', None); S.collection.objects.link(cara); cara.parent = root; cara.location = (0, -0.0, 0.0)
ojos, pupilas = [], []
for sx in (-1, 1):
    e = esfera(f'ojo{sx}', .30, (sx * .36, -.80, 1.22), BLANCO); e.scale = (1, .55, 1.18); e.parent = cara; ojos.append(e)
    p = esfera(f'pup{sx}', .17, (sx * .34, -.95, 1.18), NEGRO); p.scale = (1, .5, 1.12); p.parent = cara; pupilas.append(p)
    b1 = esfera(f'br{sx}', .055, (sx * .30 + .05, -1.03, 1.30), BRILLO, 16); b1.parent = cara
    b2 = esfera(f'br2{sx}', .025, (sx * .38 - .02, -1.03, 1.10), BRILLO, 12); b2.parent = cara
    c = esfera(f'cach{sx}', .13, (sx * .62, -.74, .86), ROSA, 24); c.scale = (1, .35, .6); c.parent = cara
    bpy.ops.mesh.primitive_cylinder_add(radius=.035, depth=.28, location=(sx * .36, -.86, 1.62), rotation=(0, math.radians(90), math.radians(sx * -8)))
    cj = bpy.context.object; cj.name = f'ceja{sx}'; cj.data.materials.append(CEJA); smooth(cj); cj.parent = cara
boca = esfera('boca', .25, (0, -.90, .72), BOCA, 32); boca.scale = (1.0, .45, .28); boca.parent = cara
lengua = esfera('lengua', .11, (0, -.93, .64), LENGUA, 24); lengua.scale = (1.0, .4, .35); lengua.parent = boca
lengua.location = (0, -.03 / .45, -.25)

# ---- manitos (dos gotitas chiquitas que flotan a los costados)
manos = []
for sx in (-1, 1):
    m = esfera(f'mano{sx}', .17, (sx * 1.18, -.15, .72), AZUL, 32); m.parent = root; manos.append(m)

# ---- sombra sobre la toma (shadow catcher)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); piso = bpy.context.object; piso.is_shadow_catcher = True

# ---- luces: key cálida, fill fría, rim de contra (look Pixar)
def luz(tipo, loc, energy, color, size=2.0, rot=None):
    L = bpy.data.lights.new(tipo + str(loc), tipo); L.energy = energy; L.color = lin(color)
    if tipo == 'AREA': L.size = size
    o = bpy.data.objects.new(L.name, L); S.collection.objects.link(o); o.location = loc
    tgt = Vector((0, 0, 1.0)); o.rotation_euler = (tgt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
luz('AREA', (-3.5, -4.5, 5.0), 900, '#FFF1D6', 4)
luz('AREA', (4.5, -3.0, 2.5), 300, '#CFE6FF', 5)
luz('AREA', (1.5, 4.0, 4.0), 900, '#FFFFFF', 3)
world = bpy.data.worlds.new('w'); S.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (*lin('#BFE3FF'), 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = .8

# ---- cámara
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); S.collection.objects.link(cam); S.camera = cam
cam.data.lens = 50; cam.location = (0, -8.6, 2.15); cam.rotation_euler = (math.radians(86), 0, 0)

# ---- animación
def key(o, path, t, val, interp='BEZIER'):
    setattr(o, path, val) if not isinstance(val, tuple) else setattr(o, path, val)
    o.keyframe_insert(data_path=path, frame=fr(t))


POS = {'centro': ((0, 0, 0), 1.0), 'esquina': ((.6, -2.6, 1.6), .40), 'cierre': ((0, 0, -.25), .82), 'salto': ((0, 0, 0), 1.0)}
est = plan.get('estados') or [{'t': 0, 'modo': 'centro'}]
# entrada: cae del cielo y aplasta al tocar
root.location = (0, 0, 9); root.keyframe_insert('location', frame=fr(0))
root.location = (0, 0, 0); root.keyframe_insert('location', frame=fr(.42))
root.scale = (.85, .85, 1.25); root.keyframe_insert('scale', frame=fr(.38))
root.scale = (1.25, 1.25, .72); root.keyframe_insert('scale', frame=fr(.48))
root.scale = (.94, .94, 1.08); root.keyframe_insert('scale', frame=fr(.62))
root.scale = (1, 1, 1); root.keyframe_insert('scale', frame=fr(.78))
prev = 'centro'
for e in est[1:]:
    t = e['t']; m = e['modo']; (loc, sc) = POS.get(m, POS['centro'])
    if m == 'salto':
        root.location = POS[prev][0]; root.keyframe_insert('location', frame=fr(t))
        root.location = (POS[prev][0][0], POS[prev][0][1], 1.6); root.keyframe_insert('location', frame=fr(t + .25))
        root.location = POS[prev][0]; root.keyframe_insert('location', frame=fr(t + .5)); continue
    root.location = POS[prev][0]; root.keyframe_insert('location', frame=fr(max(.8, t - .02)))
    s0 = POS[prev][1]; root.scale = (s0, s0, s0); root.keyframe_insert('scale', frame=fr(max(.8, t - .02)))
    root.location = loc; root.keyframe_insert('location', frame=fr(t + .4))
    root.scale = (sc * 1.1, sc * 1.1, sc * .9); root.keyframe_insert('scale', frame=fr(t + .32))
    root.scale = (sc, sc, sc); root.keyframe_insert('scale', frame=fr(t + .48))
    prev = m
# respiración + bamboleo del cuerpo (en el cuerpo, no en root)
t = .8
while t < D:
    body.scale = (1.0, 1.0, 1.0); body.keyframe_insert('scale', frame=fr(t))
    body.scale = (1.025, 1.025, .975); body.keyframe_insert('scale', frame=fr(t + .45))
    body.rotation_euler = (0, math.radians(rnd.uniform(-4, 4)), 0); body.keyframe_insert('rotation_euler', frame=fr(t + .45))
    cara.rotation_euler = (math.radians(rnd.uniform(-4, 4)), math.radians(rnd.uniform(-6, 6)), math.radians(rnd.uniform(-10, 10)))
    cara.keyframe_insert('rotation_euler', frame=fr(t + .45))
    t += .9
for i, mn in enumerate(manos):
    t = .8 + i * .3
    while t < D:
        mn.location = (mn.location.x, mn.location.y, .72); mn.keyframe_insert('location', frame=fr(t))
        mn.location = (mn.location.x, mn.location.y, .72 + rnd.uniform(.1, .35)); mn.keyframe_insert('location', frame=fr(t + .4))
        t += .8
# parpadeo
t = 1.4
while t < D:
    for o in ojos + pupilas:
        sy = o.scale.copy(); o.keyframe_insert('scale', frame=fr(t))
        o.scale = (sy.x, sy.y, .08); o.keyframe_insert('scale', frame=fr(t + .07))
        o.scale = sy; o.keyframe_insert('scale', frame=fr(t + .15))
    t += rnd.uniform(2.2, 3.6)
# boca con la voz (un valor por cuadro de render)
bo = plan.get('boca') or []
for i, v in enumerate(bo):
    f = 1 + i * STEP
    if f > S.frame_end: break
    boca.scale = (1.0 - .25 * v, .45, .12 + .95 * v); boca.keyframe_insert('scale', frame=f)
# cejas que suben con lo que dice (sorpresa) cada tanto
for i, e in enumerate(est):
    for sx, cj in ((-1, bpy.data.objects['ceja-1']), (1, bpy.data.objects['ceja1'])):
        cj.location.z = 1.62; cj.keyframe_insert('location', frame=fr(e['t']))
        cj.location.z = 1.74; cj.keyframe_insert('location', frame=fr(e['t'] + .2))
        cj.location.z = 1.62; cj.keyframe_insert('location', frame=fr(e['t'] + .7))

# ---- render
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = plan.get('samples', 12)
S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2; S.cycles.transmission_bounces = 2
try: S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'
S.render.film_transparent = True
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = RX, RY, 100
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
S.render.filepath = OUT + '/f'; S.render.use_persistent_data = True
if plan.get('preview'):
    for t in plan['preview']:
        S.frame_set(fr(t)); S.render.filepath = f'{OUT}/p_{t:05.2f}.png'; bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
