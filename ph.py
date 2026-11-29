#!/usr/bin/env python3
"""ph: the Production House command. Floor plan in, walkable 3D home, room photos, baked rooms, film and VR out.

  ph doctor [--fetch]        check tools; --fetch downloads the free CC0 textures and models for baking
  ph new <name>              make projects/<name>/ with an input/ folder for the plan and mood board
  ph plan <name>             AI reads input/plan.* (and moodboard.*) and writes project.json, then checks it
  ph check <name>            check project.json (walls, openings, rooms) and list problems
  ph build <name>            build the walkable tour (phone, laptop, VR) into projects/<name>/site/
  ph photos <name> [--redo]  an editorial photo of every room (Codex image generation)
  ph bake <name> [room|all]  realistic rooms: Blender builds the house, bakes the light, exports GLB
  ph film <name>             30 s film (16:9 and 9:16) from the tour and the room photos
  ph serve [port]            serve projects/ on http://127.0.0.1:<port>/
  ph publish <name>          publish the site to GitHub Pages as <github user>/<name>-tour
"""
import json, os, re, shutil, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent
PROJ = ROOT / 'projects'
TYPES = {'living', 'dining', 'kitchen', 'master', 'bedroom', 'bath', 'pooja', 'entry', 'passage', 'utility', 'outdoor', 'garage', 'study', 'other'}
OPS = {'door', 'window', 'glass', 'front', 'garage'}

def say(*a): print(*a, flush=True)
def die(msg): say('✗', msg); sys.exit(1)
def pdir(name):
    d = PROJ / name
    if not d.exists(): die(f'no project {d}. Run: ph new {name}')
    return d

def blender_bin():
    for c in (os.environ.get('PH_BLENDER'), ROOT / 'tools/Blender.app/Contents/MacOS/Blender',
              '/Applications/Blender.app/Contents/MacOS/Blender', shutil.which('blender')):
        if c and pathlib.Path(c).exists(): return str(c)

# ---------------- doctor ----------------
ASSETS_TEX = ['marble_01', 'clay_plaster', 'oak_veneer_01', 'oak_veneer_02']
ASSETS_HDRI = 'kloofendal_48d_partly_cloudy_puresky'
ASSETS_MODELS = ['mid_century_lounge_chair', 'ArmChair_01', 'coffee_table_round_01', 'modern_wooden_cabinet', 'potted_plant_04',
                 'potted_plant_02', 'brass_vase_02', 'ceramic_vase_03', 'Ottoman_01', 'Shelf_01', 'sofa_03', 'Sofa_01']

def fetch_assets():
    import urllib.request
    UA = {'User-Agent': 'ProductionHouse/1.0'}
    get = lambda u: json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA)).read())
    def dl(u, p):
        p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists() and p.stat().st_size: return
        p.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers=UA)).read())
    tex = ROOT / 'blender/tex'; mod = ROOT / 'blender/models'
    for t in ASSETS_TEX:
        f = get(f'https://api.polyhaven.com/files/{t}')
        for m in ('Diffuse', 'Rough', 'nor_gl'): u = f[m]['2k']['jpg']['url']; dl(u, tex / u.rsplit('/', 1)[1])
        say('  texture', t)
    u = get(f'https://api.polyhaven.com/files/{ASSETS_HDRI}')['hdri']['2k']['hdr']['url']; dl(u, tex / u.rsplit('/', 1)[1]); say('  sky', ASSETS_HDRI)
    for m in ASSETS_MODELS:
        g = get(f'https://api.polyhaven.com/files/{m}')['gltf']['1k']['gltf']
        dl(g['url'], mod / m / g['url'].rsplit('/', 1)[1])
        for rel, v in g.get('include', {}).items(): dl(v['url'], mod / m / rel)
        say('  model', m)

