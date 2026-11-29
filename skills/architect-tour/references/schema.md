# project.json

```json
{
  "name": "Villa Aranya",
  "eyebrow": "3 BHK villa · 60′ × 44′ · Indian contemporary",
  "specs": ["3 bed", "3 bath", "Pooja room", "2,640 sq ft"],
  "blurb": "One or two sentences for the intro card.",
  "source": {"plan": "input/plan.png", "moodboard": "input/moodboard.png", "note": "assumptions made while reading the plan"},
  "style": {"region": "indian-contemporary", "palette": ["#f1ece2 lime plaster", "..."], "photo_extra": "materials, colours, objects in one sentence"},
  "walls": [
    {"a": [x1, z1, x2, z2], "ops": [{"s": 6, "e": 12, "t": "window"}, {"s": 27.5, "e": 30.9, "t": "front"}]}
  ],
  "rooms": [
    {"name": "Living", "type": "living", "r": [x0, z0, x1, z1], "floor": "stone|wood|tile|deck|concrete", "ceil": "white|slat|grey|null"}
  ],
  "pool": [x0, z0, x1, z1]
}
```

- `a` runs west→east (z1 = z2) or north→south (x1 = x2). `s`/`e` are distances from the wall start.
- Rooms may overlap (for example a foyer inside a living room). The smaller room wins when the viewer stands there.
- Optional per room: `"sp": [x, z, lookX, lookZ, pitch]` to fix a start view; `"outdoor": true`.
