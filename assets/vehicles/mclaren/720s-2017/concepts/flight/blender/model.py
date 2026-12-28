"""Build the silver Claren 720S aircraft with open sculpted wing tunnels."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import SIDES, TAG, canopy, lamp, nozzle, palette, run
from aircraft_parts import fin, fuselage, surface_line, tunnel_wing, wing

BODY = ((2.93, .025, .86, .85, .83), (2.69, .20, 1.02, .93, .76),
        (2.19, .38, 1.20, .98, .70), (1.16, .52, 1.43, 1.03, .67),
        (.10, .64, 1.52, 1.07, .67), (-.82, .67, 1.55, 1.06, .68),
        (-1.72, .63, 1.51, 1.04, .71), (-2.08, .56, 1.46, 1.05, .76))
GLASS = ((-1.60, .018, .008), (-1.22, .22, .15), (-.67, .32, .28),
         (.07, .39, .29), (.66, .37, .22), (1.21, .26, .13), (1.72, .02, .008))
WING_EDGE = ((1.71, .27), (.82, .68), (.54, 1.18), (.20, 2.28), (-.20, 3.27),
             (-.62, 3.43), (-1.04, 3.39), (-.90, 2.64), (-1.25, 1.53),
             (-1.73, .97), (-2.17, .39), (-.52, .28))
TUNNEL_EDGE = ((.70, 1.01), (.59, 1.34), (.30, 1.72), (-.13, 1.88),
               (-.56, 1.74), (-.91, 1.43), (-1.15, 1.06), (-1.04, .84),
               (-.59, .77), (.00, .79), (.44, .83))
SECTION = ((.28, 1.07, .21), (.83, 1.14, .21), (1.33, 1.18, .18),
           (1.96, 1.13, .20), (2.75, 1.02, .13), (3.12, .94, .087), (3.46, .57, .048))


def build():
    mats = palette('Claren 720S | light silver', (.37, .42, .50), .77, .30, .79)
    white = lamp('720S | recessed white blade', (.86, .94, 1), 2.65)
    hull = fuselage('Central silver capsule', BODY, mats)
    canopy(hull, GLASS, mats, power=1.8).done()
    wing('Continuous carbon tailplane', 1,
         ((-1.91, -2.68, -2.97, 2.23, .045), (-1.57, -2.61, -3.02, 2.25, .077),
          (0, -2.56, -3.06, 2.26, .091), (1.57, -2.61, -3.02, 2.25, .077),
          (1.91, -2.68, -2.97, 2.23, .045)), mats['carbon']).done()
    for s in SIDES:
        name = TAG[s]
        tunnel_wing(f'Curved through-tunnel wing {name}', s, WING_EDGE, TUNNEL_EDGE, SECTION, mats).done()
        fin(f'Carbon tail pillar {name}', s,
            ((.47, -1.18, -2.15, 1.35, .12), (.57, -1.54, -2.46, 1.67, .105),
             (.65, -2.59, -3.01, 2.27, .073)), mats['carbon']).done()
        nose_lamp = ((s*.15, .89), (s*.26, .936), (s*.34, 1.014))
        surface_line(hull, f'Headlight pocket {name}', 'front', nose_lamp,
                     mats['carbon'], .043, .008)
        surface_line(hull, f'Headlight blade {name}', 'front', nose_lamp,
                     white, .014, .046)
        nozzle(f'High circular exhaust {name}', (-1.94, s*.235, 1.53), .188, mats,
               length=.35, collar=mats['brass'])
    hull.done()


if __name__ == '__main__':
    run('Claren 720S', 'mclaren/720s-2017', 'Claren-720S-Aircraft.blend', build,
        (.30, 0, 1.38), ((-.60, 3.43, .59), (-.60, -3.43, .59)))
