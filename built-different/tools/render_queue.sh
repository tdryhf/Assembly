#!/usr/bin/env bash
# render_queue.sh Q shot [shot ...]   render whole shots one after another, encode each to renders/<shot>/<Q>/<shot>_<Q>.mp4
set -u
cd "$(dirname "$0")/.."
q="$1"; shift
for s in "$@"; do
  echo "=== $s $(date +%T)"
  python3 "shots/$s.py" -- --q "$q" --frames all 2>&1 | grep -E "^frame|built|Error|Trace" | tail -3
  bash tools/encode.sh "renders/$s/$q/png" "renders/$s/$q/${s}_$q.mp4" 18 >/dev/null && echo "encoded $s"
done
echo "=== queue done $(date +%T)"
