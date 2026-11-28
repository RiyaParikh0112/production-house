#!/usr/bin/env python3
"""Merge SHARP splats of one room (one per photo) into a single splat in house coordinates (feet, y up).

Each view k has: sharp_mv_out/<room>_v<k>.ply (OpenCV camera frame, x right, y down, z forward)
and multiview/<room>_views.json (three.js camera pose + a 48x32 grid of z-depths from our 3D).
Steps per view: scale from depth agreement -> camera to world -> keep only gaussians this camera sees best
-> clip to the room box. Writes site/worlds/<room>.ply and <room>.json (start pose, bounds).
Run with the SHARP venv python: merge_splats.py projects/<name> living [--keep 1500000]
"""
import json, math, pathlib, sys
import numpy as np
from plyfile import PlyData, PlyElement

proj = pathlib.Path(sys.argv[1]); room = sys.argv[2]
KEEP = int(sys.argv[sys.argv.index('--keep') + 1]) if '--keep' in sys.argv else 1_500_000
P = json.loads((proj / 'project.json').read_text())
rm = next(r for r in P['rooms'] if r['name'].lower().replace(' ', '_') == room)
x0, z0, x1, z1 = rm['r']; H = 9.0
views = json.loads((proj / 'multiview' / f'{room}_views.json').read_text())
W_IMG, H_IMG = 1536, 1024

def qmul(a, b):  # (w,x,y,z)
    aw, ax, ay, az = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    bw, bx, by, bz = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack([aw*bw-ax*bx-ay*by-az*bz, aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw], -1)

def rotm(q):  # (w,x,y,z) -> 3x3
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])

cams = []
for v in views:
    qx, qy, qz, qw = v['cam']['quat']; q = np.array([qw, qx, qy, qz])
    f = (H_IMG / 2) / math.tan(math.radians(v['cam']['fov'] / 2))
    cams.append(dict(pos=np.array(v['cam']['pos']), q=q, R=rotm(q), f=f, depth=np.array([[np.nan if d is None else d for d in row] for row in v['depth']])))

def project(cam, Pw):  # world -> pixel + z-depth (three camera looks down -z)
    loc = (Pw - cam['pos']) @ cam['R']          # R^T * (p - t)
    z = -loc[:, 2]
    u = cam['f'] * loc[:, 0] / np.maximum(z, 1e-6) + W_IMG / 2
    v = -cam['f'] * loc[:, 1] / np.maximum(z, 1e-6) + H_IMG / 2
    inside = (z > 0.3) & (u >= 0) & (u < W_IMG) & (v >= 0) & (v < H_IMG)
    return u, v, z, inside

