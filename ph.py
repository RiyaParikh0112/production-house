#!/usr/bin/env python3
"""ph: the Production House command. Floor plan in, walkable 3D home, room photos, baked rooms, film and VR out.

  ph doctor [--fetch]        check tools; --fetch downloads the free CC0 textures and models for baking
  ph new <name>              make projects/<name>/ with an input/ folder for the plan and mood board
  ph plan <name>             AI reads input/plan.* (and moodboard.*) and writes project.json, then checks it
  ph check <name>            check project.json (walls, openings, rooms) and list problems
  ph build <name>            build the walkable tour (phone, laptop, VR) into projects/<name>/site/
  ph photos <name> [--redo]  an editorial photo of every room (Codex image generation)
  ph bake <name>             realistic walkthrough of the whole house (one lightmap bake, ~3-4 min)
  ph film <name>             30 s film (16:9 and 9:16) from the tour and the room photos
  ph advise <name> [--ai]    architect review: NBC 2016 sizes, window ratios, daylight factor, ventilation (+ AI recommendations)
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
ASSETS_TEX = ['marble_01', 'clay_plaster', 'oak_veneer_01', 'oak_veneer_02', 'teak_veneer', 'walnut_veneer', 'wool_boucle', 'rough_linen',
              'velour_velvet', 'herringbone_parquet', 'terrazzo_tiles', 'marble_tiles']
ASSETS_HDRI = 'kloofendal_48d_partly_cloudy_puresky'
ASSETS_MODELS = ['mid_century_lounge_chair', 'ArmChair_01', 'coffee_table_round_01', 'modern_wooden_cabinet', 'potted_plant_04',
                 'potted_plant_02', 'potted_plant_01', 'brass_vase_02', 'ceramic_vase_03', 'Ottoman_01', 'Shelf_01', 'sofa_03', 'Sofa_01',
                 'ceiling_fan', 'brass_diya_lantern', 'dining_chair_02', 'desk_lamp_arm_01', 'modern_coffee_table_01', 'bar_chair_round_01', 'outdoor_table_chair_set_01']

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
    subprocess.run([sys.executable, str(ROOT / 'build.py'), str(d)], check=True, capture_output=True)   # the page must carry the current engine
    out = d / 'blender' / 'house.glb'; out.parent.mkdir(exist_ok=True)
    if out.exists(): out.unlink()
    ch = next((c for c in CHROME if c and pathlib.Path(c).exists()), None) or die('Chrome or Chromium is needed to export the furnished house')
    import socket
    def port():
        with socket.socket() as so: so.bind(('127.0.0.1', 0)); return so.getsockname()[1]
    cap, webp = port(), port()
    srv = subprocess.Popen([sys.executable, str(ROOT / 'tools/mv_server.py'), str(out.parent), str(cap)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    web = subprocess.Popen([sys.executable, '-m', 'http.server', str(webp), '--bind', '127.0.0.1'], cwd=d / 'site', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    br = subprocess.Popen([ch, '--headless=new', '--use-angle=metal', '--enable-unsafe-swiftshader', f'--user-data-dir={d / ".chrome"}',
                           '--window-size=1280,800', f'http://127.0.0.1:{webp}/index.html?export={cap}'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    say('exporting the furnished house (headless Chrome)…')
    for _ in range(180):
        if out.exists() and out.stat().st_size > 1000: break
        time.sleep(2)
    for p in (br, web, srv): p.terminate()
    shutil.rmtree(d / '.chrome', ignore_errors=True)
    if not out.exists(): die('export failed: open the tour with ?export=1 in Chrome to see the error')
    say(f'✓ house.glb {out.stat().st_size // 1_000_000} MB')

def bake(args):
    """Realistic walkthrough of the whole house: export the furnished layout, build it in Blender, bake ONE lightmap
    for every room (light only, denoised), compress, and install the viewer. About 3-4 minutes per house on an M-series Mac.
    `ph bake <name> --per-room [room|all]` keeps the older per-room colour bake."""
    import time
    d = pdir(args[0]); B = blender_bin() or die('Blender not found (ph doctor)'); t0 = time.time()
    if '--per-room' in args: return bake_per_room(args)
    W_ = d / 'site' / 'worlds'; W_.mkdir(parents=True, exist_ok=True); (d / 'blender').mkdir(exist_ok=True)
    export_house(d)
    run([B, '-b', '-P', 'blender/build_room.py', '--', d, 'all', '--save', d / 'blender' / 'house.blend'])
    run([B, '-b', d / 'blender' / 'house.blend', '-P', 'blender/lightmap_house.py', '--', d, '--size', 4096, '--samples', 48])
    (W_ / 'house.glb').replace(W_ / 'house_full.glb')
    run(['npx', 'gltf-transform', 'optimize', W_ / 'house_full.glb', W_ / 'house.glb', '--compress', 'meshopt', '--texture-compress', 'webp',
         '--texture-size', '1024', '--simplify', 'false', '--prune-attributes', 'false'])
    run(['node', '-e', f"import('sharp').then(async ({{default:s}})=>{{await s('{W_ / 'house_lightmap.png'}').resize(2048).webp({{quality:88}}).toFile('{W_ / 'house_lightmap.webp'}')}})"])
    for f in ('house_full.glb', 'house_lightmap.png', 'house_lightmap_raw.png'): (W_ / f).unlink(missing_ok=True)
    if not (W_ / 'sky.jpg').exists(): shutil.copy(ROOT / 'examples/villa-aranya/site/worlds/sky.jpg', W_ / 'sky.jpg')
    run([sys.executable, 'build.py', d])
    mb = sum(f.stat().st_size for f in W_.glob('house*')) / 1e6
    say(f'✓ realistic walkthrough: {d}/site/house.html  ({mb:.1f} MB, {time.time()-t0:.0f}s)')

def bake_per_room(args):
    d = pdir(args[0]); room = next((a for a in args[1:] if not a.startswith('--')), 'all'); B = blender_bin()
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

# ---------------- advise: an architect's review using the architecture skills ----------------
M2 = 0.092903; M = 0.3048
NBC = {  # from skills/country-india (NBC 2016 Part 3/4 quick reference) and skills/accessibility-design
    'habitable_m2': 9.5, 'family_m2': 13.93, 'kitchen_m2': 5.5, 'bath_m2': 1.8, 'bath_min_dim_m': 1.2,
    'corridor_m': 1.0, 'door_internal_m': 0.85, 'door_entrance_m': 0.9, 'clear_height_m': 2.75, 'window_floor_ratio': 0.10}
HABITABLE = {'living', 'dining', 'master', 'bedroom', 'study'}

def room_windows(P, r):
    """Windows and glass doors on the room's own edges: list of (width_ft, sill_ft, head_ft, side)."""
    x0, z0, x1, z1 = r['r']; out = []
    for w in P['walls']:
        ax, az, bx, bz = w['a']
        for o in w.get('ops', []):
            if o['t'] not in ('window', 'glass'): continue
            if az == bz and az in (z0, z1):        # east-west wall on the room's north or south edge
                a, b = max(ax + o['s'], x0), min(ax + o['e'], x1)
                if b - a > .5: out.append((b - a, 3.0 if o['t'] == 'window' else 0.0, 7.5 if o['t'] == 'window' else 8.0, 'N' if az == z0 else 'S'))
            elif ax == bx and ax in (x0, x1):
                a, b = max(az + o['s'], z0), min(az + o['e'], z1)
                if b - a > .5: out.append((b - a, 3.0 if o['t'] == 'window' else 0.0, 7.5 if o['t'] == 'window' else 8.0, 'W' if ax == x0 else 'E'))
    return out

