"""
props.py : interior sets and machines of BUILT DIFFERENT.

Interior convention: the conveyor runs along +X at y = 0 (children ride left -> right), the camera sits on the -Y
side, walls are behind at +Y. Belt top at BELT_Z. 1 unit = one child.
"""
from kit import *
from cast import *
from sets import BELT_Z, grimy_glass, puffs

# ------------------------------------------------------------------ palettes per era
def iron_mat(era='then'):
    return enamel('#2E302C', .45, chips=.3, rust=.55, grime=.6, coat=.15) if era == 'then' else lacquer('#1f6f8b', rough=.3)

def bolt_mat(era='then'):
    return metal('iron', tarnish=.55) if era == 'then' else metal('brass', tarnish=.05)

# ------------------------------------------------------------------ signs
def sign(text, w, h, loc, plate='#BDB39A', ink='stampred', fnt='impact.ttf', depth=.09, era='then', parent=None, rot=(0, 0, 0),
         frame=True, bolts=True, fill=.86, name='sign'):
    """enamel sign plate in the XZ plane facing -Y with raised letters. Returns (root, letters_list)."""
    root = empty(name, parent, loc, rot)
    worn = era == 'then'
    pm = enamel(plate, .45, chips=.45 if worn else 0, rust=.5 if worn else 0, grime=.55 if worn else 0, coat=.3 if worn else .8, streaks=.8)
    im = enamel(ink, .35, chips=.25 if worn else 0, rust=.3 if worn else 0, grime=.35 if worn else 0, coat=.6 if worn else .9, streaks=.4)
    box((w, .12, h), pm, .03, parent=root, loc=(0, 0, 0), name=name + '_plate')
    if frame:
        box((w + .16, .08, h + .16), iron_mat(era), .03, parent=root, loc=(0, .05, 0), name=name + '_frame')
    if bolts:
        rivets([(x, -.07, z) for x in (-w / 2 + .12, w / 2 - .12) for z in (-h / 2 + .12, h / 2 - .12)], .035, bolt_mat(era), parent=root, name=name + '_bolts')
    g, L = letters(text, im, fnt, 1, depth, .01, 2, 1.05, 6, parent=root, loc=(0, -.1, 0), width=w * fill)
    return root, L, g

def neon(text, loc, width, color='#E2321F', fnt='arialbd.ttf', parent=None, rot=(0, 0, 0), strength=0.0, name='neon'):
    """glass-tube style sign: thin letters with an animatable emission (nodes['STR'])"""
    m = glow(color, strength, name + '_glow')
    g, L = letters(text, m, fnt, 1, .04, .018, 3, 1.05, 8, parent=parent, loc=loc, width=width)
    g.rotation_euler = [rad(a) for a in rot]
    return g, L, m

# ------------------------------------------------------------------ conveyor along X
def conveyor_x(x0, x1, era='then', y=0.0, legs=True, rng=None):
    rng = rng or random.Random(5)
    iron = iron_mat(era); H = {}
    for s in (-1, 1):
        box((x1 - x0, .13, .24), iron, .02, loc=((x0 + x1) / 2, y + s * 1.12, .30), name='rail')
        box((x1 - x0, .05, .26), enamel('#1f211e', .5, .1, .3, .6) if era == 'then' else lacquer('marigold'), .01, loc=((x0 + x1) / 2, y + s * 1.06, .16), name='skirt')
    if legs:
        tile(box_me((.16, .16, .18), .02, 2), [TRS((x, y + s * 1.06, .09)) for x in np.arange(x0 + .4, x1, 1.6) for s in (-1, 1)], 'legs', None, iron)
    rivets([(x, y - 1.19, .33) for x in np.arange(x0, x1, .5)], .018, bolt_mat(era), normal=(0, -1, 0), name='railbolts')
    M = [TRS((x, y, BELT_Z - .025), (0, rng.uniform(-.4, .4), rng.uniform(-.2, .2))) for x in np.arange(x0 - 8, x1, .2)]
    wm = wood('#4a4038', '#2a231e', 1.4, .75, 0, 'Y', dust=.25, worn=.6) if era == 'then' else wood('#C99B62', '#9C6E3E', 1.4, .5, .3, 'Y')
    H['slats'] = tile(box_me((.17, 2.0, .05), .008, 1), M, 'slats', None, wm)
    return H

def belt_run(slats, f0, f1, speed_fn):
    """speed_fn(f) -> x offset at frame f"""
    s0 = slats.location.copy()
    bake(slats, f0, f1, loc=lambda f: (s0.x + speed_fn(f), s0.y, s0.z))

