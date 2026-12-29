"""Build the Ferri 458 Italia aircraft in metres. Nose +X, left +Y, up +Z."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import (FLANK, SIDES, TAG, Skin, band, canopy, curve, ease, ellipse, foil, lamp, line, palette, pipe,
                      run, smax, table, trace)

# |y|, leading edge, trailing edge. Traced on the plan view of blueprint.webp.
PLAN = ((0, 3.10, -2.50), (.05, 3.085, -2.50), (.1, 3.04, -2.50), (.2, 2.90, -2.50), (.3, 2.73, -2.50), (.4, 2.54, -2.50),
        (.5, 2.35, -2.49), (.6, 2.13, -2.37), (.8, 1.66, -2.16), (1, 1.18, -1.99), (1.2, .77, -1.865), (1.4, .43, -1.765),
        (1.6, .15, -1.71), (1.8, -.10, -1.67), (2, -.33, -1.66), (2.2, -.54, -1.67), (2.4, -.74, -1.69), (2.6, -.93, -1.73),
        (2.8, -1.12, -1.79), (3, -1.34, -1.90), (3.1, -1.49, -1.98), (3.18, -1.68, -2.08), (3.24, -2.08, -2.15))
# x, deck, belly, line between paint and carbon. From the profile.
KEEL = ((3.10, .94, .915, .930), (2.9, 1.04, .81, .945), (2.6, 1.14, .75, .96), (2.2, 1.245, .695, .975), (1.5, 1.34, .665, .99),
        (.8, 1.43, .645, 1.0), (.2, 1.53, .64, 1.0), (-.45, 1.63, .645, .995), (-.9, 1.57, .655, .985), (-1.4, 1.48, .685, .97),
        (-1.9, 1.34, .73, .955), (-2.3, 1.22, .775, .95), (-2.5, 1.16, .80, .95))
GLASS = ((-.47, .02, .01), (-.42, .12, .035), (-.3, .19, .085), (0, .335, .25), (.5, .43, .38), (1, .455, .37), (1.5, .42, .27),
         (2.0, .32, .115), (2.3, .22, .045), (2.5, .125, .02), (2.62, .015, .008))
DECK, BELLY, EDGE = table(KEEL)
REACH = table(((-2.6, .95), (-2.2, 1.08), (-1.2, 1.62), (-.5, 1.90), (.3, 1.62), (.9, 1.36), (1.6, 1.30), (3.1, 1.5)))
NOZZLES = ((0, .172, 1.075), (.362, .172, 1.015), (-.362, .172, 1.015))


def reach(x):
    """Half width of the central body at each station."""
    return REACH(x)


def waist(x):
    return HULL.waist(x)


def mid(x, y):
    return EDGE(x)+.185*ease(.4, 3.0, y)


def top(x, y):
    m = mid(x, y)
    b = np.minimum(reach(x), waist(x)*1.02+.01)
    u = np.clip(y/b, 0, 1)
    body = m+(DECK(x)-m)*(1-u**2.8)**1.35
    wing = m+np.interp(y, (0, 1, 2, 3, 3.24), (.24, .20, .15, .115, .015))*(1.08-.35*ease(-.4, -2.2, x))*(.12+.88*ease(.15, 1.5, waist(x)))
    out = smax(body, wing, .04+.12*ease(.2, 1, waist(x)))
    # Work on half the deck so the mirrored outer duct is applied only once.
    for c, r, h in NOZZLES[:2]:
        k = ease(-1.10, -2.46, x)*np.exp(-((y-c)/.19)**2)
        out = out+np.maximum(h+r+.02-out, 0)*k
    # shoulders: the intakes face forward because the skin climbs behind them
    out = out+.085*np.exp(-((x+.72)/.42)**2-((y-.66)/.24)**2)
    ridge = DECK(x)+.14*ease(-.75, -1.70, x)*np.exp(-(y/.20)**2)
    return smax(out, ridge-1.7*ease(.05, .44, y), .085)


def bottom(x, y):
    m = mid(x, y)
    b = np.minimum(np.interp(x, (-2.5, -1, 1, 3.1), (1.35, 1.95, 1.95, 1.9)), waist(x)*1.05+.01)
    body = m-(m-BELLY(x))*(1-np.clip(y/b, 0, 1)**1.5)**1.25
    wing = m-np.interp(y, (0, 1, 2, 3, 3.24), (.16, .14, .11, .08, .015))*(.15+.85*ease(.15, 1.5, waist(x)))
    return -smax(-body, -wing, .02+.08*ease(.2, 1, waist(x)))


HULL = Skin(PLAN, mid, top, bottom, nose_r=.13, tail_r=lambda y: .05+.16*ease(.62, .50, np.abs(y)))


def build():
    M = palette('Rosso corsa | aircraft lacquer', (.36, .005, .034), .86, .30, .5)
    glow = M['red']
    intake_trim = lamp('Intake | restrained red trim', (.78, .025, .012), .65)
    hull = HULL.hull('Blended wing shell', M['paint'], M['carbon'])
    for s in SIDES:
        y = np.linspace(.50, 3.05, 40)
        width = np.interp(y, (.50, .8, 1.2, 1.5, 1.7, 2, 2.5, 2.8, 3.05), (0, .08, .24, .30, .265, .215, .11, .05, 0))
        strip = np.concatenate([np.stack([HULL.trail(y)-.05, y*s], 1), np.stack([HULL.trail(y)+width, y*s], 1)[::-1]])
        hull.paint(hull.region('top', strip), M['carbon'])
        hole = ellipse(-.145, s*.625, .765, .160, s*.045, 0, 64)
        lip = hull.on('top', hole, .002)
        well = hull.region('top', hole)
        well = hull.move(well, M['duct'], M['duct'], .07, (0, 0, 1), .97)
        hull.move(well, M['duct'], M['duct'], .10, (0, 0, 1), .80)
        line('Intake glow '+TAG[s], [tuple(p) for p in lip], .008, intake_trim, closed=True)
        line('Intake lip '+TAG[s], [tuple(p) for p in hull.on('top', ellipse(-.145, s*.625, .787, .182, s*.045, 0, 64), -.004)], .016, M['paint'], closed=True)
    canopy(hull, GLASS, M).done()
    hull.seam('top', curve([(2.62, -.0), (2.80, 0), (3.0, 0)], .05), M['seam'], .005, .004)
    hull.shot()

    fin = foil('Central tail fin', (
        ((-.62, 0, 1.40), (-2.38, 0, 1.28), .37), ((-.95, 0, 1.565), (-2.21, 0, 1.44), .33), ((-1.25, 0, 1.70), (-2.21, 0, 1.62), .27),
        ((-1.5, 0, 1.92), (-2.285, 0, 1.83), .215), ((-1.75, 0, 2.17), (-2.385, 0, 2.05), .165), ((-2.0, 0, 2.36), (-2.50, 0, 2.25), .125),
        ((-2.2, 0, 2.435), (-2.575, 0, 2.375), .09), ((-2.42, 0, 2.46), (-2.63, 0, 2.455), .035)), M['paint'], steps=10, power=.95)
    for s in SIDES:
        bar = fin.region(FLANK[s], band(((-1.59, 1.655), (-2.13, 1.655)), .018))
        fin.move(bar, M['dark'], glow, .004)
    fin.done()
    line('Fin trailing light', [(-2.215, 0, 1.50), (-2.222, 0, 1.63), (-2.293, 0, 1.83), (-2.393, 0, 2.05), (-2.508, 0, 2.25), (-2.58, 0, 2.37)], .005, intake_trim)
    for i, (y, r, z) in enumerate(NOZZLES):
        pipe(f'Nozzle {i+1}', (-2.47, y, z), r, M, length=.33, taper=.95, wall=.20)
    # tip rings: circles in the front and rear drawings, laid on the wing edges
    for s in SIDES:
        for view in ('front', 'rear'):
            trace(hull, f'Tip lamp {TAG[s]} {view}', view, ellipse(s*2.955, 1.142, .062, .062), .011, glow, .006)
    hull.done()


if __name__ == '__main__':
    run('Ferri 458 Italia', 'ferrari/458-italia-2010', 'Ferri-458-Italia-Aircraft.blend', build, (.75, 0, 1.40),
        ((-2.0, 3.2, 1.17), (-2.0, -3.2, 1.17)))
