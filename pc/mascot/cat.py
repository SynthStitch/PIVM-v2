"""PIVM study cat (original mascot): chunky low-poly black cat, tall ears + cheek tufts, white crescent eyes, blue rim light.
Headless:  blender -b -P cat.py -- <out_dir> [mood ...]        (render sprite frames)
Preview:   blender -b -P cat.py -- cat_view.blend [mood ...]  then open the .blend: all moods animated on the timeline
Moods: idle listen write happy sleep dizzy tired stretch bored study lecture shock think research filing upload wave celebrate nightowl snack yawn. Each renders FRAMES frames (transparent PNG, SIZE px) into out_dir/<mood>_<n>.png."""
import bpy, bmesh, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else 'frames')
VIEW = OUT.endswith('.blend')                     # out = x.blend: build an animated preview scene instead of rendering
MOODS = argv[1:] or ['idle', 'listen', 'write', 'happy', 'sleep', 'dizzy', 'tired', 'stretch', 'bored', 'study', 'lecture', 'shock', 'think', 'research', 'filing', 'upload', 'wave', 'celebrate', 'nightowl', 'snack', 'yawn']
SIZE, FRAMES = 192, 4
BLACK, WHITE, BLUE = (0.035, 0.035, 0.09, 1), (1, 1, 1, 1), (0.14, 0.14, 1, 1)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, col, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = col
    b.inputs['Roughness'].default_value = 0.55
    if emit: b.inputs['Emission'].default_value = col; b.inputs['Emission Strength'].default_value = emit
    return m


M_BODY, M_EYE, M_BLUE = mat('body', BLACK), mat('eye', WHITE, 2.0), mat('blue', BLUE, 3.0)


def obj(o, m, parent=None, flat=True):
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = not flat
    if parent: o.parent = parent
    return o


def sphere(name, loc, scale, m, sub=2, parent=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, location=loc); o = bpy.context.object
    o.name, o.scale = name, scale; return obj(o, m, parent)


def cone(name, loc, rot, r, depth, m, parent=None, verts=4):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; return obj(o, m, parent)


# ---- rig: root (bob/hop) > head (tilt). Units: body ~1 tall, head ~1.6 wide (chibi: head as big as the rest)
root = bpy.data.objects.new('root', None); sc.collection.objects.link(root)
head = bpy.data.objects.new('head', None); sc.collection.objects.link(head); head.parent = root; head.location = (0, 0, 1.35)
sphere('skull', (0, 0, 0), (1.15, 0.9, 0.88), M_BODY, 1, head)                       # faceted, slightly wide
for s in (1, -1):
    cone('ear', (0.55 * s, 0, 0.86), (0, -0.32 * s, 0), 0.34, 0.95, M_BODY, head)      # tall ears
    cone('tuft', (1.12 * s, 0, -0.14), (0, -1.75 * s, 0), 0.22, 0.5, M_BODY, head, 3) # cheek tufts
sphere('torso', (0, 0, 0.45), (0.42, 0.36, 0.48), M_BODY, 1, root)
arms, legs = [], []
for s in (1, -1):
    arms.append(sphere('arm', (0.48 * s, 0, 0.55), (0.14, 0.14, 0.3), M_BODY, 1, root))
    legs.append(sphere('leg', (0.2 * s, 0, 0.1), (0.17, 0.2, 0.17), M_BODY, 1, root))
tail = cone('tail', (-0.15, 0.4, 0.35), (1.1, 0, 0.4), 0.09, 0.8, M_BODY, root, 5)


MOVE = {}                                         # prop -> f(frame) = location, for props that travel (pose() applies it)


def add(kind, m, parent, **kw):                   # one prop: mesh primitive + material, tagged so face() can clear it
    getattr(bpy.ops.mesh, 'primitive_%s_add' % kind)(**kw); o = bpy.context.object; obj(o, m, parent)['face'] = 1; return o