# ------------------------------------------------------------------ the hall (THEN interior)
def hall(era='then', x0=-14, x1=14, wall_y=5.0, lamps_x=None, seed=4, windows=True, pillars_front=True, belt=True):
    rng = random.Random(seed); H = {'lamps': [], 'bulbs': []}
    then = era == 'then'
    iron = iron_mat(era)
    box((80, 60, .2), concrete('#4a4c46', .3, .85, .45, '#252623') if then else wood('#D9B27C', '#B48550', .6, .5, .3, 'X'), 0, loc=(0, 10, -.1), name='floor')
    if belt:
        H.update(conveyor_x(x0 - 6, x1 + 6, era, rng=rng))
    with into('hallwalls'):
        w = x1 - x0 + 16
        brick_wall(w, 3.2, brickmat('#5c3b2e', '#2a1c16', .7) if then else brickmat('#B5523B', '#7C3324', .05), .21, .078, .1, .011, seed=seed, loc=((x0 + x1) / 2, wall_y, 0))
        panel = enamel('bottle', .42, chips=.28, rust=.40, grime=.7, coat=.3, streaks=.9, var=.06) if then else enamel('#2F9E8F', .35, 0, 0, 0, var=.05)
        M = []
        for r_ in range(5):
            for c_ in range(int(w / 2) + 1):
                M.append(TRS(((x0 + x1) / 2 - w / 2 + 1 + c_ * 2, wall_y + .02, 3.95 + r_ * 1.48), (rng.uniform(-.25, .25), 0, rng.uniform(-.3, .3))))
        tile(box_me((1.97, .06, 1.45), .012, 1), M, 'panels', None, panel)
        box((w, .1, 8), plain('#0c0d0c', .9), 0, loc=((x0 + x1) / 2, wall_y + .14, 6), name='backing')
        box((w, .3, .26), iron, .03, loc=((x0 + x1) / 2, wall_y - .1, 3.25), name='band')
        if windows:
            gl = grimy_glass('#B9B27A', .22, .45) if then else grimy_glass('#FFE6A8', 2.5, .1, .1)
            for x in np.arange(x0, x1 + .1, 4.0):
                box((2.6, .16, 2.4), iron, .03, loc=(x, wall_y - .08, 6.6), name='winframe')
                box((2.3, .05, 2.1), gl, 0, loc=(x, wall_y - .17, 6.6), name='winglass')
                tile(box_me((.04, .05, 2.1), .008, 1), [TRS((x - 1.15 + i * 2.3 / 5, wall_y - .2, 6.6)) for i in range(1, 5)], 'mull', None, iron)
                tile(box_me((2.3, .05, .04), .008, 1), [TRS((x, wall_y - .2, 5.55 + i * 2.1 / 4)) for i in range(1, 4)], 'mull', None, iron)
        # roof trusses and the claw rail
        for x in np.arange(x0 - 6, x1 + 7, 3.0):
            tube([(x, -2.5, 8.6), (x, wall_y, 8.6)], iron, .12, 10, name='truss')
            tube([(x, -2.5, 7.6), (x, wall_y, 7.6)], iron, .07, 8, name='truss2')
        box((x1 - x0 + 16, .3, .36), iron, .03, loc=((x0 + x1) / 2, 0, 4.1), name='clawrail')
        box((x1 - x0 + 16, .14, .1), bolt_mat(era), .01, loc=((x0 + x1) / 2, 0, 3.9), name='clawtrack')
        # pillars behind and (for parallax) in front of the belt
        for x in np.arange(x0 - 4, x1 + 5, 6.0):
            box((.45, .45, 9), iron, .04, loc=(x, wall_y - .5, 4.5), name='pillar')
            rivets([(x, wall_y - .74, z) for z in np.arange(.4, 8.6, .45)], .03, bolt_mat(era), name='pillarbolts')
            if pillars_front:
                box((.5, .5, 9), iron, .04, loc=(x + 3, -4.6, 4.5), name='pillar_f')
    # hanging lamps
    bulb = glow(kelvin(2300) if then else kelvin(3200), 22.0, 'hallbulb'); H['bulb_mat'] = bulb
    for x in (lamps_x if lamps_x is not None else np.arange(x0, x1 + .1, 4.0)):
        tube([(x, -.6, 8.6), (x, -.6, 5.6)], iron, .025, 6, name='lampwire')
        lathe([(.05, .32), (.42, 0), (.46, -.06), (.4, -.05)], enamel('bottle', .35, .3, .5, .5) if then else lacquer('marigold'), 40, loc=(x, -.6, 5.6), name='shade', cap=False)
        ball(.11, bulb, 20, 12, loc=(x, -.6, 5.45), name='bulb')
        sp_ = spot((x, -.6, 5.4), (x, 0, 0), 520, 2300 if then else 3400, 75, .6, .12, 'hall_lamp')
        if then: sp_.data.color = mixc(kelvin(2400) + (1,), '#c8d090', .3)[:3]
        H['lamps'].append(sp_)
    return H

