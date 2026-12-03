#!/usr/bin/env bash
# render_film.sh Q [shot ...]   render the whole film at quality Q (default: every shot in timeline.json), resumable.
#
#   bash tools/render_film.sh preview             # all 18 shots
#   bash tools/render_film.sh preview s08 s12     # just these
#
# Frames that already have a graded PNG in renders/<shot>/<Q>/png/ are skipped, so the script can be killed and
# restarted at any time. When a shot is complete it is encoded to renders/<shot>/<Q>/<shot>_<Q>.mp4.
# With COMMIT=1 each finished shot's MP4 is committed and pushed, so the work survives a lost machine.
set -u
cd "$(dirname "$0")/.."
q="${1:-preview}"; shift || true
shots=("$@")
[ ${#shots[@]} -eq 0 ] && mapfile -t shots < <(python3 -c "import json; [print(s['id']) for s in json.load(open('timeline.json'))['shots']]")
len() { python3 -c "import json,sys; print(next(s['len'] for s in json.load(open('timeline.json'))['shots'] if s['id']=='$1'))"; }

for s in "${shots[@]}"; do
  n=$(len "$s"); dir="renders/$s/$q"; mkdir -p "$dir/png"
  missing=$(python3 -c "import os; print(','.join(str(f) for f in range($n) if not os.path.exists('$dir/png/%04d.png' % f)))")
  if [ -n "$missing" ]; then
    echo "=== $s  $(date +%T)  $(echo "$missing" | tr ',' '\n' | wc -l)/$n frames to render"
    python3 "shots/$s.py" -- --q "$q" --frames "$missing" 2>&1 | grep -E --line-buffered "^frame|built|Error|Trace"
  fi
  have=$(ls "$dir/png" | grep -cE '^[0-9]{4}\.png$')
  if [ "$have" -ne "$n" ]; then echo "!!! $s has $have/$n frames, stopping"; exit 1; fi
  rm -f "$dir"/*.exr
  mp4="$dir/${s}_$q.mp4"
  if [ ! -f "$mp4" ]; then
    bash tools/encode.sh "$dir/png" "$mp4" 16 >/dev/null && echo "=== $s done $(date +%T) -> $mp4"
    if [ "${COMMIT:-0}" = 1 ]; then
      git add "$mp4" && git commit -q -m "Render $s at $q quality" ${COMMIT_TRAILER:+-m "$COMMIT_TRAILER"} && \
        for i in 1 2 3 4; do git push -q -u origin "$(git branch --show-current)" && break; sleep $((2**i)); done
    fi
  fi
done
echo "=== all done $(date +%T)"
