"""Whole-house lightmap bake: ONE pass for the entire house, light only, sharp textures kept as textures.

Run after: Blender -b -P blender/build_room.py -- projects/<name> all --save house.blend
  Blender -b house.blend -P blender/lightmap_house.py -- projects/<name> [--size 4096] [--samples 48] [--k 0.5]
Writes site/worlds/house.glb (PBR materials on UV0, lightmap UVs on UV1) + site/worlds/house_lightmap.png + house.json.
three.js shows albedo x lightmap (baked direct + bounce light) and adds live reflections from an environment map.
"""
import bpy, bmesh, json, math, sys, time, pathlib
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
PROJ = pathlib.Path(argv[0]).resolve(); opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
SIZE = int(opt('--size', 4096)); K = float(opt('--k', 0.5)); FT = 0.3048
OUT = PROJ / 'site' / 'worlds'; OUT.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene; sc.cycles.samples = int(opt('--samples', 48)); T0 = time.time()
c_ = sc.cycles; c_.max_bounces = 6; c_.diffuse_bounces = 4; c_.glossy_bounces = 0; c_.transmission_bounces = 6; c_.sample_clamp_indirect = 10; c_.caustics_reflective = c_.caustics_refractive = False
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU not set:', e)

def is_glass(o): return any(s.material and s.material.name.startswith('glass') for s in o.material_slots)
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(('Plane', 'roof'))]

# 1) every mesh standalone, transforms applied (world coordinates in the mesh)
bpy.ops.object.select_all(action='DESELECT')
for o in meshes:
    if o.parent: mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.make_single_user(object=True, obdata=True)
bpy.ops.object.convert(target='MESH')                      # applies bevel/subsurf modifiers
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# 2) materials that used Object/Generated coordinates -> UV0, so glTF keeps the sharp tiling textures
def tile_of(m):
    for n in m.node_tree.nodes:
        if n.type == 'MAPPING': return 1.0 / max(n.inputs['Scale'].default_value[0], 1e-6), n
    return None, None
converted = {}
def to_uv(m):
    if m.name in converted: return converted[m.name]
    nt = m.node_tree; tile, mp = tile_of(m); uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    for n in list(nt.nodes):
        if n.type == 'TEX_COORD':
            for l in list(n.outputs['Object'].links) + list(n.outputs['Generated'].links): nt.links.new(uvn.outputs['UV'], l.to_socket)
        if n.type == 'TEX_IMAGE': n.projection = 'FLAT'
    if mp: mp.inputs['Scale'].default_value = (1, 1, 1)
    for n in list(nt.nodes):                               # Separate/Combine XYZ remaps (imgmat) are not needed with UVs
        if n.type in ('SEPXYZ', 'SEPARATE_XYZ'):
            for t in [l.to_node for l in n.outputs[0].links] + [l.to_node for l in n.outputs[1].links]:
                if t and t.type in ('COMBXYZ', 'COMBINE_XYZ'):
                    for l in list(t.outputs[0].links): nt.links.new(uvn.outputs['UV'], l.to_socket)
    converted[m.name] = tile or 0.0; return converted[m.name]

def box_uv(o, size, fit=False):
    """Exact box mapping in world space (transforms are applied): each face uses the two axes across its main normal,
    divided by the texture's real-world size, the same as the Object-coordinate box projection used for the renders."""
    bm = bmesh.new(); bm.from_mesh(o.data); uv = bm.loops.layers.uv.get('UVMap') or bm.loops.layers.uv.new('UVMap')
    lo = Vector((min(v.co.x for v in bm.verts), min(v.co.y for v in bm.verts), min(v.co.z for v in bm.verts))) if fit else Vector((0, 0, 0))
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for l in f.loops:
            c = l.vert.co - lo; l[uv].uv = (c[a] / size, c[b] / size)
    bm.to_mesh(o.data); bm.free()

for o in meshes:
    me = o.data
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    me.uv_layers[0].name = 'UVMap'
    tiles = [to_uv(s.material) for s in o.material_slots if s.material and s.material.use_nodes and any(n.type == 'TEX_COORD' for n in s.material.node_tree.nodes)]
    if tiles:                                               # box-style tiling UVs at the texture's real-world size
        size = tiles[0] if tiles[0] > 0 else max(max(o.dimensions), 1e-3)
        box_uv(o, size, fit=tiles[0] <= 0)

# 3) join the opaque house into one mesh with a second UV: one lightmap atlas for everything
glass = [o for o in meshes if is_glass(o)]; opaque = [o for o in meshes if o not in glass]
bpy.ops.object.select_all(action='DESELECT')
for o in opaque: o.select_set(True)
bpy.context.view_layer.objects.active = opaque[0]; bpy.ops.object.join(); house = bpy.context.object; house.name = 'house'
lm = house.data.uv_layers.new(name='lightmap'); house.data.uv_layers.active = lm
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.002, area_weight=0.0, scale_to_bounds=True)
bpy.ops.uv.pack_islands(margin=0.002)
bpy.ops.object.mode_set(mode='OBJECT')
print(f'prepared in {time.time()-T0:.0f}s: {len(house.data.polygons):,} faces')

