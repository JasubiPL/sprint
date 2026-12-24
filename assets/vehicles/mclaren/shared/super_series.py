"""McLaren 720S and 750S bodies. Metres, X from nose to tail, front faces -X.

Run it through each car's model.py, which defines VEHICLE. Curves come from a
side photo with a fitted camera and two three-quarter photos solved together.
"""
import json
import os
import sys
from math import cos, exp, hypot, pi, sin, sqrt
from pathlib import Path

ROOT = VEHICLE.parents[3]  # noqa: F821 - given by model.py
sys.path.insert(0, str(ROOT / 'tools/blender/shared'))
from vehicle_geometry import bpy, np, mesh, surface, material, line, block, oval, panel, rounded
from vehicle_lights import switches, lamp, beam
from badge import shield
from plate import nameplate
from body_tools import ease, curve, fair, dense, clear_lens, group, seq
from skin import Skin, cut, full, honeycomb
from active_wing import pose, joint, attach

bpy.ops.wm.read_factory_settings(use_empty=True)
spec = json.loads((VEHICLE / 'vehicle.json').read_text(encoding='utf-8'))  # noqa: F821
dims, est = spec['dimensions_m'], spec['estimated_m']
NEW = spec['variant'] == '750S'
L = dims['length'] - est.get('front_lip', 0)  # the 750S lip reaches ahead of the shared body
AX = (est['front_axle_from_nose'], est['front_axle_from_nose'] + dims['wheelbase'])
TRACK = (dims['front_track'] / 2, dims['rear_track'] / 2 - .008)
RADIUS = (est['front_wheel_radius'], est['rear_wheel_radius'])
ARCH = (.372, .392)
SIDES = (-1, 1)
SIDE = {-1: 'left', 1: 'right'}

paint = (material('Papaya spark | clear coat', (.86, .255, .004), .28, .12, 1) if NEW else
         material('Glacier white | clear coat', (.66, .68, .71), .28, .25, 1))
black = material('Piano black', (.006, .007, .009), .16, 0, .6)
glass = material('Privacy glass | opaque', (.003, .005, .008), .05)
rubber = material('Soft compound', (.018, .019, .021), .7)
dark = material('Recess', (.0012, .0013, .0016), .9)
trim = material('Graphite aero', (.011, .0115, .0125), .38, 0, .3)
grille = material('Grille satin', (.020, .021, .023), .42, .2)
alloy = material('Machined alloy', *(((.040, .041, .043), .34, .7, .2) if NEW else ((.17, .165, .158), .24, .95)))
grey = material('Graphite alloy', (.060, .060, .061), .32, .9)
steel = material('Polished steel', (.62, .61, .58), .12, 1)
exhaust = material('Exhaust titanium', (.33, .29, .25), .24, 1)
ceramic = material('Carbon ceramic', (.13, .125, .12), .42, .6)
letters = material('Plate letters', (.80, .81, .82), .35, 0, .3)
caliper = material('Caliper', (.75, .15, .003) if NEW else (.55, .006, .006), .3, .05, .6)
bezel = material('Lamp satin aluminium', (.34, .35, .37), .28, .85, .3)
smoke = material('Lamp smoked chrome', (.085, .09, .10), .20, .85, .6)
chrome = material('Lamp chrome', (.80, .81, .82), .14, 1)
switches()
pose('rest')
led = lamp(material('White LED', (.93, .95, 1), .18, 0, .6), {'drl': 7}, (.80, .91, 1))
projector = lamp(material('Projector lens', (.05, .06, .075), .04, .2, 1), {'low': 34, 'high': 50}, (.84, .92, 1))
ruby = lamp(material('Reflector ruby', (.30, .003, .003), .14, 0, 1), {'tail': .05, 'brake': .5}, (1, .012, .004))
stop = lamp(material('High brake lamp', (.22, .003, .003), .18, 0, .6), {'brake': 14}, (1, .008, .003))
reverse = lamp(material('Reverse lens', (.22, .23, .24), .12, .5, 1), {'reverse': 9}, (1, .97, .92))
tail = {s: lamp(material('Light guide ' + SIDE[s], (.36, .003, .002), .2, .1, .5),
                {'tail': 2.6, 'brake': 14}, (1, .010, .004)) for s in SIDES}
badge_front = lamp(material('Badge light front', (.78, .80, .82), .25, 0, .3), {'badge': 3}, (.86, .93, 1))
badge_rear = lamp(material('Badge light rear', (.78, .76, .75), .25, 0, .3), {'badge': 3.2}, (1, .02, .008))
turn = {s: lamp(material('Turn signal ' + SIDE[s], (.09, .030, .006), .16, 0, .9),
                {'turn_' + SIDE[s]: 5}, (1, .2, .006)) for s in SIDES}
lens = clear_lens()

# Longitudinal curves, all in the unswept frame.
plan = fair([(0, .748), (.05, .785), (.2, .855), (.5, .925), (1.09, .960), (1.6, .925), (2.2, .90), (2.8, .925),
             (3.3, .957), (3.76, .966), (4.1, .969), (4.22, .954), (4.36, .912), (L, .858)])


def width(x):
    # Elliptic corners meet the bumpers with a continuous tangent.
    n, t = max(0, 1-x/.10), max(0, 1-(L-x)/.13)
    return plan(x) - .050*(1-sqrt(1-min(1, n)**2)) - .050*(1-sqrt(1-min(1, t)**2))


floor = fair([(0, .165), (.7, .125), (1.5, .115), (3.2, .125), (4.1, .20 if NEW else .19), (L, .268 if NEW else .24)])
crest_z = fair([(0, .448), (.012, .500), (.085, .582), (.175, .643), (.375, .690), (.52, .725), (.785, .768),
                (.953, .793), (1.086, .809), (1.215, .811), (1.52, .806), (1.99, .802), (2.147, .821), (2.413, .850),
                (2.68, .879), (2.90, .903), (3.11, .916), (3.36, .918), (3.61, .913), (3.79, .908), (4.01, .886),
                (4.26, .83), (L, .77)], .06)
crest_y = fair([(0, .62), (.12, .69), (.4, .74), (1.09, .775), (1.6, .79), (2.4, .80), (3.0, .77), (3.4, .755),
                (3.8, .77), (4.3, .76), (L, .73)])
center_z = fair([(0, .40), (.03, .43), (.10, .485), (.2, .54), (.45, .625), (.7, .70), (.9, .755), (1.1, .800),
                 (1.25, .815), (2, .82), (2.8, .85), (3.4, .87), (3.9, .855), (4.2, .82), (L, .77)])
tail_x = curve([(.10, .10), (.215, .050), (.30, .060), (.40, .102), (.53, .115), (.62, .125), (.70, .17), (.77, .21),
                (.9, .24)])
# Upper edge of the painted sill: the door skin dives behind it and feeds the radiators.
crease = fair([(0, .60), (1.40, .60), (1.45, .598), (1.51, .555), (1.595, .490), (1.72, .410), (1.825, .362),
               (1.91, .338), (2.09, .338), (2.41, .362), (2.57, .382), (2.85, .40), (L, .40)], .03)
channel = curve([(0, 0), (1.42, 0), (1.52, .052), (1.62, .092), (1.80, .088), (2.10, .055), (2.45, .020), (2.72, 0), (L, 0)])
# Seam between the rear haunch and the lower quarter panel.
haunch = curve([(2.20, .185), (2.325, .210), (2.53, .262), (2.675, .29), (2.88, .34), (3.195, .43), (3.44, .49)])


corner = curve([(0, .046), (.10, .052), (.22, .042), (.45, .016), (.70, 0), (L, 0)])


def front_sweep(a, z):
    # The bumper face sits behind the lower lip, which is the foremost point of the car.
    if NEW:
        # Painted lip with a hollow above it that feeds the corner intakes.
        hollow = .040*exp(-((z-.268)/.036)**2)*ease(.12, .48, a)*ease(.84, .70, a)
        return .35*a*a + .50*a**6 + .055 - .081*ease(.262, .185, z) + hollow
    return .35*a*a + .50*a**6 + .055*ease(.165, .255, z)


def back_sweep(a, z):
    return tail_x(z) + .20*a*a + (.14+.16*ease(.52, .70, z))*a**5


