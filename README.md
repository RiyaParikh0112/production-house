# Pravesh, by Production House

![Kesar Villa walkthrough: the living room, master bedroom, kitchen and master toilet, built from a floor plan](docs/img/walk-living.webp)

**For architects and builders: drop in a floor plan, get a walkable 3D home your client can open on a phone, room photos, realistic baked rooms, a 30-second film, and VR on Quest and Vision Pro.**

**Product page:** [riyaparikh0112.github.io/production-house](https://riyaparikh0112.github.io/production-house/) · **Live demo:** [Kesar Villa walkthrough](https://riyaparikh0112.github.io/kesar-villa-tour/house.html)

| Room photo | Blender render | Walkthrough |
|---|---|---|
| ![](docs/img/photo-toilet.webp) | ![](docs/img/render-toilet.webp) | ![](docs/img/walk-toilet.webp) |

```
plan.png + moodboard.png + brief.txt
   │  ph plan     AI reads the drawing → project.json (walls, doors, windows, rooms), checked
   │  ph build    walkable tour: phone, laptop, VR (Quest sticks, Vision Pro gaze + pinch)
   │  ph photos   a magazine-style photo of every room
   │  ph bake     Blender builds the house, bakes real light → realistic walkable rooms
   │  ph film     30 s reel (16:9 and 9:16)
   └  ph publish  a public link on GitHub Pages, free
```

## Install (macOS, Linux)
```bash
git clone https://github.com/RiyaParikh0112/production-house && cd production-house
npm install                 # image tools
python3 ph.py doctor        # checks Python, Node, ffmpeg, Codex CLI, Blender, Chrome, GitHub CLI
python3 ph.py doctor --fetch   # downloads the free CC0 textures and furniture (Poly Haven)
```
You need: Python 3.10+, Node 18+, ffmpeg, the [Codex CLI](https://github.com/openai/codex) (logged in; reads plans and makes photos), [Blender 4+](https://www.blender.org/download/) for realistic rooms, Chrome, and the GitHub CLI for publishing.

## Your first project
```bash
python3 ph.py new sharma-residence
# copy the plan to projects/sharma-residence/input/plan.png
# optional: input/moodboard.png and input/brief.txt (who lives there, style, must-haves)
python3 ph.py plan sharma-residence      # reads the plan; fix project.json by hand if a wall is off, then: ph check
python3 ph.py build sharma-residence
python3 ph.py serve                      # open http://127.0.0.1:8780/sharma-residence/site/
python3 ph.py photos sharma-residence
python3 ph.py bake sharma-residence all  # about 15 minutes per room on an Apple-silicon Mac
python3 ph.py publish sharma-residence   # → https://<you>.github.io/sharma-residence-tour/
```

## Use it with Claude Code (recommended)
```
/plugin marketplace add RiyaParikh0112/production-house
/plugin install production-house
```
Then say *"new project from this plan"* with the image attached, or run `/production-house:new-project sharma-residence plan.png`. The agent asks the brief questions, reads the plan, checks it, builds, bakes and publishes. `/production-house:advise <project>` reviews the plan against India's NBC 2016, daylight, ventilation, accessibility and (if wanted) Vastu.

## What's inside
| Folder | What it is |
|---|---|
| `ph.py` | the command line: doctor, new, plan, check, build, photos, bake, serve, publish |
| `engine/` | the three.js tour: auto-furnisher, floors, exterior, VR, export to Blender |
| `blender/` | `build_room.py` (house + materials + light), `bake_room.py` (light bake → GLB) |
| `skills/` | agent skills: the workflow (`architect-tour`), room photos, and architecture knowledge (codes for 10 countries incl. India, daylighting, sustainability, accessibility, fire safety, structure, materials, calculators) |
| `commands/` | Claude Code slash commands |
| `examples/kesar-villa` | a complete example project |

## How realistic rooms work
The tour's auto-furnisher places every piece. `ph bake` opens the tour in headless Chrome, exports the furnished house, and Blender rebuilds walls with real openings, applies CC0 marble, lime plaster and teak, lights it with a sun, a sky and warm lamps, and bakes the light (Cycles: direct + indirect) into textures. The result is an unlit GLB of about 10 MB per room that shows the baked light as is, with a live reflection on polished floors. `site/baked.html` walks it on phones and in VR.

## Status
Works end to end on rectangular rooms. Plan reading is good on clean CAD-style plans; always check `project.json` against the drawing. The furnisher is rule-based: the living room of the example is hand-styled (`blender/build_room.py`), other rooms use the generic furniture. Photoreal splats from photos (`multiview.py`, `merge_splats.py`) are experimental.

## License
MIT. See `LICENSE` and `THIRD_PARTY_NOTICES.md`. Textures and models are CC0 from Poly Haven. Apple SHARP is not included.