def face(mood):
    """Face + props for one mood (parented to head or root), rebuilt per mood."""
    MOVE.clear()
    if not VIEW:
        for o in [o for o in head.children + root.children if o.get('face')]: bpy.data.objects.remove(o)
    y = -0.86
    for s in (1, -1):
        x = 0.38 * s
        if mood in ('sleep', 'stretch', 'yawn'):                                      # closed: thin arcs
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, -0.02)); o = bpy.context.object; o.scale = (0.3, 0.02, 0.04)
        elif mood == 'dizzy':                                                          # spiral eyes: a bevelled poly curve
            cu = bpy.data.curves.new('spiral', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.035
            sp = cu.splines.new('POLY'); n = 40; sp.points.add(n - 1)
            for k in range(n):
                a = k / n * 2.6 * 2 * math.pi * s; r = 0.03 + 0.22 * k / n
                sp.points[k].co = (r * math.cos(a), 0, r * math.sin(a), 1)
            o = bpy.data.objects.new('spiral', cu); sc.collection.objects.link(o); o.location = (x, y, 0)
            cu.materials.append(M_EYE); o.parent = head; o['face'] = 1; continue
        elif mood == 'tired':                                                          # droopy slits, sagging outward
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, -0.08), rotation=(0, 0.25 * s, 0))
            o = bpy.context.object; o.scale = (0.3, 0.02, 0.07)
        elif mood == 'shock':                                                          # wide round eyes, tiny pupils
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.25, depth=0.02, location=(x, y, 0.02), rotation=(math.pi / 2, 0, 0))
            obj(bpy.context.object, M_EYE, head)['face'] = 1
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.06, depth=0.02, location=(x, y - 0.02, 0.02), rotation=(math.pi / 2, 0, 0))
            o = bpy.context.object; obj(o, M_BODY, head)['face'] = 1; continue
        elif mood in ('happy', 'wave', 'celebrate', 'snack'):                         # ^ ^
            bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.18, depth=0.02, location=(x, y, 0.02), rotation=(math.pi / 2, 0, 0))
            o = bpy.context.object; o.scale = (1, 1, 0.6)
        else:                                                                          # deadpan half-lid crescent
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.17, depth=0.02, location=(x, y, -0.04), rotation=(math.pi / 2, 0, 0))
            o = bpy.context.object; o.scale = (1, 0.55, 1)
        obj(o, M_EYE, head)['face'] = 1
    if mood in ('idle', 'listen', 'write', 'bored', 'study', 'lecture', 'think', 'research', 'filing', 'upload', 'nightowl'):   # deadpan lid
        for s_ in (1, -1):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0.38 * s_, y - 0.015, 0.06), rotation=(0, -0.12 * s_, 0))
            o = bpy.context.object; o.scale = (0.4, 0.02, 0.12); obj(o, M_BODY, head)['face'] = 1
    if mood in ('listen', 'lecture'):                                                  # headphones
        bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0.1), rotation=(math.pi / 2, 0, 0), major_radius=1.2, minor_radius=0.05)
        band = bpy.context.object; bm = bmesh.new(); bm.from_mesh(band.data)   # keep the top half only (over the head)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.05], context='VERTS'); bm.to_mesh(band.data); bm.free()
        obj(band, M_BLUE, head)['face'] = 1
        for s in (1, -1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.28, depth=0.18, location=(1.16 * s, 0, -0.05), rotation=(0, math.pi / 2, 0))
            obj(bpy.context.object, M_BODY, head)['face'] = 1
    if mood == 'happy':                                                                # halo
        bpy.ops.mesh.primitive_torus_add(location=(0, 0, 1.0), major_radius=0.55, minor_radius=0.04)
        h = mat('halo', (1, 0.95, 0.6, 1), 4.0); obj(bpy.context.object, h, head)['face'] = 1
    if mood == 'shock':                                                                # "!" over the head
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.8, -0.3, 1.2)); o = bpy.context.object; o.scale = (0.12, 0.05, 0.4)
        obj(o, M_EYE, head)['face'] = 1
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.08, location=(0.8, -0.3, 0.86))
        obj(bpy.context.object, M_EYE, head)['face'] = 1
    if mood == 'tired':                                                                # sweat drop on the temple
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.13, location=(-0.95, -0.45, 0.45))
        o = bpy.context.object; o.scale = (0.8, 0.8, 1.3); obj(o, mat('sweat', (0.6, 0.75, 1, 1), 2.5), head)['face'] = 1
    if mood in ('study', 'lecture', 'nightowl'):                                       # little table + open book in front
        tbl = mat('table', (0.08, 0.08, 0.3, 1))
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.75, 0.48)); o = bpy.context.object; o.scale = (1.5, 0.6, 0.08)
        obj(o, tbl, root)['face'] = 1
        for sx in (1, -1):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0.62 * sx, -0.75, 0.22)); o = bpy.context.object; o.scale = (0.08, 0.08, 0.45)
            obj(o, tbl, root)['face'] = 1
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0.2 * sx, -0.85, 0.58), rotation=(0, 0.22 * sx, 0))   # book pages
            o = bpy.context.object; o.scale = (0.38, 0.28, 0.025); obj(o, M_EYE, root)['face'] = 1
    if mood == 'bored':                                                                # "..." over the head
        for k in range(3):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.09, location=(0.55 + k * 0.3, -0.3, 1.25))
            obj(bpy.context.object, M_EYE, head)['face'] = 1
    if mood == 'write':                                                                # coffee cup in the right arm
        cup = mat('cup', (0.9, 0.9, 0.9, 1), 0.6)
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.15, radius2=0.2, depth=0.38, location=(-0.6, -0.3, 0.5))
        obj(bpy.context.object, cup, root)['face'] = 1
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.22, depth=0.06, location=(-0.6, -0.3, 0.71))   # lid
        obj(bpy.context.object, M_BLUE, root)['face'] = 1

    W, YEL = M_EYE, mat('yellow', (1, 0.85, 0.3, 1), 3.0)
    if mood == 'think':                                                                # thought bubble, dots growing up-right
        for k, r in enumerate((0.06, 0.09, 0.17)):
            add('uv_sphere', W, head, segments=10, ring_count=6, radius=r, location=(0.75 + k * 0.22, -0.4, 1.0 + k * 0.3))
    if mood == 'research':                                                             # magnifying glass held up, sweeping
        ring = add('torus', W, root, major_radius=0.22, minor_radius=0.04, location=(-0.55, -0.85, 0.95), rotation=(math.pi / 2, 0, 0))
        stick = add('cylinder', M_BLUE, root, vertices=6, radius=0.045, depth=0.36, location=(-0.42, -0.85, 0.66), rotation=(0, -0.5, 0))
        for o, (x0, z0) in ((ring, (-0.55, 0.95)), (stick, (-0.42, 0.66))):
            MOVE[o] = lambda f, x0=x0, z0=z0: (x0 + 0.18 * math.sin(f / FRAMES * 2 * math.pi), -0.85, z0)
    if mood == 'filing':                                                               # stack of pages carried at the chest
        for k in range(4):
            add('cube', W, root, size=1, location=(0.02 * (k % 2), -0.6, 0.6 + k * 0.055), rotation=(0, 0, 0.06 * (-1) ** k)).scale = (0.5, 0.34, 0.025)
    if mood == 'upload':                                                               # paper airplane flying off up-right
        o = add('cone', W, root, vertices=3, radius1=0.26, depth=0.03, location=(0.7, -0.6, 1.1), rotation=(math.pi / 2, 0, -0.5))
        o.scale = (0.55, 1, 1); MOVE[o] = lambda f: (0.55 + 0.17 * f, -0.9, 0.95 + 0.14 * f)
    if mood == 'celebrate':                                                            # confetti falling around
        cols = [M_BLUE, W, YEL, mat('pale', (0.67, 0.72, 1, 1), 2.0)]
        for k in range(12):
            x0, z0 = -1.5 + (k * 0.27) % 3.0, 2.6 - (k * 0.53) % 1.6
            o = add('cube', cols[k % 4], root, size=0.09, location=(x0, -0.9, z0), rotation=(k, k * 2, k * 3))
            MOVE[o] = lambda f, x0=x0, z0=z0, k=k: (x0 + 0.08 * math.sin(f + k), -0.9, z0 - 0.35 * f)
    if mood == 'nightowl':                                                             # nightcap + candle on the table
        add('cone', M_BLUE, head, vertices=8, radius1=0.62, depth=1.2, location=(0.35, 0, 1.0), rotation=(0, -0.55, 0))
        add('uv_sphere', W, head, segments=8, ring_count=6, radius=0.13, location=(0.95, 0, 1.4))
        add('cylinder', W, root, vertices=8, radius=0.08, depth=0.32, location=(0.85, -0.75, 0.68))
        fl = add('uv_sphere', YEL, root, segments=8, ring_count=6, radius=0.08, location=(0.85, -0.75, 0.92))
        fl.scale = (0.8, 0.8, 1.4); MOVE[fl] = lambda f: (0.85 + 0.015 * (-1) ** f, -0.75, 0.92 + 0.01 * (f % 2))
    if mood == 'snack':                                                                # onigiri at the mouth (white + dark band)
        o = add('cone', W, root, vertices=3, radius1=0.26, depth=0.16, location=(0.1, -1.0, 1.0), rotation=(math.pi / 2, 0, 0))
        add('cube', mat('nori', (0.02, 0.06, 0.04, 1)), root, size=1, location=(0.1, -1.1, 0.9)).scale = (0.2, 0.02, 0.13)
    if mood == 'yawn':                                                                 # wide-open mouth
        add('cylinder', M_BLUE, head, vertices=12, radius=0.13, depth=0.02, location=(0, -0.87, -0.33), rotation=(math.pi / 2, 0, 0)).scale = (1, 1.4, 1)


