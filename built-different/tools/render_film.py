"""
render_film.py Q [shot ...]   render the whole film (or the shots named) at quality Q, resumable.

The same job as render_film.sh, without bash, so it also runs on Windows: RENDER_ON_PC.bat runs it with Blender's own
Python. Frames that already have a graded PNG in renders/<shot>/<Q>/png/ are skipped, so the window can be closed and
the script started again at any time. A finished shot is encoded to renders/<shot>/<Q>/<shot>_<Q>.mp4 and then counts
as done (delete that MP4 to render the shot again). While it runs it keeps Windows from going to sleep.

Environment: BLENDER=path to blender(.exe) (else blender on the PATH), CRF=16 (per-shot MP4 quality), DROP_PNG=1
(delete a shot's PNGs once its MP4 exists), BD_DEVICE=CPU|CUDA (see src/kit.py), FFMPEG (see tools/ff.py).
"""
import os, sys, json, time, glob, shutil, subprocess, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from ff import ffmpeg

TL = json.load(open(os.path.join(ROOT, 'timeline.json'), encoding='utf-8'))
LEN = {s['id']: s['len'] for s in TL['shots']}
q = sys.argv[1] if len(sys.argv) > 1 else 'preview'
shots = [s.lower() for s in sys.argv[2:]] or list(LEN)
if q not in ('hd', 'final', 'preview', 'still', 'draft', 'anim'):
    raise SystemExit('unknown quality %r: use hd, final or preview (then the shots, if not all)' % q)
bad = [s for s in shots if s not in LEN]
if bad: raise SystemExit('unknown shot(s) %s: use s01 ... s18' % ' '.join(bad))
BLENDER = os.environ.get('BLENDER') or shutil.which('blender')
if not BLENDER or not os.path.exists(BLENDER): raise SystemExit('Blender not found: set BLENDER to the path of blender.exe')
ffmpeg()                                            # fail now, not after the first shot, if there is no ffmpeg

if os.name == 'nt':                                  # keep the PC awake (the screen may still switch off) until we exit
    import ctypes
    ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(0x80000001))   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED

def png_ok(p):
    """a whole PNG, not one cut off when the render was stopped"""
    try:
        with open(p, 'rb') as f:
            f.seek(-12, 2); return f.read().endswith(b'IEND\xaeB`\x82')
    except OSError: return False

def ranges(fs):
    out, i = [], 0
    while i < len(fs):
        j = i
        while j + 1 < len(fs) and fs[j + 1] == fs[j] + 1: j += 1
        out.append(str(fs[i]) if i == j else '%d-%d' % (fs[i], fs[j])); i = j + 1
    return ','.join(out)

def paths(s):
    d = os.path.join(ROOT, 'renders', s, q)
    return d, os.path.join(d, 'png'), os.path.join(d, '%s_%s.mp4' % (s, q))

def done_frames(s):
    d, png, mp4 = paths(s)
    if os.path.exists(mp4): return LEN[s]
    return len(glob.glob(os.path.join(png, '[0-9][0-9][0-9][0-9].png')))

total = sum(LEN[s] for s in shots)
done = sum(done_frames(s) for s in shots)
recent = collections.deque(maxlen=12)
print('Quality %s, %d shots, %d of %d frames already done. Close this window any time; run it again to carry on.'
      % (q, len(shots), done, total), flush=True)

for s in shots:
    d, png, mp4 = paths(s)
    if os.path.exists(mp4): print('=== %s already done' % s, flush=True); continue
    os.makedirs(png, exist_ok=True)
    for p in glob.glob(os.path.join(png, '[0-9][0-9][0-9][0-9].png')):
        if not png_ok(p): os.remove(p); done -= 1
    missing = [f for f in range(LEN[s]) if not os.path.exists(os.path.join(png, '%04d.png' % f))]
    if missing:
        print('=== %s  %s  %d/%d frames to render' % (s, time.strftime('%H:%M:%S'), len(missing), LEN[s]), flush=True)
        cmd = [BLENDER, '-b', '--python-exit-code', '1', '-P', os.path.join(ROOT, 'shots', s + '.py'), '--',
               '--q', q, '--frames', ranges(missing)]
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace',
                             bufsize=1)
        for line in p.stdout:
            line = line.rstrip()
            if line.startswith('frame '):
                f, sec = line.split()[1], float(line.split()[2].rstrip('s'))
                done += 1; recent.append(sec)
                left = (total - done) * sum(recent) / len(recent)
                print('%s frame %3s  %5.1fs   film %d/%d (%d%%)   about %.1f h left'
                      % (s, f, sec, done, total, 100 * done // total, left / 3600), flush=True)
            elif line.startswith('render device:'):
                print(line + ('   <-- WARNING: not using the graphics card, this will be very slow' if line.endswith('CPU') else ''),
                      flush=True)
            elif any(k in line for k in ('Error', 'Traceback', 'Exception')) and 'EW initialization failed' not in line:
                print(line, flush=True)
        p.wait()
    have = sum(png_ok(os.path.join(png, '%04d.png' % f)) for f in range(LEN[s]))
    if have != LEN[s]: raise SystemExit('!!! %s has %d/%d frames, stopping (see the messages above)' % (s, have, LEN[s]))
    for e in glob.glob(os.path.join(d, '*.exr')): os.remove(e)
    part = mp4[:-4] + '.part.mp4'                     # a half-written MP4 must never count as a finished shot
    subprocess.run([ffmpeg(), '-y', '-loglevel', 'error', '-framerate', '24', '-start_number', '0',
                    '-i', os.path.join(png, '%04d.png'), '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264',
                    '-preset', 'slow', '-crf', os.environ.get('CRF', '16'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                    part], check=True)
    os.replace(part, mp4)
    print('=== %s done %s -> %s' % (s, time.strftime('%H:%M:%S'), os.path.relpath(mp4, ROOT)), flush=True)
    if os.environ.get('DROP_PNG') == '1': shutil.rmtree(png)

print('=== all shots rendered %s' % time.strftime('%H:%M:%S'), flush=True)
