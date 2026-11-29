# Product Marketing Context

**Document version:** v2
**Last updated:** 2026-11-29

## Product Overview
**Product name:** Pravesh (from griha pravesh, the first entry into a new home), made by Production House.
**One-liner:** Turn a floor plan into a home your client can walk through on their phone, in a day, before a single wall goes up.
**What it does:** An architect drops in a floor plan, a mood board and a short brief. Production House reads the drawing, furnishes every room, and produces a realistic walkable 3D home, magazine-style room photos, a 30-second film, a VR version for Meta Quest and Apple Vision Pro, and an NBC 2016 review of room sizes, light and ventilation. Everything is shared as one link.
**Product category:** Architectural visualisation / client presentation tool (how people search: "3D walkthrough from floor plan", "interior visualisation", "virtual tour for architects").
**Product type:** Open-source tool (MIT), run locally or with Claude Code; done-for-you service on top.
**Business model:** Free and open source to run yourself. Paid done-for-you: we build the walkthrough, photos and film for a project (price to be set; working anchor ₹10–20k per project vs ₹30–50k for 10 outsourced renders).

## Target Audience
**Target companies:** Independent architects and small studios (1–15 people) and interior designers in India; residential projects (villas, bungalows, 2–4 BHK flats). Second: builders' sales teams for pre-launch flats.
**Decision-makers:** Principal architect / studio founder (buys), project architect (uses), client (the person it is shown to).
**Primary use case:** Getting a client to understand and sign off a design at concept stage, before changes become expensive.
**Jobs to be done:**
- Help my client *feel* the space so they say yes sooner and change less later.
- Win the pitch against other architects with something the client has never seen.
- Turn every project into content that brings the next client (Instagram).
**Use cases:**
- Concept presentation: plan + mood board → walk-through link in the first meeting.
- Design review: "is the master bedroom big enough?" answered by walking it, plus NBC numbers.
- Sign-off record: the client approved this version, on this date.
- Marketing: 30-second reel and magazine photos for the studio's Instagram.

## Personas
| Persona | Cares about | Challenge | Value we promise |
|---------|-------------|-----------|------------------|
| Principal architect | Winning projects, fees, reputation | Clients can't read drawings; late changes eat unpaid hours | Faster sign-off, fewer revision rounds, a pitch that wins |
| Project architect | Getting it right, deadlines | Renders take days and cost money per view | A whole house in minutes, every angle, free to re-run |
| Interior designer | Mood, materials, the "wow" | Mood boards don't show how a room will feel | Magazine-style photos and a walk-through from the mood board |
| Client (homeowner) | "Will it feel like home?" | Can't imagine space from plans | Walk their future home on their phone or in VR |

## Problems & Pain Points
**Core problem:** Clients say yes to drawings they don't understand, then ask for changes once they see the room — on site, when changes cost the most.
**Why alternatives fall short:**
- Static renders: ₹2–5k per view, days of turnaround, fixed angles only, and each revision costs again.
- SketchUp/Revit + Enscape/Lumion/D5: powerful but need a trained operator, a strong PC, and hours per project; output is a desktop file, not a link a client opens on a phone.
- Matterport-style tours: only for spaces that already exist.
**What it costs them:** Unpaid redesign hours, site delays, fee disputes, lost pitches.
**Emotional tension:** "I explained it three times and they still didn't see it." / "They changed the kitchen after the slab was cast."

## Competitive Landscape
**Direct:** Enscape, Lumion, D5 Render, Twinmotion — great quality, but need a modelled 3D file, a trained operator and a desktop GPU; no automatic path from a 2D plan.
**Secondary:** Outsourced render freelancers — good stills, slow, priced per view, no walkthrough.
**Indirect:** Explaining with drawings, physical models and reference photos.

## Differentiation
**Key differentiators:**
- Starts from a 2D floor plan image (AI reads the drawing) — no 3D modelling needed.
- The whole house, every room, furnished automatically; realistic baked light in about 2 minutes.
- One link: phone, laptop, Meta Quest and Apple Vision Pro. No app install.
- Magazine-style photos and a 30-second reel from the same project.
- Architect knowledge built in: NBC 2016 sizes, window-to-floor ratio, daylight factor, ventilation.
- Open source (MIT): free to run, nothing locked in.
**How we do it differently:** The tour engine decides what goes where; Blender builds it with real materials and bakes real light once for the whole house; the browser shows it with live reflections.
**Why that's better:** Minutes instead of days; every angle instead of ten; a link instead of a file.
**Why customers choose us:** The client walks their home in the first meeting.

