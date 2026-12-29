"""Build the Maro ZL1 1LE aircraft in metres. Nose +X, left +Y, up +Z. Panels traced on blueprint.webp."""
import sys
from math import pi
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
import bpy
from aircraft import SIDES, TAG, ellipse, flake, glow_ring, lamp, material, palette, run, turned
from aircraft_panels import fan, honeycomb, prism, rod, shell

BODY = """
M0  3.10 0    1.00    # front edge
M1  3.10 .21  1.00
M2  2.76 .80  .97
M3  2.20 1.17 1.13
N0  3.02 0    1.06    # hood
N1  3.02 .235 1.06
P2  2.42 .345 1.28
P3  2.02 .680 1.40
P4  2.25 1.05 1.22    # light cheeks
P5  1.68 1.00 1.47
P6  1.07 .800 1.66
P7  1.22 1.12 1.56
P8  .88  1.43 1.58
P9  .46   1.11  1.86
W0  2.00 0    1.45    # canopy
W1  2.00 .22  1.45
Y1  1.27  .52   1.70
Y2  .33   .60   1.91
R0  1.03  0     2.10
R1  1.03  .24   2.10
R2  -.36  .24   2.07
R3  -.36  0     2.07
D1  -.26  .870  1.96   # rear deck
D2  .32   .760  1.93
S5  -.28  1.50  1.90
E0  -.57  0     1.86
E1  -.57  .20   1.87
E2  -.57  .58   1.90
F0  -.60 0    1.55
F1  -.60 .58  1.55
F2  -.57 1.20 1.52
S1  1.00 1.50 1.33    # flanks
S2  1.15 1.30 .80
S3  -.35 1.46 1.30
S4  -.35 1.28 .78
B0  2.90 0    .66     # belly
B1  2.90 .20  .66
B2  2.55 .80  .66
B3  2.15 .92  .69
X0  -.57  0     .69
X3  -.57  1.00  .69
X4  -.57 1.28 1.34
"""
BOOM = """
A1  -.15  .560  1.86
A3  -.15  .930  1.90
A2  -.15  1.55  1.84
J1  -.25  .560  1.46
J2  -.25  1.49  1.46
T1  -1.62 .70   2.42
T3  -1.62 .90 2.44
T2  -1.62 1.36  2.42
U1  -1.92 .77 2.88
U2  -1.92 1.31 2.88
V1  -2.10 .77 2.88
V2  -2.10 1.31 2.88
K1  -2.12 .72 2.04
K2  -2.12 1.37 2.04
"""
ARM = """
a0  1.02 1.30 1.47
a1  .86  1.30 1.74
a2  .46  1.30 1.93
a3  -.10 1.30 1.91
a4  -.32 1.30 1.62
a5  -.10 1.30 1.18
a6  .75  1.30 1.13
b0  .80  2.18 1.56
b1  .70  2.18 1.75
b2  .46  2.18 1.87
b3  .11  2.18 1.85
b4  .00  2.18 1.62
b5  .12  2.18 1.40
b6  .65  2.18 1.37
"""
# Upright nacelle: fan deck in front, sloped lamp panel behind it.
NACELLE = """
A1  1.38 2.62 1.90
A2  1.38 3.30 1.90
A3  1.10 3.50 1.90
A4  .72  3.50 1.90
A5  .40  3.30 1.90
A6  .40  2.68 1.90
A7  .62  2.48 1.90
A8  1.10 2.48 1.90
H1  -.42 2.70 2.49
H2  -.42 3.28 2.49
U1  1.46 2.62 1.63
U2  1.46 3.30 1.63
U3  1.07 3.64 1.63
U4  -.10  3.655 1.93
U5  -.63  3.25  2.02
U6  -.63  2.70  2.02
U7  -.30  2.38  1.93
U8  1.07  2.36  1.63
V1  1.44 2.64 1.18
V2  1.44 3.30 1.18
V3  1.05 3.63 1.12
V4  -.10 3.645 1.12
V5  -.61 3.21 1.18
V6  -.61 2.69 1.18
V7  -.30  2.38  1.10
V8  1.05  2.38  1.10
B1  1.16 2.70 .74
B2  1.16 3.34 .74
B3  .92  3.38 .74
B4  .00  3.38 .74
B5  -.34 3.30 .74
B6  -.34 2.72 .74
B7  .00  2.68 .74
B8  .92  2.68 .74
"""


