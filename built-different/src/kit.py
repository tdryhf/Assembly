"""
kit.py : modelling / shading / lighting / animation / render toolkit for BUILT DIFFERENT
Blender 5.2 + Cycles.

CONVENTIONS
  1 unit = height of one toy child.  Z up.  Characters FACE -Y.  Camera usually sits on the -Y side.
  All `rot` arguments are DEGREES.  Frames are LOCAL to the shot: 0 .. len-1 (f may be a float).
  Anything that moves is BAKED on every frame with linear keys (see bake()), so motion blur is exact.
"""
import bpy, bmesh, math, random, os, sys, json
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
from bpy_extras import anim_utils

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # .../built-different (Windows or Linux)
FONTS = r"C:\Windows\Fonts"
FONT_DIRS = [os.path.join(ROOT, 'fonts'), FONTS,
             os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts"), '/usr/share/fonts/truetype']
# Windows fonts the shot scripts name -> open-licence stand-ins kept in built-different/fonts (OFL, licences alongside)
FONT_ALIASES = {'impact.ttf': 'Anton-Regular.ttf', 'stencil.ttf': 'StardosStencil-Bold.ttf',
                'coopbl.ttf': 'AlfaSlabOne-Regular.ttf', 'arialbd.ttf': 'BowlbyOne-Regular.ttf'}
FPS = 24
rad = math.radians
TAU = math.tau

# ------------------------------------------------------------------ colour
def _s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hexc(h, a=1.0):
    h = h.lstrip('#')
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (_s2l(r), _s2l(g), _s2l(b), a)

C = {
    # NOW palette
    'marigold': '#F5A300', 'vermilion': '#E2321F', 'rani': '#DB1F73', 'parrot': '#2F9E4F',
    'peacock': '#057A9C', 'indigo': '#2E34A6', 'ivory': '#F6E9CF', 'sky': '#4FB3E0', 'coral': '#FF6B4A',
    'mint': '#7CCFA0', 'lemon': '#FFD23F', 'plum': '#6A2A6E',
    # THEN palette
    'bottle': '#4C5A52', 'soot': '#1B1C1A', 'iron': '#34342F', 'dirty': '#A39A7F', 'sick': '#8C9478',
    'rust': '#6B3A20', 'stampred': '#B3201A', 'doll': '#8D918C', 'dolldark': '#4A4E4B', 'fog': '#7F8C86',
    # skins (varnished woods) and hair
    'beech': '#E0AE7C', 'teak': '#C07F49', 'sheesham': '#935732', 'walnut': '#70442A',
    'hair': '#1A100B', 'hairbrown': '#3A2113', 'hairgrey': '#8F8B84',
    'white': '#F4F1EA', 'black': '#0B0A0A', 'brass': '#C9973F', 'gold': '#E8B23A',
}

def col(c):
    """'#hex' | palette name | (r,g,b[,a]) linear  ->  linear rgba"""
    if isinstance(c, str):
        return hexc(C[c]) if c in C else hexc(c)
    c = tuple(c)
    return c if len(c) == 4 else (*c, 1.0)

def scalec(c, k):
    c = col(c); return (c[0] * k, c[1] * k, c[2] * k, c[3])

def mixc(a, b, t):
    a, b = col(a), col(b)
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(4))

def kelvin(T):
    """approximate blackbody colour, linear rgb, max component = 1"""
    t = T / 100.0
    r = 255 if t <= 66 else 329.7 * ((t - 60) ** -0.1332)
    g = 99.47 * math.log(t) - 161.12 if t <= 66 else 288.12 * ((t - 60) ** -0.0755)
    b = 255 if t >= 66 else (0 if t <= 19 else 138.52 * math.log(t - 10) - 305.04)
    out = [_s2l(min(255, max(0, v)) / 255) for v in (r, g, b)]
    m = max(out); return tuple(v / m for v in out)

# ------------------------------------------------------------------ scene / collections
_CUR = [None]
_MATS = {}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if 'cycles' not in bpy.context.preferences.addons:
        import addon_utils; addon_utils.enable('cycles', default_set=True)
    _MATS.clear(); _CUR[0] = None
    sc = bpy.context.scene
    sc.render.fps = FPS
    return sc

class into:
    """with into('name') as coll:   -> new objects go into that collection.
    hidden=True keeps it out of the scene (use it as an instancing source)."""
    def __init__(self, name, hidden=False):
        self.name, self.hidden = name, hidden
    def __enter__(self):
        c = bpy.data.collections.get(self.name) or bpy.data.collections.new(self.name)
        if not self.hidden and c.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(c)
        self.prev = _CUR[0]; _CUR[0] = c
        return c
    def __exit__(self, *a):
        _CUR[0] = self.prev

def link(ob, coll=None):
    (coll or _CUR[0] or bpy.context.scene.collection).objects.link(ob)
    return ob

