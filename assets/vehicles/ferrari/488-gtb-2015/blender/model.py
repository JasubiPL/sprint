"""Ferri 488 GTB, based on the 2015 Ferrari 488 GTB. Metres, X from nose to tail, front faces -X.

Profile curves come from a side photo rectified with the published wheelbase,
length and width. See references/README.md for measured and estimated values.
"""
import json
import os
import sys
from math import cos, exp, hypot, pi, sin, sqrt
from pathlib import Path

VEHICLE = Path(__file__).resolve().parents[1]
ROOT = VEHICLE.parents[3]
sys.path.insert(0, str(ROOT / 'tools/blender/shared'))
from vehicle_geometry import bpy, np, mesh, surface, material, line, block, oval, panel, rounded
from vehicle_lights import switches, lamp, beam
from badge import shield
from plate import nameplate

bpy.ops.wm.read_factory_settings(use_empty=True)
spec = json.loads((VEHICLE / 'vehicle.json').read_text(encoding='utf-8'))
dims, est = spec['dimensions_m'], spec['estimated_m']
L = dims['length']
AX = (est['front_axle_from_nose'], est['front_axle_from_nose'] + dims['wheelbase'])
TRACK = (dims['front_track'] / 2, dims['rear_track'] / 2)
RADIUS = (est['front_wheel_radius'], est['rear_wheel_radius'])
ARCH = (.375, .382)
SIDES = (-1, 1)
SIDE = {-1: 'left', 1: 'right'}
seq = np.linspace

paint = material('Rosso corsa | clear coat', (.52, .006, .008), .3, .35, 1)
black = material('Piano black', (.006, .008, .011), .2, 0, .4)
letters = material('Plate letters', (.80, .81, .82), .35, 0, .3)
glass = material('Privacy glass | opaque', (.003, .006, .010), .05)
rubber = material('Soft compound', (.018, .019, .021), .7)
dark = material('Recess', (.0009, .001, .0013), .92)
trim = material('Graphite aero', (.011, .0115, .0125), .42)
alloy = material('Graphite alloy', (.17, .175, .185), .30, .9)
edge = material('Machined edge', (.78, .79, .80), .17, 1)
bowl = material('Satin reflector', (.42, .44, .46), .22, .85, .6)
# The real lamp is silver inside: satin metal everywhere, only the outer seal is black.
bezel = material('Lamp satin aluminium', (.40, .41, .42), .32, .8, .2)
frame = material('Lamp satin silver', (.36, .37, .385), .34, .8, .2)
channel = material('Lamp channel silver', (.33, .34, .355), .30, .8, .2)
shelf = material('Satin outlet', (.13, .135, .14), .38, .55)
steel = material('Polished steel', (.62, .61, .58), .12, 1)
ceramic = material('Carbon ceramic', (.12, .108, .098), .39, .72)
yellow = material('Giallo caliper', (.80, .47, .008), .3, .05, .6)
switches()
led = lamp(material('White LED', (1, 1, 1), .15, 0, .6), {'drl': 5}, (.8, .91, 1))
projector = lamp(material('Projector lens', (.030, .036, .046), .04, .2, 1),
                 {'low': 38, 'high': 55}, (.84, .92, 1))
reflector = lamp(material('Lamp reflector', (.96, .97, .98), .27, .55, .5), {'low': .35, 'high': 16}, (.84, .92, 1))
tail = {s: lamp(material('Light guide ' + SIDE[s], (.42, .004, .002), .21, .1, .4),
                {'tail': 1.3, 'brake': 9}, (1, .012, .004)) for s in SIDES}
badge_front = lamp(material('Badge light front', (.78, .80, .82), .25, 0, .3), {'badge': 3}, (.86, .93, 1))
badge_rear = lamp(material('Badge light rear', (.78, .76, .75), .25, 0, .3), {'badge': 3.2}, (1, .02, .008))
def clear_lens():
    # Thin polycarbonate: straight transmission with a Fresnel reflection.
    m = bpy.data.materials.new('Lamp lens | clear')
    m.use_nodes = True
    m.diffuse_color = (.8, .85, .9, .15)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.remove(nodes['Principled BSDF'])
    clear, shine, mix, facing = (nodes.new('ShaderNode'+k) for k in ('BsdfTransparent', 'BsdfGlossy', 'MixShader', 'Fresnel'))
    clear.inputs['Color'].default_value = (.95, .96, .97, 1)
    shine.inputs['Roughness'].default_value = .02
    facing.inputs['IOR'].default_value = 1.42
    links.new(facing.outputs[0], mix.inputs[0])
    links.new(clear.outputs[0], mix.inputs[1])
    links.new(shine.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes['Material Output'].inputs['Surface'])
    return m


lens = clear_lens()
turn = {s: lamp(material('Turn signal ' + SIDE[s], (1, 1, .99), .22, 0, .5),
                {'turn_' + SIDE[s]: 4}, (1, .2, .006)) for s in SIDES}


