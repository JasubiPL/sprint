"""Build the Chaleger Demon 170's silver aircraft with four round headlights."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import FLANK, SIDES, TAG, canopy, glow_ring, lamp, line, nozzle, palette, run, turned
from aircraft_parts import fin, fuselage, grille, wing
from badge import shield

BODY = ((2.86, 1.04, 1.18, .99, .77), (2.62, 1.16, 1.25, 1.00, .71),
        (1.76, 1.24, 1.38, 1.03, .67), (.76, 1.38, 1.46, 1.07, .64),
        (-.43, 1.47, 1.50, 1.08, .64), (-1.53, 1.38, 1.48, 1.08, .65),
        (-2.48, 1.23, 1.39, 1.05, .68), (-2.68, .94, 1.33, 1.01, .72))
GLASS = ((-1.97, .02, .01), (-1.61, .21, .09), (-1.10, .41, .21),
         (-.56, .44, .26), (-.02, .35, .22), (.42, .23, .14), (.77, .013, .01))
WING = ((1.02, .62, -2.1, 1.02, .28), (1.5, .24, -1.83, 1.01, .23),
        (2.35, -.48, -1.55, .995, .16), (2.90, -.81, -1.49, 1.01, .13))


def build():
    mats = palette('Demon 170 | brushed silver', (.245, .265, .32), .68, .36, .55)
    white = lamp('Demon | cold white', (.87, .93, 1), 3.2)
    amber = lamp('Demon | amber core', (1, .24, .025), 2.6)
    hull = fuselage('Wide muscle-airframe', BODY, mats, angular=True)
    grille(hull, 'Raised cowl', 'top',
           ((1.2, -.40), (1.96, -.39), (2.0, .39), (1.2, .40)),
           [((x, -.33), (x, .33)) for x in (1.34, 1.47, 1.60, 1.73, 1.86)], mats)
    front = ((-.89, .89), (-.71, .81), (.71, .81), (.89, .89),
             (.89, 1.035), (.74, 1.09), (-.74, 1.09), (-.89, 1.035))
    hull.move(hull.region('front', front), mats['dark'], mats['duct'], .062, (1, 0, 0))
    canopy(hull, GLASS, mats, power=1.9).done()
    shield('Front JasubiP shield', lambda y, z, d: (2.823+d, y, z), (0, .965),
           .124, -1, mats['dark'], white, mats['titanium'], .002)
    for s in SIDES:
        name = TAG[s]
        grille(hull, f'Side scoop {name}', FLANK[s],
               ((.16, .75), (.77, .75), (1.10, 1.00), (.88, 1.24), (.32, 1.24), (.61, 1.00)),
               [((x, .81), (x+.18, 1.00), (x+.02, 1.17)) for x in (.29, .42, .55, .68)], mats)
        for index, y in enumerate((.48, .72), 1):
            centre = (2.80, s*y, .965)
            turned(f'Round headlight seat {name} {index}', centre, (1, 0, 0),
                   ((0, .084), (.064, .084), (.068, .073), (.035, .061), (.033, .001)), mats['dark'])
            glow_ring(f'Round headlight {name} {index}', (2.866, s*y, .965),
                      .065, white, axis=(1, 0, 0), wire=.012)
        wing(f'Broad rear-set wing {name}', s, WING, mats['paint'], angular=True).done()
        fin(f'Tip plate {name}', s,
            ((2.89, -.75, -1.55, .916, .071), (2.91, -.72, -1.48, 1.27, .073),
             (2.90, -.84, -1.43, 1.42, .04)), mats['graphite'], angular=True).done()
        line(f'Tip lamp {name}', ((-.80, s*2.953, 1.02), (-1.42, s*2.953, 1.02)), .019, white)
        nozzle(f'Circular burner {name}', (-2.61, s*.49, 1.00), .277, mats,
               length=.38, collar=mats['graphite'], glow=amber, vanes=28)
        glow_ring(f'Burner outer ring {name}', (-2.966, s*.49, 1.00), .222, amber, wire=.011)
        glow_ring(f'Burner inner ring {name}', (-2.887, s*.49, 1.00), .157, amber, wire=.011)
    hull.done(24)


if __name__ == '__main__':
    run('Chaleger Demon 170', 'dodge/challenger-srt-demon-170-2023',
        'Chaleger-Demon-170-Aircraft.blend', build, (-.28, 0, 1.41),
        ((-1.10, 2.91, 1.02), (-1.10, -2.91, 1.02)))
