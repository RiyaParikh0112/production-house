"""Bake one room's light into textures and export a walkable GLB (unlit, light already in the pixels).

Run after build_room.py --save scene.blend:
  Blender -b scene.blend -P blender/bake_room.py -- projects/<name> living out.glb [--size 4096] [--samples 256]
Static architecture and furniture inside the room box (plus a margin for views through openings) are joined
into two meshes, given a non-overlapping 'bake' UV, baked with Cycles (diffuse + transmission + emission,
direct + indirect, no glossy), then exported with KHR_materials_unlit so three.js shows the baked light as is.
"""
import bpy, json, math, sys, pathlib
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
PROJ = pathlib.Path(argv[0]).resolve(); ROOM = argv[1]; OUT = pathlib.Path(argv[2]).resolve()
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
SIZE = int(opt('--size', 4096)); FT = 0.3048
P = json.loads((PROJ / 'project.json').read_text())
rm = next(r for r in P['rooms'] if r['name'].lower().replace(' ', '_') == ROOM)
x0, z0, x1, z1 = rm['r']; M = float(opt('--margin', 6))
# room box in Blender metres (x, y=-z)
BX0, BX1 = (x0 - M) * FT, (x1 + M) * FT; BY0, BY1 = -(z1 + M) * FT, -(z0 - M) * FT
sc = bpy.context.scene; sc.cycles.samples = int(opt('--samples', 256))
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU not set:', e)

def inside(o):
    if o.type != 'MESH': return False
    if o.name.startswith(('Plane', 'roof')): return False
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    cx = sum(v.x for v in bb) / 8; cy = sum(v.y for v in bb) / 8
    return BX0 <= cx <= BX1 and BY0 <= cy <= BY1

def is_glass(o): return any(s.material and s.material.name.startswith('glass') for s in o.material_slots)

objs = [o for o in bpy.data.objects if inside(o) and not is_glass(o)]
# context: the rest of the house (neighbouring rooms seen through doors), baked into its own lower-res texture
ctx = [o for o in bpy.data.objects if o.type == 'MESH' and not inside(o) and not is_glass(o) and not o.name.startswith(('Plane', 'roof'))]
furn = [o for o in objs if o.parent and o.parent.type == 'EMPTY']
floor = [o for o in objs if o not in furn and o.name.startswith(('floor_', 'rug'))]
arch = [o for o in objs if o not in furn and o not in floor]
print(f'bake set: {len(floor)} floor, {len(arch)} architecture, {len(furn)} furniture, {len(ctx)} context meshes')

def join(lst, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in lst:
        o.hide_set(False); o.select_set(True)
        if o.parent: mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.context.view_layer.objects.active = lst[0]
    bpy.ops.object.make_single_user(object=True, obdata=True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join(); j = bpy.context.object; j.name = name; return j

targets = []
CTX = int(opt('--ctx', 2048))
for lst, name in ((floor, 'floor'), (arch, 'shell'), (furn, 'furniture'), (ctx, 'context')):
    if not lst: continue
    j = join(lst, name)
    uv = j.data.uv_layers.new(name='bake'); j.data.uv_layers.active = uv
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.006, area_weight=0.0, scale_to_bounds=True)
    bpy.ops.uv.pack_islands(margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    sz = CTX if name == 'context' else SIZE
    im = bpy.data.images.new(f'{name}_baked', sz, sz, alpha=False, float_buffer=True)   # HDR bake; scaled and tone-mapped in the viewer
    for slot in j.material_slots:
        m = slot.material
        if not m or not m.use_nodes: continue
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; n.name = 'BAKE_TARGET'
        m.node_tree.nodes.active = n
    targets.append((j, im))

# polished metal has no diffuse colour, so a diffuse bake turns brass and steel black: bake them as their matte colour
for m in bpy.data.materials:
    if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
        b_ = m.node_tree.nodes['Principled BSDF']
        if not b_.inputs['Metallic'].is_linked and b_.inputs['Metallic'].default_value > .4:
            b_.inputs['Metallic'].default_value = 0.0; b_.inputs['Roughness'].default_value = max(.45, b_.inputs['Roughness'].default_value)
sc.render.bake.use_pass_direct = True; sc.render.bake.use_pass_indirect = True
sc.render.bake.use_pass_diffuse = True; sc.render.bake.use_pass_glossy = False
sc.render.bake.use_pass_transmission = True; sc.render.bake.use_pass_emit = True
sc.render.bake.margin = 16; sc.render.bake.target = 'IMAGE_TEXTURES'
for j, im in targets:
    bpy.ops.object.select_all(action='DESELECT'); j.select_set(True); bpy.context.view_layer.objects.active = j
    j.data.uv_layers.active = j.data.uv_layers['bake']
    for slot in j.material_slots:                      # materials are shared between groups: point each at this group's image
        if slot.material and slot.material.use_nodes:
            for nd in slot.material.node_tree.nodes:
                if nd.name.startswith('BAKE_TARGET') and nd.image == im: slot.material.node_tree.nodes.active = nd
    print('baking', j.name); bpy.ops.object.bake(type='COMBINED')
    K = float(opt('--k', 0.5))                       # keep highlights under 1.0 in the 8-bit texture; the viewer multiplies back by 1/K
    import numpy as np
    px = np.empty(len(im.pixels), dtype=np.float32); im.pixels.foreach_get(px)
    px = px.reshape(-1, 4); px[:, :3] *= K; px[:, 3] = 1.0; im.pixels.foreach_set(px.ravel()); im.update()
    p = OUT.parent / f'{OUT.stem}_{j.name}.png'; im.filepath_raw = str(p); im.file_format = 'PNG'; im.save(); print('saved', p)

# swap to unlit materials that show the baked image on the 'bake' UV, then export only the baked meshes
for j, im in targets:
    m = bpy.data.materials.new(j.name + '_unlit'); m.use_nodes = True; nt = m.node_tree
    for nd in list(nt.nodes): nt.nodes.remove(nd)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); tx = nt.nodes.new('ShaderNodeTexImage'); uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = 'bake'; tx.image = im
    nt.links.new(uvn.outputs['UV'], tx.inputs['Vector']); nt.links.new(tx.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    j.data.materials.clear(); j.data.materials.append(m)
    for name in [l.name for l in j.data.uv_layers if l.name != 'bake']: j.data.uv_layers.remove(j.data.uv_layers[name])
bpy.ops.object.select_all(action='DESELECT')
for j, _ in targets: j.select_set(True)
for o in bpy.data.objects:
    if is_glass(o) and inside(o): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_image_format='WEBP',
                          export_apply=True, export_yup=True)
print('exported', OUT)

# viewer settings for site/baked.html: start where the photo camera stood (or a corner), the room box, and exposure = 1/K
vf = PROJ / 'multiview' / f'{ROOM}_views.json'
if vf.exists(): v = json.loads(vf.read_text())[0]; start = {'x': v['x'], 'z': v['z'], 'yaw': v['yaw'], 'pitch': v['pitch'], 'eye': 5.3}
else:
    ins = min(2.2, (x1 - x0) / 4, (z1 - z0) / 4); px, pz = x0 + ins, z0 + ins
    start = {'x': px, 'z': pz, 'yaw': math.atan2(-((x0 + x1) / 2 - px), -((z0 + z1) / 2 - pz)), 'pitch': -0.12, 'eye': 5.3}
(OUT.parent / f'{ROOM}_baked.json').write_text(json.dumps({'start': start, 'rect': [x0, z0, x1, z1], 'exposure': round(1 / float(opt('--k', 0.5)), 3)}))
print('wrote', OUT.parent / f'{ROOM}_baked.json')
