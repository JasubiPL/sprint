"""Build the MUST DH 2026 aircraft. Dimensions are inferred from the flight concept."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import FLANK, SIDES, TAG, canopy, lamp, line, palette, run
from aircraft_parts import box_jet, fin, fuselage, grille, surface_line, wing
from badge import shield

BODY = ((3.12, .017, .90, .88, .86), (2.85, .18, .98, .875, .78),
        (2.23, .45, 1.16, .88, .69), (1.53, .72, 1.34, .96, .65),
        (.78, 1.09, 1.44, 1.02, .65), (-.12, 1.20, 1.49, 1.05, .66),
        (-1.42, .93, 1.44, 1.055, .67), (-2.54, .77, 1.29, 1.03, .70),
        (-2.65, .72, 1.24, 1.04, .73))
GLASS = ((-.96, .02, .005), (-.64, .26, .10), (-.21, .37, .23),
         (.25, .39, .30), (.75, .32, .26), (1.18, .19, .13), (1.51, .012, .006))
WING = ((.89, .79, -1.65, 1.02, .30), (1.20, .38, -1.72, 1.00, .25),
        (1.87, -.38, -1.82, .97, .19), (2.50, -1.03, -1.99, .93, .12),
        (2.80, -1.31, -2.10, .94, .071))


def build():
    mats = palette('MUST | deep blue pearl', (.019, .036, .26), .67, .31, .85)
    white = lamp('White headlamp strip', (.75, .88, 1), 3.1)
    hull = fuselage('Tapered centre fuselage', BODY, mats, angular=True)
    hood = ((1.68, -.24), (2.13, -.16), (2.13, .16), (1.68, .24))
    grille(hull, 'Cowl intake', 'top', hood,
           [((x, -w), (x, w)) for x, w in ((1.74, .21), (1.83, .19), (1.92, .17), (2.01, .16))], mats)
    canopy(hull, GLASS, mats, power=1.7).done()
    shield('Rear JasubiP shield', lambda y, z, d: (-2.655-d, y, z), (0, 1.135),
           .132, 1, mats['dark'], white, mats['titanium'], .002)
    for s in SIDES:
        name = TAG[s]
        grille(hull, f'Shoulder intake {name}', FLANK[s],
               ((.66, .91), (1.22, .92), (1.59, 1.15), (.88, 1.31)),
               [((x, .97), (x+.31, 1.23)) for x in (.72, .84, .96, 1.08)], mats)
        surface_line(hull, f'Swept headlight {name}', 'front',
                     ((s*.17, .85), (s*.50, .88), (s*.64, .975), (s*.37, .96)),
                     white, .018, .006)
        blade = wing(f'Swept main wing {name}', s, WING, mats['paint'])
        blade.seam('top', ((-1.43, s*1.04), (-1.04, s*1.95), (-1.72, s*2.73)), mats['seam'])
        blade.done()
        fin(f'Canted tail fin {name}', s,
            ((.63, -.77, -2.37, 1.25, .15), (.77, -1.43, -2.49, 1.58, .09),
             (1.04, -2.05, -2.70, 2.07, .034)), mats['paint'], angular=True).done()
        fin(f'Wingtip fence {name}', s,
            ((2.79, -1.30, -2.12, .89, .08), (2.81, -1.34, -2.08, 1.10, .057)),
            mats['carbon'], angular=True).done()
        line(f'Wingtip lamp {name}', ((-1.35, s*2.837, 1.02), (-1.99, s*2.837, 1.02)), .021, white)
        for index, y in enumerate((.49, .57, .65), 1):
            line(f'Three-bar taillamp {name} {index}', ((-2.661, s*y, 1.075), (-2.661, s*y, 1.217)),
                 .023, mats['red'])
        box_jet(f'Polygonal exhaust {name}', (-2.58, s*.34, .91), (.28, .125), mats)
    hull.done(22)


if __name__ == '__main__':
    run('MUST DH 2026', 'ford/mustang-dark-horse-sc-2026', 'MUST-DH-2026-Aircraft.blend',
        build, (.40, 0, 1.37), ((-1.73, 2.81, 1.02), (-1.73, -2.81, 1.02)))
