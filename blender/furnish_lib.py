"""Furniture library for the Blender bake. exec()'d inside build_room.py, so it shares its globals
(bpy, W, FT, H, MOD, materials, flat, imgmat, model, lantern, curved_sofa, AI, Vector, math).

Each layout entry from the tour (engine/_furnish.js rec()) is rebuilt here at full quality.
Frame convention (same as the tour): origin on the inner wall face, local +z into the room, angle 'rot' about the up axis.
Local tour coords (lx, y, lz) in feet map to Blender local (lx, -lz, y) * FT under a frame empty rotated by rot about Z.
"""
import bmesh

# ---- extra materials ----
OAT = flat('oat_linen', (0.80, 0.74, 0.64), 1.0)
WHITE_LINEN = flat('white_linen', (0.90, 0.89, 0.86), 1.0)
SAGE_LINEN = flat('sage_linen', (0.52, 0.58, 0.50), 1.0)
HEAD_FABRIC = flat('headboard', (0.62, 0.55, 0.46), 1.0)
SAGE_LACQ = flat('sage_lacquer', (0.36, 0.43, 0.37), 0.42)
CERAMIC = flat('ceramic', (0.93, 0.92, 0.89), 0.18)
BLACK_GLASS = flat('black_glass', (0.02, 0.02, 0.02), 0.08)
GREEN_MARBLE = pbr('green_marble', 'marble_01', tile_m=1.4, tint=(0.25, 0.42, 0.32, 1), rough_mul=0.25, coat=0.3)
QUARTZ = flat('quartz', (0.9, 0.88, 0.84), 0.25)
MIRROR = flat('mirror', (0.9, 0.92, 0.93), 0.02, metal=1.0)
GLOW = flat('led_glow', (1, 0.85, 0.6), 0.5, emit=(1, 0.78, 0.5), emit_s=8)
MARIGOLD = flat('marigold', (0.95, 0.5, 0.05), 0.9)
SHADE = flat('lamp_shade', (0.95, 0.9, 0.8), 0.8, emit=(1, 0.78, 0.5), emit_s=2.5, trans=0.3)

def frame(e):
    o = bpy.data.objects.new(f"set_{e['kind']}", None); bpy.context.collection.objects.link(o)
    o.location = W(e['x'], e['z']); o.rotation_euler = (0, 0, e.get('rot', 0)); return o