def ease(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def curve(points):
    # Monotone cubic interpolation, flat at extrema.
    x, y = np.array(points, dtype=float).T
    d = np.diff(y) / np.diff(x)
    m = np.array([d[0]] + [2*a*b/(a+b) if a*b > 0 else 0 for a, b in zip(d, d[1:])] + [d[-1]])

    def sample(v):
        i = int(np.clip(np.searchsorted(x, v, 'right') - 1, 0, len(x) - 2))
        h = x[i+1] - x[i]
        t = min(1, max(0, (v - x[i]) / h))
        return (y[i] + (y[i+1]-y[i])*t*t*(3-2*t) + h*t*(1-t)*((1-t)*m[i] - t*m[i+1]))
    return sample


def fair(points, reach=.085):
    # Curvature-smooth version of curve(): paint reflections show every kink.
    raw, a, b = curve(points), points[0][0], points[-1][0]
    g = np.linspace(a, b, 1201)
    v = np.array([raw(x) for x in g])
    sigma = np.minimum(reach, .35*np.minimum(g-a, b-g)) + 1e-4
    k = np.exp(-.5*((g[None, :]-g[:, None])/sigma[:, None])**2)
    v = k @ v / k.sum(1)
    return lambda x: float(np.interp(x, g, v))


# Longitudinal curves, all in the unswept frame.
plan = fair([(0, .785), (.03, .808), (.09, .842), (.20, .880), (.45, .925), (1.1, .958), (1.75, .925), (2.4, .925), (3.0, .955),
               (3.75, .9748), (4.15, .955), (4.40, .922), (4.52, .888), (L, .872)])


def width(x):
    # Elliptic corners meet the bumpers with a continuous tangent.
    n, t = max(0, 1-x/.10), max(0, 1-(L-x)/.13)
    return plan(x) - .052*(1-sqrt(1-min(1, n)**2)) - .052*(1-sqrt(1-min(1, t)**2))


floor = curve([(0, .165), (.7, .155), (1.5, .135), (3.2, .115), (4.1, .145), (L, .175)])
crest_z = fair([(0, .445), (.03, .485), (.13, .553), (.32, .655), (.60, .752), (1.10, .822), (1.38, .826),
                 (1.62, .806), (2.15, .812), (2.75, .865), (3.10, .955), (3.35, .990),
                 (3.69, .938), (4.02, .888), (4.36, .842), (L, .830)])
crest_y = fair([(0, .60), (.12, .675), (.4, .73), (1.1, .775), (1.6, .795), (2.4, .81), (3.0, .79),
                 (3.4, .775), (3.8, .785), (4.3, .75), (L, .71)])
center_z = fair([(0, .435), (.03, .468), (.13, .530), (.35, .625), (.70, .715), (1.05, .795), (1.25, .835),
                  (1.8, .84), (2.7, .88), (3.2, .915), (3.6, .920), (4.0, .893), (4.38, .859), (L, .846)])


def front_sweep(a, z):
    plan = .30*a*a + .30*a**6
    return plan + .055*ease(.40, .27, z) - .040*ease(.27, .19, z)


# Tail outline by height: ducktail lip, tucked lamps, protruding bumper, diffuser.
tail_x = curve([(.12, .115), (.22, .070), (.36, .032), (.43, .012), (.51, .0), (.59, .014), (.68, .052),
                (.755, .092), (.805, .096), (.850, .076), (.92, .098)])


def back_sweep(a, z):
    return tail_x(z) + .27*a*a + .12*a**7


def sweep(x, y, z):
    a = abs(y)
    return (x + front_sweep(a, z)*ease(.95, 0, x) - back_sweep(a, z)*ease(L-.62, L, x))


def side_y(x, z):
    """Half width of the flank at a given height."""
    top, w = crest_z(x), width(x)
    axle = min(abs(x-a) for a in AX)
    near = exp(-(axle/.50)**4)
    y = w - (.075 - .045*near)*ease(.42, floor(x)-.02, z)
    # Shoulder rolls into the fender crest.
    start = min(.50, top-.12)
    t = min(1, max(0, (z-start)/(top-start)))
    y -= (w - crest_y(x))*(1-(1-t**2.5)**.62)
    # Air channel carved from the door towards the intake.
    along = ease(1.75, 2.95, x)*ease(3.36, 3.02, x)
    axis = .585 + .16*(x-1.9)/1.1
    y -= .084*along*exp(-((z-axis)/(.075+.03*along))**2)
    # Lower door tuck above the sill.
    door = ease(1.45, 1.95, x)*ease(3.35, 2.75, x)
    y -= .034*door*exp(-((z-.33)/.13)**2)
    # Rolled lip around the wheel openings.
    i = 0 if abs(x-AX[0]) < abs(x-AX[1]) else 1
    r = hypot(x-AX[i], max(0, z-RADIUS[i]))
    return y + .008*exp(-((r-ARCH[i]-.012)/.022)**2)


def side(x, z, s, d=0):
    y = side_y(x, z)
    return (sweep(x, y, z), s*(y+d), z)


def top(x, y, d=0):
    """Hood, cowl and engine deck between the fender crests."""
    a, w = abs(y), side_y(x, crest_z(x))
    c, m = crest_z(x), center_z(x)
    u = min(1, a/w)
    front = ease(.18, .62, x)*ease(1.62, 1.20, x)
    rear = ease(3.1, 3.45, x)*ease(4.45, 4.1, x)
    z = m + (c-m)*sin(pi/2*u**1.7)
    ur = .34 + .26*ease(.20, 1.25, x)               # hood crease, converging on the nose
    z += .015*front*exp(-(sqrt((u-ur)**2+.0002)-.014)/.13)
    z -= .021*front*exp(-((u-ur-.21)/.12)**2)       # valley beside the fender
    z -= .034*rear*exp(-((u-.60)/.20)**2)           # channel beside the engine cover
    z += .010*exp(-((u-.90)/.09)**2)*(front+rear)*(1-u**12)
    return (sweep(x, y, z), y, z+d)


def nose(y, z, d=0):
    return (sweep(0, y, z)-d, y, z)


def rear(y, z, d=0):
    return (sweep(L, y, z)+d, y, z)


# Headlamp in plan (x, |y|), before sweep: front corner, hood side, blunt tail, fender side.
LAMP = [(.150, .600), (.235, .549), (.600, .690), (.828, .750), (.850, .796), (.470, .828), (.262, .802), (.186, .735)]
LAMP_BOX = [(.194, .640), (.262, .611), (.395, .690), (.452, .758), (.442, .817), (.270, .794), (.203, .733)]
LAMP_STRIP = [(.550, .776), (.822, .760), (.842, .791), (.556, .817)]
MOUTH = [(-.69, .402), (.69, .402), (.822, .264), (.802, .222), (-.802, .222), (-.822, .264)]
OUTLET = [(.385, .722), (.58, .775), (.74, .795), (.74, .653), (.50, .650)]
SLOT = [(-.285, .690), (.285, .690), (.215, .652), (-.215, .652)]
DIFFUSER = [(-.815, .300), (-.700, .418), (-.310, .424), (-.245, .338), (.245, .338), (.310, .424), (.700, .418),
            (.815, .300), (.800, .08), (-.800, .08)]
INTAKE = [(2.955, .700), (3.035, .845), (3.12, .868), (3.395, .868), (3.24, .775), (3.045, .655)]


def in_poly(p, poly):
    inside = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:]+poly[:1]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2-x1)*(p[1]-y1)/(y2-y1)+x1:
            inside = not inside
    return inside


