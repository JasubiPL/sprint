"""Build the Ferri 488 GTB aircraft in metres. Nose +X, left +Y, up +Z."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import (FLANK, SIDES, TAG, Skin, band, canopy, curve, ease, fade, foil, glow_ring, lamp, line,
                      palette, pipe, run, smax, table, turned)

# |y|, leading edge, trailing edge. Traced on the plan view of blueprint.webp.
PLAN = ((0, 3.10, -2.42), (.1, 3.085, -2.42), (.2, 3.04, -2.42), (.3, 2.955, -2.42), (.4, 2.845, -2.42), (.5, 2.71, -2.42),
        (.6, 2.565, -2.42), (.8, 2.225, -2.41), (.95, 1.97, -2.42), (1.1, 1.715, -2.33), (1.25, 1.46, -2.225), (1.4, 1.22, -2.15),
        (1.6, .885, -2.08), (1.8, .565, -2.06), (2, .24, -2.055), (2.2, -.08, -2.055), (2.4, -.415, -2.06), (2.6, -.74, -2.065),
        (2.86, -1.16, -2.07))
# x, deck, belly. From the profile.
KEEL = ((3.10, .88, .80), (2.9, .985, .72), (2.6, 1.115, .67), (2.3, 1.215, .65), (1.8, 1.31, .64), (1.2, 1.42, .64), (.6, 1.56, .64),
        (.1, 1.67, .64), (-.4, 1.70, .645), (-1, 1.64, .65), (-1.6, 1.53, .67), (-2.1, 1.38, .70), (-2.42, 1.30, .74))
GLASS = ((-.36, .015, .008), (-.28, .15, .035), (-.1, .29, .085), (.2, .405, .175), (.6, .485, .28), (1.1, .51, .375), (1.5, .465, .34),
         (1.9, .345, .225), (2.15, .235, .115), (2.3, .15, .055), (2.4, .06, .02), (2.43, .012, .008))
DECK, BELLY = table(KEEL)
DUCT_Y, DUCT_Z, DUCT_R = .53, 1.13, .345
SCOOP = curve(((1.50, .87), (1.33, 1.07), (1.0, 1.24), (.5, 1.42), (0, 1.51), (-.32, 1.475), (-.53, 1.38), (-.50, 1.24), (-.32, 1.07), (0, .87),
               (.4, .745), (.8, .685), (1.15, .695), (1.40, .765)), .05, True)
HOLE = (.48, 1.09, 1.05, .335, -.29)                       # centre, radii and turn: they only drive its depth


def mid(x, y):
    return .845+.05*ease(2.9, .5, x)+.115*ease(.6, 2.7, y)


def top(x, y):
    m = mid(x, y)
    b = np.minimum(np.interp(x, (-2.4, -.8, .5, 3.1), (2.55, 2.75, 2.95, 2.95)), HULL.waist(x)*1.01+.01)
    body = m+1.20*(DECK(x)-m)*(1-np.clip(y/b, 0, 1)**2.65)**1.05
    wing = m+np.interp(y, (0, 1, 2, 2.86), (.21, .20, .19, .165))*(.12+.88*ease(.2, 1.6, HULL.waist(x)))
    out = smax(body, wing, .04+.10*ease(.3, 1.2, HULL.waist(x)))
    k = ease(-.3, -2.2, x)*np.exp(-np.abs((y-DUCT_Y)/.30)**2.6)
    return out+(DUCT_Z+DUCT_R+.03-out)*k


def bottom(x, y):
    m = mid(x, y)
    b = np.minimum(2.7, HULL.waist(x)*1.05+.01)
    body = m-(m-BELLY(x))*(1-np.clip(y/b, 0, 1)**2)**1.05
    wing = m-np.interp(y, (0, 1, 2, 2.86), (.15, .15, .135, .115))*(.15+.85*ease(.2, 1.6, HULL.waist(x)))
    return -smax(-body, -wing, .02+.06*ease(.3, 1.2, HULL.waist(x)))


HULL = Skin(PLAN, mid, top, bottom, nose_r=.14, tail_r=.03, cut=.86)


def build():
    M = palette('Rosso corsa | aircraft lacquer', (.27, .006, .026), .86, .30, .5)
    red, amber = M['red'], lamp('Orange | edge light', (1, .16, .02), 1.45)
    core = lamp('Burner | amber', (1, .42, .06), .65)
    headlights = lamp('Ferri headlight insert', (.81, .89, 1), 2.6)
    ramp = fade('Scoop | paint into shadow', (.20, .004, .018), (.003, .003, .004), 1.35, .15)
    gold = lamp('Burner wall | hot brass', (.55, .27, .05), .22)
    hull = HULL.hull('Blended wing shell', M['paint'], M['carbon'], hem=0)
    cx, cy, rx, ry, turn = HOLE
    for f in hull.bm.faces:                                  # body colour comes down to the dark band between the nozzles
        c = f.calc_center_median()
        if abs(c.y) < 1.12 and f.normal.x < -.3 and c.z > 1.215:
            f.material_index = 0
    for s in SIDES:
        y = np.linspace(.66, 2.90, 60)
        inner = np.interp(y, (.66, .90, 1.15, 1.35, 1.6, 1.86, 2.15, 2.54, 2.83, 2.90), (2.42, 1.95, 1.47, 1.02, .50, 0, -.50, -1.02, -1.40, -1.48))
        edge = np.concatenate([np.stack([HULL.lead(y)+.1, y*s], 1), np.stack([inner, y*s], 1)[::-1]])
        hull.paint(hull.region('top', edge), M['carbon'])
        for f in hull.bm.faces:                              # the rounded nose of the wing belongs to the dark band
            c = f.calc_center_median()
            if s*c.y > .72 and f.normal.x > .1 and f.normal.z < .55 and c.x > HULL.lead(abs(c.y))-.16:
                f.material_index = hull.slot(M['carbon'])
        y = np.linspace(1.02, 2.90, 50)
        width = np.interp(y, (1.02, 1.12, 1.35, 1.6, 2.0, 2.5, 2.9), (0, .24, .38, .385, .33, .24, .18))
        rear = np.concatenate([np.stack([HULL.trail(y)-.1, y*s], 1), np.stack([HULL.trail(y)+width, y*s], 1)[::-1]])
        hull.paint(hull.region('top', rear), M['carbon'])
        # The continuous dark ramp sinks into the throat beneath the rear lip.
        hole = SCOOP*(1, s)
        grow = SCOOP+(SCOOP-SCOOP.mean(0))/np.linalg.norm(SCOOP-SCOOP.mean(0), axis=1)[:, None]*.014
        lip = hull.on('top', hole, .001)
        rim = hull.on('top', grow*(1, s), -.012)

        def depth(x, yy, z):
            u, v = x-cx, (yy*s-cy)
            p, q = (u*np.cos(turn)+v*np.sin(turn))/rx, (-u*np.sin(turn)+v*np.cos(turn))/ry
            side = ease(1., .38, abs(q))
            return .36*ease(.87, -.65, p)*(.54+.46*side)
        hull.dish(hull.region('top', hole), ramp, ramp, .016, depth)
        line('Scoop lip '+TAG[s], [tuple(p) for p in rim], .020, M['paint'], closed=True)
        line('Scoop glow '+TAG[s], [tuple(p) for p in np.roll(lip, -len(lip)//5, 0)[:len(lip)//2]], .006, amber)
        leaf = np.array(((2.87, .325), (2.74, .44), (2.52, .565), (2.30, .65), (1.97, .69), (2.20, .60), (2.44, .505), (2.66, .405)))
        eye = hull.region('top', leaf*(1, s))
        hull.move(eye, M['dark'], headlights, .012)
    hull.paint(hull.region('top', ((-2.05, -.18), (-2.05, .18), (-2.6, .18), (-2.6, -.18))), M['carbon'])
    canopy(hull, GLASS, M).done()
    hull.done()

    for s in SIDES:
        fin = foil('Canted tail fin '+TAG[s], (((-.62, s*.66, 1.50), (-2.26, s*.93, 1.22), .22), ((-1.02, s*.83, 1.76), (-2.31, s*.99, 1.60), .14),
                                                ((-1.55, s*1.11, 2.17), (-2.475, s*1.085, 2.20), .026)), M['paint'], sharp=True, bevel=.014)
        fin.paint(fin.region(FLANK[s], band(((-1.30, 1.70), (-1.95, 1.68)), .013)), amber)
        fin.done()
        let = foil('Carbon winglet '+TAG[s], (((-1.14, s*2.835, .87), (-2.04, s*2.835, .87), .08), ((-1.02, s*2.885, 1.0), (-2.22, s*2.88, 1.03), .09),
                                               ((-1.74, s*3.06, 1.46), (-2.335, s*2.945, 1.45), .032)), M['carbon'], sharp=True, bevel=.008)
        line('Winglet light '+TAG[s], [(-1.05, s*2.905, 1.01), (-1.40, s*2.985, 1.22)], .013, amber)
        let.done()
        c = (-2.25, s*DUCT_Y, DUCT_Z)
        turned('Nozzle collar '+TAG[s], c, (-1, 0, 0), ((-.25, DUCT_R*.97), (0, DUCT_R), (.285, DUCT_R), (.295, DUCT_R*.985), (.295, DUCT_R*.8)), M['steel'])
        pipe('Main nozzle '+TAG[s], (-2.55, s*DUCT_Y, DUCT_Z), DUCT_R*.985, M, length=.245, taper=.92, wall=.17, throat=gold)
        turned('Burner cone '+TAG[s], (-2.55, s*DUCT_Y, DUCT_Z), (-1, 0, 0), ((.02, .20), (.09, .17), (.09, .145), (.03, .12), (.03, .001)), M['brass'])
        glow_ring('Nozzle lip '+TAG[s], (-2.793, s*DUCT_Y, DUCT_Z), DUCT_R*.985*.92*.85, M['brass'], wire=.010)
        at = np.array((-2.075, s*2.665, 1.035))
        turned('Tail lamp seat '+TAG[s], at, (-1, 0, 0), ((-.1, .125), (.008, .128), (.016, .122), (.004, .110), (.004, .001)), M['dark'])
        glow_ring('Tail lamp '+TAG[s], at+np.array((-.014, 0, 0)), .100, red, wire=.012)


if __name__ == '__main__':
    run('Ferri 488 GTB', 'ferrari/488-gtb-2015', 'Ferri-488-GTB-Aircraft.blend', build, (.85, 0, 1.36),
        ((-2.2, 3.05, 1.3), (-2.2, -3.05, 1.3)))
