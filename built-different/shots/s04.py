"""
S04 . INT 1986 . The press: DOCTOR / ENGINEER.  96 frames, THEN.
Events: slam_doctor_1 12, slam_engineer_1 36, slam_doctor_2 60, slam_engineer_2 84.
Dead-symmetrical, low and wide. The belt indexes one frightened colour child under the die every two beats.
KA-CHUNK: the bell swallows the child; when it lifts, a grey doll stands there with DOCTOR (or ENGINEER) stamped on
its chest, and the matching lamp on the crown burns. Steam spits from the feet on every slam.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s04'); F0, F1 = T.F0, T.F1
HITS = [T['slam_doctor_1'], T['slam_engineer_1'], T['slam_doctor_2'], T['slam_engineer_2']]
LABELS = ['DOCTOR', 'ENGINEER', 'DOCTOR', 'ENGINEER']
STEP = 1.4

def pos(f):
    return STEP * sum(ease_io(seg(f, h - 11, h - 5)) for h in HITS)

def build():
    sc = reset(); rng = random.Random(404)
    H = hall('then', -14, 14, 6.0, seed=9, pillars_front=False, lamps_x=[-8, 8])
    belt_run(H['slats'], F0, F1, pos)
    world('#1d2422', '#2c3631', '#0c0e0d', .3, mist=(8, 45))
    P = press('then', (0, 0, 0))
    ram_slam(P, F0, F1, HITS, drop=3.48)
    fw = P['flywheel']; bake(fw, F0, F1, rot=lambda f: (90, 0, f * 9.0))
    # lamps on the crown: DOCTOR left, ENGINEER right
    glow_anim(P['lamp_l'], F0 - 1, F1 + 1, lambda f: max([0.05] + [9 * math.exp(-max(0, f - h) / 14) * (f >= h - 6) for h, l in zip(HITS, LABELS) if l == 'DOCTOR']))
    glow_anim(P['lamp_r'], F0 - 1, F1 + 1, lambda f: max([0.05] + [9 * math.exp(-max(0, f - h) / 14) * (f >= h - 6) for h, l in zip(HITS, LABELS) if l == 'ENGINEER']))
    # children: four get stamped, two wait at the left; four dolls already done drift off right
    for k in range(6):
        x0 = -STEP * (k + 1)
        sp = kid_spec(110 + k * 7); sp['dream'] = None
        K = kid(sp, 'victim', loc=(x0, 0, BELT_Z), mood='o', dream=False)
        ph = rng.uniform(0, 9)
        hit = HITS[k] if k < 4 else 10 ** 6
        bake(K['root'], F0, F1, loc=lambda f, x0=x0: (x0 + pos(f), 0, BELT_Z),
             rot=lambda f, ph=ph: (2 * math.sin(f / 4 + ph), 0, 3 * math.sin(f / 7 + ph)))          # trembling
        bake(K['head'], F0, F1, rot=lambda f, x0=x0: (-24 * seg(x0 + pos(f), -2.0, -.2), 0, 0))     # looks up at the die
        bake(K['armL'], F0, F1, rot=lambda f, ph=ph: (-40, -30, 0)); bake(K['armR'], F0, F1, rot=lambda f, ph=ph: (-40, 30, 0))
        if k < 4:
            hide_tree(K['root'], F0, F1, lambda f, hit=hit: f >= hit)
            D = doll(LABELS[k], sp['girl'], 'stamped', loc=(x0, 0, BELT_Z))
            bake(D['root'], F0, F1, loc=lambda f, x0=x0: (x0 + pos(f), 0, BELT_Z))
            hide_tree(D['root'], F0, F1, lambda f, hit=hit: f < hit)
    for j in range(4):
        x0 = STEP * j
        D = doll(['ENGINEER', 'DOCTOR'][j % 2], j % 2 == 0, 'done', loc=(x0, 0, BELT_Z))
        bake(D['root'], F0, F1, loc=lambda f, x0=x0: (x0 + pos(f), 0, BELT_Z))
    # steam spits on every slam
    Pf = puffs(4, 44); steam = cotton('#B9BBB3', '#6C706A', .4)
    for h in HITS:
        for s in (-1, 1):
            for k in range(2):
                p0 = Vector((s * 1.75, -.7, .35 + .25 * k))
                d = Vector((-s * .9, -1.0, .5 + .3 * k)).normalized()
                ob = obj(Pf[k + (s > 0) * 2], 'steam', steam, None, tuple(p0), (k * 40, 0, 0), .01)
                bake(ob, F0, F1, loc=lambda f, p0=p0, d=d, h=h: tuple(p0 + d * 1.6 * (1 - math.exp(-max(0, f - h) / 5)) + Vector((0, 0, .02 * max(0, f - h)))),
                     scale=lambda f, h=h, k=k: .01 if f < h or f > h + 22 else (.15 + .45 * (1 - math.exp(-(f - h) / 4))) * (1 - seg(f, h + 10, h + 22)) * (1 - .2 * k))
    area((0, -7, 9), (0, 0, 5), 6, 900, 4200, name='key')
    area((0, -9, 2), (0, 0, 2), 10, 380, 6200, name='fill')
    for s in (-1, 1):
        area((s * 5, 2, 5), (0, 0, 3), 3, 700, 7800, name='rim')
    spot((0, -2.5, 8.5), (0, 0, .5), 1500, 2400, 32, .5, .2, 'dielamp')
    cam = camera((0, -6.2, 1.2), (0, 0, 4.1), 16, 8)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((0, -6.2 + .4 * ease_io(seg(f, 0, F1)), 1.2)) + shake(f, [(h, .05) for h in HITS], 9, 6)),
                lambda f: (0, 0, 4.1), focus=lambda f: (0, 0, 1.6))
    return sc

if __name__ == '__main__':
    run('s04', build, 'then', default_frames='0,12,16,30,36,48,84,95')
