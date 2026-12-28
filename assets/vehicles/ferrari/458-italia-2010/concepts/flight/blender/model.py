"""Build the Ferri 458 Italia aircraft in metres. Nose +X, left +Y, up +Z."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import (FLANK, SIDES, TAG, Skin, band, canopy, curve, ease, ellipse, foil, glow_ring, lamp, line, nozzle,
                      palette, run, smax, table, turned)

# |y|, leading edge, trailing edge. Traced on the plan view of blueprint.webp.
PLAN = ((0, 3.10, -2.50), (.05, 3.085, -2.50), (.1, 3.04, -2.50), (.2, 2.90, -2.50), (.3, 2.73, -2.50), (.4, 2.54, -2.50),
        (.5, 2.35, -2.49), (.6, 2.13, -2.37), (.8, 1.66, -2.16), (1, 1.18, -1.99), (1.2, .77, -1.865), (1.4, .43, -1.765),
        (1.6, .15, -1.71), (1.8, -.10, -1.67), (2, -.33, -1.66), (2.2, -.54, -1.67), (2.4, -.74, -1.69), (2.6, -.93, -1.73),
        (2.8, -1.12, -1.79), (3, -1.34, -1.90), (3.1, -1.49, -1.98), (3.18, -1.68, -2.08), (3.24, -2.08, -2.15))
# x, deck, belly, line between paint and carbon. From the profile.
KEEL = ((3.10, .94, .915, .930), (2.9, 1.04, .81, .945), (2.6, 1.14, .75, .96), (2.2, 1.25, .695, .975), (1.5, 1.32, .665, .99),
        (.8, 1.39, .645, 1.0), (.2, 1.48, .64, 1.0), (-.45, 1.59, .645, .995), (-.9, 1.56, .655, .985), (-1.4, 1.47, .685, .97),
        (-1.9, 1.34, .73, .955), (-2.3, 1.22, .775, .95), (-2.5, 1.16, .80, .95))
GLASS = ((-.50, .02, .01), (-.44, .15, .06), (-.3, .25, .13), (0, .355, .245), (.4, .435, .33), (.8, .465, .365), (1.2, .455, .335),
         (1.6, .395, .255), (1.95, .30, .165), (2.25, .185, .085), (2.45, .085, .035), (2.53, .015, .01))
DECK, BELLY, EDGE = table(KEEL)
NOZZLES = ((0, .165), (.365, .165), (-.365, .165))


def reach(x):
    """Half width of the central body at each station."""
    return np.interp(x, (-2.6, -2.2, -1.2, 0, 1.2, 3.1), (.95, 1.08, 1.55, 1.85, 1.9, 1.9))


def waist(x):
    return HULL.waist(x)


def mid(x, y):
    return EDGE(x)+.185*ease(.4, 3.0, y)


def top(x, y):
    m = mid(x, y)
    b = np.minimum(reach(x), waist(x)*1.02+.01)
    u = np.clip(y/b, 0, 1)
    body = m+(DECK(x)-m)*(1-u**2.4)**1.3
    wing = m+np.interp(y, (0, 1, 2, 3, 3.24), (.24, .20, .125, .085, .05))*(1.08-.35*ease(-.4, -2.2, x))*(.12+.88*ease(.15, 1.5, waist(x)))
    out = smax(body, wing, .04+.12*ease(.2, 1, waist(x)))
    # Work on half the deck so the mirrored outer duct is applied only once.
    for c, r in NOZZLES[:2]:
        k = ease(-1.10, -2.46, x)*np.exp(-((y-c)/.19)**2)
        out = out+np.maximum(1.02+r+.035-out, 0)*k
    ridge = DECK(x)+.14*ease(-.75, -1.70, x)*np.exp(-(y/.20)**2)
    return smax(out, ridge-1.7*ease(.05, .44, y), .085)


def bottom(x, y):
    m = mid(x, y)
    b = np.minimum(np.interp(x, (-2.5, -1, 1, 3.1), (1.5, 2.5, 2.4, 2.2)), waist(x)*1.05+.01)
    body = m-(m-BELLY(x))*(1-np.clip(y/b, 0, 1)**2)**1.15
    wing = m-np.interp(y, (0, 1, 2, 3, 3.24), (.16, .15, .12, .10, .05))*(.15+.85*ease(.15, 1.5, waist(x)))
    return -smax(-body, -wing, .02+.08*ease(.2, 1, waist(x)))


HULL = Skin(PLAN, mid, top, bottom, nose_r=.13, tail_r=.05)


def build():
    M = palette('Rosso corsa | aircraft lacquer', (.31, .009, .020), .53, .31, .78)
    glow = M['red']
    intake_trim = lamp('Intake | restrained red trim', (.78, .025, .012), .65)
    hull = HULL.hull('Blended wing shell', M['paint'], M['carbon'])
    for s in SIDES:
        y = np.linspace(.50, 3.05, 40)
        width = np.interp(y, (.50, .8, 1.2, 1.7, 2.2, 2.7, 3.05), (0, .10, .20, .25, .20, .09, 0))
        strip = np.concatenate([np.stack([HULL.trail(y)-.05, y*s], 1), np.stack([HULL.trail(y)+width, y*s], 1)[::-1]])
        hull.paint(hull.region('top', strip), M['carbon'])
        hole = ellipse(-.18, s*.625, .76, .165, s*.045, 0, 64)
        lip = hull.on('top', hole, .002)
        well = hull.region('top', hole)
        well = hull.move(well, M['duct'], M['duct'], .07, (0, 0, 1), .97)
        hull.move(well, M['duct'], M['duct'], .10, (0, 0, 1), .80)
        line('Intake glow '+TAG[s], [tuple(p) for p in lip], .008, intake_trim, closed=True)
        line('Intake lip '+TAG[s], [tuple(p) for p in hull.on('top', ellipse(-.18, s*.625, .782, .187, s*.045, 0, 64), -.004)], .016, M['paint'], closed=True)
    canopy(hull, GLASS, M).done()
    hull.seam('top', curve([(2.62, -.0), (2.80, 0), (3.0, 0)], .05), M['seam'], .005, .004)
    hull.done()

    fin = foil('Central tail fin', (
        ((-.62, 0, 1.40), (-2.32, 0, 1.18), .21), ((-.93, 0, 1.585), (-2.22, 0, 1.44), .17), ((-1.27, 0, 1.73), (-2.20, 0, 1.62), .125),
        ((-1.49, 0, 1.92), (-2.26, 0, 1.80), .092), ((-1.71, 0, 2.12), (-2.355, 0, 2.00), .066), ((-1.94, 0, 2.30), (-2.48, 0, 2.21), .046),
        ((-2.14, 0, 2.405), (-2.59, 0, 2.375), .034), ((-2.38, 0, 2.455), (-2.66, 0, 2.455), .020)), M['paint'], steps=10)
    for s in SIDES:
        bar = fin.region(FLANK[s], band(((-1.60, 1.665), (-2.15, 1.645)), .016))
        fin.move(bar, M['dark'], glow, .004)
    fin.done()
    for i, (y, r) in enumerate(NOZZLES):
        nozzle(f'Nozzle {i+1}', (-2.47, y, 1.02), r, M, length=.33, collar=M['titanium'])
    for s in SIDES:
        y = 2.99
        for x, direction in ((HULL.trail(y), -1), (HULL.lead(y), 1)):
            at = np.array((x-direction*.020, s*y, mid(x, y)))
            axis = (direction, 0, 0)
            turned(f'Tip lamp seat {TAG[s]}{direction}', at, axis,
                   ((-.12, .024), (-.025, .058), (.018, .060), (.032, .047), (.022, .001)), M['carbon'])
            glow_ring(f'Tip lamp {TAG[s]}{direction}', at+np.array(axis)*.029,
                      .039, glow, axis, .006)


if __name__ == '__main__':
    run('Ferri 458 Italia', 'ferrari/458-italia-2010', 'Ferri-458-Italia-Aircraft.blend', build, (.75, 0, 1.40),
        ((-2.0, 3.2, 1.17), (-2.0, -3.2, 1.17)))
