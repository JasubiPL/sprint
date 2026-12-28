"""Build the Ferri 488 GTB aircraft in metres. Nose +X, left +Y, up +Z."""
import sys
from math import atan2
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import (FLANK, SIDES, TAG, Skin, band, canopy, curve, ease, ellipse, foil, glow_ring, lamp, line, nozzle,
                      palette, run, smax, table, turned)

# |y|, leading edge, trailing edge. Traced on the plan view of blueprint.webp.
PLAN = ((0, 3.10, -2.42), (.1, 3.085, -2.42), (.2, 3.04, -2.42), (.3, 2.955, -2.42), (.4, 2.845, -2.42), (.5, 2.71, -2.42),
        (.6, 2.565, -2.42), (.8, 2.225, -2.41), (.95, 1.97, -2.37), (1.1, 1.715, -2.27), (1.25, 1.46, -2.18), (1.4, 1.22, -2.12),
        (1.6, .885, -2.08), (1.8, .565, -2.06), (2, .24, -2.055), (2.2, -.08, -2.055), (2.4, -.415, -2.06), (2.6, -.74, -2.065),
        (2.86, -1.16, -2.07))
# x, deck, belly. From the profile.
KEEL = ((3.10, .88, .80), (2.9, .985, .72), (2.6, 1.115, .67), (2.3, 1.215, .65), (1.8, 1.30, .64), (1.2, 1.385, .64), (.6, 1.50, .64),
        (.1, 1.625, .64), (-.4, 1.665, .645), (-1, 1.605, .67), (-1.6, 1.50, .69), (-2.1, 1.36, .73), (-2.42, 1.28, .77))
GLASS = ((-.40, .015, .008), (-.33, .13, .035), (-.15, .27, .075), (.15, .375, .135), (.5, .45, .225), (.9, .48, .315), (1.3, .455, .335),
         (1.7, .375, .265), (2.0, .275, .165), (2.25, .15, .070), (2.38, .06, .025), (2.42, .012, .008))
DECK, BELLY = table(KEEL)
DUCT_Y, DUCT_Z, DUCT_R = .54, 1.17, .30
HOLE = (.42, 1.09, 1.03, .335, -.225)                      # centre, radii and turn of the left scoop


def mid(x, y):
    return .845+.05*ease(2.9, .5, x)+.115*ease(.6, 2.7, y)


def top(x, y):
    m = mid(x, y)
    b = np.minimum(np.interp(x, (-2.4, -.8, .5, 3.1), (2.55, 2.75, 2.95, 2.95)), HULL.waist(x)*1.01+.01)
    body = m+1.15*(DECK(x)-m)*(1-np.clip(y/b, 0, 1)**2.1)**1.05
    wing = m+np.interp(y, (0, 1, 2, 2.86), (.18, .17, .14, .11))*(.12+.88*ease(.2, 1.6, HULL.waist(x)))
    out = smax(body, wing, .04+.10*ease(.3, 1.2, HULL.waist(x)))
    k = ease(-.3, -2.2, x)*np.exp(-np.abs((y-DUCT_Y)/.30)**2.6)
    return out+(DUCT_Z+DUCT_R+.075-out)*k


def bottom(x, y):
    m = mid(x, y)
    b = np.minimum(2.7, HULL.waist(x)*1.05+.01)
    body = m-(m-BELLY(x))*(1-np.clip(y/b, 0, 1)**2)**1.05
    wing = m-np.interp(y, (0, 1, 2, 2.86), (.12, .13, .12, .10))*(.15+.85*ease(.2, 1.6, HULL.waist(x)))
    return -smax(-body, -wing, .02+.06*ease(.3, 1.2, HULL.waist(x)))


HULL = Skin(PLAN, mid, top, bottom, nose_r=.14, tail_r=.03, cut=.86)


