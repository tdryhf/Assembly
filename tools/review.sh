#!/usr/bin/env bash
# Usage: tools/review.sh slide1-vN   -> writes _review/vN/{contact.jpg,seam.jpg,seamdiff.png,f_*.png} + numeric seam check
set -e
cd "$(dirname "$0")/.."
B="$1"; V="${B##*-}"; D="_review/$V"; mkdir -p "$D"; rm -f "$D"/*
# every half second (20 frames), as a contact sheet and as individual frames
ffmpeg -loglevel error -y -i "$B.mp4" -vf "fps=2,scale=480:270,tile=4x5:padding=4:color=white" -frames:v 1 "$D/contact.jpg"
ffmpeg -loglevel error -y -i "$B.mp4" -vf "fps=2" "$D/f_%02d.png"
# loop seam: last frame | first frame | second frame (stacked)
N=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$B.mp4")
ffmpeg -loglevel error -y -i "$B.mp4" -vf "select='eq(n\,$((N-1)))+eq(n\,0)+eq(n\,1)',scale=960:540,tile=1x3" -frames:v 1 -vsync 0 "$D/seam.jpg"
# amplified |last - first| image
python tools/seamdiff.py "$B.mp4" $((N-1)) 0 "$D/seamdiff.png"
# numeric seam check per half (L = paper, R = cosmos). The paper changes every 24fps grain step (~4),
# so compare the seam pair against ordinary neighbouring pairs.
python - "$B.mp4" "$N" <<'PY'
import subprocess, sys
f, N = sys.argv[1], int(sys.argv[2])
def fr(n):
    return subprocess.run(['ffmpeg','-loglevel','error','-i',f,'-vf','select=eq(n\\,%d),scale=480:270' % n,'-vsync','0','-frames:v','1','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
def d(a,b):
    A,B=fr(a),fr(b); L=[abs(A[i]-B[i]) for i in range(len(A)) if i%480<230]; R=[abs(A[i]-B[i]) for i in range(len(A)) if i%480>250]
    return sum(L)/len(L), sum(R)/len(R)
for a,b in [(N-3,N-2),(N-2,N-1),(N-1,0),(0,1),(1,2),(2,3)]:
    l,r=d(a,b); print('d(%3d,%3d)  L %.2f  R %.2f%s' % (a,b,l,r,'   <- SEAM' if b==0 else ''))
PY
echo "frames=$N"
