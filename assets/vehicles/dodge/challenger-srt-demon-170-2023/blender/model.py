"""Chaleger Demon 170, based on the 2023 Dodge Challenger SRT Demon 170. Metres, front axle at X = 0, nose towards -X."""
import sys
from math import cos, pi, sin
from pathlib import Path

import numpy as np

VEHICLE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(VEHICLE.parents[3]/'tools/blender/shared'), str(Path(__file__).parent)]
from kit import (NAME, SIDES, Shell, Wheel, bar, beam, clear_lens, clip, finish, group, lamp, line, material, mesh, outline, seen, seq, shrink,
                 slab, soften, spline, start, surface, switches, wheel_wells)

from badge import shield
from forms import bricks, carve, flow, look, press, sink, soft_path
from plate import nameplate
from skin import full
from loft import pchip, smooth
import surface as shape

spec = start(VEHICLE)
Shell.tidy = True
dims = spec['dimensions_m']
paint = material('Triple nickel | clear coat', (.52, .535, .57), .30, .62, 1)
satin = material('Satin black', (.0095, .010, .011), .44, 0, .15)
black = material('Piano black', (.006, .007, .009), .16, 0, .6)
glass = material('Privacy glass | opaque', (.003, .005, .008), .05)
rubber = material('Soft compound', (.018, .019, .021), .72)
dark = material('Recess', (.0012, .0013, .0016), .9)
trim = material('Graphite aero', (.011, .0115, .0125), .38, 0, .3)
grain = material('Grained plastic', (.014, .0145, .0155), .62)
grille = material('Grille satin', (.0095, .010, .011), .34, .1, .2)
steel = material('Machined aluminium', (.62, .63, .65), .24, 1)
core = material('Radiator core', (.20, .205, .21), .45, .8)
tip = material('Exhaust smoked steel', (.20, .20, .205), .18, 1)
wheel_black = material('Wheel satin carbon', (.034, .035, .037), .42, .55, .1)
bead = material('Bead ring', (.045, .046, .049), .30, .8)
rotor = material('Brake steel', (.24, .24, .245), .36, 1)
caliper = material('Caliper black', (.010, .010, .012), .30, 0, .6)
letters = material('Plate letters', (.80, .81, .82), .35, 0, .3)
chrome = material('Lamp chrome', (.80, .81, .82), .14, 1)
smoke = material('Lamp smoked chrome', (.085, .09, .10), .20, .85, .6)
switches()
drl = lamp(material('White LED', (.93, .95, 1), .18, 0, .6), {'drl': 3.2}, (.90, .95, 1))
projector = lamp(material('Projector lens', (.30, .32, .35), .05, .5, 1), {'low': 12, 'high': 50}, (.90, .95, 1))
ruby = lamp(material('Reflector ruby', (.30, .003, .003), .14, 0, 1), {'tail': .05, 'brake': .5}, (1, .012, .004))
amber = material('Reflector amber', (.55, .13, .003), .16, 0, 1)
stop = lamp(material('High brake light', (.10, .002, .002), .16, 0, 1), {'brake': 14}, (1, .012, .004))
tail = {s: lamp(material('Light guide '+NAME[s], (.45, .012, .006), .2, .1, .5), {'tail': 1.05, 'brake': 12}, (1, .045, .012)) for s in SIDES}
turn = {s: lamp(material('Turn signal '+NAME[s], (.34, .34, .345), .16, .4, .9), {'turn_'+NAME[s]: 5}, (1, .2, .006)) for s in SIDES}
reverse = lamp(material('Reverse lens', (.34, .345, .35), .16, .5, 1), {'reverse': 9}, (1, .97, .92))
badge_front = lamp(material('Badge light front', (.78, .80, .82), .25, 0, .3), {'badge': 3}, (.86, .93, 1))
badge_rear = lamp(material('Badge light rear', (.78, .76, .75), .25, 0, .3), {'badge': 3.2}, (1, .02, .008))
lens = clear_lens()

# Outlines traced on photographs with solved cameras and projected on the body: (X, |Y|, Z), (X, |Y|) from above or (|Y|, Z) from the ends.
WINDSHIELD = [(.475, 0), (.495, .30), (.548, .55), (.615, .73), (.655, .788), (.720, .792), (.873, .758), (1.001, .708), (1.127, .673), (1.193, .640),
              (1.220, .590), (1.216, .446), (1.197, .232), (1.176, 0)]
HOOD_BLACK = [(-.672, 0), (-.671, .100), (-.669, .250), (-.660, .411), (-.640, .470), (-.513, .494), (-.034, .530), (.246, .553), (.370, .585), (.455, .665), (.540, .752), (.626, .752),
              (.594, .690), (.541, .550), (.488, .300), (.469, .100), (.468, 0)]
ROOF = [(1.206, 0), (1.227, .232), (1.246, .446), (1.252, .535), (1.300, .545), (2.664, .530), (2.690, .505), (2.728, .297), (2.730, 0)]
REAR_GLASS = [(2.756, 0), (2.752, .297), (2.712, .520), (2.741, .562), (2.846, .602), (3.064, .673), (3.115, .684), (3.165, .660), (3.225, .580), (3.285, .460),
              (3.311, .300), (3.318, 0)]
