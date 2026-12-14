"""Escena 3D low-poly para Blender (corre con el módulo bpy, sin interfaz): python escena.py plan.json salida/

Diorama "patio": isla de pasto low-poly, cerco, árboles, casita, un reloj que marca la hora del guion,
el sol que cruza el cielo (mañana → mediodía → atardecer), nube de tormenta con rayo si el guion la nombra,
y un cartel 3D por frase con la palabra clave. En el centro, una PANTALLA en magenta puro (emisión, vista Standard):
ffmpeg pone detrás la toma REAL a resolución completa. La pantalla mira siempre a cámara (Track To).
Render: Cycles en CPU (EEVEE necesita OpenGL y en Actions no hay), pocas muestras + denoise, a 12 cps.
"""
import bpy, sys, json, math, os, random
from mathutils import Vector, Euler

plan = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
FPS = 24; STEP = plan.get('step', 2); RX, RY = plan.get('res', [540, 960])
rnd = random.Random(plan.get('seed', 1))
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; S.render.fps = FPS
D = plan['dur']; END = plan['end']; TOT = D + END
S.frame_start = 1; S.frame_end = int(TOT * FPS) + 1; S.frame_step = STEP
fr = lambda t: 1 + round(t * FPS)


def mat(name, rgb, emit=0.0, rough=0.85):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    return m


def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)   # sRGB -> lineal


def curvas(o):
    ad = o.animation_data
    if not ad or not ad.action: return []
    act = ad.action
    if hasattr(act, 'fcurves'): return list(act.fcurves)
    return [c for l in act.layers for st in l.strips for b in st.channelbags for c in b.fcurves]


def flat(o):
    for p in o.data.polygons: p.use_smooth = False
    return o


def add(o, m):
    o.data.materials.append(m); return flat(o)


M = {k: mat(k, hexc(v)) for k, v in dict(pasto='#5fbf4a', pasto2='#3f9a3c', tierra='#8a5a3a', madera='#b98250', madera2='#8f5c33',
                                           hoja='#3d9e4f', hoja2='#69c25a', casa='#f2e6cf', techo='#e0663a', puerta='#2f5fa8',
                                           blanco='#f4f0e6', navy='#1c2f6b', poste='#30343f', rojo='#e04848', amarillo='#ffd34a',
                                           nube='#ffffff', tormenta='#4a4f63', piedra='#a7a9b4').items()}
VERDE = bpy.data.materials.new('pantalla'); VERDE.use_nodes = True
nt = VERDE.node_tree; nt.nodes.clear()
em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1, 0, 1, 1); em.inputs['Strength'].default_value = 1.0
outn = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], outn.inputs[0])

# ---------------------------------------------------------------- isla
bpy.ops.mesh.primitive_cylinder_add(vertices=22, radius=6.2, depth=0.7, location=(0, 0, -0.35)); isla = add(bpy.context.object, M['pasto'])
bpy.ops.mesh.primitive_cone_add(vertices=22, radius1=6.2, radius2=2.2, depth=3.2, location=(0, 0, -2.3), rotation=(math.pi, 0, 0)); add(bpy.context.object, M['tierra'])
for i in range(9):   # piedras y matas
    a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(3.6, 5.6)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(.18, .35), location=(r * math.cos(a), r * math.sin(a), .05))
    add(bpy.context.object, M['piedra'] if i % 2 else M['pasto2'])
# cerco atrás
for i in range(13):
    x = -4.8 + i * .8
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 3.9 + .15 * math.sin(i), .7)); o = bpy.context.object; o.scale = (.16, .08, .75); add(o, M['madera'])
for z in (.45, 1.05):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 3.85, z)); o = bpy.context.object; o.scale = (5.1, .05, .06); add(o, M['madera2'])
# árboles
for x, y, s in ((-4.3, 2.2, 1.2), (4.4, 2.6, 1.0), (3.6, -3.4, .8)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.16 * s, depth=1.4 * s, location=(x, y, .7 * s)); add(bpy.context.object, M['madera2'])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0 * s, location=(x, y, 1.9 * s)); add(bpy.context.object, M['hoja'])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.6 * s, location=(x + .5 * s, y - .3, 2.5 * s)); add(bpy.context.object, M['hoja2'])
# casita
bpy.ops.mesh.primitive_cube_add(size=1, location=(-3.2, 4.6, 1.1)); o = bpy.context.object; o.scale = (2.2, 1.6, 2.2); add(o, M['casa'])
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.0, depth=1.2, location=(-3.2, 4.6, 2.8), rotation=(0, 0, math.pi / 4)); o = bpy.context.object; o.scale = (1.15, .85, 1); add(o, M['techo'])
bpy.ops.mesh.primitive_cube_add(size=1, location=(-3.0, 3.78, .65)); o = bpy.context.object; o.scale = (.55, .05, 1.2); add(o, M['puerta'])

