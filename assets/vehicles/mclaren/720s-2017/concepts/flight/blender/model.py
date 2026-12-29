"""Build the Claren 720S aircraft in metres. Nose +X, left +Y, up +Z. Traced on blueprint.webp."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import SIDES, TAG, Slab, canopy, curve, dome, ease, foil, glow_ring, lamp, palette, pipe, round_edge, run, smax, table

# Left half of the plan, from the nose to the tail.
OUTLINE = np.concatenate([curve(((3.10, 0), (3.07, .12), (2.98, .23), (2.80, .355), (2.50, .50), (2.20, .625), (1.95, .735), (1.75, .85),
                                 (1.60, .98), (1.45, 1.17), (1.25, 1.47), (1.05, 1.85), (.90, 2.20), (.77, 2.55), (.65, 2.92), (.612, 3.10),
                                 (.64, 3.24), (.74, 3.37), (.93, 3.50)), .035),
                          curve(((.91, 3.535), (.60, 3.545), (.32, 3.535), (.10, 3.485), (-.03, 3.38), (-.12, 3.22), (-.25, 2.90), (-.38, 2.50),
                                 (-.50, 2.20), (-.65, 1.85), (-.85, 1.50), (-1.10, 1.15), (-1.35, .90), (-1.57, .79)), .035),
                          curve(((-1.62, .68), (-1.70, .52), (-1.76, .35), (-1.78, 0)), .035)])
HOLE = curve(((1.02, 1.0), (.97, .885), (.80, .80), (.50, .757), (.10, .77), (-.18, .855), (-.295, 1.0), (-.27, 1.20), (-.13, 1.40),
              (.08, 1.53), (.30, 1.565), (.55, 1.50), (.80, 1.34), (.95, 1.17)), .035, True)
FUNNEL = curve(((1.355, .92), (1.31, .82), (1.13, .762), (.80, .728), (.30, .712), (-.20, .74), (-.50, .81), (-.615, .95), (-.56, 1.16),
                (-.39, 1.42), (-.12, 1.68), (.15, 1.85), (.42, 1.93), (.70, 1.875), (.95, 1.68), (1.15, 1.40), (1.29, 1.13)), .04, True)
# Pitched wing: |y|, height at x = 0.4 and slope towards the nose. The pitch opens the hole to the front and the rear.
SPAN = table(((0, 1.35, .27), (.8, 1.36, .275), (1.0, 1.386, .285), (1.5, 1.386, .295), (2, 1.368, .29), (2.5, 1.347, .266), (3, 1.302, .205),
              (3.2, 1.231, .18), (3.35, 1.07, .15), (3.45, .885, .12), (3.55, .67, .05)))
THICK = table(((0, .12, .09), (.8, .12, .09), (2, .10, .075), (3, .08, .065), (3.2, .10, .08), (3.35, .17, .14), (3.48, .13, .10), (3.55, .03, .02)))
# x, deck, belly, half width, waist height. Profile for the heights, plan for the width.
BODY = table(((3.10, .86, .84, .02, .85), (3.0, 1.0, .75, .23, .86), (2.8, 1.13, .70, .36, .88), (2.5, 1.27, .675, .50, .92), (2.2, 1.37, .67, .61, .97),
              (1.8, 1.47, .68, .645, 1.03), (1.3, 1.61, .71, .64, 1.12), (.8, 1.77, .75, .62, 1.22), (.2, 1.93, .80, .60, 1.32), (-.4, 2.0, .85, .57, 1.38),
              (-1.0, 1.97, .90, .63, 1.42), (-1.3, 1.91, .94, .68, 1.42), (-1.55, 1.42, .97, .64, 1.25), (-1.78, 1.30, 1.02, .52, 1.2)))
GLASS = ((-1.30, .02, .004), (-1.1, .10, .012), (-.8, .215, .04), (-.4, .39, .12), (0, .50, .25), (.5, .548, .42), (1.0, .53, .50), (1.4, .445, .47),
         (1.7, .32, .33), (1.93, .185, .14), (2.05, .07, .04), (2.08, .01, .01))


def wing(x, y):
    return SPAN[0](y)-SPAN[1](y)*(x-.4)


def body(x, y, k):
    deck, belly, w, m = (f(x) for f in BODY)
    u = np.clip(y/w, 0, 1)
    side = (1-u**3.6)**.52
    return m+((deck if k else belly)-m)*side, u


def blend(y):
    return ease(.62, .80, y)


def rim(x, y):
    m = BODY[3](x)
    front = ease(1.9, 1.4, x)
    return m+(wing(x, y)-m)*np.maximum(blend(y), ease(.60, .74, y)*front)


def top(x, y, d, h):
    m = rim(x, y)
    b, u = body(x, y, True)
    t = m+THICK[0](y)*round_edge(d, .16)*round_edge(h, .34, 1.5)
    w = BODY[2](x)
    b = m+(np.maximum(b, m)-m)*round_edge(d, .22)*(1-ease(w, w+.13, y))
    return smax(b, t, .06)


def bottom(x, y, d, h):
    m = rim(x, y)
    b, u = body(x, y, False)
    t = m-THICK[1](y)*round_edge(d, .12)*round_edge(h, .22, 1.5)
    w = BODY[2](x)
    b = m+(np.minimum(b, m)-m)*round_edge(d, .22)*(1-ease(w, w+.13, y))
    return -smax(-b, -t, .06)


def build():
    M = palette('Silver lilac | aircraft lacquer', (.62, .64, .755), .62, .30, .5)
    lampw = lamp('Claren headlight', (.86, .92, 1), 3)
    gold = M['brass']
    slab = Slab(OUTLINE, [HOLE], rim, top, bottom, .04)
    hull = slab.hull('Pierced wing shell', M['paint'], M['carbon'])
    saddle = np.array(((2.28, .75), (2.05, .645), (1.75, .60), (1.40, .53), (1.08, .455), (.80, .30), (.80, 0)))
    edge = np.array(((-2, 0), (-2, .7), (-1.58, .70), (-1.50, .47), (-1.10, .455), (-.50, .50), (.20, .585), (.80, .655), (1.40, .705), (1.86, .735), (1.90, .82)))
    left = np.concatenate([edge, saddle])
    for s in SIDES:
        hull.paint(hull.region('top', left*(1, s), hidden=True), M['carbon'])
        hull.paint(hull.region('top', FUNNEL*(1, s), hidden=True), M['carbon'])
        eye = curve(((2.80, .285), (2.55, .465), (2.18, .575), (1.86, .565), (2.05, .485), (2.35, .375), (2.62, .285)), .04, True)
        eye = hull.move(hull.region('top', eye*(1, s)), M['dark'], M['duct'], .010)
        hull.shot()
        hull.paint(hull.region('top', curve(((2.685, .325), (2.45, .455), (2.06, .525), (2.25, .455), (2.50, .355)), .04, True)*(1, s)), lampw)
        # The pitched wing shows its underside to the rear: body colour with a dark lower lip and funnel.
        under = np.array(((1.05, .80), (1.0, 1.4), (.72, 2.1), (.45, 2.8), (.40, 3.2), (.75, 3.52), (.6, 3.6), (0, 3.6), (-.6, 3), (-1.7, 1), (-1.7, .80)))
        hull.paint(hull.region('bottom', under*(1, s), hidden=True), M['paint'])
        hull.paint(hull.region('bottom', FUNNEL*(1, s), hidden=True), M['carbon'])
    slab.trim(hull, M['carbon'], .055, lambda c: abs(c.y) > .74 and c.x > (.3 if abs(c.y) < 3.36 else .72))
    hull.shot()
    canopy(hull, GLASS, M, power=2.25).done()
    hull.done()
    for s in SIDES:
        foil('Tail pylon '+TAG[s], (((-1.05, s*.60, 1.80), (-1.85, s*.70, 1.36), .19), ((-1.62, s*.68, 2.20), (-2.20, s*.715, 2.10), .20),
                                    ((-2.36, s*.745, 2.76), (-2.74, s*.745, 2.76), .17)), M['carbon'], round_tip=False).done()
        dome('Pylon cap '+TAG[s], (-2.70, s*.745, 2.765), (.085, .145, .115), M['carbon'])
        pipe('Nozzle '+TAG[s], (-1.40, s*.262, 1.60), .195, M, length=.57, taper=.96, wall=.12, shell=M['graphite'], bands=(.20, .28))
        glow_ring('Nozzle lip '+TAG[s], (-1.965, s*.262, 1.60), .178, gold, wire=.013)
    tail = [((-2.57+.152*np.sqrt(1-q*q), 2.0*q, 2.765-.03*abs(q)), (-2.57-.155*np.sqrt(1-q*q), 2.0*q, 2.765-.03*abs(q)), .125*(1-.75*abs(q)))
            for q in np.sin(np.linspace(-1, 1, 17)*np.pi/2)*.998]
    foil('Tail wing', tail, M['carbon'], steps=3, round_tip=False).done()


if __name__ == '__main__':
    run('Claren 720S', 'mclaren/720s-2017', 'Claren-720S-Aircraft.blend', build,
        (.30, 0, 1.55), ((.2, 3.5, .75), (.2, -3.5, .75)),
        dict(side=dict(yaw=24, pitch=7, zoom=1.10, pin=((3.10, 0, .86), (3.08, 1.14)))))