BOOT = [(3.338, 0), (3.330, .300), (3.306, .470), (3.262, .590), (3.262, .642), (3.330, .665), (3.500, .669), (3.700, .665), (3.800, .640), (3.800, 0)]
SIDE_GLASS = [(.807, .809, 1.014), (.944, .759, 1.125), (1.083, .733, 1.214), (1.228, .710, 1.291), (1.390, .715, 1.324), (1.620, .690, 1.350), (1.918, .685, 1.354),
              (2.240, .684, 1.328), (2.390, .720, 1.235), (2.525, .772, 1.137), (2.300, .800, 1.083), (2.083, .826, 1.030), (1.600, .829, 1.018), (1.147, .829, 1.008), (.90, .825, 1.004)]
PILLAR = [(2.099, .829, 1.027), (2.049, .702, 1.335)]
HEADER = [(0, .772), (.309, .773), (.603, .778), (.780, .776), (.838, .757), (.857, .712), (.850, .659), (.821, .622), (.780, .613), (.565, .614), (.516, .625), (.476, .635), (0, .627)]
MOUTH = [(0, .403), (.598, .406), (.597, .365), (.580, .314), (.552, .280), (.503, .263), (0, .251)]
LIP = [(0, .429), (.646, .437), (.774, .435), (.799, .416), (.798, .366), (.783, .295), (.750, .254), (.711, .244), (0, .224)]
DUCT = [(.657, .398), (.746, .402), (.768, .386), (.767, .345), (.749, .301), (.724, .282), (.655, .280), (.641, .305), (.643, .372)]
TAIL = [(0, 1.018), (.200, 1.017), (.437, 1.014), (.670, 1.006), (.742, .976), (.780, .920), (.792, .870), (.784, .828), (.745, .802), (.690, .799), (.430, .804), (0, .810)]
PLATE = [(0, .654), (.166, .654), (.190, .643), (.243, .537), (0, .533)]
TIPS = [(.392, .20), (.392, .330), (.402, .384), (.432, .402), (.600, .400), (.628, .384), (.640, .330), (.640, .20)]
LOWER = [(4.030, -.09, .532), (4.025, .250, .530), (3.980, .600, .521), (3.948, .700, .510), (3.916, .742, .487), (3.874, .785, .460), (3.700, .808, .424),
         (3.565, .835, .400), (3.454, .910, .382), (3.300, .960, .372), (3.300, .960, .15), (4.030, -.09, .15)]
DOOR_FRONT = [(.748, .999), (.690, .960), (.640, .912), (.612, .840), (.604, .740), (.605, .618), (.616, .520), (.634, .436), (.655, .350), (.677, .262)]
DOOR_REAR = [(2.083, 1.033), (2.100, .930), (2.107, .839), (2.103, .750), (2.088, .666), (2.046, .494), (2.015, .380), (1.993, .294)]
SIDE_VIEW = (90, 25)
LAMPS = ((.580, .705), (.752, .704))                               # centres of the four round lamps
RINGS = (.190, .745, .846, .943)                                    # tail lamp loop: |Y| range and Z range

body = uncut = None
near_nose, near_tail = (lambda p: p[:, 0] < -.25), (lambda p: p[:, 0] > 3.2)
high = lambda p: p[:, 2] > .85
nose_x = lambda y, z: float(uncut.at(0, 1, y, z)[0])
tail_x = lambda y, z: float(uncut.at(180, 1, y, z)[0])
lip_depth = lambda p: .030*smooth(.226, .300, p[:, 2])*smooth(.445, .418, p[:, 2])
plate_sunk = lambda z: .004+.030*smooth(.535, .650, z)
EDGES = [
    ([(-.42, .918, .800), (.18, .952, .820), (.60, .954, .831), (1.20, .935, .847), (1.60, .926, .862), (2.05, .920, .888), (2.32, .908, .915)], .0055, .075),
    ([(-.950, 0, .806), (-.940, .400, .806), (-.915, .700, .804), (-.885, .815, .795)], .005, .045),
    ([(-.962, 0, .598), (-.950, .480, .598), (-.915, .780, .592), (-.890, .840, .604)], .003, .040),
    ([(4.060, 0, .790), (4.045, .400, .788), (4.000, .620, .784)], .004, .045),
    ([(4.045, 0, .688), (4.030, .400, .688), (3.975, .690, .688), (3.900, .800, .688)], .004, .060)]


def side_glass():
    """Door and quarter glass with the black pillar between them."""
    whole = look(SIDE_GLASS, SIDE_VIEW, .010)
    inner = shrink(whole, .012)
    low, top = seen(PILLAR, SIDE_VIEW)
    gap = np.array((.016, 0))
    return whole, clip(inner, low-gap, top-gap), clip(inner, top+gap, low+gap)


def loop(y0, y1, z0, z1, r=.030):
    """Rounded rectangle (y, z)."""
    return outline([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], r/min(y1-y0, z1-z0), .006)