def outlines(is_rear):
    if not is_rear:
        return [[tuple(p) for p in rounded(MOUTH, .07)]]
    out = [[tuple(p) for p in rounded(SLOT, .25)], [tuple(p) for p in rounded(DIFFUSER, .10)]]
    return out + [[(s*y, z) for y, z in rounded(OUTLET, .14)] for s in SIDES]


def pocket(name, outline, project, lip, depth, wall, back, bead=.005, shrink=.97, bottom=None):
    """Recess behind an opening: painted lip, walls and a back face. project(y, z, d)."""
    # Short segments follow the curvature of the bodywork.
    pts = [tuple(a+(b-a)*t) for a, b in zip(np.array(outline), np.roll(outline, -1, 0))
           for t in seq(0, 1, max(1, int(hypot(*(b-a))/.012)), endpoint=False)]
    cy, cz = np.mean(pts, 0)
    shut = bottom is None
    if not shut:
        # Open underside: keep one run of points above the given height.
        gap = max(i for i, q in enumerate(pts) if q[1] < bottom)+1
        pts = [q for q in pts[gap:]+pts[:gap] if q[1] >= bottom]
    line(name+' bead', [project(y, z, 0) for y, z in pts], bead, paint, shut)
    ring = lambda k, d: [project(cy+(y-cy)*k, cz+(z-cz)*k, -d) for y, z in pts]
    surface(name+' lip', [ring(1, 0), ring(1-(1-shrink)*.4, lip)], paint, shut)
    surface(name+' wall', [ring(1-(1-shrink)*.4, lip), ring(shrink, depth)], wall, shut)
    mesh(name+' back', ring(shrink, depth), [tuple(range(len(pts)))], back, False)


def shell():
    stations = list(seq(0, L, 420)) + list(seq(.12, .90, 170))
    lamp_hole = [tuple(p) for p in rounded(LAMP, .06)]
    stations.extend(.10*(1-cos(t)) for t in seq(0, pi/2, 40))
    stations.extend(L-.13*(1-cos(t)) for t in seq(0, pi/2, 40))
    for a, r in zip(AX, ARCH):
        stations.extend(a + r*sin(t) for t in seq(-pi/2, pi/2, 121))
    stations = sorted(set(round(x, 6) for x in stations))
    deck, flanks = [], {s: [] for s in SIDES}
    levels = 96
    for x in stations:
        low = floor(x)
        for a, r, R in zip(AX, ARCH, RADIUS):
            if abs(x-a) <= r:
                low = max(low, R + sqrt(max(0, r*r-(x-a)**2)))
        for s in SIDES:
            flanks[s].append([side(x, z, s) for z in low+(crest_z(x)-low)*np.sin(seq(0, pi/2, levels))])
        w = side_y(x, crest_z(x))
        deck.append([top(x, v*w) for v in seq(-1, 1, 331)])
    deck = np.array(deck)
    n, m, _ = deck.shape
    faces = []
    for i in range(n-1):
        x = (stations[i]+stations[i+1])/2
        for j in range(m-1):
            if .1 < x < .9 and in_poly((x, abs(deck[i, j, 1]+deck[i, j+1, 1])/2), lamp_hole):
                continue
            faces.append((i*m+j, (i+1)*m+j, (i+1)*m+j+1, i*m+j+1))
    mesh('Hood and deck', deck.reshape(-1, 3).tolist(), faces, paint)
    outline = [tuple(p) for p in rounded(INTAKE, .22)]
    for s in SIDES:
        rows = np.array(flanks[s])
        n, m, _ = rows.shape
        faces = []
        for i in range(n-1):
            for j in range(m-1):
                q = rows[i:i+2, j:j+2].reshape(-1, 3).mean(0)
                if in_poly((q[0], q[2]), outline):
                    continue
                x = (stations[i]+stations[i+1])/2
                if .1 < x < .9 and q[2] > crest_z(x)-.16 and in_poly((x, abs(q[1])), lamp_hole):
                    continue
                f = (i*m+j, i*m+j+1, (i+1)*m+j+1, (i+1)*m+j)
                faces.append(f[::-1] if s < 0 else f)
        mesh('Flank '+SIDE[s], rows.reshape(-1, 3).tolist(), faces, paint)
        rim = [r[0] for r in flanks[s]]
        inner = [(x, y-s*.022, z+.002) for x, y, z in rim]
        surface('Return lip', [rim, inner], paint)
        surface('Wheel well', [inner, [(x, s*.56, z) for x, y, z in rim]], dark)
        for a in AX:
            block('Inner liner', (a, s*.545, .45), (.66, .05, .46), dark)
    for is_rear in (False, True):
        x = L if is_rear else 0
        rows = []
        for u in seq(0, 1, 170):
            row = []
            for v in seq(-1, 1, 271):
                w = side_y(x, crest_z(x))
                zt = top(x, v*w)[2]
                z = floor(x)*(1-u) + zt*u
                y = v*side_y(x, min(z, crest_z(x)))
                row.append((sweep(x, y, z), y, z))
            rows.append(row)
        grid = np.array(rows)
        n, m, _ = grid.shape
        holes, faces = outlines(is_rear), []
        mid = (grid[:-1, :-1]+grid[1:, :-1]+grid[:-1, 1:]+grid[1:, 1:])/4
        for i in range(n-1):
            for j in range(m-1):
                if any(in_poly((mid[i, j, 1], mid[i, j, 2]), h) for h in holes):
                    continue
                f = (i*m+j, i*m+j+1, (i+1)*m+j+1, (i+1)*m+j)
                faces.append(f if is_rear else f[::-1])
        mesh('Tail skin' if is_rear else 'Nose skin', grid.reshape(-1, 3).tolist(), faces, paint)
    block('Undertray', (2.35, 0, .185), (3.7, 1.2, .05), dark, .015)


