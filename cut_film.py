#!/usr/bin/env python3
"""Cut a 30 s film from captured 3D frames + room photos.

Each room: 3D move (frames/<slug>_NNNN.jpg) -> dissolve -> photo with slow push-in + title.
Opens with the plan rising into the house (frames/rise_NNNN.jpg), ends on a card.
Usage: python3 cut_film.py projects/<name> slug1 slug2 ...   (writes film/<name>_16x9.mp4 and _9x16.mp4)
"""
import json, pathlib, subprocess, sys

proj = pathlib.Path(sys.argv[1]); slugs = sys.argv[2:]
P = json.loads((proj / 'project.json').read_text())
film = proj / 'film'; fr = film / 'frames'; seg = film / 'seg'; seg.mkdir(exist_ok=True)
SERIF = '/System/Library/Fonts/Supplemental/Didot.ttc'
SANS = '/System/Library/Fonts/Supplemental/Futura.ttc'
SFX = proj / 'site' / 'sfx'
FPS, W, H = 30, 1920, 1080
names = {r['name'].lower().replace(' ', '_'): r for r in P['rooms']}

def run(args):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *args], check=True)

def esc(s):
    return s.replace('\\', '\\\\').replace(':', '\\:').replace("'", "’")

def dims(r):
    x0, z0, x1, z1 = r['r']; return f"{round(x1-x0)}′ × {round(z1-z0)}′"

CROP3D = f"crop=iw:iw*9/16,scale={W}:{H}:flags=lanczos,setsar=1"
ENC = ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', '-r', str(FPS)]

import os
GL = str(pathlib.Path(__file__).resolve().parent)   # repo root; run `npm install` once for sharp
tdir = (film / 'titles').resolve(); tdir.mkdir(exist_ok=True)
spec = [{'out': str(tdir / 'open.png'), 'w': W, 'h': H, 'items': [
          {'text': P['name'].upper(), 'x': W/2, 'y': H*0.46, 'size': 104, 'font': 'Didot', 'color': '#fff', 'anchor': 'middle', 'spacing': 14},
          {'text': P['eyebrow'], 'x': W/2, 'y': H*0.46+80, 'size': 30, 'font': 'Futura', 'color': '#fff', 'anchor': 'middle', 'spacing': 2}]},
        {'out': str(tdir / 'end.png'), 'w': W, 'h': H, 'bg': '#1d1a16', 'shadow': 0, 'items': [
          {'text': P['name'], 'x': W/2, 'y': H*0.46, 'size': 92, 'font': 'Didot', 'color': '#f1ece2', 'anchor': 'middle'},
          {'text': 'WALKTHROUGH  ·  ROOM PHOTOS  ·  FILM', 'x': W/2, 'y': H*0.46+76, 'size': 24, 'font': 'Futura', 'color': '#b8893a', 'anchor': 'middle', 'spacing': 4},
          {'text': 'PRODUCTION HOUSE', 'x': W/2, 'y': H-110, 'size': 22, 'font': 'Futura', 'color': '#cfc8ba', 'anchor': 'middle', 'spacing': 6}]}]
for s in slugs:
    rm = names[s]
    spec.append({'out': str(tdir / f'{s}.png'), 'w': W, 'h': H, 'items': [
        {'text': rm['name'], 'x': 96, 'y': H-120, 'size': 68, 'font': 'Didot', 'color': '#fff'},
        {'text': dims(rm), 'x': 100, 'y': H-70, 'size': 28, 'font': 'Futura', 'color': '#f1ece2', 'spacing': 2}]})
(tdir / 'spec.json').write_text(json.dumps(spec))
subprocess.run(['node', 'tools/titles.mjs', str((tdir / 'spec.json').resolve())], cwd=GL, check=True)

def over(png, st, d=0.5):
    return ['-loop', '1', '-i', str(png)], f"format=rgba,fade=t=in:st={st}:d={d}:alpha=1"

