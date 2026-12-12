#!/bin/bash
# Screenshot every player frame of papers/apresentacao-iga.html in video
# mode (#v=1&f=N) with headless Chrome, then build the mp4 and the gif.
# Run from the repo root:  bash papers/explicacao-src/shoot.sh [N]
# N = number of frames; when omitted it is read from the page ("1/N").
set -e
ROOT=$(pwd)
PAGE="file://$ROOT/papers/apresentacao-iga.html"
OUT="$ROOT/papers/media"
CH="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
TMP=$(mktemp -d)
N=$1
if [ -z "$N" ]; then
  N=$("$CH" --headless=new --disable-gpu --virtual-time-budget=3000 \
        --dump-dom "$PAGE" 2>/dev/null | sed -n 's/.*id="fno"[^>]*>1\/\([0-9]*\)<.*/\1/p')
fi
[ -n "$N" ] || { echo "could not read the frame count"; exit 1; }
echo "frames: $N"
for f in $(seq 1 "$N"); do
  "$CH" --headless=new --disable-gpu --hide-scrollbars --window-size=1500,850 \
    --screenshot="$TMP/$(printf %04d "$f").png" --virtual-time-budget=1500 \
    "$PAGE#v=1&f=$f" >/dev/null 2>&1
done
ffmpeg -y -loglevel error -framerate 1.25 -i "$TMP/%04d.png" \
  -vf "scale=1500:-2,format=yuv420p" -c:v libx264 -r 25 "$OUT/iga-passo-a-passo.mp4"
ffmpeg -y -loglevel error -framerate 1.25 -i "$TMP/%04d.png" \
  -vf "scale=900:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer" \
  "$OUT/iga-passo-a-passo.gif"
rm -rf "$TMP"
ls -la "$OUT"/iga-passo-a-passo.*