# Greenhouse. Ridge measured on the profile, side glass leans inwards.
ridge = fair([(1.13, .815), (1.30, .895), (1.52, 1.000), (1.75, 1.103), (1.99, 1.178), (2.20, 1.207),
               (2.37, 1.2146), (2.60, 1.200), (2.86, 1.162), (3.28, 1.040), (3.74, .925), (3.86, .885)])
cab = fair([(1.13, .79), (1.6, .805), (2.2, .812), (2.75, .785), (3.05, .705), (3.35, .570), (3.80, .43)])
SILL = .79


def rail(x):
    return cab(x) - .52*(ridge(x)-.045-SILL) - .05


def roof(x, y, d=0):
    return (x, y, ridge(x) - .040*(y/rail(x))**2 + d)


def flank(x, z, s, d=0):
    lean = .52 + .10*ease(1.0, 1.2, z)
    return (x, s*(cab(x) - lean*(z-SILL) + d), z)


def greenhouse():
    rows = []
    for x in seq(1.13, 3.86, 240):
        w, z = rail(x), ridge(x)-.040
        p, q = np.array((x, w, z)), np.array((x, w+.045, z-.008))
        r = np.array(flank(x, z-.080, 1))
        corner = [(1-t)**2*p + 2*t*(1-t)*q + t*t*r for t in seq(0, 1, 13)]
        half = ([roof(x, y) for y in seq(0, w, 28)[:-1]] + corner +
                [flank(x, h, 1) for h in seq(z-.080, min(z-.09, SILL-.10+.14*ease(2.45, 2.85, x)), 14)[1:]])
        rows.append([(a, -b, c) for a, b, c in half[:0:-1]]+half)
    surface('Cabin shell', rows, paint, reverse=True)
    for name, x0, x1, bow0, bow1 in (('Windshield', 1.180, 1.905, .235, .105),
                                     ('Engine cover glass', 2.88, 3.700, .06, -.03)):
        grid = []
        for t in seq(0, 1, 56):
            row = []
            for v in seq(-1, 1, 80):
                a, b = x0+bow0*v*v, x1+bow1*v*v
                x = a+t*(b-a)
                taper = 1-.20*t if name.startswith('Engine') else 1
                row.append(roof(x, (rail(x)-.004)*v*taper, .003))
            grid.append(row)
        surface(name, grid, glass, reverse=True)
        for edge in (grid[0], grid[-1], [r[0] for r in grid], [r[-1] for r in grid]):
            line('Glass seal', edge, .0045, black)
    # Black cowl between the hood and the glass.
    surface('Cowl', [[roof(max(1.132, 1.180+.235*v*v-gap), (rail(1.180+.235*v*v)-.004)*v, .0022) for v in seq(-1, 1, 80)]
                     for gap in seq(.115, -.004, 10)], trim, reverse=True)
    for s in SIDES:
        put = lambda x, z: flank(x, z, s, .004)
        door = [(1.540, .782), (1.80, .938), (2.050, 1.050), (2.40, 1.106), (2.68, 1.082),
                (2.722, .866), (2.147, .812)]
        quarter = [(2.745, .872), (2.705, 1.076), (2.90, 1.030), (3.13, .962), (3.08, .944)]
        # Dark air vents between the engine cover and the quarter panels.
        panel('Cover vent', [(2.915, .004), (2.950, .115), (3.30, .050), (3.52, .010), (3.52, .004)],
              lambda x, t: roof(x, s*(rail(x)-t), .007), shelf, None, .003, .08, 11)
        panel('Door glass', door, put, glass, black, .009, .16, 21)
        panel('Quarter glass', quarter, put, glass, black, .008, .14, 15)


def wipers():
    for y0, y1 in ((-.60, -.03), (.03, .62)):
        path = []
        for t in seq(0, 1, 24):
            y = y0+(y1-y0)*t
            path.append(roof(1.180+.235*(y/rail(1.25))**2+.028+.030*sin(pi*t), y, .012))
        line('Wiper', path, .0055, black)