def place(ob, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = [rad(a) for a in rot]
    ob.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return ob

def empty(name='empty', parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
    ob = link(bpy.data.objects.new(name, None)); ob.empty_display_size = .05
    return place(ob, parent, loc, rot, scale)

def obj(me, name='obj', mat=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1, coll=None):
    """wrap a mesh into an object. mat may be one material or a list (slots)."""
    ob = bpy.data.objects.new(name, me)
    link(ob, coll)
    if mat is not None and len(me.materials) == 0:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            me.materials.append(m)
    return place(ob, parent, loc, rot, scale)

def clone(ob, parent='same', loc=None, rot=None, scale=None, mat=None):
    """linked duplicate (shares the mesh). mat overrides slot 0 on the OBJECT only."""
    o = ob.copy(); link(o)
    if parent != 'same': o.parent = parent
    if loc is not None: o.location = loc
    if rot is not None: o.rotation_euler = [rad(a) for a in rot]
    if scale is not None: o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    if mat is not None:
        o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mat
    return o

def clone_tree(root, parent=None, loc=None, rot=None, scale=None):
    """linked duplicate of an object and all its children; returns (new_root, {old: new})"""
    mapping = {}
    def rec(o, par):
        n = o.copy(); n.animation_data_clear(); link(n)
        n.parent = par; n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        mapping[o] = n
        for ch in o.children: rec(ch, n)
        return n
    r = rec(root, parent)
    if loc is not None: r.location = loc
    if rot is not None: r.rotation_euler = [rad(a) for a in rot]
    if scale is not None: r.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return r, mapping

# ------------------------------------------------------------------ shader DSL
_PB = dict(base='Base Color', metal='Metallic', rough='Roughness', ior='IOR', alpha='Alpha', normal='Normal',
           sss='Subsurface Weight', sss_r='Subsurface Radius', sss_s='Subsurface Scale', spec='Specular IOR Level',
           aniso='Anisotropic', trans='Transmission Weight', coat='Coat Weight', coat_r='Coat Roughness',
           coat_n='Coat Normal', coat_t='Coat Tint', sheen='Sheen Weight', sheen_r='Sheen Roughness',
           sheen_t='Sheen Tint', emit='Emission Color', emit_s='Emission Strength', diff_r='Diffuse Roughness')

class NT:
    """tiny node DSL. Any argument may be a socket, a number, a tuple or a colour name."""
    def __init__(self, name='mat'):
        self.mat = bpy.data.materials.new(name)
        if self.mat.node_tree is None:
            self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.t.nodes.clear()
    def put(self, sock, v):
        if v is None: return
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock); return
        if isinstance(v, str): v = col(v)
        if sock.type == 'RGBA':
            v = tuple(v) if hasattr(v, '__len__') else (v, v, v)
            if len(v) == 3: v = (*v, 1.0)
        elif sock.type == 'VECTOR':
            v = tuple(v)[:3] if hasattr(v, '__len__') else (v, v, v)
        elif hasattr(v, '__len__'):
            v = v[0]
        sock.default_value = v
    def add(self, kind, inp=None, **props):
        n = self.t.nodes.new('ShaderNode' + kind)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (inp or {}).items(): self.put(n.inputs[k], v)
        return n
    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.add('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): self.put(n.inputs[i], v)
        return n.outputs[0]
    def mul(self, a, b): return self.m('MULTIPLY', a, b)
    def plus(self, a, b): return self.m('ADD', a, b)
    def sub(self, a, b): return self.m('SUBTRACT', a, b)
    def vm(self, op, a, b=None, scale=None):
        n = self.add('VectorMath', operation=op)
        self.put(n.inputs[0], a); self.put(n.inputs[1], b)
        if scale is not None: self.put(n.inputs['Scale'], scale)
        return n.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else n.outputs['Vector']
    def mix(self, fac, a, b, blend='MIX'):
        n = self.add('Mix', data_type='RGBA', blend_type=blend)
        self.put(n.inputs[0], fac); self.put(n.inputs[6], a); self.put(n.inputs[7], b)
        return n.outputs[2]
    def mixf(self, fac, a, b):
        n = self.add('Mix', data_type='FLOAT')
        self.put(n.inputs[0], fac); self.put(n.inputs[2], a); self.put(n.inputs[3], b)
        return n.outputs[0]
    def ramp(self, fac, stops, interp='LINEAR'):
        n = self.add('ValToRGB'); cr = n.color_ramp; cr.interpolation = interp
        while len(cr.elements) > 1: cr.elements.remove(cr.elements[-1])
        cr.elements[0].position = stops[0][0]; cr.elements[0].color = col(stops[0][1])
        for p, c in stops[1:]:
            e = cr.elements.new(p); e.color = col(c)
        self.put(n.inputs[0], fac)
        return n.outputs[0]
    def smooth(self, v, lo, hi, a=0.0, b=1.0):
        n = self.add('MapRange', {'Value': v, 'From Min': lo, 'From Max': hi, 'To Min': a, 'To Max': b},
                     interpolation_type='SMOOTHSTEP')
        return n.outputs[0]
    def noise(self, vec=None, scale=5, detail=3, rough=.5, dist=0, color=False, dim='3D', w=None):
        n = self.add('TexNoise', {'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}, noise_dimensions=dim)
        if vec is not None and dim != '1D': self.put(n.inputs['Vector'], vec)
        if w is not None: self.put(n.inputs['W'], w)
        return n.outputs[1 if color else 0]
    def voro(self, vec, scale=5, feature='F1', rnd=1.0, out='Distance'):
        n = self.add('TexVoronoi', {'Scale': scale, 'Randomness': rnd}, feature=feature)
        self.put(n.inputs['Vector'], vec)
        return n.outputs[out]
    def wave(self, vec, scale=5, dist=0, detail=2, dscale=1, kind='BANDS', direction='X', profile='SIN'):
        n = self.add('TexWave', {'Scale': scale, 'Distortion': dist, 'Detail': detail, 'Detail Scale': dscale},
                     wave_type=kind, wave_profile=profile)
        if kind == 'BANDS': n.bands_direction = direction
        else: n.rings_direction = direction
        self.put(n.inputs['Vector'], vec)
        return n.outputs['Factor']
    def coord(self, kind='Object'): return self.add('TexCoord').outputs[kind]
    def map(self, vec, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
        n = self.add('Mapping', {'Location': loc, 'Rotation': [rad(a) for a in rot], 'Scale': scale})
        self.put(n.inputs['Vector'], vec)
        return n.outputs[0]
    def sep(self, vec):
        n = self.add('SeparateXYZ'); self.put(n.inputs[0], vec); return n.outputs[0], n.outputs[1], n.outputs[2]
    def comb(self, x=0, y=0, z=0):
        n = self.add('CombineXYZ')
        for i, v in enumerate((x, y, z)): self.put(n.inputs[i], v)
        return n.outputs[0]
    def bump(self, height, strength=.3, dist=.01, normal=None):
        n = self.add('Bump', {'Height': height, 'Strength': strength, 'Distance': dist})
        if normal is not None: self.put(n.inputs['Normal'], normal)
        return n.outputs[0]
    def info(self, out='Random'): return self.add('ObjectInfo').outputs[out]
    def geo(self, out='Pointiness'): return self.add('NewGeometry').outputs[out]
    def attr(self, name, out='Fac'):
        n = self.add('Attribute', attribute_name=name)
        return n.outputs[2 if out == 'Fac' else 0]
    def hsv(self, c, h=.5, s=1.0, v=1.0):
        n = self.add('HueSaturation', {'Hue': h, 'Saturation': s, 'Value': v, 'Color': c}); return n.outputs[0]
    def edge(self, radius=.01, lo=.0005, hi=.02, samples=4):
        """0..1 mask of convex+concave edges, via the bevel node (hero props only, slower)"""
        b = self.add('Bevel', {'Radius': radius}, samples=samples).outputs[0]
        d = self.vm('DOT_PRODUCT', b, self.geo('Normal'))
        return self.smooth(self.sub(1.0, d), lo, hi)
    def ao(self, dist=.3, samples=4, inside=False):
        return self.add('AmbientOcclusion', {'Distance': dist}, samples=samples, inside=inside).outputs['AO']
    def bsdf(self, **kw):
        n = self.add('BsdfPrincipled')
        for k, v in kw.items(): self.put(n.inputs[_PB.get(k, k)], v)
        return n.outputs[0]
    def mixs(self, fac, a, b):
        n = self.add('MixShader'); self.put(n.inputs[0], fac)
        self.t.links.new(a, n.inputs[1]); self.t.links.new(b, n.inputs[2]); return n.outputs[0]
    def emission(self, color, strength=1.0):
        return self.add('Emission', {'Color': color, 'Strength': strength}).outputs[0]
    def transparent(self, color=(1, 1, 1)):
        return self.add('BsdfTransparent', {'Color': color}).outputs[0]
    def value(self, v, name=None):
        n = self.add('Value'); n.outputs[0].default_value = v
        if name: n.name = name
        return n.outputs[0]
    def done(self, surf, disp=None, volume=None):
        o = self.add('OutputMaterial')
        if surf is not None: self.t.links.new(surf, o.inputs['Surface'])
        if disp is not None: self.put(o.inputs['Displacement'], disp)
        if volume is not None: self.t.links.new(volume, o.inputs['Volume'])
        return self.mat

def cached(fn):
    def w(*a, **k):
        key = (fn.__name__, repr(a), repr(sorted(k.items())))
        m = _MATS.get(key)
        if m is None:
            m = fn(*a, **k); _MATS[key] = m
        return m
    w.__doc__ = fn.__doc__; w.__name__ = fn.__name__
    return w

# ------------------------------------------------------------------ materials
def _fibre(nt, p, axis='Z', freq=55, squash=.06, detail=4):
    s = {'Z': (1, 1, squash), 'X': (squash, 1, 1), 'Y': (1, squash, 1)}[axis]
    return nt.noise(nt.map(p, scale=[v * freq for v in s]), 1.0, detail, .62)

def _dust(nt, amount, scale=9):
    """mask of settled dust on upward facing surfaces"""
    nz = nt.sep(nt.geo('Normal'))[2]
    up = nt.smooth(nz, .15, .95)
    n = nt.smooth(nt.noise(nt.coord('Object'), scale, 5, .6), .35, .7)
    return nt.mul(nt.mul(up, nt.plus(.35, nt.mul(n, .65))), amount)

@cached
def lacquer(color, grain=.16, rough=.34, coat=1.0, coat_rough=.07, var=.05, rings=.35, dust=0.0, axis='Z', seedy=True):
    """Glossy lac-turned wood. The hero material of the film. dust>0 for old, neglected things."""
    nt = NT('lacquer'); b = col(color); p = nt.coord('Object')
    if seedy:
        p = nt.vm('ADD', p, nt.vm('SCALE', nt.info('Location'), scale=.37))
    fib = nt.smooth(_fibre(nt, p, axis), .42, .80)
    blot = nt.noise(p, 2.7, 3)
    c = nt.mix(nt.mul(fib, grain), b, scalec(b, .42))
    c = nt.mix(nt.smooth(blot, .45, .8, 0, .30), c, mixc(scalec(b, 1.12), '#ffffff', .03))
    if var:
        r = nt.info('Random')
        c = nt.hsv(c, h=nt.smooth(r, 0, 1, .5 - var * .18, .5 + var * .18), v=nt.smooth(r, 1, 0, 1 - var, 1 + var))
    ax = {'X': 0, 'Y': 1, 'Z': 2}[axis]
    q = nt.sep(nt.coord('Object'))[ax]
    turn = nt.noise(dim='1D', w=nt.mul(q, 150), scale=1, detail=3)
    nrm = nt.bump(turn, rings * .12, .004)
    smudge = nt.noise(p, 6, 4, .6)
    ro = nt.smooth(smudge, .3, .75, rough * .8, rough * 1.35)
    cr = nt.smooth(smudge, .35, .8, coat_rough * .6, coat_rough * 2.2)
    ct = coat
    if dust:
        d = _dust(nt, dust)
        c = nt.mix(d, c, '#77735f')
        ro = nt.mixf(d, ro, .85); ct = nt.mixf(d, coat, 0.0)
    return nt.done(nt.bsdf(base=c, rough=ro, coat=ct, coat_r=cr, normal=nrm, spec=.5))

@cached
def skin(color, blush=0.0, blush_col='#E4574B', grain=.13, az=.62, el=-.30, size=.30):
    """Satin varnished wood for skin. blush>0 paints soft cheek discs (only for the unit-sphere head)."""
    nt = NT('skin'); b = col(color); p = nt.coord('Object')
    fib = nt.smooth(_fibre(nt, p, 'Z', 26 if blush else 60, .05), .45, .85)
    c = nt.mix(nt.mul(fib, grain), b, scalec(b, .50))
    c = nt.mix(nt.smooth(nt.noise(p, 2.2, 2), .4, .8, 0, .18), c, mixc(scalec(b, 1.15), '#ff9a60', .06))
    if blush:
        pn = nt.vm('NORMALIZE', p)
        masks = []
        for s in (-1, 1):
            d = (s * math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))
            masks.append(nt.smooth(nt.vm('DISTANCE', pn, d), size, size * .25))
        k = nt.mul(nt.m('MAXIMUM', *masks), blush)
        c = nt.mix(k, c, nt.mix(.55, c, blush_col))
    nrm = nt.bump(fib, .02, .004)
    return nt.done(nt.bsdf(base=c, rough=.42, coat=.55, coat_r=.18, normal=nrm, sss=.12, sss_r=(1, .35, .18), sss_s=.03, spec=.45))

@cached
def wood(light='#B98B5A', dark='#7C5530', scale=1.0, rough=.55, coat=.15, axis='Z', dust=0.0, worn=.3):
    """bare or oiled wood with growth rings and fibres running along `axis`; uses per-part `rnd` attribute if present"""
    nt = NT('wood'); p = nt.coord('Object')
    rnd = nt.attr('rnd')
    p = nt.vm('ADD', p, nt.comb(nt.mul(rnd, 7.3), nt.mul(rnd, 3.1), nt.mul(rnd, 11.7)))
    sq = {'Z': (1, 1, .10), 'X': (.10, 1, 1), 'Y': (1, .10, 1)}[axis]
    q = nt.map(p, scale=[s * scale for s in sq])
    warp = nt.noise(q, 3.0, 3, color=True)
    q2 = nt.vm('ADD', q, nt.vm('SCALE', warp, scale=.28))
    ring = nt.smooth(nt.noise(q2, 11, 2, .4), .30, .72)
    fine = nt.smooth(_fibre(nt, p, axis, 95 * scale, .03), .35, .75)
    c = nt.mix(ring, light, dark)
    c = nt.mix(nt.mul(fine, .40), c, scalec(dark, .5))
    c = nt.hsv(c, v=nt.smooth(rnd, 0, 1, .72, 1.18))
    stain = nt.smooth(nt.noise(p, 1.6 * scale, 5, .65), .5, .75)
    c = nt.mix(nt.mul(stain, worn), c, scalec(dark, .35))
    h = nt.plus(nt.mul(fine, .6), nt.mul(ring, .4))
    ro = nt.mixf(stain, rough, min(1, rough * 1.35)); ct = coat
    if dust:
        d = _dust(nt, dust); c = nt.mix(d, c, '#6f6b5a'); ro = nt.mixf(d, ro, .9)
    return nt.done(nt.bsdf(base=c, rough=ro, coat=ct, coat_r=.25, normal=nt.bump(h, .22, .004)))

_METALS = {'steel': ('#A9ABA8', .30), 'iron': ('#4B4A46', .48), 'brass': ('#C8923A', .26), 'copper': ('#B4643C', .30),
           'gunmetal': ('#2B2D2E', .36), 'chrome': ('#E4E6E8', .08), 'tin': ('#8E918F', .40), 'gold': ('#F0B63C', .20)}

@cached
def metal(kind='steel', rough=None, smudge=.5, tarnish=0.0, scratch=.5):
    """bare metal. tarnish 0..1 darkens/rusts it."""
    nt = NT('metal_' + kind); base, r0 = _METALS[kind]; r0 = rough if rough is not None else r0
    b = col(base); p = nt.coord('Object')
    n = nt.noise(p, 5, 6, .65); fine = nt.noise(nt.map(p, scale=(1, 1, 14)), 22, 3)
    c = nt.mix(nt.smooth(n, .35, .75, 0, .45), b, scalec(b, .55))
    ro = nt.smooth(n, .3, .75, r0 * (1 - .4 * smudge), r0 * (1 + .9 * smudge))
    met = 1.0
    if tarnish:
        t = nt.mul(nt.smooth(nt.noise(p, 3.4, 7, .7), .62 - .28 * tarnish, .78 - .2 * tarnish), min(1, .35 + tarnish))
        rustc = nt.ramp(nt.noise(p, 17, 5, .7), [(.3, '#2A1710'), (.55, '#5E301A'), (.75, '#8A4B26')])
        c = nt.mix(t, c, rustc); ro = nt.mixf(t, ro, .88); met = nt.mixf(t, 1.0, .05)
    nrm = nt.bump(nt.plus(nt.mul(fine, .4 * scratch), nt.mul(n, .6)), .10, .004)
    return nt.done(nt.bsdf(base=c, metal=met, rough=ro, normal=nrm, aniso=.2))

@cached
def enamel(color, rough=.38, chips=.35, rust=.3, grime=.35, coat=.4, edges=False, streaks=.5, var=0.0):
    """painted sheet metal: fade, vertical dirt streaks, chips down to rust/steel. chips=rust=grime=0 -> showroom new."""
    nt = NT('enamel'); b = col(color); p = nt.coord('Object')
    big = nt.noise(p, 1.3, 4, .6)
    c = nt.mix(nt.smooth(big, .35, .75, 0, .35), b, mixc(scalec(b, 1.12), '#cfd0c0', .10 if grime else .0))
    if var: c = nt.hsv(c, v=nt.smooth(nt.info('Random'), 0, 1, 1 - var, 1 + var))
    ro = nt.smooth(nt.noise(p, 7, 4), .3, .75, rough * .75, min(1, rough * 1.5)); met = 0.0; ct = coat
    height = nt.mul(nt.noise(p, 40, 3), .12)
    if grime:
        st = nt.smooth(nt.noise(nt.map(p, scale=(9, 9, .8)), 1, 5, .7), .45, .8)
        g = nt.mul(nt.plus(nt.mul(st, streaks), nt.mul(nt.smooth(big, .4, .7), .5)), grime)
        c = nt.mix(g, c, '#15130f'); ro = nt.mixf(g, ro, .8); ct = nt.mixf(g, coat, 0.0)
    if chips or rust:
        cn = nt.noise(p, 6.5, 9, .72)
        k = chips * .16
        if edges:
            cn = nt.plus(cn, nt.mul(nt.edge(.012), .22))
        chip = nt.smooth(cn, .70 - k, .715 - k)
        halo = nt.mul(nt.smooth(cn, .58 - k, .72 - k), rust)
        rustc = nt.ramp(nt.noise(p, 23, 6, .7), [(.3, '#24130D'), (.5, '#5A2D18'), (.72, '#8C4A23')])
        c = nt.mix(nt.mul(halo, .7), c, rustc)
        steel = nt.mix(rust, (.20, .20, .19, 1), rustc)
        c = nt.mix(chip, c, steel); ro = nt.mixf(chip, ro, .72); ct = nt.mixf(chip, ct, 0.0)
        met = nt.mul(chip, .6 * (1 - rust))
        height = nt.sub(height, nt.mul(chip, .6))
    return nt.done(nt.bsdf(base=c, metal=met, rough=ro, coat=ct, coat_r=.12, normal=nt.bump(height, .25, .006)))

@cached
def concrete(color='#5F625C', scale=1.0, rough=.85, wet=0.0, dark='#2E302D'):
    nt = NT('concrete'); p = nt.map(nt.coord('Object'), scale=(scale,) * 3)
    n1 = nt.noise(p, 1.2, 8, .62); n2 = nt.noise(p, 22, 6, .7); cr = nt.voro(nt.vm('ADD', p, nt.vm('SCALE', nt.noise(p, 2, 4, color=True), scale=.5)), 1.1, 'DISTANCE_TO_EDGE')
    crack = nt.smooth(cr, .012, .0)
    c = nt.mix(nt.smooth(n1, .3, .72), color, dark)
    c = nt.mix(nt.mul(nt.smooth(n2, .4, .8), .35), c, scalec(color, 1.4))
    c = nt.mix(nt.mul(crack, .7), c, '#0d0d0c')
    ro = rough
    if wet:
        w = nt.mul(nt.smooth(n1, .48, .60), wet); ro = nt.mixf(w, rough, .08); c = nt.mix(nt.mul(w, .5), c, scalec(dark, .5))
    h = nt.sub(nt.plus(nt.mul(n2, .5), nt.mul(n1, .5)), crack)
    return nt.done(nt.bsdf(base=c, rough=ro, normal=nt.bump(h, .35, .01)))

@cached
def brickmat(color='#6A4535', dark='#33231C', soot=.4):
    """for brick_wall(): reads per-brick `rnd`"""
    nt = NT('brick'); p = nt.coord('Object'); r = nt.attr('rnd')
    n = nt.noise(p, 14, 7, .7); big = nt.noise(p, .8, 4)
    c = nt.mix(nt.smooth(r, 0, 1), color, dark)
    c = nt.mix(nt.mul(nt.smooth(n, .35, .75), .5), c, scalec(color, 1.5))
    c = nt.mix(nt.mul(nt.smooth(big, .35, .7), soot), c, '#0f0e0d')
    return nt.done(nt.bsdf(base=c, rough=.88, normal=nt.bump(n, .5, .012)))

@cached
def paper(color='ivory', crumple=.25, rough=.75, trans=.15):
    nt = NT('paper'); p = nt.coord('Object'); b = col(color)
    n = nt.noise(p, 60, 4, .7); f = nt.voro(p, 5, 'DISTANCE_TO_EDGE')
    c = nt.mix(nt.mul(n, .18), b, scalec(b, .75))
    h = nt.plus(nt.mul(n, .25), nt.mul(nt.smooth(f, 0, .25), crumple))
    return nt.done(nt.bsdf(base=c, rough=rough, normal=nt.bump(h, .25, .01), sss=trans, sss_r=(1, .8, .6), sss_s=.02, sheen=.1))

@cached
def cotton(color='#D9DAD4', dark='#8E938E', sss=.5):
    """cotton wool / powder-cloud puffs (put it on puff() meshes)"""
    nt = NT('cotton'); p = nt.coord('Object')
    n = nt.noise(p, 7, 10, .75); f = nt.noise(p, 60, 6, .8)
    c = nt.mix(nt.smooth(n, .25, .75), dark, color)
    h = nt.plus(nt.mul(n, .7), nt.mul(f, .5))
    return nt.done(nt.bsdf(base=c, rough=1.0, sheen=.8, sheen_r=.4, sheen_t=color, spec=.05,
                           sss=sss, sss_r=(.9, .9, .9), sss_s=.12, normal=nt.bump(h, .9, .05)))

@cached
def felt(color, weave=True, sheen=.5):
    nt = NT('felt'); p = nt.coord('Object'); b = col(color)
    n = nt.noise(p, 120, 4, .7); big = nt.noise(p, 4, 3)
    c = nt.mix(nt.smooth(n, .3, .7, 0, .5), b, scalec(b, .6))
    c = nt.mix(nt.smooth(big, .4, .8, 0, .25), c, scalec(b, 1.25))
    return nt.done(nt.bsdf(base=c, rough=.95, sheen=sheen, sheen_r=.5, sheen_t=scalec(b, 1.5), spec=.1, normal=nt.bump(n, .5, .006)))

@cached
def plain(color, rough=.5, metal=0.0, coat=0.0, emit=0.0):
    nt = NT('plain')
    return nt.done(nt.bsdf(base=color, rough=rough, metal=metal, coat=coat, emit=color, emit_s=emit))

@cached
def glass(color='#ffffff', rough=.02, ior=1.45):
    nt = NT('glass')
    return nt.done(nt.bsdf(base=color, rough=rough, ior=ior, trans=1.0))

def glow(color, strength=5.0, name='glow', core=None):
    """emissive material with an ANIMATABLE strength. Returns (material, data_path_owner) -> use glow_anim()."""
    nt = NT(name)
    v = nt.value(strength, 'STR')
    return nt.done(nt.bsdf(base=scalec(color, .25), rough=.25, emit=color, emit_s=v, coat=.5))

def glow_anim(mat, f0, f1, fn):
    """bake emission strength of a glow() material: fn(frame)->strength"""
    fr = list(range(f0, f1 + 1))
    set_curve(mat.node_tree, 'nodes["STR"].outputs[0].default_value', 0, fr, [fn(f) for f in fr])

@cached
def shaft(color='#FFD9A0', strength=1.0, power=2.0):
    """soft fake light-shaft: put on a cone/frustum made by lightcone(); fades at the silhouette and along local -Z"""
    nt = NT('shaft')
    lw = nt.add('LayerWeight', {'Blend': .5}).outputs['Facing']
    edge = nt.m('POWER', nt.sub(1.0, lw), power)
    z = nt.sep(nt.coord('Generated'))[2]
    fall = nt.m('POWER', z, 1.6)
    n = nt.smooth(nt.noise(nt.map(nt.coord('Object'), scale=(1, 1, .25)), 2.2, 3), .25, .8, .55, 1.0)
    a = nt.m('MULTIPLY', nt.mul(edge, fall), n)
    m = nt.done(nt.mixs(nt.mul(a, .35), nt.transparent(), nt.emission(color, strength)))
    return m

# ------------------------------------------------------------------ mesh builders
def finish(bm, name='mesh', angle=35):
    """bmesh -> mesh, smooth shaded with sharp edges above `angle` degrees (None = flat)"""
    bm.normal_update()
    if angle is not None:
        lim = rad(angle)
        for f in bm.faces: f.smooth = True
        for e in bm.edges:
            if len(e.link_faces) == 2: e.smooth = e.calc_face_angle(0.0) < lim
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me

def mesh(verts, faces, name='mesh', angle=35, recalc=False, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(bm, name, angle)

def fillet(points, r=.02, n=5):
    """polyline [(x,y[,r])...] -> same polyline with rounded corners (end points kept)"""
    P = [Vector(p[:2]) for p in points]; R = [p[2] if len(p) > 2 else r for p in points]
    out = [tuple(P[0])]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; la, lc = (a - b).length, (c - b).length
        d = min(R[i], la * .48, lc * .48)
        if d < 1e-6 or la < 1e-9 or lc < 1e-9:
            out.append(tuple(b)); continue
        s, e = b + (a - b) * (d / la), b + (c - b) * (d / lc)
        for k in range(n + 1):
            t = k / n
            out.append(tuple(s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t))
    out.append(tuple(P[-1]))
    return out

def spline(points, n=12, closed=False):
    """Catmull-Rom through points (any dimension) -> list of Vectors"""
    P = [Vector(p) for p in points]; m = len(P); out = []
    segs = m if closed else m - 1
    for i in range(segs):
        p0 = P[(i - 1) % m] if closed or i > 0 else P[0] * 2 - P[1]
        p1, p2 = P[i], P[(i + 1) % m]
        p3 = P[(i + 2) % m] if closed or i + 2 < m else P[-1] * 2 - P[-2]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (3 * p1 - p0 - 3 * p2 + p3) * t3))
    if not closed: out.append(P[-1])
    return out

def lathe_me(profile, seg=64, name='lathe', angle=40, mat_z=None, cap=True):
    """Revolve [(r,z)...] (bottom to top) about Z. mat_z=[z1,z2..] -> material index steps at those heights."""
    prof = [(max(0.0, p[0]), p[1]) for p in profile]
    if cap:
        if prof[0][0] > 1e-5: prof = [(0, prof[0][1])] + prof
        if prof[-1][0] > 1e-5: prof = prof + [(0, prof[-1][1])]
    V, rings, F = [], [], []
    cs = [(math.cos(TAU * j / seg), math.sin(TAU * j / seg)) for j in range(seg)]
    for r, z in prof:
        if r < 1e-5:
            rings.append([len(V)]); V.append((0, 0, z))
        else:
            rings.append(list(range(len(V), len(V) + seg))); V += [(r * c, r * s, z) for c, s in cs]
    mids = []
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]; zm = (prof[i][1] + prof[i + 1][1]) / 2
        if len(a) == 1 and len(b) == 1: continue
        for j in range(seg):
            k = (j + 1) % seg
            if len(a) == 1: F.append((a[0], b[k], b[j]))
            elif len(b) == 1: F.append((a[j], a[k], b[0]))
            else: F.append((a[j], a[k], b[k], b[j]))
            mids.append(zm)
    me = mesh(V, F, name, angle)
    if mat_z:
        idx = [sum(1 for z in mat_z if zm > z) for zm in mids]
        if len(idx) == len(me.polygons): me.polygons.foreach_set('material_index', idx)
    return me

def lathe(profile, mat=None, seg=64, angle=40, mat_z=None, r=None, cap=True, **kw):
    """turned object. r -> round every profile corner with that radius first. cap=False leaves the ends open (tubes, bells)"""
    if r: profile = fillet(profile, r)
    return obj(lathe_me(profile, seg, kw.get('name', 'lathe'), angle, mat_z, cap), mat=mat, **kw)

def banded(profile, cuts, mats, seg=72, groove=.004, **kw):
    """Turned body in painted bands. cuts = heights where the colour changes (a tiny V groove is cut there);
    mats = len(cuts)+1 materials, bottom to top."""
    pts = spline([(p[0], p[1]) for p in profile], 14) if len(profile) > 2 else [Vector(p) for p in profile]
    prof = [(p[0], p[1]) for p in pts]
    for zc in cuts:
        for i in range(len(prof) - 1):
            (r0, z0), (r1, z1) = prof[i], prof[i + 1]
            if z0 < zc <= z1:
                t = (zc - z0) / (z1 - z0); rr = r0 + (r1 - r0) * t; g = groove
                prof[i + 1:i + 1] = [(rr, zc - g), (rr - g, zc), (rr, zc + g)]
                break
    prof = [p for i, p in enumerate(prof) if i == 0 or p != prof[i - 1]]
    return obj(lathe_me(prof, seg, kw.get('name', 'banded'), 50, mat_z=list(cuts)), mat=mats, **kw)

def box_me(size, r=.02, seg=3, name='box'):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    r = min(r, min(size) * .49)
    if r > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=seg, profile=.5, affect='EDGES')
    return finish(bm, name, 60 if seg > 1 else 30)

def box(size, mat=None, r=.02, seg=3, **kw):
    """rounded box centred on its origin"""
    return obj(box_me(size, r, seg), mat=mat, **kw)

def cyl_me(radius, h, r=.01, seg=48, hole=0.0):
    if hole:
        prof = fillet([(hole, 0), (radius, 0), (radius, h), (hole, h), (hole, 0)], r)
        return lathe_me(prof, seg, 'ring', 40, cap=False)
    return lathe_me(fillet([(0, 0), (radius, 0), (radius, h), (0, h)], r), seg, 'cyl', 40)

def cyl(radius, h, mat=None, r=.01, seg=48, hole=0.0, **kw):
    """bevelled cylinder standing on its origin (z 0..h). hole>0 -> ring/pipe. Use rot to lay it down."""
    return obj(cyl_me(radius, h, r, seg, hole), mat=mat, **kw)

def ball_me(radius=1.0, seg=48, rings=32):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=radius)
    return finish(bm, 'ball', 180)

