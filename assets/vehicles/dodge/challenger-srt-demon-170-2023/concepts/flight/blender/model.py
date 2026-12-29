"""Build the Chaleger Demon 170 aircraft in metres. Nose +X, left +Y, up +Z. Panels traced on blueprint.webp."""
import sys
from math import cos, pi, sin
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
import bpy
from aircraft import SIDES, TAG, canopy, flake, glow_ring, lamp, line, material, mesh, palette, pipe, run, turned
from aircraft_panels import honeycomb, louvres, prism, shell, wing
from badge import shield

BODY = """
A0  3.08 0    1.345   # hood edge
A1  3.08 .285 1.345
A2  3.05 .975 1.365
A3  2.52 1.175 1.20
B0  3.10 0    1.295   # grille
B1  3.10 .285 1.295
B2  3.07 .960 1.315
B3  2.60 1.130 1.17
C0  3.10 0    1.000
C1  3.10 .440 1.000
C2  3.09 .580 .955
C3  3.06 .930 .965
E0  3.05 0    .785    # chin
E1  3.05 .380 .785
E2  3.05 .600 .895
E3  3.02 .985 .925
F0  2.93 0    .655
F1  2.92 .400 .655
F2  2.72 .960 .705
F3  2.35 1.120 .800
H0  2.36 0    1.560   # hood
H1  2.36 .285 1.560
H2  2.36 .600 1.560
X1  1.70 0    1.700
X2  1.05 0    1.860
X3  -.20 0    1.950
X4  -.95 0    2.040
X5  -1.45 0   2.110
T0  -2.27 0   1.660
I1  1.70 .600 1.680
I2  1.47 .520 1.760
I3  1.05 .530 1.840
I4  -.20 .690 1.940
I5  -.95 .370 2.010
I6  -1.45 .300 2.060
I7  -2.27 .300 1.660
M1  -.20 .765 1.970
M2  -1.45 .735 1.995
M3  -2.28 .700 1.645
R1  2.00 1.060 1.560  # shoulder line
R2  .95  1.130 1.710
R3  -.90 1.180 1.800
R4  -1.80 1.110 1.740
R5  -2.30 1.000 1.545
O1  1.50 1.385 1.460
P1  1.03 1.240 1.590  # intake
P2  .47  1.590 1.560
P3  .24  1.670 1.290
P4  .56  1.480 .850
P5  1.24 1.270 .780
P6  .98  1.420 1.260
Q2  -1.36 1.345 1.500
Q3  -1.36 1.420 1.250
Q4  -1.42 1.270 .800
Q5  -2.31 1.130 1.220
Q6  -2.32 .930 .840
T7  -2.32 .550 .680
T8  -2.32 0   .670
G1  .50  1.050 .690
G2  -1.40 .95 .670
"""
SCOOP = """
a0  2.34 0    1.555
a1  2.34 .600 1.555
b0  2.235 0   1.775
b1  2.235 .550 1.775
c0  2.02 0    1.800
c1  2.02 .420 1.800
d0  1.02 0    1.875
d1  1.02 .500 1.840
e1  1.70 .580 1.690
f0  1.70 0    1.60
"""
GLASS = ((-.88, .03, .01), (-.80, .26, .09), (-.62, .43, .17), (-.35, .555, .26), (0, .60, .30), (.30, .54, .285), (.60, .41, .195), (.85, .25, .10), (1.0, .10, .03), (1.07, .02, .008))


def faces_from(rows):
    return [(m, f) for m, names in rows for f in names.split('|')]


