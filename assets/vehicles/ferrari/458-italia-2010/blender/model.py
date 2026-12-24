"""Ferri 458 Italia, based on the 2010 Ferrari 458 Italia. Metres, X from nose to tail, front faces -X.

Profile curves come from a side photo rectified with the published length,
wheelbase and height. See references/README.md for measured and estimated values.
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
from body_tools import (ease, curve, fair, inside, dense, pocket, cut_grid, lattice,
                        clear_lens, group, seq)

bpy.ops.wm.read_factory_settings(use_empty=True)
spec = json.loads((VEHICLE / 'vehicle.json').read_text(encoding='utf-8'))
dims, est = spec['dimensions_m'], spec['estimated_m']
L = dims['length']
AX = (est['front_axle_from_nose'], est['front_axle_from_nose'] + dims['wheelbase'])
TRACK = (dims['front_track'] / 2, dims['rear_track'] / 2)
RADIUS = (est['front_wheel_radius'], est['rear_wheel_radius'])
ARCH = (.390, .397)
SIDES = (-1, 1)
SIDE = {-1: 'left', 1: 'right'}

paint = material('Rosso corsa | clear coat', (.52, .006, .008), .3, .35, 1)
black = material('Piano black', (.006, .008, .011), .2, 0, .4)
glass = material('Privacy glass | opaque', (.003, .006, .010), .05)
rubber = material('Soft compound', (.018, .019, .021), .7)
dark = material('Recess', (.0009, .001, .0013), .92)
trim = material('Graphite aero', (.011, .0115, .0125), .42)
alloy = material('Machined alloy', (.62, .63, .65), .20, .95)
grey = material('Graphite alloy', (.050, .052, .056), .34, .85)
barrel = material('Barrel alloy', (.24, .245, .255), .32, .9)
steel = material('Polished steel', (.62, .61, .58), .12, 1)
ceramic = material('Carbon ceramic', (.12, .108, .098), .39, .72)
letters = material('Plate letters', (.80, .81, .82), .35, 0, .3)
bronze = material('Winglet satin', (.115, .105, .098), .34, .7)
caliper = material('Rosso caliper', (.55, .006, .006), .3, .05, .6)
# Lamp interiors are silver on the real car; only the outer seal is black.
bezel = material('Lamp satin aluminium', (.40, .41, .42), .32, .8, .2)
frame = material('Lamp satin silver', (.27, .28, .29), .32, .8, .2)
channel = material('Lamp channel silver', (.45, .46, .475), .28, .8, .2)
chrome = material('Lamp chrome', (.80, .81, .82), .16, 1)
switches()
led = lamp(material('White LED', (1, 1, 1), .15, 0, .6), {'drl': 5}, (.8, .91, 1))
projector = lamp(material('Projector lens', (.030, .036, .046), .04, .2, 1),
                 {'low': 38, 'high': 55}, (.84, .92, 1))
reflector = lamp(material('Lamp reflector', (.92, .93, .94), .24, .7, .5), {'low': .35, 'high': 16}, (.84, .92, 1))
ruby = lamp(material('Tail pod ruby', (.24, .002, .002), .12, 0, 1), {'tail': .05, 'brake': .5}, (1, .012, .004))
reverse = lamp(material('Reverse lens', (.80, .81, .82), .16, .3, 1), {'reverse': 9}, (1, .97, .92))
tail = {s: lamp(material('Light guide ' + SIDE[s], (.26, .002, .001), .21, .1, .4),
                {'tail': .50, 'brake': 9}, (1, .008, .003)) for s in SIDES}
badge_front = lamp(material('Badge light front', (.78, .80, .82), .25, 0, .3), {'badge': 3}, (.86, .93, 1))
badge_rear = lamp(material('Badge light rear', (.78, .76, .75), .25, 0, .3), {'badge': 3.2}, (1, .02, .008))
turn = {s: lamp(material('Turn signal ' + SIDE[s], (1, 1, .99), .22, 0, .5),
                {'turn_' + SIDE[s]: 4}, (1, .2, .006)) for s in SIDES}
lens = clear_lens()

# Longitudinal curves, all in the unswept frame.
plan = fair([(0, .812), (.03, .836), (.09, .858), (.20, .892), (.45, .938), (.75, .956), (1.08, .961), (1.7, .920), (2.4, .920),
             (3.0, .945), (3.70, .9668), (4.10, .956), (4.36, .940), (4.48, .920), (L, .908)])


def width(x):
    # Elliptic corners meet the bumpers with a continuous tangent.
    n, t = max(0, 1-x/.10), max(0, 1-(L-x)/.13)
    return plan(x) - .050*(1-sqrt(1-min(1, n)**2)) - .050*(1-sqrt(1-min(1, t)**2))


floor = fair([(0, .172), (.7, .150), (1.5, .132), (3.2, .128), (4.1, .150), (L, .190)])
crest_z = fair([(0, .495), (.04, .545), (.10, .592), (.20, .652), (.30, .693), (.40, .725), (.50, .752), (.60, .774),
                (.70, .791), (.80, .802), (.94, .810), (1.08, .813), (1.20, .811), (1.31, .803), (1.49, .787),
                (1.92, .792), (2.19, .812), (2.466, .845), (2.69, .877), (2.88, .922), (3.0, .952), (3.154, .978),
                (3.299, .985), (3.425, .966), (3.609, .926), (3.83, .904), (3.97, .894), (4.09, .884), (4.30, .874),
                (L, .862)], .06)
crest_y = fair([(0, .60), (.12, .675), (.4, .735), (1.08, .772), (1.6, .79), (2.4, .80), (3.0, .785), (3.4, .77),
                (3.8, .785), (4.3, .775), (L, .745)])
center_z = fair([(0, .455), (.03, .480), (.10, .522), (.25, .590), (.50, .678), (.80, .757), (1.05, .803), (1.2, .826),
                 (1.8, .83), (2.7, .87), (3.2, .905), (3.6, .912), (4.0, .895), (4.35, .888), (L, .880)])
# Tail outline by height: lip, tucked lamps, bumper crown and diffuser.
tail_x = curve([(.05, .115), (.215, .047), (.30, .030), (.384, .016), (.48, .004), (.572, 0), (.628, .008),
                (.690, .040), (.751, .070), (.80, .078), (.872, .070), (.92, .10)])


def hood_lip(a):
    """Height of the front edge of the hood at |y| = a."""
    return center_z(0) + (crest_z(0)-center_z(0))*sin(pi/2*min(1, a/crest_y(0))**1.7)


# Depth of the nose roll that leaves with the same slope as the hood behind it.
roll_depth = fair([(a, .0575/((center_z(.01)-center_z(0))/.01 + (crest_z(.01)-crest_z(0)-center_z(.01)+center_z(0))/.01
                              * sin(pi/2*min(1, a/crest_y(0))**1.7))) for a in seq(0, 1.1, 23)], .04)
lip_at = fair([(a, hood_lip(a)) for a in seq(0, 1.1, 45)], .02)


def front_sweep(a, z):
    roll = min(1, max(0, (z-lip_at(a)+.115)/.115))
    return .28*a*a + .21*a**6 + roll_depth(a)*roll*roll + .030*ease(.40, .30, z) - .040*ease(.30, .21, z)


def back_sweep(a, z):
    # Trapezoidal scoop around the plate: crisp at the top, fading out at the bottom.
    half = .29 + .80*(z-.42)
    scoop = .036*ease(.632, .612, z)*ease(.40, .60, z)*ease(half+.045, half-.015, a)
    return tail_x(z) + .23*a*a + .08*a**7 + scoop


def sweep(x, y, z):
    a = abs(y)
    return x + front_sweep(a, z)*ease(.95, 0, x) - back_sweep(a, z)*ease(L-.62, L, x)


def side_y(x, z):
    """Half width of the flank at a given height."""
    top_z, w = crest_z(x), width(x)
    axle = min(abs(x-a) for a in AX)
    near = exp(-(axle/.50)**4)
    tuck = .070 - .045*near
    # The bumper covers the tyre behind the rear wheel, then tucks in again.
    tuck += (.002+.026*ease(4.20, 4.42, x)-tuck)*ease(3.80, 4.04, x)
    y = w - tuck*ease(.42, floor(x)-.02, z)
    # Shoulder rolls into the fender crest.
    start = min(.50, top_z-.12)
    t = min(1, max(0, (z-start)/(top_z-start)))
    y -= (w - crest_y(x))*(1-(1-t**2.5)**.62)
    # Clean door: soft waist above the handle line, tuck above the painted sill.
    door = ease(1.45, 1.95, x)*ease(3.45, 2.75, x)
    y -= .016*door*exp(-((z-.70)/.10)**2)
    y -= .034*ease(1.45, 1.95, x)*ease(3.36-1.5*(z-.15), 3.14-1.5*(z-.15), x)*exp(-((z-.285)/.075)**2)
    y += .030*ease(1.45, 1.75, x)*ease(3.42, 3.15, x)*exp(-((z-.150)/.045)**2)
    # Flared lower corner of the front bumper.
    fold = .225+.32*x
    y += .027*ease(.0, .14, x)*ease(.82, .45, x)*ease(fold+.018, fold-.012, z)*ease(floor(x)-.03, floor(x)+.05, z)
    # Vent scooped into the fender behind the lamp.
    t = (x-.25)/.52
    if 0 < t < 1:
        drop = .636+.104*t-z
        y -= .030*ease(0, .10, t)*(1-t)**1.1*ease(-.003, .006, drop)*ease(.016+.052*(1-t), .004, drop)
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
    rear_zone = ease(3.1, 3.45, x)*ease(4.45, 4.1, x)
    z = m + (c-m)*sin(pi/2*u**1.7)
    ur = .40 + .22*ease(.20, 1.25, x)
    z += .009*front*exp(-(sqrt((u-ur)**2+.0004)-.02)/.16)
    z -= .017*front*exp(-((u-ur-.21)/.12)**2)
    z -= .024*rear_zone*exp(-((u-.62)/.20)**2)
    z += .007*exp(-((u-.90)/.09)**2)*(front+rear_zone)*(1-u**12)
    return (sweep(x, y, z), y, z+d)


def nose(y, z, d=0):
    return (sweep(0, y, z)-d, y, z)


def rear(y, z, d=0):
    return (sweep(L, y, z)+d, y, z)


# Openings. Lamp and vent in plan (x, |y|) before sweep; the rest as (y, z) from the front or rear.
LAMP = [(.026, .640), (.040, .612), (.090, .598), (.138, .608), (.185, .642), (.340, .700), (.600, .765), (.745, .802),
        (.765, .832), (.600, .836), (.280, .806), (.110, .764), (.045, .708)]
VENT = [(.142, .596), (.088, .586), (.066, .470), (.070, .395), (.080, .395), (.112, .490)]
LAMP_BOX = [(.050, .650), (.072, .624), (.125, .626), (.180, .660), (.245, .722), (.228, .774), (.125, .752), (.062, .706)]
MOUTH = [(-.700, .370), (.700, .370), (.718, .332), (.645, .206), (-.645, .206), (-.718, .332)]
OUTLET = [(.360, .848), (.830, .848), (.845, .765), (.790, .710), (.490, .706), (.420, .748)]
DIFFUSER = [(-.700, .432), (-.330, .372), (-.232, .322), (-.205, .218), (.205, .218), (.232, .322), (.330, .372),
            (.700, .432), (.745, .235), (.745, .03), (-.745, .03), (-.745, .235)]
EXHAUST = [(-.202, .384), (.202, .384), (.202, .240), (-.202, .240)]
mouth, vent, lamp_edge = dense(MOUTH, .13), dense(VENT, .08), dense(LAMP, .06)
diffuser, exhaust = dense(DIFFUSER, .12), dense(EXHAUST, .30)
outlets = [[(s*y, z) for y, z in dense(OUTLET, .10)] for s in SIDES]


def shell():
    stations = list(seq(0, L, 420)) + list(seq(.01, .90, 200))
    stations.extend(.10*(1-cos(t)) for t in seq(0, pi/2, 40))
    stations.extend(L-.13*(1-cos(t)) for t in seq(0, pi/2, 40))
    for a, r in zip(AX, ARCH):
        stations.extend(a + r*sin(t) for t in seq(-pi/2, pi/2, 121))
    stations = sorted(set(round(x, 6) for x in stations))
    deck, flanks = [], {s: [] for s in SIDES}
    for x in stations:
        low = floor(x)
        for a, r, R in zip(AX, ARCH, RADIUS):
            if abs(x-a) <= r:
                low = max(low, R + sqrt(max(0, r*r-(x-a)**2)))
        for s in SIDES:
            flanks[s].append([side(x, z, s) for z in low+(crest_z(x)-low)*np.sin(seq(0, pi/2, 96))])
        w = side_y(x, crest_z(x))
        deck.append([top(x, v*w) for v in seq(-1, 1, 331)])
    in_lamp, in_vent = inside(lamp_edge), inside(vent)
    middle = [(a+b)/2 for a, b in zip(stations, stations[1:])]
    deck = np.array(deck)

    def in_deck(i, j):
        x = middle[i]
        if not .004 < x < .9:
            return False
        y = abs(deck[i, j, 1]+deck[i, j+1, 1])/2
        return in_lamp(x, y) or in_vent(x, y)
    cut_grid('Hood and deck', deck, paint, in_deck, True)
    for s in SIDES:
        rows = np.array(flanks[s])

        def in_flank(i, j):
            x, z = middle[i], rows[i, j, 2]
            return .004 < x < .9 and z > crest_z(x)-.16 and in_lamp(x, abs(rows[i, j, 1]+rows[i, j+1, 1])/2)
        cut_grid('Flank '+SIDE[s], rows, paint, in_flank, s < 0)
        rim = [r[0] for r in flanks[s]]
        inner = [(x, y-s*.010, z+.002) for x, y, z in rim]
        surface('Return lip', [rim, inner], paint)
        surface('Wheel well', [inner, [(x, s*.56, z) for x, y, z in rim]], dark)
        for a in AX:
            block('Inner liner', (a, s*.545, .455), (.70, .05, .57), dark)
    for is_rear in (False, True):
        x = L if is_rear else 0
        rows = []
        for u in seq(0, 1, 170):
            row = []
            for v in seq(-1, 1, 271):
                w = side_y(x, crest_z(x))
                z = floor(x)*(1-u) + top(x, v*w)[2]*u
                y = v*side_y(x, floor(x)*(1-u)+crest_z(x)*u)
                row.append((sweep(x, y, z), y, z))
            rows.append(row)
        rows = np.array(rows)
        holes = [inside(h) for h in ([diffuser, exhaust]+outlets if is_rear else [mouth])]
        mid = (rows[:-1, :-1]+rows[1:, 1:])/2
        cut_grid('Tail skin' if is_rear else 'Nose skin', rows, paint,
                 lambda i, j: any(h(mid[i, j, 1], mid[i, j, 2]) for h in holes), not is_rear)
    block('Undertray', (2.35, 0, .185), (3.7, 1.2, .05), dark, .015)


# Greenhouse. Ridge measured on the profile, side glass leans inwards.
ridge = fair([(1.05, .785), (1.11, .808), (1.374, .892), (1.616, 1.012), (1.777, 1.083), (2.0, 1.167), (2.142, 1.201),
              (2.30, 1.2145), (2.505, 1.210), (2.686, 1.195), (2.888, 1.171), (2.989, 1.150), (3.251, 1.086),
              (3.551, 1.011), (3.795, .949), (3.997, .897), (4.07, .868)], .07)
cab = fair([(1.05, .75), (1.6, .757), (2.2, .768), (2.75, .762), (3.05, .738), (3.4, .680), (4.07, .53)])
SILL = .79


def rail(x):
    return cab(x) - .56*(ridge(x)-.045-SILL) - .05


def roof(x, y, d=0):
    return (x, y, ridge(x) - .040*(y/rail(x))**2 + d)


def flank(x, z, s, d=0):
    lean = .56 + .10*ease(1.0, 1.2, z)
    return (x, s*(cab(x) - lean*(z-SILL) + d), z)


def greenhouse():
    rows = []
    for x in seq(1.05, 4.07, 260):
        w, z = rail(x), ridge(x)-.040
        p, q = np.array((x, w, z)), np.array((x, w+.045, z-.008))
        r = np.array(flank(x, z-.080, 1))
        corner = [(1-t)**2*p + 2*t*(1-t)*q + t*t*r for t in seq(0, 1, 13)]
        half = ([roof(x, y) for y in seq(0, w, 28)[:-1]] + corner +
                [flank(x, h, 1) for h in seq(z-.080, min(z-.09, SILL-.10+.14*ease(2.45, 2.85, x)), 14)[1:]])
        rows.append([(a, -b, c) for a, b, c in half[:0:-1]]+half)
    surface('Cabin shell', rows, paint, reverse=True)
    base = lambda v: 1.150+.235*v*v
    for name, x0, x1, bow0, bow1, narrow in (('Windshield', 1.150, 1.960, .235, .105, 0),
                                             ('Engine cover glass', 2.985, 4.000, .05, -.03, .20)):
        grid = []
        for t in seq(0, 1, 56):
            row = []
            for v in seq(-1, 1, 80):
                a, b = x0+bow0*v*v, x1+bow1*v*v
                x = a+t*(b-a)
                row.append(roof(x, (rail(x)-.004)*v*(1-narrow*t), .003))
            grid.append(row)
        surface(name, grid, glass, reverse=True)
        for edge in (grid[0], grid[-1], [r[0] for r in grid], [r[-1] for r in grid]):
            line('Glass seal', edge, .0045, black)
    surface('Cowl', [[roof(max(1.06, base(v)-gap), (rail(base(v))-.004)*v, .0022) for v in seq(-1, 1, 80)]
                     for gap in seq(.105, -.004, 10)], trim, reverse=True)
    for s in SIDES:
        put = lambda x, z: flank(x, z, s, .004)
        door = [(1.568, .786), (1.696, .860), (1.916, .990), (2.100, 1.072), (2.246, 1.104), (2.400, 1.110),
                (2.560, 1.098), (2.706, 1.072), (2.682, .880), (2.465, .850), (2.190, .817), (1.916, .795)]
        quarter = [(2.716, .886), (2.738, 1.064), (2.895, 1.010), (2.962, .952), (2.940, .940)]
        panel('Door glass', door, put, glass, black, .009, .08, 21)
        panel('Quarter glass', quarter, put, glass, black, .007, .12, 15)
        # Air intake hidden between the roof pillar and the haunch.
        panel('Pillar intake', [(2.900, 1.022), (3.165, .985), (3.080, .955), (2.968, .950)],
              lambda x, z: flank(x, z, s, .005), dark, black, .0045, .08, 11)
        # Black strips between the engine cover and the roof pillars.
        rows = []
        for t in seq(0, 1, 50):
            x = 3.035+(3.970-3.035)*t
            w = rail(x)
            inner = (w-.004)*(1-.20*(x-2.985)/1.015)+.004
            rows.append([roof(x, s*(inner+(w+.006-inner)*u), .0035) for u in seq(0, 1, 8)])
        surface('Cover strip', rows, black, reverse=s > 0)


def wipers():
    for y0, y1 in ((-.60, -.03), (.03, .62)):
        path = []
        for t in seq(0, 1, 24):
            y = y0+(y1-y0)*t
            path.append(roof(1.150+.235*(y/rail(1.22))**2+.028+.030*sin(pi*t), y, .012))
        line('Wiper', path, .0055, black)


def wheel(i, s):
    x, y, R = AX[i], TRACK[i], RADIUS[i]
    w = .1175 if i == 0 else .1475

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
    for r in (.274, .279, .310):
        spin('Sidewall rib', [(r, w-.002), (r+.001, w+.0008), (r+.002, w-.002)], rubber)
    spin('Rim lip', [(.262, w-.012), (.262, w-.006), (.256, w-.002), (.246, w-.004), (.240, w-.018), (.236, w-.050)], alloy)
    spin('Barrel', [(.262, -w), (.262, w-.012), (.238, w-.045), (.238, -w)], grey)
    rotor = .199 if i == 0 else .180
    disc = w-.085
    spin('Disc', [(.07, disc-.028), (rotor, disc-.028), (rotor, disc), (.07, disc)], ceramic)
    spin('Disc hat', [(.10, disc+.001), (.095, disc+.010), (.02, disc+.012)], trim)
    for j in range(30):
        for k in range(3):
            a = (j+k*.33)*2*pi/30
            line('Drilling', [pos(a, rotor-.018-k*.022, t) for t in (disc-.001, disc+.0012)], .0036, dark)
    rows = []
    for a in seq(-.55, .55, 22):
        a += 0 if i == 0 else pi
        rows.append([pos(a, r, t) for r, t in ((rotor-.062, disc+.008), (rotor-.058, disc+.036),
                    (rotor+.006, disc+.040), (rotor+.020, disc+.030), (rotor+.022, disc-.03))])
    surface('Caliper', rows, caliper)
    face = w-.020
    front = curve([(.0, face-.020), (.060, face-.020), (.120, face-.014), (.180, face-.007), (.250, face-.001)])
    half = curve([(.030, .0212), (.045, .0322), (.054, .0382), (.065, .0360), (.080, .0320), (.130, .0285), (.180, .0265),
                  (.215, .0265), (.236, .0300), (.252, .0400)])
    groove = curve([(.030, .0135), (.075, .0130), (.150, .0080), (.232, .0022), (.252, .0020)])
    spin('Hub', [(.001, face-.0205), (.050, face-.0205), (.074, face-.0205), (.080, face-.026), (.080, face-.070)], alloy)
    spin('Cap', [(.001, face-.0165), (.027, face-.0172), (.031, face-.0205)], black)
    start = 36 if i == 0 else 8
    for j in range(5):
        a = (start+72*j)*pi/180
        c, d = cos(a), sin(a)
        # u along the arm, q across it, t outwards.
        at = lambda u, q, t: (x+u*c-q*d, s*(y+t), R+u*d+q*c)
        radii = seq(.030, .252, 34)
        for sign in SIDES:
            flip = (sign > 0) != (s > 0)
            surface('Arm face', [[at(u, sign*q, t) for q, t in (
                (half(u), front(u)-.0016), (half(u)-.0015, front(u)), (groove(u)+.0010, front(u)), (groove(u), front(u)-.0010))]
                for u in radii], alloy, reverse=flip)
            surface('Arm side', [[at(u, sign*half(u), front(u)-.0016), at(u, sign*(half(u)+.004), front(u)-.030),
                                  at(u, sign*(half(u)+.001), front(u)-.044)] for u in radii], grey, reverse=not flip)
        surface('Arm groove', [[at(u, v*groove(u), front(u)-.0010-.55*groove(u)*(1-v*v)) for v in seq(-1, 1, 9)]
                               for u in radii], grey)
        disc_at = lambda r, t: [at(.057+r*cos(k), r*sin(k), front(.057)+t) for k in seq(0, 2*pi, 32, endpoint=False)]
        surface('Bolt recess', [disc_at(.0165, .0006), disc_at(.0155, .0008), disc_at(.001, .0008)], black, True)
        surface('Wheel bolt', [disc_at(.0105*cos(k), .001+.011*sin(k)) for k in seq(0, pi/2-.02, 8)], chrome, True)
    line('Valve', [pos(start*pi/180+pi/5, .236, t) for t in (w-.045, w-.020)], .004, steel)


def lamp_skin():
    """Body height as a function of plan position, over the crest and down the fender."""
    xs, ys = seq(.0, .92, 185), seq(.34, .88, 160)
    grid = []
    for x in xs:
        c = crest_z(x)
        w, zs = side_y(x, c), seq(c-.30, c, 140)
        wide = np.maximum.accumulate([side_y(x, z) for z in zs[::-1]])
        grid.append([top(x, y)[2] if y <= w else float(np.interp(y, wide, zs[::-1])) for y in ys])
    grid = np.array(grid)

    def height(x, y):
        a = min(len(xs)-1.001, max(0, (x-xs[0])/(xs[1]-xs[0])))
        b = min(len(ys)-1.001, max(0, (y-ys[0])/(ys[1]-ys[0])))
        i, j = int(a), int(b)
        a, b = a-i, b-j
        return ((grid[i, j]*(1-b)+grid[i, j+1]*b)*(1-a) + (grid[i+1, j]*(1-b)+grid[i+1, j+1]*b)*a)

    def point(x, y):
        z = height(x, y)
        return np.array((sweep(x, y, z), y, z))

    def at(x, y, d=0):
        e = .008
        n = np.cross(point(x+e, y)-point(max(0, x-e), y), point(x, y+e)-point(x, y-e))
        return point(x, y) + d*n/np.linalg.norm(n)
    return at


def headlamp(s, skin):
    on = lambda x, y, d=0: (lambda p: (p[0], s*p[1], p[2]))(skin(x, y, d))
    box = dense(LAMP_BOX, .24)
    # LED cells run back along the fender between these two edges.
    outer = [curve([(0, a), (.33, b), (.66, c), (1, d)]) for a, b, c, d in ((.268, .420, .575, .735), (.788, .812, .824, .823))]
    inner = [curve([(0, a), (.33, b), (.66, c), (1, d)]) for a, b, c, d in ((.262, .400, .560, .722), (.690, .729, .768, .806))]
    lane = lambda t, u: tuple(o(t)+(i(t)-o(t))*u for o, i in zip(outer, inner))
    strip = [lane(t, 0) for t in seq(0, 1, 40)]+[lane(t, 1) for t in seq(1, 0, 40)]

    def patch(name, outline, holes, depth, mat, step):
        lo, hi = np.min(outline, 0), np.max(outline, 0)
        xs, ys = np.arange(lo[0], hi[0]+step, step), np.arange(lo[1], hi[1]+step, step)
        index, verts, faces = {}, [], []
        within, blocked = inside(outline), [inside(h) for h in holes]

        def vertex(i, j):
            if (i, j) not in index:
                index[i, j] = len(verts)
                verts.append(on(xs[0]+i*step, ys[0]+j*step, depth))
            return index[i, j]
        for i in range(len(xs)-1):
            for j in range(len(ys)-1):
                q = (xs[0]+(i+.5)*step, ys[0]+(j+.5)*step)
                if within(*q) and not any(h(*q) for h in blocked):
                    f = (vertex(i, j), vertex(i+1, j), vertex(i+1, j+1), vertex(i, j+1))
                    faces.append(f if s > 0 else f[::-1])
        mesh(name, verts, faces, mat)

    def well(name, outline, start, depth, shrink, wall, back, edge_mat, radius=.0016):
        c = np.mean(outline, 0)
        ring = lambda k, d: [on(*(c+(np.array(p)-c)*k), d) for p in outline]
        surface(name+' wall', [ring(1, start), ring((1+shrink)/2, (start+depth)/2), ring(shrink, depth)], wall, True)
        surface(name+' floor', [ring(k, depth) for k in (shrink, shrink*.5, .001)], back, True)
        line(name+' edge', ring(1, start), radius, edge_mat, True)

    # Mesh vent between the lamp and the hood.
    well('Hood vent', vent, 0, -.045, .90, dark, dark, black, .0028)
    lattice('Vent mesh', vent, .013, lambda x, y: on(x, y, -.012), trim)
    line('Lamp gap', [on(*p, -.0008) for p in lamp_edge], .0029, dark, True)
    surface('Lamp wall', [[on(*p, d) for p in lamp_edge] for d in (0, -.011)], frame, True)
    patch('Lamp frame', lamp_edge, [box, strip], -.010, frame, .0035)
    # Projector in a satin well, chrome bowl around it.
    well('Lamp box', box, -.010, -.066, .95, frame, channel, bezel)
    panel('Reflector', [(.060, .652), (.078, .632), (.125, .634), (.176, .664), (.232, .722), (.218, .762), (.126, .743), (.070, .702)],
          lambda x, y: on(x, y, -.060), reflector, None, .001, .18, 13)
    c = np.array(on(.132, .690, -.026))
    aim = np.array((-1, s*.10, .20))/hypot(1, .10, .20)
    right = np.cross(aim, (0, 0, 1))
    right /= np.linalg.norm(right)
    up = np.cross(right, aim)
    circle = lambda r, d: [tuple(c+aim*d+right*r*cos(t)+up*r*sin(t)) for t in seq(0, 2*pi, 48, endpoint=False)]
    surface('Projector lens', [circle(.0285*cos(t), .016*sin(t)) for t in seq(0, pi/2-.01, 12)], projector, True, reverse=True)
    surface('Projector barrel', [circle(.029, 0), circle(.0335, .003), circle(.0355, -.002), circle(.0355, -.040)], bezel, True)
    line('Projector ring', circle(.0315, .003), .0022, chrome, True)
    well('LED channel', strip, -.010, -.036, .985, frame, channel, bezel)
    count = 10
    for i in range(count):
        t0, t1 = (i+.10)/count, (i+.94)/count
        tm = (t0+t1)/2
        cell = lambda a, b, h, k: [on(*lane(t0+(t1-t0)*a, u), h) for u in seq(b, k, 8)]
        surface('Cell rib', [cell(0, .02, -.034, .98), cell(0, .02, -.013, .98), cell(.14, .02, -.013, .98),
                             cell(.14, .02, -.034, .98)], bezel)
        # Each LED sits in a chrome half cup that throws light forwards.
        surface('LED cup', [[on(*lane(t0+(t1-t0)*(.18+.78*a), .05+.52*b), -.034+.009*(2*b-1)**2*(1 if b > .5 else .3)+.004*a)
                             for b in seq(0, 1, 12)] for a in seq(0, 1, 6)], chrome)
        core = [lane(t0+(t1-t0)*a, b) for a, b in ((.24, .08), (.92, .08), (.92, .40), (.24, .40))]
        panel('LED cell', core, lambda x, y: on(x, y, -.0215), led, None, .001, .30, 5)
        a = lane(tm, .72)
        oval('Turn cell', on(*a, -.031), (.0065*(1-.5*tm),)*3, turn[s])
    patch('Lamp cover', lamp_edge, [], 0, lens, .006)


def front_end():
    skin = lamp_skin()
    pocket('Mouth', mouth, nose, .035, .140, paint, dark, dark, .006)
    surface('Splitter', [[(sweep(0, y, .19)+dx+.024*ease(0, .72, abs(y)), y, z) for y in seq(-.62, .62, 120)]
                         for dx, z in ((.130, .213), (.010, .206), (-.010, .198), (-.015, .187), (-.008, .173), (.14, .160))],
            paint, True)
    # Satin panel with the shield in the middle of the mouth.
    centre = lambda y, z, d=0: nose(y, z, d-.040-.55*y*y)
    surface('Mouth centre', [[centre(y, z) for y in seq(-.190, .190, 20)] for z in seq(.212, .364, 10)], trim, reverse=True)
    shield('Grille shield', centre, (0, .268), .088, -1, black, steel, steel, .002)
    for s in SIDES:
        headlamp(s, skin)
        lattice('Intake mesh', [(.200, .366), (.682, .366), (.700, .332), (.632, .212), (.200, .212)], .017,
                lambda y, z: nose(s*y, z, -.105), black)
        # Flexible winglet: rises at the centre and flattens outwards.
        path = curve([(.170, .306), (.200, .302), (.235, .274), (.275, .250), (.350, .245), (.490, .252), (.690, .272)])
        rows = [[nose(s*y, path(y)+h, d) for d, h in ((-.014, 0), (-.020, .005), (-.090, .011), (-.090, .003), (-.020, -.005))]
                for y in seq(.172, .668, 60)]
        surface('Mouth winglet', rows, trim, True)
        line('Winglet edge', [nose(s*y, path(y), -.014) for y in seq(.172, .668, 60)], .0058, bronze)
        washer = [(.752+.020*cos(k), .452+.017*sin(k)) for k in seq(0, 2*pi, 30, endpoint=False)]
        line('Washer cover', [nose(s*y, z, .0002) for y, z in washer], .0009, dark, True)
        out = nose(s*.68, .60, .05)
        beam('Low beam '+SIDE[s], (out[0]+.12, s*.68, .70), (-1, s*.03, -.075), {'low': 130}, 92)
        beam('High beam '+SIDE[s], (out[0]+.12, s*.62, .70), (-1, 0, -.012), {'high': 420}, 26)
        line('Hood side gap', [top(x, s*(.750-.040*ease(.60, 1.20, x)), .0006) for x in seq(.565, 1.16, 50)], .0014, dark)
    line('Hood front gap', [top(.100-.030*ease(0, .40, abs(y)), y, .0006) for y in seq(-.41, .41, 80)], .0016, dark)
    # Laid along the hood tip by arc length, so the artwork keeps its proportions.
    arc_x = seq(0, .50, 300)
    arc = np.array([top(x, 0) for x in arc_x])
    run = np.concatenate(([0], np.cumsum(np.hypot(np.diff(arc[:, 0]), np.diff(arc[:, 2])))))
    middle = float(np.interp(.172, arc_x, run))

    def hood_tip(y, v, d):
        x = float(np.interp(middle+v*1.15, run, arc_x))
        a, b = top(x-.004, y), top(x+.004, y)
        dx, dz = b[0]-a[0], b[2]-a[2]
        n = hypot(dx, dz)
        return ((a[0]+b[0])/2-d*dz/n, y, (a[2]+b[2])/2+d*dx/n)
    shield('Front shield', hood_tip, (0, 0), .118, -1, black, badge_front, steel, .0015)


def body_side():
    for s in SIDES:
        path = [(1.560, .790), (1.528, .700), (1.525, .420), (1.540, .206), (2.560, .226), (2.690, .285),
                (2.752, .440), (2.800, .640), (2.798, .755), (2.700, .880)]
        smooth = rounded(path, .30, 7)[4:-4]
        line('Door gap', [side(x, z, s, .0008) for a, b in zip(smooth, smooth[1:]) for x, z in seq(a, b, 5)], .0022, dark)
        # Blade handle over a scooped recess.
        panel('Handle recess', [(2.640, .700), (2.735, .738), (2.760, .728), (2.755, .690), (2.735, .684)],
              lambda x, z: side(x, z, s, .0010), trim, None, .001, .25, 7)
        rows = []
        for t in seq(0, 1, 16):
            x, h = 2.625+.112*t, .003+.017*t**.8
            rows.append([side(x, .702+.012*t+a, s, d) for a, d in ((-h, .001), (-h*.6, .012), (0, .016), (h*.6, .014), (h, .002))])
        rows.append([side(2.739, .714+a, s, .001) for a in (-.018, -.01, 0, .01, .018)])
        surface('Handle', rows, paint)
        oval('Door lock', side(2.655, .622, s, .001), (.009, .003, .009), steel)
        if s > 0:
            line('Fuel cap', [side(3.40+.072*cos(k), .800+.066*sin(k), s, .0006) for k in seq(0, 2*pi, 60, endpoint=False)], .0014, dark, True)
        line('Lower crease', [side(x, .392+.018*(x-2.75), s, .001) for x in seq(2.755, 3.33, 40)], .0016, dark)
        shield('Fender shield '+SIDE[s], lambda a, z, d: side(a, z, s, d), (1.432, .712), .092, -s, black, steel, steel, .002)
        # Shadow gap below the painted sill.
        surface('Sill shadow', [[(x, s*b, z) for b, z in ((side_y(x, .15)-.004, floor(x)+.004), (side_y(x, .15)-.030, .112),
                                 (side_y(x, .15)-.16, .112))] for x in seq(1.47, 3.33, 60)], trim)
        # Mirror: one wing-shaped loft from the door to the tip.
        path = [curve(list(zip((0, .14, .28, .42, .56, .72, .87, .97, 1), v))) for v in (
            (1.672, 1.680, 1.708, 1.752, 1.790, 1.800, 1.798, 1.795, 1.794),
            (.860, .886, .908, .928, .952, .992, 1.032, 1.057, 1.062),
            (.708, .732, .772, .812, .833, .840, .840, .839, .839),
            (.078, .070, .070, .084, .096, .096, .080, .042, .002),
            (.017, .021, .032, .049, .057, .058, .047, .024, .002))]
        shell_rows, face_rows = [], []
        for t in seq(0, 1, 60):
            cx, cy, cz, hx, hz = (f(t) for f in path)
            back = hx*(1-.42*ease(.30, .56, t))
            q = lambda c, n: abs(c)**n*(1 if c > 0 else -1)
            shell_rows.append([(cx+(back*q(cos(a), .55) if cos(a) > 0 else hx*1.18*cos(a)), s*cy, cz+hz*q(sin(a), .85))
                               for a in seq(0, 2*pi, 48, endpoint=False)])
            if .50 < t < .93:
                face_rows.append([(cx+back+.0008, s*cy, cz+hz*.80*h) for h in (-1, -.5, 0, .5, 1)])
        surface('Mirror housing', shell_rows, paint, True)
        surface('Mirror glass', face_rows, steel)
        line('Rear bumper seam', [side(x, z, s, .001) for x, z in zip(seq(4.02, 4.50, 30), seq(.672, .752, 30))], .0016, dark)


def tail_end():
    shield('Rear shield', lambda y, z, d: rear(y, z, d+.004), (0, .782), .112, 1, black, badge_rear, steel, .003)
    panel('Plate', [(-.26, .600), (.26, .600), (.26, .490), (-.26, .490)], lambda y, z: rear(y, z, .006), black, trim, .003, .05, 9)
    nameplate(spec['name'], lambda y, z, d: rear(y, z, .006+d), (0, .545), (.44, .056), letters)
    line('High brake lamp', [rear(y, .868, .002) for y in seq(-.20, .20, 20)], .004, ruby)
    # Lower openings: diffuser on both sides of the exhaust pod.
    pocket('Diffuser', diffuser, rear, .022, .150, paint, trim, dark, .006, .985, .245)
    pocket('Exhaust pod', exhaust, rear, .012, .034, paint, trim, black, .005, .95)
    lattice('Pod mesh', [(-.19, .376), (.19, .376), (.19, .248), (-.19, .248)], .013, lambda y, z: rear(y, z, -.030), trim)
    for y in (-.122, 0, .122):
        x = rear(y, .309)[0]
        pipe = lambda r, d: [(x+d, y+r*cos(t), .309+r*sin(t)) for t in seq(0, 2*pi, 56, endpoint=False)]
        surface('Tailpipe', [pipe(.052, -.09), pipe(.053, .010), pipe(.050, .016), pipe(.046, .013), pipe(.044, -.006)], steel, True)
        surface('Tailpipe bore', [pipe(.044, -.006), pipe(.043, -.085)], dark, True)
    pod_x = lambda y: rear(y, .24)[0]
    surface('Pod keel', [[(pod_x(y)+dx, y, z) for y in seq(-.225, .225, 30)]
                         for dx, z in ((-.002, .222), (-.012, .186), (-.045, .150), (-.40, .135))], trim)
    for s in SIDES:
        blade = curve([(.205, .300), (.420, .300), (.520, .283), (.610, .242), (.735, .216)])
        ramp = [[(3.98+(rear(y, .26)[0]-.004-3.98)*t, s*y, .135+(blade(y)-.135)*t**1.5+h) for y in seq(.205, .742, 60)]
                for t, h in [(t, 0) for t in seq(0, 1, 14)]+[(1, .010), (.88, .016)]]
        surface('Diffuser ramp', ramp, trim)
        line('Diffuser blade', [(rear(y, .26)[0]-.004, s*y, blade(y)+.004) for y in seq(.205, .742, 60)], .0070, trim)
        lattice('Lower mesh', [(.300, .358), (.690, .420), (.730, .235), (.610, .250), (.520, .290), (.290, .305)], .017,
                lambda y, z: rear(s*y, z, -.055), trim)
        for y, low, span in ((.250, .112, .34), (.385, .118, .28), (.520, .126, .22)):
            x, z = rear(y, .26)[0]-.008, blade(y)
            prof = [(x-span, z-.075), (x, z), (x+.004, z-.030), (x-.022, low+.012), (x-.050, low), (x-span, .120)]
            verts = [(a, s*y+t, b) for t in (-.0065, .0065) for a, b in prof]
            n = len(prof)
            mesh('Diffuser fin', verts, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))] +
                 [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], trim, False)
        # Rear fog reflector in the upper corner of the opening.
        line('Opening frame', [rear(s*y, z, -.012) for y, z in ((.235, .322), (.330, .363), (.690, .421), (.722, .340), (.733, .232))], .0095, trim)
        panel('Fog reflector', [(.600, .396), (.690, .411), (.704, .345), (.686, .322), (.618, .326)],
              lambda y, z: rear(s*y, z, -.014), ruby, trim, .006, .10, 7)
        # Mesh outlet beside the lamp.
        pocket('Lamp outlet', outlets[0 if s < 0 else 1], rear, .006, .070, paint, trim, dark, .0035, .94)
        lattice('Outlet mesh', [(.368, .844), (.826, .844), (.840, .766), (.786, .714), (.492, .710), (.426, .750)], .015,
                lambda y, z: rear(s*y, z, -.022), trim)
        # Round lamp on a ruby pod that grows out of the fender.
        cy, cz, slope = .790, .818, .40
        cx = rear(s*cy, cz)[0]+.036
        disc = lambda r, d, dy=0, dz=0: [(cx+d-slope*r*cos(t), s*(cy+dy+r*cos(t)), cz+dz+r*sin(t))
                                         for t in seq(0, 2*pi, 72, endpoint=False)]
        surface('Lamp pod', [disc(.030, -.300, -.030, .030), disc(.052, -.220, -.018, .022), disc(.070, -.130, -.007, .011),
                             disc(.081, -.050, 0, .002), disc(.084, 0), disc(.0815, .008)], ruby, True)
        surface('Lamp ring', [disc(.0815, .008), disc(.076, .012), disc(.060, .012), disc(.055, .006)], tail[s], True)
        surface('Lamp bowl', [disc(.055, .006), disc(.044, -.006), disc(.022, -.008)], chrome, True)
        for t in seq(0, 2*pi, 20, endpoint=False):
            r = .0485
            oval('Turn cell', (cx+.0005-slope*r*cos(t), s*(cy+r*cos(t)), cz+r*sin(t)), (.003, .0042, .0042), turn[s])
        surface('Reverse lens', [disc(.0235, -.006), disc(.020, .002), disc(.001, .005)], reverse, True)
        surface('Lamp glass', [disc(.0815, .0135), disc(.050, .0165), disc(.001, .0175)], lens, True)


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
bpy.ops.wm.save_as_mainfile(filepath=str(out / 'Ferrari-458-Italia-2010.blend'), compress=True)