def ball(radius, mat=None, seg=48, rings=32, **kw):
    return obj(ball_me(radius, seg, rings), mat=mat, **kw)

def capsule_me(r0, r1, length, seg=32, n=8):
    """tapered capsule hanging from its origin down -Z (r0 at the top, r1 at the bottom)"""
    prof = [(r1 * math.sin(a), -length - r1 * math.cos(a)) for a in np.linspace(0, math.pi / 2, n)]
    prof += [(r0 * math.cos(a), r0 * math.sin(a)) for a in np.linspace(0, math.pi / 2, n)]
    return lathe_me(prof, seg, 'capsule', 180)

def frames_along(P, closed=False, up=(0, 0, 1)):
    """parallel transport frames: list of (tangent, normal, binormal)"""
    n = len(P); T = []
    for i in range(n):
        if closed: d = P[(i + 1) % n] - P[(i - 1) % n]
        else: d = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        T.append(d.normalized() if d.length > 1e-9 else Vector((0, 0, 1)))
    u = Vector(up)
    if abs(T[0].dot(u)) > .95: u = Vector((1, 0, 0))
    N = (u - T[0] * u.dot(T[0])).normalized(); out = []
    for i in range(n):
        if i:
            ax = T[i - 1].cross(T[i])
            if ax.length > 1e-8:
                N = Quaternion(ax.normalized(), T[i - 1].angle(T[i])) @ N
        N = (N - T[i] * N.dot(T[i])).normalized()
        out.append((T[i], N, T[i].cross(N)))
    return out

