"""
S17 . INT 2026 . The press is a stage.  96 frames, NOW.  Events: pop_1..pop_8 every beat from 0.
The S04 press, painted, ringed with bulbs, its die gone: a trapdoor stage. On every beat a child springs up through it as a
new career and the crown sign flips to match: ROCKSTAR, CRICKETER, PAINTER, FILMMAKER, CODER, DOCTOR (her choice now),
DANCER... and on the eighth beat the hero shoots up with her paper rocket: ANYTHING! Everyone jumps, confetti.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s17'); F0, F1 = T.F0, T.F1
POPS = [T['pop_%d' % i] for i in range(1, 9)]
CAREERS = [('ROCKSTAR', 'guitar', dict(top='indigo', bottom='#1a1a1a', girl=False)),
           ('CRICKETER', 'bat', dict(top='white', bottom='white', trim='parrot', girl=True)),
           ('PAINTER', 'brush', dict(top='lemon', bottom='sky', girl=False)),
           ('FILMMAKER', 'clapper', dict(top='plum', bottom='#1a1a1a', girl=True)),
           ('CODER', 'laptop', dict(top='parrot', bottom='indigo', girl=False)),
           ('DOCTOR', None, dict(top='white', bottom='peacock', trim='sky', girl=True)),
           ('DANCER', None, dict(top='rani', bottom='marigold', trim='lemon', girl=True)),
           ('ANYTHING!', 'rocket', None)]
SLOTS = [-.75, .75, -1.5, 1.5, -2.25, 2.25, -3.0]

def build():
    sc = reset(); rng = random.Random(1717)
    H = hall('now', -14, 14, 6.0, seed=9, pillars_front=False, lamps_x=[-8, 8])
    world('#9fd3ef', '#ffe7bd', '#c79a68', .45, mist=(10, 60))
    P = press('now', (0, 0, 0), None, None)
    for o in meshes_under(P['ram']):
        if o.name.startswith('die'): o.hide_render = True; o.hide_viewport = True
    bake(P['flywheel'], F0, F1, rot=lambda f: (90, 0, f * 6.0))
    # stage with a trapdoor under the press
    box((5.0, 2.4, .55), lacquer('vermilion'), .04, loc=(0, -.1, .275), name='stage')
    box((6.2, .14, .14), lacquer('marigold'), .02, loc=(0, -1.3, .56), name='stagelip')
    trap = cyl(.42, .02, lacquer('#1a1a1a', grain=0), .01, 32, loc=(0, -.1, .555), name='trap')
    bulb = glow('#ffe08a', 14, 'marquee')
    M = [TRS((x, -.7, z)) for x in np.arange(-2.8, 2.81, .35) for z in (8.05, 9.75)] + [TRS((x, -.7, z)) for x in (-2.85, 2.85) for z in np.arange(8.05, 9.8, .35)]
    tile(ball_me(.07, 10, 6), M, 'marqueebulbs', None, bulb)
    glow_anim(bulb, F0 - 1, F1 + 1, lambda f: 10 + 8 * (1 if (f // 3) % 2 else 0))
    # career signs on the crown, one per beat
    for i, (name, prop, _) in enumerate(CAREERS):
        r_, L, g = sign(name, 4.6, .9, (0, -.85, 8.9), '#F6E9CF', ['vermilion', 'rani', 'peacock', 'plum', 'parrot', 'indigo', 'rani', 'vermilion'][i], era='now', name='career', fill=.86)
        t0 = POPS[i]; t1 = POPS[i + 1] if i + 1 < len(POPS) else 10 ** 6
        hide_tree(r_, F0, F1, lambda f, t0=t0, t1=t1: not (t0 - 1 <= f < t1 - 1) if t0 > 0 else f >= t1 - 1)
        bake(r_, F0, F1, rot=lambda f, t0=t0: (-90 * (1 - back_out(seg(f, t0 - 1, t0 + 3), 1.6)) if t0 > 0 else 0, 0, 0))
    # the children
    kids = []
    for i, (name, prop, spec) in enumerate(CAREERS):
        t0 = POPS[i]
        if spec is None:
            S = dict(KIDS['hero'])
        else:
            S = kid_spec(1700 + i * 5); S.update(spec); S['dream'] = prop
            S['hair'] = 'girl' if S['girl'] else 'boy'
        K = kid(S, 'star', loc=(0, -.1, -1.2))
        if name == 'PAINTER':
            ball(1.0, lacquer('rani'), 24, 12, parent=K['head'], loc=(.1, 0, .9), scale=(.95, .95, .3), name='beret')
        if name == 'DOCTOR':
            st = empty('st', K['root'], (0, 0, .62)); stethoscope(st)
        if name == 'DANCER':
            for j in range(12):
                a = TAU * j / 12
                ball(.018, metal('brass', .25), 10, 6, parent=K['root'], loc=(math.cos(a) * .15, math.sin(a) * .15, .06), name='ghungroo')
        slot = SLOTS[i] if i < len(SLOTS) else 0.0
        def L(f, t0=t0, slot=slot, last=(i == 7)):
            if f < t0 - 1: return (0, -.1, -1.2)
            z = -1.2 + (1.2 + .55) * back_out(seg(f, t0 - 1, t0 + 3), 2.0)
            if last or f < t0 + 7: return (0, -.1, z + (.25 * max(0, math.sin(math.pi * seg(f, POPS[-1], POPS[-1] + 8))) if f >= POPS[-1] else 0))
            u = ease_io(seg(f, t0 + 7, t0 + 11))
            hop = .2 * math.sin(math.pi * u)
            jump = .25 * max(0, math.sin(math.pi * seg(f, POPS[-1], POPS[-1] + 8))) if f >= POPS[-1] else 0
            return (slot * u, -.1 - 1.0 * u, z + hop + jump + .5 * (1 - u) * 0)
        bake(K['root'], F0, F1, loc=L, rot=lambda f, t0=t0: (0, 0, 360 * ease_out(seg(f, t0 - 1, t0 + 4))))
        up = -165 if name in ('CRICKETER', 'PAINTER', 'ANYTHING!', 'DANCER') else -95
        bake(K['armR'], F0, F1, rot=lambda f, up=up, t0=t0: (up + 8 * math.sin(math.pi * (f - t0) / BEAT), -10, 0))
        bake(K['armL'], F0, F1, rot=lambda f, t0=t0, n=name: ((-165 if n in ('DANCER', 'ANYTHING!') else -40) + 10 * math.sin(f / 3), 12, 0))
        kids.append(K)
    # confetti on ANYTHING!
    paper_m = [paper(c, .2, .5, .3) for c in ['marigold', 'vermilion', 'rani', 'parrot', 'sky', 'lemon', 'ivory']]
    me = box_me((.07, .003, .05), 0, 1); J = POPS[-1]
    for k in range(160):
        p0 = Vector((rng.uniform(-2.2, 2.2), rng.uniform(-1, .5), 7.6))
        v = Vector((rng.uniform(-1.5, 1.5), rng.uniform(-1.5, .5), rng.uniform(0, 2)))
        dl = rng.uniform(0, 3); vt = rng.uniform(.5, .9)
        ob = obj(me, 'confetti', paper_m[k % len(paper_m)], None, tuple(p0), (0, 0, 0), .01)
        def L(f, p0=p0, v=v, dl=dl, vt=vt):
            t = max(0, f - J - dl) / FPS; e = 1 - math.exp(-t / .3)
            return tuple(p0 + v * .3 * e + Vector((.15 * math.sin(t * 7 + v.x), 0, -vt * (t - .3 * e))))
        w = Vector((rng.uniform(-900, 900), rng.uniform(-900, 900), rng.uniform(-600, 600)))
        bake(ob, F0, F1, loc=L, rot=lambda f, w=w: tuple(w * max(0, f - J) / FPS), scale=lambda f, dl=dl: 1.0 if f >= J + dl else .01)
    for s, c in ((-1, '#ff6fae'), (1, '#6fd3ff')):
        spot((s * 3, -4, 6), (0, -.3, 1), 1500, c, 30, .5, .2, 'stagespot')
    spot((0, -4.5, 7), (0, -.3, .6), 2500, 3600, 28, .5, .2, 'follow')
    sun((.5, .6, -.5), 2.5, 3800, 2.0)
    area((0, -9, 2), (0, 0, 2), 10, 400, 6200, name='fill')
    cam = camera((0, -6.2, 1.2), (0, 0, 4.3), 16, 8)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((0, -6.2 + .3 * ease_io(seg(f, 0, F1)), 1.2)) + shake(f, [(p, .012) for p in POPS[1:]] + [(POPS[-1], .04)], 9, 7)),
                lambda f: (0, 0, 4.3), focus=lambda f: (0, -.6, 1.2))
    return sc

if __name__ == '__main__':
    run('s17', build, 'now', default_frames='2,14,26,38,50,62,74,86,95')
