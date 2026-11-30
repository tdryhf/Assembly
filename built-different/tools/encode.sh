#!/usr/bin/env bash
# encode.sh DIR/png OUT.mp4 [crf]   graded PNG frames (0000.png ...) -> H.264 at 24 fps, frame numbers start at the first PNG
set -euo pipefail
src="$1"; out="$2"; crf="${3:-16}"
first=$(ls "$src" | grep -E '^[0-9]{4}\.png$' | sort | head -1 | cut -c1-4)
ffmpeg -y -loglevel error -framerate 24 -start_number "$((10#$first))" -i "$src/%04d.png" \
  -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -preset slow -crf "$crf" -pix_fmt yuv420p -movflags +faststart "$out"
echo "$out"
