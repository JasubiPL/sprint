"""Build the VYD Seal aircraft in metres. Nose +X, left +Y, up +Z. Traced on blueprint.webp."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[7]/'tools/blender/shared'))
from aircraft import (JETS, SIDES, TAG, Slab, band, canopy, curve, dome, flake, glow_ring, lamp, line, material, palette, round_edge, run, table, trace, turned)
from aircraft_panels import blade, prism, wing

HALF = table(((3.10, .0), (3.07, .10), (2.98, .205), (2.80, .315), (2.50, .415), (2.0, .53), (1.5, .585), (1.0, .605), (.5, .585), (0, .53), (-.4, .465), (-.8, .345), (-1.05, .235), (-1.17, .13), (-1.21, 0)))
OUTLINE = curve(((3.10, 0), (3.07, .10), (2.98, .205), (2.80, .315), (2.50, .415), (2.0, .53), (1.5, .585), (1.0, .605), (.5, .585), (0, .53), (-.4, .465), (-.8, .345), (-1.05, .235), (-1.17, .13), (-1.21, 0)), .035)
# x, deck, belly, waist. The deck stays low under the glass.
BODY = table(((3.10, .86, .84, .85), (2.95, 1.0, .755, .87), (2.6, 1.12, .69, .89), (2.0, 1.22, .65, .92), (1.4, 1.31, .645, .95), (.9, 1.40, .66, .98), (.4, 1.40, .72, 1.02),
              (-.2, 1.36, .80, 1.05), (-.8, 1.31, .90, 1.08), (-1.21, 1.10, 1.06, 1.08)))
GLASS = ((.02, .015, .006), (.12, .11, .02), (.4, .23, .055), (.8, .315, .12), (1.2, .355, .20), (1.6, .355, .27), (2.0, .315, .285), (2.35, .235, .21), (2.6, .13, .09), (2.71, .05, .025), (2.74, .012, .008))


def rim(x, y):
    return BODY[2](x)


def section(x, y, k, p):
    u = np.clip(y/np.maximum(HALF(x), .02), 0, 1)
    return rim(x, y)+(BODY[k](x)-rim(x, y))*np.sqrt(np.clip(1-u**p, 0, 1))


def build():
    M = palette('Seal black | satin armor', (.013, .015, .018), .45, .30, .5)
    dark = flake(material('Wing panels | dark graphite', (.020, .022, .026), .42, .5, .3), amount=.05)
    steel = material('Struts | dark steel', (.17, .175, .19), .34, .9)
    cyan = lamp('Cyan light', (.0, .83, .92), 1.6)
    ice = lamp('Headlight | ice', (.62, .97, 1), 3.0)
    red = lamp('Tail light | red', (1, .012, .010), 1.7)
    pearl = lamp('Tail light | diodes', (1, .72, .70), 2.6)
    body = Slab(OUTLINE, [], rim, lambda x, y, d, h: section(x, y, 0, 2.1), lambda x, y, d, h: section(x, y, 1, 2.2), .04).hull('Seal fuselage', M['paint'], M['paint'])
    for s in SIDES:
        t, k = TAG[s], np.array((s, 1))
        # light line that surrounds the glass and closes on the tail
        path = curve(((2.975, .0), (2.94, .10), (2.80, .205), (2.50, .315), (2.0, .41), (1.5, .452), (1.2, .455), (.8, .42), (.2, .305), (-.5, .16), (-1.12, .055)), .03)
        trace(body, 'Glass light '+t, 'top', path*(1, s), .0095, cyan, .003, closed=False)
        eye = curve(((.055, .838), (.20, .850), (.33, .880), (.425, .930)), .03)
        for a, b in ((0, .40), (.44, .72), (.76, 1)):
            q = eye[int(a*(len(eye)-1)):int(b*(len(eye)-1))+1]
            if len(q) > 1:
                body.move(body.region('front', band(q, .042)*k), M['dark'], ice, .003)
        body.seam('left' if s > 0 else 'right', curve(((2.35, .70), (2.2, .86), (1.75, .97), (1.45, 1.05), (1.2, 1.09)), .05), M['seam'], .012, .010)
        body.seam('left' if s > 0 else 'right', curve(((1.75, .68), (1.62, .84), (1.45, .92), (.9, .93)), .05), M['seam'], .010, .008)
    for x, w in ((-.15, .055), (-1.10, .038)):                      # small mark on the spine
        z = lambda a, b: body.hit('top', a, b)[0][2]+.004
        pts = [(x-w, -w), (x+w, -w), (x+.1*w, 0), (x+w, w), (x-w, w)]
        line(f'Spine mark {x}', [(a, b, z(a, b)) for a, b in pts], .008, cyan)
    body.shot()
    canopy(body, GLASS, M).done()
    body.done()

    for s in SIDES:
        t, k = TAG[s], np.array((s, 1))
        w = wing('Main wing '+t, (((1.37, s*.82, .95), (-.03, s*.82, .95), .105, .11), ((1.37, s*1.30, .95), (.025, s*1.30, .95), .10, .105),
                                  ((1.48, s*1.84, .955), (.08, s*1.84, .955), .095, .10), ((1.00, s*3.90, .985), (.295, s*3.90, .985), .055, .06)), dark, M['paint'],
                 profile=((0, .06), (.07, .62), (.30, 1), (.72, .80), (1, .10)))
        strip = np.array(((.455, .92), (.325, .92), (.35, 1.61), (.675, 1.955), (.632, 3.82), (.702, 3.82), (.808, 1.895), (.470, 1.525)))
        w.move(w.region('top', strip*(1, s), hidden=True), M['dark'], cyan, -.004)
        for a, b in (((1.37, 2.29), (1.0, 2.36)), ((.40, 2.38), (.13, 2.31)), ((1.17, 3.17), (.93, 3.16)), ((.46, 3.19), (.24, 3.18)), ((.42, 1.80), (.10, 1.62)), ((.88, .90), (.86, 3.8)), ((.42, 1.9), (.45, 3.8)), ((1.13, 1.85), (1.10, 2.34))):
            w.seam('top', np.linspace(a, b, 9)*(1, s), M['seam'], .010, .007, hidden=True)
        w.done(24)
        side = [(1.035, .80), (1.035, 1.10), (.98, 1.17), (.33, 1.17), (.265, 1.10), (.265, .80), (.33, .75), (.98, .75)]
        shrink = [((x-.65)*.93+.65, (z-.96)*.86+.96) for x, z in side]
        prism('Wingtip cap '+t, [(x, s*3.87, z) for x, z in side], [(x, s*4.09, z) for x, z in side], M['paint'], .014).done(24)
        prism('Wingtip end '+t, [(x, s*4.09, z) for x, z in side], [(x, s*4.165, z) for x, z in shrink], M['paint'], .016).done(24)
        grow = [((x-.65)*1.008+.65, (z-.96)*1.012+.96) for x, z in side]
        prism('Wingtip light '+t, [(x, s*3.99, z) for x, z in grow], [(x, s*4.06, z) for x, z in grow], cyan, .003).done(24)
        # struts between fuselage and wing
        box = lambda name, x0, x1, y0, y1, z0, z1, mat, dz=0, dx=0: prism(name+' '+t, [(x0, s*y0, z0), (x0, s*y0, z1), (x1, s*y0, z1), (x1, s*y0, z0)],
                                                                          [(x0+dx, s*y1, z0+dz), (x0+dx, s*y1, z1+dz), (x1+dx, s*y1, z1+dz), (x1+dx, s*y1, z0+dz)], mat, .012).done(24)
        box('Rear spar', .42, 1.04, .45, .84, .86, 1.03, M['paint'])
        box('Rear strut', .06, .40, .42, .84, .88, 1.05, steel)
        box('Front spar', 1.27, 1.36, .50, .84, 1.12, 1.24, M['paint'])
        box('Front strut', 1.38, 1.56, .50, .84, 1.11, 1.25, steel)
        box('Strut clamp', 1.185, 1.585, .80, .94, 1.06, 1.31, steel)
        box('Clamp light', 1.18, 1.59, .862, .880, 1.055, 1.315, cyan)
        box('Engine strut', 1.39, 1.54, .92, 1.36, 1.13, 1.25, steel, .46, .02)
        box('Engine spar', 1.29, 1.37, .92, 1.36, 1.12, 1.23, M['paint'], .46, .02)
        box('Engine pylon', 1.20, 1.62, 1.38, 1.70, .98, 1.68, M['paint'])
        # engine
        c, ax = (2.235, s*1.535, 1.88), (-1, 0, 0)
        turned('Engine nose '+t, c, ax, ((.16, .262), (.10, .254), (.02, .232), (0, .222), (.004, .206), (.10, .190)), steel)
        turned('Engine body '+t, c, ax, ((.15, .250), (.17, .272), (.36, .285), (.38, .292), (.95, .292), (.97, .282), (1.13, .262), (1.15, .250), (1.38, .232), (1.425, .205), (1.43, .180), (1.30, .165)), M['paint'])
        turned('Engine intake '+t, c, ax, ((.05, .200), (.40, .165), (.40, .001)), M['duct'])
        turned('Engine outlet '+t, c, ax, ((1.41, .176), (1.15, .140), (1.15, .001)), M['duct'])
        turned('Engine cone '+t, c, ax, ((.20, .002), (.30, .045), (.40, .06)), M['titanium'])
        glow_ring('Intake light '+t, (2.226, s*1.535, 1.88), .200, cyan, ax, .015)
        glow_ring('Outlet light '+t, (.800, s*1.535, 1.88), .170, cyan, ax, .013)
        JETS.append(dict(at=[.80, round(s*1.535, 3), 1.88], axis=[-1, 0, 0], r=.17))
        box('Engine roof', 1.05, 2.00, 1.40, 1.67, 2.125, 2.186, dark)
        box('Engine roof plate', 1.27, 1.84, 1.44, 1.63, 2.18, 2.198, steel)
        for x0, x1, y0, y1 in ((1.86, 1.89, 1.43, 1.60), (1.55, 1.71, 1.515, 1.55), (1.34, 1.52, 1.515, 1.55), (1.30, 1.33, 1.47, 1.60), (1.12, 1.24, 1.55, 1.575), (1.12, 1.24, 1.49, 1.515)):
            box(f'Engine sign {x0}', x0, x1, y0, y1, 2.17, 2.205, cyan)
        for j in range(4):
            x = 1.22-.07*j
            y = s*(1.535+.291)
            blade(f'Engine flank light {t}{j}', ((x, y, 1.92), (x+.035, y, 1.92), (x+.005, y, 1.82), (x-.030, y, 1.82)), .012, cyan, .1, .001).done()
        for y0, y1 in ((1.795, 1.835), (1.235, 1.275)):
            box(f'Engine rail {y0}', 1.16, 1.86, y0, y1, 1.78, 2.00, dark)
        # tail fins: up and outwards, cyan leading edge and red top edge
        R1, K, T, R2 = np.array(((-.36, .46, 1.17), (-1.23, .825, 1.86), (-1.775, 1.095, 1.93), (-1.03, .275, 1.10)))*(1, s, 1)
        blade('Tail fin '+t, (R1, K, T, R2), .085, M['paint'], .30, .008).done(24)
        lead = lambda a, b, q: tuple(a+(b-a)*q)
        line('Fin light '+t, [lead(R1, K, .06), lead(R1, K, .5), lead(R1, K, .97)], .019, cyan)
        line('Fin tail light '+t, [lead(K, T, .01), lead(K, T, .5), lead(K, T, .985)], .025, red)
        for j in range(8):
            p = lead(K, T, .06+.125*j)
            dome(f'Fin diode {t}{j}', (p[0], p[1], p[2]+.018), (.014, .014, .012), pearl, 10)


if __name__ == '__main__':
    # Front, rear and profile were drawn from above and at an angle: the review sheet uses those same views.
    run('VYD Seal', 'byd/seal-2022', 'VYD-Seal-Aircraft.blend', build,
        (1.50, 0, 1.25), ((.65, 4.16, .96), (.65, -4.16, .96)),
        dict(front=dict(pitch=14, pin=((.75, 2.5, .97), (2.5, 1.55))), rear=dict(pitch=30, pin=((.75, 2.5, .97), (2.5, 2.05))),
             side=dict(yaw=16, pitch=5, zoom=1.0, pin=((3.10, 0, .85), (3.10, .86)))))
