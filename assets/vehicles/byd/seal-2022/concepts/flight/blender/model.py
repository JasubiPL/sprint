"""Build the VYD Seal aircraft with a split tail and two above-wing pods."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import SIDES, TAG, canopy, glow_ring, lamp, line, nozzle, palette, run, shader, turned
from aircraft_parts import fin, fuselage, surface_line, wing

BODY = ((3.04, .035, .97, .92, .89), (2.82, .23, 1.16, 1.04, .77),
        (2.31, .40, 1.35, 1.09, .68), (1.42, .50, 1.54, 1.12, .64),
        (.37, .55, 1.62, 1.12, .64), (-.58, .50, 1.44, 1.08, .66),
        (-1.37, .41, 1.24, 1.04, .76), (-2.15, .20, 1.07, .97, .87),
        (-2.43, .055, .99, .95, .90))
GLASS = ((-.94, .015, .008), (-.59, .22, .068), (-.12, .33, .155),
         (.54, .38, .24), (1.24, .36, .22), (1.93, .25, .144), (2.57, .04, .015))
WING = ((.42, 1.06, -1.19, 1.05, .26), (.81, .85, -1.27, 1.05, .25),
        (1.36, .58, -1.08, 1.04, .20), (2.45, .16, -.88, 1.02, .16),
        (3.42, -.20, -.72, 1.02, .11))


def build():
    mats = palette('Seal | blue black alloy', (.018, .035, .046), .72, .34, .74)
    shader(mats['graphite'])['Metallic'].default_value = .33
    cyan = lamp('Seal | turquoise running lights', (.018, .74, .95), 3.1)
    white = lamp('Seal | ice blue nose lights', (.22, .82, 1), 3.2)
    hull = fuselage('Seal continuous centre fuselage', BODY, mats)
    canopy(hull, GLASS, mats, power=1.9).done()
    for s in SIDES:
        name = TAG[s]
        surface_line(hull, f'Turquoise canopy shoulder {name}', 'top',
                     ((2.70, s*.18), (2.10, s*.32), (1.20, s*.46), (.18, s*.48),
                      (-.85, s*.36), (-1.66, s*.24), (-2.24, s*.08)), cyan, .009)
        surface_line(hull, f'Nose light blade {name}', 'top',
                     ((2.90, s*.08), (2.80, s*.171), (2.61, s*.25)), white, .013)
        blade = wing(f'Straight segmented wing {name}', s, WING, mats['graphite'], angular=True)
        path = ((-.78, s*.54), (-.77, s*1.20), (-.38, s*1.51), (-.44, s*3.35))
        surface_line(blade, f'Wing running light {name}', 'top', path, cyan, .024, .004)
        blade.seam('top', ((-.94, s*.67), (-.92, s*1.8), (-.63, s*3.32)), mats['seam'], .010)
        blade.seam('top', ((-.08, s*.72), (-.03, s*1.66), (-.21, s*3.28)), mats['seam'], .011)
        blade.done()
        fin(f'Wingtip shoe {name}', s,
            ((3.38, -.19, -.74, .91, .14), (3.4, -.16, -.77, 1.145, .13)),
            mats['dark'], angular=True).done()
        line(f'Turquoise tip wrap {name}', ((-.40, s*3.469, .93), (-.40, s*3.469, 1.13)), .018, cyan)
        tail = fin(f'Butterfly tail {name}', s,
                   ((.22, -1.34, -2.32, 1.01, .15), (.56, -1.78, -2.69, 1.38, .12),
                    (.96, -2.45, -2.96, 1.86, .092), (1.03, -2.66, -2.99, 1.92, .054)),
                   mats['paint'], angular=True)
        surface_line(tail, f'Tail cyan stripe {name}', 'top',
                     ((-1.66, s*.31), (-2.02, s*.59), (-2.58, s*.94)), cyan, .013)
        surface_line(tail, f'Tail red marker {name}', 'top',
                     ((-2.70, s*.99), (-2.95, s*1.02)), mats['red'], .012)
        tail.done()
        fin(f'Pod pylon {name}', s,
            ((1.17, .22, -.48, 1.03, .22), (1.19, .02, -.50, 1.62, .17)),
            mats['graphite'], angular=True).done()
        at = (-.17, s*1.20, 1.75)
        turned(f'Raised pod nacelle {name}', at, (1, 0, 0),
               ((-.62, .19), (-.52, .235), (-.32, .27), (.27, .265), (.48, .232),
                (.53, .213), (.53, .197), (.38, .182), (.25, .176)),
               mats['paint'])
        turned(f'Black intake interior {name}', at, (1, 0, 0),
               ((.47, .178), (.29, .158), (.24, .135), (.24, .001)), mats['duct'])
        glow_ring(f'Turquoise front halo {name}', (.401, s*1.20, 1.75), .192, cyan,
                  (1, 0, 0), .016, mats['dark'])
        for index, x in enumerate((-.15, -.05, .05), 1):
            line(f'Pod side light {name} {index}', ((x, s*1.437, 1.861), (x+.018, s*1.41, 1.91)),
                 .013, cyan)
        nozzle(f'Pod exhaust {name}', (-.72, s*1.20, 1.75), .181, mats,
               length=.19)
        glow_ring(f'Turquoise exhaust ring {name}', (-.911, s*1.20, 1.75), .143, cyan,
                  (-1, 0, 0), .014, mats['duct'])
    hull.done()


if __name__ == '__main__':
    run('VYD Seal', 'byd/seal-2022', 'VYD-Seal-Aircraft.blend', build,
        (.81, 0, 1.45), ((-.44, 3.45, 1.03), (-.44, -3.45, 1.03)))