def sweep(x, y, z):
    # Low down the corners start wrapping after the wheel openings, so the arches stay round.
    a, low, under = abs(y), ease(.64, .46, z), ease(.74, .56, z)
    ahead = ease(.95, 0, x)*(1-low) + max(0, 1-x/.76)**1.2*low
    behind = ease(L-.62, L, x)*(1-under) + max(0, (x-4.11)/(L-4.11))**1.08*under
    return x + front_sweep(a, z)*ahead - back_sweep(a, z)*behind


def side_y(x, z):
    """Half width of the flank at a given height."""
    top_z, w = crest_z(x), width(x)
    near = exp(-(min(abs(x-a) for a in AX)/(.66 if x > AX[1] else .5))**4)
    tuck = (.07-.05*near)*ease(.30, .85, x)
    y = w - tuck*ease(.42, floor(x)-.02, z)
    # Square lower corners of the front bumper.
    y += corner(x)*ease(.62, .47, z)
    # Shoulder rolls into the fender crest.
    start = min(.5, top_z-.12)
    t = min(1, max(0, (z-start)/(top_z-start)))
    y -= (w - crest_y(x))*(1-(1-t**2.5)**.62)
    # Double-skin door.
    y -= .016*ease(1.45, 1.85, x)*ease(2.85, 2.35, x)*exp(-((z-.60)/.13)**2)
    up = z-crease(x)
    if up > 0:
        y -= channel(x)*ease(0, .014, up)*(1-ease(.03, .30, up))
    if 2.2 < x < 3.46:
        y -= .010*ease(2.2, 2.5, x)*ease(3.46, 3.30, x)*ease(haunch(x)+.004, haunch(x)-.030, z)
    # Rolled lip around the wheel openings.
    i = 0 if abs(x-AX[0]) < abs(x-AX[1]) else 1
    r = hypot(x-AX[i], max(0, z-RADIUS[i]))
    return y + .006*exp(-((r-ARCH[i]-.012)/.022)**2)


def side(x, z, s, d=0):
    y = side_y(x, z)
    return (sweep(x, y, z), s*(y+d), z)


def top(x, y, d=0):
    """Hood and engine deck between the fender crests."""
    w = side_y(x, crest_z(x))
    a = min(1, abs(y)/w)
    z = center_z(x) + (crest_z(x)-center_z(x))*sin(pi/2*a**1.7)
    # The hood drops towards the outlet vents; the fender stands above them.
    b = abs(y)
    mid = .345+.50*(x-.38)
    zone = ease(.24, .50, x)*ease(1.0, .80, x)
    z += zone*(-.022*exp(-((b-mid)/.05)**2) + .034*ease(mid+.018, mid+.060, b)*exp(-(max(0, b-mid-.06)/.085)**2))
    # Valleys beside the engine cover.
    z -= .020*ease(2.9, 3.3, x)*ease(4.05, 3.85, x)*exp(-((b-.50+.30*(x-3.3))/.075)**2)
    return (sweep(x, y, z), y, z+d)


# Openings. Lamps, mouth and tail as (|y|, z) seen along X; side ones as world (x, z); hood vents as (x, |y|).
SOCKET = [(.490, .474), (.552, .543), (.638, .607), (.722, .644), (.802, .655), (.844, .634), (.859, .570), (.849, .498),
          (.831, .440), (.802, .412), (.746, .406), (.675, .417), (.588, .442)]
MOUTH = [(0, .366), (.15, .356), (.35, .347), (.50, .360), (.60, .360), (.672, .332), (.716, .292), (.741, .232), (.727, .190),
         (.700, .152), (.680, .05), (0, .05)]
WHEEL_VENT = [(.762, .506), (.690, .512), (.592, .494), (.505, .352), (.510, .318), (.547, .298), (.715, .296), (.722, .390)]
MARKER = [(.790, .580), (.668, .564), (.612, .521), (.758, .516)]
SILL_VENT = [(2.890, .285), (2.845, .291), (2.690, .262), (2.585, .185), (2.640, .176), (2.760, .200), (2.855, .243)]
HOOD_VENT = [(.470, .340), (.570, .425), (.670, .484), (.770, .530), (.855, .532), (.830, .480), (.735, .425), (.620, .364),
             (.525, .322)]
BAND = [(0, .664), (.212, .661), (.234, .634), (.326, .632), (.350, .652), (.44, .640), (.61, .617), (.70, .612),
        (.766, .628), (.811, .663), (.840, .720), (.853, .800), (.856, 1.0), (0, 1.0)]
LOW = [(0, .556), (.337, .546), (.50, .528), (.61, .500), (.69, .458), (.780, .385), (.862, .285), (.866, .03), (0, .03)]
CORNER = []
if NEW:
    WHEEL_VENT = [(.762, .522), (.708, .524), (.650, .488), (.507, .346), (.508, .318), (.547, .298), (.715, .296), (.722, .390)]
    MOUTH = [(0, .197), (.36, .195), (.47, .188), (.545, .166), (.57, .05), (0, .05)]
    BAND = [(0, .628), (.22, .636), (.40, .611), (.57, .597), (.70, .615), (.790, .655), (.835, .720), (.853, .800),
            (.856, 1.0), (0, 1.0)]
    LOW = [(0, .537), (.25, .514), (.47, .463), (.61, .400), (.735, .333), (.800, .300), (.822, .270), (.824, .03), (0, .03)]
    CORNER = [('front', [(.553, .262), (.584, .298), (.628, .306), (.680, .290), (.724, .252), (.757, .211), (.715, .213), (.640, .231)]),
              ('back', [(.893, .452), (.930, .330), (.924, .306), (.868, .304), (.795, .356), (.764, .392), (.826, .440)])]
corners = [(view, s, [(s*y, z) for y, z in dense(p, .24 if view == 'front' else .13, .005)]) for view, p in CORNER for s in SIDES]
socket = {s: [(s*y, z) for y, z in dense(SOCKET, .48, .005)] for s in SIDES}
mouth, band, low = (dense(full(p), k, .006) for p, k in ((MOUTH, .34), (BAND, .34), (LOW, .20)))
wheel_vent, sill_vent = dense(WHEEL_VENT, .30, .005), dense(SILL_VENT, .22, .005)
hood_vent = {s: [(x, s*y) for x, y in dense(HOOD_VENT, .26, .005)] for s in SIDES}
skin = None


def shell():
    global skin
    stations = list(seq(0, L, 420)) + list(seq(.01, .90, 160))
    stations.extend(.10*(1-cos(t)) for t in seq(0, pi/2, 40))
    stations.extend(L-.13*(1-cos(t)) for t in seq(0, pi/2, 40))
    for a, r in zip(AX, ARCH):
        stations.extend(a + r*sin(t) for t in seq(-pi/2, pi/2, 121))
    stations = sorted(set(round(x, 6) for x in stations))
    deck, flanks = [], {s: [] for s in SIDES}
    for x in stations:
        under = floor(x)
        for a, r, R in zip(AX, ARCH, RADIUS):
            if abs(x-a) <= r:
                under = max(under, R + sqrt(max(0, r*r-(x-a)**2)))
        c = crest_z(x)
        # Rows follow the crease, so its edge stays crisp.
        fold = min(max(crease(x), under+.02), c-.06)
        heights = np.concatenate((seq(under, fold, 40)[:-1], seq(fold, fold+.016, 7)[:-1],
                                  fold+.016+(c-fold-.016)*np.sin(seq(0, pi/2, 74))))
        for s in SIDES:
            flanks[s].append([side(x, z, s) for z in heights])
        w = side_y(x, c)
        deck.append([top(x, v*w) for v in seq(-1, 1, 271)])
    ends = {}
    for x in (0, L):
        rows = []
        for u in seq(0, 1, 170):
            zz, w = floor(x)*(1-u)+crest_z(x)*u, side_y(x, crest_z(x))
            half, row = side_y(x, zz), []
            for v in seq(-1, 1, 271):
                y, z = v*half, floor(x)*(1-u)+top(x, v*w)[2]*u
                row.append((sweep(x, y, z), y, z))
            rows.append(row)
        ends[x] = rows
    skin = Skin([deck, flanks[-1], flanks[1], ends[0], ends[L]])
    ahead = lambda limit: lambda p: p[:, 0] < limit
    behind = lambda limit: lambda p: p[:, 0] > limit
    face = [('front', socket[s], ahead(.72)) for s in SIDES]+[('front', mouth, ahead(.45))]
    end = [('back', band, behind(4.0)), ('back', low, behind(3.95))]
    face += [('front', p, ahead(.6)) for view, _, p in corners if view == 'front']
    end += [('back', p, behind(4.0)) for view, _, p in corners if view == 'back']
    cut('Hood and deck', deck, paint, skin, [f for f in face if f[1] is not mouth]+end+[('top', hood_vent[s], ahead(1.2)) for s in SIDES], True)
    for s in SIDES:
        view = 'right' if s > 0 else 'left'
        cut('Flank '+SIDE[s], flanks[s], paint, skin,
            face+end+[(view, wheel_vent, ahead(1)), (view, sill_vent, behind(2))], s < 0)
        rim = [r[0] for x, r in zip(stations, flanks[s]) if .30 < x < 4.20]
        inner = [(x, y-s*.010, z+.002) for x, y, z in rim]
        near = [i for i, q in enumerate(rim) if .700 < q[0] < .765]
        for part, mat in ((slice(0, near[0]+1), paint), (slice(near[0], near[-1]+1), black), (slice(near[-1], None), paint)):
            surface('Return lip', [rim[part], inner[part]], mat)
        surface('Wheel well', [inner, [(x, s*.56, z) for x, y, z in rim]], dark)
        for a in AX:
            block('Inner liner', (a, s*.545, .435), (.70, .05, .57), dark)
    cut('Nose skin', ends[0], paint, skin, face, True)
    cut('Tail skin', ends[L], paint, skin, end)
    block('Undertray', (2.35, 0, .170), (3.7, 1.2, .05), dark, .015)