def tube_me(path, radius=.02, seg=16, closed=False, flat=(1, 1), up=(0, 0, 1), grooves=0, gdepth=.0, twist=0.0, name='tube'):
    """sweep along `path` (list of 3D points). radius: number | list | fn(t 0..1). flat=(along normal, along binormal)."""
    P = [Vector(p) for p in path]; n = len(P); fr = frames_along(P, closed, up)
    def R(i):
        t = i / max(1, n - 1)
        return radius(t) if callable(radius) else (radius[i] if hasattr(radius, '__len__') else radius)
    V, F = [], []
    for i in range(n):
        T, N, B = fr[i]; r = R(i); tw = twist * i / max(1, n - 1)
        for j in range(seg):
            a = TAU * j / seg + tw
            rr = r * (1 - gdepth * (1 - abs(math.sin(grooves * (a - tw) / 2)) ** .6)) if grooves else r
            V.append(P[i] + N * (math.cos(a) * rr * flat[0]) + B * (math.sin(a) * rr * flat[1]))
    for i in range(n if closed else n - 1):
        k = (i + 1) % n
        for j in range(seg):
            l = (j + 1) % seg
            F.append((i * seg + j, i * seg + l, k * seg + l, k * seg + j))
    if not closed:
        for end, i in ((0, 0), (1, n - 1)):       # domed caps
            T, N, B = fr[i]; r = R(i); s = 1 if end else -1; prev = [i * seg + j for j in range(seg)]
            for q in (.5, .85):
                base = len(V); c = math.sqrt(1 - q * q)
                for j in range(seg):
                    v = V[prev[j]] if q == .5 else V[i * seg + j]
                    off = V[i * seg + j] - P[i]
                    V.append(P[i] + off * c + T * (s * r * min(flat) * q))
                ring = list(range(base, base + seg))
                for j in range(seg):
                    l = (j + 1) % seg
                    F.append((prev[j], prev[l], ring[l], ring[j]) if end else (prev[l], prev[j], ring[j], ring[l]))
                prev = ring
            V.append(P[i] + T * (s * r * min(flat))); tip = len(V) - 1
            for j in range(seg):
                l = (j + 1) % seg
                F.append((prev[j], prev[l], tip) if end else (prev[l], prev[j], tip))
    return mesh(V, F, name, 60)