def build():
    M = palette('Demon silver | brushed armor', (.40, .40, .445), .82, .32, .3)
    light, dark, black = M['paint'], M['graphite'], M['dark']
    grey = flake(material('Side armor | mid grey', (.115, .116, .130), .40, .7, .25), amount=.04)
    dark = flake(material('Stripe | satin black', (.022, .022, .028), .42, .4, .2), amount=.04)
    M['graphite'] = material('Slats | black', (.020, .020, .024), .45, .4)
    barrel = material('Burner barrel | burnt metal', (.075, .070, .068), .30, .92)
    white = lamp('White lamp', (.95, .97, 1), 3.0)
    amber, hot = lamp('Burner | amber', (1, .30, .015), .55), lamp('Burner | bright vanes', (1, .47, .06), 1.5)
    hull = shell('Armored fuselage', BODY, faces_from((
        (light, 'A1 A2 B2 B1|A2 A3 B3 B2|B3 A3 E3 C3|C0 C1 E1 E0|C1 C2 E2 E1|C2 C3 E3 E2|A1 A2 R1 H2 H1|H2 R1 R2 I3 I2 I1|I3 R2 R3 M1 I4|I4 M1 M2 I6 I5|M1 R3 R4 M2|M2 R4 R5 M3|I6 M2 M3 I7'
                '|R1 R2 P1 O1|R2 R3 Q2 P2 P1|R3 R4 Q2|P2 Q2 Q3 P3|Q2 R4 R5 Q5 Q3'),
        (dark, 'A0 A1 B1 B0|A0 A1 H1 H0|H0 H1 H2 I1 X1|X1 I1 I2 I3 X2|X2 I3 I4 X3|X3 I4 I5 X4|X4 I5 I6 X5|X5 I6 I7 T0'),
        (grey, 'A2 R1 O1 A3|O1 P1 P6|A3 O1 P6 P5 F3|E3 A3 F3 F2|Q3 Q5 Q6 Q4'),
        (black, 'B0 B1 B2 B3 C3 C2 C1 C0|P1 P2 P3 P4 P5 P6|T0 I7 M3 R5 Q5 Q6 T7 T8|E0 E1 F1 F0|E1 E2 E3 F2 F1|P3 Q3 Q4 P4|F0 F1 F2 G1 G2 T7 T8|F2 F3 P5 P4 G1|G1 P4 Q4 G2|G2 Q4 Q6 T7'))), .011)
    slot = hull.slot(black)
    nose = [f for f in hull.bm.faces if f.material_index == slot and f.calc_center_median().x > 2.5 and 1.0 < f.calc_center_median().z < 1.3]
    hull.move(nose, light, black, .045)
    tail = [f for f in hull.bm.faces if f.material_index == slot and f.normal.x < -.85]
    hull.move(tail, light, black, .05, scale=.985)
    honeycomb('Grille mesh', lambda y, z: (3.062, y, z), ((-.47, 1.02), (.47, 1.02), (.47, 1.275), (-.47, 1.275)), M['titanium'], .05, .0035)
    shield('Front JasubiP shield', lambda y, z, d: (3.075+d, y, z), (0, 1.150), .205, -1, black, white, M['steel'], .002)
    for s in SIDES:
        t, k, view = TAG[s], np.array((s, 1)), 'left' if s > 0 else 'right'
        for j, y in enumerate((.600, .850)):
            c = (3.052, s*y, 1.140)
            turned(f'Headlamp bowl {t}{j}', c, (1, 0, 0), ((-.05, .118), (.010, .120), (.016, .112), (.004, .095), (.004, .001)), M['titanium'])
            glow_ring(f'Headlamp ring {t}{j}', (3.066, s*y, 1.140), .098, white, (1, 0, 0), .0105)
            turned(f'Headlamp core {t}{j}', c, (1, 0, 0), ((0, .058), (.014, .056), (.020, .044), (.022, .001)), white)
        mouth = [f for f in hull.bm.faces if f.material_index == slot and .3 < f.calc_center_median().x < 1.1 and f.calc_center_median().y*s > 1.3 and f.calc_center_median().z > .85 and f.normal.y*s > .3]
        hull.move(mouth, black, M['duct'], .10)
        a, b, d = np.array(((1.03, 1.24, 1.59), (.24, 1.67, 1.29), (1.24, 1.27, .78)))
        n = np.cross(b-a, d-a)
        flank = lambda x, z, q: (x, s*(a[1]-((x-a[0])*n[0]+(z-a[2])*n[2])/n[1]+q), z)
        for j, x in enumerate((.90, .78, .66, .54, .42)):
            line(f'Intake chevron {t}{j}', [flank(x+.10, 1.54, -.035), flank(x-.12, 1.27, -.035), flank(x+.22, .86, -.035)], .016, M['graphite'])
        rim = np.array(((1.03, 1.245, 1.60), (.47, 1.598, 1.57), (.232, 1.682, 1.29), (.552, 1.492, .842), (1.24, 1.282, .772)))
        line('Intake border '+t, [tuple(p*(1, s, 1)) for p in np.concatenate([np.linspace(a, b, 5) for a, b in zip(rim, rim[1:])])], .010, M['steel'])
        for p, q in (((2.78, .30), (2.78, .98)), ((-.82, 1.20), (-.82, 1.40)), ((-1.80, .32), (-1.80, 1.08)), ((1.98, .66), (1.80, 1.02))):
            hull.seam('top', np.linspace(p, q, 6)*(1, s), M['seam'], .008, .006)
        w = wing('Wide wing '+t, (((.10, s*1.48, 1.335), (-1.40, s*1.28, 1.335), .27, .235), ((.33, s*1.735, 1.335), (-1.33, s*1.60, 1.335), .235, .23), ((-.33, s*2.43, 1.325), (-1.20, s*2.43, 1.325), .115, .205)), light, black,
                 profile=((0, .04), (.10, .52), (.34, 1), (.86, .85), (1, .15)))
        for p, q in (((.30, 1.62), (-.86, 1.52)), ((-.86, 1.52), (-.87, 2.40)), ((-.86, 1.52), (-1.32, 1.42))):
            w.seam('top', np.linspace(p, q, 7)*(1, s), M['seam'], .008, .005)
        for face in ('front', 'rear'):
            w.move(w.region(face, np.array(((1.90, 1.215), (2.40, 1.225), (2.41, 1.255), (1.91, 1.245)))*k), black, white, .004)
        w.done(20)
        row = lambda p, y: [(x, s*y, z) for x, z in p]
        inner = [(-.02, 1.42), (-.26, 1.82), (-1.42, 1.85), (-1.55, 1.77), (-1.55, 1.19), (-1.46, 1.10), (-.12, 1.10)]
        outer = [(-.22, 1.40), (-.36, 1.68), (-1.27, 1.71), (-1.35, 1.66), (-1.35, 1.20), (-1.28, 1.14), (-.30, 1.14)]
        prism('Wingtip plate '+t, row(inner, 2.42), row(inner, 2.485), dark, .010).done(20)
        plate = prism('Wingtip face '+t, row(inner, 2.485), row(outer, 2.635), dark, .010)
        plate.move(plate.region('top', np.array(((-.34, 2.53), (-.38, 2.575), (-1.22, 2.575), (-1.28, 2.53)))*(1, s)), black, white, .004)
        plate.move(plate.region(view, ((-.40, 1.27), (-.40, 1.315), (-1.10, 1.345), (-1.10, 1.30))), black, white, .004)
        plate.done(20)
        # Round burners with a bright toothed ring
        c = np.array((-2.27, s*.475, 1.120))
        pipe('Main burner '+t, c, .372, M, length=.42, taper=.90, wall=.12, shell=barrel, bands=(.13,), throat=amber)
        glow_ring('Burner lip '+t, (-2.692, s*.475, 1.12), .316, M['steel'], wire=.009)
        q, f = [], []
        for i in range(44):
            u = 2*pi*i/44
            for r, d in ((.195, -.03), (.262, -.03), (.262, .06), (.195, .06)):
                q.append((-2.56, s*.475+r*cos(u+d), 1.12+r*sin(u+d)))
            f.append(tuple(range(4*i, 4*i+4)))
        mesh('Burner vanes '+t, q, f, hot, smooth=False)
        for j, (r0, r1) in enumerate(((.02, .055), (.085, .135))):
            turned(f'Burner core {t}{j}', (-2.55, s*.475, 1.12), (-1, 0, 0), ((0, r1), (.02, r1*.98), (.025, r1*.9), (.02, r0), (0, r0*.9)), hot)
    top = hull.shot()
    canopy(top, GLASS, M, power=2.1).done()
    hull.done(18)
    scoop = shell('Hood scoop', SCOOP, faces_from(((dark, 'b0 b1 c1 c0|c0 c1 d1 d0|b1 a1 e1 c1|c1 e1 d1|d0 d1 e1 f0'), (black, 'a0 a1 b1 b0|f0 e1 a1 a0'))), .008)
    mouth = np.array(((-.53, 1.585), (.53, 1.585), (.495, 1.755), (-.495, 1.755)))
    louvres(scoop, 'Scoop', 'front', mouth, [((-.52, z), (.52, z)) for z in (1.625, 1.67, 1.715)], M, .12, .010)
    scoop.done(18)
    # The front was drawn taller than the profile: this is the value between both.
    for o in bpy.context.scene.objects:
        o.scale.z = .95
        o.location.z = .64*(1-.95)


if __name__ == '__main__':
    run('Chaleger Demon 170', 'dodge/challenger-srt-demon-170-2023',
        'Chaleger-Demon-170-Aircraft.blend', build, (-.10, 0, 1.50),
        ((-.8, 2.63, 1.4), (-.8, -2.63, 1.4)))
