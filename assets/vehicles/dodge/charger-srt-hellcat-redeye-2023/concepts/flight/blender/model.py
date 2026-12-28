"""Build the Arger Redeye aircraft with a full-width tail light and rectangular exhausts."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import FLANK, SIDES, TAG, canopy, lamp, line, palette, run
from aircraft_parts import box_jet, fin, fuselage, grille, surface_line, wing

BODY = ((2.95, .51, 1.01, .90, .75), (2.62, .73, 1.13, .96, .70),
        (1.68, 1.04, 1.33, 1.02, .68), (.62, 1.30, 1.47, 1.06, .67),
        (-.45, 1.38, 1.54, 1.10, .66), (-1.5, 1.41, 1.52, 1.09, .66),
        (-2.34, 1.29, 1.47, 1.12, .68), (-2.67, .99, 1.36, 1.08, .71))
GLASS = ((-1.12, .018, .008), (-.77, .23, .095), (-.28, .32, .17),
         (.21, .30, .16), (.69, .22, .11), (1.12, .01, .008))
WING = ((1.0, -.32, -2.00, 1.08, .25), (1.32, -.52, -1.78, 1.05, .23),
        (2.09, -1.04, -1.80, 1.00, .155), (2.75, -1.40, -1.86, 1.00, .09))


def build():
    mats = palette('Redeye | indigo metallic', (.043, .021, .25), .63, .35, .67)
    white = lamp('Redeye | daylight signature', (.76, .88, 1), 3.3)
    hull = fuselage('Faceted Redeye centre body', BODY, mats, angular=True)
    grille(hull, 'Cowl relief', 'top', ((1.40, -.20), (2.16, -.18), (2.16, .18), (1.40, .20)),
           [((x, -.15), (x, .15)) for x in (1.52, 1.66, 1.80, 1.94, 2.08)], mats)
    canopy(hull, GLASS, mats, facets=(-1, -.82, -.43, 0, .43, .82, 1)).done()
    fin('Low centre dorsal fairing', 1,
        ((0, -.56, -2.30, 1.42, .20), (0, -1.36, -2.46, 1.68, .11)),
        mats['paint'], angular=True).done()
    line('Continuous tail light', ((-2.688, -.72, 1.25), (-2.69, .72, 1.25)), .032, mats['red'])
    for s in SIDES:
        name = TAG[s]
        grille(hull, f'Vertical shoulder intake {name}', FLANK[s],
               ((.33, .76), (1.05, .77), (1.34, 1.07), (1.11, 1.23), (.61, 1.26), (.79, 1.06)),
               [((x, .83), (x+.16, 1.05), (x+.03, 1.20)) for x in (.51, .65, .79, .93)], mats)
        outline = ((s*.24, .84), (s*.66, .85), (s*.70, .951),
                   (s*.62, 1.063), (s*.22, 1.045))
        hull.paint(hull.region('front', outline), mats['carbon'])
        surface_line(hull, f'Wraparound headlight {name}', 'front',
                     ((s*.28, .885), (s*.57, .890), (s*.63, .956), (s*.57, 1.024), (s*.30, 1.016)),
                     white, .015, .006)
        wing(f'Short main wing {name}', s, WING, mats['paint'], angular=True).done()
        fin(f'Wingtip side plate {name}', s,
            ((2.74, -1.30, -1.91, .91, .09), (2.75, -1.26, -1.87, 1.28, .087),
             (2.74, -1.38, -1.79, 1.38, .048)), mats['paint'], angular=True).done()
        line(f'Wingtip marker {name}', ((-1.46, s*2.80, .97), (-1.68, s*2.80, .97)), .018, white)
        box_jet(f'Rectangular exhaust {name}', (-2.60, s*.40, .97), (.345, .18), mats, corner=.23)
    hull.done(22)


if __name__ == '__main__':
    run('Arger Redeye', 'dodge/charger-srt-hellcat-redeye-2023', 'Arger-Redeye-Aircraft.blend',
        build, (.10, 0, 1.45), ((-1.60, 2.75, 1.05), (-1.60, -2.75, 1.05)))
