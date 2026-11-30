"""
S14 . INT 2026 . GIRLS -> ANYWHERE.  72 frames, NOW.  Events: sign_change 12, ignition 24, liftoff 36, dosa_flip 48.
The same hatch as S05, in sunlight, shutter up. KITCHEN flips over to ANYWHERE (12). The same girl hugs a big lacquer rocket:
it lights (24) and lifts off with her riding it, out of the top of frame on a column of cotton smoke (36). Next to her a
boy who loves cooking flips a dosa high and catches it (48).
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s05 import GIRL

T = timing('s14'); F0, F1 = T.F0, T.F1
SC, IG, LO, DF = T['sign_change'], T['ignition'], T['liftoff'], T['dosa_flip']
COOK = dict(girl=False, skin='walnut', top='white', bottom='peacock', trim='vermilion', hair='boy', dream=None, hair_c='hair')
RS = 4.2         # big rocket scale

def build():
    sc = reset(); rng = random.Random(1414)
    H = hatch('now')
    box((40, 30, .2), wood('#D9B27C', '#B48550', .6, .5, .3, 'X'), 0, loc=(0, 10, -.1), name='floor')
    box((3, 2.2, BELT_Z), lacquer('marigold'), .02, loc=(0, .1, BELT_Z / 2), name='step')
    world('#9fd3ef', '#ffe7bd', '#c79a68', .8, mist=(15, 80))
    # sign: KITCHEN flips over, ANYWHERE comes round
    sb = H['signB']; p0 = sb.location.copy()
    bake(sb, F0, F1, rot=lambda f: (90 * ease_in(seg(f, SC - 5, SC - 1)), 0, 0))
    hide_tree(sb, F0, F1, lambda f: f >= SC - 1)
    sa, La, ga = sign('ANYWHERE', 1.5, .42, (.98, -1.43, 3.85), '#F6E9CF', 'rani', era='now', name='anywhere', fill=.86)
    bake(sa, F0, F1, rot=lambda f: (-90 * (1 - back_out(seg(f, SC - 1, SC + 4), 1.6)), 0, 0))
    hide_tree(sa, F0, F1, lambda f: f < SC - 1)
    bake(H['shutter'], F0, F1, loc=lambda f: (0, -1.12, 0))
    # the big rocket and the girl who rides it
    rk = empty('bigrocket', None, (-.72, -.05, BELT_Z + .22 * RS), (0, 0, 0), RS)
    toyrocket(rk)
    def rz(f):
        if f < LO: return BELT_Z + .22 * RS + .006 * math.sin(f * 3) * (f >= IG)
        t = (f - LO) / FPS
        return BELT_Z + .22 * RS + 3.6 * t * t + .9 * t
    bake(rk, F0, F1, loc=lambda f: (-.72, -.05, rz(f)), rot=lambda f: (0, 2 * math.sin(f * 2.1) * (f >= IG), 0))
    K = kid(GIRL, 'girl', loc=(-.3, -.12, BELT_Z), dream=False)
    lift = lambda f: rz(f) - (BELT_Z + .22 * RS)
    bake(K['root'], F0, F1, loc=lambda f: (-.3, -.12, BELT_Z + lift(f) + .3 * ease_io(seg(f, IG - 6, IG))), rot=lambda f: (0, 0, -10))
    bake(K['armR'], F0, F1, rot=lambda f: (-100, 60, 0))
    bake(K['armL'], F0, F1, rot=lambda f: (lerp(-10, -175, ease_io(seg(f, LO - 4, LO + 2))), lerp(8, -20, ease_io(seg(f, LO - 4, LO + 2))), 0))
    bake(K['head'], F0, F1, rot=lambda f: (-10 - 12 * seg(f, LO, LO + 8), 0, 14))
    for k, m in K['mouth'].items():
        bake(m, F0, F1, hide=lambda f, k=k: (k != 'happy') if f < LO else (k != 'o') if f < LO + 10 else (k != 'happy'))
    # flame and smoke
    Pf = puffs(6, 77)
    fire = glow('#ffb43a', 0.0, 'flame')
    glow_anim(fire, F0 - 1, F1 + 1, lambda f: 0 if f < IG else 14 + 6 * math.sin(f * 2.3))
    for k in range(5):
        ob = obj(Pf[k], 'flame', fire, None, (0, 0, 0), (k * 40, k * 70, 0), .01)
        def L(f, k=k):
            return (-.72 + .05 * math.sin(f * 1.3 + k), -.05, rz(f) - .25 * RS - .05 - .12 * k)
        bake(ob, F0, F1, loc=L, scale=lambda f, k=k: .01 if f < IG else (.07 + .05 * math.sin(f * 2 + k)) * (1.5 - .2 * k) * (1 + 1.5 * seg(f, LO, LO + 6)))
    smoke = cotton('#DCD6CA', '#A99F8E', .4)
    for k in range(16):
        born = IG + k * 2.2
        ob = obj(Pf[k % 6], 'trail', smoke, None, (0, 0, 0), (k * 37, k * 11, k * 5), .01)
        def L(f, born=born, k=k):
            fb = max(born, F0); p = Vector((-.72, -.05, rz(fb) - .25 * RS - .15))
            a = max(0, f - born) / FPS
            return tuple(p + Vector((((k % 3) - 1) * .5 * a, -.2 * a, -.2 * a)))
        bake(ob, F0, F1, loc=L, scale=lambda f, born=born: .01 if f < born else .2 + .5 * (1 - math.exp(-(f - born) / 6)))
    lamp = point((-.72, -.6, BELT_Z + .1), 0, '#ffb43a', .2, 'flamelight')
    light_anim(lamp, F0, F1, lambda f: 0 if f < IG else 50 * (1 - seg(f, LO + 4, LO + 14)))
    # the cook and his dosa
    B = kid(COOK, 'cook', loc=(.62, -.12, BELT_Z), rot=(0, 0, 12))
    bake(B['armR'], F0, F1, rot=lambda f: (-75 - 25 * math.exp(-max(0, f - DF + 2) / 3) * (f >= DF - 2), -20, 0))
    bake(B['armL'], F0, F1, rot=lambda f: (-30, 20, 0))
    bake(B['head'], F0, F1, rot=lambda f: (lerp(0, -30, ease_io(seg(f, DF, DF + 5))) * (1 - seg(f, DF + 8, DF + 14)), 0, -10 + 20 * seg(f, LO - 4, LO + 4) * (1 - seg(f, DF - 6, DF))))
    pan = empty('pan', B['handR'], (0, 0, 0), (90, 0, 0))
    lathe([(0, 0), (.16, .006), (.17, .02)], metal('iron', .45), 32, parent=pan, loc=(0, -.17, 0), name='tawa')
    dosa = cyl(.13, .006, lacquer('#D99A45', grain=.3, rough=.6, coat=.2), .002, 32, name='dosa')
    sc.frame_set(0); bpy.context.view_layer.update()
    PANW = {}
    for f in range(F0 - 1, F1 + 2):
        sc.frame_set(f); PANW[f] = (pan.matrix_world @ Vector((0, -.17, .02))).copy()
    def dl(f):
        fi = int(min(max(f, F0 - 1), F1 + 1)); p = PANW[fi]
        if DF <= f < DF + 12:
            t = (f - DF) / FPS; return tuple(p + Vector((0, 0, 3.2 * t - 4.9 * 2.2 * t * t)))
        return tuple(p)
    bake(dosa, F0, F1, loc=dl, rot=lambda f: (360 * ease_io(seg(f, DF, DF + 12)), 0, 0))
    sun((.65, .55, -.45), 3.2, 4000, 2.0)
    area((-2.5, -4, 4.5), (0, 0, 1.4), 3, 300, 4200, name='key')
    area((0, -6, 2), (0, 0, 1.5), 6, 300, 6500, name='fill')
    cam = camera((.1, -7.2, 2.2), (0, 0, 2.6), 35, 6)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((.1, -7.2 + .35 * ease_io(seg(f, 0, F1)), 2.2)) + shake(f, [(LO, .03), (IG, .01)], 10, 6)),
                lambda f: (0, 0, 2.6 + .9 * ease_io(seg(f, LO, LO + 8)) * (1 - ease_io(seg(f, LO + 9, DF - 1)))),
                focus=lambda f: (0, -.4, 1.6))
    return sc

if __name__ == '__main__':
    run('s14', build, 'now', default_frames='0,12,24,36,42,48,54,71')