def tube(path, mat=None, radius=.02, seg=16, closed=False, flat=(1, 1), up=(0, 0, 1), grooves=0, gdepth=0, twist=0, smooth=0, **kw):
    """smooth=n -> run the path through a Catmull-Rom spline with n steps per span first"""
    if smooth: path = spline(path, smooth, closed)
    return obj(tube_me(path, radius, seg, closed, flat, up, grooves, gdepth, twist), mat=mat, **kw)

def torus(R, r, mat=None, seg=64, rseg=16, **kw):
    path = [(R * math.cos(TAU * i / seg), R * math.sin(TAU * i / seg), 0) for i in range(seg)]
    return obj(tube_me(path, r, rseg, True), mat=mat, **kw)

def _upright(me):
    me.transform(Matrix.Rotation(math.pi / 2, 4, 'X')); return me

def _curve_mesh(cu, angle=30):
    ob = bpy.data.objects.new('tmp', cu); bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    me.materials.clear()
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return finish(bm, 'curve', angle)

def plate_me(outlines, depth=.05, bevel=.006, bres=2, upright=True, angle=30):
    """Extrude 2D outlines [(x,y)..] (first = outside, the rest = holes or extra islands). Upright -> lies in XZ, front faces -Y."""
    if outlines and not hasattr(outlines[0][0], '__len__'): outlines = [outlines]
    cu = bpy.data.curves.new('plate', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = max(0, depth / 2 - bevel); cu.bevel_depth = bevel; cu.bevel_resolution = bres
    cu.offset = -bevel
    for o in outlines:
        s = cu.splines.new('POLY'); s.points.add(len(o) - 1); s.use_cyclic_u = True
        s.points.foreach_set('co', [v for p in o for v in (p[0], p[1], 0, 1)])
    me = _curve_mesh(cu, angle)
    return _upright(me) if upright else me

def plate(outlines, mat=None, depth=.05, bevel=.006, bres=2, upright=True, **kw):
    return obj(plate_me(outlines, depth, bevel, bres, upright), mat=mat, **kw)

def rrect(w, h, r=.05, n=6, cx=0, cy=0):
    """rounded-rectangle outline (counter-clockwise)"""
    out = []
    for (sx, sy, a0) in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for k in range(n + 1):
            a = rad(a0 + 90 * k / n)
            out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return out

def circle2(r, n=48, cx=0, cy=0, sx=1, sy=1, start=0):
    return [(cx + sx * r * math.cos(TAU * i / n + start), cy + sy * r * math.sin(TAU * i / n + start)) for i in range(n)]

def gear_me(teeth=16, r=1.0, tooth=.14, depth=.16, hole=.16, spokes=5, rim=.22, bevel=.015, upright=True):
    """spur gear; outer radius r"""
    root = r - tooth; P = []
    for i in range(teeth):
        a = TAU * i / teeth; w = TAU / teeth
        for f, rr in ((-.30, root), (-.22, root + tooth * .15), (-.13, r - tooth * .08), (-.10, r), (.10, r), (.13, r - tooth * .08), (.22, root + tooth * .15), (.30, root)):
            P.append((rr * math.cos(a + f * w), rr * math.sin(a + f * w)))
    outs = [P, circle2(hole, 32)]
    if spokes:
        ri, ro = hole + r * .17, root - r * rim * .55
        for k in range(spokes):
            a0 = TAU * k / spokes + .16 / max(ri, .05) * r * .5; a1 = TAU * (k + 1) / spokes - .16 / max(ri, .05) * r * .5
            b0 = TAU * k / spokes + .07; b1 = TAU * (k + 1) / spokes - .07
            if a1 - a0 < .1: a0 = TAU * (k + .40) / spokes; a1 = TAU * (k + .60) / spokes
            hole_p = [(ro * math.cos(b0 + (b1 - b0) * t), ro * math.sin(b0 + (b1 - b0) * t)) for t in np.linspace(0, 1, 14)]
            hole_p += [(ri * math.cos(a1 + (a0 - a1) * t), ri * math.sin(a1 + (a0 - a1) * t)) for t in np.linspace(0, 1, 8)]
            outs.append(fillet(hole_p + [hole_p[0]], .03 * r, 3)[:-1])
    return plate_me(outs, depth, bevel, 2, upright)

def gear(mat=None, teeth=16, r=1.0, tooth=.14, depth=.16, hole=.16, spokes=5, rim=.22, bevel=.015, upright=True, **kw):
    return obj(gear_me(teeth, r, tooth, depth, hole, spokes, rim, bevel, upright), mat=mat, **kw)

def font(name):
    """The bundled open-licence font for that name (built-different/fonts) wins on every machine, so a sign looks
    identical whether it is rendered on Windows or Linux. Anything else is looked up in the system font folders."""
    if os.path.isabs(name) and os.path.exists(name):
        return bpy.data.fonts.load(name, check_existing=True)
    for n in (FONT_ALIASES.get(name.lower()), name):
        if not n: continue
        for d in FONT_DIRS:
            p = os.path.join(d, n)
            if os.path.exists(p): return bpy.data.fonts.load(p, check_existing=True)
    raise FileNotFoundError('font %s (looked in %s)' % (name, FONT_DIRS))

def _text_raw(s, fnt, size, depth, bevel, bres, spacing, res):
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = s; cu.font = font(fnt); cu.size = size
    cu.align_x = 'LEFT'; cu.extrude = max(0, depth / 2 - bevel); cu.bevel_depth = bevel; cu.bevel_resolution = bres
    cu.offset = -bevel * .6; cu.space_character = spacing; cu.resolution_u = res
    return _curve_mesh(cu, 30)

def _bounds(me):
    a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
    return a.min(0), a.max(0)

def text_me(s, fnt='impact.ttf', size=1.0, depth=.1, bevel=.012, bres=2, spacing=1.0, res=6, upright=True, width=None):
    """3D text centred on the origin (front faces -Y when upright). width -> scale to that width."""
    me = _text_raw(s, fnt, size, depth, bevel, bres, spacing, res)
    lo, hi = _bounds(me)
    k = width / (hi[0] - lo[0]) if width else 1.0
    me.transform(Matrix.Diagonal((k, k, 1, 1)) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, 0)))
    return _upright(me) if upright else me

