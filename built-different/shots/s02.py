"""
S02 . INT 1986 . The claws.  96 frames, THEN.
Events: claw_1 36, claw_2 48, claw_3 60, claw_4 72, hero_hides_rocket 84.

We ride sideways along the belt with five happy children who hold their dreams up and bob to the machine's beat.
Behind them: DREAMS NOT ALLOWED. On each claw beat a grab drops out of the dark, bites one dream and yanks it away;
that child's arm falls and the face falls with it. The hero, last in the row, watches it come down the line and at 84
whips her paper rocket behind her back.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s02'); F0, F1 = T.F0, T.F1
V = 1.0 / FPS
CLAWS = [T['claw_1'], T['claw_2'], T['claw_3'], T['claw_4']]
HIDE = T['hero_hides_rocket']

def build():
    sc = reset(); rng = random.Random(202)
    H = hall('then', -16, 22, 5.0, seed=6, pillars_front=False)
    belt_run(H['slats'], F0, F1, lambda f: V * f)
    world('#1d2422', '#2c3631', '#0c0e0d', .35, mist=(6, 40))
    fill = area((0, -9, 6), (0, 0, 1.2), 8, 650, 5200, name='fill')
    rim = area((0, 3.5, 3.2), (0, 0, 1.0), 6, 650, 7600, 1.5, name='rim')
    key = area((-4, -5, 5), (0, 0, 1.2), 3, 420, 3400, name='key')
    for l in (fill, rim, key):
        p0 = l.location.copy(); bake(l, F0, F1, loc=lambda f, p0=p0: (p0.x + V * f, p0.y, p0.z))      # cold rim from behind
    for i, (x, t) in enumerate(((-12, 'DREAMS NOT ALLOWED'), (-1, 'NO TIMEPASS'), (10, 'DREAMS NOT ALLOWED'), (20, 'KEEP LINE MOVING'))):
        sign(t, 4.6 if len(t) > 12 else 3.2, .75, (x, 4.85, 3.75), name='wallsign')
    # the row: four children who will lose their dreams, then the hero
    xs = [-1.75, -.875, 0.0, .875, 1.75]
    kids = []
    dreams = ['guitar', 'kite', 'bat', 'drum']
    for i, x in enumerate(xs):
        if i < 4:
            sp = kid_spec(40 + i * 3); sp['dream'] = dreams[i]
        else:
            sp = KIDS['hero']
        K = kid(sp, 'kid%d' % i, loc=(x, 0, BELT_Z), rot=(0, 0, rng.uniform(-8, 8)))
        K['x0'] = x; K['ph'] = rng.uniform(0, TAU); kids.append(K)
    # already-robbed children leaving on the right, still-hopeful ones arriving on the left
    for j, x in enumerate((2.75, 3.7, 4.65)):
        sp = kid_spec(60 + j); sp['dream'] = None
        K = kid(sp, 'robbed', loc=(x, 0, BELT_Z), mood='sad', dream=False)
        bake(K['root'], F0, F1, loc=lambda f, x=x: (x + V * f, 0, BELT_Z))
        bake(K['head'], F0, F1, rot=lambda f: (18, 0, 0))
    for j, x in enumerate((-2.75, -3.7)):
        sp = kid_spec(70 + j)
        K = kid(sp, 'next', loc=(x, 0, BELT_Z))
        ph = rng.uniform(0, 6)
        bake(K['root'], F0, F1, loc=lambda f, x=x, ph=ph: (x + V * f, 0, BELT_Z + .012 * abs(math.sin(math.pi * (f + ph) / BEAT))))
        bake(K['armR'], F0, F1, rot=lambda f, ph=ph: (-155 + 6 * math.sin(math.pi * (f + ph) / BEAT), -8, 0))
    # claws
    for i, e in enumerate(CLAWS):
        K = kids[i]; x0 = K['x0']
        C = claw_rig('claw%d' % i, 'then', loc=(x0, 0, 10.5))
        DOWN = 6.75
        def cz(f, e=e):
            if f < e - 6: return 10.5
            if f <= e: return 10.5 - (10.5 - DOWN) * ease_in(seg(f, e - 6, e), 2.0)
            if f <= e + 3: return DOWN + .04 * math.sin((f - e) * 2.5)
            return DOWN + (11.5 - DOWN) * ease_in(seg(f, e + 3, e + 10), 2.2)
        bake(C['root'], F0, F1, loc=lambda f, x0=x0, cz=cz: (x0 + V * f, 0, cz(f)),
             rot=lambda f, e=e: (0, 0, 25 * seg(f, e - 6, e + 10)))
        set_claw(C, F0, F1, lambda f, e=e: 1.0 if f < e else 1 - ease_out(seg(f, e, e + 2)))
        cp = dream_copy(dreams[i], C['grip'], 1.45, (180, 0, 0))
        cp.location = (0, 0, .62)
        hide_tree(cp, F0, F1, lambda f, e=e: f < e + 2)
        hide_tree(K['dream'], F0, F1, lambda f, e=e: f >= e + 2)
        animate_victim(K, e)
    animate_hero(kids[4])
    # camera rides along with the row, a slow push toward the hero at the end
    cam = camera((0, -4.9, 1.5), (0, 0, 1.5), 40, 4)
    bake_camera(cam, F0, F1,
                lambda f: tuple(Vector((V * f + .45 * ease_io(seg(f, 70, F1 + 6)), -4.9 + .7 * ease_io(seg(f, 66, F1 + 6)), 1.5))
                                + shake(f, [(e, .012) for e in CLAWS], 9, 6) + wander(f, .008, .3, 2.0)),
                lambda f: (V * f + .5 * ease_io(seg(f, 70, F1 + 6)), 0, 1.5 - .12 * ease_io(seg(f, 70, F1))),
                focus=lambda f: (V * f + 1.75 * ease_io(seg(f, 74, 84)), -.2, 1.2))
    return sc

def bob(f, ph, amp=.014):
    return amp * abs(math.sin(math.pi * (f + ph) / BEAT))

def animate_victim(K, e):
    x0, ph = K['x0'], K['ph']
    alive = lambda f: 1.0 - seg(f, e + 2, e + 4)
    bake(K['root'], F0, F1, loc=lambda f: (x0 + V * f, 0, BELT_Z + bob(f, ph) * alive(f)),
         rot=lambda f: (6 * spring(f, e + 2, 1, 3, 5), 0, 4 * math.sin(f / 15 + ph)))
    def armR(f):
        if f < e + 2: return (-158 + 7 * math.sin(math.pi * (f + ph) / BEAT), -8, 0)
        t = ease_out(seg(f, e + 2, e + 9))
        return (lerp(-170, -8, t) + 10 * spring(f, e + 9, 1, 3, 6), lerp(-8, 6, t), 0)
    bake(K['armR'], F0, F1, rot=armR)
    bake(K['armL'], F0, F1, rot=lambda f: (-12 + 5 * math.sin(f / 9 + ph) * alive(f), 8, 0))
    bake(K['head'], F0, F1, rot=lambda f: (-14 * (1 - seg(f, e - 6, e)) + 24 * ease_io(seg(f, e + 4, e + 12)) - 20 * seg(f, e - 6, e) * (1 - seg(f, e + 2, e + 6)), 0,
                                           6 * math.sin(f / 13 + ph)))
    set_mood(K, 'sad', F0, F1, at=e + 4)
    # a beat of shock first
    for k, m in K['mouth'].items():
        bake(m, F0, F1, hide=lambda f, k=k: (k != 'happy') if f < e + 2 else ((k != 'o') if f < e + 7 else (k != 'sad')))

def animate_hero(K):
    x0, ph = K['x0'], K['ph']
    bake(K['root'], F0, F1, loc=lambda f: (x0 + V * f, 0, BELT_Z + bob(f, ph) * (1 - seg(f, 56, 62))),
         rot=lambda f: (0, 0, -10 + 22 * ease_io(seg(f, HIDE - 3, HIDE + 4)) - 18 * ease_io(seg(f, 50, 58)) * (1 - seg(f, HIDE - 3, HIDE + 2))))
    # she watches the claws come down the line (head turns toward them), then whips the rocket behind her back
    bake(K['head'], F0, F1, rot=lambda f: (-10 + 14 * ease_io(seg(f, 74, 80)) - 8 * ease_io(seg(f, HIDE, HIDE + 6)), 0,
                                           -38 * ease_io(seg(f, 34, 42)) + 10 * ease_io(seg(f, 74, 80)) + 28 * ease_io(seg(f, HIDE, HIDE + 6))))
    def armR(f):
        if f < HIDE - 2: return (-160 + 6 * math.sin(math.pi * (f + ph) / BEAT) * (1 - seg(f, 56, 62)), -8, 0)
        t = back_out(seg(f, HIDE - 2, HIDE + 3), 1.4)
        return (lerp(-160, 52, t), lerp(-8, 10, t), 0)
    bake(K['armR'], F0, F1, rot=armR)
    bake(K['armL'], F0, F1, rot=lambda f: (lerp(-10, 35, ease_io(seg(f, HIDE - 1, HIDE + 4))), lerp(8, -16, ease_io(seg(f, HIDE - 1, HIDE + 4))), 0))
    bake(K['dream'], F0, F1, rot=lambda f: (180 - 120 * ease_io(seg(f, HIDE - 2, HIDE + 4)), 0, 0))
    for k, m in K['mouth'].items():
        bake(m, F0, F1, hide=lambda f, k=k: (k != 'happy') if f < 40 else ((k != 'o') if f < HIDE + 2 else (k != 'flat')))

if __name__ == '__main__':
    run('s02', build, 'then', default_frames='0,36,40,60,84,95')