def lb(par, name, lx0, y0, lz0, lx1, y1, lz1, mat, bev=0.0):
    """Box in the frame's local tour coords (feet), real size in the mesh so bevels stay round."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = abs(lx1 - lx0) * FT, abs(lz1 - lz0) * FT, abs(y1 - y0) * FT
    for v in bm.verts: v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.parent = par
    o.location = Vector(((lx0 + lx1) / 2 * FT, -(lz0 + lz1) / 2 * FT, (y0 + y1) / 2 * FT)); me.materials.append(mat)
    if bev:
        m = o.modifiers.new('bevel', 'BEVEL'); m.width = min(bev * FT, min(sx, sy, sz) * .45); m.segments = 4; m.limit_method = 'NONE'
        for f in me.polygons: f.use_smooth = True
    return o

def lcyl(par, name, lx, y0, lz, r, h, mat, verts=48, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r * FT, radius2=(r if r2 is None else r2) * FT, depth=h * FT)
    o = bpy.context.object; o.name = name; o.parent = par; o.location = Vector((lx * FT, -lz * FT, (y0 + h / 2) * FT))
    o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o

def lmodel(par, name, lx, lz, rot=0.0, y=0.0, scale=1.0):
    r = model(name, 0, 0, 0, scale, y)
    if r: r.parent = par; r.location = Vector((lx * FT, -lz * FT, y * FT)); r.rotation_euler = (0, 0, rot)
    return r

def lamp_light(par, lx, y, lz, w=25, color=(1, .76, .5), size=.4):
    l = bpy.data.lights.new('lamp', 'POINT'); l.energy = w; l.color = color; l.shadow_soft_size = size * FT
    o = bpy.data.objects.new('lamp', l); bpy.context.collection.objects.link(o); o.parent = par; o.location = Vector((lx * FT, -lz * FT, y * FT))

def table_lamp(par, lx, y, lz):
    lcyl(par, 'lamp_base', lx, y, lz, .32, .9, CERAMIC, r2=.18); lcyl(par, 'lamp_shade', lx, y + .9, lz, .55, .75, SHADE, r2=.45)
    lamp_light(par, lx, y + 1.25, lz, 18)

def rug_mat():
    return RUG if 'RUG' in globals() else flat('rug', (0.5, 0.2, 0.12), 1)

def art_panel(par, lx, y0, w, h, lz=0.06):
    m = imgmat('art_img2', AI / 'art.png', 0.7, axes='XZ') if (AI / 'art.png').exists() else flat('art', (0.6, 0.3, 0.2), .8)
    lb(par, 'artframe', lx - w / 2 - .1, y0 - .1, lz - .02, lx + w / 2 + .1, y0 + h + .1, lz + .06, FRAME)
    lb(par, 'art', lx - w / 2, y0, lz + .06, lx + w / 2, y0 + h, lz + .1, m)

# ---- builders: one per layout kind ----
def b_bed(e):
    p = frame(e); Wd, L = e['W'], e['L']
    lb(p, 'rug', -Wd / 2 - 2.2, 0, 1.4, Wd / 2 + 2.2, .05, L + 2.6, rug_mat(), .02)
    lb(p, 'bed_base', -Wd / 2 - .15, .35, .35, Wd / 2 + .15, 1.15, L, TEAK2, .04)
    for i in range(6):                                                        # channel-tufted headboard
        x0 = -Wd / 2 - .35 + i * (Wd + .7) / 6; lb(p, 'headboard', x0 + .02, .4, .05, x0 + (Wd + .7) / 6 - .02, 4.3, .55, HEAD_FABRIC, .22)
    lb(p, 'mattress', -Wd / 2, 1.15, .55, Wd / 2, 1.9, L - .05, WHITE_LINEN, .14)
    lb(p, 'duvet', -Wd / 2 - .12, 1.82, 2.3, Wd / 2 + .12, 2.06, L + .08, OAT if e.get('master') else SAGE_LINEN, .2)
    lb(p, 'duvet_side_l', -Wd / 2 - .16, 1.0, 2.3, -Wd / 2 - .1, 2.0, L + .05, OAT if e.get('master') else SAGE_LINEN, .05)
    lb(p, 'duvet_side_r', Wd / 2 + .1, 1.0, 2.3, Wd / 2 + .16, 2.0, L + .05, OAT if e.get('master') else SAGE_LINEN, .05)
    lb(p, 'sheet_fold', -Wd / 2 - .1, 1.9, 1.9, Wd / 2 + .1, 2.1, 2.5, WHITE_LINEN, .12)
    n = 3 if Wd >= 6 else 2
    for i in range(n):
        x = -Wd / 2 + Wd * (i + .5) / n; lb(p, 'pillow', x - Wd / n / 2 + .1, 1.95, .7, x + Wd / n / 2 - .1, 2.75, 1.5, WHITE_LINEN, .3)
    lb(p, 'cushion', -1.1, 2.0, 1.5, 1.1, 2.55, 1.85, flat('cushion', (0.62, 0.25, 0.14), 1), .2)
    lb(p, 'throw', -Wd / 2 - .14, 2.05, L - 2.1, Wd / 2 + .14, 2.12, L - .8, flat('throw', (0.45, 0.16, 0.1), 1), .04)
    for k in e.get('ns', [1]):
        x = k * (Wd / 2 + 1.1)
        lb(p, 'nightstand', x - .85, 0, .1, x + .85, 1.9, 1.5, TEAK2, .05); lb(p, 'drawer_line', x - .8, 1.2, 1.5, x + .8, 1.24, 1.52, FRAME)
        lcyl(p, 'knob', x, 1.45, 1.52, .06, .08, BRASS); table_lamp(p, x - .2, 1.9, .7)
    if e.get('bench'): lb(p, 'bench', -Wd / 2 + .3, .5, L + .5, Wd / 2 - .3, 1.55, L + 1.9, FABRIC, .18)
    art_panel(p, 0, 5.0, min(Wd, 5.0), 2.4)

def b_wardrobe(e):
    p = frame(e); Ln = e['len']; n = max(2, int(Ln // 2))
    lb(p, 'wardrobe', -Ln / 2, 0, .05, Ln / 2, 8.0, 2.0, TEAK, .02)
    for i in range(1, n): x = -Ln / 2 + Ln * i / n; lb(p, 'door_gap', x - .02, .1, 2.0, x + .02, 7.9, 2.03, FRAME)
    for i in range(n):
        x = -Ln / 2 + Ln * (i + .5) / n + (.35 if i % 2 else -.35) * (Ln / n) / 2 * 1.6
        lb(p, 'handle', x - .03, 3.2, 2.0, x + .03, 4.8, 2.1, BRASS, .01)

def b_desk(e):
    p = frame(e); lb(p, 'desk_top', -2.2, 2.4, .2, 2.2, 2.55, 2.0, TEAK, .03)
    for x in (-2.0, 2.0): lb(p, 'desk_leg', x - .08, 0, .3, x + .08, 2.4, 1.9, FRAME)
    lmodel(p, 'dining_chair_02', 0, 2.8, rot=math.pi); lmodel(p, 'desk_lamp_arm_01', 1.5, .6, y=2.55)

def b_living(e):
    p = frame(e); D, w = e['D'], e['w']; cl = e.get('console', 7)
    lb(p, 'console', -cl / 2, .4, .1, cl / 2, 2.0, 1.6, TEAK2, .03)
    for i in range(int(cl / .25)): x = -cl / 2 + .12 + i * .25; lb(p, 'flute', x - .05, .5, 1.6, x + .05, 1.9, 1.66, TEAK, .02)   # fluted front
    tv = e.get('tv', 5); lb(p, 'tv', -tv / 2, 3.1, .05, tv / 2, 3.1 + tv * .5625, .2, BLACK_GLASS, .02)
    lmodel(p, 'ceramic_vase_03', cl / 2 - .8, .8, y=2.0); lmodel(p, 'brass_vase_02', -cl / 2 + .8, .8, y=2.0)
    lb(p, 'rug', -w / 2 - 1.2, 0, D - 6.6, w / 2 + 1.2, .05, D + .6, rug_mat(), .02)
    # three-seat boucle sofa facing the media wall (back toward +z)
    lb(p, 'sofa_base', -w / 2, .3, D - 1.6, w / 2, 1.35, D + 1.4, FABRIC, .2)
    lb(p, 'sofa_back', -w / 2, 1.2, D + .55, w / 2, 2.8, D + 1.4, FABRIC, .3)
    for s_ in (-1, 1): lb(p, 'sofa_arm', s_ * w / 2 - (.85 if s_ > 0 else 0), 1.2, D - 1.6, s_ * w / 2 + (0 if s_ > 0 else .85), 2.25, D + 1.4, FABRIC, .35)
    for i in range(3):
        x0 = -w / 2 + .85 + i * (w - 1.7) / 3; lb(p, 'seat', x0 + .03, 1.35, D - 1.55, x0 + (w - 1.7) / 3 - .03, 1.8, D + .5, FABRIC, .22)
    for x, col in ((-w / 2 + 1.7, (0.55, 0.2, 0.12)), (w / 2 - 1.7, (0.2, 0.24, 0.4)), (0, (0.75, 0.6, 0.38))):
        lb(p, 'pillow', x - .8, 1.75, D + .2, x + .8, 3.0, D + .6, flat('pillow', col, 1), .25)
    lb(p, 'throw', w / 2 - 2.2, 1.8, D - 1.5, w / 2 - .9, 1.9, D + .4, flat('throw', (0.45, 0.16, 0.1), 1), .04)
    lmodel(p, 'modern_coffee_table_01', 0, D - 3.4)
    if e.get('chair', True): lmodel(p, 'mid_century_lounge_chair', w / 2 + 2.2, D - 3.6, rot=-math.pi * .3)
    lmodel(p, 'mid_century_lounge_chair', -w / 2 - 2.0, D - 3.6, rot=math.pi * .3)
    lcyl(p, 'floor_lamp', -w / 2 - 1.3, 0, D + .6, .05, 5.2, BRASS); lcyl(p, 'floor_lamp_shade', -w / 2 - 1.3, 5.0, D + .6, .7, .9, SHADE, r2=.55)
    lamp_light(p, -w / 2 - 1.3, 5.4, D + .6, 35)
    art_panel(p, 0, 6.3, min(cl, 5.5), 2.2) if 3.1 + tv * .5625 < 6.0 else None

def b_dining(e):
    p = frame(e); tl, n = e['tl'], e['n']
    lb(p, 'table_top', -1.75, 2.4, -tl / 2, 1.75, 2.6, tl / 2, TEAK, .04)
    for lz in (-tl / 2 + .7, tl / 2 - .7): lb(p, 'table_leg', -1.3, 0, lz - .12, 1.3, 2.4, lz + .12, TEAK2, .03)
    for i in range(n):
        z = -tl / 2 + tl * (i + .5) / n
        lmodel(p, 'dining_chair_02', -2.6, z, rot=-math.pi / 2); lmodel(p, 'dining_chair_02', 2.6, z, rot=math.pi / 2)
    lantern_local = W(0, 0)
    lmodel(p, 'ceramic_vase_03', 0, 0, y=2.6, scale=1.3)
    lb(p, 'cord', -.02, 6.6, -.02, .02, H - .2, .02, FRAME)
    o = lcyl(p, 'pendant', 0, 5.6, 0, 1.0, 1.0, SHADE, r2=1.0); lamp_light(p, 0, 6.0, 0, 60)

def b_kitchen(e):
    p = frame(e); Ln, fr, runL = e['len'], e['hasFridge'], e['runL']; x0 = -Ln / 2; r0 = x0 + 2.8 if fr else x0
    if fr: lb(p, 'fridge_panel', x0, 0, .05, x0 + 2.7, 7.6, 2.3, SAGE_LACQ, .03); lb(p, 'fridge_handle', x0 + 2.4, 3.0, 2.3, x0 + 2.48, 5.5, 2.4, BRASS)
    lb(p, 'plinth', r0, 0, .1, r0 + runL, .35, 1.8, FRAME)
    nd = max(2, int(runL // 2))
    for i in range(nd):
        a = r0 + runL * i / nd; b = r0 + runL * (i + 1) / nd
        lb(p, 'cabinet', a + .02, .35, .1, b - .02, 2.85, 2.0, SAGE_LACQ, .02)
        lb(p, 'cab_handle', (a + b) / 2 - .5, 2.55, 2.0, (a + b) / 2 + .5, 2.6, 2.08, BRASS, .01)
    lb(p, 'counter', r0 - .05, 2.85, 0, r0 + runL + .05, 3.0, 2.15, MARBLE, .02)
    lb(p, 'splash', r0, 3.0, 0, r0 + runL, 5.2, .08, MARBLE)
    hob = r0 + runL * .62; lb(p, 'hob', hob - 1.3, 3.0, .7, hob + 1.3, 3.03, 1.9, BLACK_GLASS)
    lb(p, 'hood', hob - 1.4, 5.6, 0, hob + 1.4, 7.2, 1.8, FRAME, .05)
    sink = r0 + runL * .22; lb(p, 'sink', sink - .9, 2.95, .6, sink + .9, 3.01, 1.8, flat('steel', (.6, .6, .6), .3, metal=1))
    lcyl(p, 'tap', sink, 3.0, .45, .05, 1.2, BRASS)
    for y in (5.6, 6.8): lb(p, 'shelf', r0 + runL * .02, y, 0, r0 + runL * .3, y + .12, 1.0, TEAK)
    lmodel(p, 'ceramic_vase_03', r0 + runL * .1, .5, y=5.72); lmodel(p, 'potted_plant_02', r0 + runL * .25, .5, y=6.92, scale=.5)

def b_island(e):
    p = frame(e); iw, z = e['iw'], e['z']
    lb(p, 'island', -iw / 2, .3, z - 1.25, iw / 2, 2.85, z + 1.25, SAGE_LACQ, .03)
    lb(p, 'island_top', -iw / 2 - .3, 2.85, z - 1.3, iw / 2 + .3, 3.0, z + 2.0, MARBLE, .02)
    for ex in (-iw / 2 - .3, iw / 2 + .15): lb(p, 'waterfall', ex, 0, z - 1.3, ex + .15, 2.85, z + 2.0, MARBLE)
    for i in range(int(iw // 2.2)):
        x = -iw / 2 + 1.1 + i * 2.2; lmodel(p, 'bar_chair_round_01', x, z + 2.6, rot=math.pi)
        lcyl(p, 'pendant', x, 6.0, z + .4, .45, .7, BRASS, r2=.15); lamp_light(p, x, 5.9, z + .4, 20)

def b_vanity(e):
    p = frame(e); vl = e['vl']
    lb(p, 'feature_wall', -vl / 2 - .6, 0, 0, vl / 2 + .6, 8.8, .06, GREEN_MARBLE)        # signature green marble wall
    lb(p, 'vanity', -vl / 2, 1.3, .06, vl / 2, 2.7, 1.7, TEAK, .03)
    for i in range(int(vl / .25)): x = -vl / 2 + .12 + i * .25; lb(p, 'flute', x - .05, 1.35, 1.7, x + .05, 2.65, 1.75, TEAK2, .02)
    lb(p, 'vanity_top', -vl / 2 - .05, 2.7, .06, vl / 2 + .05, 2.82, 1.75, QUARTZ, .02)
    lcyl(p, 'basin', 0, 2.82, .95, .75, .45, CERAMIC, r2=.6); lcyl(p, 'tap', 0, 3.2, .25, .05, .9, BRASS)
    bpy.ops.mesh.primitive_cylinder_add(radius=1.25 * FT, depth=.06 * FT, vertices=64); m = bpy.context.object; m.parent = p
    m.location = Vector((0, -.12 * FT, 5.2 * FT)); m.rotation_euler = (math.radians(90), 0, 0); m.data.materials.append(MIRROR)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.27 * FT, minor_radius=.035 * FT); t = bpy.context.object; t.parent = p
    t.location = Vector((0, -.08 * FT, 5.2 * FT)); t.rotation_euler = (math.radians(90), 0, 0); t.data.materials.append(GLOW)
    lmodel(p, 'potted_plant_02', vl / 2 - .5, .9, y=2.82, scale=.45)

def b_wc(e):
    p = frame(e)
    lb(p, 'wc_panel', -1.2, 0, 0, 1.2, 3.6, .55, QUARTZ, .02)
    lb(p, 'wc_bowl', -.7, 1.0, .55, .7, 1.4, 2.4, CERAMIC, .35); lb(p, 'wc_seat', -.7, 1.4, .55, .7, 1.5, 2.4, CERAMIC, .3)
    lb(p, 'flush', -.3, 3.0, .55, .3, 3.4, .6, BRASS, .02)

def b_shower(e):
    p = frame(e)
    lb(p, 'shower_floor', -2.8, 0, 0, 2.8, .08, 2.7, flat('stone', (.55, .55, .52), .6))
    g_ = lb(p, 'glass_shower', -2.8, .08, 2.65, 1.0, 7.0, 2.7, GLASS); g_.visible_shadow = False; lb(p, 'glass_frame', -2.8, 7.0, 2.6, 1.0, 7.06, 2.75, FRAME)
    lcyl(p, 'rain_head', 0, 7.6, 1.2, .55, .06, BRASS); lb(p, 'rain_arm', -.03, 7.66, 0, .03, 7.72, 1.2, BRASS)

def b_mandir(e):
    p = frame(e)
    lb(p, 'mandir_base', -1.8, 0, .05, 1.8, 2.7, 1.7, TEAK2, .04)
    lb(p, 'mandir_back', -1.8, 2.7, .05, 1.8, 6.4, .35, TEAK, .02)
    lb(p, 'mandir_top', -1.95, 6.4, .05, 1.95, 6.8, 1.75, TEAK2, .05)
    for side in (-1, 1): lb(p, 'mandir_post', side * 1.75 - .12, 2.7, 1.45, side * 1.75 + .12, 6.4, 1.7, TEAK2, .03)
    for i in range(9): x = -1.5 + i * .375; lb(p, 'jaali_v', x - .04, 2.9, 1.5, x + .04, 6.2, 1.56, TEAK2)
    for j in range(8): y = 3.1 + j * .42; lb(p, 'jaali_h', -1.55, y - .03, 1.5, 1.55, y + .03, 1.56, TEAK2)
    lmodel(p, 'brass_diya_lantern', 0, .9, y=2.7, scale=1.0)
    for i in range(16):
        t = i / 15; x = -1.8 + t * 3.6; y = 6.35 - math.sin(t * math.pi) * .6
        lcyl(p, 'marigold', x, y, 1.78, .12, .2, MARIGOLD, verts=10)
    lamp_light(p, 0, 3.6, 1.0, 12, (1, .7, .35))

def b_console(e):
    p = frame(e); lb(p, 'console', -2.0, .3, .1, 2.0, 2.6, 1.3, TEAK2, .04)
    for x in (-1.8, 1.8): lb(p, 'console_leg', x - .1, 0, .2, x + .1, .3, 1.2, FRAME)
    lmodel(p, 'ceramic_vase_03', 1.2, .6, y=2.6, scale=1.4); lmodel(p, 'brass_vase_02', -1.2, .6, y=2.6)
    art_panel(p, 0, 4.0, 3.2, 2.6)

def b_jhoola(e):
    p = frame(e)
    lb(p, 'swing_seat', -2.2, 1.45, -.9, 2.2, 1.67, .9, TEAK, .05); lb(p, 'swing_back', -2.2, 1.67, -.9, 2.2, 2.9, -.72, TEAK, .05)
    lb(p, 'swing_cushion', -2.0, 1.67, -.7, 2.0, 1.97, .85, flat('cushion', (0.82, 0.45, 0.25), 1), .12)
    for sx in (-2.9, 2.9):
        for sz in (-1.1, 1.1): lb(p, 'swing_post', sx - .15, 0, sz - .15, sx + .15, 8.2, sz + .15, TEAK2)
    lb(p, 'swing_beam', -3.2, 8.0, -.18, 3.2, 8.35, .18, TEAK2)
    for cx in (-2.0, 2.0): lcyl(p, 'chain', cx, 2.0, 0, .03, 6.0, BRASS, verts=8)

def b_patio_set(e): p = frame(e); lmodel(p, 'outdoor_table_chair_set_01', 0, 0)
def b_laundry(e):
    p = frame(e); lb(p, 'washer', -2.2, 0, .1, .2, 2.9, 2.2, CERAMIC, .1); lcyl(p, 'door', -1.0, 1.0, 2.2, .7, .05, BLACK_GLASS)
    lb(p, 'counter', .3, 2.85, 0, 2.4, 3.0, 2.0, QUARTZ, .02); lb(p, 'cabinet', .3, .35, .1, 2.4, 2.85, 1.9, SAGE_LACQ, .02)
def b_runner(e): p = frame({'kind': 'runner', 'x': 0, 'z': 0}); lb(p, 'runner', e['x'] + .8, 0, e['z'] + .8, e['x1'] - .8, .04, e['z1'] - .8, rug_mat(), .02)
def b_art(e): p = frame(e); art_panel(p, 0, 4.2, 3.0, 2.4)
def b_plant(e): p = frame(e); lmodel(p, 'potted_plant_04' if int(e.get('rot', 0) * 10) % 2 == 0 else 'potted_plant_02', 0, 0, scale=1.2)
def b_fan(e):
    p = frame(e); r = lmodel(p, 'ceiling_fan', 0, 0, y=H - 1.6, scale=1.0)
    if not r: lcyl(p, 'fan_hub', 0, H - 1.4, 0, .4, .3, TEAK2)

BUILDERS = {k[2:]: v for k, v in globals().items() if k.startswith('b_') and callable(v)}

def furnish_from_layout(path, rooms=None):
    L = json.loads(pathlib.Path(path).read_text()); n = 0
    for e in L:
        if rooms and e.get('room') not in rooms: continue
        f = BUILDERS.get(e['kind'])
        if not f: continue
        try: f(e); n += 1
        except Exception as ex: print('furnish failed', e['kind'], ex)
    print('furnished from layout:', n, 'sets')