# ---------------------------------------------------------------- pantalla (la toma real va acá)
SW, SH = 3.4, 4.25
piv = bpy.data.objects.new('piv', None); S.collection.objects.link(piv); piv.location = (0, .6, 2.85)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); marco = add(bpy.context.object, M['navy']); marco.scale = (SW + .3, .18, SH + .3); marco.parent = piv
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -.1, 0), rotation=(math.pi / 2, 0, 0)); scr = bpy.context.object; scr.scale = (SW, SH, 1); scr.data.materials.append(VERDE); scr.parent = piv
for x in (-1.2, 1.2):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.1, depth=1.6, location=(x, .6, .3)); add(bpy.context.object, M['poste'])

# ---------------------------------------------------------------- reloj (marca la hora del "horario")
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.08, depth=2.2, location=(3.6, -.6, 1.1)); add(bpy.context.object, M['poste'])
reloj = bpy.data.objects.new('reloj', None); S.collection.objects.link(reloj); reloj.location = (3.6, -.6, 2.6)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.75, depth=.18, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0)); o = add(bpy.context.object, M['blanco']); o.parent = reloj
bpy.ops.mesh.primitive_torus_add(major_radius=.78, minor_radius=.07, major_segments=16, minor_segments=4, rotation=(math.pi / 2, 0, 0)); o = add(bpy.context.object, M['rojo']); o.parent = reloj
manecillas = []
for L, w in ((.55, .07), (.38, .1)):
    h = bpy.data.objects.new('h', None); S.collection.objects.link(h); h.parent = reloj; h.location = (0, -.12, 0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, L / 2)); o = add(bpy.context.object, M['navy']); o.scale = (w, .04, L); o.parent = h
    manecillas.append(h)
for k, h in enumerate(manecillas):   # minutero da 6 vueltas en todo el video, la horaria media
    h.rotation_euler = (0, 0, 0); h.keyframe_insert('rotation_euler', frame=1)
    h.rotation_euler = (0, -(12 if k == 0 else 1) * math.pi, 0); h.keyframe_insert('rotation_euler', frame=fr(TOT))
    for fc in curvas(h):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ---------------------------------------------------------------- sol, cielo, tormenta
world = bpy.data.worlds.new('w'); S.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); S.collection.objects.link(sun); sun.data.energy = 3.2; sun.data.angle = .2
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.9); bola = bpy.context.object; bola.data.materials.append(mat('solm', hexc('#ffd34a'), emit=4)); flat(bola)
cielos = [('#8fd3ff', 1.0), ('#a6e0ff', 1.15), ('#ffb36b', .9), ('#5a4c8f', .55)]
def cielo(t, c, s):
    bg.inputs['Color'].default_value = (*hexc(c), 1); bg.inputs['Strength'].default_value = s
    bg.inputs['Color'].keyframe_insert('default_value', frame=fr(t)); bg.inputs['Strength'].keyframe_insert('default_value', frame=fr(t))
for k, (c, s) in enumerate(cielos): cielo(TOT * k / (len(cielos) - 1), c, s)
for k in range(9):   # el sol cruza: este → cenit → oeste
    u = k / 8; t = TOT * u; a = math.pi * (.08 + .84 * u)
    bola.location = (9 * math.cos(a), 6, 1.5 + 9 * math.sin(a)); bola.keyframe_insert('location', frame=fr(t))
    sun.rotation_euler = Euler((math.radians(70 - 55 * math.sin(math.pi * u)), 0, math.radians(-60 + 120 * u))); sun.keyframe_insert('rotation_euler', frame=fr(t))
    sun.data.color = (1, .95 - .35 * max(0, u - .6), .9 - .55 * max(0, u - .55)); sun.data.keyframe_insert('color', frame=fr(t))
if plan.get('tormenta'):
    t0, t1 = plan['tormenta']
    nube = bpy.data.objects.new('nube', None); S.collection.objects.link(nube)
    for dx, dz, r in ((0, 0, 1.1), (1.0, -.2, .8), (-1.0, -.2, .85), (.4, .5, .8)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=(dx, 0, dz)); o = add(bpy.context.object, M['tormenta']); o.parent = nube
    rayo = bpy.data.objects.new('rayo', bpy.data.meshes.new('rayo')); S.collection.objects.link(rayo)
    P = [(0, 0, 0), (.35, 0, -.9), (-.05, 0, -1.0), (.3, 0, -2.2), (-.25, 0, -1.2), (.12, 0, -1.1), (-.2, 0, 0)]
    rayo.data.from_pydata(P, [], [list(range(len(P)))]); rayo.data.materials.append(mat('rayom', hexc('#fff27a'), emit=12)); rayo.parent = nube; rayo.location = (0, -.6, -.6); rayo.scale = (1.3, 1, 1.3)
    for t, x in ((t0 - .6, -14), (t0, -1.5), (t1, 1.0), (t1 + .6, 14)):
        nube.location = (x, -.5, 6.2); nube.keyframe_insert('location', frame=fr(t))
    for k in range(4):   # el rayo titila
        tt = t0 + (t1 - t0) * (.2 + .2 * k)
        for dt, on in ((-.05, 0), (0, 1), (.12, 0)):
            rayo.hide_render = not on; rayo.keyframe_insert('hide_render', frame=fr(tt + dt))
            bg.inputs['Strength'].default_value = 2.2 if on else .9; bg.inputs['Strength'].keyframe_insert('default_value', frame=fr(tt + dt))