# ------------------------------------------------------------------ claw rig
def claw_rig(name='claw', era='then', parent=None, loc=(0, 0, 0)):
    """a three-finger grab on a long rod. root origin = top of the rod. fingers open/close via set_claw(); grip = empty
    between the fingertips (parent snatched things here)"""
    steel = bolt_mat(era); iron = iron_mat(era)
    root = empty(name, parent, loc)
    cyl(.07, 4.0, steel, .01, 16, parent=root, loc=(0, 0, -4.0), name='rod')
    hub = cyl(.22, .2, iron, .03, 24, parent=root, loc=(0, 0, -4.1), name='hub')
    fingers = []
    for k in range(3):
        a = 120 * k + 90
        piv = empty('fpiv', root, (math.cos(rad(a)) * .17, math.sin(rad(a)) * .17, -4.08), (0, 0, a))
        path = [(0, 0, 0), (.22, 0, -.14), (.26, 0, -.42), (.12, 0, -.62)]
        tube(path, steel, lambda t: .055 * (1 - .55 * t), 10, smooth=5, parent=piv, name='finger')
        fingers.append(piv)
    grip = empty('grip', root, (0, 0, -4.62))
    return dict(root=root, fingers=fingers, grip=grip)

def set_claw(C, f0, f1, open_fn):
    """open_fn(f) -> 0 closed .. 1 open (fingers splay outwards)"""
    for piv in C['fingers']:
        a = math.degrees(piv.rotation_euler.z)
        bake(piv, f0, f1, rot=lambda f, a=a: (0, -38 * open_fn(f) + 6, a))

# ------------------------------------------------------------------ grey dolls
DOLL = dict(girl=False, skin='doll', top='doll', bottom='dolldark', trim='dolldark', hair='boy', bun=False, plaits=False,
            ribbon='dolldark', dream=None, hair_c='dolldark')

def doll(label='DOCTOR', girl=False, name='doll', parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, mood='flat'):
    S = dict(DOLL); S['girl'] = girl; S['hair'] = 'girl' if girl else 'boy'
    K = kid(S, name, parent, loc, rot, scale, mood=mood, dream=False)
    if label:
        p, L, g = sign(label, .27, .085, (0, -.165, .50), '#9a9c96', 'stampred', 'impact.ttf', .02, 'then', K['root'], frame=False, bolts=False, fill=.84, name='label')
        for o in p.children:
            if o.name.startswith('label_plate'): o.scale = (1, .25, 1)
    return K

def crowd_doll_me(label=True):
    """one merged low-poly doll for crowds (material slots: 0 body, 1 head, 2 eyes, 3 label)"""
    bm = bmesh.new()
    def add(me, mi):
        me.polygons.foreach_set('material_index', [mi] * len(me.polygons))
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    prof = [(.12, 0), (.14, .02), (.14, .07), (.17, .15), (.15, .30), (.13, .42), (.15, .53), (.12, .59), (.06, .63), (.05, .67)]
    add(lathe_me(prof, 16, 'cb', 50), 0)
    h = ball_me(.19, 14, 10); h.transform(Matrix.Translation((0, 0, .8))); add(h, 1)
    for s in (-1, 1):
        e = ball_me(.028, 6, 4); e.transform(Matrix.Translation((s * .063, -.178, .81))); add(e, 2)
    if label:
        p = box_me((.24, .02, .08), 0, 1); p.transform(Matrix.Translation((0, -.15, .5))); add(p, 3)
    me = bpy.data.meshes.new('crowddoll'); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return me

