<p align="center">
  <img src="docs/readme/banner.png" alt="Pravesh by Production House: drop in a floor plan, get a home your client can walk through on a phone. A floor plan turns into photos of the living room, kitchen and verandah of Kesar Villa." width="100%" />
</p>

<p align="center">
  <a href="https://riyaparikh0112.github.io/kesar-villa-tour/house.html"><img src="https://img.shields.io/badge/walk_the_demo_home-Kesar_Villa_%E2%86%92-6E7F5E?style=for-the-badge" alt="Walk the demo home: Kesar Villa"></a>
  <a href="https://riyaparikh0112.github.io/production-house/"><img src="https://img.shields.io/badge/product_page-%E2%86%92-9A6B45?style=for-the-badge" alt="Product page"></a>
  <a href="docs/img/film.mp4"><img src="https://img.shields.io/badge/watch_the_30_s_film-%E2%96%B6-2B2620?style=for-the-badge" alt="Watch the 30 second film"></a>
</p>

<br/>

<p align="center">
  <img src="docs/readme/pipeline.png" alt="One plan, six outputs: read the plan (ph plan), walk it (ph build), room photos (ph photos), real light (ph bake), a 30 second film (ph film), share and VR (ph publish)." width="100%" />
</p>

<p align="center">
  <img src="docs/readme/sameroom.png" alt="The same kitchen three ways: the live walkthrough, the baked room with real light, and the room photo." width="100%" />
</p>

<br/>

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
