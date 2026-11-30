"""
S08 . INT 1986 . The sea of dolls.  72 frames, THEN.  Events: lamps_1..5 at 12, 24, 36, 48, 60.
Close on a row of grey dolls with DOCTOR and ENGINEER stamped on their chests, in the dark. The camera pulls back and
cranes up; on every lamp hit another bank of lamps slams on, deeper and wider, until there are thousands of them, all
the same, to the edge of sight. The despair peak.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s08'); F0, F1 = T.F0, T.F1
HITS = [T['lamps_%d' % i] for i in range(1, 6)]

def build():
    sc = reset(); rng = random.Random(808)
    box((300, 300, .2), concrete('#3b3d38', .3, .85, .5, '#1d1e1b'), 0, loc=(0, 60, -.1), name='floor')
    world('#141917', '#1d2421', '#090a09', .18, mist=(8, 70))
    # the sea: a hero row of real dolls, then thousands in one mesh
    for i, x in enumerate(np.arange(-2.7, 2.8, .9)):
        D = doll(['DOCTOR', 'ENGINEER'][i % 2], i % 3 == 0, 'frontdoll', loc=(x, .9, 0), rot=(0, 0, rng.uniform(-3, 3)))
    pts = []
    for y in np.arange(1.9, 70, 1.0):
        for x in np.arange(-36, 36.1, .9):
            if y < 2.5 and abs(x) < 3.2: continue
            pts.append((x + rng.uniform(-.04, .04), y + rng.uniform(-.04, .04), 0))
    crowd(pts, True, False, name='sea')
    # five banks of lamps, each a row of bulbs and one long soft light
    for i, h in enumerate(HITS):
        y = 2 + i * 8.5 + i * i * 1.2; z = 7.0 + i * .8
        bm = glow(mixc(kelvin(4300) + (1,), '#cfe3b0', .45), 0.0, 'bank%d' % i)
        def on(f, h=h):
            if f < h: return 0.0
            k = [1, .3, 1, .7, 1][min(int(f - h), 4)]
            return k
        glow_anim(bm, F0 - 1, F1 + 1, lambda f, on=on: 30 * on(f))
        M = [TRS((x, y, z)) for x in np.arange(-30, 30.1, 3.0)]
        tile(ball_me(.16, 12, 8), M, 'bulbs', None, bm)
        tile(lathe_me([(.06, .4), (.5, 0), (.55, -.08)], 24, 'shade', 40, cap=False), [TRS((x, y, z + .14)) for x in np.arange(-30, 30.1, 3.0)], 'shades', None,
             enamel('bottle', .35, .3, .5, .5))
        L = area((0, y, z - .3), (0, y, 0), 60, 0, 2400, 2.5, name='bank')
        L.data.color = mixc(kelvin(4300) + (1,), '#bcd6a0', .5)[:3]
        light_anim(L, F0, F1, lambda f, on=on, i=i: 6500 * (1 + .35 * i) * on(f))
    area((0, -10, 4), (0, 10, 0), 30, 220, 7000, name='coldfill')
    cam = camera((0, -1.4, 1.25), (0, 6, 1.0), 35, 5)
    def cl(f):
        t = ease_in(seg(f, 0, F1), 1.6)
        return tuple(Vector((0, lerp(-1.4, -12.0, t), lerp(1.25, 9.5, t))) + shake(f, [(h, .015) for h in HITS], 8, 6))
    bake_camera(cam, F0, F1, cl, lambda f: (0, lerp(6, 16, ease_in(seg(f, 0, F1), 1.6)), lerp(1.0, 0.0, ease_in(seg(f, 0, F1)))),
                lens=lambda f: lerp(35, 24, ease_io(seg(f, 0, F1))), focus=lambda f: (0, lerp(.9, 10, ease_in(seg(f, 0, F1), 1.6)), .6))
    return sc

if __name__ == '__main__':
    run('s08', build, 'then', default_frames='0,12,24,36,48,60,71')
