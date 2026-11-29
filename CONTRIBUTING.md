# Contributing to Pravesh

Thank you for helping. Pravesh gets better from real plans and real projects.

## Reports from practice

Open an issue with:

- **The plan image**, if you can share it (remove the client's name and the site address first).
- **What went wrong**: a wall or door read in the wrong place, a room furnished wrongly, a number in the plan check that is off.
- **What you expected**, in the words you would use with a junior in your office.

## Code

1. Fork the repository and make a branch.
2. Run `python3 ph.py doctor` and `python3 ph.py build examples/villa-aranya` before and after your change.
3. For changes to the bake, run `python3 ph.py bake <project>` and attach a screenshot of one room before and after.
4. Keep the furniture library (`blender/furnish_lib.py`) in feet and in the tour's frame convention: origin on the wall face, local +z into the room.

## Assets

Only CC0 or MIT-compatible textures and models, so architects can use the output on paid work. Say where each one comes from in the pull request.
