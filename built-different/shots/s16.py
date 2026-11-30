"""
S16 . INT 2026 . WAAH!  72 frames, NOW.  Events: heads_snap 24, waah_jump 36, confetti 36.
The S07 hall, the same girl dancing in the same pool of light, but the room is sunlit and the grown-ups wear colour.
Their backs are turned... every head snaps round (24)... one held breath... and the whole hall LEAPS up cheering (36):
confetti cannons, the neon flips to WAAH!, and she keeps on dancing.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s07 import DANCER

T = timing('s16'); F0, F1 = T.F0, T.F1
SNAP, JUMP = T['heads_snap'], T['waah_jump']
PAPER = ['marigold', 'vermilion', 'rani', 'parrot', 'sky', 'lemon', 'ivory', 'peacock']

def build():
    sc = reset(); rng = random.Random(1616)
    box((60, 60, .2), wood('#D9B27C', '#B48550', .6, .5, .3, 'X'), 0, loc=(0, 10, -.1), name='floor')
    world('#9fd3ef', '#ffe7bd', '#c79a68', .55, mist=(12, 60))
    stone = lacquer('#E9D9B8', rough=.5, coat=.2)
    for r in range(5):
        box((22, 1.3, .5 * (r + 1)), stone, .02, loc=(0, 3.4 + 1.25 * r, .25 * (r + 1)), name='tier')
    box((24, .3, 6), brickmat('#C8664A', '#8C3F2C', .05), 0, loc=(0, 10.2, 3), name='backwall')
    for x in (-8, -3, 3, 8):
        box((2.2, .1, 2.0), grimy_glass('#FFE6A8', 3.0, .05, .1), 0, loc=(x, 10.0, 4.4), name='sunwindow')
    for r in range(4):
        for c in range(11):
            x = -6.0 + c * 1.2 + (.6 if r % 2 else 0) + rng.uniform(-.1, .1)
            if abs(x) > 6.4: continue
            y = 3.25 + 1.25 * r; z = .5 * (r + 1)
            g = rng.random() < .45
            spec = dict(girl=g, skin=rng.choice(SKINS), top=rng.choice(BRIGHT), bottom=rng.choice(BRIGHT), trim=rng.choice(BRIGHT),
                        hair='girl' if g else 'boy', hair_c=rng.choice(['hair', 'hairbrown', 'hairgrey']))
            K = adult(spec, 'adult', loc=(x, y, z), rot=(0, 0, 180 + rng.uniform(-6, 6)), glasses=rng.random() < .4,
                      moustache=(not g) and rng.random() < .5, bindi='vermilion' if g else None, mood='flat', scale=1.5)
            jit = rng.choice([0, 0, 0, 1, -1]); jd = rng.uniform(0, 2.5); hgt = rng.uniform(.35, .6)
            bake(K['head'], F0, F1, rot=lambda f, jit=jit: (8 * seg(f, SNAP + jit, SNAP + jit + 2) * (1 - seg(f, JUMP, JUMP + 4)), 0,
                                                       180 * back_out(seg(f, SNAP + jit - 2, SNAP + jit + 1), 1.2)))
            base = Vector((x, y, z))
            def jl(f, base=base, jd=jd, hgt=hgt):
                t = (f - JUMP - jd) / FPS
                hop = hgt * max(0, 4 * (t / .5) * (1 - t / .5)) if 0 <= t <= .5 else 0
                t2 = (f - JUMP - jd - 14) / FPS
                hop2 = hgt * .5 * max(0, 4 * (t2 / .4) * (1 - t2 / .4)) if 0 <= t2 <= .4 else 0
                return tuple(base + Vector((0, 0, hop + hop2)))
            bake(K['root'], F0, F1, loc=jl)
            up = rng.uniform(150, 175)
            bake(K['armL'], F0, F1, rot=lambda f, up=up, jd=jd: (-6 - (up - 6) * ease_out(seg(f, JUMP + jd - 2, JUMP + jd + 3)), 8 + 14 * math.sin(f / 3) * seg(f, JUMP + 8, JUMP + 12), 0))
            bake(K['armR'], F0, F1, rot=lambda f, up=up, jd=jd: (-6 - (up - 6) * ease_out(seg(f, JUMP + jd - 2, JUMP + jd + 3)), -8 - 14 * math.sin(f / 3 + 1) * seg(f, JUMP + 8, JUMP + 12), 0))
            for k, m in K['mouth'].items():
                bake(m, F0, F1, hide=lambda f, k=k, jd=jd: (k != 'flat') if f < JUMP + jd - 1 else (k != 'o') if f < JUMP + jd + 10 else (k != 'happy'))
    # neon: LOG KYA KAHENGE? ... flips to WAAH!
    g1, L1, n1 = neon('LOG KYA KAHENGE?', (0, 9.9, 5.6), 9.0, '#ff3524', 'arialbd.ttf')
    glow_anim(n1, F0 - 1, F1 + 1, lambda f: 10 if f < JUMP - 1 else 0)
    hide_tree(g1, F0, F1, lambda f: f >= JUMP)
    g2, L2, n2 = neon('WAAH!', (0, 9.9, 5.6), 6.5, '#F5A300', 'arialbd.ttf')
    glow_anim(n2, F0 - 1, F1 + 1, lambda f: 0 if f < JUMP else 22 * (1 + .25 * math.sin(f * 1.4)))
    hide_tree(g2, F0, F1, lambda f: f < JUMP)
    bake(g2, F0, F1, scale=lambda f: max(.001, back_out(seg(f, JUMP, JUMP + 5), 2.2)))
    # the dancer keeps dancing
    K = kid(DANCER, 'dancer', loc=(0, -.9, 0))
    bake(K['root'], F0, F1, loc=lambda f: (0, -.9, .05 * abs(math.sin(math.pi * f / 6))), rot=lambda f: (0, 0, 24 * f * (1 - .5 * seg(f, SNAP, JUMP)) if f < SNAP else 24 * SNAP + 12 * (f - SNAP)))
    bake(K['armL'], F0, F1, rot=lambda f: (-30 - 120 * seg(f, JUMP, JUMP + 4), 70 + 15 * math.sin(f / 3), 0))
    bake(K['armR'], F0, F1, rot=lambda f: (-30 - 120 * seg(f, JUMP, JUMP + 4), -70 - 15 * math.sin(f / 3), 0))
    bake(K['head'], F0, F1, rot=lambda f: (-14, 0, 0))
    for i in range(12):
        a = TAU * i / 12
        ball(.018, metal('brass', .25), 10, 6, parent=K['root'], loc=(math.cos(a) * .15, math.sin(a) * .15, .06), name='ghungroo')
    spot((0, -.9, 7.0), (0, -.9, 0), 2200, 3600, 30, .25, .05, 'spot')
    # confetti cannons on both sides
    paper_m = [paper(c, .2, .5, .3) for c in PAPER]
    me = box_me((.07, .003, .05), 0, 1)
    for k in range(240):
        s = -1 if k % 2 else 1
        p0 = Vector((s * 3.6, -1.2, .6))
        v = Vector((-s * rng.uniform(.8, 3.2), rng.uniform(-.5, 3.0), rng.uniform(5.0, 9.0)))
        tau = rng.uniform(.25, .45); vt = rng.uniform(.5, .9); dl = rng.uniform(0, 3)
        ob = obj(me, 'confetti', paper_m[k % len(paper_m)], None, tuple(p0), (0, 0, 0), .01)
        def L(f, p0=p0, v=v, tau=tau, vt=vt, dl=dl):
            t = max(0, f - JUMP - dl) / FPS
            e = 1 - math.exp(-t / tau)
            return tuple(p0 + Vector((v.x, v.y, v.z)) * tau * e + Vector((.15 * math.sin(t * 7 + v.x), 0, -vt * (t - tau * e))))
        w = Vector((rng.uniform(-900, 900), rng.uniform(-900, 900), rng.uniform(-600, 600)))
        bake(ob, F0, F1, loc=L, rot=lambda f, w=w: tuple(w * max(0, f - JUMP) / FPS), scale=lambda f, dl=dl: 1.0 if f >= JUMP + dl else .01, step=1)
    for s in (-1, 1):
        cyl(.18, .9, lacquer('rani'), .03, 24, loc=(s * 3.6, -1.2, 0), rot=(0, s * 15, 0), name='cannon')
    sun((.3, -.8, -.5), 2.5, 3800, 2.0)
    area((0, -6, 3), (0, 4, 1.5), 10, 500, 6000, name='fill')
    area((0, 12, 6), (0, 4, 1.5), 12, 400, 3800, name='rim')
    cam = camera((.55, -4.7, 1.05), (0, 4, 2.1), 26, 5)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((.55 - .2 * seg(f, 0, F1), -4.7 - .6 * ease_io(seg(f, JUMP, F1)), 1.05 + .3 * ease_io(seg(f, JUMP, F1)))) + shake(f, [(SNAP, .02), (JUMP, .04)], 10, 8)),
                lambda f: (0, 4, 2.1 + .4 * ease_io(seg(f, JUMP, F1))), focus=lambda f: (0, 3, 1.6))
    return sc

if __name__ == '__main__':
    run('s16', build, 'now', default_frames='0,12,24,30,36,42,54,71')
