#!/usr/bin/env python3
"""Build a walkable tour for one project.

    python3 build.py projects/<name>

Reads projects/<name>/project.json (plan + style), assembles engine/base.html (the Linden engine)
with the auto-furnisher, and writes projects/<name>/site/index.html plus models/ and sfx/.
"""
import json, re, shutil, sys, html
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENG = ROOT / 'engine'
ASSETS = ROOT / 'assets'          # shared models (Poly Haven, CC0) and sound effects

def cut(s, start, end=None):
    i = s.index(start)
    j = s.index(end, i) if end else len(s)
    return s[i:j]

def sub1(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:90])
    return s.replace(a, b)

def build(pdir: Path):
    P = json.loads((pdir / 'project.json').read_text())
    walls = P['walls']; rooms = P['rooms']
    xs = [v for w in walls for v in (w['a'][0], w['a'][2])]; zs = [v for w in walls for v in (w['a'][1], w['a'][3])]
    bbox = [min(xs), min(zs), max(xs), max(zs)]
    base = (ENG / 'base.html').read_text()

    # ---------- head: page, intro card, labels ----------
    head = base[:base.index('<script type="importmap">')]
    name = html.escape(P['name'])
    head = sub1(head, '<title>The Linden Walkthrough</title>', f'<title>{name} Walkthrough</title>')
    head = head.replace('The Linden', name)
    card = re.search(r'<div class="card panel">(.*?)<div class="row">', head, re.S)
    specs = ''.join(f'<span class="spec">{html.escape(s)}</span>' for s in P.get('specs', []))
    card_html = (f'\n    <div class="eyebrow">{html.escape(P.get("eyebrow",""))}</div>\n    <h1>{name}</h1>\n'
                 f'    <div class="specs">{specs}</div>\n    <p>{html.escape(P.get("blurb",""))}</p>\n    ')
    head = head[:card.start(1)] + card_html + head[card.end(1):]

    # ---------- script parts from the engine ----------
    js1 = cut(base, '<script type="importmap">', '/* ---------- The plan')
    project = (
        f"/* ---------- project data (from project.json) ---------- */\n"
        f"const PROJECT = {json.dumps(P)};\n"
        f"const WALLS = PROJECT.walls, ROOMS = PROJECT.rooms, POOL = PROJECT.pool || null;\n"
        f"const BB = {json.dumps(bbox)};\n"
        "CENTER.set((BB[0]+BB[2])/2, 0, (BB[1]+BB[3])/2);\n"
        "function area(r){return (r[2]-r[0])*(r[3]-r[1])}\n"
        "const BY_AREA = ROOMS.map((r,i)=>({r,i})).sort((a,b)=>area(a.r.r)-area(b.r.r));\n"
        "function roomAt(x,z){const f=BY_AREA.find(({r})=>x>=r.r[0]&&x<=r.r[2]&&z>=r.r[1]&&z<=r.r[3]);return f?f.i:-1}\n"
        "function dims(r){return `${Math.round(r[2]-r[0])}′ × ${Math.round(r[3]-r[1])}′`}\n")
    js2 = cut(base, '/* ---------- renderer', '/* ---------- floors, ceilings')
    # builders can work inside a local frame (CUR) for rotated furniture
    js2 = sub1(js2, "  (o.parent||scene).add(m);\n  if(o.collide && !o.parent)", "  (o.parent||CUR||scene).add(m);\n  if(o.collide && !o.parent && !CUR)")
    js2 = sub1(js2, "  (o.parent||scene).add(m); return m;\n}", "  (o.parent||CUR||scene).add(m); return m;\n}")
    js2 = sub1(js2, "if(TAG)g.userData.tag=TAG;scene.add(g);return g}", "if(TAG)g.userData.tag=TAG;(CUR||scene).add(g);return g}")
    js2 = sub1(js2, "m.position.set((x0+x1)/2, y, (z0+z1)/2); m.receiveShadow = !down;\n  scene.add(m); return m;", "m.position.set((x0+x1)/2, y, (z0+z1)/2); m.receiveShadow = !down;\n  (CUR||scene).add(m); return m;")
    js2 = sub1(js2, "m.position.set(x,.03,z); m.renderOrder=1; scene.add(m); }", "m.position.set(x,.03,z); m.renderOrder=1; (CUR||scene).add(m); }")
    floors = cut(base, '/* ---------- floors, ceilings', 'const roof = box(')
    floors = sub1(floors, "const FLOOR = {wood:TEX.wood, stone:TEX.stone, tile:TEX.tile, concrete:TEX.concrete};", "const FLOOR = {wood:TEX.herring, stone:TEX.marbleWarm, tile:TEX.limestone, concrete:TEX.concrete, deck:TEX.deck};")
    # polished marble and oiled teak catch the light; limestone stays honed
    floors = sub1(floors, "roughness:rm.floor==='tile'?.3:rm.floor==='wood'?.55:.8", "roughness:rm.floor==='stone'?.24:rm.floor==='wood'?.42:rm.floor==='tile'?.5:.8, envMapIntensity:rm.floor==='stone'?.45:.4")
    floors = sub1(floors, "const t=rep(FLOOR[rm.floor],(c-a)/8,(d-b)/8);", "const sc=rm.floor==='stone'?10:rm.floor==='wood'?9:8; const t=rep(FLOOR[rm.floor],(c-a)/sc,(d-b)/sc);")
    floors = (ENG / '_floors.js').read_text() + '\n' + floors
    exterior = (ENG / '_exterior.js').read_text()
    helpers = cut(base, '/* ---------- furniture', '// Great room')
    helpers = sub1(helpers, "a.userData.tag=TAG; scene.add(a);", "a.userData.tag=TAG; (CUR||scene).add(a);")
    helpers = sub1(helpers, "b.userData.tag=TAG; scene.add(b); }\nfunction bed", "b.userData.tag=TAG; (CUR||scene).add(b); }\nfunction bed")
    helpers = sub1(helpers, "b.position.set(x,6.35,z); b.userData.tag=TAG; scene.add(b); }", "b.position.set(x,6.35,z); b.userData.tag=TAG; (CUR||scene).add(b); }")
    baserun = cut(base, 'function baseRun(', '// fridge (french doors')
    indian = cut(base, '/* ---------- Indian palette', '/* ---------- Indian dressing')
    indian = sub1(indian, "g.position.set(x,H-.02,z); scene.add(g);", "g.position.set(x,H-.02,z); (CUR||scene).add(g);")
    furnish = (ENG / '_furnish.js').read_text()
    tail = cut(base, '/* ---------- light + sky')
    # generic plan bounds, pool, mandir bell, walk limits, orbit size, model loader, missing photos
    tail = sub1(tail, "pitch=-.06;", "pitch=s[4]??-.06;")
    tail = sub1(tail, "const PB={x0:-2,z0:-2,x1:58,z1:59};", "const PB={x0:BB[0]-2,z0:BB[1]-2,x1:BB[2]+2,z1:Math.max(BB[3],POOL?POOL[3]:BB[3])+2};")
    tail = sub1(tail, "  rect(ROOMS[5].r,'rgba(16,19,22,1)'); rect(ROOMS[5].r, curRoom===5&&mode==='walk'?'rgba(242,179,61,.24)':'rgba(255,255,255,.045)');\n", "")
    tail = sub1(tail, "  rect(POOL,'rgba(70,165,205,.6)');", "  if(POOL) rect(POOL,'rgba(70,165,205,.6)');")
    tail = sub1(tail, "const dm=Math.hypot(pos.x-21.9,pos.y-10.9);", "const dm=MANDIR?Math.hypot(pos.x-MANDIR[0],pos.y-MANDIR[1]):99;")
    tail = sub1(tail, "pos.x=Math.max(-40,Math.min(96,pos.x)); pos.y=Math.max(-45,Math.min(90,pos.y));", "pos.x=Math.max(BB[0]-40,Math.min(BB[2]+40,pos.x)); pos.y=Math.max(BB[1]-40,Math.min(BB[3]+40,pos.y));")
    tail = sub1(tail, "const orbit={theta:-.65, h:62, r:78, last:0};", "const SZ=Math.hypot(BB[2]-BB[0],BB[3]-BB[1]); const orbit={theta:-.65, h:Math.max(62,SZ*.9), r:Math.max(78,SZ*1.12), last:0};")
    tail = sub1(tail, "  img.src=`photos/", "  img.onerror=()=>{ $('#photoTitle').textContent=ROOMS[photoIdx].name+' · photo not made yet'; };\n  img.src=`photos/")
    # VR: one animation loop for screen and headset; plain render while in a headset (post FX do not run in XR)
    tail = sub1(tail, "  if(mode==='walk') walk(dt); else dollCam(dt,now);", "  if(renderer.xr.isPresenting) vrStep(dt); else if(mode==='walk') walk(dt); else dollCam(dt,now);")
    tail = sub1(tail, "  if(composer) composer.render(dt); else renderer.render(scene,camera);", "  if(composer&&!renderer.xr.isPresenting) composer.render(dt); else renderer.render(scene,camera);")
    tail = sub1(tail, "  requestAnimationFrame(frame);\n}", "}")
    i = tail.rfind("requestAnimationFrame(frame);")
    worlds = pdir / 'site' / 'worlds'
    if (worlds / 'house.glb').exists(): shutil.copy(ENG / 'house.html', pdir / 'site' / 'house.html')
    if (worlds / 'house.glb').exists() and (pdir / 'walk.json').exists(): shutil.copy(pdir / 'walk.json', worlds / 'walk.json')   # the guided walk path
    baked = ['__house__'] if (worlds / 'house.glb').exists() else (sorted(p.name[:-10] for p in worlds.glob('*_baked.glb')) if worlds.exists() else [])
    if baked:
        names = {r['name'].lower().replace(' ', '_'): r['name'] for r in rooms}
        shutil.copy(ENG / 'baked.html', pdir / 'site' / 'baked.html')
        (worlds / 'index.json').write_text(json.dumps({'name': P['name'], 'rooms': [{'slug': b, 'name': names.get(b, b)} for b in baked]}))
    tail = tail[:i] + (ENG / '_vr.js').read_text() + f"\nconst BAKED={json.dumps(baked)};\n" + (ENG / '_baked.js').read_text() + '\n' + (ENG / '_export.js').read_text() + "\nrenderer.setAnimationLoop(frame);" + tail[i + len("requestAnimationFrame(frame);"):]
    models = cut(tail, 'const PLACE = [', '/* ---------- ambient occlusion')
    loader = ("function hideTag(tag){ if(!tag) return; scene.traverse(o=>{ if(o.userData.tag===tag) o.visible=false; }); }\n"
              "MODEL_JOBS.forEach(([tag,name,parent,x,y,z,r,sc])=>model(name).then(src=>{ const o=src.clone(); o.scale.setScalar(FT*sc); o.position.set(x,y,z); o.rotation.y=r; (parent||rise).add(o); hideTag(tag); }).catch(e=>console.warn('model',name,e)));\n\n")
    tail = tail.replace(models, loader)
    js = '\n'.join([js1, project, js2, floors, exterior, helpers, baserun, indian, furnish, tail])
    js = js.replace("const CENTER = new THREE.Vector3(28, 0, 27);", "const CENTER = new THREE.Vector3(28, 0, 27);\nlet CUR=null;")
    furnish_fix = "let CUR=null, TAGN=0;"
    js = js.replace(furnish_fix, "let TAGN=0;")

    out = pdir / 'site'; out.mkdir(exist_ok=True)
    (out / 'index.html').write_text(head + js)
    for d in ('models', 'sfx'):
        if not (out / d).exists(): shutil.copytree(ASSETS / d, out / d)
    print('built', out / 'index.html', f"{len(head+js)//1024} KB, {len(rooms)} rooms, bbox {bbox}")

if __name__ == '__main__':
    build(ROOT / sys.argv[1])
