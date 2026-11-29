"""Build a project's house in Blender with real materials and light, dress one room, and render it.

Run:  Blender -b -P blender/build_room.py -- projects/<name> living [--render out.png] [--samples 128] [--save scene.blend]
Units: project.json is in feet (x east, z south). Blender is metres, z up: (x, z_south, y_up) ft -> (x, -z, y) * 0.3048.
Assets: blender/tex (Poly Haven CC0 textures + HDRI) and blender/models (Poly Haven CC0 glTF).
"""
import bpy, bmesh, json, math, sys, pathlib
from mathutils import Matrix, Quaternion, Vector

argv = sys.argv[sys.argv.index('--') + 1:]
PROJ = pathlib.Path(argv[0]).resolve(); ROOM = argv[1]
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
HERE = pathlib.Path(__file__).resolve().parent; TEX = HERE / 'tex'; MOD = HERE / 'models'
P = json.loads((PROJ / 'project.json').read_text())
FT = 0.3048; H = 9.0; T = 0.5
def W(x, z, y=0.0): return Vector((x * FT, -z * FT, y * FT))

# ---------- scene ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU not set:', e)
sc.cycles.samples = int(opt('--samples', 128)); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 5; sc.cycles.glossy_bounces = 4; sc.cycles.transparent_max_bounces = 8
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = float(opt('--exposure', 1.5))

# ---------- materials ----------
def img(name):
    p = TEX / name
    return bpy.data.images.load(str(p), check_existing=True) if p.exists() else None

