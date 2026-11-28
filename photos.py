#!/usr/bin/env python3
"""Room photos for a project with the room-photo-render skill.

    python3 photos.py projects/<name>          # write renders/facts.tsv and run Codex, 3 at a time

Needs renders/<room>_3d.jpg for each room (captured from the tour's start views).
"""
import json, subprocess, sys, re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

SKILL = Path(__file__).resolve().parent / 'skills/room-photo-render/scripts/codex_photo.sh'
FLOOR = {'stone': 'warm polished Botticino marble floor in large slabs with soft veining', 'wood': 'warm oiled teak herringbone floor', 'tile': 'warm honed limestone tile floor', 'deck': 'teak deck', 'concrete': 'polished concrete floor'}
WHAT = {
 'living': 'a luxurious living room: a long curved bouclé sofa, a pair of sculptural armchairs, a live-edge teak coffee table with art books and a brass urli of marigolds, a hand-knotted Jaipur rug, a large abstract contemporary Indian artwork picture-lit on the wall, a teak shelf wall styled with handmade ceramics and brass objects, a TV set into a fluted teak console, an oversized paper lantern pendant, large bird-of-paradise and fiddle-leaf plants in earthen pots',
 'dining': 'an elegant dining room: a solid live-edge teak dining table, upholstered dining chairs in rust velvet, an oversized sculptural paper or brass pendant, a large Pichwai-inspired painting on the wall, a brass bowl centrepiece, a carved sideboard with ceramics',
 'kitchen': 'a designer kitchen: sage lacquered cabinetry with brass handles, a book-matched marble splashback and worktop, a sculptural black hood, a brass tap, open teak shelves styled with ceramics, an island with a thick waterfall marble top and cane bar stools, brass pendant lights',
 'master': 'a luxurious master bedroom: a bed with a tall channel-tufted headboard in oatmeal linen, layered bedding with a block-print throw and cushions, carved nightstands with ceramic lamps, a framed Pichwai painting above the bed, a velvet bench at the foot, a hand-knotted rug, full-height linen curtains, a statement armchair in a corner, a ceiling fan with teak blades',
 'bedroom': 'a stylish bedroom: a bed with an upholstered headboard and layered linen bedding, a framed artwork above, a cane nightstand with a ceramic lamp, a writing desk with a lamp, a soft rug, linen curtains, a ceiling fan',
 'bath': 'a luxury bathroom: a dramatic green or Calacatta marble wall, a floating vanity with a vessel basin and brass wall-mounted tap, a backlit round mirror, a freestanding tub if shown, brass fittings, a small plant',
 'pooja': 'a beautiful pooja room: a carved teak mandir with jaali doors, brass diyas lit, a marigold garland, a patterned tile or hand-painted wall behind, a rangoli on the floor, a brass bell',
 'entry': 'a grand foyer: a carved console with a large ceramic vase of branches, a large artwork above it, a sculptural paper lantern, a rangoli on the floor, brass details',
 'passage': 'a gallery passage: a long hand-woven runner, framed artworks lit by picture lights, a sculptural bench',
 'utility': 'a neat utility room: a white front-loading washing machine, a stone sink counter with brass tap, wicker baskets',
 'outdoor': 'a luxurious covered verandah: a teak jhoola swing on an A-frame with block-print cushions, cane lounge chairs, a stone side table, big potted palms and a terracotta tulsi planter, lanterns, a lush garden beyond',
 'garage': 'a garage with parked cars', 'study': 'a study with a teak desk, a leather chair, a brass lamp and a wall of books',
}
slug = lambda n: re.sub(r'[^a-z0-9]+', '_', n.lower()).strip('_')

def main(pdir: Path):
    P = json.loads((pdir/'project.json').read_text()); r = pdir/'renders'; r.mkdir(exist_ok=True)
    extra = P.get('style', {}).get('photo_extra', '')
    jobs = []
    for rm in P['rooms']:
        s = slug(rm['name']); ref = r/f'{s}_3d.jpg'; out = r/f'{s}_photo.png'
        facts = f"{WHAT.get(rm.get('type','other'), 'a room')}; {FLOOR.get(rm.get('floor'), '')}; white lime-plaster walls" + ("; slatted teak ceiling" if rm.get('ceil')=='slat' else '')
        (r/'facts.tsv').open('a').write(f"{s}\t{facts}\n")
        if ref.exists() and (not out.exists() or '--redo' in sys.argv): jobs.append((ref, out, facts))
    import os
    env = dict(os.environ, EDITORIAL='1') if P.get('style', {}).get('preset') else None
    def run(j): return subprocess.run(['zsh', str(SKILL), str(j[0]), str(j[1]), j[2], extra], capture_output=True, text=True, env=env).stdout.strip()
    with ThreadPoolExecutor(3) as ex:
        for line in ex.map(run, jobs): print(line)

if __name__ == '__main__': main(Path(__file__).resolve().parent / sys.argv[1])