def shell():
    global body
    body = Shell(uncut.v.copy(), uncut.f.copy())
    body.take('top', 1, soften(flow(WINDSHIELD, (4, 10)), .012), high).inset('Windshield', glass, dark, .004)
    body.take('top', 1, soften(flow(REAR_GLASS, (2, 6)), .012), high).inset('Rear glass', glass, dark, .004)
    body.take('top', 1, soften(flow(ROOF, (3, 6)), .006), high).inset('Roof panel', satin, dark, .0012)
    body.take('top', 1, soften(flow(HOOD_BLACK, (4, 10, 11)), .008), high).inset('Hood panel', satin, dark, .0010)
    body.take('top', 1, soften(flow(BOOT, (4, 7, 8)), .008), high).inset('Boot panel', satin, dark, .0010)
    whole, door, quarter = side_glass()
    for s in SIDES:
        for name, poly in (('Door glass', door), ('Quarter glass', quarter)):
            body.take(SIDE_VIEW, s, soften(poly, .006), high).inset(name, glass, dark, .006)
        body.take(SIDE_VIEW, s, whole, high).inset('Window trim', black, dark, .003)
    body.take(0, 1, soften(full(HEADER), .010), near_nose).recess('Upper grille', black, dark, .085, 1)
    sink(body.take(0, 1, soften(full(MOUTH), .009), near_nose), lip_depth).recess('Lower grille', satin, dark, .120, 1)
    for s in SIDES:
        sink(body.take(0, s, soften(DUCT, .010), near_nose), lip_depth).recess('Side duct', satin, dark, .110, 1)
    poly = soften(full(LIP), .010)
    carve(body.take(0, 1, poly, near_nose), poly, 0, 1, 'Bumper scoop', paint, paint, lip_depth)
    # Tail: glossy panel over the full width with two sunken lamps.
    for s in SIDES:
        ring = loop(RINGS[0]-.022, RINGS[1]+.022, RINGS[2]-.020, RINGS[3]+.018, .050)
        sink(body.take(180, s, ring, near_tail), lambda p: .010).recess('Tail lamp socket', black, black, .022, 1)
    poly = soften(full(TAIL), .012)
    carve(body.take(180, 1, poly, near_tail, .02), poly, 180, 1, 'Tail panel', black, paint, lambda p: .010)
    for s in SIDES:
        hole = body.take(180, s, soften(TIPS, .008), near_tail)
        hole.edge = hole.edge[hole.v[hole.edge][:, :, 2].max(1) > .325]       # open at the bottom
        hole.recess('Tip opening', satin, dark, .16, 1)
        trim_half(s)
    poly = soften(full(PLATE), .008)
    carve(body.take(180, 1, poly, near_tail), poly, 180, 1, 'Plate recess', paint, paint, lambda p: plate_sunk(p[:, 2]))
    for i, (x, z, r) in enumerate(shape.ARCHES):
        wheel_wells(uncut, (x,), z, r, paint, dark, .56 if i == 0 else .50, .21)
    surface('Undertray', [[(x, y, .20) for y in seq(-.82, .82, 6)] for x in (.36, 2.52)], dark)
    surface('Undertray', [[(x, y, z) for y in seq(-.56, .56, 6)] for x, z in ((-.62, .22), (3.30, .24), (3.70, .33))], dark)
    body.emit('Body', paint)


def trim_half(s):
    """Half of the black rear trim. Centre points stay in place, or the two halves would open a gap."""
    ids = np.flatnonzero(np.abs(body.v[:, 1]) < 1e-5)
    kept = body.v[ids].copy()
    patch = body.take((145, 0), s, look(LOWER, (145, 0), .010), lambda p: near_tail(p) & (p[:, 1]*s > 0), -.5)
    moved = np.linalg.norm(body.v[ids]-kept, axis=1) > 1e-9
    gap = np.where(moved, np.abs(kept[:, 2]-LOWER[0][2]), 9)
    moved[gap == gap.min()] = False
    body.v[ids[moved]] = patch.v[ids[moved]] = kept[moved]
    patch.edge = patch.edge[np.abs(patch.v[patch.edge][:, :, 1]).max(1) > .0015]
    patch.inset('Rear lower trim', satin, dark, .004)