def doctor(args):
    ok = True
    for tool, why in (('python3', 'everything'), ('node', 'title cards, WebP photos'), ('ffmpeg', 'film'), ('codex', 'plan reading, room photos'), ('gh', 'publish')):
        p = shutil.which(tool); say(('✓' if p else '✗'), f'{tool:8}', p or f'missing (needed for {why})'); ok &= bool(p) or tool in ('gh',)
    b = blender_bin(); say(('✓' if b else '✗'), 'blender ', b or 'missing (needed for ph bake). Install Blender 4+ or set PH_BLENDER')
    say(('✓' if (ROOT / 'node_modules/sharp').exists() else '✗'), 'sharp   ', 'ok' if (ROOT / 'node_modules/sharp').exists() else 'run: npm install')
    have = (ROOT / 'blender/tex/marble_01_diff_2k.jpg').exists() and (ROOT / 'blender/models/potted_plant_04').exists()
    say(('✓' if have else '✗'), 'assets  ', 'CC0 textures and models present' if have else 'run: ph doctor --fetch')
    if '--fetch' in args: say('fetching Poly Haven CC0 assets…'); fetch_assets(); say('✓ assets ready')

# ---------------- new / check ----------------
def new(args):
    if not args: die('usage: ph new <name>')
    d = PROJ / args[0]; (d / 'input').mkdir(parents=True, exist_ok=True)
    say(f'✓ {d}\n  1. put the floor plan in {d}/input/plan.png (or .jpg/.pdf page as image)\n  2. optional: input/moodboard.png and input/brief.txt\n  3. run: ph plan {args[0]}')

def check_project(P):
    errs, warn = [], []
    for k in ('name', 'walls', 'rooms'):
        if k not in P: errs.append(f'missing "{k}"')
    if errs: return errs, warn
    xs = [v for w in P['walls'] for v in (w['a'][0], w['a'][2])]; zs = [v for w in P['walls'] for v in (w['a'][1], w['a'][3])]
    bx = (min(xs), min(zs), max(xs), max(zs))
    for i, w in enumerate(P['walls']):
        a = w.get('a', [])
        if len(a) != 4: errs.append(f'wall {i}: "a" needs 4 numbers'); continue
        x1, z1, x2, z2 = a
        if x1 != x2 and z1 != z2: errs.append(f'wall {i}: not straight east-west or north-south {a}')
        if (x1 == x2 and z2 < z1) or (z1 == z2 and x2 < x1): errs.append(f'wall {i}: must run west→east or north→south {a}')
        L = abs(x2 - x1) + abs(z2 - z1); last = 0
        for o in sorted(w.get('ops', []), key=lambda o: o['s']):
            if o.get('t') not in OPS: errs.append(f'wall {i}: unknown opening type {o.get("t")}')
            if not (0 <= o['s'] < o['e'] <= L + 1e-6): errs.append(f'wall {i}: opening {o["s"]}–{o["e"]} outside wall length {L}')
            if o['s'] < last - 1e-6: errs.append(f'wall {i}: openings overlap at {o["s"]}')
            last = o['e']
            if o['e'] - o['s'] < 2: warn.append(f'wall {i}: opening {o["s"]}–{o["e"]} narrower than 2 ft')
    for r in P['rooms']:
        x0, z0, x1, z1 = r['r']
        if r.get('type') not in TYPES: errs.append(f'room {r.get("name")}: type must be one of {sorted(TYPES)}')
        if x1 <= x0 or z1 <= z0: errs.append(f'room {r["name"]}: r must be [x0,z0,x1,z1] with x1>x0, z1>z0')
        if not r.get('outdoor') and (x0 < bx[0] - .5 or z0 < bx[1] - .5 or x1 > bx[2] + .5 or z1 > bx[3] + .5): errs.append(f'room {r["name"]}: outside the walls {bx}')
        if (x1 - x0) * (z1 - z0) < 20 and r.get('type') not in ('pooja', 'utility', 'bath', 'passage'): warn.append(f'room {r["name"]}: very small ({(x1-x0)*(z1-z0):.0f} sq ft)')
    doors = sum(1 for w in P['walls'] for o in w.get('ops', []) if o['t'] in ('door', 'front'))
    if not any(o['t'] == 'front' for w in P['walls'] for o in w.get('ops', [])): warn.append('no front door ("t":"front")')
    if doors < len([r for r in P['rooms'] if not r.get('outdoor')]) - 3: warn.append(f'only {doors} doors for {len(P["rooms"])} rooms: some rooms may be closed')
    return errs, warn