# 4) bake light only (diffuse direct + indirect, no colour) into a float image
img = bpy.data.images.new('house_lightmap', SIZE, SIZE, alpha=False, float_buffer=True)
for s in house.material_slots:
    m = s.material
    if not m or not m.use_nodes: continue
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n
b = sc.render.bake; b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = False; b.margin = 8; b.margin_type = 'EXTEND'; b.target = 'IMAGE_TEXTURES'
bpy.ops.object.select_all(action='DESELECT'); house.select_set(True); bpy.context.view_layer.objects.active = house
t1 = time.time(); bpy.ops.object.bake(type='DIFFUSE'); print(f'baked {SIZE}px in {time.time()-t1:.0f}s')
px = np.empty(len(img.pixels), dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4)
px[:, :3] = np.clip(px[:, :3] * K, 0, 1); px[:, 3] = 1; img.pixels.foreach_set(px.ravel()); img.update()
img.filepath_raw = str(OUT / 'house_lightmap_raw.png'); img.file_format = 'PNG'; img.save()
for s in house.material_slots:                             # the bake node must not end up in the exported material
    if s.material and s.material.use_nodes:
        for n in list(s.material.node_tree.nodes):
            if n.type == 'TEX_IMAGE' and n.image == img: s.material.node_tree.nodes.remove(n)

# 5) export: house (UV0 textures + UV1 lightmap) and glass
bpy.ops.object.select_all(action='DESELECT'); house.select_set(True)
for o in glass: o.select_set(True)
# colour tints (Mix multiply) and polish are not carried by glTF: record them for the viewer
looks = {}
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type == 'MIX' and getattr(n, 'blend_type', '') == 'MULTIPLY' and n.data_type == 'RGBA':
            looks.setdefault(m.name, {})['tint'] = list(n.inputs[7].default_value)[:3]
    b_ = m.node_tree.nodes.get('Principled BSDF')
    if b_:
        coat = b_.inputs['Coat Weight'].default_value if 'Coat Weight' in b_.inputs else 0
        if coat > 0 or 'marble' in m.name: looks.setdefault(m.name, {})['gloss'] = 0.6
        elif any(k in m.name for k in ('teak', 'oak', 'walnut')): looks.setdefault(m.name, {})['gloss'] = 0.25
bpy.ops.export_scene.gltf(filepath=str(OUT / 'house.glb'), export_format='GLB', use_selection=True, export_image_format='WEBP', export_yup=True)
P = json.loads((PROJ / 'project.json').read_text())
def hero_start(r):
    """Same viewpoint as build_room.py's room renders: the corner farthest from the room's main set, looking at it."""
    rr = r['r']; ins = min(2.2, (rr[2] - rr[0]) / 4, (rr[3] - rr[1]) / 4); hx, hz = (rr[0] + rr[2]) / 2, (rr[1] + rr[3]) / 2
    lf = PROJ / 'blender' / 'layout.json'
    if lf.exists():
        KINDS = ['bed', 'living', 'kitchen', 'vanity', 'dining', 'mandir', 'console', 'jhoola', 'desk', 'laundry']
        sets = [e for e in json.loads(lf.read_text()) if e.get('room') == r['name'] and e['kind'] in KINDS]
        if sets:
            e = min(sets, key=lambda e: KINDS.index(e['kind'])); d_ = 2.5 if e['kind'] != 'dining' else 0
            hx, hz = e['x'] + math.sin(e['rot']) * d_, e['z'] + math.cos(e['rot']) * d_
    cs = [(rr[0] + ins, rr[1] + ins), (rr[2] - ins, rr[1] + ins), (rr[0] + ins, rr[3] - ins), (rr[2] - ins, rr[3] - ins)]
    px, pz = max(cs, key=lambda c: (c[0] - hx) ** 2 + (c[1] - hz) ** 2)
    return {'x': px, 'z': pz, 'yaw': math.atan2(-(hx - px), -(hz - pz)), 'pitch': -0.12}
(OUT / 'house.json').write_text(json.dumps({'k': K, 'looks': looks, 'rooms': [{'name': r['name'], 'slug': r['name'].lower().replace(' ', '_'), 'r': r['r'],
    'start': hero_start(r)} for r in P['rooms']]}))
print(f'exported house.glb in {time.time()-T0:.0f}s total')

# denoise with OIDN through the compositor (an empty Workbench render at the lightmap size, image -> Denoise -> output)
t2 = time.time(); dn = bpy.data.scenes.new('denoise'); dn.render.engine = 'BLENDER_WORKBENCH'
dn.render.resolution_x = dn.render.resolution_y = SIZE; dn.render.resolution_percentage = 100
dn.view_settings.view_transform = 'Standard'; dn.view_settings.look = 'None'; dn.view_settings.exposure = 0
dn.render.image_settings.file_format = 'PNG'; dn.render.image_settings.color_depth = '8'; dn.render.dither_intensity = 1.0
try:
    dn.use_nodes = True; tree = dn.node_tree; tree.nodes.clear()
    i_ = tree.nodes.new('CompositorNodeImage'); i_.image = img
    d_ = tree.nodes.new('CompositorNodeDenoise'); d_.use_hdr = True
    o_ = tree.nodes.new('CompositorNodeComposite')
    tree.links.new(i_.outputs['Image'], d_.inputs['Image']); tree.links.new(d_.outputs['Image'], o_.inputs['Image'])
except Exception as e:                                       # Blender 5 compositor uses a node group instead of scene.node_tree
    ng = bpy.data.node_groups.new('denoise', 'CompositorNodeTree'); dn.compositing_node_group = ng
    i_ = ng.nodes.new('CompositorNodeImage'); i_.image = img; d_ = ng.nodes.new('CompositorNodeDenoise')
    o_ = ng.nodes.new('NodeGroupOutput'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    ng.links.new(i_.outputs['Image'], d_.inputs['Image']); ng.links.new(d_.outputs['Image'], o_.inputs[0])
dn.render.filepath = str(OUT / 'house_lightmap.png'); dn.camera = None
cam_ = bpy.data.objects.new('dn_cam', bpy.data.cameras.new('dn_cam')); dn.collection.objects.link(cam_); dn.camera = cam_
bpy.ops.render.render(write_still=True, scene=dn.name); print(f'denoised in {time.time()-t2:.0f}s')