# Greenhouse. Ridge measured on the profile, side glass leans inwards.
ridge = fair([(.92, .757), (1.05, .803), (1.19, .855), (1.394, .930), (1.645, 1.033), (1.87, 1.125), (2.02, 1.170),
              (2.16, 1.190), (2.30, 1.196), (2.436, 1.191), (2.747, 1.146), (2.956, 1.093), (3.166, 1.033), (3.37, .978),
              (3.537, .940), (3.75, .895), (3.935, .861)], .06)
cab = fair([(.92, .74), (1.6, .79), (2.2, .80), (2.7, .76), (3.1, .66), (3.5, .50), (3.935, .33)])
SILL = .80


def rail(x):
    return cab(x) - .62*(ridge(x)-.045-SILL) - .05


def roof(x, y, d=0):
    return (x, y, ridge(x) - .040*(y/rail(x))**2 + d)


def flank(x, z, s, d=0):
    return (x, s*(cab(x) - .62*(z-SILL) + d), z)


def greenhouse():
    rows = []
    for x in seq(.92, 3.935, 260):
        w, z = rail(x), ridge(x)-.040
        p, q = np.array((x, w, z)), np.array((x, w+.045, z-.008))
        r = np.array(flank(x, z-.070, 1))
        corner = [(1-t)**2*p + 2*t*(1-t)*q + t*t*r for t in seq(0, 1, 13)]
        half = ([roof(x, y) for y in seq(0, w, 28)[:-1]] + corner +
                [flank(x, h, 1) for h in seq(z-.070, min(z-.08, SILL-.10+.10*ease(2.45, 2.85, x)), 14)[1:]])
        rows.append([(a, -b, c) for a, b, c in half[:0:-1]]+half)
    surface('Cabin shell', rows, black, reverse=True)
    base = lambda v: .955+.310*v*v
    for name, x0, x1, bow0, bow1, narrow in (('Windshield', .955, 2.035, .310, -.085, 0),
                                             ('Rear glass', 2.605, 3.500, .03, .02, .10)):
        grid = []
        for t in seq(0, 1, 56):
            row = []
            for v in seq(-1, 1, 80):
                a, b = x0+bow0*v*v, x1+bow1*v*v
                x = a+t*(b-a)
                row.append(roof(x, (rail(x)-.006)*v*((1-narrow*t) if narrow else 1)*(.90 if narrow else 1), .0025))
            grid.append(row)
        surface(name, grid, glass, reverse=True)
        for edge in (grid[0], grid[-1], [r[0] for r in grid], [r[-1] for r in grid]):
            line('Glass seal', edge, .0032, dark)
    # Roof panels: central spine between the two dihedral doors.
    for y in (-.115, .115):
        line('Roof gap', [roof(x, y*(1+.25*ease(2.3, 2.6, x)), .0004) for x in seq(2.05, 2.585, 30)], .0018, dark)
    line('Roof gap', [roof(2.585+.03*v*v, rail(2.6)*v, .0004) for v in seq(-1, 1, 40)], .0018, dark)
    # Engine cover: mesh outlet and three shallow slats.
    back = .095 if NEW else 0
    vent = [(3.590+back, -.225+.12*back), (3.575+back, 0), (3.590+back, .225-.12*back), (3.790+.45*back, .195), (3.815+.45*back, 0),
            (3.790+.45*back, -.195)]
    for x in (3.545, 3.580, 3.615) if NEW else ():
        panel('Engine slot', [(x, -.085), (x, .085), (x+.016, .080), (x+.016, -.080)], lambda a, b: roof(a, b, .0036), dark, trim, .002, .2, 3)
    panel('Engine outlet', vent, lambda x, y: roof(x, y, .0015), dark, trim, .005, .16, 7)
    honeycomb('Engine mesh', dense(vent, .16), .017, lambda x, y, d: roof(x, y, .004+d), grille, depth=.002)
    for x in (3.860, 3.900):
        line('Slat gap', [roof(x+.02*(y/.18)**2, y, .0006) for y in seq(-.175, .175, 24)], .0016, dark)
    for s in SIDES:
        put = lambda x, z: flank(x, z, s, .003)
        door = [(1.505, .800), (1.620, .895), (1.740, .972), (1.970, 1.078), (2.090, 1.104), (2.240, 1.118), (2.390, 1.116),
                (2.546, 1.099), (2.665, 1.078), (2.612, .872), (2.40, .846), (2.15, .824), (1.95, .806)]
        quarter = [(2.655, .884), (2.712, 1.068), (2.860, 1.030), (3.080, .955), (3.150, .926), (2.90, .910)]
        panel('Door glass', door, put, glass, black, .006, .07, 21)
        panel('Quarter glass', quarter, put, glass, black, .006, .10, 15)
        # Painted cant rail that frames the glass.
        frame = [(1.36, .775), (1.50, .848), (1.62, .922), (1.75, .994), (1.97, 1.098), (2.10, 1.124), (2.25, 1.137),
                 (2.42, 1.131), (2.58, 1.106), (2.76, 1.068), (2.96, 1.006), (3.12, .952), (3.26, .905)]
        path = curve(frame)
        line('Cant rail', [flank(x, path(x), s, .0005) for x in seq(1.36, 3.26, 90)], .0065, black if NEW else paint)


def wipers():
    path = []
    for t in seq(0, 1, 30):
        y = -.52+.66*t
        v = y/rail(1.05)
        path.append(roof(.955+.310*v*v+.030+.028*sin(pi*t), y, .012))
    line('Wiper', path, .0055, black)
    line('Wiper arm', [roof(.965, .16, .010), roof(1.010, .02, .022), roof(1.045, -.16, .018)], .0075, black)