def check(args):
    d = pdir(args[0]); P = json.loads((d / 'project.json').read_text())
    errs, warn = check_project(P)
    for e in errs: say('✗', e)
    for w in warn: say('!', w)
    say('✓ project.json looks right' if not errs else f'{len(errs)} problem(s)'); return not errs

# ---------------- plan (AI reads the drawing) ----------------
PLAN_PROMPT = """You are an architect's assistant. Read the attached floor plan{mb} and write ONE file named project.json in the current directory, describing the plan for a 3D walkthrough. Do not write anything else.

Coordinates are in FEET. x runs east (left to right on the plan), z runs south (top to bottom). The north-west outer corner of the building is (0,0).
Use the written dimensions on the plan; plans are often not drawn to scale. Keep rooms tiling without gaps. If something is unclear, make a sensible Indian residential assumption and write it in source.note.

Schema and rules:
{schema}

Extra rules:
- One wall entry per straight wall line, running west→east (z1 = z2, x2 > x1) or north→south (x1 = x2, z2 > z1). Include every exterior and interior wall.
- Openings "ops" are offsets in feet from the wall start: door (interior door), window (sill 3 ft), glass (floor-to-ceiling), front (main entrance), garage. Use "slide": true for wide openings without a door leaf.
- Every room: name, type (living, dining, kitchen, master, bedroom, bath, pooja, entry, passage, utility, outdoor, garage, study, other), r [x0,z0,x1,z1], floor (stone, wood, tile, deck, concrete), ceil (white, slat, grey). Verandahs, balconies, decks and patios get "outdoor": true and may sit outside the walls.
- Living and dining get "ceil": "slat" unless the plan says otherwise. Bedrooms get "floor": "wood". Baths and utility get "tile".
- Fill name, eyebrow (e.g. "3 BHK villa · 60′ × 44′ · Indian contemporary"), specs (4–5 short strings), blurb (one sentence), source {{plan, moodboard, note}}, style {{region, palette (6–8 "#hex name" strings), photo_extra (one sentence of materials, colours and objects from the mood board)}}.
{brief}
Save project.json, then reply with just: done"""

