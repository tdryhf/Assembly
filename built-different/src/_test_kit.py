import sys, time
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from kit import *
out = sys.argv[sys.argv.index('--') + 1]
sc = reset()
floor = box((12, 12, .1), concrete('#8a8378'), 0, loc=(0, 0, -.05))
x = -2.4
items = [
    lambda p: ball(.35, lacquer('vermilion'), loc=p),
    lambda p: ball(.35, lacquer('marigold'), loc=p),
    lambda p: ball(.35, skin('teak'), loc=p),
    lambda p: banded([(0, 0), (.2, 0), (.26, .04), (.24, .3), (.12, .6), (0, .62)], [.1, .18, .4], [lacquer('peacock'), lacquer('ivory'), lacquer('rani'), lacquer('parrot')], loc=(p[0], p[1], 0)),
    lambda p: box((.5, .5, .6), enamel('bottle', edges=True), loc=p),
    lambda p: gear(metal('iron', tarnish=.6), 14, .42, loc=p),
    lambda p: ball(.35, metal('brass', tarnish=.2), loc=p),
]
for i, fn in enumerate(items): fn((-2.7 + i * .9, 0, .4))
text('CLASS 81', lacquer('vermilion'), 'COOPBL.TTF', 1, .18, .03, width=2.6, loc=(-1.2, 1.2, 1.25))
g, L = letters('DOCTOR', enamel('ivory'), 'STENCIL.TTF', 1, .14, .015, width=2.0, loc=(1.7, 1.2, 1.25))
obj(puff_me(1), 'puff', cotton(), loc=(2.6, 1.5, .5), scale=.5)
planks(2.2, 1.2, wood(axis='X', dust=.3), loc=(-1.5, -1.3, .05))
brick_wall(3, 1, loc=(1.5, 2.2, 0))
tube([(1, -1.2, .1), (1.4, -1.5, .4), (2, -1.1, .2), (2.4, -1.4, .1)], metal('copper'), .05, smooth=10)
area((-3, -4, 5), (0, 0, .3), 2.5, 260, 4800)
area((4, -1, 3), (0, 0, .4), 1.5, 120, 7500)
area((0, 5, 4), (0, 0, .8), 3, 160, 3400)
world('#5a6a70', '#9aa3a0', '#3a3632', .35)
camera((0, -6.2, 2.3), (0, 0, .55), 48, 4)
setup_render('preview', spp=48)
sc.render.filepath = out
t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', round(time.time() - t, 1), 's')