def details():
    top = lambda s, x, y, d=.0004: tuple(uncut.at('top', s, x, y, d))
    side = lambda s, pts, d=.0004: [tuple(uncut.at(90, s, x, z, d)) for x, z in spline(pts)]
    for s in SIDES:
        line('Door gap', side(s, DOOR_FRONT), .0019, dark)
        line('Door gap', side(s, DOOR_REAR), .0019, dark)
        line('Bumper gap', side(s, [(-.835, .846), (-.812, .820), (-.785, .765), (-.752, .690), (-.722, .610), (-.700, .570), (-.655, .548), (-.580, .543), (-.480, .541)]), .0016, dark)
        line('Bumper gap', side(s, [(3.806, 1.025), (3.796, .960), (3.788, .900), (3.780, .800), (3.768, .710), (3.750, .670), (3.705, .646), (3.606, .639), (3.480, .634), (3.300, .630)]),
             .0016, dark)
        line('Hood gap', [top(s, *q) for q in spline([(-.840, .764), (-.665, .775), (-.458, .784), (-.059, .785), (.300, .785), (.560, .786)])], .0019, dark)
        line('Boot gap', [top(s, *q) for q in spline([(3.260, .640), (3.330, .668), (3.500, .672), (3.720, .668), (3.840, .664)])], .0017, dark)
        handle(s)
        for name, quad, view, mat in (('Side marker front', [(-.761, .881, .477), (-.577, .907, .484), (-.580, .906, .459), (-.757, .878, .446)], (75, 0), amber),
                                      ('Side marker rear', [(3.500, .857, .590), (3.705, .839, .592), (3.703, .837, .566), (3.500, .856, .563)], (90, 0), ruby)):
            q = soften(seen(quad, view), .003, .003)
            c = q.mean(0)
            surface(name, [[tuple(uncut.at(view, s, *(c+(p-c)*k), d)) for p in q] for k, d in ((1.02, -.002), (1, .0010), (.95, .0024), (.5, .0026), (.01, .0026))], mat, True)
        shield('Fender shield', lambda u, z, d: tuple(uncut.at(90, s, .480-s*u, z, d+.001)), (0, .728), .062, s, black, steel, steel, .001)
    line('Hood gap', [tuple(uncut.at(0, 1, y, .867-.021*(abs(y)/.764)**2.4, .0004)) for y in seq(-.764, .764, 90)], .0019, dark)
    # Round fuel door, only on the left side.
    cap = lambda r, d: [tuple(uncut.at((90, 30), -1, *(seen([(3.062, .835, 1.045)], (90, 30), 1)[0]+r*np.array((1.08*cos(a), .92*sin(a)))), d)) for a in seq(0, 2*pi, 60, endpoint=False)]
    surface('Fuel door', [cap(.066, -.002), cap(.065, .004), cap(.060, .006), cap(.054, .005), cap(.052, .001), cap(.030, .001), cap(.0004, .001)], black, True)
    surface('Fuel door ring', [cap(.040, .001), cap(.039, .004), cap(.034, .004), cap(.033, .001)], smoke, True)
    # Shark fin aerial on the roof.
    fin = [(2.455, 1.410), (2.470, 1.446), (2.520, 1.462), (2.560, 1.500), (2.578, 1.505), (2.586, 1.470), (2.612, 1.440), (2.616, 1.400)]
    slab('Aerial', soften(fin, .006, .003), lambda x, z, t: (x, t*(1-.72*np.clip((z-1.425)/.05, 0, 1)**.7), z), .055, black, .008)
    for a, b in (((.560, -.560), (.600, .020)), ((.525, -.020), (.612, .560))):
        a, b = np.array(a), np.array(b)
        line('Wiper', [top(1, *(a+(b-a)*k), .010) for k in seq(0, 1, 24)], .0050, black)
    shield('Front shield', lambda y, z, d: (nose_x(0, .700)+.008-d, y, z), (0, .700), .098, -1, black, badge_front, steel, .002)
    shield('Rear shield', lambda y, z, d: (tail_x(0, .895)-.009+d+.36*(.895-z), y, z), (0, .895), .092, 1, black, badge_rear, steel, .003)
    slab('Plate', outline([(-.152, .490), (.152, .490), (.152, .640), (-.152, .640)], .06), lambda y, z, t: (plate_x(z)+t, y, z), .006, black, .002)
    nameplate(spec['name'], lambda y, z, d: (plate_x(z)+.004+d, y, z), (0, .565), (.276, .050), letters, .004)


plate_x = lambda z: tail_x(0, .540)+.006-.10*(z-.540)


def handle(s):
    """Flush oval handle over its scooped cup."""
    at = lambda x, z, d=0: np.array(uncut.at(90, s, x, z, d))
    rows = []
    for t in seq(0, 1, 40):
        x = 1.842+.180*t
        z = .938-.004*t
        lift = .003+.024*np.sin(pi*np.clip(t, 0, 1))**.5
        h = .0150*(1-.45*abs(2*t-1)**3)
        ring = [(h*np.sign(cos(a))*abs(cos(a))**.7, .008*sin(a)) for a in seq(0, 2*pi, 24, endpoint=False)]
        rows.append([tuple(at(x, z+u, lift+v)) for u, v in ring])
    rows = [[tuple(np.mean(rows[0], 0))]*24]+rows+[[tuple(np.mean(rows[-1], 0))]*24]
    surface('Door handle', rows, paint, True)
    cup = [(1.932+.074*np.sign(cos(a))*abs(cos(a))**.8, .918+.026*np.sign(sin(a))*abs(sin(a))**.8) for a in seq(0, 2*pi, 50, endpoint=False)]
    c = np.array((1.932, .918))
    surface('Handle cup', [[tuple(at(*(c+(np.array(q)-c)*k), .0006)) for q in cup] for k in (1, .5, .01)], dark, True)


