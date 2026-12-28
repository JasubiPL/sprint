"""Build the redesigned Maro with exposed lift fans in the vertical position."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import FLANK, JETS, SIDES, TAG, canopy, lamp, line, palette, run, turned
from aircraft_parts import fin, fuselage, grille, lift_fan, surface_line, wing

BODY = ((2.72, .32, 1.01, .90, .73), (2.39, .72, 1.16, .94, .70),
        (1.66, .94, 1.34, .99, .68), (.82, 1.11, 1.47, 1.08, .67),
        (-.23, 1.20, 1.49, 1.13, .69), (-1.30, 1.02, 1.39, 1.10, .72),
        (-1.62, .88, 1.31, 1.08, .74))
GLASS = ((-.91, .04, .01), (-.53, .36, .14), (-.11, .39, .25),
         (.47, .34, .25), (1.02, .24, .17), (1.50, .04, .024))
WING = ((.86, .94, -1.12, 1.10, .42), (1.09, .72, -1.01, 1.13, .37),
        (1.87, .32, -.74, 1.13, .26), (2.58, .19, -.61, 1.14, .24))


def build():
    mats = palette('Maro | satin graphite and silver', (.19, .20, .23), .60, .37, .52)
    white = lamp('Maro | white strip', (.81, .89, 1), 3.0)
    hull = fuselage('Faceted Maro airframe', BODY, mats, angular=True)
    canopy(hull, GLASS, mats, facets=(-1, -.79, -.40, 0, .40, .79, 1)).done()
    wing('High connecting tailplane', 1,
         ((-1.38, -2.86, -3.20, 2.13, .09), (-1.25, -2.78, -3.22, 2.13, .13),
          (1.25, -2.78, -3.22, 2.13, .13), (1.38, -2.86, -3.20, 2.13, .09)),
         mats['carbon'], angular=True).done()
    for s in SIDES:
        name = TAG[s]
        surface_line(hull, f'Maro narrow headlight {name}', 'front',
                     ((s*.37, .90), (s*.53, .932), (s*.72, .981)), white, .020, .009)
        surface_line(hull, f'Maro lower front lamp {name}', 'front',
                     ((s*.30, .795), (s*.46, .812)), white, .012, .006)
        grille(hull, f'Lower shoulder pocket {name}', FLANK[s],
               ((.84, .80), (1.56, .80), (1.88, .99), (1.20, .99)),
               [((x, .83), (x+.28, .95)) for x in (1.00, 1.14, 1.28, 1.42)], mats)
        outrigger = wing(f'Structural outrigger {name}', s, WING, mats['paint'], angular=True)
        panel = ((.49, s*1.21), (.24, s*2.43), (-.14, s*2.49), (-.55, s*1.25))
        outrigger.paint(outrigger.region('top', panel), mats['graphite'])
        outrigger.done(23)
        fin(f'Raised tail boom {name}', s,
            ((.76, -.58, -1.69, 1.12, .38), (.82, -1.02, -2.38, 1.37, .33),
             (.86, -2.56, -3.12, 2.10, .22)), mats['paint'], angular=True).done()
        for z in (1.96, 2.01):
            line(f'Tail boom light {name}', ((-3.034, s*.75, z), (-3.034, s*.97, z)), .014, mats['red'])
        turned(f'Tilt hinge {name}', (-.04, s*2.43, 1.15), (0, s, 0),
               ((-.30, .18), (-.16, .26), (.09, .26), (.16, .22), (.35, .22)),
               mats['graphite'], closed_ends=True)
        lift_fan(f'Lift fan {name}', -.05, s*2.98, 1.12, mats)
        line(f'Nacelle front lamp {name}', ((.733, s*2.81, 1.33), (.733, s*3.15, 1.33)), .018, white)
        line(f'Rear lower light {name}', ((-1.626, s*.26, .90), (-1.626, s*.53, .90)), .017, white)
        JETS.append(dict(at=[-.05, s*2.98, .72], axis=[0, 0, -1], r=.435))
    hull.done(22)


if __name__ == '__main__':
    run('Maro ZL1 1LE', 'chevrolet/camaro-zl1-1le-2018', 'Maro-ZL1-1LE-Aircraft.blend',
        build, (.54, 0, 1.40), ((-.05, 3.60, 1.12), (-.05, -3.60, 1.12)))
