"""Build the Arger Redeye aircraft in metres. Nose +X, left +Y, up +Z. Panels traced on blueprint.webp."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import SIDES, TAG, flake, lamp, line, material, palette, run
from aircraft_panels import exhaust, louvres, prism, shell, wing

BODY = """
L0  3.09 0    .93     # nose edge
H1  3.08 .275 .94
C1  2.80 0    1.13    # centre line
C2  1.45 0    1.56
C3  .40  0    1.72
C4  -.33 0    1.87
C5  -1.50 0   1.93
C6  -2.13 0   1.40
G1  2.80 .275 1.12    # dark hood edge
G2  1.70 .470 1.42
G3  1.00 .605 1.56
G4  -.20 .640 1.78
G5  -.33 .500 1.88
G6  -1.50 .480 1.91
G7  -2.13 .490 1.40
H2  2.93 .365 1.05    # headlight
H3  2.36 .715 1.14
H4  2.03 .790 1.00
H5  2.27 .745 .73
Z1  3.02 .300 .72
Z0  3.05 0    .72
K2  1.28 .755 1.44    # crease over the cheek
I1  .74  .905 1.53    # intake, clockwise from the inner top
I2  .42  1.215 1.52
I3  .18  1.350 1.28
I4  .66  1.215 .84
I5  1.02 1.015 .81
I6  1.06 .960 1.19
U1  -.25 .800 1.77    # upper deck
U2  -1.42 .785 1.80
T1  -2.12 .745 1.40
S1  -.10 1.225 1.62   # shoulder
S2  -.56 1.225 1.68
S3  -.86 .965 1.73
S4  -2.00 .990 1.36
O1  -.14 1.390 1.36   # flank
O2  -1.40 1.335 1.40
O3  -2.32 1.070 1.26
J1  -.12 1.345 .86
J2  -1.42 1.280 .86
J3  -2.30 1.010 .85
T2  -2.36 1.000 1.12  # tail panel
Z6  -2.38 .880 .69
T4  -2.38 0   .67
Z2  2.18 .710 .675    # belly
Z3  .90  .960 .655
Z4  -.15 1.190 .72
Z5  -1.45 1.130 .72
"""
CANOPY = """
K0  1.43 0    1.565
W1  .95  .27  1.655
W2  .33  .388 1.755
W3  -.35 .285 1.890
W4  -.84 .130 1.915
R1  .73  .058 1.815
R2  -.30 .072 1.985
R3  -.84 .085 1.990
Q1  .73  0    1.815
Q2  -.30 0    1.985
Q3  -.84 0    1.990
D3  -.84 0    1.85
D1  .33  0    1.60
"""
FIN = """
A1  -.82 0    1.90
A2  -.82 .125 1.90
B1  -1.16 0   2.19
B2  -1.16 .100 2.19
C1  -1.46 0   2.19
C2  -1.46 .100 2.19
D1  -1.58 0   1.97
D2  -1.58 .118 1.97
E1  -1.66 0   1.70
E2  -1.66 .140 1.70
F1  -.90 0    1.70
F2  -.90 .165 1.70
"""


def faces_from(rows):
    return [(m, f) for m, names in rows for f in names.split('|')]


def build():
    # The blueprint paints this aircraft deep blue; the road car is purple.
    M = palette('Arger | deep blue armor', (.024, .046, .36), .72, .32, .35)
    blue, dark = M['paint'], M['dark']
    deck = flake(material('Spine | matte graphite', (.034, .034, .040), .50, .45, .1), amount=.04)
    carbon = material('Lower armor | black', (.014, .014, .018), .45, .4, .2)
    white = lamp('White lamp', (.95, .97, 1), 3.2)
    steel = M['steel']
    glass = material('Canopy | flat armored panes', (.006, .009, .016), .10, .15, .4)
    pane = material('Canopy | bright centre pane', (.42, .45, .55), .14, .8, .4)
    M['graphite'] = material('Slats | black', (.020, .020, .024), .45, .4)
    hull = shell('Armored fuselage', BODY, faces_from((
        (blue, 'L0 H1 H2 G1 C1|G1 G2 K2 H3 H2|G2 G3 I1 K2|K2 I6 H4 H3|K2 I1 I6|H4 I6 I5 H5|G3 G4 U1 I1|I1 U1 S1 I2|G4 G5 U1|G5 G6 U2 U1|G6 G7 T1 U2'
               '|U1 S3 S2 S1|U1 U2 S3|U2 T1 S4 S3|S1 S2 O2 O1|S2 S3 S4 O3 O2|T1 T2 O3 S4|I2 S1 O1 I3|I3 O1 J1 I4|O3 T2 J3|O2 O3 J3 J2'),
        (deck, 'C1 G1 G2 C2|C2 G2 G3 C3|C3 G3 G4 C4|C4 G4 G5|C4 G5 G6 C5|C5 G6 G7 C6'),
        (dark, 'H1 Z1 H5 H4 H3 H2|I1 I2 I3 I4 I5 I6|L0 Z0 Z1 H1|C6 G7 T1 T2 Z6 T4'),
        (carbon, 'O1 O2 J2 J1|H5 I5 Z3 Z2|Z1 Z2 H5|I5 I4 Z3|I4 J1 Z4 Z3|J1 J2 Z5 Z4|J2 J3 Z6 Z5|T2 Z6 J3|Z0 T4 Z6 Z5 Z4 Z3 Z2 Z1'))), .011)
    hood = np.array(((1.70, -.225), (2.28, -.185), (2.28, .185), (1.70, .225)))
    louvres(hull, 'Hood intake', 'top', hood, [((x, -w), (x, w)) for x, w in ((1.77, .21), (1.87, .20), (1.97, .195), (2.07, .19), (2.17, .185))], M, .055, .018)
    lip = np.array(((-.29, .745), (.29, .745), (.28, .80), (-.28, .80)))
    hull.paint(hull.region('front', lip), blue)
    for s in SIDES:
        t, k = TAG[s], np.array((s, 1))
        # C-shaped headlamp
        c = [(.33, 1.005), (.80, 1.055), (.915, .975), (.80, .835), (.35, .795)]
        i = [(.355, .835), (.775, .875), (.855, .965), (.775, 1.005), (.325, .965)]
        lens = hull.region('front', np.array(c+i)*k*(.96, 1))
        hull.move(lens, dark, white, -.006)
        mouth = np.array(((.905, 1.51), (1.205, 1.505), (1.330, 1.28), (1.200, .865), (1.035, .845), (1.145, 1.17)))
        a, b, d = np.array(((.74, .905, 1.53), (.18, 1.35, 1.28), (.66, 1.215, .84)))
        n = np.cross(b-a, d-a)
        plane = lambda y, z, q: (a[0]-((y-a[1])*n[1]+(z-a[2])*n[2])/n[0]+q, y*s, z)
        rim = np.array(((.74, .905, 1.545), (.415, 1.225, 1.532), (.168, 1.362, 1.28), (.655, 1.227, .835)))
        faces = [f for f in hull.bm.faces if f.material_index == hull.slot(dark) and .15 < f.calc_center_median().x < 1.05 and f.calc_center_median().y*s > .9 and f.calc_center_median().z > .8]
        hull.move(faces, dark, M['duct'], .10)
        line('Intake border '+t, [tuple(p*(1, s, 1)) for p in np.concatenate([np.linspace(p, q, 5) for p, q in zip(rim, rim[1:])])], .0095, steel)
        for j, y in enumerate((.97, 1.045, 1.12, 1.195, 1.265)):
            line(f'Intake chevron {t}{j}', [plane(y-.10, 1.49, -.035), plane(y+.03, 1.21, -.035), plane(y-.07+.02*j, .88, -.035)], .015, M['graphite'])
        # vent behind the shoulder and panel gaps
        vent = np.array(((-.96, .90), (-1.86, .955), (-1.52, .805), (-1.12, .81)))
        hull.move(hull.region('top', vent*(1, s)), dark, M['duct'], .05)
        for p, q in (((-1.06, .50), (-1.06, .78)), ((-1.55, .50), (-1.55, .77)), ((0, .84), (.02, 1.22)), ((.9, .16), (.55, .62)), ((-.62, .53), (-.60, .78))):
            hull.seam('top', np.linspace(p, q, 5)*(1, s), M['seam'], .008, .006)
        view = 'left' if s > 0 else 'right'
        for p, q in (((1.75, .70), (1.32, 1.05)), ((1.62, .70), (1.18, 1.05)), ((-.38, .75), (-.50, 1.55))):
            hull.seam(view, np.linspace(p, q, 7), M['seam'], .009, .007)
        for p, q in (((.12, 1.42), (.10, 1.86)), ((.30, 1.66), (.70, 1.66))):
            hull.seam('rear', np.linspace(p, q, 7)*k, M['seam'], .008, .006)
        exhaust('Exhaust '+t, (-2.32, s*.505, .895), (.345, .195), M, .46, .32, steel, shell_mat=carbon)
        w = wing('Stub wing '+t, (((-.04, s*1.24, 1.275), (-1.385, s*1.20, 1.275), .175, .165), ((-.77, s*2.29, 1.215), (-1.385, s*2.29, 1.215), .115, .105)), blue, carbon, profile=((0, .1), (.10, .7), (.36, 1), (.86, .9), (1, .35)))
        for p, q in (((-.78, 1.60), (-1.38, 1.60)), ((-.95, 2.27), (-.72, 1.34))):
            w.seam('top', np.linspace(p, q, 6)*(1, s), M['seam'], .008, .005)
        w.done(20)
        inner = [(-.585, 1.07), (-.585, 1.38), (-.72, 1.565), (-1.50, 1.565), (-1.50, 1.07), (-1.44, 1.0), (-.65, 1.0)]
        outer = [(-.60, 1.09), (-.60, 1.33), (-.74, 1.47), (-1.485, 1.47), (-1.485, 1.09), (-1.43, 1.045), (-.66, 1.045)]
        row = lambda p, y: [(x, s*y, z) for x, z in p]
        plate = prism('Wingtip plate '+t, row(inner, 2.275), row(inner, 2.35), blue, .010)
        plate.done(20)
        plate = prism('Wingtip face '+t, row(inner, 2.35), row(outer, 2.45), blue, .010)
        plate.move(plate.region(view, ((-.88, 1.085), (-.88, 1.125), (-1.26, 1.125), (-1.26, 1.085))), dark, white, .004)
        plate.move(plate.region('top', np.array(((-.80, 2.375), (-.80, 2.40), (-1.30, 2.40), (-1.30, 2.375)))*(1, s)), dark, white, .004)
        plate.done(20)
        for x, d in ((-.585, 1), (-1.50, -1)):
            line(f'Wingtip lamp {t}{d}', [(x+d*.004, s*2.385, 1.095), (x+d*.004, s*2.385, 1.205)], .013, white)
    bar = np.array(((-.635, 1.205), (-.665, 1.235), (-.635, 1.265), (.635, 1.265), (.665, 1.235), (.635, 1.205)))
    hull.move(hull.region('rear', bar), dark, M['red'], -.012)
    hull.done(18)
    shell('Faceted canopy', CANOPY, faces_from((
        (glass, 'K0 W1 R1|W1 W2 R1|W2 W3 R2 R1|W3 W4 R3 R2|W4 D3 Q3 R3|K0 D1 W1|D1 W2 W1|D1 D3 W4 W3 W2'), (pane, 'K0 R1 Q1|Q1 R1 R2 Q2|Q2 R2 R3 Q3'))), .006, 4).done(16)
    fin = shell('Dorsal scoop', FIN, faces_from(((blue, 'A1 A2 B2 B1|B1 B2 C2 C1|A2 F2 E2 D2 C2 B2|C1 C2 D2 D1|D1 D2 E2 E1|F1 F2 A2 A1|F1 E1 E2 F2'),)), .008)
    fin.move(fin.region('rear', ((-.085, 1.74), (-.075, 1.90), (.075, 1.90), (.085, 1.74))), dark, M['duct'], .05)
    fin.done(18)


if __name__ == '__main__':
    run('Arger Redeye', 'dodge/charger-srt-hellcat-redeye-2023', 'Arger-Redeye-Aircraft.blend',
        build, (.10, 0, 1.45), ((-1.1, 2.45, 1.25), (-1.1, -2.45, 1.25)))
