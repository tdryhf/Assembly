"""
sets.py : the sets of BUILT DIFFERENT.

factory_ext(era)  - the colossal toy factory seen from the yard (s01 THEN, s18 NOW: same place, same camera).
    Front of the building is the plane y = FY, facing -Y. The conveyor runs along +Y down x = 0 into the gate.
    Returns a dict of handles for animation (see the end of the function).

Scale: 1 unit = one child. The building is 24 wide and 12 tall to the cornice, the sign tops out near 16,
the chimneys near 27: a child is a pebble at its feet.
"""
from kit import *

FY = 10.0            # facade plane
BELT_Z = .42         # top of the belt slats (children stand here)
GATE_W, GATE_H = 3.8, 3.9

# ------------------------------------------------------------------ set materials
@cached
def grimy_glass(glow='#C9C27A', strength=.6, dark=.5, rough=.18):
    """factory window glass: dirty, a sick light behind some panes, others dead. Animatable via nodes['STR']."""
    nt = NT('grimyglass'); p = nt.coord('Object')
    lit = nt.smooth(nt.noise(nt.map(p, scale=(.35, .35, .2)), 1.0, 2, .4), dark - .3, dark + .3)  # light behind the dirt, very soft
    grime = nt.smooth(nt.noise(nt.map(p, scale=(2, 2, .5)), 3.5, 6, .7), .3, .75)
    c = nt.mix(grime, '#1d2420', '#3b3f33')
    e = nt.mul(nt.mul(lit, nt.smooth(grime, 1, 0, .35, 1)), nt.value(strength, 'STR'))
    ec = nt.mix(nt.noise(p, 9, 2), glow, mixc(glow, '#ffffff', .25))
    return nt.done(nt.bsdf(base=c, rough=nt.smooth(grime, 0, 1, rough, .7), spec=.6, emit=ec, emit_s=e,
                           normal=nt.bump(nt.noise(p, 30, 3), .05, .003)))

@cached
def mural(palette=('peacock', 'marigold', 'rani', 'parrot', 'sky', 'vermilion', 'lemon', 'indigo', 'coral')):
    """pressed-tin panels each painted its own bright colour (reads the per-panel `rnd`)"""
    nt = NT('mural'); r = nt.attr('rnd'); p = nt.coord('Object')
    c = nt.ramp(r, [(i / len(palette), col) for i, col in enumerate(palette)], 'CONSTANT')
    c = nt.mix(nt.smooth(nt.noise(p, 3, 3), .4, .8, 0, .15), c, '#ffffff')
    return nt.done(nt.bsdf(base=c, rough=.3, coat=.8, coat_r=.06, normal=nt.bump(nt.noise(p, 40, 3), .05, .004)))

def puffs(n=6, seed=0):
    return [puff_me(seed + i, 12 + i % 4, .55, (.25, .55), 1.0, .07, .10) for i in range(n)]