def wheel(i, s):
    x, y, R = AX[i], TRACK[i], RADIUS[i]
    w = .1225 if i == 0 else .1525

    def pos(a, r, t):
        return (x+r*cos(a), s*(y+t), max(.0005, R+r*sin(a)))

    def spin(name, profile, mat, steps=128):
        surface(name, [[pos(a, r, t) for a in seq(0, 2*pi, steps, endpoint=False)]
                       for r, t in profile], mat, True, reverse=s > 0)
    shoulder = R-.006
    tread = [(.256, -w+.012), (.292, -w), (R-.02, -w+.004), (shoulder, -w+.018)]
    for v in seq(-w+.045, w-.045, 4):
        tread += [(R, v-.0065), (R-.006, v-.005), (R-.006, v+.005), (R, v+.0065)]
    tread += [(shoulder, w-.018), (R-.014, w-.007), (R-.03, w-.001), (.290, w), (.268, w-.003), (.255, w-.010)]
    spin('Tyre', tread, rubber, 180)
    for r in (.274, .279, .312):
        spin('Sidewall rib', [(r, w-.002), (r+.001, w+.0008), (r+.002, w-.002)], rubber)
    spin('Barrel', [(.262, -w), (.262, w-.008), (.254, w-.003), (.243, w-.010), (.238, w-.045), (.238, -w)], alloy)
    spin('Rim edge', [(.2615, w-.010), (.2600, w-.0045), (.2555, w-.0020), (.2520, w-.0035)], edge)
    rotor = .199 if i == 0 else .180
    disc = w-.085
    spin('Disc', [(.07, disc-.028), (rotor, disc-.028), (rotor, disc), (.07, disc)], ceramic)
    spin('Disc hat', [(.10, disc+.001), (.095, disc+.010), (.02, disc+.012)], trim)
    for j in range(30):
        for k in range(3):
            a = (j+k*.33)*2*pi/30
            line('Drilling', [pos(a, rotor-.018-k*.022, t) for t in (disc-.001, disc+.0012)], .0036, dark)
    rows = []
    for a in seq(-.62, .62, 22):
        a += 0 if i == 0 else pi
        rows.append([pos(a, r, t) for r, t in ((rotor-.062, disc+.008), (rotor-.058, disc+.036),
                    (rotor+.006, disc+.040), (rotor+.020, disc+.030), (rotor+.022, disc-.03))])
    surface('Caliper', rows, yellow)
    face = w-.020
    spin('Hub', [(.001, face-.030), (.060, face-.030), (.070, face-.045), (.070, face-.075)], alloy)
    spin('Cap', [(.001, face-.022), (.026, face-.023), (.030, face-.031)], black)
    # Offsets measured on the profile photo: hub, widest point, rim.
    offset = curve([(.040, .013), (.062, .020), (.100, .0365), (.130, .0375), (.180, .0315), (.250, .0225)])
    front = curve([(.040, face-.034), (.100, face-.018), (.180, face-.008), (.250, face-.003)])
    for j in range(5):
        a = j*2*pi/5+(-pi/2 if i == 0 else pi/2)
        line('Wheel bolt', [pos(a, .052, t) for t in (face-.036, face-.020)], .0085, steel)
        for sign in SIDES:
            at = lambda r, o, t: pos(a+sign*o/r, r, t)
            body, bright = [], []
            for r in seq(.040, .250, 26):
                o, t = offset(r), front(r)
                k = ease(.20, .25, r)
                body.append([at(r, o-.0065, t-.040), at(r, o-.0030, t-.002), at(r, o+.0030, t-.002),
                             at(r, o+.0125+.010*k, t-.026), at(r, o+.0135+.010*k, t-.040)])
                bright.append([at(r, o-.0031, t-.0022), at(r, o-.0024, t), at(r, o+.0024, t), at(r, o+.0031, t-.0022)])
            surface('Petal blade', body, alloy)
            surface('Petal edge', bright, edge)


def lattice(name, pts, pitch, project, mat):
    # Fine mesh of open cells inside a polygon.
    poly = [tuple(p) for p in pts]
    lo, hi = np.array(poly).min(0), np.array(poly).max(0)
    verts, faces = [], []
    for j, z in enumerate(np.arange(lo[1], hi[1], pitch*.5)):
        for y in np.arange(lo[0]+(j % 2)*pitch*.5, hi[0], pitch):
            if not in_poly((y, z), poly):
                continue
            v = len(verts)
            for k in (1, .74):
                for a in range(4):
                    verts.append(project(y+pitch*.5*k*cos(a*pi/2), z+pitch*.5*k*sin(a*pi/2)))
            faces += [tuple(v+t for t in (a, (a+1) % 4, (a+1) % 4+4, a+4)) for a in range(4)]
    mesh(name, verts, faces, mat, True)


def lamp_skin():
    """Body height as a function of plan position, over the crest and down the fender."""
    xs, ys = seq(.10, .92, 165), seq(.48, .87, 118)
    grid = []
    for x in xs:
        c = crest_z(x)
        w, zs = side_y(x, c), seq(c-.30, c, 140)
        wide = np.maximum.accumulate([side_y(x, z) for z in zs[::-1]])
        grid.append([top(x, y)[2] if y <= w else float(np.interp(y, wide, zs[::-1])) for y in ys])
    grid = np.array(grid)

    def height(x, y):
        a = min(163.999, max(0, (x-xs[0])/(xs[1]-xs[0])))
        b = min(116.999, max(0, (y-ys[0])/(ys[1]-ys[0])))
        i, j = int(a), int(b)
        a, b = a-i, b-j
        return ((grid[i, j]*(1-b)+grid[i, j+1]*b)*(1-a) + (grid[i+1, j]*(1-b)+grid[i+1, j+1]*b)*a)

    def point(x, y):
        z = height(x, y)
        return np.array((sweep(x, y, z), y, z))

    def at(x, y, d=0):
        e = .008
        n = np.cross(point(x+e, y)-point(x-e, y), point(x, y+e)-point(x, y-e))
        return point(x, y) + d*n/np.linalg.norm(n)
    return at


def dense(poly, rounding, step=.007):
    p = rounded(poly, rounding)
    return [tuple(a+(b-a)*t) for a, b in zip(p, np.roll(p, -1, 0))
            for t in seq(0, 1, max(1, int(hypot(*(b-a))/step)), endpoint=False)]