def hood_scoop():
    """Wide intake: a raised lid with a rolled front lip, two vanes and a dark throat."""
    height = pchip([(-.66, .972), (-.60, .980), (-.40, 1.004), (0, 1.030), (.30, 1.040), (.46, 1.046)])
    flat = pchip([(-.66, .395), (-.30, .405), (.10, .425), (.46, .470)])
    wide = pchip([(-.66, .462), (-.30, .482), (.10, .515), (.46, .640)])
    ground = lambda x, y: float(uncut.at('top', 1, x, abs(y))[2])
    front = lambda y: -.615-.030*(abs(y)/.46)**4

    def lid(x, y, d=0):
        a = abs(y)
        base, f = ground(x, y)-.003, smooth(wide(x), flat(x), a)
        crown = height(x)-.018*(a/.46)**2
        return (x, y, base+max(crown-base, 0)*f*smooth(.47, .30, x)+d*f)
    ys = np.r_[seq(-.64, -.36, 60), seq(-.35, .35, 50), seq(.36, .64, 60)]
    start_ = [[lid(front(y)+dx, y, dz) for y in ys] for dx, dz in ((.26, -.016), (.030, -.016), (.004, -.015), (-.002, -.010), (0, -.003), (.006, 0))]
    rest = [[lid(front(y)+.006+(.465-front(y))*t, y) for y in ys] for t in seq(.012, 1, 90)]
    surface('Hood scoop', start_+rest, satin, reverse=True)
    surface('Scoop throat', [[(-.37, y, z) for z in (.90, max(lid(-.37, y)[2]-.008, .901))] for y in seq(-.46, .46, 40)], dark)
    for y in (-.155, .155):
        floor = ground(-.56, y)-.01
        vane = [(-.585, floor), (-.590, height(-.59)-.008), (-.40, height(-.40)-.010), (-.40, floor)]
        slab('Scoop vane', outline(vane, .06, .012), lambda x, z, t: (x, y+t, z), .010, satin, .004)


def lamps():
    for s in SIDES:
        for k, (cy, cz) in enumerate(LAMPS):
            x0 = nose_x(cy, cz)+(.030 if k == 0 else .026)
            tilt = .10 if k == 0 else .24                  # the lamps follow the plan of the nose
            ring = lambda r, d: [(x0+d+tilt*r*cos(a), s*(cy+r*cos(a)), cz+r*sin(a)) for a in seq(0, 2*pi, 72, endpoint=False)]
            surface('Lamp barrel', [ring(.079, .070), ring(.079, .004), ring(.076, 0), ring(.072, .003), ring(.070, .012)], black, True)
            surface('Halo', [ring(.070, .012), ring(.0690, .006), ring(.0640, .004), ring(.0590, .007), ring(.0575, .014)], drl, True)
            if k:
                surface('Lamp bowl', [ring(.0575, .014), ring(.050, .034), ring(.036, .050), ring(.033, .046)], chrome, True)
                surface('Projector lens', [ring(.033, .046), ring(.029, .030), ring(.020, .020), ring(.010, .016), ring(.0004, .015)], projector, True)
                eye = (x0-.03, s*cy, cz)
                beam('Low beam '+NAME[s], eye, (-1, s*.03, -.075), {'low': 130}, 92)
                beam('High beam '+NAME[s], eye, (-1, 0, -.012), {'high': 420}, 26)
            else:                                        # the inner pair feeds air to the engine
                surface('Lamp bowl', [ring(.0575, .014), ring(.048, .030), ring(.041, .036)], smoke, True)
                surface('Intake wall', [ring(.041, .036), ring(.036, .042), ring(.035, .085), ring(.0004, .085)], dark, True)
                for v in seq(-.030, .030, 9):
                    w = np.sqrt(.0355**2-v*v)
                    line('Intake fin', [(x0+.046+tilt*v, s*(cy+v), cz+h) for h in seq(-w, w, 6)], .0011, smoke)
            surface('Lamp cover', [ring(.0705, .002), ring(.055, -.006), ring(.030, -.011), ring(.0004, -.013)], lens, True)
        tail_lamp(s)
    cover = Shell(uncut.v.copy(), uncut.f.copy())
    for s in SIDES:
        cover.take(180, s, loop(RINGS[0]-.018, RINGS[1]+.018, RINGS[2]-.016, RINGS[3]+.014, .046), near_tail).panel('Tail cover', lens, -.012, 1)


def tail_lamp(s):
    """Racetrack loop split in two by a slanted gap, with a clear bar in the middle."""
    at = lambda p, d=0: (tail_x(*p)+d, s*p[0], p[1])
    y0, y1, z0, z1 = RINGS
    mid, gap, w = .470, .009, .0115
    lean = lambda z: .10*(z-(z0+z1)/2)
    for end, other in ((y0, -1), (y1, 1)):
        cut = lambda z: mid+other*gap+lean(z)
        path = soft_path([(cut(z1), z1-w), (end-other*w, z1-w), (end-other*w, z0+w), (cut(z0), z0+w)], 6)
        t = np.gradient(path, axis=0)
        n = np.stack([-t[:, 1], t[:, 0]], 1)/np.linalg.norm(t, axis=1)[:, None]
        rows = [[at(p+m*h, d) for h, d in ((-w, -.032), (-w, -.018), (-w*.8, -.0145), (0, -.0125), (w*.8, -.0145), (w, -.018), (w, -.032))] for p, m in zip(path, n)]
        surface('Tail guide', rows, tail[s])
        a, b = sorted((mid+other*(gap+.004), end-other*.044))
        strip = [[at((y, z), d) for z, d in ((.878, -.030), (.880, -.022), (.8945, -.019), (.909, -.022), (.911, -.030))] for y in seq(a, b, 30)]
        surface('Tail bar', strip, reverse if other < 0 else turn[s])
        for y in seq(a+.004, b-.004, 26):
            line('Tail bar rib', [at((y, z), -.0195) for z in seq(.882, .907, 5)], .0007, smoke)
        rim = [at((y, z), -.021) for y in (a-.002, b+.002) for z in (.875, .914)]
        line('Tail bar frame', [rim[0], rim[1], rim[3], rim[2]], .0012, smoke, True)