# 1. opening: plan rises into the house, with title
i2, f2 = over(tdir / 'open.png', 0.8, 0.7)
run(['-framerate', str(FPS), '-i', str(fr / 'rise_%04d.jpg'), *i2, '-filter_complex',
     f"[0]{CROP3D},fade=t=in:st=0:d=0.4[a];[1]{f2}[t];[a][t]overlay=shortest=1,format=yuv420p[v]",
     '-map', '[v]', '-t', '4', *ENC, str(seg / '00_rise.mp4')])

# 2. rooms
for k, s in enumerate(slugs, 1):
    photo = proj / 'renders' / f'{s}_photo.png'
    i3, f3 = over(tdir / f'{s}.png', 1.4)
    fc = (f"[0]{CROP3D},tpad=stop_mode=clone:stop_duration=0.3,format=yuv420p[a];"
          f"[1]crop=iw:iw*9/16,scale=7680:-1,zoompan=z='1+0.0009*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
          f"d=75:s={W}x{H}:fps={FPS},setsar=1,format=yuv420p[b];"
          f"[a][b]xfade=transition=fade:duration=0.6:offset=1.0[x];[2]{f3}[t];[x][t]overlay=shortest=1,format=yuv420p[v]")
    run(['-framerate', str(FPS), '-i', str(fr / f'{s}_%04d.jpg'), '-loop', '1', '-t', '2.5', '-i', str(photo), *i3,
         '-filter_complex', fc, '-map', '[v]', '-t', '3.5', *ENC, str(seg / f'{k:02d}_{s}.mp4')])

# 3. end card
run(['-loop', '1', '-t', '1.5', '-framerate', str(FPS), '-i', str(tdir / 'end.png'), '-vf', 'fade=t=in:st=0:d=0.4,format=yuv420p', *ENC, str(seg / '99_end.mp4')])

# 4. join + sound
parts = sorted(seg.glob('*.mp4'))
(seg / 'list.txt').write_text(''.join(f"file '{p.name}'\n" for p in parts))
silent = film / '_silent.mp4'
run(['-f', 'concat', '-safe', '0', '-i', str(seg / 'list.txt'), '-c', 'copy', str(silent)])
dur = 4 + 3.5 * len(slugs) + 1.5
cuts = [4 + 3.5 * i for i in range(len(slugs))] + [dur - 1.5]
ins = ['-i', str(SFX / 'amb_garden.mp3'), '-i', str(SFX / 'amb_room.mp3')]
fc = [f"[1]aloop=-1:size=2e9,atrim=0:{dur},volume=0.55,afade=t=out:st={dur-1.2}:d=1.2[g]",
      f"[2]aloop=-1:size=2e9,atrim=0:{dur},volume='if(gte(t,4),0.5,0)':eval=frame,afade=t=out:st={dur-1.2}:d=1.2[r]"]
mix = ['[g]', '[r]']
for j, t in enumerate(cuts):
    ins += ['-i', str(SFX / 'whoosh_soft.mp3')]
    fc.append(f"[{3+j}]volume=0.45,adelay={int((t-0.15)*1000)}:all=1[w{j}]"); mix.append(f'[w{j}]')
if 'pooja' in slugs:
    ins += ['-i', str(SFX / 'bell.mp3')]
    fc.append(f"[{3+len(cuts)}]volume=0.5,adelay={int((cuts[slugs.index('pooja')]+1.2)*1000)}:all=1[bell]"); mix.append('[bell]')
fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0,alimiter=limit=0.9,atrim=0:{dur}[aout]")
out16 = film / f"{proj.name}_16x9.mp4"
run(['-i', str(silent), *ins, '-filter_complex', ';'.join(fc), '-map', '0:v', '-map', '[aout]',
     '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', str(out16)])

# 5. vertical 9:16 for reels: centre crop with a slow pan
out9 = film / f"{proj.name}_9x16.mp4"
run(['-i', str(out16), '-vf', "crop=608:1080:x='(iw-608)/2+sin(t*0.35)*180',scale=1080:1920:flags=lanczos,setsar=1",
     '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-c:a', 'copy', str(out9)])
silent.unlink()
print(out16, out9, f'{dur:.1f}s')