def headlamp(s, skin):
    on = lambda x, y, d=0: (lambda p: (p[0], s*p[1], p[2]))(skin(x, y, d))
    edge_line, box, strip = dense(LAMP, .06), dense(LAMP_BOX, .22), dense(LAMP_STRIP, .16)

    def patch(name, outline, holes, depth, mat, step=.0035):
        lo, hi = np.min(outline, 0), np.max(outline, 0)
        xs, ys = np.arange(lo[0], hi[0]+step, step), np.arange(lo[1], hi[1]+step, step)
        index, verts, faces = {}, [], []

        def vertex(i, j):
            if (i, j) not in index:
                index[i, j] = len(verts)
                verts.append(on(xs[0]+i*step, ys[0]+j*step, depth))
            return index[i, j]
        for i in range(len(xs)-1):
            for j in range(len(ys)-1):
                q = (xs[0]+(i+.5)*step, ys[0]+(j+.5)*step)
                if in_poly(q, outline) and not any(in_poly(q, h) for h in holes):
                    f = (vertex(i, j), vertex(i+1, j), vertex(i+1, j+1), vertex(i, j+1))
                    faces.append(f if s > 0 else f[::-1])
        mesh(name, verts, faces, mat)

    def well(name, outline, start, depth, shrink, wall, floor):
        c = np.mean(outline, 0)
        ring = lambda k, d: [on(*(c+(np.array(p)-c)*k), d) for p in outline]
        surface(name+' wall', [ring(1, start), ring((1+shrink)/2, (start+depth)/2), ring(shrink, depth)], wall, True)
        surface(name+' floor', [ring(k, depth) for k in (shrink, shrink*.5, .001)], floor, True)
        line(name+' edge', ring(1, start), .0016, bezel, True)

    # Shell of the lamp: gap, side wall and dark frame around both wells.
    line('Lamp gap', [on(*p, -.0008) for p in edge_line], .0029, dark, True)
    surface('Lamp wall', [[on(*p, d) for p in edge_line] for d in (0, -.013)], frame, True)
    patch('Lamp frame', edge_line, [box, strip], -.012, frame)
    # Satin blade between the hood edge and the lit parts.
    blade = [(.262, .574), (.600, .703), (.815, .755), (.818, .757), (.545, .771), (.466, .748), (.402, .680), (.272, .598)]
    panel('Lamp blade', blade, lambda x, y: on(x, y, -.0085), bezel, None, .001, .05, 15)
    # Main well: chrome reflector in front, projector behind it.
    well('Lamp box', box, -.012, -.072, .95, frame, channel)
    rise = lambda x: -.056+.034*ease(.355, .205, x)**1.6
    panel('Reflector', [(.202, .647), (.264, .620), (.342, .667), (.356, .715), (.350, .798), (.274, .787), (.210, .732)],
          lambda x, y: on(x, y, rise(x)), reflector, None, .001, .16, 15)
    line('Reflector ledge', [on(x, y, -.020) for x, y in ((.201, .648), (.199, .692), (.208, .732), (.270, .786), (.345, .797))],
         .0046, edge)
    c = np.array(on(.398, .757, -.036))
    aim = np.array((-1, s*.10, .20))/hypot(1, .10, .20)
    right = np.cross(aim, (0, 0, 1))
    right /= np.linalg.norm(right)
    up = np.cross(right, aim)
    circle = lambda r, d: [tuple(c+aim*d+right*r*cos(t)+up*r*sin(t)) for t in seq(0, 2*pi, 48, endpoint=False)]
    surface('Projector lens', [circle(.0295*cos(t), .017*sin(t)) for t in seq(0, pi/2-.01, 12)], projector, True, reverse=True)
    surface('Projector barrel', [circle(.030, 0), circle(.0345, .003), circle(.0365, -.002), circle(.0365, -.045)], bezel, True)
    line('Projector ring', circle(.0325, .003), .0022, edge, True)
    # White marker that hides the turn signal.
    panel('Turn block', [(.466, .787), (.534, .786), (.539, .815), (.470, .8205)], lambda x, y: on(x, y, -.0070), turn[s], bezel, .0012, .20, 7)
    # Silver channel with six chevron LEDs.
    well('LED channel', strip, -.012, -.030, .97, frame, channel)
    for i in range(6):
        x = .580+.0470*i
        y, h = .7965-.0205*i/5, .0165-.0040*i/5
        panel('LED cup', [(x-.016, y-h), (x+.013, y-h*.35), (x+.013, y+h*.35), (x-.016, y+h)],
              lambda a, b: on(a, b, -.0245), edge, None, .001, .15, 5)
        for k in SIDES:
            line('LED chevron', [on(x-.014+.021*t, y+k*h*(.90-.70*t), -.0180) for t in seq(0, 1, 6)], .0042, led)
    # Clear cover flush with the body.
    patch('Lamp cover', edge_line, [], 0, lens, .006)


def front_end():
    skin = lamp_skin()
    for s in SIDES:
        on = lambda d: (lambda y, z: nose(s*y, z, d))
        mesh_area = [(.205, .398), (.685, .398), (.812, .262), (.795, .226), (.215, .226)]
        lattice('Intake mesh', mesh_area, .017, on(-.060), trim)
        # Wedge pillars between the centre and side intakes.
        rows = []
        for z in seq(.215, .408, 12):
            k = .020*ease(.215, .40, z)
            q = lambda y, d: (nose(y, z)[0]+d, s*y, z)
            rows.append([q(.146-k, .115), q(.150-k, .012), q(.158-k, .003), q(.186-k, .003), q(.194-k, .012), (nose(.24, z)[0]+.115, s*.240, z)])
        surface('Intake pillar', rows, paint, reverse=s > 0)
        # Upturned facet at each end of the splitter.
        panel('Splitter wing', [(.665, .206), (.812, .285), (.842, .250), (.836, .196)], on(.010), paint, paint, .003, .06, 9)
        headlamp(s, skin)
        # Washer cover under the lamp.
        washer = rounded([(.700, .492), (.765, .492), (.765, .528), (.700, .528)], .3)
        line('Washer cover', [nose(s*y, z, .0002) for y, z in washer], .0010, dark, True)
        out = nose(s*.68, .60, .05)
        beam('Low beam '+SIDE[s], (out[0]+.12, s*.68, .66), (-1, s*.03, -.075), {'low': 130}, 92)
        beam('High beam '+SIDE[s], (out[0]+.12, s*.62, .66), (-1, 0, -.012), {'high': 420}, 26)
        line('Hood side gap', [top(x, s*(.752-.049*ease(.83, 1.20, x)), .0006) for x in seq(.835, 1.20, 34)], .0014, dark)
    line('Hood front gap', [top(.222, y, .0006) for y in seq(-.55, .55, 90)], .0014, dark)
    pocket('Mouth', outlines(False)[0], nose, .030, .125, dark, dark, .006)
    for z in (.262, .310, .358):
        line('Radar slat', [nose(y, z, -.085) for y in seq(-.135, .135, 12)], .010, black)
    surface('Splitter', [[(sweep(0, y, .19)+dx+.030*abs(y/.80)**8, y, z) for y in seq(-.80, .80, 120)]
                         for dx, z in ((.130, .226), (.02, .216), (-.018, .207), (-.026, .196), (-.018, .180), (.14, .160))],
            paint, True)
    # Laid along the hood tip by arc length, so the artwork keeps its proportions.
    arc_x = seq(0, .34, 240)
    arc = np.array([top(x, 0) for x in arc_x])
    run = np.concatenate(([0], np.cumsum(np.hypot(np.diff(arc[:, 0]), np.diff(arc[:, 2])))))
    middle = float(np.interp(.105, arc_x, run))

    def hood_tip(y, v, d):
        x = float(np.interp(middle+v*1.15, run, arc_x))
        a, b = top(x-.004, y), top(x+.004, y)
        dx, dz = b[0]-a[0], b[2]-a[2]
        n = hypot(dx, dz)
        return ((a[0]+b[0])/2-d*dz/n, y, (a[2]+b[2])/2+d*dx/n)
    shield('Front shield', hood_tip, (0, 0), .118, -1, black, badge_front, steel, .0015)


