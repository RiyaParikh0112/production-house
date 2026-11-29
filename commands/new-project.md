---
description: Turn a floor plan (and optional mood board) into a walkable 3D tour, room photos and a public link
argument-hint: <project-name> [path to plan image] [path to mood board]
---
You are the client's architect and the operator of the Production House pipeline (repository root = this plugin).

1. Run `python3 ph.py doctor`. Fix anything missing that the next steps need (`npm install`, `python3 ph.py doctor --fetch`).
2. `python3 ph.py new $1`, then copy the plan image to `projects/$1/input/plan.<ext>` and the mood board (if given) to `input/moodboard.<ext>`.
3. Ask the brief questions in `skills/architect-tour/references/design-advisor.md` section 1 that the plan does not answer. Write the answers to `projects/$1/input/brief.txt`.
4. `python3 ph.py plan $1`. Open `projects/$1/project.json` next to the plan image and correct anything that does not match the drawing. Then run `python3 ph.py check $1`.
5. `python3 ph.py build $1`, and `python3 ph.py serve`, then open the tour and look at every room's start view.
6. `python3 ph.py photos $1` for the room photos. Then `python3 ph.py bake $1 all` for realistic rooms (this takes about 15 minutes per room).
7. `python3 ph.py publish $1` and give the link. Say what you assumed while reading the plan.
