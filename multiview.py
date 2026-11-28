#!/usr/bin/env python3
"""Extra photos of one room from new camera spots, matching the approved photo.

For each multiview/<room>_v<k>_3d.jpg (k>=1) Codex gets two images:
  1) the new 3D view  -> camera, walls, openings and furniture positions (locked)
  2) the approved room photo (renders/<room>_photo.png) -> the exact pieces, materials, art, colours, light
Writes multiview/<room>_v<k>_photo.png; v0 is the approved photo itself.
Usage: python3 multiview.py projects/<name> living master_toilet   (network + Codex login needed)
"""
import pathlib, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

proj = pathlib.Path(sys.argv[1]).resolve(); rooms = sys.argv[2:]
mv = proj / 'multiview'

PROMPT = """Use your built-in image generation tool (not code, not Python) to create ONE photorealistic interior photograph.

You get two images:
- Image 1 ({view}) is a 3D render of the room from a NEW camera position. CAMERA AND LAYOUT ARE LOCKED to image 1: keep exactly its camera position, height, angle and lens, the same walls, windows, doors, openings, ceiling, and every piece of furniture in the same place and size.
- Image 2 ({ref}) is the approved photograph of the SAME room from another angle. It is the reference for how everything looks. Every object that appears in both must look identical to image 2: the same sofa, chairs, tables, rug, artworks, lamps and pendants, plants, shelves and objects, the same floor (same marble or wood pattern and colour), the same walls, ceiling finish, curtains, colours and late-afternoon light. Do not invent new furniture styles or new art; where image 1 shows a piece that image 2 shows from another side, draw that same piece from this side.

It must look like a second photo taken in the same room, a minute later, by the same photographer: full-frame camera, about 24 mm, eye height, verticals straight, natural colour. No people, no text, no watermark. Landscape 3:2.

Save the final image as {out} in the current directory, then reply with just the file name."""

def one(room, k):
    view = f'{room}_v{k}_3d.jpg'; ref = f'_ref_{room}.png'; out = f'{room}_v{k}_photo.png'
    if (mv / out).exists(): return f'skip {out}'
    p = PROMPT.format(view=view, ref=ref, out=out)
    r = subprocess.run(['codex', 'exec', '--skip-git-repo-check', '-s', 'workspace-write', '-C', str(mv),
                        f'--image={mv / view},{mv / ref}', '-o', str(mv / f'.last_{room}_v{k}.txt'), '-'],
                       input=p, text=True, capture_output=True)
    return ('ok ' if (mv / out).exists() else 'FAILED ') + out

jobs = []
for room in rooms:
    shutil.copy(proj / 'renders' / f'{room}_photo.png', mv / f'_ref_{room}.png')
    shutil.copy(proj / 'renders' / f'{room}_photo.png', mv / f'{room}_v0_photo.png')
    jobs += [(room, k) for k in range(1, 10) if (mv / f'{room}_v{k}_3d.jpg').exists()]
with ThreadPoolExecutor(3) as ex:
    for res in ex.map(lambda j: one(*j), jobs): print(res, flush=True)