def wheel(i, s):
    x, y, R = AX[i], TRACK[i], RADIUS[i]
    w = .1205 if i == 0 else .1445
    rim = .252 if i == 0 else .266

    def pos(a, r, t):
        return (x+r*cos(a), s*(y+t), max(.0005, R+r*sin(a)))

    def spin(name, profile, mat, steps=128):
        surface(name, [[pos(a, r, t) for a in seq(0, 2*pi, steps, endpoint=False)]
                       for r, t in profile], mat, True, reverse=s > 0)
    shoulder = R-.006
    tread = [(rim+.004, -w+.012), (rim+.025, -w), (R-.02, -w+.004), (shoulder, -w+.018)]
    for v in seq(-w+.045, w-.045, 4):
        tread += [(R, v-.0065), (R-.006, v-.005), (R-.006, v+.005), (R, v+.0065)]
    tread += [(shoulder, w-.034), (R-.010, w-.020), (R-.020, w-.009), (R-.034, w-.002), (rim+.026, w), (rim+.015, w-.003), (rim+.004, w-.010)]
    spin('Tyre', tread, rubber, 180)
    for r in (rim+.019, rim+.023, R-.030):
        spin('Sidewall rib', [(r, w-.002), (r+.001, w+.0008), (r+.002, w-.002)], rubber)
    spin('Rim lip', [(rim+.012, w-.012), (rim+.012, w-.006), (rim+.006, w-.002), (rim-.004, w-.004), (rim-.010, w-.016),
                     (rim-.014, w-.045)], alloy)
    spin('Barrel', [(rim+.012, -w), (rim+.012, w-.012), (rim-.012, w-.045), (rim-.012, -w)], grey)
    rotor = .197 if i == 0 else .190
    disc = w-.090
    spin('Disc', [(.07, disc-.028), (rotor, disc-.028), (rotor, disc), (.07, disc)], ceramic)
    spin('Disc hat', [(.10, disc+.001), (.095, disc+.010), (.02, disc+.012)], trim)
    for j in range(30):
        for k in range(3):
            a = (j+k*.33)*2*pi/30
            line('Drilling', [pos(a, rotor-.018-k*.022, t) for t in (disc-.001, disc+.0012)], .0032, dark)
    rows = []
    for a in seq(-.55, .55, 22):
        a += 0 if i == 0 else pi
        rows.append([pos(a, r, t) for r, t in ((rotor-.062, disc+.008), (rotor-.058, disc+.036),
                    (rotor+.006, disc+.040), (rotor+.020, disc+.030), (rotor+.022, disc-.03))])
    surface('Caliper', rows, caliper)
    face = w-.018
    front = curve([(.0, face-.024), (.050, face-.022), (.100, face-.015), (.170, face-.007), (rim, face-.001)])
    # Five forked spokes: each arm leaves the hub and meets its neighbour next to the rim.
    k = rim/.252
    swing = curve([(.038, 7.0), (.062, 8.0), (.088, 11.0), (.115, 16.5), (.150, 22.5), (.195, 28.6), (.230, 31.8), (.252, 32.6)])
    if NEW:  # ten slim spokes in five pairs
        swing = curve([(.038, 5.5), (.062, 8.5), (.100, 13.0), (.150, 16.4), (.200, 17.8), (.252, 18.2)])
    half = curve([(.038, .0130), (.062, .0125), (.090, .0120), (.130, .0092), (.180, .0082), (.225, .0090), (.252, .0125)])
    spin('Hub', [(.001, face-.0235), (.034, face-.0232), (.050, face-.0230), (.055, face-.030), (.055, face-.075)], alloy)
    spin('Cap', [(.001, face-.0185), (.026, face-.0192), (.030, face-.0235)], black)
    start = 90 if i == 0 else 54
    for j in range(5):
        node = (start+72*j)*pi/180
        for sign in SIDES:
            flip = (sign > 0) != (s > 0)
            path = []
            radii = seq(.038, .252, 40)
            for r in radii:
                a = node+sign*swing(r)*pi/180
                path.append(np.array((r*k*cos(a), r*k*sin(a))))
            path = np.array(path)
            along = np.gradient(path, axis=0)
            along /= np.linalg.norm(along, axis=1)[:, None]
            across = np.stack([-along[:, 1], along[:, 0]], 1)*sign
            at = lambda n, q, t: (x+path[n, 0]+q*across[n, 0], s*(y+t), R+path[n, 1]+q*across[n, 1])
            section = lambda h, t: [(h+.0035, t-.032), (h+.002, t-.009), (h, t-.0025), (h-.002, t-.0003), (0, t+.0004),
                                    (-h+.002, t-.0003), (-h, t-.0025), (-h-.002, t-.009), (-h-.0035, t-.032)]
            surface('Spoke', [[at(n, q, t) for q, t in section(half(r), front(r*k))] for n, r in enumerate(radii)],
                    alloy, reverse=not flip)
        web = lambda r, v: pos(node+v*swing(r)*pi/180, r*k, front(r*k)-.012)
        surface('Spoke root', [[web(r, v) for v in seq(-1, 1, 9)] for r in seq(.036, .072, 8)], alloy)
        bolt = node+pi/5
        at = lambda r, t, u: pos(bolt, .046, front(.046)+t)[0:0] or (
            x+.046*cos(bolt)+r*cos(u), s*(y+front(.046)+t), R+.046*sin(bolt)+r*sin(u))
        ring = lambda r, t: [at(r, t, u) for u in seq(0, 2*pi, 32, endpoint=False)]
        surface('Bolt seat', [ring(.0145, -.030), ring(.0145, .0005), ring(.0120, .0012), ring(.0112, -.004)], grey, True)
        surface('Wheel bolt', [ring(.0095*cos(q), -.004+.011*sin(q)) for q in seq(0, pi/2-.02, 8)], black, True)
    line('Valve', [pos(start*pi/180, rim-.018, t) for t in (w-.045, w-.020)], .004, steel)


def ribbon(name, stations, project, sections, mat):
    """Loft along (u, v) stations; sections give (dv, d) pairs, d outwards."""
    surface(name, [[project(u, v+dv, d) for dv, d in sections(t)] for t, (u, v) in zip(seq(0, 1, len(stations)), stations)],
            mat, True)


def well(name, outline, project, depth, shrink, wall, back, edge=None):
    c = np.mean(outline, 0)
    ring = lambda k, d: [project(*(c+(np.array(p)-c)*k), d) for p in outline]
    surface(name+' wall', [ring(1, 0), ring(1-(1-shrink)*.3, -depth*.15), ring(shrink, -depth)], wall, True)
    surface(name+' floor', [ring(k, -depth) for k in (shrink, shrink*.75, shrink*.5, shrink*.25, .001)], back, True)
    if edge:
        line(name+' edge', ring(1, 0), .0022, edge, True)


def headlamp(s):
    on = lambda y, z, d=0: skin.at('front', s*y, z, d, .45)
    raw = lambda y, z, d=0: skin.at('front', y, z, d, .45)
    well('Eye socket', socket[s], raw, .085, .90, black, trim, dark)
    # Light blade across the socket: gloss black beam with the daytime strip on its brow.
    spine = curve([(.514, .482), (.59, .498), (.68, .516), (.766, .534), (.849, .544)])
    path = [(y, spine(y)) for y in seq(.514, .850, 44)]
    grow = lambda t: .004+(.023 if NEW else .018)*ease(0, .60, t)
    ribbon('Light blade', path, on, lambda t: [(grow(t)*.9, -.080), (grow(t), -.030), (grow(t)*.9, -.012), (grow(t)*.3, -.007),
                                               (-grow(t)*.6, -.011), (-grow(t), -.024), (-grow(t)*1.1, -.080)], black)
    lit = path[13:-2] if NEW else path[6:-2]
    surface('Daytime strip', [[on(y, z+h*grow(.1+.9*t), d) for h, d in ((.98, -.0165), (.86, -.0085), (.66, -.0055), (.46, -.0055))]
                              for t, (y, z) in zip(seq(0, 1, len(lit)), lit)], led, reverse=s < 0)
    # Main unit above it.
    unit = dense([(.655, .582), (.690, .606), (.745, .632), (.803, .640), (.832, .624), (.843, .592), (.826, .580), (.770, .587), (.735, .574),
                  (.690, .570)] if NEW else
                 [(.628, .562), (.678, .597), (.739, .628), (.803, .638), (.832, .621), (.843, .585), (.826, .567), (.735, .562)], .45, .006)
    well('Lamp unit', unit, lambda y, z, d=0: on(y, z, d-.014), .040, .95, smoke, smoke, bezel)
    cells = [(.688, .581, .0075), (.721, .592, .0092), (.756, .601, .0110), (.792, .605, .0115), (.822, .596, .0088)]
    if NEW:
        cells = [(.722, .600, .0098), (.758, .609, .0108), (.794, .613, .0108)]
    for y, z, r in cells:
        c = np.array(on(y, z, -.036))
        aim = np.array((-1, s*.12, .02))/hypot(1, .12, .02)
        right = np.cross(aim, (0, 0, 1))
        right /= np.linalg.norm(right)
        up = np.cross(right, aim)
        circle = lambda q, d: [tuple(c+aim*d+right*q*cos(t)*1.12+up*q*sin(t)) for t in seq(0, 2*pi, 36, endpoint=False)]
        surface('Projector bowl', [circle(r*1.42, .010), circle(r*1.30, .012), circle(r*1.05, .002), circle(r, 0)], bezel, True)
        surface('Projector lens', [circle(r*cos(t), .011*sin(t)) for t in seq(0, pi/2-.01, 9)], projector, True, reverse=True)
    line('Turn strip', [on(y, z, -.030) for y, z in (((.700, .605), (.745, .6245), (.798, .6325), (.825, .620), (.834, .598)) if NEW else
                         ((.688, .5995), (.739, .6195), (.798, .6295), (.825, .617), (.833, .593)))], .0024, turn[s])
    c = np.mean(unit, 0)
    surface('Lamp cover', [[on(*(c+(np.array(p)-c)*k), -.0125) for p in unit] for k in (1, .8, .6, .4, .2, .001)], lens, True)