def build():
    M = palette('Rosso corsa | aircraft lacquer', (.175, .005, .015), .62, .27, 1)
    red, amber = M['red'], lamp('Orange | edge light', (1, .16, .02), 3)
    core = lamp('Burner | amber', (1, .42, .06), .9)
    hull = HULL.hull('Blended wing shell', M['paint'], M['carbon'], hem=0)
    cx, cy, rx, ry, turn = HOLE
    for s in SIDES:
        y = np.linspace(.86, 2.90, 60)
        inner = np.interp(y, (.86, 1.25, 1.5, 1.8, 2.1, 2.5, 2.83, 2.90), (2.05, 1.16, .66, .14, -.36, -.97, -1.42, -1.52))
        edge = np.concatenate([np.stack([HULL.lead(y)+.1, y*s], 1), np.stack([inner, y*s], 1)[::-1]])
        hull.paint(hull.region('top', edge), M['carbon'])
        y = np.linspace(1.02, 2.90, 50)
        width = np.interp(y, (1.02, 1.12, 1.35, 1.7, 2.2, 2.9), (0, .22, .36, .355, .29, .18))
        rear = np.concatenate([np.stack([HULL.trail(y)-.1, y*s], 1), np.stack([HULL.trail(y)+width, y*s], 1)[::-1]])
        hull.paint(hull.region('top', rear), M['carbon'])
        # Scoop: painted ramp at the front, deep dark duct under the rear lip.
        hole = ellipse(cx, s*cy, rx, ry, s*turn, 0, 72)
        lip = hull.on('top', hole, .001)
        rim = hull.on('top', ellipse(cx, s*cy, rx+.02, ry+.02, s*turn, 0, 72), -.012)

        def depth(x, yy, z):
            u, v = x-cx, (yy*s-cy)
            p, q = (u*np.cos(turn)+v*np.sin(turn))/rx, (-u*np.sin(turn)+v*np.cos(turn))/ry
            r = min(1, p*p+q*q)
            return .40*ease(1.0, -.75, p)*(.30+.70*(1-r)**.5)
        well = hull.dish(hull.region('top', hole), M['duct'], M['paint'], .012, depth)
        c, d = np.cos(s*turn), np.sin(s*turn)
        half = np.array(((-1.2, -1.3), (.22, -1.3), (.32, -.6), (.36, 0), (.32, .6), (.22, 1.3), (-1.2, 1.3)))*(rx, ry)
        back = np.stack([cx+half[:, 0]*c-half[:, 1]*d, s*cy+half[:, 0]*d+half[:, 1]*c], 1)
        hull.paint(hull.region('top', back, among=well, hidden=True, facing=0), M['duct'])
        line('Scoop lip '+TAG[s], [tuple(p) for p in rim], .020, M['paint'], closed=True)
        a = np.array(lip)
        back = a[[i for i, q in enumerate(hole) if (q[0]-cx)*np.cos(turn)+(q[1]*s-cy)*np.sin(turn) < .55]]
        order = np.argsort([atan2(*((q[1]*s-cy), -(q[0]-cx))) for q in back[:, :2]])
        line('Scoop glow '+TAG[s], [tuple(p) for p in back[order]], .008, amber)
        leaf = np.array(((2.93, .315), (2.72, .375), (2.52, .455), (2.42, .47), (1.97, .685), (2.18, .675), (2.40, .60), (2.50, .60), (2.70, .50), (2.84, .41)))
        eye = hull.region('top', leaf*(1, s))
        hull.move(eye, M['dark'], M['white'], .012)
        hull.seam('top', curve(((2.70, .0), (2.52, .25*s), (2.10, .46*s), (1.55, .58*s)), .04), M['seam'], .006, .006)
    canopy(hull, GLASS, M).done()
    hull.done()

    for s in SIDES:
        fin = foil('Canted tail fin '+TAG[s], (((-1.00, s*.80, 1.42), (-2.28, s*.92, 1.28), .10), ((-1.20, s*.835, 1.56), (-2.27, s*.95, 1.48), .085),
                                                ((-1.93, s*1.06, 2.04), (-2.45, s*1.115, 2.07), .024)), M['paint'], sharp=True, bevel=.008)
        fin.paint(fin.region(FLANK[s], band(((-1.45, 1.63), (-1.98, 1.61)), .013)), amber)
        fin.done()
        let = foil('Carbon winglet '+TAG[s], (((-1.06, s*2.84, .80), (-2.02, s*2.85, .80), .07), ((-1.03, s*2.86, .90), (-2.16, s*2.88, .92), .075),
                                               ((-1.74, s*3.04, 1.33), (-2.38, s*3.07, 1.37), .028)), M['carbon'], sharp=True, bevel=.008)
        let.paint(let.region(FLANK[s], band(((-1.13, .905), (-1.62, 1.10)), .016)), amber)
        let.done()
        nozzle('Main nozzle '+TAG[s], (-2.36, s*DUCT_Y, DUCT_Z), DUCT_R, M, length=.44, collar=M['steel'], glow=core, vanes=24)
        at = np.array((-2.075, s*2.66, .955))
        turned('Tail lamp seat '+TAG[s], at, (-1, 0, 0), ((-.1, .095), (.008, .098), (.016, .092), (.004, .080), (.004, .001)), M['dark'])
        glow_ring('Tail lamp '+TAG[s], at+np.array((-.014, 0, 0)), .070, red, wire=.0105)


if __name__ == '__main__':
    run('Ferri 488 GTB', 'ferrari/488-gtb-2015', 'Ferri-488-GTB-Aircraft.blend', build, (.85, 0, 1.36),
        ((-2.2, 3.05, 1.3), (-2.2, -3.05, 1.3)))
