"""
S13 . 1986 -> 2026.  24 frames, NOW.  Events: flaps_start 0, flaps_land 18.
A railway split-flap board in warm sunlight clatters from 1986 to 2026. The last flap lands on 18; a little bell lamp pings.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s13'); F0, F1 = T.F0, T.F1
LAND = T['flaps_land']
FROM, TO = '1986', '2026'

def seq(a, b, full=False):
    a, b = int(a), int(b); out = [a]
    while out[-1] != b or (full and len(out) < 11):
        out.append((out[-1] + 1) % 10)
        if full and len(out) == 11: break
    return out

def build():
    sc = reset()
    world('#f4c27e', '#ffdba6', '#6b5038', .6, mist=(20, 100))
    housing = lacquer('#1b2a3a', rough=.35)
    box((3.6, .5, 1.6), housing, .06, loc=(0, .25, 0), name='housing')
    box((3.9, .3, 1.9), lacquer('marigold'), .08, loc=(0, .4, 0), name='bezel')
    box((3.0, .1, .32), lacquer('ivory'), .03, loc=(0, -.05, 1.12), name='titleplate')
    text('YEAR', lacquer('vermilion', grain=0), 'impact.ttf', 1, .03, .006, 1, 1.1, 6, loc=(0, -.12, 1.12), width=.9)
    lamp = glow('#ffe08a', .2, 'pinglamp')
    ball(.09, lamp, 20, 12, loc=(1.55, -.1, 1.12), name='ping')
    glow_anim(lamp, F0 - 1, F1 + 1, lambda f: .2 if f < LAND else .2 + 30 * math.exp(-(f - LAND) / 2.5))
    for d in range(4):
        x = -1.2 + d * .8
        box((.7, .12, 1.05), plain('#070707', .8), 0, loc=(x, .02, 0), name='slot')
        s = seq(FROM[d], TO[d], full=(FROM[d] == TO[d]))
        n = len(s) - 1
        if n == 0: n = 1; s = [int(FROM[d]), int(TO[d])]
        start = 0 if d == 3 else LAND - 2 * n
        per = (LAND - start) / n
        for k in range(n):
            c = flap_card(str(s[k]), str(s[k + 1]), name='card%d_%d' % (d, k))
            c.location = (x, -.07, 0)
            t0 = start + k * per; t1 = t0 + per * .9
            bake(c, F0, F1, rot=lambda f, t0=t0, t1=t1: (-180 * ease_in(seg(f, t0, t1), 1.6) + (3 * spring(f, t1, 1, 6, 9) if k == n - 1 else 0), 0, 0))
            hide_tree(c, F0, F1, lambda f, k=k, t0=t0, t1=t1, n=n: (f < t0 and k > 0) or (f >= t1 + 1 and k < n - 1))
        last = flap_card(str(s[-1]), None, name='card%d_last' % d); last.location = (x, -.066, 0)
        tf = start + (n - 1) * per + per * .9
        hide_tree(last, F0, F1, lambda f, tf=tf: f < tf + 1)
    sun((.6, .7, -.4), 3.5, 3600, 2.0)
    area((-3, -4, 2), (0, 0, 0), 4, 300, 5200, name='fill')
    cam = camera((.5, -5.6, .45), (0, 0, .28), 50, 5.6)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((.5 - .2 * ease_io(seg(f, 0, F1)), -5.6 + .5 * ease_io(seg(f, 0, F1)), .45)) + shake(f, [(LAND, .01)], 10, 8)),
                lambda f: (0, 0, .28), focus=lambda f: (0, -.1, 0))
    return sc

if __name__ == '__main__':
    run('s13', build, 'now', default_frames='0,6,12,16,18,23')