def front_end():
    face = lambda y, z: nose_x(min(abs(y), .82), np.clip(z, .626, .77))
    upper = shrink(soften(full(HEADER), .010), .004)
    inner = np.clip(upper, (-.497, 0), (.497, 1))
    bricks('Upper grille mesh', inner, lambda y, z: face(y, z)+.024, grille, .0205, .047)
    surface('Upper grille floor', [[(face(y, .63)+.004+.08*k, y, float(np.interp(abs(y), (0, .476, .516, .565, .82), (.629, .637, .627, .616, .620)))+.001) for k in seq(0, 1, 4)]
                                   for y in seq(-.82, .82, 80)], black)
    low = shrink(soften(full(MOUTH), .009), .003)
    deep = lambda y, z: nose_x(abs(y), np.clip(z, .255, .40))
    bricks('Lower grille mesh', low, lambda y, z: deep(y, z)+.052, grille, .0185, .044)
    for z0, z1 in ((.262, .325), (.333, .396)):
        surface('Cooler', [[(nose_x(y, .33)+.100, y, z) for z in (z0, z1)] for y in seq(-.29, .29, 20)], core)
        for y in seq(-.288, .288, 130):
            line('Cooler fin', [(nose_x(y, .33)+.098, y, z) for z in (z0+.002, z1-.002)], .0008, dark)
    surface('Cooler', [[(nose_x(y, .70)+.066, y, z) for z in (.640, .715)] for y in seq(-.30, .30, 20)], core)
    for s in SIDES:
        net = shrink(soften(DUCT, .010), .003)*(s, 1)
        bricks('Duct mesh', net, lambda y, z: deep(y, z)+.045, grille, .0185, .044)
    splitter()


def splitter():
    """Black blade under the bumper. Its outer thirds drop lower and sweep back to the wheel openings."""
    edge = pchip([(0, -.985), (.30, -.980), (.50, -.966), (.66, -.940), (.76, -.905), (.84, -.840), (.890, -.750), (.918, -.640), (.930, -.500), (.932, -.470)])
    under = lambda a: .196-.030*smooth(.47, .52, a)+.022*smooth(.80, .93, a)
    root = lambda a: float(np.interp(a, (0, .30, .60, .75, .83, .87, .905, .915), (-.838, -.834, -.815, -.775, -.700, -.610, -.500, -.450)))
    rows = []
    for y in np.r_[seq(-.932, -.80, 46), seq(-.79, .79, 150), seq(.80, .932, 46)]:
        a = abs(y)
        x, z = edge(a), under(a)
        back = root(min(a*.985, .915))
        zt = .236+.010*smooth(.75, .9, a)
        curve = [(x+(back-x)*k, y, z+.021+(zt-z-.021)*(.35*k+.65*k**2.2)) for k in seq(.12, 1, 9)]
        rows.append([(-.42, y, z+.004), (x+.035, y, z), (x+.006, y, z+.001), (x, y, z+.006), (x-.001, y, z+.015), (x+.004, y, z+.0195)]+curve+[(back+.05, y, zt+.004)])
    surface('Splitter', rows, satin, reverse=True)
    for end in (rows[0], rows[-1]):
        mesh('Splitter end', end, [tuple(range(len(end)))], satin, False)


def tail_end():
    for s in SIDES:
        at = lambda y, z, d=0: tuple(uncut.at(180, s, y, z, d))
        q = soften([(.398, .525), (.606, .520), (.607, .499), (.420, .497)], .003, .003)
        c = q.mean(0)
        surface('Rear reflector', [[at(*(c+(p-c)*k), d) for p in q] for k, d in ((1.03, -.004), (1, .001), (.95, .003), (.5, .003), (.01, .003))], ruby, True)
        # Squared tips cut at a slant.
        quad = outline([(.414, .322), (.606, .316), (.612, .384), (.420, .390)], .30, .008)
        c = quad.mean(0)
        ring = lambda k, d: [(3.925-.30*(p[0]-.414)-.12*(.39-p[1])+d, s*p[0], p[1]) for p in c+(quad-c)*k]
        surface('Exhaust tip', [ring(.96, -.22), ring(.99, -.03), ring(1, -.004), ring(.995, 0), ring(.965, 0), ring(.93, -.006), ring(.92, -.06)], tip, True, reverse=True)
        surface('Exhaust bore', [ring(.92, -.06), ring(.90, -.18), ring(.01, -.18)], dark, True, reverse=True)
        pipe = [(3.70, s*.48, .345), (3.60, s*.44, .330), (3.45, s*.34, .300), (3.30, s*.26, .290)]
        line('Exhaust pipe', spline(pipe, .02), .034, tip)
    # Lower edge of the bumper, rolled under between the tips.
    for a, b in ((-.385, .385), (.645, .725), (-.725, -.645)):
        rows = []
        for y in seq(a, b, 60 if b-a > .3 else 20):
            x = tail_x(abs(y), .345)-.004
            low = .312+.020*smooth(.65, .80, abs(y))
            rows.append([(x, y, .349), (x-.006, y, .330), (x-.022, y, low+.004), (x-.034, y, low), (x-.20, y, low+.006)])
        surface('Rear lower edge', rows, satin)
    bar('Rear trim rib', [(tail_x(abs(y), .432)-.003, y, .432) for y in seq(-.330, .330, 60)], (.007, .007), satin, (1, 0, 0), .6)