def mouth_720(nose):
    run = [p for p in mouth[1:]+mouth[:1]]
    gap = max(i for i, q in enumerate(run) if q[1] < .175)+1
    run = [q for q in run[gap:]+run[:gap] if q[1] >= .175]
    c = np.array((0, .27))
    ring = lambda k, d: [nose(*(c+(np.array(p)-c)*k), -d) for p in run]
    surface('Mouth lip', [ring(1, 0), ring(.985, .010), ring(.97, .035)], black)
    surface('Mouth wall', [ring(.97, .035), ring(.95, .17)], trim)
    surface('Mouth back', [ring(k, .17) for k in (.95, .7, .4, .1)], dark)
    line('Mouth edge', ring(1, 0), .0016, dark)
    # Splitter blade, lower and wider at both ends.
    height = curve([(0, .206), (.30, .204), (.48, .196), (.58, .176), (.70, .164)])
    rows = []
    for y in seq(-.682, .682, 140):
        x, z = sweep(0, y, .16)+.040*ease(.52, .682, abs(y)), height(abs(y))
        out = .010
        rows.append([(x+dx, y, z+dz) for dx, dz in ((.22, .024), (.085, .018), (-out*.6, .008), (-out, .002), (-out, -.004),
                                                    (-out*.5, -.011), (.17, -.014))])
    surface('Splitter', rows, black, True)
    honeycomb('Centre mesh', [(-.335, .222), (.335, .222), (.300, .352), (-.300, .352)], .024, lambda y, z, d: nose(y, z, -.120+d), grille)
    ribbon('Centre shelf', [(y, .287) for y in seq(-.325, .325, 40)], nose,
           lambda t: [(.006, -.13), (.006, -.055), (0, -.048), (-.006, -.055), (-.006, -.13)], black)


def duct_720(put):
    # Brow that frames the brake-duct pod.
    brow = curve([(.318, .226), (.345, .262), (.385, .310), (.440, .336), (.520, .341), (.600, .333), (.655, .305)])
    ribbon('Duct brow', [(y, brow(y)) for y in seq(.318, .655, 46)], put,
           lambda t: [(.011, -.13), (.011, -.030), (.004, -.020), (-.006, -.024), (-.009, -.040), (-.009, -.13)], black)
    panel('Duct pod', [(.375, .245), (.405, .300), (.460, .322), (.560, .318), (.585, .285), (.555, .252), (.470, .240)],
          lambda y, z: put(y, z, -.062-.35*abs(y-.42)), black, None, .001, .25, 9)
    honeycomb('Duct mesh', [(.575, .225), (.60, .320), (.655, .300), (.690, .240), (.660, .200)], .018,
              lambda y, z, d: put(y, z, -.105+d), grille)


def front_750(nose):
    """Painted lip, thin carbon splitter and a scooped intake at each corner."""
    under = lambda y: .188-.018*ease(.36, .55, abs(y))
    rows = []
    for y in seq(-.575, .575, 120):
        x, z = sweep(0, y, .19)+.030*ease(.42, .575, abs(y)), under(y)
        rows.append([(x+dx, y, z+dz) for dx, dz in ((.20, .012), (.030, .008), (.006, .004), (-.002, -.004), (.004, -.014), (.030, -.022),
                                                    (.20, -.026))])
    surface('Splitter', rows, black, True)
    line('Camera', [nose(.006*cos(k), .285+.006*sin(k), .0006) for k in seq(0, 2*pi, 20, endpoint=False)], .0028, dark, True)
    for view, s, outline in corners:
        if view == 'front':
            well('Corner intake', outline, nose, .090, .86, black, dark)
    for s in SIDES:
        line('Tow cover', [nose(s*(.415+.017*cos(k)), .388+.016*sin(k), .0002) for k in seq(0, 2*pi, 30, endpoint=False)], .0009, dark, True)


def front_end():
    nose = lambda y, z, d=0: skin.at('front', y, z, d, .7)
    (front_750 if NEW else mouth_720)(nose)
    for s in SIDES:
        headlamp(s)
        put = lambda y, z, d=0: nose(s*y, z, d)
        if not NEW:
            duct_720(put)
        for y, z in ((.341, .455), (.763, .361)):
            line('Parking sensor', [put(y+.011*cos(k), z+.011*sin(k), .0002) for k in seq(0, 2*pi, 30, endpoint=False)], .0009, dark, True)
        out = nose(s*.78, .60, .03)
        beam('Low beam '+SIDE[s], (out[0]-.02, s*.78, .61), (-1, s*.03, -.075), {'low': 130}, 92)
        beam('High beam '+SIDE[s], (out[0]-.02, s*.74, .61), (-1, 0, -.012), {'high': 420}, 26)
        # Hood outlet.
        on = lambda x, y, d=0: skin.at('top', x, y, d)
        well('Hood outlet', hood_vent[s], on, .045, .86, black, dark, dark)
        honeycomb('Outlet mesh', hood_vent[s], .015, lambda x, y, d: on(x, y, -.020+d), grille, depth=.003)
        seam = [(.107, 0), (.105, .20), (.108, .32), (.150, .405), (.260, .465), (.400, .520), (.550, .580), (.700, .650),
                (.850, .725), (1.02, .765), (1.20, .772)]
        smooth = rounded(seam, .3, 5)[4:-4]
        line('Hood gap', [top(x, s*y, .0004) for x, y in seq((.107, 0), smooth[0], 12)] +
             [top(x, s*y, .0004) for p, q in zip(smooth, smooth[1:]) for x, y in seq(p, q, 4)], .0015, dark)
        line('Fender gap', [top(.43+.10*t**1.7, s*(.535+(side_y(.53, crest_z(.53))-.537)*t), .0004) for t in seq(0, 1, 20)] +
             [side(x, z, s, .0004) for x, z in ((.53+.205*t**.8, crest_z(.53)-.001-(crest_z(.53)-.576)*t**1.25) for t in seq(0, 1, 22))], .0014, dark)
        # Wheel-arch outlet and side marker.
        flat = lambda x, z, d=0: skin.at('right' if s > 0 else 'left', x, z, d)
        well('Arch outlet', wheel_vent, flat, .050, .90, black, dark, dark)
        ribbon('Arch vane', [(x, z) for x, z in seq((.560, .318), (.690 if NEW else .655, .480), 14)], flat,
               lambda t: [(.0, -.045), (.006, -.020), (0, -.010), (-.006, -.020)], black)
        if not NEW:
            panel('Side marker', MARKER, lambda x, z: flat(x, z, .0012), turn[s], black, .003, .14, 9)
    # Shield on the tip of the hood, laid by arc length so the artwork keeps its proportions.
    arc_x = seq(0, .60, 300)
    arc = np.array([top(x, 0) for x in arc_x])
    path = np.concatenate(([0], np.cumsum(np.hypot(np.diff(arc[:, 0]), np.diff(arc[:, 2])))))
    middle = float(np.interp(.188, arc_x, path))

    def tip(y, v, d):
        x = float(np.interp(middle+v*1.10, path, arc_x))
        a, b = top(x-.004, y), top(x+.004, y)
        dx, dz = b[0]-a[0], b[2]-a[2]
        n = hypot(dx, dz)
        return ((a[0]+b[0])/2-d*dz/n, y, (a[2]+b[2])/2+d*dx/n)
    shield('Front shield', tip, (0, 0), .112, -1, black, badge_front, steel, .0015)


