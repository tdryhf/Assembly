"""
joins.py : the PowerPoint joins as the audience sees them, on the encoded videos.
    python3 tools/joins.py
For each join (last decoded frame of beat k -> first decoded frame of beat k+1) prints the step across it next to the
ordinary frame-to-frame steps either side. tools/seams.cjs proves the rendered frames match exactly; this checks that
the encode kept it that way (the film grain changes every few frames, so a join only has to look like an ordinary step,
plus at most the grain refresh of the next video's first keyframe).
"""
import os, subprocess, numpy as np

V = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'video', 'totd-beat%d.mp4')


def nframes(p):
    return int(subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
                                        'stream=nb_read_frames', '-of', 'csv=p=0', p]).decode().strip())


def grab(p, i0, cnt):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', p, '-vf', 'select=between(n\\,%d\\,%d)' % (i0, i0 + cnt - 1),
                                   '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'])
    return np.frombuffer(raw, np.uint8).reshape(-1, 1080, 1920, 3).astype(float)


def step(a, b):
    d = np.abs(a - b).mean(2)
    return d.mean(), np.percentile(d, 99)


bad = 0
for k in (1, 2, 3):
    n = nframes(V % k)
    A, B = grab(V % k, n - 3, 3), grab(V % (k + 1), 0, 3)
    before, across, after = step(A[1], A[2]), step(A[2], B[0]), step(B[0], B[1])
    ok = across[0] < 4 and across[1] < 20      # a cut or a jump would be tens of levels over much of the frame
    bad += not ok
    print('beat %d -> %d   before: mean %.2f p99 %4.1f | ACROSS: mean %.2f p99 %4.1f | after: mean %.2f p99 %4.1f   %s'
          % (k, k + 1, *before, *across, *after, 'OK' if ok else 'JUMP'))
raise SystemExit(1 if bad else 0)