# ---- camera + lights: soft key from the front, strong blue rim from behind-left
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 4.0; cam.location = (1.2, -6, 1.6)
cam.rotation_euler = (Vector((0, 0, 1.05)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
for name, loc, energy, col in (('key', (2, -4, 4), 300, (1, 1, 1)), ('rim', (-3, 3, 2.5), 900, (0.15, 0.15, 1)), ('rim2', (3, 2.5, 1), 500, (0.2, 0.2, 1))):
    L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'POINT')); L.data.energy = energy; L.data.color = col
    L.location = loc; sc.collection.objects.link(L)
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.15
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.device = 'CPU'; sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = SIZE; sc.render.filter_size = 0.8
sc.view_settings.view_transform = 'Standard'

TABLE = ('study', 'lecture', 'nightowl')


def pose(mood, f):
    t = f / FRAMES * 2 * math.pi; sn = math.sin(t)
    hop = {'shock': 0.3 * (1 - f / FRAMES), 'happy': 0.18 * abs(sn), 'celebrate': 0.22 * abs(sn), 'wave': 0.06 * sn}
    root.location.z = hop.get(mood, 0.04 * sn) - (0.08 if mood in ('sleep', 'tired') else 0)
    root.scale = (1, 1, 1.08 + 0.04 * sn) if mood in ('stretch', 'yawn') else (1, 1, 1)
    hx = {'sleep': 0.25, 'tired': 0.18 + 0.05 * sn, 'yawn': -0.2 - 0.05 * sn, 'think': 0.05, 'snack': 0.06 * abs(math.sin(2 * t))}
    hy = {'listen': 0.12 * sn, 'dizzy': 0.12 * sn, 'bored': 0.38 + 0.04 * sn, 'research': 0.2 * sn, 'think': 0.18}
    head.rotation_euler = (0.3 + 0.04 * sn if mood in TABLE else hx.get(mood, 0), hy.get(mood, 0.03 * sn), 0)
    for k, a in enumerate(arms):
        sd = 1 if k == 0 else -1                       # k 0 = +x = screen right
        loc, rot, length = (0.48 * sd, 0, 0.55), 0.0, 0.3
        if mood == 'stretch': loc, rot, length = (1.3 * sd, -0.2, 1.95), 0.4 * sd + 0.1 * sn, 0.46
        elif mood == 'celebrate': loc, rot, length = (1.25 * sd, -0.2, 2.0), 0.5 * sd + 0.25 * math.sin(t + k * math.pi), 0.46
        elif mood in TABLE: loc = (0.4 * sd, -0.55, 0.62 + 0.03 * math.sin(t + k))
        elif mood == 'filing': loc, rot = (0.5 * sd, -0.45, 0.66), -0.3 * sd
        elif mood == 'tired': loc = (0.48 * sd, 0, 0.42)
        elif mood == 'snack': loc, rot = (0.25 * sd, -0.8, 0.92), -0.4 * sd
        elif mood == 'yawn': loc, rot = (0.7 * sd, -0.1, 0.95), 0.5 * sd
        elif mood == 'think' and k == 0: loc, rot = (0.35, -0.8, 0.95), -0.6
        elif mood == 'research' and k == 1: loc, rot = (-0.5 + 0.15 * sn, -0.65, 0.72), 0.5
        elif mood == 'upload' and k == 0: loc, rot = (0.85, -0.1, 1.2), 0.9 - 0.3 * f
        elif mood == 'wave' and k == 0: loc, rot = (1.4, -0.3, 1.55), 0.5 + 0.45 * sn
        elif mood in ('listen', 'happy'): rot = 0.5 * math.sin(t + k * math.pi)
        elif mood == 'write' and k == 1: rot = 0.6
        elif mood == 'shock': rot = 1.0 * sd
        a.location, a.rotation_euler.y, a.scale = loc, rot, (0.14, 0.14, length)
    tail.rotation_euler.z = 0.4 + 0.3 * sn
    for o, fn in MOVE.items(): o.location = fn(f)