for k in range(3):   # nubes blancas que pasan
    nb = bpy.data.objects.new(f'nb{k}', None); S.collection.objects.link(nb)
    for dx, dz, r in ((0, 0, .7), (.7, -.1, .5), (-.7, -.1, .55)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=(dx, 0, dz)); o = add(bpy.context.object, M['nube']); o.parent = nb
    y = 5 + k * 2.5; z = 6.5 + k * .9
    for t, x in ((0, -12 + k * 7), (TOT, -12 + k * 7 + 9)):
        nb.location = (x, y, z); nb.keyframe_insert('location', frame=fr(t))
    for fc in curvas(nb):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ---------------------------------------------------------------- carteles 3D por frase
FONT = bpy.data.fonts.load(plan['font'])
lados = [(-1.9, -2.4), (1.9, -2.6), (-1.6, -3.0), (1.6, -3.2)]
for i, ph in enumerate(plan['frases']):
    x, y = lados[i % len(lados)]
    root = bpy.data.objects.new(f'cartel{i}', None); S.collection.objects.link(root); root.location = (x, y, 0)
    cu = bpy.data.curves.new(f't{i}', 'FONT'); cu.body = ph['key']; cu.font = FONT; cu.extrude = .09; cu.size = .95; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    tx = bpy.data.objects.new(f'tx{i}', cu); S.collection.objects.link(tx); tx.parent = root; tx.location = (0, -.16, 1.95); tx.rotation_euler = (math.pi / 2, 0, 0)
    tx.data.materials.append(M['blanco'])
    w = max(1.6, .6 * len(ph['key']) + .7)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.95)); tab = add(bpy.context.object, M['rojo'] if i % 2 else M['navy']); tab.scale = (w, .14, 1.3); tab.parent = root
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.07, depth=1.4, location=(0, .02, .65)); p = add(bpy.context.object, M['poste']); p.parent = root
    # aparece rebotando, se va hundiéndose
    for t, s in ((ph['t0'] - .01, 0.0), (ph['t0'] + .18, 1.18), (ph['t0'] + .32, 1.0), (ph['t1'] - .12, 1.0), (ph['t1'], 0.0)):
        root.scale = (max(s, .001),) * 3; root.keyframe_insert('scale', frame=fr(t))
    root.rotation_euler = (0, 0, math.atan2(-y, -x) * .25); root.keyframe_insert('rotation_euler', frame=fr(ph['t0']))

# ---------------------------------------------------------------- cámara: un ángulo por frase (corte), orbitando suave
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 30
tgt = bpy.data.objects.new('tgt', None); S.collection.objects.link(tgt); tgt.location = (0, .6, 2.6)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
ts = piv.constraints.new('TRACK_TO'); ts.target = cam; ts.track_axis = 'TRACK_NEGATIVE_Y'; ts.up_axis = 'UP_Z'   # la pantalla mira a cámara
ang = [(-.32, 10.2, 3.6), (.40, 9.4, 2.6), (-.08, 11.6, 5.6), (.22, 8.8, 2.2), (-.45, 10.0, 3.1), (.06, 10.8, 4.4)]
for i, ph in enumerate(plan['frases']):
    a0, r0, z0 = ang[i % len(ang)]; d = ph['t1'] - ph['t0']; drift = .07 if i % 2 else -.07
    for t, a, r in ((ph['t0'], a0, r0), (ph['t1'] - .01, a0 + drift * d, r0 - .25 * d)):
        cam.location = (r * math.sin(a), -r * math.cos(a), z0); cam.keyframe_insert('location', frame=fr(t))
# cierre: plano cenital alto, la isla gira
for t, a, r, z in ((D, 0, 16, 10), (TOT, .5, 15, 11)):
    cam.location = (r * math.sin(a), -r * math.cos(a), z); cam.keyframe_insert('location', frame=fr(t))
for fc in curvas(cam):
    for i, kp in enumerate(fc.keyframe_points): kp.interpolation = 'CONSTANT' if i % 2 else 'LINEAR'

# ---------------------------------------------------------------- render
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = plan.get('samples', 10)
S.cycles.max_bounces = 3; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 1; S.cycles.transmission_bounces = 0
try: S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = RX, RY, 100
S.render.image_settings.file_format = 'PNG'; S.render.filepath = OUT + '/f'
S.render.use_persistent_data = True
if plan.get('preview'):
    for t in plan['preview']:
        S.frame_set(fr(t)); S.render.filepath = f'{OUT}/p_{t:05.2f}.png'; bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
print('frames', S.frame_start, S.frame_end, STEP)
