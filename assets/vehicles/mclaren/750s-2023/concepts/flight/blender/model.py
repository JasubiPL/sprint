"""Build the orange Claren 750S aircraft with angular flow tunnels and drooped tips."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import SIDES, TAG, canopy, lamp, nozzle, palette, run
from aircraft_parts import fin, fuselage, surface_line, tunnel_wing, wing

BODY = ((3.32, .012, .83, .82, .81), (2.61, .23, 1.03, .91, .72),
        (1.84, .39, 1.21, .98, .68), (.81, .56, 1.44, 1.04, .66),
        (-.24, .67, 1.54, 1.08, .66), (-1.26, .67, 1.52, 1.07, .69),
        (-2.03, .59, 1.43, 1.04, .72), (-2.25, .52, 1.37, 1.03, .79))
GLASS = ((-1.91, .02, .008), (-1.52, .20, .08), (-.92, .34, .23),
         (-.24, .41, .30), (.54, .37, .26), (1.13, .24, .14), (1.57, .016, .008))
WING_EDGE = ((1.59, .28), (.67, .62), (.17, 1.41), (-1.10, 3.10), (-1.36, 3.48),
             (-2.18, 3.55), (-1.95, 2.89), (-1.60, 1.76), (-1.76, 1.22),
             (-2.35, .42), (-.64, .28))
TUNNEL_EDGE = ((.49, .87), (.12, 1.30), (-.55, 1.73), (-1.16, 1.78),
               (-.91, 1.10), (-.65, .79), (-.07, .78))
SECTION = ((.28, 1.05, .21), (.83, 1.09, .22), (1.45, 1.12, .20),
           (2.12, 1.04, .17), (3.08, .93, .12), (3.34, .80, .081), (3.58, .51, .048))


def build():
    mats = palette('Claren 750S | papaya metallic', (.78, .21, .020), .58, .31, .81)
    white = lamp('750S | white light blade', (.87, .94, 1), 2.75)
    hull = fuselage('Pointed papaya capsule', BODY, mats)
    canopy(hull, GLASS, mats, power=1.8).done()
    wing('Angular carbon tailplane', 1,
         ((-1.90, -2.85, -3.18, 2.26, .05), (-1.48, -2.72, -3.23, 2.27, .085),
          (0, -2.69, -3.26, 2.28, .082), (1.48, -2.72, -3.23, 2.27, .085),
          (1.90, -2.85, -3.18, 2.26, .05)), mats['carbon'], angular=True).done()
    for s in SIDES:
        name = TAG[s]
        wing_shape = tunnel_wing(f'Angular flow tunnel wing {name}', s, WING_EDGE, TUNNEL_EDGE,
                                 SECTION, mats, angular=True)
        wing_shape.done()
        fin(f'Tailplane strut {name}', s,
            ((.46, -1.55, -2.37, 1.30, .14), (.54, -2.07, -2.64, 1.75, .11),
             (.62, -2.75, -3.20, 2.28, .082)), mats['carbon'], angular=True).done()
        fin(f'Drooped tip trim {name}', s,
            ((3.25, -1.27, -2.06, .80, .074), (3.44, -1.43, -2.16, .64, .067),
             (3.57, -1.56, -2.20, .53, .032)), mats['carbon'], angular=True).done()
        nose_lamp = ((s*.15, .89), (s*.26, .936), (s*.34, 1.014))
        surface_line(hull, f'Headlight pocket {name}', 'front', nose_lamp,
                     mats['carbon'], .043, .008)
        surface_line(hull, f'Headlight blade {name}', 'front', nose_lamp,
                     white, .014, .046)
        nozzle(f'Close-set top exhaust {name}', (-2.05, s*.23, 1.49), .17, mats,
               length=.36, collar=mats['brass'])
    hull.done()


if __name__ == '__main__':
    run('Claren 750S', 'mclaren/750s-2023', 'Claren-750S-Aircraft.blend', build,
        (.15, 0, 1.41), ((-1.88, 3.57, .55), (-1.88, -3.57, .55)))
