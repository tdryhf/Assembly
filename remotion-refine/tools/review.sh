#!/usr/bin/env bash
# Usage: tools/review.sh renders/rN-KyaBanega-60fps.mp4 rN
# Writes renders/_review/rN/: contact sheet, key frames, side-by-side vs the original FINAL, seam strip + numeric seam check.
set -e
cd "$(dirname "$0")/.."
F="$1"; N="$2"; D="renders/_review/$N"; mkdir -p "$D"; rm -f "$D"/*
ORIG="original-output/slide1-FINAL.mp4"
ffmpeg -loglevel error -y -i "$F" -vf "fps=2,scale=480:270,tile=4x5:padding=4:color=white" -frames:v 1 "$D/contact.jpg"
# key moments: rest, lift, mid-flight paper, crossing, landing, ? drawn, hold, un-set, re-ink
for ts in 0.5 1.8 2.5 3.0 3.6 4.35 5.2 7.0 9.0 9.5; do
  ffmpeg -loglevel error -y -ss $ts -i "$F" -frames:v 1 "$D/k_$ts.png"
  ffmpeg -loglevel error -y -ss $ts -i "$ORIG" -ss $ts -i "$F" -filter_complex "[0:v]scale=960:540[a];[1:v]scale=960:540[b];[a][b]vstack" -frames:v 1 "$D/cmp_$ts.jpg"
done
NF=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$F")
ffmpeg -loglevel error -y -i "$F" -vf "select='eq(n\,$((NF-1)))+eq(n\,0)+eq(n\,1)',scale=960:540,tile=1x3" -frames:v 1 -fps_mode passthrough "$D/seam.jpg"
python - "$F" "$NF" <<'PY'
import subprocess, sys
f, N = sys.argv[1], int(sys.argv[2])
def fr(n):
    return subprocess.run(['ffmpeg','-loglevel','error','-i',f,'-vf','select=eq(n\\,%d),scale=480:270' % n,'-fps_mode','passthrough','-frames:v','1','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
def d(a,b):
    A,B=fr(a),fr(b); L=[abs(A[i]-B[i]) for i in range(len(A)) if i%480<230]; R=[abs(A[i]-B[i]) for i in range(len(A)) if i%480>250]
    return sum(L)/len(L), sum(R)/len(R)
for a,b in [(N-3,N-2),(N-2,N-1),(N-1,0),(0,1),(1,2)]:
    l,r=d(a,b); print('d(%3d,%3d)  paper %.2f  cosmos %.2f%s' % (a,b,l,r,'   <- SEAM' if b==0 else ''))
PY
echo "frames=$NF"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,bit_rate -of compact "$F"
ffmpeg -hide_banner -i "$F" -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2