def body_side():
    for s in SIDES:
        path = [(1.545, .800), (1.500, .700), (1.500, .420), (1.560, .200), (2.560, .205), (2.700, .285),
                (2.835, .480), (2.862, .620), (2.800, .790), (2.745, .862)]
        smooth = rounded(path, .30, 7)[4:-4]
        line('Door gap', [side(x, z, s, .0008) for a, b in zip(smooth, smooth[1:]) for x, z in seq(a, b, 5)],
             .0022, dark)
        # Intake duct: rolled lip, deep recess and horizontal flap.
        rim = [side(x, z, s, .001) for x, z in rounded(INTAKE, .22)]
        line('Intake lip', rim, .007, paint, True)
        inner = [(x+.09, y-s*.13, z-.005) for x, y, z in rim]
        surface('Intake duct', [rim, [(x+.03, y-s*.05, z) for x, y, z in rim], inner], trim, True)
        mesh('Intake core', inner, [tuple(range(len(inner)))], dark, False)
        rows = []
        for t in seq(0, 1, 14):
            x = 2.990+.345*t
            y = side_y(x, .755)
            rows.append([(x, s*(y+d), .748+.050*t+h) for d, h in
                         ((-.012, 0), (-.018, .016), (-.12, .024), (-.12, -.014), (-.018, -.013))])
        surface('Intake flap', rows, paint, True)
        block('Handle', side(2.690, .608, s, .003), (.140, .014, .026), paint, .006)
        line('Lower crease', [side(x, .352+.012*(x-2.9), s, .001) for x in seq(2.80, 3.34, 30)], .0018, dark)
        # Unlit metal version on the fenders. The eagle keeps its reading direction.
        shield('Fender shield '+SIDE[s], lambda a, z, d: side(a, z, s, d), (1.432, .700), .098, -s,
               black, steel, steel, .002)
        rows = []
        for x in seq(1.47, 3.36, 70):
            k = ease(1.47, 1.7, x)*ease(3.36, 3.0, x)
            zt = .165+.085*ease(1.5, 3.4, x)
            y = side_y(x, zt)
            rows.append([(x, s*b, z) for b, z in ((y-.015, zt+.012), (y+.006, zt), (y+.014+.010*k, .5*zt+.066),
                                                  (y+.026+.012*k, .130), (y+.022+.012*k, .118), (y-.14, .118))])
        surface('Sill blade', rows, trim)
        # Mirror on a curved arm.
        line('Mirror arm', [(1.62, s*.830, .800), (1.66, s*.900, .800), (1.72, s*.965, .835)], .013, paint)
        shell_rows, face_rows = [], []
        for t in seq(0, 1, 26):
            # Superellipse sections taper from the arm to a rounded outer tip.
            k = max(.02, (1-abs(2*t-1)**3.2)**.5)*(1-.16*t)
            centre = (1.765+.030*t, s*(.920+.215*t), .862+.012*t)
            ring = []
            for a in seq(0, 2*pi, 40, endpoint=False):
                u, v = cos(a), sin(a)
                q = lambda c: abs(c)**.72*(1 if c > 0 else -1)
                depth = .042 if u > 0 else .085
                ring.append((centre[0]+depth*k*q(u), centre[1], centre[2]+.062*k*q(v)))
            shell_rows.append(ring)
            if .10 < t < .90:
                face_rows.append([(centre[0]+.0435*k, centre[1], centre[2]+.040*k*h) for h in (-1, -.4, .4, 1)])
        surface('Mirror housing', shell_rows, paint, True)
        surface('Mirror glass', face_rows, steel)
        line('Rear bumper seam', [side(x, z, s, .001) for x, z in zip(seq(4.10, 4.42, 20), seq(.545, .640, 20))], .0016, dark)
    line('Fuel flap', [side(3.516+.066*cos(t), .775+.066*sin(t), 1, .001) for t in seq(0, 2*pi, 60)], .0018, dark)


