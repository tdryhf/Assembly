"""
S03 . INT 1986 . TIMEPASS.  48 frames, THEN.  Events: tumble_start 0, lid_slam 36.
The stolen dreams come tumbling off a tin chute into a dented bin stencilled TIMEPASS. The last one, the ball, bounces
on the rim, and the lid comes down: SLAM.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s03'); F0, F1 = T.F0, T.F1
SLAM = T['lid_slam']

def build():
    sc = reset(); rng = random.Random(303)
    hall('then', -12, 12, 6.0, seed=8, pillars_front=False, belt=False, lamps_x=[-4, 4])
    world('#1d2422', '#2c3631', '#0c0e0d', .3, mist=(6, 40))
    B = dustbin('then', (0, 0, 0))
    # lid: open, then slams at 36 with two small rebounds
    def lid(f):
        if f < SLAM - 7: return (-104 + 3 * math.sin(f / 5), 0, 0)
        if f <= SLAM: return (-104 * (1 - ease_in(seg(f, SLAM - 7, SLAM), 2.6)), 0, 0)
        t = (f - SLAM) / FPS
        return (-9 * math.exp(-10 * t) * abs(math.sin(TAU * 3.0 * t)), 0, 0)
    bake(B['lid_hinge'], F0, F1, rot=lid)
    # chute from the upper left
    tin = enamel('#55594f', .4, .4, .5, .7, coat=.2, streaks=1.0)
    ch = empty('chute', None, (-2.6, -.1, 3.25), (0, 32, 0))
    box((3.4, 1.0, .06), tin, .01, parent=ch, loc=(0, 0, 0), name='chute_floor')
    for s in (-1, 1):
        box((3.4, .06, .35), tin, .01, parent=ch, loc=(0, s * .5, .17), name='chute_side')
    # the dreams: slide off the chute lip and arc into the mouth of the bin, spinning
    kinds = ['guitar', 'kite', 'bat', 'drum', 'brush', 'flute', 'ball']
    lip = Vector((-1.2, -.1, 2.35))
    for i, k in enumerate(kinds):
        t0 = 1 + i * 3.4 if k != 'ball' else 21.0
        h = empty('fly_' + k, None, tuple(lip), (0, 0, 0), 2.2)
        DREAM_FN[k](parent=h)
        target = Vector((rng.uniform(-.35, .45), rng.uniform(-.3, .3), .9))
        v0 = Vector((rng.uniform(1.9, 2.6), rng.uniform(-.2, .2), rng.uniform(.8, 1.6)))
        spin_ = Vector((rng.uniform(-500, 500), rng.uniform(-400, 400), rng.uniform(-300, 300)))
        start = Vector((-3.6, -.1, 3.9))
        def L(f, t0=t0, v0=v0, start=start):
            if f < t0: return tuple(start)
            if f < t0 + 5:                         # slides down the chute
                u = ease_in(seg(f, t0, t0 + 5), 1.6); return tuple(start.lerp(lip, u))
            t = (f - t0 - 5) / FPS
            return tuple(lip + v0 * t + Vector((0, 0, -9.8 * .5 * t * t)))
        def R(f, t0=t0, spin_=spin_):
            t = max(0, f - t0 - 5) / FPS
            return tuple(Vector((0, -32, 0)) * (1 - seg(f, t0 + 3, t0 + 7)) + spin_ * t)
        if k == 'ball':      # the last one lands on the closing lid and gets batted away, out of frame
            hit = Vector((.3, -.2, 2.05))
            def L(f, t0=t0, start=start, hit=hit):
                if f < t0: return tuple(start)
                if f < t0 + 5: return tuple(start.lerp(lip, ease_in(seg(f, t0, t0 + 5), 1.6)))
                if f <= SLAM:
                    u = seg(f, t0 + 5, SLAM); tt = (SLAM - t0 - 5) / FPS
                    v = (hit - lip) / tt + Vector((0, 0, 4.9 * tt))
                    t = u * tt; return tuple(lip + v * t + Vector((0, 0, -4.9 * t * t)))
                t = (f - SLAM) / FPS
                return tuple(hit + Vector((3.2, -2.0, 4.2)) * t + Vector((0, 0, -4.9 * t * t)))
        bake(h, F0, F1, loc=L, rot=R)
    area((-3, -5, 5), (0, 0, 1.2), 4, 520, 3400, name='key')
    area((0, -8, 3), (0, 0, 1.2), 8, 300, 6200, name='fill')
    area((2.5, 4, 4), (0, 0, 1.5), 4, 600, 7600, name='rim')
    spot((0, -1.0, 7), (0, 0, 1.0), 900, 2400, 40, .5, .2, 'binlamp')
    cam = camera((.4, -5.6, 1.15), (-.2, 0, 1.65), 32, 5)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((.4 - .15 * seg(f, 0, F1), -5.6 + .35 * ease_io(seg(f, 0, SLAM)), 1.15))
                                             + shake(f, [(SLAM, .05)], 10, 6)),
                lambda f: (-.2 + .2 * ease_io(seg(f, 20, SLAM)), 0, 1.75 - .25 * ease_io(seg(f, 20, SLAM))), focus=lambda f: (0, -1.2, 1.4))
    # a puff of dust squeezed out under the lid
    P = puffs(4, 31); dust = cotton('#5E5C53', '#33322d', .2)
    for k in range(7):
        a = rad(-80 + k * 27); d = Vector((math.cos(a), math.sin(a) * .4 - .6, 0)).normalized()
        p0 = Vector((math.cos(a) * 1.2, -abs(math.sin(a)) * 1.0, 1.85))
        ob = obj(P[k % 4], 'dust', dust, None, tuple(p0), (k * 30, k * 50, 0), .01)
        bake(ob, F0, F1, loc=lambda f, p0=p0, d=d: tuple(p0 + d * 1.4 * (1 - math.exp(-max(0, f - SLAM) / 4.0))),
             scale=lambda f, k=k: .01 if f < SLAM else (.12 + .32 * (1 - math.exp(-(f - SLAM) / 3))) * (1 - .95 * seg(f, SLAM + 4, F1 + 2)))
    return sc

if __name__ == '__main__':
    run('s03', build, 'then', default_frames='0,12,24,34,36,40,47')