def body_side():
    for s in SIDES:
        trace = lambda pts, n=5: [side(x, z, s, .0004) for a, b in zip(pts, pts[1:]) for x, z in seq(a, b, n)]
        rear_cut = curve([(.14, 2.425), (.265, 2.515), (.385, 2.600), (.54, 2.675), (.66, 2.720), (.75, 2.735), (.80, 2.728), (.866, 2.700)])
        zs = np.concatenate((seq(.14, crease(2.6)-.004, 30), seq(crease(2.6), .866, 50)))
        line('Door gap', [side(rear_cut(z), z, s, .0004) for z in zs], .0022, dark)
        line('Door gap', trace([(1.355, .600), (1.325, .665), (1.295, .725), (1.255, .800)], 10), .0020, dark)
        line('Haunch seam', [side(x, haunch(x), s, .0004) for x in seq(2.25, 3.43, 90)], .0016, dark)
        # Dark intake at the front of the double-skin door.
        surface('Door intake', [[side(x, crease(x)+h, s, .0025) for h in seq(.016, .016+.070*sin(pi*(x-1.505)/.34)**.8+.002, 8)]
                                for x in seq(1.508, 1.840, 40)], dark, reverse=s < 0)
        flat = lambda x, z, d=0: skin.at('right' if s > 0 else 'left', x, z, d)
        well('Sill intake', sill_vent, flat, .045, .88, black, dark, dark)
        shield('Fender shield '+SIDE[s], lambda a, z, d: side(a, z, s, d), (1.452, .520), .060, -s, black, steel, steel, .0015)
        if not NEW:
            panel('Rear marker', [(4.044, .657), (4.130, .684), (4.152, .675), (4.100, .650), (4.050, .637)],
                  lambda x, z: flat(x, z, .0010), ruby, black, .002, .12, 7)
        if s < 0:
            line('Fuel cap', [side(3.352+.066*cos(k), .800+.060*sin(k), s, .0004) for k in seq(0, 2*pi, 60, endpoint=False)], .0014, dark, True)
        surface('Sill shadow', [[(x, s*b, z) for b, z in ((side_y(x, .14)-.004, floor(x)+.003), (side_y(x, .14)-.030, .100),
                                 (side_y(x, .14)-.16, .100))] for x in seq(1.46, 3.37, 60)], trim)
        # Mirror: slim stalk that opens into a wing-shaped pod.
        path = [curve(list(zip((0, .16, .32, .46, .60, .76, .90, 1), v))) for v in (
            (1.530, 1.562, 1.612, 1.678, 1.728, 1.750, 1.758, 1.762),
            (.850, .880, .914, .945, .982, 1.032, 1.074, 1.092),
            (.738, .772, .815, .862, .893, .898, .896, .895),
            (.046, .036, .032, .060, .098, .098, .070, .002),
            (.016, .015, .018, .042, .056, .054, .038, .002))]
        rows, face = [], []
        for t in seq(0, 1, 70):
            cx, cy, cz, hx, hz = (f(t) for f in path)
            back = hx*(1-.40*ease(.42, .60, t))
            q = lambda v, n: abs(v)**n*(1 if v > 0 else -1)
            rows.append([(cx+(back*q(cos(a), .55) if cos(a) > 0 else hx*1.10*cos(a)), s*cy, cz+hz*q(sin(a), .85))
                         for a in seq(0, 2*pi, 48, endpoint=False)])
            if .56 < t < .95:
                face.append([(cx+back+.0008, s*cy, cz+hz*.80*h) for h in (-1, -.5, 0, .5, 1)])
        surface('Mirror pod', rows[31:], black if NEW else paint, True)
        surface('Mirror stalk', rows[:32], paint, True)
        surface('Mirror glass', face, steel)


WING_X, WING_TIP = 4.008, .850


def wing_edge(a):
    return (4.275 if NEW else 4.245)-.045*(a/WING_TIP)**2-.075*ease(.66, WING_TIP, a)


def wing_top(y, t):
    """Upper face at rest. t runs along the chord; the leading edge is flush with the deck."""
    a = abs(y)
    above = lambda x: skin.at('top', x, min(a, .835), 0)[2]
    x0, x1 = WING_X, wing_edge(a)
    z0, z1 = above(3.990), (.845 if NEW else .838)-.070*ease(.58, WING_TIP, a)
    slope = (z0-above(3.960))/.03*(x1-x0)
    return (x0+(x1-x0)*t, y, z0+.0012 + (z1-z0)*t*t*(3-2*t) + slope*t*(1-t)**2 + .05*(x1-x0)*t*t*(t-1))


def wing_under(y, t):
    x, _, z = wing_top(y, t)
    return x, y, z-.003-.010*t-.013*sin(pi*t**.85)*(1-.55*ease(.66, WING_TIP, abs(y)))


def bay(x, y):
    """Tail under the wing: it leaves the deck flush and drops to clear the wing."""
    return x, y, skin.at('top', x, y)[2]-.0008-.024*ease(3.996, 4.030, x)


def active_wing():
    """One-piece wing on two telescopic posts. It rises, then pivots on the post bolts to brake."""
    known = set(bpy.context.scene.objects)

    def made():
        new = [o for o in bpy.context.scene.objects if o not in known]
        known.update(new)
        return new
    ys, ts = seq(-WING_TIP, WING_TIP, 121), seq(0, 1, 30)
    belly = paint if NEW else trim
    surface('Wing top', [[wing_top(y, t) for t in ts] for y in ys], paint)
    nose = lambda y: (wing_top(y, 0), wing_under(y, 0))
    surface('Wing leading edge', [[nose(y)[0], tuple(np.mean(nose(y), 0)-(.002, 0, 0)), nose(y)[1]] for y in ys], paint)
    trail = lambda y: (wing_top(y, 1), wing_under(y, 1))
    surface('Wing edge', [[trail(y)[0], *(tuple(np.array(trail(y)[0])*(1-k)+np.array(trail(y)[1])*k+(.004, 0, 0)) for k in (.2, .8)),
                           trail(y)[1]] for y in ys], paint)
    surface('Wing underside', [[wing_under(y, t) for t in ts] for y in ys], belly)
    for y in (-WING_TIP, WING_TIP):
        surface('Wing tip', [[tuple(np.array(wing_top(y, t))*(1-k)+np.array(wing_under(y, t))*k) for k in (0, .5, 1)] for t in ts], paint)
    # High brake lamp in a black recess of the trailing edge.
    rim = lambda y, k, d: tuple(np.array(trail(y)[0])*(1-k)+np.array(trail(y)[1])*k+(.004+d, 0, 0))
    surface('Brake lamp recess', [[rim(y, k, .0006) for k in (.16, .84)] for y in seq(-.125, .125, 30)], black)
    line('High brake lamp', [rim(y, .5, .0004) for y in seq(-.115, .115, 30)], .0036, stop)
    at, side_y0 = .52, .470 if NEW else .420
    px, _, pz = wing_under(side_y0, at)
    drop = .050 if NEW else .010
    for s in SIDES:
        y0 = s*side_y0
        if NEW:  # painted fin that carries the wing
            rows = []
            for k in seq(0, 1, 12):
                chord, half = .078-.020*ease(0, 1, k)+.030*(1-k)**4, .0175+.020*(1-k)**5
                mid = px+.006*k
                rows.append([(x, y0+half*sin(q), wing_under(y0, (x-WING_X)/(wing_edge(side_y0)-WING_X))[2]*(1-k)+(pz-drop)*k+.003*(1-k))
                             for q in seq(0, 2*pi, 40, endpoint=False) for x in (mid+chord*cos(q),)])
            surface('Wing fin', rows, paint, True)
        else:
            surface('Bolt boss', [[(px+r_*cos(q), y0+d, pz-drop+.006+r_*sin(q)) for q in seq(0, 2*pi, 32, endpoint=False)]
                                  for r_, d in ((.001, -.026), (.015, -.026), (.017, -.023), (.017, .023), (.015, .026), (.001, .026))], belly, True)
    moving = made()

    # Carriage: what rises with the wing but does not turn.
    tube = lambda name, x, y, r_, z0, z1, mat: surface(name, [[(x+q*cos(t), y+q*sin(t), z) for t in seq(0, 2*pi, 36, endpoint=False)]
                                                             for q, z in ((.001, z1), (r_-.001, z1), (r_, z1-.001), (r_, z0), (.001, z0))], mat, True)
    rod_x = px+(.012 if NEW else .034)
    zp = pz-drop
    for s in SIDES:
        y0 = s*side_y0
        tube('Wing rod', rod_x, y0, .0115, zp-.215, zp-.001, steel)
        rows = []
        for k in seq(0, 1, 26):  # curved arm in front of the rod
            z = zp+.004-.215*k
            mid = px+(.002 if NEW else .006)-(.030 if NEW else .085)*k**1.25
            chord = .056 if NEW else .029+.014*(1-k)**3+.016*k*k
            half = .0165 if NEW else .0135+.003*k
            rows.append([(mid+chord*np.sign(cos(q))*abs(cos(q))**.7, y0+half*np.sign(sin(q))*abs(sin(q))**.7, z)
                         for q in seq(0, 2*pi, 40, endpoint=False)])
        surface('Wing arm', [[tuple(np.mean(rows[0], 0))]*40]+rows, black if NEW else alloy, True)
        reach = .0180 if NEW else .029
        surface('Pivot bolt', [[(px+q*cos(t), y0+d, zp+.004+q*sin(t)) for t in seq(0, 2*pi, 6, endpoint=False)]
                               for q, d in ((.001, -reach), (.0065, -reach), (.0065, reach), (.001, reach))], steel, True)
    carriage = made()
    for s in SIDES:
        if NEW:  # the post runs inside a telescopic fairing
            z1 = bay(px, side_y0)[2]
            outer = lambda k, z: [(px-.012+k*.068*np.sign(cos(q))*abs(cos(q))**.7, s*side_y0+k*.0255*np.sign(sin(q))*abs(sin(q))**.7, z)
                                  for q in seq(0, 2*pi, 40, endpoint=False)]
            surface('Wing sleeve', [outer(.7, z1-.006), outer(.95, z1-.006), outer(1, z1-.009), outer(1, z1-.19)], black, True)
            continue
        tube('Wing sleeve', rod_x, s*side_y0, .0155, bay(rod_x, side_y0)[2]-.175, zp-.014, grey)
    sleeves = made()

    raised, brake = .080, .170
    lift = joint('Wing lift', (px, 0, zp), (raised, brake))
    pivot = joint('Wing pivot', (px, 0, zp), tilt=(.23, .84), parent=lift)
    half = joint('Wing sleeve lift', (px, 0, zp), (raised/2, brake/2))
    attach(pivot, moving)
    attach(lift, carriage)
    attach(half, sleeves)