@cached
def wave_paint(base='doll', dark='dolldark', mode='body', wave=False, palette=('marigold', 'vermilion', 'rani', 'parrot', 'peacock', 'indigo', 'sky', 'coral', 'lemon')):
    """grey lacquer that turns into a bright per-instance colour where the colour wave has passed.
    Animate nodes['WAVE'] (radius in world units from nodes['CX'],['CY'])."""
    nt = NT('wavepaint'); p = nt.coord('Object')
    r = nt.attr('rnd')
    g = nt.mix(nt.smooth(nt.noise(p, 9, 3), .3, .8, 0, .25), base, dark)
    stops = [(i / len(palette), c) for i, c in enumerate(palette)]
    bright = nt.ramp(r, stops, 'CONSTANT')
    if mode == 'head':
        bright = nt.ramp(r, [(0, 'beech'), (.25, 'teak'), (.5, 'sheesham'), (.75, 'walnut')], 'CONSTANT')
    if wave:
        pos = nt.add('NewGeometry').outputs['Position']
        x, y, z = nt.sep(pos)
        cx, cy = nt.value(0.0, 'CX'), nt.value(0.0, 'CY')
        d = nt.vm('LENGTH', nt.comb(nt.sub(x, cx), nt.sub(y, cy), 0))
        w = nt.value(-1.0, 'WAVE')
        k = nt.smooth(nt.sub(w, d), -.15, .15)
        c = nt.mix(k, g, bright)
        ro = nt.mixf(k, .55, .3); ct = nt.mixf(k, .2, 1.0)
        em = nt.mul(nt.smooth(nt.sub(w, d), -.3, 0), nt.smooth(nt.sub(w, d), .6, 0))
        return nt.done(nt.bsdf(base=c, rough=ro, coat=ct, coat_r=.07, emit=bright, emit_s=nt.mul(em, 2.0)))
    return nt.done(nt.bsdf(base=g, rough=.55, coat=.2, coat_r=.2))

def crowd(points, label=True, wave=False, rot=(0, 0, 0), seed=9, name='crowd', jitter=6):
    """thousands of identical dolls (one object) at points. rnd attribute picks each doll's NOW colour."""
    rng = random.Random(seed)
    me = crowd_doll_me(label)
    mats = [wave_paint('doll', 'dolldark', 'body', wave), wave_paint('doll', 'dolldark', 'head', wave),
            lacquer('#0b0908', grain=0), enamel('stampred', .4, .2, .2, .3)]
    M = [TRS(p, (rot[0], rot[1], rot[2] + rng.uniform(-jitter, jitter))) for p in points]
    return tile(me, M, name, [rng.random() for _ in points], mats)

# ------------------------------------------------------------------ the press
def press(era='then', loc=(0, 0, 0), label_l='DOCTOR', label_r='ENGINEER'):
    """Two-column stamping press straddling the belt (belt along X through it). Ram travels in Z.
    H['ram'] : empty to animate (z offset 0 = up, -RAM_DROP = die on the belt). The die is a hollow bell that
    swallows a child whole."""
    then = era == 'then'
    iron = iron_mat(era); steel = bolt_mat(era)
    paint = enamel('#3d433d', .4, chips=.35, rust=.5, grime=.7, coat=.2, streaks=.9) if then else lacquer('vermilion')
    H = {}; root = empty('press', None, loc); H['root'] = root
    for s in (-1, 1):
        box((.9, 1.4, 9.0), paint, .06, parent=root, loc=(s * 2.3, .2, 4.5), name='column')
        rivets([(s * 2.3 + dx, -.52, z) for dx in (-.35, .35) for z in np.arange(.4, 8.8, .5)], .035, steel, parent=root, name='colbolts')
        box((1.2, 1.8, .6), iron, .05, parent=root, loc=(s * 2.3, .2, .3), name='foot')
    box((5.8, 1.7, 1.6), paint, .08, parent=root, loc=(0, .2, 8.9), name='crown')
    rivets([(x, -.66, z) for x in np.arange(-2.7, 2.8, .4) for z in (8.25, 9.55)], .04, steel, parent=root, name='crownbolts')
    fly = gear(steel, 24, 1.5, .12, .2, .25, 6, .2, parent=root, loc=(0, .1, 10.6), name='flywheel')
    H['flywheel'] = fly
    for s in (-1, 1):
        gear(steel, 14, .6, .1, .18, .1, 4, parent=root, loc=(s * 1.85, -.65, 8.9), name='cog')
    tube([(-2.0, -.1, 9.4), (0, -.1, 10.6), (2.0, -.1, 9.4)], steel, .06, 8, smooth=5, parent=root, name='belt_drive')
    # ram: guide bars + crosshead + piston + the die bell
    ram = empty('ram', root, (0, 0, 0)); H['ram'] = ram
    box((4.0, 1.2, .9), paint, .06, parent=ram, loc=(0, .1, 6.2), name='crosshead')
    cyl(.32, 2.0, metal('chrome' if not then else 'steel', .2, .4), .02, 32, parent=ram, loc=(0, .1, 6.6), name='piston')
    bell = lathe([(.62, 0), (.64, .05), (.66, 1.6), (.5, 1.75), (.18, 1.8), (.18, 2.3)], steel, 48, parent=ram, loc=(0, 0, 3.9), name='die', cap=True)
    H['die'] = bell
    torus(.66, .05, iron, 48, 8, parent=ram, loc=(0, 0, 3.92), name='dielip')
    # option dial on the crown: two lamps and a needle
    H['lamp_l'] = glow('#ffd27a', .05, 'lampL'); H['lamp_r'] = glow('#ffd27a', .05, 'lampR')
    for s, lab, m in ((-1, label_l, H['lamp_l']), (1, label_r, H['lamp_r'])):
        if not lab: continue
        r_, L, g = sign(lab, 2.2, .55, (s * 1.35, -.78, 8.95), '#BDB39A', 'stampred', 'impact.ttf', .06, era, root, frame=True, bolts=False, fill=.8, name='opt')
        ball(.16, m, 20, 12, parent=root, loc=(s * 1.35, -.82, 9.5), name='optlamp')
    return H