def advise(args):
    d = pdir(args[0]); P = json.loads((d / 'project.json').read_text()); H = 9.0
    calc = ROOT / 'skills/architect-calculator/scripts/daylight_calculator.py'
    rows, issues = [], []
    if H * M < NBC['clear_height_m']: issues.append(f'Ceiling {H} ft = {H*M:.2f} m clear is under NBC 2.75 m: use 9.5–10 ft.')
    for r in P['rooms']:
        if r.get('outdoor'): continue
        x0, z0, x1, z1 = r['r']; w, dd = x1 - x0, z1 - z0; a = w * dd * M2; t = r['type']; note = []
        if t in HABITABLE and a < NBC['habitable_m2']: note.append(f'under NBC 9.5 m² habitable minimum')
        if t == 'kitchen' and a < NBC['kitchen_m2']: note.append('under NBC 5.5 m² kitchen minimum')
        if t == 'bath' and (a < NBC['bath_m2'] or min(w, dd) * M < NBC['bath_min_dim_m']): note.append('under NBC 1.8 m² / 1.2 m bathroom minimum')
        if t == 'passage' and min(w, dd) * M < NBC['corridor_m']: note.append('corridor narrower than 1.0 m')
        win = room_windows(P, r); wa = sum(ww * (hd - sl) for ww, sl, hd, _ in win) * M2
        df = None
        if win and t not in ('passage', 'utility'):
            ww = sum(x[0] for x in win); sill = min(x[1] for x in win); head = max(x[2] for x in win)
            depth = dd if win[0][3] in 'NS' else w; width = w if win[0][3] in 'NS' else dd
            out = subprocess.run([sys.executable, str(calc), '--room-width', f'{width*M:.2f}', '--room-depth', f'{depth*M:.2f}', '--room-height', f'{H*M:.2f}',
                                  '--window-width', f'{min(ww, width)*M:.2f}', '--window-height', f'{(head-sill)*M:.2f}', '--window-sill-height', f'{sill*M:.2f}', '--json'],
                                 capture_output=True, text=True)
            try: df = json.loads(out.stdout)['daylight_factor_pct']
            except Exception: pass
        if t in HABITABLE | {'kitchen'}:
            if not win: note.append('no window: no daylight or cross-ventilation')
            elif wa < NBC['window_floor_ratio'] * a: note.append(f'window area {wa:.1f} m² is under 1/10 of floor ({a/10:.1f} m²)')
            if df is not None and df < 2: note.append(f'daylight factor {df:.1f}% (aim for 2%+)')
            if len({x[3] for x in win}) >= 2: note.append('cross-ventilation: windows on two sides ✓')
        if t == 'bath' and not win: note.append('no window: needs an exhaust fan or a ventilation shaft')
        rows.append((r['name'], f'{w:g}×{dd:g} ft', f'{a:.1f} m²', f'{wa:.1f} m²' if win else '—', f'{df:.1f}%' if df is not None else '—', '; '.join(note) or 'OK'))
    lines = [f'# Architect review: {P["name"]}', '', 'Checks use NBC 2016 values from `skills/country-india` and the BRE daylight method in `skills/architect-calculator`.', '',
             '| Room | Size | Area | Windows | Daylight | Notes |', '|---|---|---|---|---|---|'] + ['| ' + ' | '.join(x) + ' |' for x in rows]
    if issues: lines += ['', '## Whole house'] + [f'- {i}' for i in issues]
    rep = d / 'advice.md'; rep.write_text('\n'.join(lines) + '\n'); say('\n'.join(lines))
    if '--ai' in args:     # narrative review by Codex with the skills as context
        ctx = '\n\n'.join((ROOT / 'skills' / k / 'SKILL.md').read_text()[:12000] for k in ('country-india', 'building-programming', 'daylighting-design', 'accessibility-design'))
        prompt = (f"You are a senior Indian residential architect. Using the reference below, the plan data and the checks, append to advice.md a section "
                  f"'## Recommendations' with 3–6 concrete improvements (each: what to change, why, trade-off), plus a short Vastu note per room only if brief.txt asks for Vastu. "
                  f"Edit only advice.md.\n\nPLAN:\n{json.dumps(P)}\n\nBRIEF:\n{(d / 'input/brief.txt').read_text() if (d / 'input/brief.txt').exists() else ''}\n\nREFERENCE:\n{ctx}")
        subprocess.run(['codex', 'exec', '--skip-git-repo-check', '-s', 'workspace-write', '-C', str(d), '-'], input=prompt, text=True, capture_output=True)
        say(f'✓ recommendations added: {rep}')

CMDS = dict(advise=advise, film=film, doctor=doctor, new=new, plan=plan, check=check, build=build, photos=photos, bake=bake, serve=serve, publish=publish)
if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS: say(__doc__); sys.exit(0)
    CMDS[sys.argv[1]](sys.argv[2:])