def text(s, mat=None, fnt='impact.ttf', size=1.0, depth=.1, bevel=.012, bres=2, spacing=1.0, res=6, upright=True, width=None, **kw):
    return obj(text_me(s, fnt, size, depth, bevel, bres, spacing, res, upright, width), mat=mat, name=kw.pop('name', 'txt_' + s[:12]), **kw)

def letters(s, mat=None, fnt='impact.ttf', size=1.0, depth=.1, bevel=.012, bres=2, spacing=1.0, res=6, parent=None, loc=(0, 0, 0), width=None):
    """Separate object per letter, laid out exactly like text(). Each letter's origin is its own centre.
    Returns (parent_empty, [objects])"""
    grp = empty('letters_' + s[:10], parent, loc)
    pre, items = '', []
    for ch in s:
        pre += ch
        if ch == ' ': continue
        hi_full = _bounds(_text_raw(pre, fnt, size, depth, bevel, 1, spacing, 2))[1][0]
        me = _text_raw(ch, fnt, size, depth, bevel, bres, spacing, res)
        lo, hi = _bounds(me)
        items.append((me, hi_full - hi[0], lo, hi))
    x0 = min(o + lo[0] for _, o, lo, _ in items); x1 = max(o + hi[0] for _, o, _, hi in items)
    y0 = min(lo[1] for _, _, lo, _ in items); y1 = max(hi[1] for _, _, _, hi in items)
    k = width / (x1 - x0) if width else 1.0
    obs = []
    for me, o, lo, hi in items:
        cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
        me.transform(Matrix.Diagonal((k, k, 1, 1)) @ Matrix.Translation((-cx, -cy, 0))); _upright(me)
        obs.append(obj(me, 'letter', mat, grp, ((o + cx - (x0 + x1) / 2) * k, 0, (cy - (y0 + y1) / 2) * k)))
    return grp, obs

def tile(me, mats4, name='tiled', rnd=None, mat=None, **kw):
    """Merge many transformed copies of one mesh into ONE object (fast, thousands are fine).
    mats4: list of 4x4 Matrix.  Adds a per-copy point attribute `rnd` (0..1) that wood()/brickmat() read."""
    nv, nl, npo = len(me.vertices), len(me.loops), len(me.polygons); k = len(mats4)
    co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    li = np.empty(nl, int); me.loops.foreach_get('vertex_index', li)
    ls = np.empty(npo, int); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(npo, int); me.polygons.foreach_get('loop_total', lt)
    sm = np.empty(npo, bool); me.polygons.foreach_get('use_smooth', sm)
    mi = np.empty(npo, int); me.polygons.foreach_get('material_index', mi)
    M = np.array([[list(r) for r in m] for m in mats4])
    allco = np.einsum('kij,vj->kvi', M[:, :3, :3], co) + M[:, None, :3, 3]
    out = bpy.data.meshes.new(name)
    out.vertices.add(nv * k); out.vertices.foreach_set('co', allco.reshape(-1))
    out.loops.add(nl * k); out.loops.foreach_set('vertex_index', (li[None] + np.arange(k)[:, None] * nv).reshape(-1))
    out.polygons.add(npo * k)
    out.polygons.foreach_set('loop_start', (ls[None] + np.arange(k)[:, None] * nl).reshape(-1))
    try: out.polygons.foreach_set('loop_total', np.tile(lt, k))
    except Exception: pass
    out.update(calc_edges=True); out.validate()
    out.polygons.foreach_set('use_smooth', np.tile(sm, k)); out.polygons.foreach_set('material_index', np.tile(mi, k))
    r = np.array(rnd if rnd is not None else np.random.RandomState(7).rand(k), float)
    at = out.attributes.new('rnd', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.repeat(r, nv))
    lim = 35
    bm = bmesh.new(); bm.from_mesh(out)
    for e in bm.edges:
        if len(e.link_faces) == 2: e.smooth = e.calc_face_angle(0.0) < rad(lim)
    bm.to_mesh(out); bm.free()
    if mat is None and len(me.materials): mat = list(me.materials)
    return obj(out, name, mat, **kw)