def ram_slam(H, f0, f1, hits, drop=3.45, down=4, up=8):
    """hits: frames where the die lands. The ram falls (ease-in, `down` frames) and climbs back (ease-io, `up` frames)."""
    def z(f):
        for h in hits:
            if h - down <= f <= h: return -drop * ease_in(seg(f, h - down, h), 2.2)
            if h < f <= h + 2: return -drop + .03 * math.sin((f - h) * 2)
            if h + 2 < f <= h + 2 + up: return -drop * (1 - ease_io(seg(f, h + 2, h + 2 + up)))
        return 0.0
    bake(H['ram'], f0, f1, loc=lambda f: (0, 0, z(f)))
    return z

# ------------------------------------------------------------------ helpers
def meshes_under(root):
    out = []
    def rec(o):
        if o.type in ('MESH', 'CURVE', 'FONT'): out.append(o)
        for c in o.children: rec(c)
    rec(root); return out

def hide_tree(root, f0, f1, hidden_fn):
    """key render visibility of every mesh under root: hidden_fn(f) -> True = hidden"""
    for o in meshes_under(root):
        bake(o, f0, f1, hide=hidden_fn)

def dream_copy(kind, parent, scale=1.45, rot=(0, 0, 0)):
    h = empty('dreamcopy', parent, (0, 0, 0), rot, scale)
    DREAM_FN[kind](parent=h)
    return h

# ------------------------------------------------------------------ TIMEPASS bin
def dustbin(era='then', loc=(0, 0, 0), word='TIMEPASS', r=1.25, h=1.8):
    """big tin bin with a hinged lid. H['lid_hinge'] rotates about X (0 = shut, -105 = wide open, hinge at the back)."""
    then = era == 'then'
    body = enamel('#5d6259', .45, chips=.45, rust=.55, grime=.7, coat=.2, streaks=1.0) if then else lacquer('parrot')
    root = empty('bin', None, loc); H = {'root': root}
    lathe([(r * .94, 0), (r, .08), (r, h - .06), (r * 1.02, h)], body, 64, parent=root, name='bin_body', cap=False)
    lathe([(0, .02), (r * .95, .02)], plain('#050505'), 32, parent=root, name='bin_floor')
    for z in (.35, h * .5, h - .3):
        torus(r + .02, .035, bolt_mat(era), 64, 8, parent=root, loc=(0, 0, z), name='bin_rib')
    torus(r * 1.02, .05, bolt_mat(era), 64, 10, parent=root, loc=(0, 0, h), name='bin_rim')
    # stencilled word bent around the drum: one letter per object placed on the curve
    red = enamel('stampred', .35, .3, .4, .4, coat=.4) if then else lacquer('lemon')
    g, L = letters(word, red, 'stencil.ttf', 1, .04, .006, 1, 1.0, 6, parent=root, loc=(0, 0, 0), width=1.95)
    for o in L:
        x = o.location.x; a = x / (r + .02)
        o.location = (math.sin(a) * (r + .02), -math.cos(a) * (r + .02), h * .5 + .05)
        o.rotation_euler = (0, 0, a)
    H['letters'] = L
    hinge = empty('lid_hinge', root, (0, r, h + .02)); H['lid_hinge'] = hinge
    lid = lathe([(0, .14), (r * .5, .12), (r * 1.06, .02), (r * 1.08, -.06)], body, 64, parent=hinge, loc=(0, -r, 0), name='lid', cap=True)
    tube([(-.3, -r, .14), (-.25, -r, .32), (.25, -r, .32), (.3, -r, .14)], bolt_mat(era), .035, 10, smooth=4, parent=hinge, name='lid_handle')
    return H