def pbr(name, base, tile_m=1.0, tint=(1, 1, 1, 1), rough_mul=1.0, spec=0.5, coat=0.0, normal=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; bsdf = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile_m,) * 3
    l.new(tc.outputs['Object'], mp.inputs['Vector'])
    def tex(suffix, non_color=False):
        im = img(f'{base}_{suffix}_2k.jpg')
        if not im: return None
        if non_color: im.colorspace_settings.name = 'Non-Color'
        t = n.new('ShaderNodeTexImage'); t.image = im; t.projection = 'BOX'; t.projection_blend = 0.2
        l.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    d = tex('diff')
    if d:
        mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
        l.new(d.outputs['Color'], mix.inputs[6]); mix.inputs[7].default_value = tint; l.new(mix.outputs[2], bsdf.inputs['Base Color'])
    r = tex('rough', True)
    if r:
        mm = n.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul
        l.new(r.outputs['Color'], mm.inputs[0]); l.new(mm.outputs[0], bsdf.inputs['Roughness'])
    nm = tex('nor_gl', True)
    if nm:
        nn = n.new('ShaderNodeNormalMap'); nn.inputs['Strength'].default_value = normal
        l.new(nm.outputs['Color'], nn.inputs['Color']); l.new(nn.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Specular IOR Level'].default_value = spec
    if coat: bsdf.inputs['Coat Weight'].default_value = coat; bsdf.inputs['Coat Roughness'].default_value = 0.05
    return m

def flat(name, rgb, rough=0.6, metal=0.0, emit=None, emit_s=0.0, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_s
    if trans: b.inputs['Transmission Weight'].default_value = trans
    return m

MARBLE = pbr('marble', 'marble_01', tile_m=1.8, tint=(1.0, 0.96, 0.9, 1), rough_mul=0.3, coat=0.3)
PLASTER = pbr('lime_plaster', 'clay_plaster', tile_m=2.5, normal=0.25)
_pn = PLASTER.node_tree.nodes; _b = _pn['Principled BSDF']                       # keep the trowel relief, set a warm white limewash colour
for _l in list(_b.inputs['Base Color'].links): PLASTER.node_tree.links.remove(_l)
_b.inputs['Base Color'].default_value = (0.86, 0.82, 0.75, 1)
TEAK = pbr('teak', 'oak_veneer_01', tile_m=1.2, tint=(0.78, 0.5, 0.3, 1), rough_mul=0.8)
TEAK2 = pbr('teak_dark', 'oak_veneer_02', tile_m=1.0, tint=(0.42, 0.25, 0.15, 1))
CEIL = flat('ceiling', (0.92, 0.89, 0.83), 0.9)
GLASS = flat('glass', (0.95, 0.97, 0.98), 0.02, trans=1.0)
FRAME = flat('frame_dark', (0.09, 0.06, 0.045), 0.5)
BRASS = flat('brass', (0.78, 0.56, 0.25), 0.28, metal=1.0)
GRASS = flat('lawn', (0.16, 0.24, 0.08), 0.95)
PAPER = flat('paper_lantern', (0.98, 0.94, 0.86), 0.7, emit=(1.0, 0.78, 0.5), emit_s=6.0, trans=0.3)
RUG = flat('rug', (0.42, 0.16, 0.1), 0.95)
FABRIC = flat('boucle', (0.86, 0.82, 0.74), 1.0)
LINEN = flat('linen', (0.93, 0.9, 0.83), 0.9, trans=0.35)
def imgmat(name, path, rough=0.9, axes='XY', flip_u=False):
    """Image mapped over the object's box on two axes (XY: lying flat, YZ: on an east/west wall)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(path)); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); com = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    u = sep.outputs[axes[0]]
    if flip_u:
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; nt.links.new(u, inv.inputs[1]); u = inv.outputs[0]
    nt.links.new(u, com.inputs[0]); nt.links.new(sep.outputs[axes[1]], com.inputs[1]); nt.links.new(com.outputs[0], t.inputs['Vector'])
    b.inputs['Roughness'].default_value = rough; return m
AI = TEX / 'ai'
if (AI / 'rug.png').exists(): RUG = imgmat('rug_img', AI / 'rug.png', 1.0)

def box(name, mn, mx, mat, parent=None):
    """Axis-aligned box from feet coordinates mn=(x,y_up,z_south) to mx."""
    (x0, y0, z0), (x1, y1, z1) = mn, mx
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ob.scale = (abs(x1 - x0) * FT, abs(z1 - z0) * FT, abs(y1 - y0) * FT)
    ob.location = W((x0 + x1) / 2, (z0 + z1) / 2, (y0 + y1) / 2)
    ob.data.materials.append(mat); return ob

# ---------- walls with openings ----------
SILL = {'window': 3.0, 'glass': 0.0, 'door': 0.0, 'front': 0.0, 'garage': 0.0}
HEAD = {'window': 7.5, 'glass': 8.0, 'door': 7.0, 'front': 7.5, 'garage': 8.0}
for i, w in enumerate(P['walls']):
    ax, az, bx, bz = w['a']; L = math.hypot(bx - ax, bz - az); ux, uz = (bx - ax) / L, (bz - az) / L
    along_x = abs(ux) > 0.5
    def seg(s0, s1, y0, y1, mat=PLASTER, name='wall'):
        if s1 - s0 < 0.01 or y1 - y0 < 0.01: return
        p0 = (ax + ux * s0, az + uz * s0); p1 = (ax + ux * s1, az + uz * s1)
        if along_x: box(f'{name}{i}', (min(p0[0], p1[0]), y0, p0[1] - T / 2), (max(p0[0], p1[0]), y1, p0[1] + T / 2), mat)
        else: box(f'{name}{i}', (p0[0] - T / 2, y0, min(p0[1], p1[1])), (p0[0] + T / 2, y1, max(p0[1], p1[1])), mat)
    ops = sorted(w.get('ops', []), key=lambda o: o['s']); cur = -T / 2
    for o in ops:
        seg(cur, o['s'], 0, H); t = o['t']; y0, y1 = SILL.get(t, 0), HEAD.get(t, 7)
        if o.get('slide') and t == 'door': y1 = 8.0
        seg(o['s'], o['e'], y1, H)                       # lintel
        seg(o['s'], o['e'], 0, y0)                       # sill wall
        if t in ('window', 'glass'):
            seg(o['s'], o['e'], y0, y1, GLASS, 'glass')
            for s_ in (o['s'], o['e']): seg(s_ - .12, s_ + .12, y0, y1, FRAME, 'frame')
            seg(o['s'], o['e'], y0 - .1, y0, FRAME, 'frame'); seg(o['s'], o['e'], y1, y1 + .12, FRAME, 'frame')
        cur = o['e']
    seg(cur, L + T / 2, 0, H)

# ---------- floor, ceiling, ground ----------
xs = [v for w in P['walls'] for v in (w['a'][0], w['a'][2])]; zs = [v for w in P['walls'] for v in (w['a'][1], w['a'][3])]
BX0, BZ0, BX1, BZ1 = min(xs), min(zs), max(xs), max(zs)
for r in P['rooms']:
    x0, z0, x1, z1 = r['r']
    if r.get('outdoor'): box('deck_' + r['name'], (x0, -0.2, z0), (x1, 0, z1), MARBLE); continue
    box('floor_' + r['name'], (x0, -0.2, z0), (x1, 0, z1), TEAK if r.get('floor') == 'wood' else MARBLE)
    if r.get('ceil') == 'slat':
        box('ceilbase_' + r['name'], (x0, H, z0), (x1, H + .1, z1), FRAME)
        z = z0 + .2
        while z < z1 - .2:
            box('slat', (x0, H - .2, z), (x1, H, z + .28), TEAK); z += .45
    else:
        box('ceil_' + r['name'], (x0, H, z0), (x1, H + .1, z1), CEIL)
for _o in bpy.data.objects:
    if _o.name.startswith('glass'): _o.visible_shadow = False
bpy.ops.mesh.primitive_plane_add(size=200, location=(30 * FT, -22 * FT, -0.21 * FT)); bpy.context.object.data.materials.append(GRASS)
box('roof', (BX0 - 3, H + .1, BZ0 - 3), (BX1 + 3, H + 1.2, BZ1 + 3), FRAME)

# ---------- sky + sun (late afternoon from the west) ----------
wd = bpy.data.worlds.new('sky'); sc.world = wd; wd.use_nodes = True
en = wd.node_tree.nodes.new('ShaderNodeTexEnvironment')
en.image = bpy.data.images.load(str(TEX / 'kloofendal_48d_partly_cloudy_puresky_2k.hdr'))
bg = wd.node_tree.nodes['Background']; bg.inputs['Strength'].default_value = 0.7
wd.node_tree.links.new(en.outputs['Color'], bg.inputs['Color'])
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 8.0; sun.angle = math.radians(1.0); sun.color = (1.0, 0.74, 0.48)   # golden hour
so = bpy.data.objects.new('sun', sun); bpy.context.collection.objects.link(so)
so.rotation_euler = Vector((0.82, 0.48, -0.3)).normalized().to_track_quat('-Z', 'Y').to_euler()   # low sun from the south-west, through the south windows

# ---------- warm ceiling light in every room (doorways glow, rooms never go black) ----------
for r in P['rooms']:
    if r.get('outdoor'): continue
    x0, z0, x1, z1 = r['r']; wm, dm = (x1 - x0) * FT, (z1 - z0) * FT
    al = bpy.data.lights.new('room', 'AREA'); al.shape = 'RECTANGLE'; al.size = wm * .6; al.size_y = dm * .6
    al.energy = wm * dm * (1.5 if r['name'].lower().replace(' ', '_') == ROOM else (3 if ROOM == 'all' else 10)); al.color = (1, .8, .58)
    ao = bpy.data.objects.new('room_light', al); bpy.context.collection.objects.link(ao); ao.location = W((x0 + x1) / 2, (z0 + z1) / 2, H - .4)

# ---------- furniture (living room layout) ----------
def model(name, x, z, rot_deg=0, scale=1.0, y=0.0):
    f = next((MOD / name).glob('*.gltf'), None)
    if not f: print('missing model', name); return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(f))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name + '_root', None); bpy.context.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.location = W(x, z, y); root.rotation_euler = (0, 0, math.radians(rot_deg)); root.scale = (scale,) * 3
    return root

def bevelled(o, w=0.05):
    m = o.modifiers.new('bevel', 'BEVEL'); m.width = w; m.segments = 5; m.limit_method = 'NONE'
    for f in o.data.polygons: f.use_smooth = True
    return o

def rbox(name, cx, cz, y0, y1, along, across, ang, mat, bev=.1):
    """Box centred at (cx, cz) in plan, 'across' wide on its local x and 'along' long on local z, turned by ang (rad, plan)."""
    o = box(name, (cx - across / 2, y0, cz - along / 2), (cx + across / 2, y1, cz + along / 2), mat)
    o.rotation_euler = (0, 0, -ang); return bevelled(o, bev)

def curved_sofa(cx, cz, R=6.0, span=72, n=20):
    """A curved boucle sofa: soft segments along an arc that wraps the coffee table (open to the west)."""
    ox = cx - R
    for i in range(n):
        th = math.radians(-span / 2 + span * i / (n - 1)); seg = R * math.radians(span) / (n - 1) * 1.9
        c, s_ = math.cos(th), math.sin(th)
        rbox('sofa_seat', ox + c * (R + .15), cz + s_ * (R + .15), .3, 1.45, seg, 3.0, th, FABRIC, .14)
        rbox('sofa_back', ox + c * (R + 1.25), cz + s_ * (R + 1.25), 1.2, 2.75, seg, .95, th, FABRIC, .2)
    for th_d, col in ((-20, (0.55, 0.2, 0.12)), (4, (0.78, 0.6, 0.4)), (24, (0.2, 0.24, 0.4))):
        th = math.radians(th_d); c, s_ = math.cos(th), math.sin(th)
        rbox('pillow', ox + c * (R + .65), cz + s_ * (R + .65), 1.45, 2.75, 1.6, .45, th, flat('pillow', col, 1.0), .14)
    th = math.radians(-30); c, s_ = math.cos(th), math.sin(th)                 # a block-print throw over one end
    rbox('throw', ox + c * (R + .3), cz + s_ * (R + .3), 1.45, 1.6, 1.4, 3.1, th, flat('throw', (0.42, 0.14, 0.09), 1.0), .05)
    rbox('throw_fall', ox + c * (R - 1.25), cz + s_ * (R - 1.25), .45, 1.5, 1.4, .12, th, flat('throw', (0.42, 0.14, 0.09), 1.0), .04)

def drum_table(cx, cz, r=1.9):
    bpy.ops.mesh.primitive_cylinder_add(radius=r * FT, depth=1.25 * FT, vertices=64, location=W(cx, cz, .625))
    o = bpy.context.object; o.data.materials.append(TEAK2); bevelled(o, .02)
    for dx, dz, item in ((-.5, -.4, 'brass_vase_02'), (.6, .5, 'ceramic_vase_03')): model(item, cx + dx, cz + dz, y=1.25, scale=.8)
    box('book', (cx - .2, 1.25, cz + .1), (cx + .9, 1.42, cz + .9), flat('book', (0.2, 0.3, 0.28), .8))
    box('book2', (cx - .1, 1.42, cz + .2), (cx + .8, 1.55, cz + .85), flat('book', (0.85, 0.8, 0.7), .8))

def niche_shelves(xw, z0, z1, side=-1):
    """Built-in teak shelves set into a wall at x=xw (side -1: shelves stick out to -x), styled and lit."""
    d = 1.3; x0, x1 = (xw - d, xw) if side < 0 else (xw, xw + d)
    box('niche_back', (min(x0, x1), 0, z0), (max(x0, x1), 8, z1), TEAK2)
    xs = (x0 + .05, x1 - .3) if side < 0 else (x0 + .3, x1 - .05)
    for k, y in enumerate((1.6, 3.2, 4.8, 6.4)):
        box('shelf', (xs[0], y, z0 + .1), (xs[1], y + .12, z1 - .1), TEAK)
        st = bpy.data.lights.new('shelf', 'AREA'); st.energy = 6; st.size = (z1 - z0) * FT * .9; st.color = (1, .78, .5)
        so_ = bpy.data.objects.new('shelf', st); bpy.context.collection.objects.link(so_); so_.location = W((xs[0] + xs[1]) / 2, (z0 + z1) / 2, y + 1.45)
        cx = (xs[0] + xs[1]) / 2
        if k % 2 == 0: model('ceramic_vase_03', cx, z0 + .9, y=y + .12, scale=.9); box('books', (cx - .35, y + .12, z1 - 1.6), (cx + .35, y + .95, z1 - .6), flat('books', (0.55, 0.42, 0.3), .8))
        else: model('brass_vase_02', cx, z1 - .9, y=y + .12, scale=.9); box('books', (cx - .35, y + .12, z0 + .5), (cx + .35, y + .8, z0 + 1.3), flat('books', (0.25, 0.3, 0.42), .8))

def sofa(cx, cz):
    """Curved boucle sofa from soft boxes: back on the east, seat facing west."""
    bevelled(box('sofa_base', (cx - 1.4, 0.35, cz - 4.2), (cx + 1.6, 1.35, cz + 4.2), FABRIC), .09)
    bevelled(box('sofa_back', (cx + .75, 1.2, cz - 4.0), (cx + 1.6, 2.7, cz + 4.0), FABRIC), .14)
    for dz in (-4.0, 4.0):
        bevelled(box('sofa_arm', (cx - 1.2, 1.2, cz + dz - .45), (cx + 1.5, 2.25, cz + dz + .45), FABRIC), .16)
    for dz in (-2.0, 2.0):
        bevelled(box('sofa_cushion', (cx - 1.25, 1.35, cz + dz - 1.9), (cx + .8, 1.75, cz + dz + 1.9), FABRIC), .1)
    for dz, col in ((-2.6, (0.55, 0.2, 0.12)), (2.6, (0.2, 0.24, 0.4))):
        bevelled(box('pillow', (cx + .45, 1.7, cz + dz - .8), (cx + .8, 2.9, cz + dz + .8), flat('pillow', col, 1.0)), .12)

def curtains(xa, xb, zw=43.7):
    """Linen curtain panels either side of a south window, softly pleated."""
    for x in (xa - 1.2, xb + .2):
        bpy.ops.mesh.primitive_plane_add(size=1, location=W(x + .5, zw, 4.35))
        o = bpy.context.object; o.rotation_euler = (math.radians(90), 0, 0); o.scale = (1.1 * FT, 8.6 * FT, 1)
        bpy.ops.object.transform_apply(rotation=True, scale=True)
        sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 0; sub.render_levels = 0
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=24); bpy.ops.object.mode_set(mode='OBJECT')
        for v in o.data.vertices: v.co.y += math.sin(v.co.x * 40) * .03
        o.data.materials.append(LINEN); bpy.ops.object.shade_smooth()

def lantern(x, z, y=7.0, r=1.1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r * FT, location=W(x, z, y), segments=48, ring_count=24)
    o = bpy.context.object; o.data.materials.append(PAPER); bpy.ops.object.shade_smooth()
    pl = bpy.data.lights.new('lantern', 'POINT'); pl.energy = 120; pl.color = (1, .75, .5); pl.shadow_soft_size = r * FT * .8
    lo = bpy.data.objects.new('lantern_light', pl); bpy.context.collection.objects.link(lo); lo.location = W(x, z, y)
    box('cord', (x - .02, y + r, z - .02), (x + .02, H - .2, z + .02), FRAME)

def import_furniture(glb):
    """Furniture from the tour engine's auto-furnisher (house.glb, feet, y-up). Keeps loose pieces inside the house, drops
    walls, floors, ceilings, glass and the garden, and swaps simple materials for the PBR ones."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(glb)); new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('engine_root', None); bpy.context.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.scale = (FT, FT, FT); bpy.context.view_layer.update()
    DROP = {'wall', 'coping', 'roof', 'glass', 'ao', 'downlight', 'hedge', 'trunk', 'leaf2', 'garage', 'front'}
    SWAP = {'marble': MARBLE, 'oak': TEAK, 'walnut': TEAK2, 'linen': FABRIC, 'sofa': FABRIC, 'brass': BRASS}
    kept = 0
    for o in new:
        if o.type != 'MESH': continue
        names = {(sl.material.name.split('.')[0] if sl.material else '') for sl in o.material_slots}
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        xs = [v.x / FT for v in bb]; zs = [-v.y / FT for v in bb]; ys = [v.z / FT for v in bb]
        w, d, h = max(xs) - min(xs), max(zs) - min(zs), max(ys) - min(ys); cx, cz = sum(xs) / 8, sum(zs) / 8
        slab = (w > 5 or d > 5) and h < .7 and (max(ys) < .7 or min(ys) > H - 1)      # floors and ceilings
        wall = h > H - 1.2 and min(w, d) < .8                                        # walls and full-height panels
        outside = not (BX0 - .5 < cx < BX1 + .5 and BZ0 - .5 < cz < BZ1 + .5)
        if names & DROP or slab or wall or outside: bpy.data.objects.remove(o, do_unlink=True); continue
        for sl in o.material_slots:
            k = sl.material.name.split('.')[0] if sl.material else ''
            if k in SWAP: sl.material = SWAP[k]
        kept += 1
    print('engine furniture kept', kept)

HAND = ROOM == 'living' and '--generic' not in argv
exec((HERE / 'furnish_lib.py').read_text(), globals())
if not HAND and (PROJ / 'blender' / 'layout.json').exists(): furnish_from_layout(PROJ / 'blender' / 'layout.json')   # full-quality sets
elif not HAND and (PROJ / 'blender' / 'house.glb').exists(): import_furniture(PROJ / 'blender' / 'house.glb')    # fallback: the tour's own meshes
if HAND:
    box('rug', (21.5, 0.0, 25.0), (33.5, 0.04, 35.0), RUG)
    curved_sofa(32.0, 30.0)                                      # curved boucle sofa wrapping the table, open to the media wall
    curtains(19.0, 23.0); curtains(35.5, 39.5)
    if (AI / 'art.png').exists():                               # hero artwork on the east wall, picture-lit
        a = box('art', (40.12, 3.2, 31.0), (40.25, 8.0, 34.6), imgmat('art_img', AI / 'art.png', 0.7, axes='YZ', flip_u=True))
        box('artframe', (40.2, 3.05, 30.85), (40.27, 8.15, 34.75), FRAME)
        pl_ = bpy.data.lights.new('picture', 'SPOT'); pl_.energy = 40; pl_.spot_size = math.radians(60); pl_.color = (1, .8, .55)
        po = bpy.data.objects.new('picture', pl_); bpy.context.collection.objects.link(po); po.location = W(38.6, 32.8, 8.6)
        po.rotation_euler = Vector((1, 0, -.9)).normalized().to_track_quat('-Z', 'Y').to_euler()
    drum_table(27.6, 30.0)
    model('mid_century_lounge_chair', 24.5, 26.0, rot_deg=-35)
    model('mid_century_lounge_chair', 24.8, 34.2, rot_deg=-145)        # pair of matching lounge chairs (no period pieces)
    model('modern_wooden_cabinet', 19.4, 36.0, rot_deg=-90)       # media console on the west wall
    box('tv', (18.8, 4.0, 33.6), (18.95, 6.9, 38.4), FRAME)
    niche_shelves(40.25, 36.0, 41.5, side=-1)
    model('brass_vase_02', 19.4, 34.0, y=2.4, scale=1.3)
    model('ceramic_vase_03', 19.4, 37.8, y=2.4)
    model('potted_plant_04', 38.8, 42.6, scale=1.7)
    model('potted_plant_02', 20.2, 42.2, scale=1.6)
    model('potted_plant_04', 20.0, 17.0, scale=1.6)
    lantern(27.8, 30.0)
    for (x, z) in [(23, 20), (29, 20), (35, 20), (23, 40), (35, 40)]:   # warm downlights
        sp = bpy.data.lights.new('down', 'SPOT'); sp.energy = 60; sp.spot_size = math.radians(70); sp.spot_blend = .8; sp.color = (1, .8, .6)
        so_ = bpy.data.objects.new('down', sp); bpy.context.collection.objects.link(so_); so_.location = W(x, z, H - .3)

# ---------- camera from the approved photo's viewpoint ----------
vf = PROJ / 'multiview' / f'{ROOM}_views.json'
ROOM_NAMES = [r['name'].lower().replace(' ', '_') for r in P['rooms']]
if ROOM not in ROOM_NAMES: v = None                     # whole house: no camera needed
elif vf.exists(): v = json.loads(vf.read_text())[int(opt('--view', 0))]
else:                                                   # no photo camera: stand in a corner of the room, look at its centre
    rm_ = next(r for r in P['rooms'] if r['name'].lower().replace(' ', '_') == ROOM); rr = rm_['r']; ins = min(2.2, (rr[2] - rr[0]) / 4, (rr[3] - rr[1]) / 4)
    cx, cz = (rr[0] + rr[2]) / 2, (rr[1] + rr[3]) / 2; hx, hz = cx, cz
    lf = PROJ / 'blender' / 'layout.json'                     # look at the room's main set, from the corner farthest from it
    if lf.exists():
        HERO_KINDS = ['bed', 'living', 'kitchen', 'vanity', 'dining', 'mandir', 'console', 'jhoola', 'desk', 'laundry']
        sets = [e for e in json.loads(lf.read_text()) if e.get('room') == rm_['name'] and e['kind'] in HERO_KINDS]
        if sets:
            e = min(sets, key=lambda e: HERO_KINDS.index(e['kind'])); d_ = 2.5 if e['kind'] != 'dining' else 0
            hx, hz = e['x'] + math.sin(e['rot']) * d_, e['z'] + math.cos(e['rot']) * d_
    corners_ = [(rr[0] + ins, rr[1] + ins), (rr[2] - ins, rr[1] + ins), (rr[0] + ins, rr[3] - ins), (rr[2] - ins, rr[3] - ins)]
    px, pz = max(corners_, key=lambda c: (c[0] - hx) ** 2 + (c[1] - hz) ** 2); yaw = math.atan2(-(hx - px), -(hz - pz))
    q = Quaternion((0, 1, 0), yaw) @ Quaternion((1, 0, 0), -.12)
    v = {'x': px, 'z': pz, 'yaw': yaw, 'pitch': -.12, 'cam': {'pos': [px, 5.3, pz], 'quat': [q.x, q.y, q.z, q.w], 'fov': 68}}
if v is None:
    if opt('--save'): bpy.ops.wm.save_as_mainfile(filepath=str(pathlib.Path(opt('--save')).resolve()))
    sys.exit(0)
qx, qy, qz, qw = v['cam']['quat']; Rt = Quaternion((qw, qx, qy, qz)).to_matrix()
C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
cam = bpy.data.cameras.new('cam'); cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(v['cam']['fov'])
co = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co); sc.camera = co
co.matrix_world = Matrix.Translation(W(v['cam']['pos'][0], v['cam']['pos'][2], v['cam']['pos'][1])) @ (C @ Rt).to_4x4()
sc.render.resolution_x, sc.render.resolution_y = 1536, 1024; sc.render.resolution_percentage = int(opt('--pct', 100))

if opt('--save'): bpy.ops.wm.save_as_mainfile(filepath=str(pathlib.Path(opt('--save')).resolve()))
if opt('--render'):
    sc.render.filepath = str(pathlib.Path(opt('--render')).resolve()); bpy.ops.render.render(write_still=True)
    print('rendered', sc.render.filepath)
