#!/bin/zsh
# Turn one 3D room render into a photoreal photo with Codex image generation.
# Usage: codex_photo.sh <reference image> <output.png> "<room facts, left to right>" ["extra direction"]
# Needs: codex CLI (logged in) with the image_generation feature. Run with network access.
set -e
REF="$1"; OUT="$2"; FACTS="$3"; EXTRA="${4:-}"
[ -f "$REF" ] && [ -n "$OUT" ] && [ -n "$FACTS" ] || { echo "usage: codex_photo.sh <ref> <out.png> \"<facts>\" [extra]"; exit 2; }
SKILL_DIR="${0:A:h:h}"
OUT_DIR="${OUT:A:h}"; OUT_NAME="${OUT:t}"
mkdir -p "$OUT_DIR"
cp "$REF" "$OUT_DIR/.ref_${OUT_NAME%.*}.${REF##*.}"
REF_LOCAL=".ref_${OUT_NAME%.*}.${REF##*.}"
RULES="$(sed -n '/^| 1 /,/^| 7 /p' "$SKILL_DIR/references/design-rules.md" | awk -F'|' '{gsub(/\*\*/,"",$3); gsub(/^ +| +$/,"",$4); print "- " $4}')"

# EDITORIAL=1 lets furniture be upgraded in place (same spot, same kind) for a published-interior look
if [ -n "$EDITORIAL" ]; then
  LOCK="ARCHITECTURE AND CAMERA ARE LOCKED. Keep exactly the same camera position, height, angle and lens, and the same walls, windows, doors, openings, ceiling and room proportions. Keep each piece of furniture in the same place and roughly the same size and kind (a bed stays a bed, a sofa a sofa), but you MAY upgrade it to a beautiful designer piece, change its materials and colours, and add art, lighting, shelf styling, rugs, plants and wall finishes so the room looks like a published luxury interior."
else
  LOCK="CAMERA AND LAYOUT ARE LOCKED. Keep exactly the same camera position, height, angle and lens; the same walls, windows, doors, ceiling and floor; and every large piece of furniture in the same place and size. Do not add, remove or move walls, windows, doors, built-ins or large furniture."
fi
PROMPT_FILE="$(mktemp)"
cat > "$PROMPT_FILE" <<EOF
Use your built-in image generation tool (not code, not Python) to create ONE photorealistic interior photograph from the attached 3D render.

$LOCK

What is in the frame (keep all of it): $FACTS

You MAY improve light, materials and textures, and add small soft dressing that follows these design rules (only where it fits without changing the layout):
$RULES

Photography: a real-estate interior photograph shot on a full-frame camera, about 24-28 mm, eye height. Soft natural daylight from the existing windows, realistic bounced light and soft contact shadows, warm 2700-3000 K accents from lamps and pendants, real material textures, subtle reflections, slight depth of field. No people, no text, no logos, no watermarks. Landscape 3:2.
${EXTRA:+Extra direction: $EXTRA}

Save the final image as $OUT_NAME in the current directory, then reply with just the file name.
EOF

codex exec --skip-git-repo-check -s workspace-write -C "$OUT_DIR" --image="$OUT_DIR/$REF_LOCAL" -o "$OUT_DIR/.last_${OUT_NAME%.*}.txt" - < "$PROMPT_FILE" >/dev/null 2>&1 || true
rm -f "$PROMPT_FILE" "$OUT_DIR/$REF_LOCAL"
[ -f "$OUT" ] && echo "ok $OUT" || { echo "FAILED $OUT (see $OUT_DIR/.last_${OUT_NAME%.*}.txt)"; exit 1; }