def deck_end():
    """Fixed tail under the active wing."""
    above = lambda x, y, d=0: skin.at('top', x, y, d)
    line('Wing gap', [(WING_X-.005, y, above(3.990, y)[2]-.001) for y in seq(-.835, .835, 121)], .0018, dark)
    surface('Tail lip', [[bay(x, y) for y in seq(-.745, .745, 121)] for x in seq(3.992, 4.056, 20)], paint, reverse=True)
    back = lambda y, z, d: skin.at('back', y, z, d, .6)
    for s in SIDES:
        rows = []
        for a in seq(.375, .745, 50):
            end = np.array(back(s*a, .748, -.088))+(0, 0, .046)
            start = np.array(bay(4.054, s*a))-(0, 0, .002)
            if end[0] < start[0]+.02:
                end = start+(.02, 0, -.012)
            rows.append([tuple(start+(end-start)*k-(0, 0, .010*sin(pi*k))) for k in seq(0, 1, 14)])
        surface('Wing bay', rows, trim, reverse=s > 0)
        # Black corner under the wing tip, open to the side.
        rows = []
        for a in seq(.735, .851, 30):
            z0 = above(3.985, s*min(a, .835))[2]-.003-2.2*max(0, a-.832)
            far = np.array(back(s*min(a, .845), .752, -.088+.058*ease(.75, .82, a)))+(0, 0, .040)
            floor_z = min(z0-.004, .792)
            rows.append([(3.990, s*a, z0), (3.996, s*a, z0-.003), (4.004, s*a, z0-.012), (4.010, s*a, floor_z+.006), (4.016, s*a, floor_z),
                         (max(4.030, far[0]), s*a, min(floor_z-.002, far[2]))])
        surface('Wing corner', rows, trim, reverse=s > 0)
    active_wing()
    for s in SIDES:
        # Smoked windows on the haunches and slots beside the engine cover.
        panel('Haunch window', [(3.600, s*.660), (3.700, s*.602), (3.850, s*.588), (3.905, s*.625), (3.880, s*.690), (3.740, s*.712)],
              lambda x, y: above(x, y, .0012), glass, black, .0025, .26, 9)
        panel('Deck slot', [(3.340, s*.560), (3.355, s*.520), (3.860, s*.352), (3.885, s*.372), (3.860, s*.400)],
              lambda x, y: above(x, y, .0014), dark, black, .003, .10, 5)


def exhaust_720(back):
    honeycomb('Centre honeycomb', [(-.215, .668), (.215, .668), (.215, .742), (-.215, .742)], .024,
              lambda y, z, d: back(y, z, -.020+d), grille)
    # Heat shield that rolls down from the engine cover to a sharp lip.
    lip = lambda y: .748+.006*ease(.30, .37, abs(y))
    surface('Heat shield', [[(lambda e, b: (b[0]+(e[0]-b[0])*t**.8, y, b[2]+(e[2]-b[2])*t**2.0))(
        back(y, lip(y), .022), (4.00, y, .800)) for t in seq(0, 1, 16)]+[back(y, lip(y)-.004, .022), back(y, lip(y)-.006, -.06)]
        for y in seq(-.385, .385, 70)], trim)
    shield('Rear shield', lambda y, z, d: back(y, z, d-.006), (0, .703), .088, 1, black, badge_rear, steel, .003)
    for s in SIDES:
        x, y0, z0 = back(s*.280, .683)[0], s*.280, .684
        pipe = lambda r, d: [(x+d, y0+r*cos(t), z0+r*sin(t)) for t in seq(0, 2*pi, 56, endpoint=False)]
        surface('Tailpipe', [pipe(.054, -.12), pipe(.055, .040), pipe(.0535, .047), pipe(.0490, .046), pipe(.0470, .030)], exhaust, True)
        surface('Tailpipe bore', [pipe(.047, .030), pipe(.045, -.10)], dark, True)
        surface('Pipe cradle', [[(x+d, y0+r*cos(t), z0+r*sin(t)) for t in seq(pi*1.02, pi*1.98, 30)]
                                for r, d in ((.060, -.10), (.061, .036), (.066, .040), (.068, .028), (.068, -.08))], trim)


def exhaust_750(back):
    """High central exhaust in a honeycomb panel that rises to the engine cover."""
    top = lambda y: .760-.012*ease(.10, .36, abs(y))
    slope = lambda y, t: (lambda b: (b[0]+(3.985-b[0])*t, y, b[2]+(.806-b[2])*t**1.5))(back(y, top(y), .010))
    surface('Mesh deck', [[(lambda p: (p[0], p[1], p[2]-.012))(slope(y, t)) for t in seq(0, 1, 12)] for y in seq(-.385, .385, 40)], dark)
    honeycomb('Deck honeycomb', [(-.385, 0), (.385, 0), (.385, .36), (-.385, .36)], .026, lambda y, u, d: slope(y, min(1, u/.34)), grille, depth=0)
    for s in SIDES:  # both halves stop behind the exhaust surround
        hex_edge = [(s*.40, .640), (s*.22, .652), (s*.118, .652), (s*.118, .757), (s*.39, .742)]
        honeycomb('Centre honeycomb', hex_edge, .026, lambda y, z, d: back(y, z, -.012+d), grille)
    x, zc = back(0, .712)[0], .712

    def ring(h, v, d, n=4):
        power = lambda c: abs(c)**(2/n)*(1 if c > 0 else -1)
        return [(x+d, h*power(cos(t)), zc+v*power(sin(t))) for t in seq(0, 2*pi, 72, endpoint=False)]
    surface('Exhaust surround', [ring(.140, .066, -.030), ring(.134, .060, .012), ring(.126, .054, .026), ring(.112, .045, .030),
                                 ring(.104, .040, .020), ring(.100, .037, -.060)], black, True)
    surface('Exhaust floor', [ring(k*.100, k*.037, -.060) for k in (1, .5, .01)], dark, True)
    for y in (-.048, .048):
        pipe = lambda q, d: [(x+d, y+q*cos(t), zc+q*sin(t)) for t in seq(0, 2*pi, 48, endpoint=False)]
        surface('Tailpipe', [pipe(.033, -.06), pipe(.034, .002), pipe(.0325, .006), pipe(.0295, .004), pipe(.028, -.01)], exhaust, True)
        surface('Tailpipe bore', [pipe(.028, -.01), pipe(.027, -.058)], dark, True)
    shield('Rear shield', lambda y, z, d: back(y, z, d+.002), (0, .584), .082, 1, black, badge_rear, steel, .003)
    for view, s, outline in corners:
        if view == 'back':
            well('Corner outlet', outline, back, .075, .82, black, dark, dark)


