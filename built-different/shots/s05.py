"""
S05 . INT 1986 . GIRLS -> KITCHEN.  48 frames, THEN.  Events: snatch 12, rolling_pin 24, shutter_slam 36.
A girl in the kitchen hatch holds up her toy rocket. A claw bites it away (12); a second one lowers a rolling pin into
her hands (24); the rolling shutter crashes down in front of her (36). Above it all: GIRLS -> KITCHEN.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s05'); F0, F1 = T.F0, T.F1
SN, RP, SL = T['snatch'], T['rolling_pin'], T['shutter_slam']
GIRL = dict(girl=True, skin='teak', top='parrot', bottom='parrot', trim='lemon', hair='girl', bun=True, plaits=False,
            ribbon='rani', dream='toyrocket', hair_c='hair')
SHUT_DROP = 2.58

def build():
    sc = reset()
    H = hatch('then')
    box((40, 30, .2), concrete('#4a4c46', .3, .85, .45, '#252623'), 0, loc=(0, 10, -.1), name='floor')
    box((3, 2.2, BELT_Z), wood('#4a4038', '#2a231e', 1.4, .75, 0, 'X', dust=.25, worn=.6), .01, loc=(0, .1, BELT_Z / 2), name='step')
    world('#1d2422', '#2c3631', '#0c0e0d', .3, mist=(6, 40))
    K = kid(GIRL, 'girl', loc=(-.05, 0, BELT_Z))
    # her arms: rocket up; after the snatch, arms forced forward to take the pin
    def armR(f):
        if f < SN + 2: return (-150 + 6 * math.sin(math.pi * f / BEAT), -12, 0)
        if f < RP - 3: return (lerp(-150, -20, ease_out(seg(f, SN + 2, SN + 8))), -4, 0)
        return (lerp(-20, -72, ease_io(seg(f, RP - 3, RP + 1))), lerp(-4, 22, ease_io(seg(f, RP - 3, RP + 1))), 0)
    bake(K['armR'], F0, F1, rot=armR)
    bake(K['armL'], F0, F1, rot=lambda f: (lerp(-12, -72, ease_io(seg(f, RP - 3, RP + 1))), lerp(8, -22, ease_io(seg(f, RP - 3, RP + 1))), 0))
    bake(K['head'], F0, F1, rot=lambda f: (-16 + 30 * ease_io(seg(f, RP + 2, RP + 10)) - 18 * seg(f, SN - 4, SN) * (1 - seg(f, SN + 2, SN + 6)), 0, 0))
    bake(K['root'], F0, F1, loc=lambda f: (-.05, 0, BELT_Z + .012 * abs(math.sin(math.pi * f / BEAT)) * (1 - seg(f, SN, SN + 2))),
         rot=lambda f: (5 * spring(f, SN + 2, 1, 3, 5), 0, 0))
    for k, m in K['mouth'].items():
        bake(m, F0, F1, hide=lambda f, k=k: (k != 'happy') if f < SN + 2 else ((k != 'o') if f < RP + 4 else (k != 'sad')))
    hide_tree(K['dream'], F0, F1, lambda f: f >= SN + 2)
    # claw 1 takes the rocket, claw 2 brings the rolling pin
    C1 = claw_rig('claw1', 'then', loc=(-.05, -.05, 8))
    def z1(f):
        if f < SN - 5: return 8.0
        if f <= SN: return 8.0 - (8.0 - 6.55) * ease_in(seg(f, SN - 5, SN), 2)
        if f <= SN + 3: return 6.55
        return 6.55 + 3 * ease_in(seg(f, SN + 3, SN + 10), 2)
    bake(C1['root'], F0, F1, loc=lambda f: (-.05, -.05, z1(f)))
    set_claw(C1, F0, F1, lambda f: 1.0 if f < SN else 1 - ease_out(seg(f, SN, SN + 2)))
    cp = dream_copy('toyrocket', C1['grip'], 1.45, (180, 0, 0)); cp.location = (0, 0, .5)
    hide_tree(cp, F0, F1, lambda f: f < SN + 2)
    C2 = claw_rig('claw2', 'then', loc=(0, -.12, 8))
    def z2(f):
        if f < RP - 7: return 8.6
        if f <= RP: return 8.6 - (8.6 - 5.68) * ease_io(seg(f, RP - 7, RP), 2)
        if f <= RP + 3: return 5.68
        return 5.68 + 3 * ease_in(seg(f, RP + 3, RP + 11), 2)
    bake(C2['root'], F0, F1, loc=lambda f: (0, -.12, z2(f)))
    set_claw(C2, F0, F1, lambda f: 0.0 if f < RP else ease_out(seg(f, RP, RP + 3)))
    pin_c = empty('pinhold', C2['grip'], (0, 0, 0), (0, 90, 0), 1.6); rollingpin(pin_c)
    hide_tree(pin_c, F0, F1, lambda f: f >= RP + 1)
    pin_k = empty('pinhand', None, (0, -.33, BELT_Z + .96), (0, 90, 0), 1.6); rollingpin(pin_k)
    bake(pin_k, F0, F1, loc=lambda f: (0, -.33, BELT_Z + .96 - .25 * ease_io(seg(f, RP + 2, RP + 10))))
    hide_tree(pin_k, F0, F1, lambda f: f < RP + 1)
    # the shutter
    def sz(f):
        if f < SL - 6: return 0.0
        if f <= SL: return -SHUT_DROP * ease_in(seg(f, SL - 6, SL), 2.4)
        t = (f - SL) / FPS
        return -SHUT_DROP + .1 * math.exp(-9 * t) * abs(math.sin(TAU * 3 * t))
    bake(H['shutter'], F0, F1, loc=lambda f: (0, -1.12, sz(f)))
    area((-2.5, -4, 4.5), (0, 0, 1.4), 2.5, 380, 3200, name='key')
    area((0, -6, 2), (0, 0, 1.5), 6, 300, 6200, name='fill')
    point((.4, .5, 2.6), 30, 2400, .1, 'kitchenbulb')
    ball(.07, glow(kelvin(2400), 25), 16, 10, loc=(.4, .5, 2.65), name='kitchenbulb')
    cam = camera((.1, -6.6, 2.0), (0, 0, 2.2), 35, 6)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((.1, -6.6 + .35 * ease_io(seg(f, 0, F1)), 2.0)) + shake(f, [(SL, .045), (SN, .008)], 10, 6)),
                lambda f: (0, 0, 2.2), focus=lambda f: (0, -.4, 1.6))
    return sc

if __name__ == '__main__':
    run('s05', build, 'then', default_frames='0,12,16,24,30,36,40,47')