def spoiler():
    """Black lip over the boot whose ends wrap down on to the corners of the bumper."""
    trail_x = pchip([(0, 4.030), (.30, 4.012), (.50, 3.978), (.60, 3.955), (.683, 3.942), (.747, 3.928), (.775, 3.915)])
    trail_z = pchip([(0, 1.126), (.30, 1.121), (.50, 1.106), (.60, 1.090), (.683, 1.063), (.747, 1.018), (.775, .992)])
    lead = pchip([(0, 3.700), (.40, 3.705), (.65, 3.725), (.775, 3.760)])
    rows = []
    for y in np.r_[seq(-.775, -.60, 40), seq(-.59, .59, 90), seq(.60, .775, 40)]:
        a = abs(y)
        x0, x1, z1 = lead(a), trail_x(a), trail_z(a)
        skin = lambda x: float(uncut.at('top', 1, min(x, 3.86), a)[2])
        z0 = skin(x0)
        ts = seq(0, 1, 16)
        ramp = lambda t: z0+(z1-z0)*t**1.7
        upper = [(x0+(x1-x0)*t, y, ramp(t)+.0015+.012*np.sin(pi*t)*(1-.6*smooth(.6, .775, a))) for t in ts]
        foot = 3.868-.10*smooth(.62, .775, a)
        z2 = min(skin(foot)-.004, z1-.020)
        tip_ = [(x1+.002, y, z1-.004), (x1-.001, y, z1-.013), (x1-.008, y, z1-.018)]
        lower = [(x1-.008+(foot-x1+.008)*t, y, z1-.018+(z2-z1+.018)*t**.55) for t in seq(.12, 1, 8)]
        rows.append(upper+tip_+lower)
    surface('Spoiler', rows, satin, reverse=True)
    for end in (rows[0], rows[-1]):
        mesh('Spoiler end', end, [tuple(range(len(end)))], satin, False)
    pod = outline([(-.050, 1.076), (.050, 1.076), (.036, 1.108), (-.036, 1.108)], .2, .006)
    slab('Camera pod', pod, lambda y, z, t: (3.985+.35*(z-1.076)+t, y, z), .012, black, .003)
    eye = lambda r, d: [(3.995+d, r*cos(a), 1.092+r*sin(a)) for a in seq(0, 2*pi, 30, endpoint=False)]
    surface('Camera eye', [eye(.009, -.004), eye(.009, .003), eye(.007, .004), eye(.0004, .003)], glass, True)


def skirts():
    top = pchip([(.34, .262), (.68, .264), (1.30, .283), (2.0, .297), (2.37, .302), (2.53, .306)])
    low = pchip([(.34, .172), (.80, .164), (1.50, .176), (2.0, .186), (2.53, .196)])
    for s in SIDES:
        for a, b, count in ((.345, 2.545, 170), (3.360, 3.700, 50)):
            rows = []
            for x in seq(a, b, count):
                zt = top(x) if x < 3 else .304
                zl = low(x) if x < 3 else .205+.080*smooth(3.42, 3.70, x)
                y = abs(uncut.at(90, s, x, zt+.012)[1])-(0 if x < 3 else .0055+.030*smooth(3.58, 3.70, x))
                rows.append([(x, s*(y-.012), zt+.010), (x, s*(y+.001), zt), (x, s*(y+.002), zt-.006), (x, s*(y-.006), (zt+zl)/2), (x, s*(y-.020), zl+.006), (x, s*(y-.028), zl),
                             (x, s*(y-.16), zl+.004)])
            surface('Skirt', rows, satin, reverse=s < 0)
            for end in (rows[0], rows[-1]):
                mesh('Skirt end', end, [tuple(range(len(end)))], satin, False)


def mirrors():
    for s in SIDES:
        rows = []
        cy, cz = .972, 1.077
        for t in seq(0, 1, 50):                          # sections from the glass (rear) to the front
            k = np.sqrt(max(0, 1-t**2.2))
            x = 1.160-.150*t
            ring = []
            for a in seq(0, 2*pi, 64, endpoint=False):
                c, d = np.sign(cos(a))*abs(cos(a))**.84, np.sign(sin(a))*abs(sin(a))**.84
                h = .062 if d > 0 else .056
                ring.append((x-.026*c*(1-t), s*(cy+.086*c*k), cz+h*d*k*(1-.12*c)))
            rows.append(ring)
        surface('Mirror cap', rows, paint, True, reverse=s < 0)
        flat = lambda f, dx: [(p[0]+dx, s*(cy+(abs(p[1])-cy)*f), cz+(p[2]-cz)*f) for p in rows[0]]
        surface('Mirror rim', [flat(1, 0), flat(.975, .003), flat(.93, .002), flat(.91, -.006)], black, True)
        mesh('Mirror glass', flat(.915, -.005), [tuple(range(64))], steel, False)
        root = np.array(uncut.at(90, s, .985, .945))
        foot = spline([(.975, abs(root[1])-.02, .935), (.990, abs(root[1])+.010, .955), (1.030, .900, .998), (1.070, .940, 1.045)], .008)
        bar('Mirror stalk', np.array(foot)*(1, s, 1), (.032, .015), paint, (1, 0, 0), .8, seq(1.15, .95, len(foot)))
        collar = np.array(foot)[2:6]*(1, s, 1)
        bar('Mirror collar', collar, (.0368, .0178), black, (1, 0, 0), .8)