if VIEW:      # every mood back to back on the timeline (named markers), looped twice, props shown only in their mood; save .blend
    STEP, n = 6, 1
    for mood in MOODS:
        old = {o.name for o in bpy.data.objects}; face(mood); new = [o for o in bpy.data.objects if o.name not in old]
        start = n
        for _ in range(2):
            for f in range(FRAMES):
                pose(mood, f)
                for o, paths in ((root, ('location', 'scale')), (head, ('rotation_euler',)), (tail, ('rotation_euler',))):
                    for dp in paths: o.keyframe_insert(dp, frame=n)
                for a in arms:
                    for dp in ('location', 'rotation_euler', 'scale'): a.keyframe_insert(dp, frame=n)
                for o in MOVE: o.keyframe_insert('location', frame=n)
                n += STEP
        for o in new:
            for fr, hid in ((start - 1, True), (start, False), (n, True)):
                o.hide_viewport = o.hide_render = hid
                o.keyframe_insert('hide_viewport', frame=fr); o.keyframe_insert('hide_render', frame=fr)
        sc.timeline_markers.new(mood, frame=start)
    sc.frame_start, sc.frame_end, sc.render.fps = 1, n - 1, 24
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 720
    bpy.ops.wm.save_as_mainfile(filepath=OUT); print('saved', OUT)
else:
    os.makedirs(OUT, exist_ok=True)
    for mood in MOODS:
        face(mood)
        for f in range(FRAMES):
            pose(mood, f)
            sc.render.filepath = os.path.join(OUT, '%s_%d.png' % (mood, f))
            bpy.ops.render.render(write_still=True)
    print('rendered', MOODS, 'to', OUT)
