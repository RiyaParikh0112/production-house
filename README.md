<p align="center">
  <img src="docs/readme/banner.png" alt="Pravesh by Production House: drop in a floor plan, get a home your client can walk through on a phone. The floor plan of Villa Aranya turns into photos of its living room, kitchen and verandah." width="100%" />
</p>

<p align="center">
  <a href="https://riyaparikh0112.github.io/villa-aranya-tour/house.html"><img src="https://img.shields.io/badge/walk_the_demo_home-Villa_Aranya_%E2%86%92-6E7F5E?style=for-the-badge" alt="Walk the demo home: Villa Aranya"></a>
  <a href="https://riyaparikh0112.github.io/production-house/"><img src="https://img.shields.io/badge/product_page-%E2%86%92-9A6B45?style=for-the-badge" alt="Product page"></a>
  <a href="https://riyaparikh0112.github.io/production-house/media/villa-aranya-walkthrough.mp4"><img src="https://img.shields.io/badge/watch_the_whole_walk-%E2%96%B6-2B2620?style=for-the-badge" alt="Watch the whole-house walk"></a>
</p>

# Pravesh

**3D walkthroughs from your floor plan, for architects and interior designers.** Free and open source, by Production House.

You upload the plan you already drew. Pravesh reads the walls, doors and windows, furnishes every room, lights it with real sunlight in Blender, and gives you one link. Your client opens it on their phone and walks from the verandah to the master bedroom. On Apple Vision Pro or Meta Quest they stand in the rooms at full size.

