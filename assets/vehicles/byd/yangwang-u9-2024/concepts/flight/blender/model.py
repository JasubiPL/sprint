"""Build the VYD Yangwang U9 aircraft with two wing tiers and stacked violet outlets."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import FLANK, SIDES, TAG, canopy, glow_ring, lamp, line, palette, ring_shape, run, turned
from vehicle_geometry import block
from aircraft_parts import box_jet, fin, fuselage, surface_line, wing

BODY = ((3.20, .014, .83, .82, .81), (2.75, .23, 1.11, .91, .72),
        (2.09, .48, 1.35, 1.01, .65), (1.22, .63, 1.53, 1.07, .64),
        (.27, .75, 1.61, 1.11, .65), (-.68, .74, 1.56, 1.08, .65),
        (-1.60, .65, 1.42, 1.04, .68), (-2.43, .39, 1.20, .96, .70),
        (-2.90, .055, .985, .94, .87))
GLASS = ((-1.00, .012, .009), (-.64, .24, .117), (-.14, .39, .28),
         (.47, .41, .31), (1.10, .32, .24), (1.65, .17, .12), (1.91, .016, .008))
UPPER = ((.58, 1.22, -1.77, 1.23, .38), (.96, 1.06, -1.64, 1.29, .31),
         (1.48, .78, -1.39, 1.28, .24), (2.13, .39, -1.29, 1.18, .19),
         (2.76, -.13, -1.39, 1.11, .125), (3.51, -1.19, -1.35, .89, .035))
LOWER = ((.55, -1.08, -2.11, .88, .18), (.93, -1.39, -2.18, .81, .13),
         (1.45, -1.72, -2.28, .74, .084), (2.02, -2.24, -2.32, .66, .031))


def build():
    mats = palette('Yangwang U9 | midnight composite', (.026, .019, .049), .71, .32, .77)
    amber = lamp('Yangwang | amber ribbons', (1, .18, .008), 2.05)
    violet = lamp('Yangwang | violet exhaust', (.61, .035, 1), 3.5)
    hull = fuselage('Pointed dark centre hull', BODY, mats, angular=True)
    canopy(hull, GLASS, mats, power=1.85).done()
    block('Segmented central aft spine', (-2.34, 0, 1.03), (.47, .31, .31), mats['carbon'], .043)
    for index, z in enumerate((.938, 1.006, 1.073, 1.139), 1):
        line(f'Central aft grille vane {index}', ((-2.585, -.102, z), (-2.585, .102, z)),
             .012, mats['graphite'])
    line('Central aft amber marker', ((-2.61, -.118, .88), (-2.61, .118, .88)), .017, amber)
    for s in SIDES:
        name = TAG[s]
        surface_line(hull, f'Hooked nose lamp {name}', FLANK[s],
                     ((2.95, .88), (2.23, 1.015), (1.89, 1.134), (2.06, .98), (2.43, .884)),
                     amber, .029, -.002)
        upper = wing(f'Main swept wing {name}', s, UPPER, mats['paint'], angular=True)
        surface_line(upper, f'Upper amber ribbon {name}', 'top',
                     ((-.13, s*1.20), (-.89, s*1.45), (-.98, s*2.05),
                      (-1.13, s*2.67), (-1.29, s*3.39)), amber, .027)
        for index, y in enumerate((2.45, 2.63, 2.81), 1):
            surface_line(upper, f'Wing slash lamp {name} {index}', 'top',
                         ((-.39-(y-2.45)*.92, s*y), (-.78-(y-2.45)*.60, s*(y+.12))), amber, .018)
        upper.done()
        wing(f'Raised outer armor {name}', s,
             ((1.85, .57, -.76, 1.285, .08), (2.17, .43, -.72, 1.27, .075),
              (2.63, .00, -.88, 1.17, .065), (3.06, -.56, -.99, 1.065, .053)),
             mats['carbon'], angular=True).done()
        lower = wing(f'Lower stabilizer {name}', s, LOWER, mats['carbon'], angular=True)
        surface_line(lower, f'Lower wing amber strip {name}', 'top',
                     ((-1.80, s*.82), (-1.94, s*1.26), (-2.27, s*1.94)), amber, .020)
        lower.done()
        rear_fin = fin(f'Swept dorsal fin {name}', s,
                       ((.36, -.79, -2.4, 1.36, .19), (.46, -1.18, -2.55, 1.63, .14),
                        (.61, -1.88, -2.78, 2.15, .052)), mats['paint'], angular=True)
        surface_line(rear_fin, f'Dorsal amber light {name}', FLANK[s],
                     ((-1.15, 1.54), (-1.60, 1.73), (-2.02, 2.067)), amber, .018)
        rear_fin.done()
        shape = ring_shape(square=(.40, .35), corner=.61)
        centre = (-.59, s*1.13, 1.045)
        turned(f'Engine pod casing {name}', centre, (-1, 0, 0),
               ((-1.02, .62), (-.84, .87), (-.48, 1), (.34, 1.03), (.74, .98),
                (.87, .89), (.85, .69), (.82, .10)), mats['graphite'], shape=shape, closed_ends=True)
        turned(f'Engine intake liner {name}', (.443, s*1.13, 1.048), (1, 0, 0),
               ((0, .67), (.014, .61), (-.033, .56), (-.035, .003)),
               mats['duct'], shape=shape, closed_ends=True)
        for index, z in enumerate((.942, 1.008, 1.074, 1.140), 1):
            line(f'Engine intake louver {name} {index}', ((.465, s*.96, z), (.465, s*1.30, z)),
                 .013, mats['titanium'])
        for index, z in enumerate((.92, 1.16), 1):
            box_jet(f'Stacked violet exhaust {name} {index}', (-1.43, s*1.13, z),
                    (.265, .103), mats, glow=violet, length=.27, corner=.64)
        for mount, x, y, z, radius in (('Upper', .32, .84, 1.30, .142), ('Lower', -1.48, .70, .83, .096)):
            turned(f'{mount} hinge sleeve {name}', (x, s*y, z), (0, s, 0),
                   ((-.09, radius*.87), (-.06, radius), (.06, radius), (.09, radius*.86)),
                   mats['titanium'], closed_ends=True)
            glow_ring(f'{mount} hinge amber band {name}', (x, s*(y+.014), z), radius, amber,
                      (0, s, 0), .012)
    hull.done(23)


if __name__ == '__main__':
    run('VYD Yangwang U9', 'byd/yangwang-u9-2024', 'VYD-Yangwang-U9-Aircraft.blend',
        build, (.45, 0, 1.49), ((-1.29, 3.51, .89), (-1.29, -3.51, .89)))