def plan(args):
    if not args: die('usage: ph plan <name>')
    d = pdir(args[0]); inp = d / 'input'
    plan_img = next((p for p in sorted(inp.glob('plan.*')) if p.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp')), None)
    if not plan_img: die(f'put the floor plan image at {inp}/plan.png')
    mb = next((p for p in sorted(inp.glob('moodboard.*')) if p.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp')), None)
    brief = (inp / 'brief.txt').read_text().strip() if (inp / 'brief.txt').exists() else ''
    schema = (ROOT / 'skills/architect-tour/references/schema.md').read_text()
    prompt = PLAN_PROMPT.format(mb=' and the attached mood board' if mb else '', schema=schema,
                                brief=f'- Client brief: {brief}' if brief else '')
    imgs = ','.join(str(p) for p in (plan_img, mb) if p)
    for attempt in (1, 2):
        say(f'reading the plan with Codex (attempt {attempt})…')
        subprocess.run(['codex', 'exec', '--skip-git-repo-check', '-s', 'workspace-write', '-C', str(d), f'--image={imgs}', '-'],
                       input=prompt, text=True, capture_output=True)
        f = d / 'project.json'
        if not f.exists(): say('✗ no project.json written'); continue
        try: P = json.loads(f.read_text())
        except Exception as e: prompt += f'\n\nYour last project.json was not valid JSON ({e}). Write it again.'; continue
        P.setdefault('source', {}); P['source'].setdefault('plan', f'input/{plan_img.name}')
        if mb: P['source'].setdefault('moodboard', f'input/{mb.name}')
        f.write_text(json.dumps(P, indent=1))
        errs, warn = check_project(P)
        if not errs:
            for w in warn: say('!', w)
            say(f'✓ project.json: {len(P["walls"])} walls, {len(P["rooms"])} rooms. Next: ph build {args[0]}'); return
        say('✗ problems:', *errs, sep='\n  ')
        prompt += '\n\nThe project.json you wrote has these problems. Fix them and write it again:\n- ' + '\n- '.join(errs)
    die('could not get a valid project.json. Edit it by hand (see skills/architect-tour/references/schema.md) and run ph check')

# ---------------- build / photos / bake / serve / publish ----------------
def run(cmd, **kw):
    say('$', ' '.join(map(str, cmd))); r = subprocess.run(list(map(str, cmd)), cwd=ROOT, **kw)
    if r.returncode: die(f'step failed ({r.returncode})')

def build(args): d = pdir(args[0]); check([args[0]]) or die('fix project.json first'); run([sys.executable, 'build.py', d])
def photos(args): d = pdir(args[0]); run([sys.executable, 'photos.py', d, *args[1:]]); run(['node', 'tools/towebp.mjs', d / 'renders', d / 'site/photos'])

CHROME = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium', shutil.which('google-chrome') or '', shutil.which('chromium') or '']

def export_house(d):
    """Open the built tour in headless Chrome with ?export=1; it posts the auto-furnished house as blender/house.glb."""
    import time, http.server, threading
    out = d / 'blender' / 'house.glb'; out.parent.mkdir(exist_ok=True)
    if out.exists(): out.unlink()
    ch = next((c for c in CHROME if c and pathlib.Path(c).exists()), None) or die('Chrome or Chromium is needed to export the furnished house')
    srv = subprocess.Popen([sys.executable, str(ROOT / 'tools/mv_server.py'), str(out.parent), '8768'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    web = subprocess.Popen([sys.executable, '-m', 'http.server', '8791', '--bind', '127.0.0.1'], cwd=d / 'site', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    br = subprocess.Popen([ch, '--headless=new', '--use-angle=metal', '--enable-unsafe-swiftshader', f'--user-data-dir={d / ".chrome"}',
                           '--window-size=1280,800', 'http://127.0.0.1:8791/index.html?export=1'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    say('exporting the furnished house (headless Chrome)…')
    for _ in range(90):
        if out.exists() and out.stat().st_size > 1000: break
        time.sleep(2)
    for p in (br, web, srv): p.terminate()
    shutil.rmtree(d / '.chrome', ignore_errors=True)
    if not out.exists(): die('export failed: open the tour with ?export=1 in Chrome to see the error')
    say(f'✓ house.glb {out.stat().st_size // 1_000_000} MB')

def bake(args):
    d = pdir(args[0]); room = args[1] if len(args) > 1 else 'all'; B = blender_bin() or die('Blender not found (ph doctor)')
    P = json.loads((d / 'project.json').read_text())
    rooms = [r['name'].lower().replace(' ', '_') for r in P['rooms'] if not r.get('outdoor')] if room == 'all' else [room]
    (d / 'blender').mkdir(exist_ok=True); (d / 'site/worlds').mkdir(parents=True, exist_ok=True)
    export_house(d)
    for slug in rooms:
        blend = d / 'blender' / f'{slug}.blend'
        run([B, '-b', '-P', 'blender/build_room.py', '--', d, slug, '--save', blend])
        run([B, '-b', blend, '-P', 'blender/bake_room.py', '--', d, slug, d / 'site/worlds' / f'{slug}_baked.glb', '--size', 4096, '--ctx', 2048, '--samples', 160])
    run([sys.executable, 'build.py', d])

def serve(args):
    port = args[0] if args else '8780'; say(f'open http://127.0.0.1:{port}/'); os.chdir(PROJ); os.execvp(sys.executable, [sys.executable, '-m', 'http.server', port, '--bind', '127.0.0.1'])

def publish(args):
    d = pdir(args[0]); site = d / 'site'; repo = f'{args[0]}-tour'
    user = subprocess.run(['gh', 'api', 'user', '--jq', '.login'], capture_output=True, text=True).stdout.strip() or die('gh is not logged in (gh auth login)')
    tmp = d / '.publish'; shutil.rmtree(tmp, ignore_errors=True); shutil.copytree(site, tmp, ignore=shutil.ignore_patterns('_*.html', '*.ply', '*_floor.png', '*_shell.png', '*_furniture.png', '*_context.png'))
    (tmp / '.nojekyll').touch()
    g = lambda *a: subprocess.run(['git', *a], cwd=tmp, check=True)
    g('init', '-q', '-b', 'main'); g('add', '-A'); g('-c', 'user.name=Production House', '-c', f'user.email={user}@users.noreply.github.com', 'commit', '-qm', 'publish tour')
    exists = subprocess.run(['gh', 'repo', 'view', f'{user}/{repo}'], capture_output=True).returncode == 0
    if exists: g('remote', 'add', 'origin', f'https://github.com/{user}/{repo}.git'); g('push', '-q', '-f', 'origin', 'main')
    else:
        subprocess.run(['gh', 'repo', 'create', repo, '--public', '--source', '.', '--push'], cwd=tmp, check=True)
        subprocess.run(['gh', 'api', '-X', 'POST', f'repos/{user}/{repo}/pages', '-f', 'source[branch]=main', '-f', 'source[path]=/'], capture_output=True)
    shutil.rmtree(tmp, ignore_errors=True); say(f'✓ https://{user.lower()}.github.io/{repo}/  (live in about a minute)')

def film(args):
    """30 s film: headless Chrome renders the rise and a move into each room on a fixed clock, then cut_film.py joins them."""
    import time
    d = pdir(args[0]); P = json.loads((d / 'project.json').read_text())
    order = ['outdoor', 'entry', 'living', 'dining', 'kitchen', 'pooja', 'master', 'bedroom', 'bath']
    rooms = [r for t in order for r in P['rooms'] if r.get('type') == t and (d / 'renders' / f"{r['name'].lower().replace(' ', '_')}_photo.png").exists()]
    slugs = list(dict.fromkeys(r['name'].lower().replace(' ', '_') for r in rooms))[:7] or die('make room photos first: ph photos ' + args[0])
    run([sys.executable, 'film.py', d]); fr = d / 'film' / 'frames'; shutil.rmtree(fr, ignore_errors=True); fr.mkdir(parents=True)
    ch = next((c for c in CHROME if c and pathlib.Path(c).exists()), None) or die('Chrome is needed for the film')
    srv = subprocess.Popen([sys.executable, str(ROOT / 'tools/capture_server.py'), str(fr), '8767'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    web = subprocess.Popen([sys.executable, '-m', 'http.server', '8792', '--bind', '127.0.0.1'], cwd=d / 'site', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); say(f'rendering film frames for {", ".join(slugs)} (headless Chrome)…')
    br = subprocess.Popen([ch, '--headless=new', '--use-angle=metal', '--enable-unsafe-swiftshader', f'--user-data-dir={d / ".chrome"}', '--window-size=1800,1200',
                           f'http://127.0.0.1:8792/_film.html?auto={",".join(slugs)}'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(600):
        if (fr / 'done.jpg').exists(): break
        time.sleep(2)
    for p in (br, web, srv): p.terminate()
    shutil.rmtree(d / '.chrome', ignore_errors=True); (fr / 'done.jpg').unlink(missing_ok=True)
    run([sys.executable, 'cut_film.py', d, *slugs])

CMDS = dict(film=film, doctor=doctor, new=new, plan=plan, check=check, build=build, photos=photos, bake=bake, serve=serve, publish=publish)
if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS: say(__doc__); sys.exit(0)
    CMDS[sys.argv[1]](sys.argv[2:])
