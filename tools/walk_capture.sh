#!/bin/sh
# Render the guided walk of a baked house to frames: walk_capture.sh <site_dir> <out_dir> <WxH> <fps>
SITE=$1; OUT=$2; SIZE=${3:-1280,720}; FPS=${4:-30}; HERE=$(cd "$(dirname "$0")" && pwd)
rm -rf "$OUT"; mkdir -p "$OUT"
python3 "$HERE/capture_server.py" "$OUT" 8771 >/dev/null 2>&1 & S=$!
(cd "$SITE" && python3 -m http.server 8772 --bind 127.0.0.1 >/dev/null 2>&1) & H=$!
sleep 1
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --use-angle=metal --enable-unsafe-swiftshader \
  --user-data-dir="$OUT/.chrome" --window-size=$SIZE "http://127.0.0.1:8772/house.html?walk=8771&fps=$FPS" >/dev/null 2>&1 & B=$!
while [ ! -f "$OUT/done.jpg" ]; do sleep 2; done
kill $B $S $H 2>/dev/null; rm -rf "$OUT/.chrome" "$OUT/done.jpg"; ls "$OUT" | wc -l
