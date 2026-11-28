#!/usr/bin/env python3
"""Turn room photos into walkable Gaussian-splat worlds with the World Labs World API.

Key: WORLDLABS_API_KEY in production-house/.secrets/worldlabs.env (or the environment).
Usage: python3 worldlabs.py projects/<name> living master_toilet [--model marble-1.1]
Writes projects/<name>/site/worlds/<slug>.spz (500k), <slug>_collider.glb, <slug>.json (scale + ground).
Cost: about 1,580 credits ($1.26) per room on marble-1.1. Polling and upload are free.
"""
import json, os, pathlib, sys, time, urllib.request

API = 'https://api.worldlabs.ai/marble/v1'
ROOT = pathlib.Path(__file__).resolve().parent.parent

def key():
    if os.environ.get('WORLDLABS_API_KEY'): return os.environ['WORLDLABS_API_KEY']
    f = ROOT / '.secrets' / 'worldlabs.env'
    for line in f.read_text().splitlines():
        if line.startswith('WORLDLABS_API_KEY='): return line.split('=', 1)[1].strip().strip('"')
    sys.exit('no WORLDLABS_API_KEY')

K = key()

def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={'WLT-Api-Key': K, 'Content-Type': 'application/json', 'User-Agent': 'archviz/1.0'})
    with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read())

def upload(img):
    prep = call('POST', '/media-assets:prepare_upload', {'file_name': img.name[:64], 'kind': 'image', 'extension': img.suffix[1:]})
    ma = prep['media_asset']; mid = ma.get('media_asset_id') or ma.get('id')
    ui = prep['upload_info']
    req = urllib.request.Request(ui['upload_url'], method=ui.get('upload_method', 'PUT'), data=img.read_bytes(),
                                 headers=ui.get('required_headers') or {})
    urllib.request.urlopen(req, timeout=300).read()
    return mid

def fetch(url, out):
    req = urllib.request.Request(url, headers={'User-Agent': 'archviz/1.0'})
    with urllib.request.urlopen(req, timeout=600) as r: out.write_bytes(r.read())

def main():
    proj = pathlib.Path(sys.argv[1]); args = sys.argv[2:]
    model = 'marble-1.1'
    if '--model' in args: i = args.index('--model'); model = args[i + 1]; del args[i:i + 2]
    P = json.loads((proj / 'project.json').read_text())
    out = proj / 'site' / 'worlds'; out.mkdir(parents=True, exist_ok=True)
    ops = {}
    for s in args:
        img = proj / 'renders' / f'{s}_photo.png'
        mid = upload(img)
        op = call('POST', '/worlds:generate', {
            'display_name': f"{P['name']} {s}"[:64], 'model': model,
            'world_prompt': {'type': 'image', 'is_pano': False,
                             'image_prompt': {'source': 'media_asset', 'media_asset_id': mid},
                             'text_prompt': f"Photoreal interior of a luxury contemporary Indian home: the {s.replace('_', ' ')}. Keep every wall, window, piece of furniture and material exactly as in the image."}})
        ops[s] = op['operation_id']; print('started', s, ops[s], flush=True)
    total = 0
    while ops:
        time.sleep(20)
        for s, oid in list(ops.items()):
            op = call('GET', f'/operations/{oid}')
            if not op.get('done'): continue
            del ops[s]
            if op.get('error'): print('FAILED', s, op['error'], flush=True); continue
            w = op['response']; w = w.get('world', w); a = w['assets']
            fetch(a['splats']['spz_urls']['500k'], out / f'{s}.spz')
            if a.get('mesh', {}).get('collider_mesh_url'): fetch(a['mesh']['collider_mesh_url'], out / f'{s}_collider.glb')
            meta = {'world_id': w.get('world_id') or w.get('id'), 'marble_url': w.get('world_marble_url'),
                    'semantics': a['splats'].get('semantics_metadata'), 'caption': a.get('caption'),
                    'credits': (op.get('cost') or {}).get('total_credits')}
            (out / f'{s}.json').write_text(json.dumps(meta, indent=1))
            total += meta['credits'] or 0
            print('done', s, meta['credits'], 'credits', flush=True)
    print('total credits', total, f'(${total/1250:.2f})')

main()
