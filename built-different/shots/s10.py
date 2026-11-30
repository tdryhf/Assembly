"""
S10 . INT 1986 . STOP.  48 frames, BREAK.  Events: grabs_lever 12, lever_slams 24, sparks 24.
Close on the press's control box: a fat iron lever under a red STOP plate. A mother's hand, glass bangles chiming, comes in
out of the dark and grabs it (12). She hauls it down (24): the lever slams into STOP, the box spits sparks, the warning
lamp dies and the light in the hall sags as the factory powers down.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s10'); F0, F1 = T.F0, T.F1
GRAB, SLAM = T['grabs_lever'], T['lever_slams']

def build():
    sc = reset(); rng = random.Random(1010)
    world('#141917', '#1d2421', '#090a09', .2, mist=(4, 20))
    paint = enamel('#3d433d', .4, chips=.35, rust=.5, grime=.7, coat=.2, streaks=.9)
    box((3.2, .8, 3.2), paint, .05, loc=(0, .4, 1.6), name='column')
    rivets([(x, -.02, z) for x in (-1.45, 1.45) for z in np.arange(.2, 3.1, .3)], .03, bolt_mat(), name='bolts')
    box((1.3, .4, 1.5), enamel('#2E302C', .45, .3, .55, .6, coat=.15), .04, loc=(0, -.2, 1.55), name='ctrlbox')
    sign('GO', .45, .22, (0, -.42, 2.55), '#BDB39A', '#2E302C', 'impact.ttf', .03, name='goplate', fill=.7)
    sign('STOP', .8, .3, (0, -.42, .6), '#B3201A', '#F4F1EA', 'impact.ttf', .03, name='stopplate', fill=.8)
    # lever: pivot in the box, rod along local +Z; theta about Y: 22 = up at GO, 158 = down at STOP
    piv = empty('leverpivot', None, (0, -.48, 1.55))
    cyl(.035, .78, metal('steel', .25, .5, .2), .01, 16, parent=piv, loc=(0, 0, 0), name='leverrod')
    ball(.085, lacquer('#B3201A', grain=0), 24, 16, parent=piv, loc=(0, 0, .82), name='knob')
    cyl(.09, .08, metal('iron', .4), .01, 20, parent=piv, loc=(0, .04, 0), rot=(90, 0, 0), name='leverhub')
    def theta(f):
        if f < GRAB + 1: return 22.0
        if f <= SLAM: return lerp(22, 158, ease_in(seg(f, GRAB + 1, SLAM), 1.8))
        return 158 - 7 * math.exp(-(f - SLAM) / 2.5) * math.cos((f - SLAM) * 1.6)
    bake(piv, F0, F1, rot=lambda f: (0, theta(f), 0))
    # the mother's arm from the upper right: sari sleeve, wooden hand, glass bangles
    arm = empty('mumarm', None, (0, 0, 0))
    tube([(1.9, -.95, 3.4), (1.1, -.8, 2.6), (.45, -.66, 2.0)], lacquer('rani'), .11, 16, smooth=5, parent=arm, name='sleeve')
    torus(.115, .025, lacquer('marigold', grain=0), 32, 8, parent=arm, loc=(.5, -.67, 2.05), rot=(0, -45, 0), name='cuff')
    ball(1.0, skin('teak'), 24, 16, parent=arm, loc=(.3, -.62, 1.88), scale=(.09, .07, .11), name='hand')
    for i in range(4):
        ball(1.0, skin('teak'), 12, 8, parent=arm, loc=(.24 - .025 * i, -.68, 1.82 - .02 * i), scale=(.025, .03, .05), name='finger')
    for i, c in enumerate(['vermilion', 'parrot', 'marigold', 'sky', 'lemon', 'indigo']):
        torus(.085, .012, glass(c, .05, 1.5) if i % 2 else lacquer(c, grain=0), 32, 8, parent=arm, loc=(.4 + .03 * i, -.64, 1.98 + .02 * i), rot=(0, -45, 0), name='bangle')
    def knob_world(f):
        a = rad(theta(f))
        return Vector((0, -.48, 1.55)) + Vector((math.sin(a) * .82, 0, math.cos(a) * .82))
    grip0 = Vector((.3, -.62, 1.88))
    def arm_loc(f):
        tgt = knob_world(GRAB) - grip0 + Vector((.02, -.04, .03))
        if f < GRAB:
            return tuple(Vector((1.6, -.3, 1.4)).lerp(tgt, ease_out(seg(f, 0, GRAB), 2.2)))
        return tuple(knob_world(f) - grip0 + Vector((.02, -.04, .03)))
    bake(arm, F0, F1, loc=arm_loc)
    # warning lamp on the box dies at the slam; sparks
    lampm = glow('#ff3a1a', 10, 'warnlamp')
    ball(.09, lampm, 20, 12, loc=(.48, -.43, 2.1), name='warnlamp')
    glow_anim(lampm, F0 - 1, F1 + 1, lambda f: (10 * (.6 + .4 * math.sin(f * .9))) if f < SLAM else (10 * [1, 0, .6, 0, .2, 0][min(f - SLAM, 5)]))
    spm = glow('#ffc067', 60, 'spark')
    for k in range(40):
        d = Vector((rng.uniform(-1, 1), -rng.uniform(.4, 1.4), rng.uniform(-.2, 1.2))).normalized() * rng.uniform(1.2, 3.2)
        p0 = Vector((rng.uniform(-.1, .1), -.45, 1.55 + rng.uniform(-.4, .5)))
        s = ball(1.0, spm, 6, 4, loc=tuple(p0), scale=.008, name='spark')
        life = rng.randint(6, 16)
        bake(s, F0, F1, loc=lambda f, p0=p0, d=d: tuple(p0 + d * max(0, f - SLAM) / FPS + Vector((0, 0, -4.9 * (max(0, f - SLAM) / FPS) ** 2))),
             scale=lambda f, life=life: (.008 * (1 - seg(f, SLAM + life * .6, SLAM + life))) if SLAM <= f else .0003)
    flash = point((0, -.8, 1.6), 0, '#ffb060', .2, 'sparkflash')
    light_anim(flash, F0, F1, lambda f: 0 if f < SLAM else 160 * math.exp(-(f - SLAM) / 2.0))
    key = spot((-1.8, -2.4, 3.6), (0, -.3, 1.7), 300, 3200, 40, .6, .2, 'key')
    light_anim(key, F0, F1, lambda f: 300 if f < SLAM else 300 * (.35 + .65 * math.exp(-(f - SLAM) / 6)) * [1, .3, 1, .5, 1, 1, 1][min(f - SLAM, 6)])
    area((1.5, -2.0, 1.5), (0, -.3, 1.6), 1.5, 60, 7000, name='fill')
    area((-1.0, 1.5, 3), (0, -.3, 1.6), 2, 200, 7400, name='rim')
    cam = camera((-.35, -3.1, 1.6), (.15, -.3, 1.42), 26, 4)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((-.35, -3.1 + .25 * ease_io(seg(f, 0, GRAB)), 1.6)) + shake(f, [(SLAM, .04), (GRAB, .01)], 11, 6)),
                lambda f: (.15, -.3, 1.42), focus=lambda f: (.3, -.5, 1.6))
    return sc

if __name__ == '__main__':
    run('s10', build, 'break', default_frames='0,8,12,18,24,27,35,47')
