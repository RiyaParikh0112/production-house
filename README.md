# Production House

**Floor plan in → walkable 3D home, room photos, a 30-second film and VR out.**
Built for architects, interior designers and builders who need clients to *feel* a home before it is built.

**Live demo:** [Kesar Villa](https://riyaparikh0112.github.io/kesar-villa-tour/). Open it on a phone, a laptop, or a Meta Quest / Vision Pro browser for VR.

```
plan + mood board ─► project.json ─► build.py ─► walkable tour (phone, laptop, WebXR VR)
                                         │
                                         ├─► photos.py ─► an editorial photo of every room (Codex image generation)
                                         ├─► film.py + cut_film.py ─► 30 s film, 16:9 and 9:16
                                         └─► multiview.py + merge_splats.py ─► experimental photoreal room splats
```

## What it does
- **Auto-furnished 3D tour.** Reads walls, openings and room types from `project.json` and furnishes each room by rule (bed on a solid wall, sofa facing the hero wall, no blocked doors). Runs on any phone, with W A S D or touch, footsteps and room sound.
- **VR.** "View in VR" appears in WebXR browsers. The left stick walks, with walls and furniture as colliders. The right stick snap-turns or jumps to the next room.
- **Room photos.** Each room's 3D view is repainted into a photoreal, editorial photo. The camera and layout are locked, so the photo matches the plan.
- **Film.** A fixed-clock camera path: the plan rises into the house, then each room moves and dissolves into its photo, with titles and sound.
- **Architect knowledge.** `skills/` holds agent skills: brief intake and design advice, India's NBC/ECBC/state DCR codes, daylighting, sustainability, accessibility, fire safety, structure, materials, and calculators (area/FAR, U-value, daylight factor, egress, cost).

## Quick start
```bash
npm install                          # sharp, for title cards and WebP photos
python3 build.py examples/kesar-villa
python3 -m http.server 8780 --bind 127.0.0.1
# open http://127.0.0.1:8780/examples/kesar-villa/site/
```

New project: copy `examples/kesar-villa`, put the plan and mood board in `input/`, and write `project.json` (schema: `skills/architect-tour/references/schema.md`). Units are feet; x runs east, z runs south.

| Step | Command | Needs |
|---|---|---|
| Tour | `python3 build.py <project>` | Python 3 |
| Room photos | `python3 photos.py <project>` | [Codex CLI](https://github.com/openai/codex), logged in |
| Film frames | `python3 film.py <project>`, then capture in Chrome | Chrome, `tools/capture_server.py` |
| Film cut | `python3 cut_film.py <project> verandah living …` | ffmpeg, Node |
| Extra photo views | `python3 multiview.py <project> living` | Codex CLI |
| Photoreal splats | `tools/sharp_prep.py`, Apple SHARP, `merge_splats.py` | [ml-sharp](https://github.com/apple/ml-sharp) (research-use weights) |

## Using the skills with Claude Code
Copy the folders in `skills/` to `~/.claude/skills/`. Start with `architect-tour`: it explains the full workflow and links to the rest.

## Repository layout
```
engine/      tour engine (three.js) and the furnisher, floors, exterior and VR modules
assets/      shared CC0 models and sound effects
skills/      agent skills (workflow, photo rendering, architecture knowledge)
tools/       capture servers, title cards, WebP conversion, SHARP prep
examples/    Kesar Villa: plan, mood board, project.json and the built site
```

## Status
MVP. Rooms are rectangles. The furnisher is rule-based. Plans are turned into `project.json` by an agent, not automatically. Photoreal splats are experimental: they look right near the photo's camera and degrade when you move away.

## License
MIT. See `LICENSE` and `THIRD_PARTY_NOTICES.md`.

## Realistic rooms (Blender light bake)
The live tour is fast but simple. For a room that holds up from every angle and in VR, build it in Blender and bake the light:
```bash
# free CC0 textures and models from Poly Haven go in blender/tex and blender/models (see blender/build_room.py)
Blender -b -P blender/build_room.py -- examples/kesar-villa living --render living.png --save living.blend
Blender -b living.blend -P blender/bake_room.py -- examples/kesar-villa living examples/kesar-villa/site/worlds/living_baked.glb --size 4096
python3 build.py examples/kesar-villa      # adds a "Realistic 3D" button for every baked room
```
The room, its furniture and the rest of the house are baked into three textures (Cycles: direct + indirect light), exported as an unlit GLB, and shown in `site/baked.html` with walking and WebXR VR.