def TRS(loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
    s = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return Matrix.LocRotScale(Vector(loc), Euler([rad(a) for a in rot]), Vector(s))

def brick_wall(w, h, mat=None, bw=.36, bh=.13, depth=.14, gap=.016, seed=1, mortar=None, **kw):
    """real bricks in running bond, in the XZ plane, centred on x, rising from z=0, front at y=-depth/2"""
    rng = random.Random(seed); M, R = [], []
    rows = int(h / (bh + gap)); cols = int(w / (bw + gap)) + 2
    for r in range(rows):
        off = (bw + gap) / 2 if r % 2 else 0
        for c_ in range(cols):
            x = -w / 2 + c_ * (bw + gap) - off + bw / 2
            if x - bw / 2 < -w / 2 - .01 or x + bw / 2 > w / 2 + .2: continue
            M.append(TRS((x, rng.uniform(-.012, .012), bh / 2 + r * (bh + gap)), (rng.uniform(-.6, .6), rng.uniform(-.5, .5), rng.uniform(-.8, .8))))
            R.append(rng.random())
    grp = empty('brickwall', kw.get('parent'), kw.get('loc', (0, 0, 0)), kw.get('rot', (0, 0, 0)))
    tile(box_me((bw, depth, bh), .012, 2), M, 'bricks', R, mat or brickmat(), parent=grp)
    box((w, depth * .75, h), mortar or concrete('#3b3b37', 3.0), 0, parent=grp, loc=(0, .015, h / 2))
    return grp

def planks(w, d, mat=None, pw=.22, th=.05, gap=.008, seed=2, lengths=(1.2, 2.6), **kw):
    """plank floor in the XY plane, top surface at z=0, boards run along X, centred"""
    rng = random.Random(seed); grp = empty('planks', kw.get('parent'), kw.get('loc', (0, 0, 0)), kw.get('rot', (0, 0, 0)))
    M, R = [], []
    for r in range(int(d / (pw + gap))):
        y = -d / 2 + pw / 2 + r * (pw + gap); x = -w / 2 - rng.uniform(0, lengths[0])
        while x < w / 2:
            L = rng.uniform(*lengths)
            M.append(TRS((x + L / 2, y, -th / 2 + rng.uniform(-.006, .004)), (rng.uniform(-.5, .5), rng.uniform(-.15, .15), 0), (L - gap, 1, 1)))
            R.append(rng.random()); x += L
    tile(box_me((1, pw, th), .004, 1), M, 'boards', R, mat or wood(axis='X'), parent=grp)
    return grp

def rivets(points, r=.018, mat=None, normal=(0, -1, 0), name='rivets', **kw):
    """domed rivets at 3D points, facing `normal`"""
    prof = [(r, 0)] + [(r * math.cos(a), r * .62 * math.sin(a)) for a in np.linspace(.15, math.pi / 2, 5)]
    me = lathe_me(prof, 12, 'rivet', 180)
    q = Vector((0, 0, 1)).rotation_difference(Vector(normal)).to_matrix().to_4x4()
    return tile(me, [Matrix.Translation(Vector(p)) @ q for p in points], name, None, mat or metal('iron'), **kw)

def line_pts(a, b, n):
    a, b = Vector(a), Vector(b); return [a.lerp(b, i / (n - 1)) for i in range(n)]

def puff_me(seed=0, n=14, spread=.55, r=(.25, .55), flat=1.0, voxel=.055, rough=.10):
    """cotton-wool clump about 1 unit in radius: merged blobs plus displacement"""
    rng = random.Random(seed); bm = bmesh.new()
    for i in range(n):
        v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1) * flat)); v = v.normalized() * spread * rng.random() ** .5
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rng.uniform(*r), matrix=Matrix.Translation(v))
    me = bpy.data.meshes.new('puff'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('puff', me); bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new('r', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = voxel
    sm = ob.modifiers.new('s', 'SMOOTH'); sm.iterations = 3; sm.factor = .6
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    from mathutils import noise as mn
    off = Vector((seed * 3.7, seed * 1.9, 0))
    for v in out.vertices:
        d = mn.fractal(v.co * 3.2 + off, 1.0, 2.0, 4) * rough + mn.fractal(v.co * 9 + off, 1.0, 2.0, 2) * rough * .3
        v.co += v.normal * d
    out.polygons.foreach_set('use_smooth', [True] * len(out.polygons)); out.update()
    return out

def lightcone(top_r, bot_r, length, mat=None, **kw):
    """open frustum for fake light shafts: apex ring at z=0, opening down to z=-length"""
    prof = [(bot_r + (top_r - bot_r) * t, -length * (1 - t)) for t in np.linspace(0, 1, 12)]
    ob = obj(lathe_me(prof, 64, 'cone', 180, cap=False), mat=mat or shaft(), name='lightcone', **kw)
    ob.visible_shadow = False; ob.visible_diffuse = False; ob.visible_glossy = False
    return ob

# ------------------------------------------------------------------ animation
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def seg(f, a, b): return clamp((f - a) / (b - a)) if b != a else (1.0 if f >= a else 0.0)
def lerp(a, b, t):
    if hasattr(a, '__len__'): return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t
def smoothstep(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease_in(t, p=2.0): return clamp(t) ** p
def ease_out(t, p=2.0): return 1 - (1 - clamp(t)) ** p
def ease_io(t, p=2.0):
    t = clamp(t); return .5 * (2 * t) ** p if t < .5 else 1 - .5 * (2 - 2 * t) ** p
def back_out(t, s=1.9): t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1
def back_in(t, s=1.9): t = clamp(t); return t * t * ((s + 1) * t - s)
def elastic_out(t, per=.35, decay=8):
    t = clamp(t)
    return 0.0 if t == 0 else 1.0 if t == 1 else 1 - math.exp(-decay * t) * math.cos(TAU * t / per)
def bounce_out(t):
    t = clamp(t); n, d = 7.5625, 2.75
    if t < 1 / d: return n * t * t
    if t < 2 / d: t -= 1.5 / d; return n * t * t + .75
    if t < 2.5 / d: t -= 2.25 / d; return n * t * t + .9375
    t -= 2.625 / d; return n * t * t + .984375
def hold(t): return 0.0 if t < 1 else 1.0
EASES = {'lin': clamp, 'io': ease_io, 'io3': lambda t: ease_io(t, 3), 'in': ease_in, 'in3': lambda t: ease_in(t, 3), 'out': ease_out,
         'out3': lambda t: ease_out(t, 3), 'back': back_out, 'backin': back_in, 'elastic': elastic_out, 'bounce': bounce_out, 'hold': hold,
         'smooth': smoothstep}

class Track:
    """Track((frame, value, ease_into_this_key), ...)  ->  callable(f). Values: float or tuple (or anything with 'hold')."""
    def __init__(self, *keys):
        self.k = sorted([(k[0], k[1], k[2] if len(k) > 2 else 'io') for k in keys], key=lambda q: q[0])
    def add(self, f, v, ease='io'):
        self.k = [q for q in self.k if q[0] != f] + [(f, v, ease)]
        self.k.sort(key=lambda q: q[0])
    def __call__(self, f):
        K = self.k
        if f <= K[0][0]: return K[0][1]
        for i in range(1, len(K)):
            if f <= K[i][0]:
                (f0, a, _), (f1, b, e) = K[i - 1], K[i]
                if isinstance(b, str) or isinstance(a, str): return b if f >= f1 else a
                fn = e if callable(e) else EASES[e]
                return lerp(a, b, fn((f - f0) / (f1 - f0)))
        return K[-1][1]

def spring(f, f0, amp=1.0, freq=3.0, damp=5.0):
    """damped ringing that starts at f0 (frames); freq in Hz"""
    if f < f0: return 0.0
    t = (f - f0) / FPS
    return amp * math.exp(-damp * t) * math.sin(TAU * freq * t)

def shake(f, hits, freq=11.0, decay=7.0, seed=0.0):
    """camera/impact shake vector. hits=[(frame, amplitude)...]"""
    out = Vector((0, 0, 0))
    for i, (h, a) in enumerate(hits):
        if f >= h:
            t = (f - h) / FPS; e = a * math.exp(-decay * t); s = seed + i * 1.7
            out += Vector((math.sin(TAU * freq * t + s), .5 * math.sin(TAU * freq * .83 * t + s * 2.1), math.cos(TAU * freq * 1.13 * t + s))) * e
    return out

def wander(f, amp=.01, speed=.25, seed=0.0):
    """slow organic hand-held drift"""
    from mathutils import noise as mn
    t = f / FPS * speed
    return Vector((mn.noise((t, seed, 0)), mn.noise((t, seed, 9.1)), mn.noise((t, seed, 17.3)))) * amp

def _bag(idb):
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None:
        act = bpy.data.actions.new(idb.name + '_act')
        sl = act.slots.new(id_type=idb.id_type, name=idb.name)
        ad.action = act; ad.action_slot = sl
    return anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot)

def set_curve(idb, path, index, frames, values, const=False):
    """write one f-curve in bulk (linear keys)"""
    bag = _bag(idb); fc = bag.fcurves.find(path, index=index)
    if fc is not None: bag.fcurves.remove(fc)
    fc = bag.fcurves.new(path, index=index); n = len(frames)
    fc.keyframe_points.add(n)
    co = np.empty(2 * n); co[0::2] = frames; co[1::2] = [float(v) for v in values]
    fc.keyframe_points.foreach_set('co', co)
    fc.keyframe_points.foreach_set('interpolation', [0 if const else 1] * n)
    fc.update()
    return fc

def bake(ob, f0, f1, loc=None, rot=None, scale=None, quat=None, hide=None, step=1):
    """Bake functions of frame onto an object. loc/scale -> 3-tuples, rot -> degrees, quat -> Quaternion, hide -> bool (render visibility)."""
    fr = list(np.arange(f0 - 1, f1 + 2, step))
    if loc:
        v = [tuple(loc(f)) for f in fr]
        for i in range(3): set_curve(ob, 'location', i, fr, [q[i] for q in v])
    if rot:
        v = [tuple(rot(f)) for f in fr]
        for i in range(3): set_curve(ob, 'rotation_euler', i, fr, [rad(q[i]) for q in v])
    if quat:
        ob.rotation_mode = 'QUATERNION'; v = []; prev = None
        for f in fr:
            q = quat(f).normalized()
            if prev is not None and prev.dot(q) < 0: q = -q
            v.append(tuple(q)); prev = q
        for i in range(4): set_curve(ob, 'rotation_quaternion', i, fr, [q[i] for q in v])
    if scale:
        v = []
        for f in fr:
            s = scale(f); v.append((s,) * 3 if isinstance(s, (int, float)) else tuple(s))
        for i in range(3): set_curve(ob, 'scale', i, fr, [q[i] for q in v])
    if hide:
        fi = list(range(int(f0) - 1, int(f1) + 2)); v = [1.0 if hide(f) else 0.0 for f in fi]
        set_curve(ob, 'hide_render', 0, fi, v, True); set_curve(ob, 'hide_viewport', 0, fi, v, True)
    return ob

def spin(ob, f0, f1, axis='Y', rpm=20, phase=0.0, fn=None):
    """constant (or fn(f)->degrees) rotation about a local axis, keeping the other two angles"""
    base = [math.degrees(a) for a in ob.rotation_euler]; i = 'XYZ'.index(axis)
    def r(f):
        a = list(base); a[i] = phase + (fn(f) if fn else rpm * 6.0 * f / FPS); return a
    return bake(ob, f0, f1, rot=r)

def arc(a, b, h):
    """ballistic hop from a to b with apex height h above the straight line: returns fn(t 0..1)"""
    a, b = Vector(a), Vector(b)
    return lambda t: a.lerp(b, t) + Vector((0, 0, 4 * h * t * (1 - t)))

# ------------------------------------------------------------------ camera / light / world
MINI = 0.11      # miniature factor: f=2.8 behaves like a macro lens on a real 10 cm toy

def camera(loc=(0, -5, 1), look=(0, 0, .6), lens=50, f=2.8, focus=None, roll=0.0, blades=7):
    cd = bpy.data.cameras.new('cam'); ob = link(bpy.data.objects.new('cam', cd), bpy.context.scene.collection)
    cd.lens = lens; cd.sensor_width = 36; cd.clip_start = .01; cd.clip_end = 500
    cd.dof.use_dof = f is not None
    if f is not None:
        cd.dof.aperture_fstop = f * MINI; cd.dof.aperture_blades = blades; cd.dof.aperture_rotation = .3
    bpy.context.scene.camera = ob
    _aim(ob, Vector(loc), Vector(look), roll)
    cd.dof.focus_distance = _fdist(ob, focus if focus is not None else look)
    return ob

def _aim_quat(loc, look, roll=0.0):
    d = (Vector(look) - Vector(loc))
    q = d.to_track_quat('-Z', 'Y')
    return q @ Quaternion((0, 0, 1), rad(roll))

def _aim(ob, loc, look, roll=0.0):
    ob.location = loc; ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = _aim_quat(loc, look, roll)

def _fdist(ob, p):
    fwd = ob.rotation_quaternion @ Vector((0, 0, -1))
    return max(.02, (Vector(p) - ob.location).dot(fwd))

def bake_camera(cam, f0, f1, loc, look, focus=None, lens=None, roll=None, fstop=None):
    """every argument is a function of frame (or a constant). focus = point to keep sharp (default: look)."""
    fn = lambda v: v if callable(v) else (lambda f, v=v: v)
    L, K = fn(loc), fn(look); FO = fn(focus) if focus is not None else K; RO = fn(roll if roll is not None else 0.0)
    fr = list(range(f0 - 1, f1 + 2)); P, Q, D = [], [], []; prev = None
    for f in fr:
        p, k = Vector(L(f)), Vector(K(f)); q = _aim_quat(p, k, RO(f))
        if prev is not None and prev.dot(q) < 0: q = -q
        prev = q; P.append(p); Q.append(q)
        D.append(max(.02, (Vector(FO(f)) - p).dot(q @ Vector((0, 0, -1)))))
    cam.rotation_mode = 'QUATERNION'
    for i in range(3): set_curve(cam, 'location', i, fr, [p[i] for p in P])
    for i in range(4): set_curve(cam, 'rotation_quaternion', i, fr, [q[i] for q in Q])
    set_curve(cam.data, 'dof.focus_distance', 0, fr, D)
    if lens is not None: set_curve(cam.data, 'lens', 0, fr, [fn(lens)(f) for f in fr])
    if fstop is not None: set_curve(cam.data, 'dof.aperture_fstop', 0, fr, [fn(fstop)(f) * MINI for f in fr])
    return cam

def _light(kind, name, loc, look, power, color):
    ld = bpy.data.lights.new(name, kind); ob = link(bpy.data.objects.new(name, ld), bpy.context.scene.collection)
    ld.energy = power; ld.color = kelvin(color) if isinstance(color, (int, float)) else col(color)[:3]
    _aim(ob, Vector(loc), Vector(look) if look is not None else Vector(loc) - Vector((0, 0, 1)))
    return ob

def area(loc, look, size=1.0, power=50, color=5600, size_y=None, spread=180, name='area', visible=False):
    """softbox. color = kelvin number or colour. Shows up as a crisp reflection on lacquer (good)."""
    ob = _light('AREA', name, loc, look, power, color); ld = ob.data
    ld.shape = 'RECTANGLE' if size_y else 'SQUARE'; ld.size = size; ld.spread = rad(spread)
    if size_y: ld.size_y = size_y
    ob.visible_camera = visible
    return ob

def spot(loc, look, power=200, color=3200, angle=40, blend=.4, radius=.05, name='spot'):
    ob = _light('SPOT', name, loc, look, power, color)
    ob.data.spot_size = rad(angle); ob.data.spot_blend = blend; ob.data.shadow_soft_size = radius
    return ob

def point(loc, power=20, color=2700, radius=.04, name='point'):
    ob = _light('POINT', name, loc, None, power, color); ob.data.shadow_soft_size = radius
    return ob

def sun(direction=(-.5, .6, -.6), power=3.0, color=3800, angle=1.5, name='sun'):
    """direction = the way the light travels"""
    ob = _light('SUN', name, (0, 0, 10), Vector((0, 0, 10)) + Vector(direction), power, color)
    ob.data.angle = rad(angle)
    return ob

def light_anim(ob, f0, f1, fn):
    """bake a light's energy"""
    fr = list(range(f0 - 1, f1 + 2)); set_curve(ob.data, 'energy', 0, fr, [fn(f) for f in fr])

def world(top='#1d2422', horizon='#39443f', bottom='#0c0e0d', strength=1.0, sharp=1.0, cam=None, mist=None):
    """vertical gradient environment. cam=colour -> the camera sees this flat colour instead.
    mist=(start, depth) sets the mist pass used for depth haze in the grade."""
    w = bpy.data.worlds.new('world'); bpy.context.scene.world = w
    if w.node_tree is None: w.use_nodes = True
    t = w.node_tree; t.nodes.clear()
    nt = NT.__new__(NT); nt.t = t; nt.mat = None
    z = nt.sep(nt.coord('Generated'))[2]
    c = nt.ramp(nt.smooth(z, -.6 * sharp, .6 * sharp), [(0, bottom), (.5, horizon), (1, top)])
    bg = nt.add('Background', {'Color': c, 'Strength': strength}).outputs[0]
    if cam is not None:
        bg2 = nt.add('Background', {'Color': cam, 'Strength': 1.0}).outputs[0]
        bg = nt.mixs(nt.add('LightPath').outputs['Is Camera Ray'], bg, bg2)
    o = nt.add('OutputWorld'); t.links.new(bg, o.inputs['Surface'])
    ms = w.mist_settings
    if mist: ms.start, ms.depth = mist
    else: ms.start, ms.depth = 5, 40
    ms.falloff = 'LINEAR'
    return w

# ------------------------------------------------------------------ render
QUALITY = {
    'anim':    dict(pct=25, spp=14, noise=.12),     # whole-film animatic on CPU
    'draft':   dict(pct=34, spp=20, noise=.12),
    'preview': dict(pct=50, spp=64, noise=.05),
    'hd':      dict(pct=100, spp=96, noise=.03),     # full 1080p, fewer samples (free Colab GPU)
    'still':   dict(pct=100, spp=192, noise=.015),
    'final':   dict(pct=100, spp=224, noise=.018),
}

def exr_path(out, sid, f):
    """EXR next to the PNGs, or in $BD_EXR_DIR/<shot>/ (a scratch disk; each EXR is deleted once graded)"""
    d = os.environ.get('BD_EXR_DIR')
    if not d: return os.path.join(out, '%04d.exr' % f)
    d = os.path.join(d, sid); os.makedirs(d, exist_ok=True)
    return os.path.join(d, '%04d.exr' % f)

def setup_render(q='preview', f0=0, f1=0, mblur=True, spp=None, bounces=8, pct=None):
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; Q = QUALITY[q]
    p = bpy.context.preferences.addons['cycles'].preferences
    gpu = False
    want = os.environ.get('BD_DEVICE', '').upper()               # BD_DEVICE=CPU forces CPU, =CUDA skips OptiX
    for kind in ([] if want == 'CPU' else ['CUDA'] if want == 'CUDA' else ['OPTIX', 'CUDA']):
        try:
            p.compute_device_type = kind
            try: p.refresh_devices()
            except Exception: p.get_devices()
            for d in p.devices: d.use = (d.type == kind)
            names = [d.name for d in p.devices if d.type == kind]
            if names: gpu = True; print('render device: %s %s' % (kind, ', '.join(names)), flush=True); break
        except Exception: pass
    if not gpu: print('render device: CPU', flush=True)
    cy.device = 'GPU' if gpu else 'CPU'
    if not gpu: r.threads_mode = 'AUTO'
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, pct or Q['pct']
    r.fps = FPS; sc.frame_start, sc.frame_end = f0, f1
    cy.samples = spp or Q['spp']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = Q['noise']; cy.adaptive_min_samples = 16
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    cy.denoising_prefilter = 'ACCURATE'; cy.denoising_use_gpu = True
    try: cy.denoising_quality = 'HIGH'
    except Exception: pass
    cy.max_bounces = bounces; cy.diffuse_bounces = 3; cy.glossy_bounces = 4; cy.transmission_bounces = 8; cy.transparent_max_bounces = 24
    cy.sample_clamp_indirect = 6.0; cy.sample_clamp_direct = 0.0; cy.blur_glossy = .6
    cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.use_light_tree = True; cy.seed = 0; cy.use_animated_seed = True
    r.use_persistent_data = True
    r.use_motion_blur = mblur; r.motion_blur_shutter = .5
    try: cy.motion_blur_position = 'START'
    except Exception: pass
    r.film_transparent = False
    vl = sc.view_layers[0]; vl.use_pass_mist = True
    im = r.image_settings
    try: im.media_type = 'MULTI_LAYER_IMAGE'
    except Exception: pass
    im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'
    r.use_compositing = False; r.use_sequencer = False
    return sc

def subframes(ob, steps=3):
    """smoother curved motion blur for fast spinners"""
    ob.cycles.use_motion_blur = True; ob.cycles.motion_steps = steps
