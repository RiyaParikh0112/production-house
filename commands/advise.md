---
description: Review a project's plan like an architect (India codes, room sizes, daylight, ventilation, Vastu if wanted)
argument-hint: <project-name>
---
Read `projects/$1/project.json` and `projects/$1/input/` (plan, brief). Load the skills `country-india`, `building-programming`, `daylighting-design`, `building-sustainability` and `accessibility-design`, and use `architect-calculator` for numbers.
Report, room by room: size against NBC 2016 minimums, window area against floor area (target at least 1/10 for light, 1/20 openable for air), cross-ventilation, kitchen work triangle, toilet ventilation, door widths, and stairs if any. Then 3 to 5 concrete improvements, each with the trade-off. If the brief says Vastu, add a short Vastu note per room. Keep it to one page.
