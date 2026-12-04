#!/usr/bin/env bash
# render_film.sh Q [shot ...]   render the whole film at quality Q (default: every shot in timeline.json), resumable.
#
#   bash tools/render_film.sh preview             # all 18 shots
#   bash tools/render_film.sh preview s08 s12     # just these
#
# Frames that already have a graded PNG in renders/<shot>/<Q>/png/ are skipped, so the script can be killed and
# restarted at any time. When a shot is complete it is encoded to renders/<shot>/<Q>/<shot>_<Q>.mp4, and a shot that
# already has that MP4 counts as done (delete the MP4 to render the shot again).
#
# Environment:
#   BLENDER=/path/to/blender   run the shots with that Blender (blender -b -P ...) instead of python3 + pip bpy
#   CRF=16                     x264 quality of the per-shot MP4 (lower = better)
#   DROP_PNG=1                 delete a shot's PNGs once its MP4 is written (saves space; edit_film.py reads the MP4)
#   COMMIT=1                   commit and push each finished shot's MP4 (COMMIT_TRAILER is added to the message)
set -u
cd "$(dirname "$0")/.."
q="${1:-preview}"; shift || true
shots=("$@")
[ ${#shots[@]} -eq 0 ] && mapfile -t shots < <(python3 -c "import json; [print(s['id']) for s in json.load(open('timeline.json'))['shots']]")
len() { python3 -c "import json,sys; print(next(s['len'] for s in json.load(open('timeline.json'))['shots'] if s['id']=='$1'))"; }
if [ -n "${BLENDER:-}" ]; then run=("$BLENDER" -b --python-exit-code 1 -P); else run=(python3); fi

for s in "${shots[@]}"; do
  n=$(len "$s"); dir="renders/$s/$q"; mp4="$dir/${s}_$q.mp4"
  if [ -f "$mp4" ]; then echo "=== $s already done ($mp4)"; continue; fi
  mkdir -p "$dir/png"
  missing=$(python3 -c "import os; print(','.join(str(f) for f in range($n) if not os.path.exists('$dir/png/%04d.png' % f)))")
  if [ -n "$missing" ]; then
    echo "=== $s  $(date +%T)  $(echo "$missing" | tr ',' '\n' | wc -l)/$n frames to render"
    "${run[@]}" "shots/$s.py" -- --q "$q" --frames "$missing" 2>&1 | grep -E --line-buffered "^frame|built|render device|Error:|Traceback|Exception"
  fi
  have=$(ls "$dir/png" | grep -cE '^[0-9]{4}\.png$')
  if [ "$have" -ne "$n" ]; then echo "!!! $s has $have/$n frames, stopping"; exit 1; fi
  rm -f "$dir"/*.exr
  bash tools/encode.sh "$dir/png" "$mp4" "${CRF:-16}" >/dev/null && echo "=== $s done $(date +%T) -> $mp4" || { echo "!!! encoding $s failed"; exit 1; }
  [ "${DROP_PNG:-0}" = 1 ] && rm -rf "$dir/png"
  if [ "${COMMIT:-0}" = 1 ]; then
    git add "$mp4" && git commit -q -m "Render $s at $q quality" ${COMMIT_TRAILER:+-m "$COMMIT_TRAILER"} && \
      for i in 1 2 3 4; do git push -q -u origin "$(git branch --show-current)" && break; sleep $((2**i)); done
  fi
done
echo "=== all done $(date +%T)"
