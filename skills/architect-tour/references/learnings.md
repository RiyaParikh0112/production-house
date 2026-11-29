# Learnings (Production House architect product, Nov 2026)

Read this before starting a project. Each item was learned the hard way in a real build.

## Product shape
- Two tiers beat one heavy tier. A light live walk that runs on any phone (three.js, about 8 MB) plus AI photos per room for realism. The gizmo-labs villa (Blender bake, WebGPU, about 900 MB) needs a strong computer and has no phone support.
- The realism of the competition comes from **baked light** (a competitor ships `lm_shell.jpg` lightmaps on a 90 MB villa GLB; gizmo-labs: bounced light baked per vertex in Cycles, about 17 min on an M5 Max). We get the same look on phones from AI photos made from the 3D views.
- The first model is never right. The product is the **correction loop**: two views per room, marked up like a drawing, change the data file, rebuild (Origin playbook: 3–4 rounds).
- Clients use it in six places: the first call (a past film), the proposal ("every room comes with a walk"), live design calls, before signing a change, with the contractor (door swings, clearances), and at the reveal (render next to the finished photos).
- Other buyers: real-estate agents (listing walks), Airbnb hosts, builders and remodelers.
- Funnel that works on Instagram (seen in competitor accounts): a daily reel of a browser tour ending in "Comment TOUR and I'll DM you the interactive demo". The best-performing flow is pick a building, then a floor (with price), then the plan, then walk in.

## Inputs
- Plan, elevations, finish picks (product pages), and a note of what is not drawn: ceiling height, door swings, light direction. For existing homes, a photo of every wall from the corners.
- Plans are often not to scale. Trust the labelled sizes and overall dimensions, keep rooms tiling, record assumptions, and ask for missing numbers rather than guessing.

## Engine (three.js r160, ES modules from jsdelivr)
- Units are feet: x east, z south. Walls are straight lines with openings (`door`, `window`, `glass`, `front`, `garage`, `slide`, `side`). Rooms are rectangles with a `type`.
- The auto-furnisher works per room type: it finds solid wall spans, keeps door zones clear, and places the hero piece against the best wall. The start view is the free corner farthest from the hero piece, looking at it. Bad start views make bad photos.
- Builders run in a local frame (`CUR`) so rotated furniture uses the same helpers. Colliders come from rotated footprints.
- `THREE.ColorManagement.enabled=false` and `renderer.useLegacyLights=true` keep the r128-tuned colours and lights.
- N8AO ambient occlusion draws the scene itself. When it is disabled, render with `renderer.render`, not the composer, or you get a black frame (1 draw call).
- Reflections: render the sky into a `WebGLCubeRenderTarget` with `CubeCamera`. `PMREMGenerator.fromScene` turned everything black in r128.
- **Live path tracing failed** (three-gpu-pathtracer 0.0.23): it needs `Scene.backgroundRotation`/`environmentRotation` (r162+), the BVH hit max depth on code-made boxes, and the GPU reset ("Context Lost") after about 11 s even on an M5. Do not ship it; use photos.
- After GPU resets, Chromium blocks WebGL for that origin ("Web page caused context loss and was blocked"). Switch to `127.0.0.1` or restart the browser. Add a `webglcontextlost`/`restored` reload in the page.
- The built-in browser pane throttles to about 1–2 fps when hidden. Test and capture in Claude in Chrome.

## Assets and hosting (claude.ai artifacts)
- Artifacts do not serve `.glb`. Convert to a self-contained `.gltf.json` (base64 buffer); GLTFLoader reads it unchanged.
- Avoid meshopt (WebAssembly may be blocked). Use plain quantization plus WebP textures (gltf-transform `optimize --compress quantize --texture-compress webp`).
- Poly Haven CC0 models: the API needs a custom user agent and `curl --retry`. There are no modern sofas; keep a code-made sofa.
- Sounds: earshot (`NUMBA_CACHE_DIR` must be writable). Ship webm plus mp3, and footsteps per floor type. Check earshot's match labels, because weak matches happen (a "whoosh" came out as a camera shutter).

## Photos (room-photo-render skill)
- Codex CLI `image_generation`: pass `--image=<file>` and the prompt on stdin (`-i` eats the prompt). Run 3 in parallel, about 1 minute each.
- Lock the camera and layout first in the prompt, then list the objects, then the style. Faithfulness to the 3D view was excellent.
- Blocky 3D props get copied literally (car roofs became roof boxes). Give important props a decent shape first.
- A sparse 3D room gives a sparse photo, even in EDITORIAL mode. Two things fixed the "not posh" look (Villa Aranya, v2 to v3):
  1. Give the 3D a warm, rich base first: warm Botticino-style marble slabs (hsl 33°, 72–77% lightness, envMap about .45), a teak chevron floor in bedrooms, limewash walls, one hero artwork, a lantern, styled shelves.
  2. In the per-room facts, name specific luxury pieces (a curved bouclé sofa, a live-edge table, a green marble wall behind a round backlit mirror, a carved jaali mandir). Generic words like "sofa" give catalogue furniture.
- Cold grey stone floors make the whole photo read cheap. Name the floor finish in the facts and in photo_extra.

## Film (next step)
- Render frames along a set path on a fixed clock, so every frame is saved. Keep walking shots at midday. Join with ffmpeg at 30 fps.