# ------------------------------------------------------------------ the factory
def factory_ext(era='then', seed=3, bricks=True, background=True):
    rng = random.Random(seed)
    H = {}
    then = era == 'then'
    iron = enamel('#2E302C', .45, chips=.3, rust=.55, grime=.6, coat=.15) if then else enamel('ivory', .3, 0, 0, 0)
    steel = metal('iron', tarnish=.55) if then else metal('brass', tarnish=0)
    panel = enamel('bottle', .42, chips=.28, rust=.40, grime=.7, coat=.3, streaks=.9, var=.06) if then else mural()
    root = empty('factory')

    # ---- yard
    box((260, 260, .2), concrete('#55574f', .25, .88, .35, '#2b2c28'), 0, loc=(0, 30, -.1), name='yard')

    # ---- conveyor
    with into('belt'):
        L0, L1 = -26.0, FY + 9
        for s in (-1, 1):
            box((.13, L1 - L0, .24), iron, .02, loc=(s * 1.12, (L0 + L1) / 2, .30), name='rail')
            box((.05, L1 - L0, .26), enamel('#1f211e', .5, .1, .3, .6), .01, loc=(s * 1.06, (L0 + L1) / 2, .16), name='skirt')
        M = [TRS((s * 1.06, y, .09)) for y in np.arange(L0 + .4, L1, 1.6) for s in (-1, 1)]
        tile(box_me((.16, .16, .18), .02, 2), M, 'legs', None, iron)
        rivets([(s * 1.19, y, .33) for y in np.arange(L0, L1, .5) for s in (-1, 1)], .018, steel, normal=(1, 0, 0), name='railbolts')
        slat = box_me((2.0, .17, .05), .008, 1)
        sp = .2
        M = [TRS((0, y, BELT_Z - .025), (rng.uniform(-.4, .4), 0, rng.uniform(-.2, .2))) for y in np.arange(L0 - 6, L1, sp)]
        H['slats'] = tile(slat, M, 'slats', None, wood('#4a4038', '#2a231e', 1.4, .75, 0, 'X', dust=.25, worn=.6))
        H['slat_pitch'] = sp

    # ---- facade
    with into('facade'):
        gx = GATE_W / 2
        if bricks:
            for s in (-1, 1):
                w = 12 - gx
                brick_wall(w, 4.6, brickmat('#5c3b2e', '#2a1c16', .6) if then else brickmat('#C8664A', '#8C3F2C', .05), .21, .078, .1, .011, seed=seed + s, loc=(s * (gx + w / 2), FY, 0))
        else:
            for s in (-1, 1):
                box((12 - gx, .1, 4.6), concrete('#4a352c'), 0, loc=(s * (gx + (12 - gx) / 2), FY, 2.3))
        # pressed-tin panels
        M, R = [], []
        for r_ in range(5):
            for c_ in range(12):
                M.append(TRS((-11 + c_ * 2, FY + .02 + rng.uniform(-.01, .01), 5.35 + r_ * 1.48), (rng.uniform(-.25, .25), 0, rng.uniform(-.3, .3))))
                R.append(rng.random())
        tile(box_me((1.97, .06, 1.45), .012, 1), M, 'panels', R, panel)
        box((24, .1, 7.6), plain('#0c0d0c', .9), 0, loc=(0, FY + .12, 8.4), name='backing')
        seams = [(x, FY - .035, z) for x in np.arange(-12, 12.01, 2) for z in np.arange(4.7, 12.0, .3)]
        seams += [(x, FY - .035, z) for z in np.arange(4.62, 12.1, 1.48) for x in np.arange(-11.9, 12, .3)]
        rivets(seams, .022, steel, name='panelrivets')
        box((24.5, .32, .26), iron, .03, loc=(0, FY - .12, 4.62), name='band')
        box((24.8, .5, .4), iron, .04, loc=(0, FY - .14, 12.1), name='cornice')
        for s in (-1, 1):
            box((.5, .5, 12.3), iron, .04, loc=(s * 12.1, FY - .12, 6.15), name='pier')
        # factory windows
        gl = grimy_glass('#B9B27A', .16, .48) if then else grimy_glass('#FFE3A0', .45, .2, .08)
        for x in (-8.6, -5.2, 5.2, 8.6):
            box((2.5, .16, 3.8), iron, .03, loc=(x, FY - .08, 8.0), name='winframe')
            box((2.2, .05, 3.5), gl, 0, loc=(x, FY - .17, 8.0), name='winglass')
            M = [TRS((x - 1.1 + i * 2.2 / 6, FY - .2, 8.0)) for i in range(1, 6)]
            tile(box_me((.04, .05, 3.5), .008, 1), M, 'mullion_v', None, iron)
            tile(box_me((2.2, .05, .04), .008, 1), [TRS((x, FY - .2, 6.25 + i * 3.5 / 8)) for i in range(1, 8)], 'mullion_h', None, iron)
            box((2.7, .5, .14), iron, .02, loc=(x, FY - .3, 5.95), name='sill')
        # the two round 'eyes' above the gate, with frowning iron brows
        H['eye_glass'] = grimy_glass('#C9B862', 1.0, .30, .12) if then else grimy_glass('#FFE9B0', .8, .1, .05)
        for s in (-1, 1):
            x = s * 2.35
            cyl(1.02, .1, H['eye_glass'], 0, 64, loc=(x, FY - .12, 8.0), rot=(90, 0, 0), name='eye_glass')
            torus(1.06, .13, iron, 64, 16, loc=(x, FY - .2, 8.0), rot=(90, 0, 0), name='eye_rim')
            for a in (0, 90):
                box((2.05, .07, .07), iron, .01, loc=(x, FY - .22, 8.0), rot=(0, a, 0), name='eye_bar')
            rivets([(x + 1.06 * math.cos(t), FY - .33, 8.0 + 1.06 * math.sin(t)) for t in np.linspace(0, TAU, 16, endpoint=False)], .03, steel, name='eye_rivets')
            b = box((2.6, .7, .16), iron, .03, loc=(x + s * .15, FY - .45, 9.45 + (0 if then else .25)), rot=(-8, (-s * 14) if then else (s * 12), 0), name='brow')
        # BUILT TO ORDER plate over the gate
        sign_plate = enamel('#BDB39A', .45, chips=.45, rust=.5, grime=.55, coat=.3, streaks=.8) if then else enamel('ivory', .3, 0, 0, 0, coat=.9)
        red = enamel('stampred', .35, chips=.25, rust=.3, grime=.35, coat=.6, streaks=.4) if then else lacquer('vermilion')
        H['bto_plate_mat'], H['bto_ink'] = sign_plate, red
        box((6.9, .14, 1.25), sign_plate, .04, loc=(0, FY - .3, 5.55), name='bto_plate')
        box((7.1, .1, 1.45), iron, .03, loc=(0, FY - .24, 5.55), name='bto_frame')
        rivets([(x, FY - .38, z) for x in (-3.3, 3.3) for z in (5.05, 6.05)], .05, steel, name='bto_bolts')
        H['bto'], H['bto_letters'] = letters('BUILT TO ORDER', red, 'impact.ttf', 1, .09, .012, 2, 1.05, 6, loc=(0, FY - .42, 5.55), width=6.0)
        # gate frame
        for s in (-1, 1):
            box((.42, .5, 4.4), iron, .04, loc=(s * (gx + .21), FY - .2, 2.2), name='gatepost')
            rivets([(s * (gx + .21), FY - .46, z) for z in np.arange(.3, 4.3, .35)], .035, steel, name='postrivets')
        box((4.9, .55, .5), iron, .04, loc=(0, FY - .22, GATE_H + .25), name='lintel')
        rivets([(x, FY - .5, GATE_H + .25) for x in np.arange(-2.3, 2.35, .35)], .035, steel, name='lintelrivets')
        # rolling shutter with a jaw of teeth: closed = tooth tips on the belt; animate H['shutter'] z
        sh = empty('shutter', None, (0, FY + .12, 0))
        tile(box_me((GATE_W + .3, .07, .135), .015, 2), [TRS((0, 0, .45 + .3 + i * .142)) for i in range(28)], 'shutter_slats', None,
             enamel('#5b5f58', .45, chips=.35, rust=.6, grime=.65, coat=.2, streaks=.9), parent=sh)
        nteeth = 11; tw = GATE_W / nteeth; outline = [(-GATE_W / 2, .32)]
        for i in range(nteeth):
            x0 = -GATE_W / 2 + i * tw
            outline += [(x0 + tw * .5, 0.0), (x0 + tw, .32)]
        outline += [(GATE_W / 2, .45), (-GATE_W / 2, .45)]
        plate(fillet(outline + [outline[0]], .025, 2)[:-1], steel, .09, .012, 2, parent=sh, loc=(0, -.01, BELT_Z), name='teeth')
        box((GATE_W + .3, .12, .16), iron, .02, parent=sh, loc=(0, 0, BELT_Z + .46), name='bottombar')
        H['shutter'] = sh
        # the gullet: a dark tunnel with claws hanging in it (s02)
        dk = enamel('#141513', .6, .2, .4, .8, coat=0)
        for s in (-1, 1):
            box((.2, 9, GATE_H), dk, 0, loc=(s * (gx + .1), FY + 4.5, GATE_H / 2), name='tunnel_wall')
        box((GATE_W + .4, 9, .2), dk, 0, loc=(0, FY + 4.5, GATE_H + .1), name='tunnel_roof')
        box((GATE_W + .4, .2, GATE_H), plain('#070707', .9), 0, loc=(0, FY + 9, GATE_H / 2), name='tunnel_end')
        claw_me_ = claw_me()
        H['claws'] = []
        for i, y in enumerate((FY + 2.6, FY + 4.4, FY + 6.2)):
            c = obj(claw_me_, 'claw', steel, None, (0, y, GATE_H - .2))
            H['claws'].append(c)
        H['tunnel_light'] = point((0, FY + 3.5, GATE_H - .5), 25, 2300, .2, 'tunnel_lamp')
        # gate lamps: caged factory lamps on arms
        H['gate_lamps'] = []
        bulb = glow(kelvin(2300), 30.0, 'bulb')
        H['bulb_mat'] = bulb
        for s in (-1, 1):
            x = s * 2.95
            tube([(x, FY - .1, 4.95), (x, FY - .7, 5.1), (x, FY - 1.1, 4.95)], iron, .05, 10, smooth=6, name='lamparm')
            lathe([(.05, .25), (.32, 0), (.36, -.06), (.3, -.05)], enamel('bottle', .35, .3, .5, .5), 40, loc=(x, FY - 1.1, 4.95), name='shade')
            ball(.11, bulb, 24, 16, loc=(x, FY - 1.1, 4.82), name='bulb')
            sp_ = spot((x, FY - 1.1, 4.8), (x * .3, FY - 3.5, 0), 900, 2400, 70, .55, .1, 'gatelamp')
            sp_.data.color = mixc(kelvin(2400) + (1,), '#c8d090', .25)[:3]
            H['gate_lamps'].append(sp_)

    # ---- sign gantry on the roof: ASSEMBLY LINE (LINE falls off in s18)
    with into('sign'):
        gy = FY + .7
        for z in (12.5, 15.9):
            tube([(-10.8, gy, z), (10.8, gy, z)], steel, .09, 12, name='gantry_h')
        for x in np.arange(-10.5, 10.6, 1.5):
            tube([(x, gy, 12.3), (x, gy, 16.0)], steel, .07, 10, name='gantry_v')
        for i, x in enumerate(np.arange(-10.5, 10.4, 1.5)):
            a, b = ((x, gy + .05, 12.5), (x + 1.5, gy + .05, 15.9)) if i % 2 else ((x, gy + .05, 15.9), (x + 1.5, gy + .05, 12.5))
            tube([a, b], steel, .045, 8, name='gantry_d')
        red = enamel('stampred', .33, chips=.3, rust=.45, grime=.45, coat=.7, streaks=.6) if then else lacquer('marigold', rough=.25)
        grp, obs = letters('ASSEMBLY LINE', red, 'impact.ttf', 1, .38, .035, 3, 1.04, 8, loc=(0, FY + .2, 14.2), width=20.0)
        H['sign'], H['sign_letters'] = grp, obs
        H['line_letters'] = obs[-4:]
        # sign floods: little lamps on arms that light the letters from below
        flood = glow(kelvin(2600), 5.0, 'floodbulb')
        for x in (-8, -3, 3, 8):
            tube([(x, FY - .1, 12.3), (x, FY - 1.3, 12.45)], iron, .04, 8, name='floodarm')
            lathe([(.04, .18), (.2, 0), (.22, -.04)], iron, 24, loc=(x, FY - 1.35, 12.5), rot=(-125, 0, 0), name='floodshade')
            ball(.06, flood, 12, 8, loc=(x, FY - 1.3, 12.47), name='floodbulb')
            spot((x, FY - 1.4, 12.5), (x, FY + .2, 14.6), 220, 2900, 80, .8, .15, 'signflood')

    # ---- roof, chimneys, steam horn
    with into('roof'):
        box((24.4, 16, .4), iron, .03, loc=(0, FY + 8, 12.1), name='roof')
        tooth = plate_me([(0, 0), (3.0, 0), (0, 1.7)], 24, .03, 1)
        tile(tooth, [TRS((0, FY + 1.2 + i * 3.0, 12.3), (0, 0, 90)) for i in range(5)], 'sawtooth', None, panel)
        tile(box_me((23.6, .06, 1.4), 0, 1), [TRS((0, FY + 1.17 + i * 3.0, 13.05)) for i in range(5)], 'sawglass', None, grimy_glass('#B8B070', .3, .5))
        H['chimney_tops'] = []
        brick = concrete('#4b3830', .8, .9, 0, '#231915') if then else lacquer('vermilion', rough=.4)
        for x, y, h in ((-9.6, FY + 6.5, 17.0), (9.6, FY + 6.5, 18.5)):
            prof = [(1.25, 0), (1.15, h * .5), (.92, h - 1.4), (1.1, h - 1.1), (1.1, h - .7), (.95, h - .6), (.95, h)]
            lathe(prof, brick, 48, loc=(x, y, 12.3), name='chimney', cap=False)
            for z in np.arange(3, h - 2, 3.2):
                r_ = 1.25 - (1.25 - .92) * (z / (h - 1.4))
                torus(r_ + .03, .06, steel, 48, 8, loc=(x, y, 12.3 + z), name='chimneyband')
            cyl(.85, .3, plain('#050505', 1), 0, 32, loc=(x, y, 12.3 + h - .5), name='chimneysoot')
            H['chimney_tops'].append(Vector((x, y, 12.3 + h)))
        hx, hy = 11.3, FY + 1.6
        tube([(hx, hy, 12.3), (hx, hy, 13.6), (hx, hy - .2, 14.1)], steel, .12, 14, smooth=6, name='hornpipe')
        horn = lathe([(.14, 0), (.16, .9), (.22, 1.4), (.42, 1.75), (.48, 1.8)], metal('brass', .35, .6, .7), 48, loc=(hx, hy - .25, 14.15), rot=(-28, 0, 0), name='horn', cap=False)
        torus(.48, .04, steel, 48, 8, parent=horn, loc=(0, 0, 1.8), name='hornlip')
        H['horn'] = horn
        H['horn_mouth'] = Vector((hx, hy - .25, 14.15)) + Matrix.Rotation(rad(-28), 3, 'X') @ Vector((0, 0, 1.85))

    # ---- neighbouring sheds, far chimneys (sit in the haze)
    if background:
        with into('backdrop'):
            sheds = [(-19, 14, 11, 9, 14), (-33, 22, 14, 13, 18), (19, 16, 13, 10, 12), (34, 26, 15, 15, 20), (-48, 40, 20, 16, 20), (52, 44, 22, 18, 20)]
            for x, y, w, h, d in sheds:
                box((w, d, h), enamel(rng.choice(['bottle', '#3e4640', '#4a4a42']), .5, .3, .5, .8, coat=0, streaks=1.0), .05, loc=(x, y + d / 2, h / 2), name='shed')
                for i in range(int(w // 3)):
                    box((2.0, .1, 1.6), grimy_glass('#B8B070', .12, .55), 0, loc=(x - w / 2 + 1.5 + i * 3, y - .06, h * .6), name='shedwin')
            for x, y, h in ((-26, 34, 30), (-40, 52, 34), (28, 40, 32), (44, 60, 36)):
                lathe([(1.4, 0), (1.1, h * .6), (.9, h)], concrete('#3c332d', .5), 32, loc=(x, y, 0), name='farchimney', cap=False)
                H['chimney_tops'].append(Vector((x, y, h)))
    H['root'] = root
    return H

def claw_me():
    """a hanging three-finger grab claw (closed), pointing down from its origin"""
    bm = bmesh.new()
    parts = [cyl_me(.06, 1.2, .01, 16)]
    for m in parts:
        m.transform(Matrix.Translation((0, 0, -.6))); bm.from_mesh(m); bpy.data.meshes.remove(m)
    hub = cyl_me(.2, .18, .03, 24); hub.transform(Matrix.Translation((0, 0, -.75))); bm.from_mesh(hub); bpy.data.meshes.remove(hub)
    for k in range(3):
        a = TAU * k / 3
        d = Vector((math.cos(a), math.sin(a), 0))
        path = [Vector((0, 0, -.7)) + d * .12, Vector((0, 0, -.85)) + d * .38, Vector((0, 0, -1.2)) + d * .36, Vector((0, 0, -1.4)) + d * .12]
        f = tube_me(spline([tuple(p) for p in path], 6), lambda t: .07 * (1 - .6 * t), 10)
        bm.from_mesh(f); bpy.data.meshes.remove(f)
    return finish(bm, 'claw', 40)