def tail_end():
    back = lambda y, z, d=0: skin.at('back', y, z, d, .6)
    # Black band behind the wing.
    surface('Band backing', [[back(y, z, -.105) for y in seq(-.86, .86, 90)] for z in seq(.600, .80, 14)], dark)
    surface('Band bulkhead', [[(4.0+.06*(z < .7), y, z) for y in seq(-.84, .84, 12)] for z in (.58, .69, .71, .835)], dark)
    run = [p for p in band]
    gap = max(i for i, q in enumerate(run) if q[1] > .835)+1
    run = [q for q in run[gap:]+run[:gap] if q[1] <= .835]
    c = np.array((0, .75))
    ring = lambda k, d: [back(*(c+(np.array(p)-c)*k), -d) for p in run]
    surface('Band wall', [ring(1, 0), ring(.992, .012), ring(.975, .105)], black)
    line('Band edge', ring(1, 0), .0016, dark)
    (exhaust_750 if NEW else exhaust_720)(back)
    for s in SIDES:
        put = lambda y, z, d=0: back(s*y, z, d)
        # Outer honeycomb and the brow with the light guide.
        tray = ([(.350, .728), (.350, .650), (.44, .622), (.57, .609), (.69, .625), (.770, .660), (.805, .700), (.760, .724), (.575, .732)] if NEW else
                [(.350, .728), (.350, .664), (.44, .652), (.61, .629), (.70, .624), (.760, .640), (.800, .674), (.812, .700), (.760, .724), (.575, .732)])
        surface('Honeycomb tray', [[put(*(np.array((.60, .68))+(np.array(p)-(.60, .68))*k), -.045) for p in dense(tray, .1)]
                                   for k in (1, .7, .4, .001)], black, True)
        honeycomb('Side honeycomb', dense(tray, .1), .024, lambda y, z, d: put(y, z, -.022+d), grille)
        brow = curve([(.355, .741), (.45, .743), (.60, .747), (.72, .747), (.79, .746), (.835, .757), (.854, .778)])
        path = [(y, brow(y)) for y in seq(.355, .853, 60)]
        ribbon('Tail brow', path, put, lambda t: [(.050, -.09), (.030, -.020), (.012, .018), (.004, .024), (-.007, .022), (-.012, .008),
                                                  (-.013, -.09)], black)
        surface('Light guide', [[put(y, z+h, d) for h, d in ((.0045, .0245), (.001, .0262), (-.0045, .0250), (-.0075, .0215))]
                                for y, z in path[8:-1]], tail[s], reverse=s < 0)
        line('Turn strip', [put(y, z-.0105, .0165) for y, z in path[20:-2]], .0022, turn[s])
    lower_tail(back)


def lower_tail(back):
    run = [p for p in low]
    gap = max(i for i, q in enumerate(run) if q[1] < .29)+1
    run = [q for q in run[gap:]+run[:gap] if q[1] >= .29]
    c = np.array((0, .36))
    ring = lambda k, d: [back(*(c+(np.array(p)-c)*k), -d) for p in run]
    surface('Lower wall', [ring(1, 0), ring(.985, .012), ring(.97, .16)], black)
    line('Lower edge', ring(1, 0), .0016, dark)
    surface('Lower back', [[back(y, z, -.16) for y in seq(-.85, .85, 60)] for z in seq(.30 if NEW else .25, .55, 8)], dark)
    pz = .452 if NEW else .478
    panel('Plate', [(-.262, pz+.054), (.262, pz+.054), (.262, pz-.054), (-.262, pz-.054)], lambda y, z: back(y, z, .010), black, trim, .003, .05, 9)
    nameplate(spec['name'], lambda y, z, d: back(y, z, .010+d), (0, pz), (.44, .056), letters)
    keel = curve([(0, .286), (.22, .287), (.34, .300), (.46, .316), (.56, .313), (.70, .286), (.862, .245)])
    if NEW:
        keel = curve([(0, .332), (.30, .328), (.50, .315), (.66, .297), (.78, .278)])
    for s in SIDES:
        put = lambda y, z, d=0: back(s*y, z, d)
        # Cross bar with the fog reflectors.
        if NEW:
            upper = curve([(.262, .500), (.45, .458), (.58, .402), (.70, .342), (.77, .304)])
            under = curve([(.262, .400), (.45, .378), (.58, .345), (.70, .312), (.77, .293)])
            fog, lamps = [(.345, .452), (.500, .418), (.508, .402), (.350, .432)], (.285, .318, .440, .456)
        else:
            upper = curve([(.262, .498), (.45, .492), (.58, .478), (.655, .447), (.735, .405)])
            under = curve([(.262, .428), (.45, .428), (.60, .420), (.70, .395), (.735, .388)])
            fog, lamps = [(.365, .479), (.560, .466), (.585, .440), (.570, .434), (.362, .438)], (.300, .334, .452, .468)
        surface('Cross bar', [[put(y, z, d) for z, d in ((upper(y), -.055), (upper(y)-.004, -.012), (upper(y)*.5+under(y)*.5, -.004),
                               (under(y)+.004, -.010), (under(y), -.050))] for y in seq(.262, .77 if NEW else .735, 40)], black)
        panel('Fog reflector', fog, lambda y, z: put(y, z, .001), ruby, trim, .003, .10, 7)
        surface('Reverse lamp', [[put(y, z, .0008) for y in seq(lamps[0], lamps[1], 6)] for z in lamps[2:]], reverse)
        if NEW:
            continue
        line('Lower bar', [put(y, .362, -.050) for y in seq(0, .775, 30)], .0065, trim)
        ribbon('Strut', [(y, z) for y, z in seq((.155, .420), (.235, .300), 12)], put,
               lambda t: [(.0, -.10), (.020, -.060), (0, -.030), (-.020, -.060)], trim)
        honeycomb('Lower mesh', [(.02, .305), (.02, .415), (.66, .415), (.760, .365), (.830, .300)], .026, lambda y, z, d: put(y, z, -.120+d), grille)
    lip_x = lambda y: sweep(L, y, .27)
    rows = []
    for y in seq(*((-.79, .79) if NEW else (-.838, .838)), 150):
        x, z = lip_x(y), keel(abs(y))
        rows.append([(x-.30, y, .150), (x-.12, y, .150+(z-.150)*.62), (x+.004, y, z-.014), (x+.024, y, z-.005), (x+.026, y, z+.002),
                     (x+.016, y, z+.007), (x-.05, y, z+.004), (x-.16, y, z-.010)])
    surface('Diffuser blade', rows, black)
    surface('Diffuser ramp', [[(3.90, y, .130), (lip_x(y)-.30, y, .150)] for y in seq(-.78, .78, 30)], trim)
    for y in (-.50, -.26, .26, .50) if NEW else (-.62, -.40, -.17, .17, .40, .62):
        x, z = lip_x(y), keel(abs(y))
        prof = [(x-.34, .160), (x-.10, z-.050), (x-.004, z-.012), (x-.012, z-.045), (x-.050, z-.105), (x-.080, z-.120), (x-.34, .140)]
        verts = [(a, y+t, b) for t in (-.004, .004) for a, b in prof]
        n = len(prof)
        mesh('Diffuser fin', verts, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))] +
             [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], trim, False)


group('Body', shell)
group('Greenhouse', greenhouse)
group('Wipers', wipers)
for axle in range(2):
    for sign in SIDES:
        group(('Front ' if axle == 0 else 'Rear ')+SIDE[sign], wheel, axle, sign)
group('Front end', front_end)
group('Body side', body_side)
group('Deck end', deck_end)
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
out = Path(os.getenv('SPRINT_HEAVY', ROOT / '_out')).resolve() / VEHICLE.relative_to(ROOT)  # noqa: F821
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out / f"McLaren-{spec['model']}-{spec['year']}.blend"), compress=True)