def tail_end():
    on = lambda d: (lambda y, z: rear(y, z, d))
    # Ducktail with blown spoiler slot.
    shield('Rear shield', lambda y, z, d: rear(y, z, d+.004), (0, .765), .104, 1, black, badge_rear, steel, .003)
    pocket('Spoiler slot', outlines(True)[0], rear, .010, .050, dark, dark, .004, .90)
    panel('Plate', [(-.26, .600), (.26, .600), (.26, .490), (-.26, .490)], on(.006), black, trim, .003, .05, 9)
    nameplate(spec['name'], lambda y, z, d: rear(y, z, .006+d), (0, .545), (.44, .056), letters)
    line('Deck shutline', [rear(y, .822-.018*(y/.6)**2, .001) for y in seq(-.62, .62, 60)], .0012, dark)
    pocket('Diffuser', outlines(True)[1], rear, .022, .150, trim, dark, .006, .985, .235)
    edge_z = lambda y: .232+.030*(abs(y)/.8)**3
    edge_x = lambda y: rear(y, .26)[0]-.004
    # Undertray ramp ending in a carbon blade below the tailpipes.
    surface('Diffuser ramp', [[(3.98+(edge_x(y)-3.98)*t, y, .135+(edge_z(y)-.135)*t**1.5+h) for y in seq(-.79, .79, 90)]
                              for t, h in [(t, 0) for t in seq(0, 1, 16)]+[(1, .010), (.88, .016)]], trim)
    line('Diffuser blade', [(edge_x(y), y, edge_z(y)+.004) for y in seq(-.79, .79, 90)], .0065, black)
    for s in SIDES:
        mesh_area = [(.335, .412), (.690, .406), (.795, .300), (.780, .262), (.270, .245), (.262, .330)]
        lattice('Outlet mesh', mesh_area, .017, lambda y, z: rear(s*y, z, -.055), trim)
        for y, low, run in ((.205, .100, .34), (.400, .112, .27), (.585, .126, .20)):
            x, z = edge_x(y)-.004, edge_z(y)
            prof = [(x-run, z-.055), (x, z), (x+.004, z-.030), (x-.022, low+.012), (x-.050, low), (x-run, .120)]
            verts = [(a, s*y+t, b) for t in (-.0065, .0065) for a, b in prof]
            n = len(prof)
            mesh('Diffuser fin', verts, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))] +
                 [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], trim, False)
    block('Fog lamp', (L-.030, 0, .232), (.07, .110, .150), black, .022)
    for i in range(3):
        for j in range(4):
            oval('Fog cell', (L+.005, (i-1)*.026, .185+j*.030), (.004, .008, .008), bowl)
    for s in SIDES:
        # Air outlet beside a single round lamp.
        pocket('Lamp outlet', [(s*a, b) for a, b in rounded(OUTLET, .14)], rear, .004, .075, shelf, dark, .004, .84)
        c = np.array(rear(s*.715, .727, .010))
        cy, cz, e = .715, .727, .085
        gy = (rear(s*(cy+e), cz)[0]-rear(s*(cy-e), cz)[0])/(2*e)
        gz = (rear(s*cy, cz+e)[0]-rear(s*cy, cz-e)[0])/(2*e)
        flat = lambda y, z: c[0]+gy*(abs(y)-cy)+gz*(z-cz)
        circle = lambda r: [(s*(cy+r*cos(t)), cz+r*sin(t)) for t in seq(0, 2*pi, 64, endpoint=False)]
        # Clear the outlet panel everywhere, not only at the centre.
        lift = max(rear(y, z, .012)[0]-flat(y, z) for r in (.05, .09) for y, z in circle(r))
        ring = lambda r, d: [(flat(y, z)+lift+d-.012, y, z) for y, z in circle(r)]
        surface('Lamp bezel', [ring(.096, -.06), ring(.096, .012), ring(.090, .018), ring(.081, .012)], black, True)
        surface('Lamp ring', [ring(.081, .012), ring(.075, .021), ring(.063, .021), ring(.058, .010)], tail[s], True)
        surface('Lamp lens', [ring(.058, .010), ring(.035, .016), ring(.001, .018)], glass, True)
        line('Turn ring', ring(.044, .017), .004, turn[s], True)
        # Single round tailpipe per side, inside a dark sleeve.
        x = rear(s*.425, .372)[0]
        pipe = lambda r, d: [(x+d, s*.425+r*cos(t), .372+r*sin(t)) for t in seq(0, 2*pi, 56, endpoint=False)]
        surface('Tailpipe', [pipe(.056, -.10), pipe(.058, .030), pipe(.055, .038), pipe(.050, .035), pipe(.048, .012)], steel, True)
        surface('Tailpipe bore', [pipe(.048, .012), pipe(.047, -.10)], dark, True)
        surface('Pipe sleeve', [pipe(.070, -.10), pipe(.070, .004), pipe(.064, .008), pipe(.060, -.02)], black, True)
        mesh('Pipe shadow', pipe(.048, -.06), [tuple(range(56))], dark, False)


def group(name, fn, *args):
    scene = bpy.context.scene
    known = set(scene.objects)
    fn(*args)
    coll = bpy.data.collections.new(name)
    scene.collection.children.link(coll)
    for obj in set(scene.objects)-known:
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        coll.objects.link(obj)


group('Body', shell)
group('Greenhouse', greenhouse)
group('Wipers', wipers)
for axle in range(2):
    for sign in SIDES:
        group(('Front ' if axle == 0 else 'Rear ')+SIDE[sign], wheel, axle, sign)
group('Front end', front_end)
group('Body side', body_side)
group('Tail', tail_end)

scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
camera = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
scene.collection.objects.link(camera)
scene.camera = camera
bpy.context.view_layer.update()
body = [o for o in scene.objects if o.name.startswith(('Flank', 'Hood and', 'Nose skin', 'Tail skin', 'Cabin'))]
box = np.array([o.matrix_world @ v.co for o in body for v in o.data.vertices])
print('Body size', dict(zip(('length', 'width', 'top'), (box.max(0)-box.min(0))[:2].round(3).tolist()+[round(float(box[:, 2].max()), 3)])))
out = Path(os.getenv('SPRINT_HEAVY', ROOT / '_out')).resolve() / VEHICLE.relative_to(ROOT)
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out / 'Ferrari-488-GTB-2015.blend'), compress=True)