parts = []
QFLIP = np.array([0., 1., 0., 0.])                 # 180 deg about x: OpenCV cam -> three cam
for k, cam in enumerate(cams):
    f = proj / 'sharp_mv_out' / f'{room}_v{k}.ply'
    if not f.exists(): print('missing', f); continue
    g = PlyData.read(str(f))['vertex'].data
    p = np.stack([g['x'], g['y'], g['z']], 1).astype(np.float64)
    op = 1 / (1 + np.exp(-g['opacity']))
    # scale: our 3D z-depth / SHARP front-surface depth, median over grid cells
    fs = cam['f']; ok = (p[:, 2] > 0.05) & (op > .5)
    u = fs * p[ok, 0] / p[ok, 2] + W_IMG / 2; v = fs * p[ok, 1] / p[ok, 2] + H_IMG / 2
    ci = np.clip((u / 32).astype(int), 0, 47); cj = np.clip((v / 32).astype(int), 0, 31); zz = p[ok, 2]
    ratios = []
    for j in range(32):
        for i in range(48):
            d = cam['depth'][j, i]
            if np.isnan(d): continue
            m = (ci == i) & (cj == j)
            if m.sum() < 20: continue
            ratios.append(d / np.percentile(zz[m], 10))
    s = float(np.median(ratios)); print(f'view {k}: scale {s:.3f} ft/unit from {len(ratios)} cells')
    loc = np.stack([p[:, 0], -p[:, 1], -p[:, 2]], 1) * s
    Pw = loc @ cam['R'].T + cam['pos']
    rq = np.stack([g['rot_0'], g['rot_1'], g['rot_2'], g['rot_3']], 1).astype(np.float64)
    rq /= np.linalg.norm(rq, axis=1, keepdims=True)
    qw = qmul(np.broadcast_to(qmul(cam['q'], QFLIP), rq.shape), rq)
    sc = np.stack([g['scale_0'], g['scale_1'], g['scale_2']], 1) + math.log(s)
    # keep the room plus what is seen through its doors and windows (up to MARGIN ft beyond the walls)
    M = 30
    keep = (op > .05) & (Pw[:, 0] > x0 - M) & (Pw[:, 0] < x1 + M) & (Pw[:, 2] > z0 - M) & (Pw[:, 2] < z1 + M) & (Pw[:, 1] > -.4) & (Pw[:, 1] < H + .4)
    # drop what another camera really sees (not hidden behind a wall) from clearly closer: it has the sharper copy
    dist_k = np.linalg.norm(Pw - cam['pos'], axis=1)
    for kk, other in enumerate(cams):
        if kk == k or not (proj / 'sharp_mv_out' / f'{room}_v{kk}.ply').exists(): continue
        uo, vo, zo, ins = project(other, Pw)
        gi = np.clip((uo / 32).astype(int), 0, 47); gj = np.clip((vo / 32).astype(int), 0, 31)
        dgrid = other['depth'][gj, gi]
        visible = ins & ~np.isnan(dgrid) & (zo < dgrid * 1.08 + .3)
        keep &= ~(visible & (np.linalg.norm(Pw - other['pos'], axis=1) < dist_k * .75))
    print(f'  kept {keep.sum():,} of {len(p):,}')
    parts.append(dict(xyz=Pw[keep], dc=np.stack([g['f_dc_0'], g['f_dc_1'], g['f_dc_2']], 1)[keep], op=g['opacity'][keep], sc=sc[keep], rot=qw[keep]))

A = {key: np.concatenate([pp[key] for pp in parts]) for key in parts[0]}
n = len(A['xyz'])
if n > KEEP:                                    # keep the most opaque, largest-contribution gaussians
    score = 1 / (1 + np.exp(-A['op'])) * np.exp(A['sc'].sum(1) / 3)
    idx = np.argsort(-score)[:KEEP]; A = {key: val[idx] for key, val in A.items()}
dt = [(c, 'f4') for c in ('x', 'y', 'z', 'f_dc_0', 'f_dc_1', 'f_dc_2', 'opacity', 'scale_0', 'scale_1', 'scale_2', 'rot_0', 'rot_1', 'rot_2', 'rot_3')]
arr = np.empty(len(A['xyz']), dtype=dt)
for i, c in enumerate('xyz'): arr[c] = A['xyz'][:, i]
for i in range(3): arr[f'f_dc_{i}'] = A['dc'][:, i]; arr[f'scale_{i}'] = A['sc'][:, i]
arr['opacity'] = A['op']
for i in range(4): arr[f'rot_{i}'] = A['rot'][:, i]
out = proj / 'site' / 'worlds'; out.mkdir(parents=True, exist_ok=True)
PlyData([PlyElement.describe(arr, 'vertex')]).write(str(out / f'{room}.ply'))
v0 = views[0]
(out / f'{room}.json').write_text(json.dumps({'frame': 'world', 'units': 'ft', 'start': {'x': v0['x'], 'z': v0['z'], 'yaw': v0['yaw'], 'pitch': v0['pitch'], 'eye': v0['cam']['pos'][1]},
    'bounds': [x0 + .8, z0 + .8, x1 - .8, z1 - .8], 'rect': [x0, z0, x1, z1], 'height': H, 'views': [{'x': v['x'], 'z': v['z'], 'yaw': v['yaw']} for v in views], 'count': len(arr)}, indent=1))
print('wrote', out / f'{room}.ply', f'{len(arr):,} gaussians')