# ------------------------------------------------------------------ grown-ups
ADULT_GREY = dict(girl=False, skin='doll', top='doll', bottom='dolldark', trim='dolldark', hair='boy', bun=False, plaits=False,
                  ribbon='dolldark', dream=None, hair_c='dolldark')

def adult(spec=None, name='adult', parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.55, glasses=False, glass_mat=None, mood='flat',
          moustache=False, bindi=None):
    """a grown-up: a taller, slimmer peg doll (the child builder scaled, with a longer body)"""
    S = dict(ADULT_GREY); S.update(spec or {})
    K = kid(S, name, parent, loc, rot, scale, mood=mood, dream=False)
    K['body'].scale = (.92, .92, 1.18)
    K['head'].location.z = .87; K['head'].scale = (.175,) * 3
    for a in (K['armL'], K['armR']): a.location.z = .62; a.scale = (1, 1, 1.25)
    h = K['head']
    if glasses:
        gm = glass_mat or glow('#dfe7ea', 0.0, 'glint')
        rim = metal('gunmetal', .3)
        for s in (-1, 1):
            p = Vector((s * math.sin(.34) * .99, -math.cos(.34) * .99 - .06, .05))
            torus(1.0, .06, rim, 24, 8, parent=h, loc=tuple(p), rot=(90, 0, math.degrees(s * .34)), scale=.27, name='glassrim')
            cyl(1.0, .02, gm, 0, 24, parent=h, loc=tuple(p + Vector((0, -.02, 0))), rot=(90, 0, math.degrees(s * .34)), scale=(.25, .25, 1), name='lens')
        tube([(-.12, -1.03, .06), (0, -1.06, .09), (.12, -1.03, .06)], rim, .025, 6, parent=h, name='bridge')
        K['glass_mat'] = gm
    if moustache:
        tube([(-.25, -.96, -.18), (-.1, -1.0, -.12), (0, -1.0, -.15), (.1, -1.0, -.12), (.25, -.96, -.18)], lacquer(S['hair_c']), .06, 8, smooth=4, parent=h, name='moustache')
    if bindi:
        ball(1.0, lacquer(bindi, grain=0), 12, 8, parent=h, loc=(0, -.99, .2), scale=.045, name='bindi')
    return K

def arrow_plate(w=.9, h=.45, mat=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), name='arrow'):
    pts = [(-w / 2, -h * .18), (w * .1, -h * .18), (w * .1, -h / 2), (w / 2, 0), (w * .1, h / 2), (w * .1, h * .18), (-w / 2, h * .18)]
    return plate(pts, mat, .06, .01, 2, parent=parent, loc=loc, rot=rot, name=name)

def steel_mask(era='then', parent=None, loc=(0, 0, 0), name='mask'):
    """a riveted steel face plate shaped to a child's head (unit-sphere head coords * .19), facing -Y. Two eye slits, no mouth."""
    steel = metal('steel', .35, .7, .4)
    root = empty(name, parent, loc)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=.215)
    kill = [v for v in bm.verts if v.co.y > -.03 or v.co.z > .17 or v.co.z < -.19]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.018)
    me = finish(bm, 'maskshell', 40)
    obj(me, 'maskshell', steel, root)
    for s in (-1, 1):
        box((.075, .02, .022), plain('#020202', .9), .005, parent=root, loc=(s * .065, -.22, .01), rot=(0, 0, s * 18), name='slit')
        cyl(.022, .02, metal('iron', .4, .5, .3), .004, 6, parent=root, loc=(s * .16, -.17, -.05), rot=(90, 0, s * 40), name='maskbolt_hole')
    rivets([(x, -.215, z) for x in (-.12, -.04, .04, .12) for z in (-.12,)], .012, metal('iron'), parent=root, name='maskrivets')
    box((.5, .03, .03), steel, .008, parent=root, loc=(0, .02, .1), name='strap')
    return root

