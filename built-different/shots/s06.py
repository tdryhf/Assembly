"""
S06 . INT 1986 . BOYS DON'T CRY.  48 frames, THEN.
Events: tear_falls 8, tear_shatters 18, mask_clamp 24, bolt_1 30, bolt_2 36.
A boy on the line. One glass-bead tear wells up, rolls off his cheek (8) and shatters on the belt (18). A steel mask
swings in on an iron arm and clamps over his face (24); two bolts spin home (30, 36). Behind him: BOYS DON'T CRY.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s06'); F0, F1 = T.F0, T.F1
TF, TS, MC, B1, B2 = T['tear_falls'], T['tear_shatters'], T['mask_clamp'], T['bolt_1'], T['bolt_2']
BOY = dict(girl=False, skin='beech', top='sky', bottom='indigo', trim='marigold', hair='boy', dream=None, hair_c='hairbrown')

def build():
    sc = reset(); rng = random.Random(606)
    hall('then', -11, 11, 2.6, seed=13, pillars_front=False, windows=False, lamps_x=[-2.5, 2.5])
    world('#1d2422', '#2c3631', '#0c0e0d', .3, mist=(5, 30))
    root, L, g = sign("BOYS DON'T CRY", 2.3, .5, (-.55, 2.4, 1.78), name='bdc')
    K = kid(BOY, 'boy', loc=(.25, 0, BELT_Z), rot=(0, 0, -8), mood='sad')
    bake(K['head'], F0, F1, rot=lambda f: (6 - 10 * ease_io(seg(f, MC - 4, MC)) + 4 * spring(f, MC, 1, 4, 6), 0, 4 * math.sin(f / 9)))
    bake(K['armL'], F0, F1, rot=lambda f: (-6, 6, 0)); bake(K['armR'], F0, F1, rot=lambda f: (-6, -6, 0))
    bake(K['root'], F0, F1, loc=lambda f: (.25, 0, BELT_Z), rot=lambda f: (3 * spring(f, MC, 1, 3, 4) + 2 * spring(f, B1, 1, 6, 8) + 2 * spring(f, B2, 1, 6, 8), 0, -8))
    # the tear: wells under the left eye, rolls down the cheek, drops, shatters into glass grains
    head = K['head']
    tear_m = glass('#e9f4ff', .02, 1.5)
    tear = ball(1.0, tear_m, 20, 12, parent=None, loc=(0, 0, 0), scale=.026, name='tear')
    hm = lambda f: head.matrix_world
    eye = Vector((-math.sin(.34) * .99, -math.cos(.34) * .99 - .02, -.12))
    cheek = Vector((-math.sin(.5) * 1.0, -math.cos(.5) * 1.0 - .02, -.55))
    sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    HM = {}
    for f in range(F0 - 1, F1 + 2):
        sc.frame_set(f); HM[f] = head.matrix_world.copy()
    def tear_loc(f):
        fi = int(min(max(f, F0 - 1), F1 + 1))
        if f < TF - 6: return tuple(HM[fi] @ eye)
        if f < TF: return tuple(HM[fi] @ eye.lerp(cheek, ease_in(seg(f, TF - 6, TF), 1.5)))
        p0 = HM[TF] @ cheek; t = (f - TF) / FPS
        z = p0.z - 9.8 * .5 * t * t * 2.4
        return (p0.x - .05 * t, p0.y - .1 * t, max(z, BELT_Z + .02))
    bake(tear, F0, F1, loc=tear_loc, scale=lambda f: .026 * (.2 + .8 * smoothstep(seg(f, 0, TF - 6))) if f < TS else .001)
    sc.frame_set(TF); p_land = Vector(tear_loc(TS))
    grains = []
    for k in range(14):
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized() * rng.uniform(.4, 1.1)
        up = rng.uniform(.6, 1.6)
        gb = ball(1.0, tear_m, 10, 6, loc=tuple(p_land), scale=rng.uniform(.005, .011), name='grain')
        s0 = gb.scale[0]
        def L(f, d=d, up=up):
            t = max(0, f - TS) / FPS
            z = max(BELT_Z + .006, p_land.z + up * t - 4.9 * t * t)
            return tuple(Vector((p_land.x, p_land.y, 0)) + d * (1 - math.exp(-5 * t)) * .5 + Vector((0, 0, z)))
        bake(gb, F0, F1, loc=L, scale=lambda f, s0=s0: s0 if f >= TS else .0005)
    # the mask arm swings in from the right and clamps
    arm = empty('maskarm', None, (2.2, -.1, 2.4))
    tube([(0, 0, 0), (-.6, -.05, -.2), (-1.55, -.1, -.95)], iron_mat('then'), .06, 10, smooth=5, parent=arm, name='armtube')
    cyl(.14, .2, metal('iron', .4), .02, 20, parent=arm, loc=(0, 0, -.1), name='armhub')
    M = steel_mask('then', parent=None, loc=(0, 0, 0))
    def mask_mat(f):
        fi = int(min(max(f, F0 - 1), F1 + 1))
        hmw = HM[fi]
        on = hmw @ Matrix.Scale(1 / .19, 4)
        t = ease_in(seg(f, MC - 8, MC), 2.2)
        off = Matrix.Translation((1.6, -.5, .9)) @ on @ Matrix.Rotation(rad(-70), 4, 'Z')
        return on if t >= 1 else off.lerp(on, t) if hasattr(off, 'lerp') else on
    def mloc(f):
        fi = int(min(max(f, F0 - 1), F1 + 1)); on = HM[fi].translation
        t = ease_in(seg(f, MC - 8, MC), 2.2)
        return tuple(Vector(on) + Vector((1.5, -.6, .8)) * (1 - t))
    def mrot(f):
        fi = int(min(max(f, F0 - 1), F1 + 1)); q = HM[fi].to_quaternion()
        t = ease_in(seg(f, MC - 8, MC), 2.2)
        return q @ Quaternion((0, 0, 1), rad(-80 * (1 - t))) @ Quaternion((1, 0, 0), rad(-30 * (1 - t)))
    bake(M, F0, F1, loc=mloc, quat=mrot)
    hide_tree(M, F0, F1, lambda f: f < MC - 9)
    bake(arm, F0, F1, loc=lambda f: tuple(Vector(mloc(f)) + Vector((1.55, .1, .95))), rot=lambda f: (0, 0, 0))
    hide_tree(arm, F0, F1, lambda f: f < MC - 9)
    # two bolts spin home at the temples, throwing sparks
    for b, s in ((B1, -1), (B2, 1)):
        bolt = empty('bolt', M, (s * .16, -.2, -.05), (90, 0, s * 40))
        cyl(.026, .02, metal('iron', .4, .5, .3), .004, 6, parent=bolt, loc=(0, 0, 0), name='bolthead')
        cyl(.009, .09, metal('steel', .3), .002, 8, parent=bolt, loc=(0, 0, -.09), name='boltshank')
        bake(bolt, F0, F1, loc=lambda f, b=b, s=s: (s * .16, -.2 - .08 * (1 - ease_out(seg(f, b - 6, b))), -.05),
             rot=lambda f, b=b, s=s: (90, 0, s * 40 + 1440 * ease_out(seg(f, b - 6, b))))
        hide_tree(bolt, F0, F1, lambda f, b=b: f < b - 6)
        sp = glow('#ffb347', 40, 'spark')
        for k in range(10):
            d = Vector((s * rng.uniform(.2, 1), -rng.uniform(.3, 1), rng.uniform(-.2, 1))).normalized() * rng.uniform(.6, 1.4)
            spk = ball(1.0, sp, 6, 4, loc=(0, 0, 0), scale=.006, name='spark')
            def L(f, b=b, d=d, s=s):
                fi = int(min(max(f, F0 - 1), F1 + 1)); p = HM[fi] @ Vector((s * .16 / .19 * 1.0, -1.05, -.26))
                t = max(0, f - b) / FPS
                return tuple(p + d * t + Vector((0, 0, -4.9 * t * t)))
            bake(spk, F0, F1, loc=L, scale=lambda f, b=b: .006 if b <= f < b + 7 else .0003)
    area((-2.2, -3, 3), (0, 0, 1.2), 1.8, 260, 3200, name='key')
    area((0, -5, 2), (0, 0, 1.2), 5, 200, 6200, name='fill')
    area((1.5, 2, 2.5), (0, 0, 1.2), 2, 300, 7800, name='rim')
    cam = camera((-.15, -2.75, 1.32), (.05, 0, 1.12), 40, 9)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((-.15 + .05 * seg(f, 0, F1), -2.75 + .35 * ease_io(seg(f, 0, MC)), 1.32))
                                             + shake(f, [(MC, .03), (B1, .01), (B2, .01)], 11, 7)),
                lambda f: (.05, 0, 1.12 - .12 * ease_io(seg(f, TF, TS)) * (1 - ease_io(seg(f, TS + 2, MC - 2)))),
                focus=lambda f: (.25, -.15, 1.15))
    return sc

if __name__ == '__main__':
    run('s06', build, 'then', default_frames='0,8,14,18,24,30,36,47')
