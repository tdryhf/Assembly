"""
S15 . INT 2026 . BOYS CRY TOO.  72 frames, NOW.  Events: mask_hits_floor 6, dont_falls 12, too_pops 24, hug 36.
Same boy, same spot as S06, in sunlight. The unbolted mask drops off his face and clangs on the floor (6). The DON'T falls off
the sign behind him (12); TOO pops up on the end (24): BOYS CRY TOO. He is crying, openly, glass-bead tears. His dad comes in
and wraps him up in a hug (36); the boy hugs back.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s06 import BOY

T = timing('s15'); F0, F1 = T.F0, T.F1
MF, DF, TP, HUG = T['mask_hits_floor'], T['dont_falls'], T['too_pops'], T['hug']
DAD = dict(girl=False, skin='beech', top='peacock', bottom='ivory', trim='marigold', hair='boy', hair_c='hairgrey')

def build():
    sc = reset(); rng = random.Random(1515)
    hall('now', -11, 11, 2.6, seed=13, pillars_front=False, windows=False, lamps_x=[-2.5, 2.5])
    world('#9fd3ef', '#ffe7bd', '#c79a68', .7, mist=(8, 40))
    root, L, g = sign("BOYS DON'T CRY", 2.3, .5, (-.55, 2.4, 1.78), '#F6E9CF', 'vermilion', era='now', name='bdc')
    # DON'T = letters 4..8 (B O Y S D O N ' T C R Y, spaces skipped)
    dont = L[4:9]
    for i, o in enumerate(dont):
        p0 = o.location.copy(); w = Vector((rng.uniform(-300, 300), rng.uniform(-200, 200), rng.uniform(-400, 400)))
        t0 = DF + i * .8
        def Lc(f, p0=p0, t0=t0):
            t = max(0, f - t0) / FPS
            return tuple(p0 + Vector((0, -.6 * t, -4.9 * t * t)))
        bake(o, F0, F1, loc=Lc, rot=lambda f, w=w, t0=t0: tuple(w * max(0, f - t0) / FPS))
        hide_tree(o, F0, F1, lambda f, t0=t0: f > t0 + 14)
    tp = empty('too', root, (1.42, -.02, 0))
    box((.75, .12, .5), enamel('#F6E9CF', .4, 0, 0, 0, coat=.8), .03, parent=tp, name='tooplate')
    gt, Lt = letters('TOO', enamel('rani', .3, 0, 0, 0, coat=.9), 'impact.ttf', 1, .09, .01, 2, 1.05, 6, parent=tp, loc=(0, -.1, 0), width=.62)
    bake(tp, F0, F1, scale=lambda f: max(.001, back_out(seg(f, TP - 2, TP + 4), 2.6)))
    # the boy, mask off, tears
    K = kid(BOY, 'boy', loc=(.25, 0, BELT_Z), rot=(0, 0, -8), mood='sad')
    def broot(f):
        t = ease_io(seg(f, HUG - 6, HUG))
        return (.25 + .12 * t, 0, BELT_Z)
    bake(K['root'], F0, F1, loc=broot, rot=lambda f: (0, 0, lerp(-8, 6, ease_io(seg(f, HUG - 6, HUG + 2)))))
    bake(K['head'], F0, F1, rot=lambda f: (lerp(8, -18, ease_io(seg(f, HUG - 4, HUG + 4))), 0, 4 * math.sin(f / 3) * (1 - seg(f, HUG, HUG + 4))))
    bake(K['armL'], F0, F1, rot=lambda f: (lerp(-6, -55, ease_io(seg(f, HUG, HUG + 6))), lerp(6, -35, ease_io(seg(f, HUG, HUG + 6))), 0))
    bake(K['armR'], F0, F1, rot=lambda f: (lerp(-6, -55, ease_io(seg(f, HUG, HUG + 6))), lerp(-6, 35, ease_io(seg(f, HUG, HUG + 6))), 0))
    for k, m in K['mouth'].items():
        bake(m, F0, F1, hide=lambda f, k=k: (k != 'sad') if f < HUG + 6 else (k != 'happy'))
    blink(K, F0, F1, lambda f: .6 * ease_io(seg(f, HUG + 2, HUG + 8)))
    head = K['head']
    HM = {}
    for f in range(F0 - 1, F1 + 2):
        sc.frame_set(f); HM[f] = head.matrix_world.copy()
    tear_m = glass('#e9f4ff', .02, 1.5)
    for k in range(10):
        s = -1 if k % 2 else 1
        born = MF + 2 + k * 5.5
        eye = Vector((s * math.sin(.34) * .99, -math.cos(.34) * .99 - .02, -.12))
        cheek = Vector((s * math.sin(.5), -math.cos(.5) - .02, -.6))
        tb = ball(1.0, tear_m, 14, 8, scale=.022, name='tear')
        def Lt_(f, born=born, eye=eye, cheek=cheek):
            fi = int(min(max(f, F0 - 1), F1 + 1)); bi = int(min(max(born + 6, F0 - 1), F1 + 1))
            if f < born + 6: return tuple(HM[fi] @ eye.lerp(cheek, ease_in(seg(f, born, born + 6))))
            p0 = HM[bi] @ cheek; t = (f - born - 6) / FPS
            return tuple(p0 + Vector((0, -.1 * t, -11 * t * t)))
        bake(tb, F0, F1, loc=Lt_, scale=lambda f, born=born: .022 * smoothstep(seg(f, born - 2, born + 1)) if f < born + 14 else .0005, step=1)
    # the mask falls off and hits the floor
    M = steel_mask('then', None, (0, 0, 0))
    def mloc(f):
        on = HM[0].translation
        if f < 0: return tuple(on)
        t = f / FPS
        z = max(.03, on.z - 4.9 * t * t * 1.6)
        return (on.x - .15 * t * 6, on.y - .5 * t * 6, z if f < MF else .03 + .04 * math.exp(-(f - MF) / 2) * abs(math.sin((f - MF) * 1.8)))
    bake(M, F0, F1, loc=mloc, rot=lambda f: (lerp(0, -88, ease_in(seg(f, -2, MF), 1.5)), 0, lerp(-8, 25, seg(f, 0, MF))))
    # dad comes in from the right and hugs him
    D = adult(DAD, 'dad', loc=(2.2, .34, BELT_Z), rot=(0, 0, -90), moustache=True, mood='happy')
    def dloc(f):
        t = ease_io(seg(f, HUG - 16, HUG - 1))
        return (lerp(2.2, .82, t), .3, BELT_Z + .02 * abs(math.sin(f / 2.5)) * (1 - seg(f, HUG - 3, HUG)) - .36 * ease_io(seg(f, HUG - 5, HUG + 1)))
    bake(D['root'], F0, F1, loc=dloc, rot=lambda f: (lerp(0, 5, ease_io(seg(f, HUG - 3, HUG + 4))), 0, lerp(-90, -40, ease_io(seg(f, HUG - 8, HUG)))))
    bake(D['armL'], F0, F1, rot=lambda f: (lerp(-10, -88, ease_io(seg(f, HUG - 6, HUG + 2))), lerp(10, -38, ease_io(seg(f, HUG - 2, HUG + 4))), 0))
    bake(D['armR'], F0, F1, rot=lambda f: (lerp(-10, -88, ease_io(seg(f, HUG - 6, HUG + 2))), lerp(-10, 38, ease_io(seg(f, HUG - 2, HUG + 4))), 0))
    bake(D['head'], F0, F1, rot=lambda f: (lerp(0, 8, ease_io(seg(f, HUG - 3, HUG + 4))), lerp(0, -14, ease_io(seg(f, HUG - 3, HUG + 4))), 0))
    blink(D, F0, F1, lambda f: .7 * ease_io(seg(f, HUG + 3, HUG + 9)))
    sun((.6, .7, -.45), 3.2, 4000, 2.0)
    area((-2.2, -3, 3), (0, 0, 1.2), 1.8, 300, 3800, name='key')
    area((0, -5, 2), (0, 0, 1.2), 5, 260, 6500, name='fill')
    area((1.5, 2, 2.5), (0, 0, 1.2), 2, 300, 3400, name='rim')
    cam = camera((-.15, -2.75, 1.32), (.05, 0, 1.12), 40, 9)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((-.15 + .5 * ease_io(seg(f, HUG - 14, F1)), -2.75 - 1.0 * ease_io(seg(f, HUG - 18, HUG)), 1.32 + .15 * seg(f, HUG - 18, HUG)))
                                             + shake(f, [(MF, .012)], 11, 7)),
                lambda f: (lerp(.05, .55, ease_io(seg(f, HUG - 18, HUG))), 0, lerp(1.12, 1.42, ease_io(seg(f, HUG - 18, HUG)))),
                focus=lambda f: (lerp(.25, .6, ease_io(seg(f, HUG - 18, HUG))), -.15, 1.2))
    return sc

if __name__ == '__main__':
    run('s15', build, 'now', default_frames='0,6,12,20,26,36,44,71')