[**Walk the demo house**](https://riyaparikh0112.github.io/villa-aranya-tour/house.html) · [Product page](https://riyaparikh0112.github.io/production-house/) · [Install](#install)

Villa Aranya, the demo, is a 2,640 sq ft 3BHK. Its plan was read in 52 seconds, and the whole house was furnished, lit and packed into 13 MB in 126 seconds on a MacBook Air.

### The whole house, one walk

<a href="https://riyaparikh0112.github.io/production-house/media/villa-aranya-walkthrough.mp4"><img src="docs/readme/walkthrough.webp" width="100%" alt="A first-person walk through Villa Aranya: verandah, foyer, living, dining, kitchen, pooja room, master bedroom, bedroom 3 and bedroom 2"></a>

From the verandah through every room, in one take, as the client walks it. Shown here at 1.6× speed. [Watch the full 69-second walk in HD](https://riyaparikh0112.github.io/production-house/media/villa-aranya-walkthrough.mp4), or press **Walk me through** in the [demo house](https://riyaparikh0112.github.io/villa-aranya-tour/house.html) to play the same walk live.

---

## Contents

- [Why architects use it](#why-architects-use-it)
- [What you get from one plan](#what-you-get-from-one-plan)
- [Install](#install)
- [Your first project, step by step](#your-first-project-step-by-step)
- [Getting a plan that reads well](#getting-a-plan-that-reads-well)
- [Checking what Pravesh read](#checking-what-pravesh-read)
- [The plan check against NBC 2016](#the-plan-check-against-nbc-2016)
- [Showing it to your client](#showing-it-to-your-client)
- [What it cannot do yet](#what-it-cannot-do-yet)
- [Command reference](#command-reference)
- [Architecture knowledge included](#architecture-knowledge-included)
- [How it works inside](#how-it-works-inside)
- [Questions](#questions)
- [Contributing](#contributing)

---

## Why architects use it

Most clients cannot read a plan. They nod at the drawing, sign it, and then stand in the half-built kitchen and ask to move the sink. That change costs you a redesign you are rarely paid for, and costs them a broken slab.

A client who has already walked the kitchen asks for the change at plan stage, when it is a line on a drawing. That is the whole idea.

| What you do today | What it costs | With Pravesh |
|---|---|---|
| Explain the plan in the meeting | The client imagines a different house | They walk the house you drew |
| Order renders | ₹2,000 to ₹5,000 a view, days of waiting, a few fixed angles | Every room from every angle in one run, about two minutes |
| Revise after the client sees the site | Unpaid redesign, site delays | Changes come up in the plan meeting |
| Post the project on Instagram | Wait for photos of the finished house | A 30-second film and room photos the same day |

---

## What you get from one plan

![One plan, six outputs: read the plan (ph plan), walk it (ph build), room photos (ph photos), real light (ph bake), a 30-second film (ph film), share and VR (ph publish)](docs/readme/pipeline.png)

![The same kitchen three ways: the live walkthrough, the baked room with real light, and the room photo](docs/readme/sameroom.png)

| | |
|---|---|
| **A walkable house.** Every room furnished and lit, with collision, so nobody walks through a wall. Opens from a link on any phone. [Try it](https://riyaparikh0112.github.io/villa-aranya-tour/house.html) | ![The master bedroom in the walkthrough](docs/img/walk-master.webp) |
| **VR.** On Meta Quest, walk with the sticks. On Apple Vision Pro, look at the floor and pinch to move. Same link, nothing to install. | ![The living room in the walkthrough](docs/img/walk-living.webp) |
| **Room photos for your deck.** A styled photo of each room, taken from the same corner as the 3D view, so the photo and the walk match. | ![Photo of the master toilet with a green marble wall](docs/img/photo-toilet.webp) |
| **A 30-second film.** The plan rises into the house, then each room. Cut upright for Reels and wide for YouTube. | ![The film](docs/readme/film.gif) |
| **A plan check.** Room sizes against NBC 2016, window area against floor area, daylight factor and cross-ventilation, room by room. | See [the plan check](#the-plan-check-against-nbc-2016) |

Indian homes are furnished as Indian homes: a pooja room gets a carved mandir with a jaali, a verandah gets a jhoola, bedrooms get a fan.

---

## Install

You need a Mac with Apple silicon (an M1 or later). Pravesh uses four free tools:

| Tool | What it does here | Get it |
|---|---|---|
| Blender 4 or later | Builds the house and computes the light | [blender.org](https://www.blender.org/download/) |
| Google Chrome | Lays out the furniture and records the film | [google.com/chrome](https://www.google.com/chrome/) |
| Node.js 18+ and Python 3.10+ | Run the scripts | `brew install node python` |
| Codex CLI | Reads the plan image and makes the room photos | [github.com/openai/codex](https://github.com/openai/codex) |

Then, in Terminal:

```bash
git clone https://github.com/RiyaParikh0112/production-house.git pravesh
cd pravesh
npm install
python3 ph.py doctor --fetch
```

`doctor` checks every tool above and tells you what is missing. `--fetch` downloads the free textures and furniture (CC0, from Poly Haven), about 70 MB.

**Never used a terminal?** Install [Claude Code](https://claude.com/claude-code), open it in the `pravesh` folder and type *"Set up Pravesh and make a walkthrough from this plan"*, with the plan image attached. It runs every step below for you and asks the brief questions an architect would ask.

---

## Your first project, step by step

```bash
python3 ph.py new sharma-residence
```

This makes `projects/sharma-residence/input/`. Put up to three things in it:

| File | What to put in it |
|---|---|
| `plan.png` (or `.jpg`) | The floor plan. See [getting a plan that reads well](#getting-a-plan-that-reads-well). |
| `moodboard.png` (optional) | The materials and colours you showed the client. The room photos follow it. |
| `brief.txt` (optional) | A few lines about the family: "Couple with two school-age children and his parents. Pooja room facing east. Warm, Indian contemporary." |

Then:

```bash
python3 ph.py plan sharma-residence      # reads the plan, about a minute
python3 ph.py check sharma-residence     # lists anything that looks wrong
python3 ph.py build sharma-residence     # the quick 3D tour, seconds
python3 ph.py bake sharma-residence      # the realistic house, about two minutes
python3 ph.py photos sharma-residence    # a photo of every room, about five minutes
python3 ph.py film sharma-residence      # the 30-second film, under two minutes
python3 ph.py serve                      # look at it on http://127.0.0.1:8780/
python3 ph.py publish sharma-residence   # a public link, free on GitHub Pages
```

---

## Getting a plan that reads well

Pravesh reads the plan the way a junior in your office would: it trusts the written dimensions and the room labels more than the line lengths. These help the most.

- **Export a clean plan, not a photo of a print.** A PDF page or PNG straight from AutoCAD, Revit, SketchUp or ArchiCAD, at least 2,000 pixels wide.
- **Keep the overall dimensions on it.** Width and depth of the building in feet or metres. Without them, every room is a guess.
- **Label every room with its name and size**, as you would for a client set: `MASTER BEDROOM 16' x 14'`.
- **Show door swings and window openings.** Doors become doorways in 3D, and windows let the sun in.
- **Mark the verandah, balcony or sit-out** as such. Outdoor spaces are furnished differently.
- **Turn off** furniture blocks, hatching, grid lines and dimension chains inside rooms. They confuse the reading more than they help.
- **One floor per image.** For a duplex, run each floor as its own project for now.

---

## Checking what Pravesh read

`ph plan` writes `projects/<name>/project.json`: one line per wall and one line per room, in feet, with the north-west corner of the building at (0, 0). You never have to open it, but when a door is in the wrong place, this is where you fix it.

```json
{ "a": [0, 15.5, 18.5, 15.5], "ops": [{ "s": 14.6, "e": 17.6, "t": "door" }] }
```

That is a wall from (0, 15.5) to (18.5, 15.5) with a 3 ft door starting 14.6 ft along it. Opening types are `door`, `window`, `glass` (floor to ceiling), `front` (the main entrance) and `garage`. Rooms look like this:

```json
{ "name": "Master Bedroom", "type": "master", "r": [40.5, 25.5, 60, 44], "floor": "wood" }
```

`r` is the room's rectangle (west, north, east and south edges). `type` decides the furniture: `living`, `dining`, `kitchen`, `master`, `bedroom`, `bath`, `pooja`, `entry`, `passage`, `utility`, `outdoor`, `garage` or `study`. After any change, run `ph check` and `ph build` again. The full format is in [`skills/architect-tour/references/schema.md`](skills/architect-tour/references/schema.md).

---

## The plan check against NBC 2016

```bash
python3 ph.py advise sharma-residence          # the numbers
python3 ph.py advise sharma-residence --ai     # plus written recommendations
```

It checks each room against the National Building Code of India 2016 minimums (9.5 m² for a habitable room, 5.5 m² for a kitchen, 1.8 m² and 1.2 m wide for a bathroom, 2.75 m clear ceiling), compares window area with the 1/10 of floor area rule, and works out a daylight factor with the BRE method. This is what it said about the demo house:

| Room | Area | Windows | Daylight | Notes |
|---|---|---|---|---|
| Living | 58.3 m² | 3.3 m² | 0.2% | Window area under 1/10 of the floor (5.8 m²); daylight factor under 2% |
| Master bedroom | 33.5 m² | 5.3 m² | 0.8% | Cross-ventilated: windows on two sides |
| Kitchen | 20.2 m² | 2.5 m² | 0.7% | Daylight factor under 2% |
| Whole house | | | | 9 ft ceiling is 2.74 m, just under the NBC 2.75 m clear height |

It is a first check for the design meeting, not a compliance certificate. Your state's development control rules and your structural consultant still have the last word.

---

## Showing it to your client

What has worked:

1. **Send the link before the meeting** with one line: "Walk through the house on your phone, starting from the verandah." People arrive with questions about their own home, and the meeting starts there.
2. **In the office, put them in the headset.** Standing in the master bedroom at full size settles questions about ceiling height and window position faster than any section drawing.
3. **Ask them to stand where they will spend the most time**: the kitchen counter, the sofa, the bed. Ask what they see from there.
4. **Write down every change** with the room and the wall, revise the plan, and send the new link the same day. A revision takes another two minutes.
5. **Post the film** once the client has signed off and is happy for the project to be shown.

**Set the route you would walk them on.** Put a `walk.json` in the project folder: a list of stops `[x, z, facing°, pause s]` in feet, with 0° facing north. `ph build` copies it into the site, the walkthrough gets a **Walk me through** button that plays the route, and `tools/walk_capture.sh` records it as a video. The demo's route is in `examples/villa-aranya/walk.json`.

Tell the client what it is: a picture of the design so they can decide, with furniture as a starting point. It is not a construction drawing.

---

## What it cannot do yet

- **Rooms must be rectangles.** An L-shaped living room is drawn as two rooms side by side.
- **One floor at a time.** No stairs between floors yet.
- **Furniture follows rules for each room type.** Custom joinery, a particular sofa or your own furniture library need a manual edit in `blender/furnish_lib.py`.
- **Reflections in the walkthrough are approximate.** Polished marble shines, but a mirror shows the sky, not the room. The room photos and Blender renders have true reflections.
- **Mac only** for running it, because of Blender on Apple silicon. Your clients can open the result on any device.

---

## Command reference

| Command | What it does | Time on an M-series Mac |
|---|---|---|
| `ph doctor [--fetch]` | Checks the tools; `--fetch` downloads the free textures and furniture | seconds |
| `ph new <name>` | Makes the project folder | instant |
| `ph plan <name>` | Reads `input/plan.*` into `project.json`, then checks it | about 1 minute |
| `ph check <name>` | Lists walls, openings and rooms that look wrong | instant |
| `ph build <name>` | The quick 3D tour with rule-based furniture | seconds |
| `ph bake <name>` | The realistic house: Blender light for every room, one link | about 2 minutes |
| `ph photos <name> [--redo]` | A styled photo of every room | about 5 minutes |
| `ph film <name>` | The 30-second film, upright and wide | under 2 minutes |
| `ph advise <name> [--ai]` | The plan check against NBC 2016 | seconds |
| `ph serve [port]` | Opens every project on your own computer | instant |
| `ph publish <name>` | Puts the walkthrough on a free public link (GitHub Pages) | about 1 minute |

`ph` is `python3 ph.py` from the project folder.

---

## Architecture knowledge included

The `skills/` folder holds knowledge that an AI assistant (Claude Code, or any agent that reads skills) uses when it works on your project:

| Skill | Use it for |
|---|---|
| `architect-tour` | The whole Pravesh workflow, and how to brief and advise a client like an architect |
| `room-photo-render` | The room photos, with design rules for light and materials |
| `country-india` | NBC 2016, ECBC-R, IS codes, state DCRs (Mumbai, Delhi, Bengaluru, Chennai, Hyderabad, Kolkata, Pune, Ahmedabad), RERA |
| `building-programming`, `spatial-planning` | Room sizes, adjacencies, circulation |
| `daylighting-design`, `building-envelope`, `building-sustainability` | Light, walls and glazing, passive cooling, green ratings (GRIHA, IGBC, LEED) |
| `accessibility-design`, `fire-life-safety`, `building-codes` | Universal design, exits, fire separation |
| `structural-systems`, `material-selection`, `construction-documentation` | Spans and grids, materials, drawing sets |
| `architect-calculator` | Area and FAR, daylight factor, U-values, egress, loads, energy and cost |
| `country-uae`, `country-uk`, `country-usa` and seven more | Code references for projects abroad |

Install them as a Claude Code plugin with `/plugin marketplace add RiyaParikh0112/production-house`, or copy the folders to `~/.claude/skills/`.

---

## How it works inside

```mermaid
flowchart LR
  A[Plan image] -->|Codex reads it| B[project.json<br/>walls, openings, rooms]
  B --> C[Tour engine<br/>three.js]
  C -->|places furniture by room type| D[Layout of every set]
  D --> E[Blender<br/>builds each piece with real materials]
  E -->|one light bake for the whole house| F[house.glb + lightmap<br/>13 MB]
  F --> G[Walkthrough<br/>phone, Quest, Vision Pro]
  E --> H[Room renders] --> I[Room photos]
  C --> J[Film frames] --> K[30-second film]
  B --> L[NBC plan check]
```

The light is computed once for the whole house, so the walkthrough runs smoothly on a phone. Loose furniture comes from CC0 models on Poly Haven; Blender builds the fitted pieces to size, such as beds, wardrobes, kitchen runs, vanities and the mandir.

| Folder | What is in it |
|---|---|
| `ph.py` | The command line |
| `engine/` | The tour (three.js): furniture layout, floors, VR, the realistic viewer |
| `blender/` | `build_room.py` builds the house, `furnish_lib.py` the furniture, `lightmap_house.py` the light |
| `skills/` | The architecture knowledge above |
| `examples/villa-aranya/` | The demo: plan, mood board, `project.json` and the built site |
| `docs/` | The product page |

---

## Questions

**Do I need a 3D model?** No. A picture of the plan is enough.

**Will it change my design?** The layout is read from your drawing. The furniture is a starting point.

**Where do my drawings go?** Nowhere until you run `ph publish`. Plan reading and room photos use the Codex CLI with your own OpenAI account, so the plan image is sent there for those two steps.

**Can I use it on paid work?** Yes. It is MIT licensed, and the textures and models are CC0.

**Does it work on Windows?** Not yet. The walkthroughs it makes open on any device.

**Can a contractor build from it?** No. Build from your drawings.

---

## Contributing

The most useful contributions come from practice: a plan that read badly, a room type that is furnished wrongly, a code rule that is out of date. Open an [issue](https://github.com/RiyaParikh0112/production-house/issues) with the plan image if you can share it. See [CONTRIBUTING.md](CONTRIBUTING.md).

---

MIT licence. Furniture and textures from [Poly Haven](https://polyhaven.com) (CC0). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
