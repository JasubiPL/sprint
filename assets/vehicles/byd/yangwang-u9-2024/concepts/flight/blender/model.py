"""Build the VYD Yangwang U9 aircraft in metres. Nose +X, left +Y, up +Z. Panels traced on blueprint.webp."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import SIDES, TAG, canopy, flake, lamp, line, material, palette, pipe, ring_shape, run, trace, turned
from aircraft_panels import blade, prism, shell

BODY = """
N   3.10 0    .880
c1  2.25 0    1.400
c2  1.80 0    1.560
c3  1.30 0    1.700
c4  .60  0    1.860
c5  .00  0    2.080
c6  -.65 0    2.180
c7  -1.44 0   2.020
e1  2.25 .135 1.330
e2  1.85 .270 1.450
e3  1.40 .400 1.590
e4  .90  .460 1.740
e5  .20  .420 1.940
e6  -.65 .380 2.060
e7  -1.44 .300 1.920
o1  2.70 .175 1.030
o2  2.15 .465 1.130
o3  1.60 .735 1.270
o4  1.15 .735 1.460
o5  .05  .720 1.580
o6  -.70 .700 1.540
o7  -1.44 .420 1.480
m2  2.10 .420 .980
m3  1.55 .620 1.020
b1  2.40 .150 .900
b2  1.70 .380 .880
b3  1.15 .540 .920
b4  -.40 .500 .990
b5  -1.44 .350 1.040
k1  2.40 0    .880
k2  1.70 0    .850
k3  1.15 0    .870
k4  -.40 0    .940
k5  -1.44 0   1.000
"""
POD = """
p0  .98  .560 1.780
a1  .25  .500 2.130
i1  .25  .300 1.960
o1  .25  .680 1.880
d1  .25  .500 1.660
a2  -.70 .490 2.200
i2  -.70 .255 1.990
o2  -.70 .735 1.860
d2  -.70 .490 1.620
a3  -1.48 .480 2.080
i3  -1.48 .260 1.930
o3  -1.48 .715 1.840
d3  -1.48 .480 1.620
p4  -2.385 .465 1.790
"""
FIN = """
f1  -.22 .490 2.060
l1  -.75 .640 2.060
t1  -1.26 .500 2.060
r1  -.75 .350 2.060
f2  -.98 .565 2.600
l2  -1.18 .605 2.630
t2  -1.56 .575 2.770
r2  -1.18 .530 2.630
"""
WING = """
w1  1.22 1.12 1.900
w2  1.15 1.50 1.920
w3  .67  2.50 1.810
w4  .38  2.82 1.770
w5  .10  3.36 1.640
T   -.67 3.985 1.390
t5  -.485 3.30 1.510
t4  -.330 2.50 1.620
t3  -.300 1.92 1.660
t2  -.400 1.64 1.660
i1  .16  1.60 1.780
i2  .78  1.47 1.880
i3  .90  1.12 1.880
r2  .52  1.95 2.040
r3  .20  2.60 1.950
r4  -.08 3.20 1.780
h2  -.06 1.90 1.960
h3  -.18 2.60 1.850
h4  -.37 3.25 1.670
u2  .50  1.95 1.730
u3  .18  2.60 1.660
u4  -.10 3.20 1.550
"""
CANARD = """
w1  -.44 1.10 .960
w2  -.60 1.48 .960
w3  -.77 1.84 .910
T   -1.17 2.275 .700
t2  -1.04 1.70 .800
t1  -.92 1.08 .840
r1  -.66 1.12 1.030
r2  -.83 1.62 .985
u1  -.66 1.12 .800
u2  -.85 1.62 .790
"""


def faces_from(rows):
    return [(m, f) for m, names in rows for f in names.split('|')]


def build():
    M = palette('Black mirror | faceted armor', (.019, .018, .025), .62, .24, .6)
    armor = M['paint']
    deep = flake(material('Inner armor | graphite', (.012, .012, .016), .40, .5, .3), amount=.04)
    edge = material('Panel edge | gunmetal', (.20, .19, .235), .28, .85)
    amber = lamp('Amber blade', (1, .285, .0), 1.15)
    core = lamp('Joint | molten amber', (1, .15, .0), .70)
    violet = lamp('Violet tip', (.36, .06, 1), 1.4)
    pale = lamp('Violet core', (.72, .42, 1), 1.9)
    hull = shell('Faceted fuselage', BODY, faces_from((
        (armor, 'N o1 e1 c1|c1 e1 e2 c2|c2 e2 e3 c3|c3 e3 e4 c4|c4 e4 e5 c5|c5 e5 e6 c6|c6 e6 e7 c7|e1 o1 o2 e2|e2 o2 o3 e3|e3 o3 o4 e4|N b1 o1|o2 m2 m3 o3'),
        (deep, 'e4 o4 o5 e5|e5 o5 o6 e6|e6 o6 o7 e7|o1 b1 m2 o2|m2 b1 b2 m3|o3 m3 b3 o4|m3 b2 b3|o4 b3 b4 o5|o5 b4 o6|o6 b4 b5 o7|N k1 b1|k1 k2 b2 b1|k2 k3 b3 b2|k3 k4 b4 b3|k4 k5 b5 b4|c7 e7 o7 b5 k5'))), .008)
    # slatted tail panel with its amber chevron
    for z in (1.86, 1.70, 1.54, 1.38):
        hull.move(hull.region('rear', ((-.225, z-.055), (.225, z-.055), (.225, z+.055), (-.225, z+.055))), deep, M['duct'], .035)
    hull.move(hull.region('rear', ((-.26, 1.165), (-.235, 1.215), (.235, 1.215), (.26, 1.165), (.235, 1.165), (.22, 1.185), (-.22, 1.185), (-.235, 1.165))), M['dark'], amber, -.004)
    for s in SIDES:
        t, k = TAG[s], np.array((s, 1))
        # beak light: a claw open towards the nose
        claw = np.array(((2.72, .150), (2.28, .355), (1.97, .515), (1.76, .515), (1.78, .425), (2.23, .165), (2.17, .235), (1.985, .375), (2.02, .425), (2.30, .305)))
        hull.move(hull.region('top', claw*(1, s)), M['dark'], amber, -.006)
        hull.shot()
        trace(hull, 'Beak violet '+t, 'top', ((3.04, .012*s), (2.72, .150*s)), .008, violet, .002, closed=False)
        trace(hull, 'Spine edge '+t, 'top', ((2.25, .135*s), (1.85, .27*s), (1.4, .40*s), (.9, .46*s), (.2, .42*s), (-.08, .10*s), (-.15, 0)), .0055, edge, .002, closed=False)
        for x in (-.62, -1.02):
            trace(hull, f'Spine chevron {t}{x}', 'top', ((x, .30*s), (x-.14, 0)), .005, edge, .002, closed=False)
        for a, b in (((1.62, .735), (1.42, .40)), ((1.15, .735), (.90, .46))):
            hull.seam('top', np.linspace(a, b, 6)*(1, s), M['seam'], .010, .007)
        line('Intake bracket '+t, [(.62, s*.80, 1.78), (.80, s*.755, 1.64), (.80, s*.755, 1.30)], .021, amber)
    trace(hull, 'Beak core', 'top', ((3.08, 0), (2.33, 0)), .0105, pale, .001, closed=False)
    hull.shot()
    canopy(hull, ((.06, .012, .006), (.16, .13, .03), (.4, .285, .10), (.75, .385, .19), (1.05, .38, .22), (1.35, .30, .19), (1.6, .18, .10), (1.76, .06, .03), (1.80, .012, .006)), M, power=2.).done()
    hull.done(18)
    spike = [(-1.40, -.24, 1.62), (-1.40, .24, 1.62), (-1.40, .20, 1.86), (-1.40, -.20, 1.86)]
    prism('Tail spike', spike, [(-1.90, -.07, 1.66), (-1.90, .07, 1.66), (-1.88, .06, 1.75), (-1.88, -.06, 1.75)], armor, .010).done(18)

    pod = shell('Shoulder blades', POD, faces_from(((armor, 'p0 o1 a1|p0 a1 i1|a1 o1 o2 a2|i1 a1 a2 i2|a2 o2 o3 a3|i2 a2 a3 i3|a3 o3 p4|i3 a3 p4'),
                                                   (deep, 'p0 i1 d1|p0 d1 o1|i1 i2 d2 d1|d1 d2 o2 o1|i2 i3 d3 d2|d2 d3 o3 o2|i3 p4 d3|d3 p4 o3'))), .008)
    fin = shell('Tail blades', FIN, faces_from(((armor, 'f1 l1 l2 f2|l1 t1 t2 l2|t1 r1 r2 t2|r1 f1 f2 r2|f2 l2 t2 r2|f1 r1 t1 l1'),)), .008)
    fin.done(18)
    for s in SIDES:
        t = TAG[s]
        P = lambda *q: [(x, s*y, z) for x, y, z in q]
        trace(pod, 'Pod light '+t, 'top', ((.72, .535*s), (.18, .625*s)), .012, amber, .003, closed=False)
        trace(pod, 'Pod mark '+t, 'top', ((.14, .53*s), (.32, .455*s), (.17, .395*s)), .014, amber, .003, closed=False)
        trace(pod, 'Pod violet '+t, 'top', ((-1.62, .585*s), (-2.36, .468*s)), .010, violet, .002, closed=False)
        blade('Tail blade light '+t, P((-.30, .462, 2.13), (-.30, .518, 2.13), (-.62, .572, 2.36), (-.985, .598, 2.62), (-1.44, .586, 2.745), (-.985, .545, 2.635), (-.62, .505, 2.38)), .030, amber, .25, .002).done()
        blade('Tail blade rear light '+t, P((-1.255, .47, 2.14), (-1.255, .53, 2.14), (-1.505, .590, 2.62), (-1.545, .575, 2.70), (-1.505, .548, 2.62)), .026, amber, .25, .002).done()
        line('Tail blade tip '+t, P((-1.40, .578, 2.735), (-1.565, .576, 2.778)), .010, violet)
    pod.done(18)

    def joint(name, x, y, z, r, width):
        """Segmented ring lit from inside, along Y."""
        s = np.sign(y)
        at = lambda q: (x, y+s*q, z)
        turned(name+' axle', at(-.10), (0, s, 0), ((0, r*.72), (width+.20, r*.72)), deep, closed_ends=True)
        for i, (q, w, k) in enumerate(((0, .055, .90), (.085, width-.17, 1.03), (width-.055, .055, .90))):
            turned(f'{name} ring {i+1}', at(q), (0, s, 0), ((0, r*k*.94), (.010, r*k), (w-.010, r*k), (w, r*k*.94)), core if i != 1 else amber, ring_shape(14), closed_ends=True)
        for i, q in enumerate((.066, width-.074)):
            turned(f'{name} band {i+1}', at(q), (0, s, 0), ((0, r*1.0), (.004, r*1.07), (.012, r*1.07), (.016, r*1.0)), deep, ring_shape(28), closed_ends=True)

    main = shell('Main wings', WING, faces_from(((armor, 'w1 w2 i2 i3|w2 r2 i1 i2|w2 w3 r3 r2|w3 w4 r3|w4 w5 r4 r3|w5 T r4|i1 r2 h2 t2|r2 r3 h3 h2|r3 r4 h4 h3|r4 T h4|t2 h2 t3|h2 h3 t4 t3|h3 h4 t5 t4|h4 T t5'),
                                                 (deep, 'w1 i3 i2 w2|w2 i2 i1 u2|w2 u2 u3 w3|w3 u3 w4|w4 u3 u4 w5|w5 u4 T|i1 t2 t3 u2|u2 t3 t4 u3|u3 t4 t5 u4|u4 t5 T'))), .008)
    low = shell('Lower blades', CANARD, faces_from(((armor, 'w1 w2 r2 r1|w2 w3 r2|w3 T r2|r1 r2 t2 t1|r2 T t2'), (deep, 'w1 r1 t1 u1|w1 u1 u2 w2|w2 u2 w3|w3 u2 T|u1 t1 t2 u2|u2 t2 T'))), .007)
    for s in SIDES:
        t, k = TAG[s], np.array((1, s))
        P = lambda *q: [(x, s*y, z) for x, y, z in q]
        strip = np.array(((.27, 1.655), (.03, 1.765), (-.17, 2.45), (-.36, 3.12), (-.50, 3.66), (-.42, 3.60), (-.20, 3.05), (.03, 2.40), (.17, 1.86)))
        main.move(main.region('top', strip*k, hidden=True), M['dark'], amber, -.006)
        main.move(main.region('top', np.array(((-.66, 3.975), (-.505, 3.70), (-.41, 3.66), (-.34, 3.70)))*k, hidden=True), M['dark'], violet, -.004)
        line('Wing tip core '+t, P((-.47, 3.66, 1.575), (-.665, 3.98, 1.402)), .010, pale)
        for a, b in (((1.02, 1.62), (.40, 2.42)), ((.86, 2.06), (.56, 2.18)), ((.72, 1.55), (.30, 2.52))):
            main.seam('top', np.linspace(a, b, 8)*k, M['seam'], .010, .007, hidden=True)
        # raised outer feather with three amber cuts
        feather = P((.70, 2.52, 1.945), (.40, 2.80, 1.945), (.12, 3.36, 1.830), (-.58, 3.92, 1.500), (-.24, 3.40, 1.755), (.06, 2.74, 1.945))
        plate = blade('Outer feather '+t, feather, .055, armor, .14, .005)
        plate.shot()
        for j, q in enumerate((((.225, 2.80), (.19, 2.875), (-.075, 3.02), (-.09, 2.94)), ((.125, 3.0), (.10, 3.065), (-.145, 3.205), (-.155, 3.13)), ((.045, 3.175), (.01, 3.245), (-.225, 3.385), (-.235, 3.305)))):
            plate.move(plate.region('top', np.array(q)*k, hidden=True), M['dark'], amber, -.005)
        plate.done(18)
        cut = np.array(((-.75, 1.105), (-.835, 1.130), (-.955, 1.62), (-1.055, 1.985), (-.985, 1.955), (-.895, 1.62), (-.815, 1.17)))
        low.move(low.region('top', cut*k, hidden=True), M['dark'], amber, -.005)
        line('Lower tip '+t, P((-1.02, 2.02, .845), (-1.165, 2.27, .712)), .012, violet)
        # arms, joints and engines
        prism('Shoulder arm '+t, P((.88, .55, 1.62), (.88, .55, 1.86), (1.26, .55, 1.80), (1.26, .55, 1.56)), P((.92, .86, 1.76), (.92, .86, 1.98), (1.24, .86, 1.96), (1.24, .86, 1.74)), deep, .010).done(18)
        joint('Wing joint '+t, 1.06, s*.845, 1.870, .185, .270)
        prism('Hip arm '+t, P((-.44, .45, .98), (-.44, .45, 1.16), (-.82, .45, 1.14), (-.82, .45, .96)), P((-.46, .90, .86), (-.46, .90, 1.02), (-.80, .90, 1.00), (-.80, .90, .84)), deep, .010).done(18)
        joint('Lower joint '+t, -.625, s*.880, .940, .165, .230)
        c = (.90, s*1.205, 1.395)
        oct8 = ring_shape(square=(.455, .42), corner=.50)
        turned('Engine shell '+t, c, (-1, 0, 0), ((.10, .60), (0, .66), (.015, .70), (.22, .985), (.26, 1), (.82, 1), (.84, .975), (.90, .975), (.92, 1), (1.12, .97), (1.24, .88), (1.24, .5)), armor, oct8)
        turned('Engine mouth '+t, c, (-1, 0, 0), ((.012, .62), (.12, .56), (.12, .001)), M['duct'], oct8)
        for z in (1.30, 1.40, 1.50):
            prism(f'Engine mouth slat {t}{z}', P((.885, .98, z-.018), (.885, 1.43, z-.018), (.885, 1.43, z+.018), (.885, .98, z+.018)), P((.83, .98, z-.03), (.83, 1.43, z-.03), (.83, 1.43, z+.006), (.83, .98, z+.006)), edge, .004).done(18)
        for x in (.55, -.02):
            turned(f'Engine band {t}{x}', (x, c[1], c[2]), (-1, 0, 0), ((0, 1.0), (.004, 1.014), (.030, 1.014), (.034, 1.0)), edge, oct8)
        prism('Engine saddle '+t, P((.72, 1.05, 1.79), (.72, 1.42, 1.79), (-.25, 1.45, 1.79), (-.25, 1.02, 1.79)), P((.55, 1.12, 1.83), (.55, 1.60, 1.83), (-.15, 1.62, 1.80), (-.15, 1.10, 1.80)), deep, .010).done(18)
        for j, z in enumerate((1.575, 1.215)):
            hexa = np.array(((.345, 0), (.235, .150), (-.235, .150), (-.345, 0), (-.235, -.150), (.235, -.150)))
            pipe(f'Outlet {t}{j}', (-.30, c[1], z), 1., M, length=.155, taper=.96, wall=.24, shell=armor, shape=hexa, throat=M['duct'])
            slit = np.array(((.215, 0), (.170, .043), (-.170, .043), (-.215, 0), (-.170, -.043), (.170, -.043)))
            prism(f'Outlet plasma {t}{j}', [(-.40, c[1]+y, z+q) for y, q in slit], [(-.445, c[1]+y, z+q) for y, q in slit], violet, .003).done()
            line(f'Outlet rim {t}{j}', [(-.450, c[1]+y, z+q) for y, q in slit], .0085, pale, closed=True)
    main.done(18)
    low.done(18)


if __name__ == '__main__':
    run('VYD Yangwang U9', 'byd/yangwang-u9-2024', 'VYD-Yangwang-U9-Aircraft.blend',
        build, (.95, 0, 1.55), ((-.67, 3.985, 1.39), (-.67, -3.985, 1.39)),
        dict(front=dict(pitch=10, pin=((-.67, 3.985, 1.39), (3.98, 1.91))), rear=dict(pitch=6, pin=((-.67, 3.985, 1.39), (3.98, 1.52))),
             side=dict(yaw=14, pitch=4, pin=((3.10, 0, .88), (3.10, .92)))))