## Objections
| Objection | Response |
|-----------|----------|
| "It's not my exact design / furniture." | The plan is read from your drawing and checked; furniture is a starting point, every room can be adjusted, and the tour is a picture of the design, not a construction drawing. |
| "Renders from my visualiser look better." | Use both: our stills are close to Cycles quality, and the walk-through shows every angle your renders don't. |
| "My clients don't have VR." | The same link works on any phone; VR is a bonus in the meeting room. |

**Anti-persona:** Large firms with in-house visualisation teams and BIM pipelines; commercial/industrial projects; anyone needing construction-accurate documentation.

## Switching Dynamics
**Push:** Render costs and delays; clients changing their minds on site.
**Pull:** A walk-through link from a plan, in minutes, that a client opens on their phone.
**Habit:** "We've always shown renders and drawings."
**Anxiety:** "Will it misrepresent my design?" "Is it hard to learn?"

## Customer Language
**How they describe the problem:**
- "Clients can't read drawings."
- "They see it on site and want changes."
- "Renders take a week."
**How they describe us:** (none yet — collect from first users)
**Words to use:** walk through, before it's built, sign-off, every room, one link, on their phone, real light.
**Words to avoid:** metaverse, AI magic, game-changer, revolutionary, platform.
**Glossary:**
| Term | Meaning |
|------|---------|
| Walkthrough | The realistic 3D home you can walk in |
| Bake | Computing realistic light once, so it plays on a phone |
| Plan reading | The AI turning a floor-plan image into walls, doors and rooms |

## Brand Voice
| Attribute | Means | Doesn't mean | Example line |
|-----------|-------|--------------|--------------|
| Plain | Short sentences, architect's words | Jargon about AI or GPUs | "Your client walks the home before it's built." |
| Concrete | Numbers and real outputs | Vague promises | "A whole house in about two minutes." |
| Warm, Indian | Homes, families, pooja rooms, verandahs | Generic western "spaces" | "From the verandah jhoola to the pooja room." |

**Tone by context:** Launch: proud and specific. Sales: calm, numbers first. Errors: direct, what to do next.
**Terms we own:** "Walk it before it's built."
**Never use (and why):** "revolutionary", "game-changing" (empty); "AI-generated design" (architects own the design).

## Proof Points
**Metrics (measured on our own runs, Kesar Villa, 3 BHK 2,640 sq ft):**
- Plan read into 21 walls and 14 rooms in 52 seconds.
- Whole house built and light-baked in 126 seconds; 13 MB to open on a phone.
- 30-second film rendered and cut in about 1.5 minutes.
- Bake time cut from about 3 hours to about 2 minutes.
**Customers:** none yet (pre-launch).
**Testimonials:** none yet.
**Value themes:**
| Theme | Proof |
|-------|-------|
| Speed | 126 s per house; plan read in 52 s |
| Clarity for clients | Walk every room on a phone; VR on Quest / Vision Pro |
| Better design | NBC 2016 review found an under-lit living room (0.2% daylight factor) in the demo |
| Marketing | 30-second reel + magazine photos per project |

## Goals
**Business goal:** First 10 architects using it on live projects; first paid done-for-you projects.
**Conversion action:** "Send us your plan" (done-for-you trial) and "Run it yourself" (GitHub).
**Current metrics:** Pre-launch.

## Learnings
*Decisions and tested lessons. Newest first.*
| Date | Learning | Evidence | Applies to | Status |
|------|----------|----------|------------|--------|
| 2026-11-29 | Write as one architect to another: site words (plan, slab, sign-off, 3BHK, pooja room), one concrete scene per idea, one admitted limit; generic SaaS phrasing read as AI slop | Founder review of v1 page copy | All copy | active |
| 2026-11-29 | Realism must come from true 3D with baked light, not AI photos alone; photos alone felt fake once you moved | Founder feedback across splat and photo tests | All visuals | active |
| 2026-11-29 | Lead with the architect's business outcome (sign-off, fewer revisions, more clients), not "realistic 3D" | Founder review of positioning | Landing page, pitches | active |

## Changelog
*Newest first.*
- v2 (2026-11-29) — Named the product Pravesh; added the architect-voice learning after the founder called v1 copy AI slop.
- v1 (2026-11-29) — Initial context, auto-drafted from the repo, the demo runs and the founder's direction.
