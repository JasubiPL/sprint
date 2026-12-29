"""Build the Claren 750S aircraft in metres. Nose +X, left +Y, up +Z. Traced on blueprint.webp."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import SIDES, TAG, Slab, canopy, dome, ease, foil, glow_ring, lamp, palette, pipe, round_edge, run, smax, table


def dense(points, step=.05, closed=False):
    """Straight segments with regular points: the drawing keeps its corners."""
    p = np.array(points, float)
    q = np.roll(p, -1, 0) if closed else p[1:]
    out = [np.linspace(a, b, max(2, int(np.linalg.norm(b-a)/step)+1), endpoint=False) for a, b in zip(p, q)]
    return np.concatenate(out+([] if closed else [p[-1:]]))


# Left half of the plan, from the nose to the tail.
OUTLINE = dense(((3.10, 0), (2.90, .068), (2.0, .365), (1.0, .632), (.62, .725), (.35, .815), (.15, .905), (0, 1.0), (-.14, 1.12), (-.45, 1.455), (-1.13, 2.155),
                 (-.84, 2.185), (-1.12, 2.26), (-1.50, 2.375), (-1.85, 2.415), (-2.27, 2.435), (-2.46, 2.31), (-2.28, 2.315), (-2.08, 2.17),
                 (-1.99, 1.92), (-1.77, 1.225), (-1.90, 1.05), (-2.07, .85), (-2.28, .735), (-2.58, .625), (-2.66, .50), (-2.67, .41), (-2.40, .36), (-2.36, 0)))
HOLE = dense(((-.33, .785), (-.55, .985), (-.78, 1.04), (-1.01, 1.075), (-1.03, 1.045), (-.81, .72), (-.60, .73), (-.36, .755)), .035, True)
FUNNEL = np.array(((-.01, .735), (-.28, .93), (-.55, 1.085), (-.85, 1.14), (-1.14, 1.175), (-1.20, 1.145), (-.86, .72), (-.74, .655), (-.35, .685)))
# |y|: heights of the leading and trailing arms and thickness above and below.
SPAN = table(((0, .93, 1.40, .07, .05), (.6, .94, 1.40, .07, .05), (.75, .965, 1.355, .075, .05), (1.0, .985, 1.295, .07, .05), (1.5, 1.035, 1.20, .065, .05),
              (2.0, 1.055, 1.115, .06, .045), (2.15, 1.04, 1.08, .075, .06), (2.3, .90, .94, .09, .08), (2.435, .73, .745, .03, .02)))
# x, deck, belly, half width, waist height, fullness of the section
BODY = table(((3.10, .705, .69, .01, .70, 1.2), (2.8, .82, .67, .10, .71, 1.25), (2.4, .955, .655, .235, .73, 1.35), (2.0, 1.06, .65, .365, .75, 1.5), (1.5, 1.165, .645, .50, .79, 1.8),
              (1.2, 1.21, .645, .56, .82, 2.2), (.8, 1.26, .65, .60, .88, 2.8), (.3, 1.33, .66, .60, .96, 3.4), (-.3, 1.42, .67, .56, 1.03, 3.6), (-1, 1.50, .69, .50, 1.08, 3.6),
              (-1.7, 1.49, .72, .48, 1.10, 3.6), (-2.2, 1.42, .76, .47, 1.08, 3.6), (-2.36, 1.02, .82, .46, .98, 3.6), (-2.7, 1.0, .85, .45, .95, 3.6)))
GLASS = ((-2.2, .02, .004), (-1.9, .085, .01), (-1.4, .205, .035), (-.9, .335, .10), (-.4, .435, .20), (0, .465, .31), (.3, .45, .345), (.7, .375, .29),
         (1.0, .265, .18), (1.2, .145, .07), (1.30, .05, .02), (1.33, .01, .008))


def wing(x, y):
    q = np.clip(y, .7, 9)-.7
    k = ease(.05-.77*q, -1.10-.72*q, x)
    lo, hi = SPAN[0](y), SPAN[1](y)
    return lo+(hi-lo)*k


def body(x, y, up):
    deck, belly, w, m, p = (f(x) for f in BODY)
    u = np.clip(y/w, 0, 1)
    if not up:
        return m+(belly-m)*(1-u**1.25)
    return m+(deck-m)*(1-u**p)**np.interp(p, (1.2, 3), (1., .55))


def rim(x, y):
    m, w = BODY[3](x), BODY[2](x)
    return m+(wing(x, y)-m)*ease(.96, 1.30, y/w)*ease(1.5, .1, x)


def top(x, y, d, h):
    m, w = rim(x, y), BODY[2](x)
    t = m+SPAN[2](y)*round_edge(d, .10, 1.6)*round_edge(h, .20, 1.5)*(.06+.94*ease(.75, -.05, x))
    b = m+(np.maximum(body(x, y, True), m)-m)*round_edge(d, .05)*(1-ease(w, w+.10, y))
    return smax(b, t, .045)


def bottom(x, y, d, h):
    m, w = rim(x, y), BODY[2](x)
    t = m-SPAN[3](y)*round_edge(d, .10, 1.6)*round_edge(h, .16, 1.5)*(.06+.94*ease(.75, -.05, x))
    b = m+(np.minimum(body(x, y, False), m)-m)*round_edge(d, .05)*(1-ease(w, w+.13, y))
    return -smax(-b, -t, .045)


def build():
    M = palette('Volcano orange | aircraft lacquer', (.80, .245, .012), .72, .28, .5)
    white = lamp('Claren headlight', (.86, .92, 1), 3)
    slab = Slab(OUTLINE, [HOLE], rim, top, bottom, .036)
    hull = slab.hull('Pierced wing shell', M['paint'], M['carbon'])
    neck = np.array(((.66, .74), (.02, .50), (.02, 0), (-2.40, 0), (-2.40, .335), (-1.90, .31), (-1.50, .355), (-1.0, .475), (-.62, .60), (-.30, .672), (.10, .715), (.45, .735)))
    dark = M['carbon']
    for s in SIDES:
        hull.paint(hull.region('top', neck*(1, s), hidden=True), dark)
        hull.paint(hull.region('top', FUNNEL*(1, s), hidden=True), dark)
        eye = np.array(((2.06, .222), (1.50, .395), (1.02, .535), (.94, .505), (1.18, .385), (1.45, .30)))
        hull.move(hull.region('top', eye*(1, s)), M['dark'], M['duct'], .008)
        hull.shot()
        hull.paint(hull.region('top', np.array(((1.93, .245), (1.45, .39), (1.16, .465), (1.10, .435), (1.38, .335)))*(1, s)), white)
        under = np.array(((-.55, .80), (-.95, 1.45), (-1.40, 2.1), (-1.40, 2.33), (-1.9, 2.40), (-2.22, 2.35), (-2.0, 2.1), (-1.74, 1.22), (-2.2, .78)))
        hull.paint(hull.region('bottom', under*(1, s), hidden=True), M['paint'])
        hull.paint(hull.region('bottom', FUNNEL*(1, s), hidden=True), dark)
        for a, b in (((-1.18, 1.20), (-1.86, 2.13)), ((-.30, 1.03), (-1.18, 1.215)), ((-1.18, 1.215), (-1.74, 1.22)), ((-1.20, 2.14), (-2.04, 2.13))):
            hull.seam('top', np.linspace(a, b, 8)*(1, s), M['seam'], .005, .004)
    slab.trim(hull, dark, .028, lambda c: .06 < abs(c.y) and c.x > .5)
    slab.trim(hull, dark, .055, lambda c: c.x <= .5 and .6 < abs(c.y) < 2.1)
    slab.trim(hull, dark, .028, lambda c: abs(c.y) >= 2.1)
    # The band is wide on the deck behind the wing and on the spike of the tip, and thin underneath.
    slab.trim(hull, dark, .09, lambda c: c.x < -1.6 and .66 < abs(c.y) < 2.1 or 2.1 < abs(c.y) < 2.24 and c.x > -1.12)
    under = [f for f in hull.bm.faces if f.normal.z < 0 and f.calc_center_median().x < -1.6 and .85 < abs(f.calc_center_median().y) < 2.1]
    hull.paint(under, M['paint'])
    for f in hull.bm.faces:
        c = f.calc_center_median()
        if abs(c.y) < .58 and c.x < -1.3 and f.normal.z < .8:
            f.material_index = hull.slot(dark)
    hull.shot()
    canopy(hull, GLASS, M).done()
    hull.done()
    for s in SIDES:
        foil('Tail pylon '+TAG[s], (((-2.02, s*.505, 1.40), (-2.70, s*.565, 1.02), .13), ((-2.42, s*.56, 1.68), (-2.95, s*.585, 1.58), .115),
                                    ((-2.84, s*.62, 2.03), (-3.24, s*.62, 2.03), .10)), dark, round_tip=False).done()
        dome('Pylon cap '+TAG[s], (-3.05, s*.62, 2.045), (.17, .10, .065), dark)
        pipe('Nozzle '+TAG[s], (-2.33, s*.195, 1.17), .165, M, length=.45, taper=.96, wall=.12, shell=M['graphite'], bands=(.17,))
        glow_ring('Nozzle band '+TAG[s], (-2.51, s*.195, 1.17), .1645, M['steel'], wire=.007)
        glow_ring('Nozzle lip '+TAG[s], (-2.776, s*.195, 1.17), .150, M['brass'], wire=.009)
        a = np.linspace(-1, 1, 15)*.999
        foil('Tail end plate '+TAG[s], [((-3.06+.405*q, s*(1.465-.055*(1-q*q)**.7), 2.03), (-3.06+.405*q, s*(1.465+.055*(1-q*q)**.7), 2.03), .045*(1-.8*abs(q))) for q in a],
             dark, steps=2, round_tip=False).done()
    foil('Tail wing', [((-2.875-.01*abs(y), y, 2.03), (-3.285+.01*abs(y), y, 2.03), t) for y, t in ((-1.46, .035), (-.9, .075), (0, .09), (.9, .075), (1.46, .035))],
         dark, round_tip=False).done()


if __name__ == '__main__':
    run('Claren 750S', 'mclaren/750s-2023', 'Claren-750S-Aircraft.blend', build,
        (.15, 0, 1.30), ((-1.88, 2.42, .75), (-1.88, -2.42, .75)),
        dict(side=dict(yaw=24, pitch=7, zoom=1.06, pin=((3.10, 0, .70), (3.09, 1.07)))))
