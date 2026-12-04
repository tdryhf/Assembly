"""
shot.py : the common runner every shot script uses.

    from shot import *                      # kit + cast + sets + props + this
    T = timing('s02')                       # T.N (length), T.E (events), T.F0, T.F1
    def build(): ... return scene
    if __name__ == '__main__': run('s02', build, look='then')

look = 'then' | 'break' | 'now' | dict | fn(frame) -> look (use blend_look for transitions).
"""
import sys, os, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from kit import *
from cast import *
from sets import *
from props import *

TL = json.load(open(os.path.join(ROOT, 'timeline.json')))
BEAT = TL['frames_per_beat']

class timing:
    def __init__(self, sid):
        sh = next(s for s in TL['shots'] if s['id'] == sid)
        self.id, self.N, self.E, self.start, self.act = sid, sh['len'], sh['events'], sh['start'], sh['act']
        self.F0, self.F1 = 0, sh['len'] - 1
    def __getitem__(self, k): return self.E[k]

def _args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument('--q', default='draft'); p.add_argument('--frames', default=None)
    p.add_argument('--out', default=None); p.add_argument('--blend', default=None)
    p.add_argument('--nograde', action='store_true'); p.add_argument('--spp', type=int, default=None)
    p.add_argument('--pct', type=int, default=None)
    return p.parse_args(a)

def parse_frames(spec, n):
    if spec in (None, 'all'): return list(range(n))
    out = []
    for part in spec.split(','):
        if '-' in part:
            a, b = part.split('-'); out += list(range(int(a), int(b) + 1))
        else: out.append(int(part))
    return [f for f in out if 0 <= f < n]

def blend_look(a, b, f0, f1):
    """look that crossfades from a to b between frames f0..f1"""
    import grade as G
    A, B = G.LOOKS[a], G.LOOKS[b]
    def fn(f):
        t = smoothstep(seg(f, f0, f1))
        out = {}
        for k in A:
            va, vb = A[k], B[k]
            out[k] = tuple(x + (y - x) * t for x, y in zip(va, vb)) if hasattr(va, '__len__') else va + (vb - va) * t
        return out
    return fn

def run(sid, build, look='then', default_frames=None):
    A = _args()
    T = timing(sid)
    t0 = time.time()
    sc = build()
    sc.frame_start, sc.frame_end = T.F0, T.F1
    print('%s built in %.1fs, %d objects' % (sid, time.time() - t0, len(bpy.data.objects)), flush=True)
    out = A.out or os.path.join(ROOT, 'renders', sid, A.q)
    os.makedirs(out, exist_ok=True)
    setup_render(A.q, T.F0, T.F1, spp=A.spp, pct=A.pct)
    if A.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.blend), compress=True)
    G = None
    if not A.nograde:
        try:
            import grade as G; os.makedirs(os.path.join(out, 'png'), exist_ok=True)
        except Exception as e: print('no grading:', e)
    for f in parse_frames(A.frames or default_frames, T.N):
        sc.frame_set(f)
        path = exr_path(out, sid, f); sc.render.filepath = path
        t = time.time(); bpy.ops.render.render(write_still=True)
        if G:
            rgb, mist = G.read_exr(path)
            lk = look(f) if callable(look) else look
            G.write(os.path.join(out, 'png', '%04d.png' % f), G.grade_array(rgb, mist, lk, T.start + f))
            if os.environ.get('BD_EXR_DIR'): os.remove(path)
        print('frame %d  %.1fs' % (f, time.time() - t), flush=True)