def faces_from(rows):
    return [(m, f) for m, names in rows for f in names.split('|')]


def build():
    M = palette('Silver titanium | brushed panels', (.56, .56, .61), .72, .34, .2)
    light = M['paint']
    dark = flake(material('Panels | dark slate', (.026, .027, .034), .44, .35, .12), amount=.04)
    black = M['dark']
    white, amber = lamp('White lamp', (.95, .97, 1), 3.0), lamp('Joint ring | amber', (1, .42, .05), .9)
    red = M['red']
    glass = material('Canopy | flat armored panes', (.006, .009, .016), .10, .15, .4)
    M['titanium'] = material('Rotor | dark alloy', (.10, .10, .11), .30, .9)

    hull = shell('Armored fuselage', BODY, faces_from((
        (dark, 'N0 N1 P2 W1 W0|P2 P3 W1|P3 P6 Y1 W1|Y1 P6 D2 Y2|P6 P9 D2|D2 P9 S5 D1|R0 R1 R2 R3|R3 R2 E1 E0|P9 P8 S1 S3 S5|E2 D1 S5 F2 F1|S5 S3 X4 F2'),
        (glass, 'W0 W1 R1 R0|W1 Y1 R1|Y1 Y2 R2 R1'),
        (light, 'Y2 D2 D1|Y2 D1 E1 R2|E1 D1 E2|E0 E1 E2 F1 F0|N1 P4 P2|P2 P4 P5 P3|P3 P5 P6|P5 P7 P6|P7 P8 P9 P6|P5 S1 P8 P7|P4 M3 S1 P5|M3 S1 S2 B3'),
        (black, 'N0 M0 M1 N1|N1 M1 M2 M3 P4|M0 M1 B1 B0|M1 M2 B2 B1|M2 M3 B3 B2|S1 S3 S4 S2|S3 S4 X3 X4|F0 F1 F2 X4 X3 X0|B0 B1 B2 X3 X0|B2 B3 S2 S4 X3'))), .010)
    for s in SIDES:
        k = np.array((s, 1))
        for poly in (((.45, 1.045), (1.09, 1.145), (1.05, 1.095), (.47, 1.005)), ((.58, .725), (.78, .725), (.805, .785), (.61, .785))):
            hull.move(hull.region('front', np.array(poly)*k), M['dark'], white, .004)
        hull.paint(hull.region('front', np.array(((.42, .965), (1.02, 1.05), (.99, 1.03), (.40, .945)))*k), M['steel'])
        view = 'left' if s > 0 else 'right'
        scoop = np.array(((1.98, .775), (1.66, 1.075), (1.10, 1.23), (1.30, .855)))
        hull.move(hull.region(view, scoop), M['dark'], M['duct'], .045)
        for poly in (((.83, 1.27), (1.07, 1.27), (1.07, 1.33), (.83, 1.33)), ((.65, .76), (.86, .76), (.86, .815), (.65, .815))):
            hull.move(hull.region('rear', np.array(poly)*k), M['dark'], white, .004)
        # Panel gaps
        for a, b in (((2.50, 0), (2.50, .32)), ((1.58, .62), (1.62, .98)), ((1.35, .42), (1.30, .75)), ((-.05, .72), (-.05, 1.48)), ((.33, .80), (.40, 1.10))):
            hull.seam('top', np.linspace(a, b, 5)*(1, s), M['seam'], .007, .005)
        hull.seam('rear', np.linspace((.50, 1.50), (.50, .70), 5)*k, M['seam'], .008, .006)
        hull.seam('rear', np.linspace((.52, 1.10), (1.18, 1.10), 5)*k, M['seam'], .008, .006)
    hull.region('top', ((.45, -.11), (.45, .11), (.72, .11), (.72, -.11)))
    hull.move(hull.region('top', ((.45, -.11), (.45, .11), (.72, .11), (.72, -.11))), M['dark'], dark, .012)
    hull.done(18)

    boom = shell('Tail booms', BOOM, faces_from((
        (dark, 'A1 A3 T3 T1|A1 T1 K1 J1|T1 U1 V1 K1|J2 K2 T2 A2|K2 V2 U2 T2|A1 A2 J2 J1|U1 U2 V2 V1|T1 T3 T2 U2 U1'), (light, 'A3 A2 T2 T3'), (black, 'V1 V2 K2 K1|J1 K1 K2 J2'))), .010)
    for s in SIDES:
        k = np.array((s, 1))
        for z in (2.66, 2.75):
            boom.move(boom.region('front', np.array(((.86, z-.014), (1.22, z-.014), (1.22, z+.014), (.86, z+.014)))*k), M['dark'], red, .004)
        for z in (2.58, 2.67):
            boom.move(boom.region('rear', np.array(((.86, z-.014), (1.24, z-.014), (1.24, z+.014), (.86, z+.014)))*k), M['dark'], red, .004)
            boom.move(boom.region('left' if s > 0 else 'right', ((-1.90, z+.03), (-2.06, z+.03), (-2.06, z+.055), (-1.90, z+.055))), M['dark'], red, .004)
        for x in (-.62, -1.28):
            boom.seam('top', np.linspace((x, .72), (x, 1.44), 6)*(1, s), M['seam'], .007, .005)
    boom.done(18)
    plan = [(-1.94, -1.32), (-1.94, 1.32), (-2.10, 1.60), (-2.19, 1.60), (-2.295, 1.34), (-2.295, -1.34), (-2.19, -1.60), (-2.10, -1.60)]
    base = [(x*.985-.03, y*.93, 2.855) for x, y in plan]
    mid = [(x, y, 2.945) for x, y in plan]
    prism('Tail wing underside', base, mid, dark, .006).done(18)
    prism('Tail wing', mid, [((x+2.12)*.86-2.12, y*.97, 2.995) for x, y in plan], dark, .008).done(18)

    arm = shell('Rotor arms', ARM, faces_from(((light, 'a0 b0 b1 a1|a1 b1 b2 a2|a3 b3 b4 a4'), (dark, 'a2 b2 b3 a3|b0 b1 b2 b3 b4 b5 b6|a0 a1 a2 a3 a4 a5 a6'), (black, 'a4 b4 b5 a5|a5 b5 b6 a6|a6 b6 b0 a0'))), .010)
    for s in SIDES:
        arm.seam('top', np.linspace((-.05, 1.92), (.78, 1.92), 6)*(1, s), M['seam'], .007, .005)
        arm.seam('front', np.linspace((1.93, 1.40), (1.93, 1.88), 6)*(s, 1), M['seam'], .007, .005)
    arm.done(18)

    pod = shell('Upright nacelles', NACELLE, faces_from((
        (light, 'A1 A2 U2 U1|A2 A3 U3 U2|A3 A4 U4 U3|A4 A5 H2 U4|H2 U5 U4|H1 U6 U7|A6 H1 U7 A7|A7 A8 U8 U7|A8 A1 U1 U8|U1 U2 V2 V1|U5 U6 V6 V5|U3 U4 V4 V3|U4 U5 V5 V4|U7 U8 V8 V7|U6 U7 V7 V6'),
        (dark, 'A1 A2 A3 A4 A5 A6 A7 A8|A5 A6 H1 H2|H1 H2 U5 U6|V1 V2 B2 B1|V2 V3 B3 B2|V3 V4 B4 B3|V4 V5 B5 B4|V5 V6 B6 B5|V6 V7 B7 B6|V7 V8 B8 B7|V8 V1 B1 B8|U2 U3 V3 V2|U8 U1 V1 V8'),
        (black, 'B1 B2 B3 B4 B5 B6 B7 B8'))), .013)
    for s in SIDES:
        t, k = TAG[s], np.array((s, 1))
        view = 'left' if s > 0 else 'right'
        pod.move(pod.region('top', ((.105, s*2.72), (.175, s*2.72), (.175, s*3.24), (.105, s*3.24))), M['dark'], white, .005)
        pod.move(pod.region('rear', np.array(((2.74, 2.00), (3.22, 2.00), (3.22, 2.06), (2.74, 2.06)))*k), M['dark'], white, .005)
        # tall dark vents on the front corners, as in the front and rear drawings
        for a, b in ((3.36, 3.56), (2.70, 2.50)):
            for face in ('front',):
                pod.move(pod.region(face, np.array(((a, 1.16), (b, 1.14), (b, 1.55), (a, 1.60)))*k), M['dark'], M['duct'], .03)
        pod.move(pod.region(view, ((.80, 1.68), (.80, 1.74), (.25, 1.74), (.25, 1.68))), M['dark'], white, .005)
        for x in (.80, .18):
            pod.seam(view, np.linspace((x, .80), (x, 1.60), 6), M['seam'], .008, .006)
        for y in (2.77, 3.22):
            pod.seam('front', np.linspace((y, .80), (y, 1.62), 6)*k, M['seam'], .008, .006)
        c = (.86, s*2.985)
        pod.move(pod.region('top', ellipse(*c, .452, .452, 0, 0, 64)), M['duct'], M['duct'], .42)
        glow_ring('Fan rim '+t, (*c, 1.905), .455, M['steel'], (0, 0, 1), .013)
        fan('Lift fan '+t, (*c, 1.80), .44, M)
        # turning joint and its ram
        a = lambda y: (.42, s*y, 1.60)
        turned('Joint bearing '+t, a(2.10), (0, s, 0), ((0, .24), (.03, .30), (.14, .31), (.15, .20)), black, closed_ends=True)
        turned('Joint drum '+t, a(2.23), (0, s, 0), ((0, .30), (.01, .355), (.10, .355), (.11, .34)), M['steel'], closed_ends=True)
        turned('Joint light '+t, a(2.34), (0, s, 0), ((0, .33), (.005, .362), (.025, .362), (.03, .33)), amber, closed_ends=True)
        turned('Joint collar '+t, a(2.37), (0, s, 0), ((0, .33), (.01, .375), (.12, .375), (.13, .33)), dark, closed_ends=True)
        p, q = (.14, s*2.27, 1.98), (-.42, s*2.53, 2.30)
        rod('Ram body '+t, p, q, ((.30, .036), (.32, .058), (.92, .058), (.94, .046)), M['steel'])
        rod('Ram rod '+t, p, q, ((0, .030), (.34, .030)), M['steel'])
        for name, at, r in (('foot', p, .070), ('head', q, .080)):
            rod(f'Ram {name} {t}', np.array(at)-(0, .055, 0), np.array(at)+(0, .055, 0), ((0, r*.8), (.08, r), (.92, r), (1, r*.8)), black)
    pod.done(18)
    # The front and the profile were drawn with different heights: this is the value between both.
    for o in bpy.context.scene.objects:
        o.scale.z = .92
        o.location.z = .64*(1-.92)


if __name__ == '__main__':
    run('Maro ZL1 1LE', 'chevrolet/camaro-zl1-1le-2018', 'Maro-ZL1-1LE-Aircraft.blend',
        build, (.90, 0, 1.40), ((.40, 3.60, 1.4), (.40, -3.60, 1.4)))