def stove(era='then', parent=None, loc=(0, 0, 0)):
    root = empty('stove', parent, loc)
    body = enamel('#5d6259', .45, .4, .5, .6) if era == 'then' else lacquer('peacock')
    box((.9, .6, .55), body, .04, parent=root, loc=(0, 0, .275), name='stove_body')
    for s in (-1, 1):
        torus(.13, .02, metal('iron'), 24, 6, parent=root, loc=(s * .22, 0, .565), name='burner')
    tawa = lathe([(0, 0), (.2, .01), (.22, .03)], metal('iron', .5), 32, parent=root, loc=(.22, 0, .58), name='tawa')
    lathe([(.11, 0), (.13, .02), (.13, .2), (.14, .22)], metal('copper' if era != 'then' else 'tin', .35), 32, parent=root, loc=(-.22, 0, .58), name='pot', cap=False)
    return root

# ------------------------------------------------------------------ the kitchen hatch (S05 THEN / S14 NOW)
def hatch(era='then', word_a='GIRLS', word_b='KITCHEN'):
    """a booth in the factory wall: tiled kitchen behind, a sign on the lintel: WORD_A -> WORD_B (word_b on its own plate,
    so S14 can flip it). Rolling shutter H['shutter'] (z offset 0 = up, -SHUT_DROP = down at the front)."""
    then = era == 'then'
    iron = iron_mat(era); H = {}
    tile_m = enamel('#C9C6B4' if then else '#F6E9CF', .3, chips=.3 if then else 0, rust=.3 if then else 0, grime=.6 if then else 0, coat=.6)
    M = [TRS((x, 1.05, z)) for x in np.arange(-2.4, 2.5, .2) for z in np.arange(.1, 3.2, .2)]
    tile(box_me((.19, .04, .19), .012, 1), M, 'tiles', None, tile_m)
    box((5.2, .1, 3.4), plain('#1a1a18', .8), 0, loc=(0, 1.12, 1.7), name='tilebacking')
    stove(era, None, (.55, .55, BELT_Z))
    for i, x in enumerate((-.7, -.35, .0)):
        tube([(x, .9, 2.55), (x, .9, 2.2)], metal('iron'), .01, 5, name='hook')
        lathe([(0, 0), (.12, .01), (.14, .05)], metal('copper' if not then else 'iron', .4, .5, .4 if then else 0), 24, loc=(x, .86, 2.05 - .1 * i), rot=(90, 0, 0), name='pan')
    wall = brickmat('#5c3b2e', '#2a1c16', .7) if then else brickmat('#C8664A', '#8C3F2C', .05)
    for s in (-1, 1):
        brick_wall(2.6, 3.8, wall, .21, .078, .1, .011, seed=11 + s, loc=(s * 2.45, -.75, 0))
    box((2.6, .12, .9), wall and concrete('#4a352c'), 0, loc=(0, -.75, 3.25), name='overlintel')
    for s in (-1, 1):
        box((.22, .4, 2.9), iron, .03, loc=(s * 1.19, -.85, 1.45), name='hatchpost')
    box((2.7, .45, .4), iron, .03, loc=(0, -.86, 2.95), name='lintel')
    # sign: WORD_A  ->  WORD_B
    sa, La, ga = sign(word_a, 1.0, .42, (-.85, -1.43, 3.85), era=era, name='signA', fill=.84)
    arrow_plate(.55, .3, enamel('stampred', .35, .2, .3, .3) if then else lacquer('vermilion'), loc=(-.02, -1.43, 3.85), name='signArrow')
    H['signB'], H['signB_letters'], _ = sign(word_b, 1.25, .42, (.85, -1.43, 3.85), era=era, name='signB', fill=.84)
    # rolling shutter in front of the hatch
    sh = empty('shutter', None, (0, -1.12, 0)); H['shutter'] = sh
    tile(box_me((2.3, .05, .13), .015, 2), [TRS((0, 0, 3.0 + i * .14)) for i in range(19)], 'shutter_slats', None,
         enamel('#5b5f58', .45, chips=.35, rust=.6, grime=.65, coat=.2, streaks=.9) if then else lacquer('sky'), parent=sh)
    box((2.35, .09, .12), iron, .02, parent=sh, loc=(0, 0, 2.94), name='shutter_bar')
    box((2.8, .5, 2.6), iron, .03, loc=(0, -1.12, 4.45), name='shutter_box')
    return H

