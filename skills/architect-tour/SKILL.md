---
name: architect-tour
description: Turn an architect's or builder's inputs (a floor-plan image or PDF, a mood board, reference photos, a short brief) into a walkable, auto-furnished 3D home tour for phones and laptops, plus an AI photo of every room. Use when the user gives a floor plan and wants a walkthrough, virtual tour, 3D visualisation, "plan to 3D", client presentation, or says "new project" for the Production House architect product. Builds on the room-photo-render skill.
---

# Architect tour

Inputs in, a shareable tour out. The engine is this repository (`engine/` + the Python scripts at the root). One project = one folder under `archviz/projects/<slug>/`.

```
input/ (plan + mood board) ─► project.json ─► build.py ─► site/ (tour)
                                  │                        │
                                  └─ style ──► photos.py ◄─┘ renders/<room>_3d.jpg ─► room photos
```

## Fast path: the `ph` command (repository root)
`python3 ph.py doctor` → `new <name>` → (plan, mood board, brief.txt in `input/`) → `plan <name>` (Codex reads the drawing, then checks it) → `build` → `photos` → `bake <name> all` (Blender light bake via headless-Chrome export of the furnished house) → `film` → `publish`. Use the manual steps below to fix or extend any single stage.

## Steps

1. **Collect inputs** in `projects/<slug>/input/`: the plan (image or PDF page), the mood board, and any reference photos. Ask only for what blocks you: the overall size if the plan has no dimensions.
2. **Write `project.json`** by reading the plan and mood board yourself (the schema is in `references/schema.md`). Rules:
   - Units are feet. x runs east (left to right on the plan); z runs south (top to bottom). The north-west outer corner is (0,0).
   - Plans are often not drawn to scale. Trust the labelled sizes and overall dimensions over pixel widths, and keep rooms tiling without gaps. Say in `source.note` what you assumed.
   - One wall entry per straight wall line. Openings are offsets from the wall start: `door`, `window` (sill 3 ft), `glass` (floor to 8 ft), `front` (closed front door), `garage`. Use `"slide":true` for a door or wide opening with no leaf, and `"side":-1` to swing a leaf to the other side.
   - Give every room a `type` (living, dining, kitchen, master, bedroom, bath, pooja, entry, passage, utility, outdoor, garage, study, other); the furnisher works from it. Mark verandahs, patios and decks `"outdoor":true`.
   - Put the mood board into `style.photo_extra` as one sentence of materials, colours and objects.
3. **Build:** `python3 build.py projects/<slug>`. The output goes to `site/index.html`, which auto-furnishes every room and picks a start view per room (the free corner facing the main piece).
4. **Check it** in a real browser (Claude in Chrome; serve with `python3 -m http.server --bind 127.0.0.1`). Look at each room's start view. Fix the plan JSON, not the engine, when a wall or door is wrong.
5. **Capture views:** run `room-photo-render/scripts/capture_server.py projects/<slug>/renders 8767`, then run `scripts/capture.js` in the page. It saves `<room>_3d.jpg` for every room at 3:2.
6. **Photos:** `python3 photos.py projects/<slug>` (with network and sandbox off for Codex). It writes per-room facts from the room type and style, then runs Codex 3 at a time (about 1 minute each). Check every photo against its 3D view, and re-run the bad ones.
7. **Publish:** convert the photos to `site/photos/<room>.webp` (1600 px, q80), then publish `site/index.html` with `models/*.gltf.json`, `sfx/*`, `photos/*.webp` as files.

**Act as the client's architect, not only a builder of tours:** for brief intake questions, style vocabulary, sustainability defaults (India first), gap-filling defaults and how to propose 2–3 options, read `references/design-advisor.md`.

**Before starting, read `references/learnings.md`.** It holds everything learned so far: product shape, engine pitfalls, hosting, photos and the film.

## Lessons from Origin's "Walk a room before it is built" playbook
- **Inputs checklist:** the plan, elevations (they fix heights), finish picks (product pages are ideal), and one note with what is not drawn: ceiling height, door swings, where the light comes from. For an existing home, add a photo of every wall taken from the corners.
- **Never guess a size.** Before building, list every number the drawings do not give and ask for it. Record any assumption in `source.note`.
- **Correction rounds are the product.** Show two views per room (from the doorway, and from where someone works or sits). Take notes the way an architect marks up a drawing ("the panel beside the fridge is 8 in; it should be under 2"). Change `project.json`, rebuild, and repeat. Expect 3–4 rounds.
- **Walk it yourself before handing it over.** Check every standing spot faces the right way and that you cannot pass through counters.
- **The film:** render frames along a set path on a fixed clock (every frame saved), keep the walking shots at midday, then join them with ffmpeg.
- **It is a picture of the design, not a construction drawing.** Use it to decide, then build from the drawings.

## Known limits (MVP)
- Rooms are rectangles. For an L-shaped room, use two rooms.
- The furnisher is rule-based. It skips a piece when there is no wall long enough, and it never blocks a door.
- Captures need a visible browser. The built-in pane throttles and blocks WebGL after GPU resets, so use Chrome at `127.0.0.1`.