def wheel(i, s):
    R = spec['estimated_m'][('front' if i == 0 else 'rear')+'_wheel_radius']
    width = .245 if i == 0 else .315
    rim = .2370 if i == 0 else .2245
    track = dims[('front' if i == 0 else 'rear')+'_track']/2
    w = Wheel(shape.AXLES[i], track, s, R, width, rim, dict(rubber=rubber, wheel=wheel_black, disc=rotor, trim=trim, dark=dark))
    w.tyre()
    w.barrel(bead)
    w.brake(.185 if i == 0 else .172, caliper, i == 1, .105)
    f0 = w.w-.012
    k = rim/.2370
    w.spin('Bead ring', [(rim-.003, f0+.006), (rim-.010, f0+.010), (rim-.018, f0+.008), (rim-.021, f0-.002)], bead, 160)
    w.spin('Rim slope', [(rim-.021, f0-.002), (rim-.024, f0-.040), (rim-.030, f0-.052), (rim-.046, f0-.056), (rim-.049, f0-.066), (rim-.050, f0-.17)], wheel_black, 160)
    rot = lambda p, a: np.array((p[0]*cos(a)-p[1]*sin(a), p[0]*sin(a)+p[1]*cos(a)))
    face = pchip([(0, -.018), (.06, -.016), (.12, -.010), (.18, -.006), (.23, -.006)])
    for j in range(5):
        a0 = pi/2+2*pi/5*j
        put = lambda p, d: w.flat(rot(np.array(p), a0), f0+face(np.hypot(*p))+d)
        # Each blade is a long box: two edges joined at the rim around a sloping pocket.
        half = np.array([(.050, -.0290), (.110, -.0305), (.176, -.0360), (.2010, -.0372)])*(k, 1)
        path = outline(np.concatenate([half, half[::-1]*(1, -1)]), 0, .004, False)
        m = np.exp(-.5*((np.arange(len(path))[:, None]-np.arange(len(path))[None])/1.7)**2)
        m[0], m[-1] = 0, 0
        m[0, 0] = m[-1, -1] = 1
        path = m@path/m.sum(1)[:, None]
        t = np.gradient(path, axis=0)
        n = np.stack([t[:, 1], -t[:, 0]], 1)/np.linalg.norm(t, axis=1)[:, None]     # outwards
        rows = [[put(p+q*h, d) for h, d in ((.0095, -.050), (.0086, -.004), (.0070, 0), (-.0066, 0), (-.0084, -.003), (-.0150, -.026), (-.0155, -.050))] for p, q in zip(path, n)]
        surface('Spoke edge', rows, wheel_black, reverse=s < 0)
        floor = lambda r: -.004-.022*smooth(.060*k, .110*k, r)-.012*smooth(.11*k, .20*k, r)
        surface('Spoke pocket', [[put((r, u*.0300), floor(r)) for u in seq(-1, 1, 7)] for r in seq(.050, .194*k, 20)], wheel_black)
        c = rot(np.array((.0575, 0)), a0+pi/5)
        ring = lambda r, d: [w.flat(c+r*np.array((cos(u), sin(u))), f0+d) for u in seq(0, 2*pi, 28, endpoint=False)]
        surface('Bolt seat', [ring(.0165, -.0145), ring(.0150, -.017), ring(.0142, -.034), ring(.001, -.034)], dark, True)
        surface('Bolt', [ring(.0100, -.034), ring(.0100, -.020), ring(.0085, -.015), ring(.0045, -.0125), ring(.0004, -.012)], steel, True)
        web = [rot(np.array(p), a0+pi/5) for p in ((.030, -.030), (.066, -.030), (.080, 0), (.066, .030), (.030, .030))]
        mesh('Spoke web', [w.flat(p, f0-.0165) for p in outline(web, .25, .006)], [tuple(range(len(outline(web, .25, .006))))], wheel_black, False)
    w.spin('Hub', [(.0002, f0-.0190), (.034, f0-.0190), (.040, f0-.0165), (.050, f0-.0155), (.070, f0-.0185), (.078, f0-.030), (.080, f0-.09)], wheel_black)
    w.spin('Cap', [(.0340, f0-.020), (.0335, f0-.0110), (.0300, f0-.0090), (.0002, f0-.0080)], black)
    shield('Cap shield', lambda u, v, d: w.flat((s*u, v), f0-.0078+d*.35), (0, 0), .042, s*1, black, steel, black, .001)


def build():
    global uncut
    uncut = press(Shell(*shape.mesh()), EDGES)
    shell()


group('Body', build)
group('Details', details)
group('Hood scoop', hood_scoop)
group('Lamps', lamps)
group('Front end', front_end)
group('Tail', tail_end)
group('Spoiler', spoiler)
group('Skirts', skirts)
group('Mirrors', mirrors)
for axle in range(2):
    for sign in SIDES:
        group(('Front ' if axle == 0 else 'Rear ')+NAME[sign], wheel, axle, sign)
finish(spec, VEHICLE, 'Dodge-Challenger-SRT-Demon-170-2023.blend')