# ------------------------------------------------------------------ the die, pre-broken (S11)
def bell_shards(mat, parent=None, loc=(0, 0, 0), na=9, bands=(0.0, .38, .8, 1.22, 1.62), seed=3, th=.05):
    """the die bell as shards that fit together exactly. Returns (shards[list of (obj, centre, band, seg)], crack_paths)."""
    rng = random.Random(seed)
    def R(z): return .62 + .04 * min(1, z / 1.6)
    nb = len(bands) - 1
    # jittered boundary angles per band edge (so cracks zig-zag)
    A = [[TAU * (i + rng.uniform(-.22, .22)) / na for i in range(na)] for _ in range(nb)]
    shards, cracks = [], []
    for b in range(nb):
        z0, z1 = bands[b], bands[b + 1]
        for i in range(na):
            a0 = A[b][i]; a1 = A[b][(i + 1) % na] + (TAU if i == na - 1 else 0)
            steps = 6; zs = 4
            bm = bmesh.new(); grid_o, grid_i = [], []
            for kz in range(zs + 1):
                z = z0 + (z1 - z0) * kz / zs
                row_o, row_i = [], []
                for ka in range(steps + 1):
                    a = a0 + (a1 - a0) * ka / steps
                    r = R(z)
                    row_o.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)))
                    row_i.append(bm.verts.new((math.cos(a) * (r - th), math.sin(a) * (r - th), z)))
                grid_o.append(row_o); grid_i.append(row_i)
            for kz in range(zs):
                for ka in range(steps):
                    bm.faces.new((grid_o[kz][ka], grid_o[kz][ka + 1], grid_o[kz + 1][ka + 1], grid_o[kz + 1][ka]))
                    bm.faces.new((grid_i[kz][ka + 1], grid_i[kz][ka], grid_i[kz + 1][ka], grid_i[kz + 1][ka + 1]))
            for kz in range(zs):
                for ka in (0, steps):
                    q = (grid_o[kz][ka], grid_o[kz + 1][ka], grid_i[kz + 1][ka], grid_i[kz][ka])
                    bm.faces.new(q if ka == 0 else q[::-1])
            for kz, ka_range in ((0, range(steps)), (zs, range(steps))):
                for ka in ka_range:
                    q = (grid_o[kz][ka], grid_i[kz][ka], grid_i[kz][ka + 1], grid_o[kz][ka + 1])
                    bm.faces.new(q if kz == 0 else q[::-1])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = finish(bm, 'shard', 50)
            am = (a0 + a1) / 2; zm = (z0 + z1) / 2
            c = Vector((math.cos(am) * R(zm), math.sin(am) * R(zm), zm))
            me.transform(Matrix.Translation(-c))
            ob = obj(me, 'shard', mat, parent, tuple(Vector(loc) + c))
            shards.append((ob, c, b, i))
            # the vertical crack on this shard's left edge (in the band), slightly outside the surface
            cracks.append(('v', b, i, [(math.cos(a0) * (R(z) + .004), math.sin(a0) * (R(z) + .004), z) for z in np.linspace(z0, z1, 5)]))
        if b > 0:
            pts = []
            for i in range(na * 3 + 1):
                a = TAU * i / (na * 3)
                pts.append((math.cos(a) * (R(z0) + .004), math.sin(a) * (R(z0) + .004), z0 + rng.uniform(-.02, .02)))
            cracks.append(('h', b, -1, pts))
    return shards, cracks

# ------------------------------------------------------------------ split-flap
def flap_card(front, back, w=.62, h=.95, parent=None, name='card', ink='#F4F1EA', card='#141414'):
    """a split-flap card: hinge (origin) across its middle, front glyph faces -Y, back glyph is upright after a 180 flip about X"""
    root = empty(name, parent, (0, 0, 0))
    cm = lacquer(card, grain=0, rough=.35, coat=.6)
    im = lacquer(ink, grain=0, rough=.4, coat=.3)
    box((w, .02, h), cm, .02, parent=root, loc=(0, 0, 0), name='cardbody')
    if front:
        g = text(front, im, 'impact.ttf', 1, .012, .003, 1, 1.0, 6, parent=root, loc=(0, -.012, 0), width=None)
        k = (h * .78) / max(.001, g.dimensions.z) if g.dimensions.z else 1
        g.scale = (k, 1, k)
    if back:
        g2 = text(back, im, 'impact.ttf', 1, .012, .003, 1, 1.0, 6, parent=root, loc=(0, .012, 0), rot=(180, 0, 0))
        k = (h * .78) / max(.001, g2.dimensions.z) if g2.dimensions.z else 1
        g2.scale = (k, 1, k)
    box((w + .01, .03, .012), plain('#050505', .8), 0, parent=root, loc=(0, 0, 0), name='split')
    return root
