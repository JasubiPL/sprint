"""Build the MUST DH 2026 aircraft in metres. Nose +X, left +Y, up +Z. Panels traced on blueprint.webp."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import SIDES, TAG, canopy, flake, lamp, line, material, palette, run, trace
from aircraft_panels import blade, exhaust, honeycomb, lit_frame, louvres, prism, shell, wing
from badge import shield

POINTS = """
N   3.10  0     .81  # nose
C0  2.45  0     1.02  # centre line
C1  2.00  0     1.145
C2  1.45  0     1.265
C3  .92   0     1.35
C4  .35  0    1.41
C5  -.50 0    1.49
C6  -1.55 0   1.47
C7  -2.42 0     1.27
D1  2.00  .125  1.14  # dark hood panel
D2  1.45  .235  1.26
G0  2.72  .085  .90  # edge of the grey spine
G1  2.00  .262  1.085
G2  1.45  .405  1.23
G3  .92   .515  1.36
G4  .35  .565 1.455
G5  -.50 .525 1.515
G6  -1.55 .42 1.475
G7  -2.42 .40   1.27
H1  2.00  .385  1.0  # crease above the headlight
H2  1.48 .520 1.135
I2  .92  .690 1.375   # intake, inner top
I1  1.20 .800 .815    # intake, inner bottom
I3  .50  1.045 1.40   # outer top
J   .60   1.115 1.14  # outer middle
I4  .92   1.045 .87  # outer bottom
T1  .28  .800 1.535   # shoulder plateau
T2  -.60 .880 1.545
T3  -1.55 .760 1.480
T4  -2.40 .74   1.255
O2  -.05  1.165 1.375  # outer edge of the deck
O3  -1.28 1.145 1.27
O4  -2.18 .905  1.185
E1  2.00  .487  .84  # lower edge of the nose
E2  1.48  .712  .82
M2  -.05  1.225 1.12
M3  -1.30 1.175 1.06
M4  -2.20 .945  1.03
M5  -2.60 .845  1.09
L3  -.20 1.130 .85
L4  -1.45 1.09  .80
L5  -2.30 .87   .76
B0  2.30  .10   .725
B1  1.48  .42   .72
B2  .70   .80   .755
B3  -.45  .90   .70
B4  -1.80 .86   .67
B5  -2.64 .76   .675
C8  -2.645 0   .955    # foot of the sloped tail panel
T8  -2.645 .78 .955
K0  2.30 0    .73
K1  1.48 0    .655
K2  .70  0    .642
K3  -.45 0    .64
K4  -1.80 0   .655
K5  -2.64 0     .665
"""
GLASS = ((-1.60, .012, .004), (-1.30, .125, .04), (-1.0, .235, .10), (-.6, .355, .19), (-.2, .42, .265), (.1, .405, .295), (.4, .335, .27),
         (.7, .225, .19), (.95, .105, .085), (1.10, .012, .008))


def tail(y, z, d=.004):
    """Point on the sloped tail panel, d metres outside."""
    return (-2.42-(1.27-z)*.714-d, y, z+d*.6)


def build():
    M = palette('MUST | deep blue pearl', (.014, .034, .33), .82, .27, .55)
    white = lamp('White headlamp strip', (.90, .95, 1), 3.0)
    blue, dark = M['paint'], M['carbon']
    grey = flake(material('Spine | gunmetal', (.105, .108, .118), .36, .72, .3), amount=.03)
    slate = flake(material('Hood panel | dark gunmetal', (.040, .042, .050), .40, .6, .25), amount=.03)
    M['graphite'] = slate
    faces = [
        (grey, 'N G0 C0'), (grey, 'G0 G1 D1 C0'), (slate, 'C0 D1 C1'), (slate, 'C1 D1 D2 C2'), (grey, 'D1 G1 G2 D2'), (grey, 'C2 D2 G2 G3 C3'),
        (grey, 'C3 G3 G4 C4'), (grey, 'C4 G4 G5 C5'), (grey, 'C5 G5 G6 C6'), (slate, 'C6 G6 G7 C7'),
        (blue, 'N H1 G1 G0'), (blue, 'G1 H1 H2 G2'), (blue, 'G2 H2 I2 G3'), (blue, 'G3 I2 T1 G4'), (blue, 'I2 I3 T1'), (blue, 'G4 T1 T2 G5'),
        (blue, 'T1 I3 O2 T2'), (blue, 'G5 T2 T3 G6'), (blue, 'T2 O2 O3 T3'), (blue, 'G6 T3 T4 G7'), (blue, 'T3 O3 O4 T4'),
        (blue, 'N E1 H1'), (blue, 'H1 E1 E2 H2'), (blue, 'H2 E2 I1 I2'), (dark, 'I1 I4 J I3 I2'),
        (blue, 'I3 J M2 O2'), (dark, 'J I4 L3 M2'), (blue, 'O2 M2 M3 O3'), (dark, 'M2 L3 L4 M3'), (blue, 'O3 M3 M4 O4'), (dark, 'M3 L4 L5 M4'),
        (blue, 'O4 M4 M5 T4'), (dark, 'M4 L5 B5 M5'),
        (dark, 'N B0 E1'), (dark, 'N K0 B0'), (dark, 'E1 B0 B1 E2'), (dark, 'E2 B1 B2 I4 I1'), (dark, 'I4 B2 B3 L3'), (dark, 'L3 B3 B4 L4'), (dark, 'L4 B4 B5 L5'),
        (dark, 'K0 K1 B1 B0'), (dark, 'K1 K2 B2 B1'), (dark, 'K2 K3 B3 B2'), (dark, 'K3 K4 B4 B3'), (dark, 'K4 K5 B5 B4'),
        (dark, 'C7 G7 T4 M5 T8 C8'), (dark, 'C8 T8 B5 K5'), (dark, 'M5 B5 T8'),
    ]
    hull = shell('Faceted fuselage', POINTS, faces, .009)
    hood = np.array(((1.49, -.20), (1.96, -.115), (1.96, .115), (1.49, .20)))
    louvres(hull, 'Cowl intake', 'top', hood, [((x, -w), (x, w)) for x, w in ((1.55, .185), (1.63, .17), (1.71, .155), (1.79, .14), (1.87, .125))], M, .05, .013)
    for s in SIDES:
        t = TAG[s]
        k = np.array((s, 1))
        # Headlight: white frame around a dark centre
        eye = np.array(((.100, .760), (.665, 1.035), (.605, .835)))
        hull.paint(hull.region('front', eye*k), white)
        hull.paint(hull.region('front', np.array(((.265, .818), (.600, .975), (.555, .855)))*k), M['dark'])
        mouth = np.array(((.835, .855), (1.020, .892), (1.115, 1.14), (1.025, 1.365), (.765, 1.345)))
        bars = [((y, .875+.02*i), (y-.05, 1.33)) for i, y in enumerate((.885, .935, .985, 1.035))]
        # the border lies on the plane of the opening, so it never jumps to the nose in front of it
        a, b, c = np.array(((.92, .690, 1.375), (.50, 1.045, 1.40), (.92, 1.045, .87)))
        n = np.cross(b-a, c-a)
        path = np.concatenate([np.linspace(p, q, 12, endpoint=False) for p, q in zip(mouth, np.roll(mouth, -1, 0))])
        depth = a[0]-((path[:, 0]-a[1])*n[1]+(path[:, 1]-a[2])*n[2])/n[0]
        border = np.stack([depth+.012, path[:, 0]*s, path[:, 1]], 1)
        louvres(hull, 'Shoulder intake '+t, 'front', mouth*k, [(np.array(a)*k, np.array(b)*k) for a, b in bars], M, .09, .016)
        line('Shoulder intake border '+t, [tuple(p) for p in border], .0085, white, closed=True)
        for a, b in (((.35, .57), (-.05, 1.18)), ((-.60, .88), (-1.28, 1.16)), ((-1.0, .47), (-1.9, .72))):
            hull.seam('top', np.linspace(a, b, 6)*(1, s), M['seam'], .005, .004)
        for y in (.49, .60, .71):
            hull.move(hull.region('rear', np.array(((y-.022, .985), (y+.022, .985), (y+.022, 1.175), (y-.022, 1.175)))*k), M['dark'], M['red'], .006)
        honeycomb('Grille mesh '+t, tail, np.array(((.10, .985), (.40, .985), (.44, 1.08), (.40, 1.22), (.10, 1.22)))*k, M['steel'], .042, .0022)
        exhaust('Exhaust '+t, (-2.60, s*.405, .815), (.295, .108), M, .26, .5, white)
        w = wing('Swept main wing '+t, (((.42, s*1.00, 1.20), (-1.26, s*1.00, 1.20), .19, .14), ((-.06, s*1.28, 1.195), (-1.32, s*1.18, 1.19), .165, .125),
                                       ((-1.32, s*2.25, 1.125), (-1.90, s*2.25, 1.125), .065, .055)), blue, dark)
        w.done(22)
        wall = lambda z, q: [(-1.125+q, s*2.235, z), (-1.46+q*.6, s*(2.40-q*.3), z), (-2.195-q*.3, s*(2.40-q*.3), z), (-2.045, s*2.225, z)]
        pod = prism('Wingtip pod '+t, wall(1.045, -.03), wall(1.205, 0), M['graphite'], .010)
        pod.move(pod.region('top', np.array(((-1.42, 2.295), (-1.52, 2.345), (-2.02, 2.345), (-1.95, 2.295)))*(1, s)), M['dark'], white, .004)
        for view, box in (('left' if s > 0 else 'right', ((-1.54, 1.10), (-1.54, 1.145), (-2.10, 1.145), (-2.10, 1.10))),
                          ('front', ((s*2.262, 1.10), (s*2.375, 1.10), (s*2.375, 1.15), (s*2.262, 1.15))), ('rear', ((s*2.262, 1.10), (s*2.375, 1.10), (s*2.375, 1.15), (s*2.262, 1.15)))):
            pod.move(pod.region(view, box), M['dark'], white, .004)
        pod.done(22)
        blade('Canted tail fin '+t, ((-.70, s*.555, 1.475), (-2.20, s*1.065, 1.96), (-2.68, s*1.115, 1.965), (-2.32, s*.90, 1.60), (-1.82, s*.62, 1.36)), .075, blue,
              core=((-1.05, s*.665, 1.52), (-2.20, s*1.035, 1.91), (-2.50, s*1.065, 1.91), (-2.17, s*.875, 1.62), (-1.78, s*.66, 1.42))).done(22)
    hull.shot()
    canopy(hull, GLASS, M, power=1.9).done()
    shield('Rear JasubiP shield', lambda y, z, d: tail(y, z, d), (0, 1.115), .165, 1, M['dark'], white, M['titanium'], .002)
    hull.done(20)


if __name__ == '__main__':
    run('MUST DH 2026', 'ford/mustang-dark-horse-sc-2026', 'MUST-DH-2026-Aircraft.blend',
        build, (.40, 0, 1.37), ((-1.73, 2.40, 1.12), (-1.73, -2.40, 1.12)))
