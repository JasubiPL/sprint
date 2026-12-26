"""Arger Redeye, based on the 2023 Dodge Charger SRT Hellcat Redeye Widebody Jailbreak. Metres, front axle at X = 0, nose towards -X."""
import sys
from math import cos, pi, sin
from pathlib import Path

import numpy as np

VEHICLE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(VEHICLE.parents[3]/'tools/blender/shared'), str(Path(__file__).parent)]
from kit import (NAME, SIDES, Shell, Wheel, bar, beam, clear_lens, clip, finish, group, lamp, line, material, mesh, outline, seen, seq, shrink,
                 slab, soften, spline, start, surface, switches, wheel_wells)

from badge import shield
from forms import between, bricks, carve, flow, look, press, sink, soft_path
from plate import nameplate
from skin import full
from loft import pchip, smooth
import surface as shape

spec = start(VEHICLE)
Shell.tidy = True
dims = spec['dimensions_m']
paint = material('Plum purple | clear coat', (.092, .017, .265), .26, .55, 1)
satin = material('Satin black', (.0095, .010, .011), .44, 0, .15)
black = material('Piano black', (.006, .007, .009), .16, 0, .6)
glass = material('Privacy glass | opaque', (.003, .005, .008), .05)
rubber = material('Soft compound', (.018, .019, .021), .72)
dark = material('Recess', (.0012, .0013, .0016), .9)
trim = material('Graphite aero', (.011, .0115, .0125), .38, 0, .3)
grain = material('Grained plastic', (.014, .0145, .0155), .62)
grey = material('Skid grey', (.10, .10, .104), .42, .5)
grille = material('Grille satin', (.0095, .010, .011), .34, .1, .2)
steel = material('Machined aluminium', (.62, .63, .65), .24, 1)
core = material('Radiator core', (.030, .031, .032), .5, .6)
tip = material('Exhaust smoked steel', (.13, .13, .135), .20, 1)
wheel_black = material('Wheel satin carbon', (.022, .0225, .024), .38, .5, .1)
rotor = material('Brake steel', (.30, .30, .305), .34, 1)
caliper = material('Caliper red', (.46, .010, .010), .26, 0, .8)
letters = material('Plate letters', (.80, .81, .82), .35, 0, .3)
chrome = material('Lamp chrome', (.80, .81, .82), .14, 1)
smoke = material('Lamp smoked chrome', (.085, .09, .10), .20, .85, .6)
switches()
drl = lamp(material('White LED', (.93, .95, 1), .18, 0, .6), {'drl': 3.2}, (.90, .95, 1))
projector = lamp(material('Projector lens', (.30, .32, .35), .05, .5, 1), {'low': 12, 'high': 50}, (.90, .95, 1))
ruby = lamp(material('Reflector ruby', (.30, .003, .003), .14, 0, 1), {'tail': .05, 'brake': .5}, (1, .012, .004))
amber = material('Reflector amber', (.60, .10, .003), .16, 0, 1)
stop = lamp(material('High brake light', (.10, .002, .002), .16, 0, 1), {'brake': 14}, (1, .012, .004))
tail = {s: lamp(material('Light guide '+NAME[s], (.45, .010, .005), .2, .1, .5), {'tail': .85, 'brake': 12}, (1, .022, .006)) for s in SIDES}
turn = {s: lamp(material('Turn signal '+NAME[s], (.34, .34, .345), .16, .4, .9), {'turn_'+NAME[s]: 5}, (1, .2, .006)) for s in SIDES}
reverse = lamp(material('Reverse lens', (.34, .345, .35), .16, .5, 1), {'reverse': 9}, (1, .97, .92))
badge_front = lamp(material('Badge light front', (.78, .80, .82), .25, 0, .3), {'badge': 3}, (.86, .93, 1))
badge_rear = lamp(material('Badge light rear', (.78, .76, .75), .25, 0, .3), {'badge': 3.2}, (1, .02, .008))
lens = clear_lens()

# Outlines traced on photographs with solved cameras and projected on the body: (X, |Y|, Z), (X, |Y|) from above or (|Y|, Z) from the ends.
WINDSHIELD = [(.458, 0), (.474, .250), (.520, .500), (.580, .690), (.640, .772), (.690, .788), (.742, .780), (.846, .728), (1.058, .664), (1.200, .618),
              (1.268, .588), (1.288, .545), (1.268, .287), (1.250, 0)]
REAR_GLASS = [(2.692, 0), (2.684, .390), (2.648, .520), (2.654, .556), (2.690, .577), (2.970, .584), (3.286, .603), (3.420, .606), (3.468, .585), (3.500, .480), (3.520, .250), (3.525, 0)]
HOOD = [(-.732, 0), (-.734, .161), (-.718, .400), (-.690, .470), (-.622, .556), (-.576, .660), (-.502, .730), (-.333, .741), (-.073, .757), (.197, .785),
        (.406, .789), (.600, .787), (.626, .776), (.562, .690), (.502, .500), (.456, .250), (.440, 0)]
VENT = [(-.140, .450), (.022, .491), (.120, .616), (-.060, .578)]
SCOOP = [(-.345, 0), (-.345, .160), (-.352, .215), (-.372, .245), (-.460, .236), (-.514, .208), (-.533, .150), (-.538, 0)]
SIDE_GLASS = [(2.848, .794, 1.062), (2.866, .740, 1.153), (2.865, .714, 1.199), (2.839, .702, 1.224), (2.744, .697, 1.259), (2.573, .681, 1.317), (2.400, .667, 1.350),
              (2.191, .646, 1.370), (1.949, .635, 1.373), (1.697, .635, 1.365), (1.432, .628, 1.353), (1.345, .643, 1.329), (1.174, .681, 1.257), (1.007, .726, 1.155),
              (.921, .743, 1.104), (.826, .765, 1.045), (.735, .818, .979), (1.008, .835, .976), (1.456, .824, .989), (1.879, .812, 1.008), (2.488, .798, 1.039)]
PILLARS = ([(1.785, .803, 1.023), (1.893, .647, 1.352)], [(1.965, .796, 1.034), (2.007, .656, 1.342)], [(2.565, .784, 1.062), (2.588, .705, 1.265)],
           [(2.580, .784, 1.062), (2.603, .705, 1.265)], [(2.768, .787, 1.069), (2.789, .725, 1.198)])
HEADER = [(0, .735), (.161, .737), (.397, .738), (.517, .738), (.601, .748), (.698, .761), (.800, .768), (.842, .760), (.873, .729), (.881, .693), (.869, .660),
          (.832, .639), (.759, .623), (.637, .605), (.516, .583), (.442, .577), (.421, .604), (.391, .622), (.345, .629), (0, .630)]
LAMP = [(.538, .736), (.601, .745), (.698, .758), (.800, .765), (.840, .757), (.870, .727), (.878, .693), (.866, .662), (.830, .642), (.759, .626), (.637, .608), (.520, .587),
        (.508, .588), (.524, .668)]
SLOT = [(0, .611), (.279, .610), (.322, .602), (.350, .574), (0, .573)]
MOUTH = [(0, .430), (.373, .429), (.444, .412), (.486, .358), (.502, .297), (.486, .243), (.462, .229), (0, .224)]
FOG = [(-.850, .512, .449), (-.760, .670, .461), (-.684, .760, .467), (-.632, .794, .453), (-.572, .812, .410), (-.560, .817, .318), (-.592, .815, .253), (-.650, .790, .230),
       (-.754, .689, .234), (-.766, .639, .264), (-.771, .598, .330), (-.796, .563, .408)]
BAND = [(0, 1.015), (.177, 1.012), (.389, 1.000), (.573, .984), (.694, .961), (.778, .930), (.812, .895), (.828, .850), (.830, .818), (.815, .813), (.699, .812), (.546, .811),
        (.503, .814), (.466, .831), (.408, .872), (.364, .886), (.250, .894), (0, .896)]
RECESS = [(0, .676), (.190, .676), (.232, .665), (.262, .633), (.284, .584), (.307, .492), (.302, .483), (0, .482)]
POCKET = [(4.112, .373, .642), (4.073, .588, .636), (3.910, .817, .637), (3.768, .861, .620), (3.752, .860, .579), (3.783, .850, .470), (3.862, .824, .408), (3.950, .780, .402),
          (4.018, .704, .415), (4.058, .655, .470), (4.106, .514, .498), (4.120, .373, .505)]
CORNER = [(3.812, .846, .600), (3.784, .853, .590), (3.782, .852, .560), (3.796, .847, .520), (3.827, .839, .472), (3.872, .826, .432), (3.925, .811, .436), (3.936, .808, .479),
          (3.906, .819, .536), (3.860, .832, .578)]
VALANCE = [(0, .456), (.301, .454), (.560, .447), (.632, .438), (.670, .412), (.696, .350), (.716, .200), (0, .200)]
SKID = [(0, .440), (.283, .439), (.256, .372), (.222, .356), (0, .355)]
TIP = (.520, .304)
DOOR_FRONT = [(.742, .978), (.716, .974), (.691, .950), (.670, .880), (.656, .769), (.654, .646), (.660, .530), (.672, .428), (.688, .335), (.708, .251)]
DOOR_MIDDLE = [(1.877, 1.012), (1.860, .970), (1.844, .926), (1.830, .840), (1.825, .758), (1.824, .620), (1.830, .484), (1.838, .370), (1.847, .267)]
DOOR_REAR = [(2.852, 1.058), (2.872, 1.030), (2.876, 1.000), (2.866, .920), (2.854, .850)]
SIDE_VIEW, LAMP_VIEW, FOG_VIEW, REAR_VIEW = (90, 25), (35, 0), (35, 0), (140, 0)

body = uncut = None
near_nose, near_tail = (lambda p: p[:, 0] < -.25), (lambda p: p[:, 0] > 3.2)
high = lambda p: p[:, 2] > .80
nose_x = lambda y, z: float(uncut.at(0, 1, y, z)[0])
tail_x = lambda y, z: float(uncut.at(180, 1, y, z)[0])
plate_sunk = lambda z: .020+.018*smooth(.50, .66, z)
pocket_depth = lambda p: .042*smooth(.40, .70, np.abs(p[:, 1]))*smooth(.408, .500, p[:, 2])
EDGES = [
    ([(-.360, .866, .795), (-.200, .886, .845), (0, .895, .885), (.300, .900, .905), (.600, .900, .905), (.900, .893, .905)], .0025, .060),
    ([(-.955, 0, .505), (-.880, .400, .505), (-.780, .620, .505), (-.640, .800, .500)], .004, .050),
    ([(4.140, 0, .700), (4.120, .300, .700), (4.030, .640, .694), (3.900, .820, .680)], .007, .045),
    ([(.440, .960, .222), (1.000, .925, .226), (1.700, .915, .232), (2.300, .925, .234), (2.600, .960, .236)], .009, .032),
    ([(3.540, .920, .312), (3.660, .880, .316), (3.800, .830, .330), (3.900, .790, .345)], .013, .032),
    ([(3.640, .782, 1.026), (3.757, .772, 1.008), (3.850, .762, .985)], .003, .045)]


def side_glass():
    """Three panes with black pillars between them."""
    whole = look(SIDE_GLASS, SIDE_VIEW, .012)
    inner = shrink(whole, .016)
    cut = [seen(p, SIDE_VIEW) for p in PILLARS]
    front = clip(inner, *cut[0])
    rear = clip(clip(inner, cut[1][1], cut[1][0]), *cut[2])
    quarter = clip(clip(inner, cut[3][1], cut[3][0]), *cut[4])
    return whole, front, rear, quarter


def shell():
    global body
    body = Shell(uncut.v.copy(), uncut.f.copy())
    body.take('top', 1, soften(flow(WINDSHIELD, (4, 11)), .012), high).inset('Windshield', glass, dark, .004)
    body.take('top', 1, soften(flow(REAR_GLASS, (8,)), .012), high).inset('Rear glass', glass, dark, .004)
    for s in SIDES:
        body.take('top', s, soften(VENT, .010), high).recess('Hood vent', satin, dark, .024, .5)
    body.take('top', 1, soften(flow(SCOOP), .010), high).recess('Hood scoop', satin, dark, .075, .2)
    body.take('top', 1, soften(flow(HOOD, (6, 11, 12)), .008), high).inset('Hood', satin, dark, .0010)
    whole, *panes = side_glass()
    for s in SIDES:
        for name, poly in zip(('Front glass', 'Rear door glass', 'Quarter glass'), panes):
            body.take(SIDE_VIEW, s, soften(poly, .010), high).inset(name, glass, dark, .005)
        body.take(SIDE_VIEW, s, whole, high).inset('Window trim', black, dark, .003)
    body.take(0, 1, soften(full(HEADER), .008), near_nose).recess('Upper grille', black, dark, .075, .8)
    body.take(0, 1, soften(full(SLOT), .006), near_nose).recess('Grille slot', satin, dark, .060, 1)
    body.take(0, 1, soften(full(MOUTH), .010), near_nose).recess('Lower grille', satin, dark, .110, 1)
    for s in SIDES:
        body.take(FOG_VIEW, s, look(FOG, FOG_VIEW, .012), near_nose, 0).recess('Fog pocket', satin, dark, .070, .8)
        sink(body.take(REAR_VIEW, s, look(CORNER, REAR_VIEW, .008), near_tail, 0), pocket_depth).recess('Corner vent', satin, dark, .035, .8)
        poly = look(POCKET, REAR_VIEW, .012)
        carve(body.take(REAR_VIEW, s, poly, near_tail, 0), poly, REAR_VIEW, s, 'Corner pocket', paint, paint, pocket_depth)
    body.take(180, 1, soften(full(BAND), .010), near_tail, .02).inset('Tail band', black, dark, .006)
    poly = soften(full(RECESS), .010)
    carve(body.take(180, 1, poly, near_tail), poly, 180, 1, 'Plate recess', paint, paint, lambda p: plate_sunk(p[:, 2]))
    for s in SIDES:
        arc = [(TIP[0]+.064*cos(a), TIP[1]+.064*sin(a)) for a in seq(0, pi, 30)]
        hole = body.take(180, s, np.array([(TIP[0]+.064, .20)]+arc+[(TIP[0]-.064, .20)]), near_tail)
        hole.edge = hole.edge[hole.v[hole.edge][:, :, 2].max(1) > .296]       # open at the bottom
        hole.recess('Tip opening', satin, dark, .16, 1)
    body.take(180, 1, soften(full(SKID), .010), near_tail).recess('Skid panel', satin, grain, .010, 1)
    valance = body.take(180, 1, soften(full(VALANCE), .012), near_tail, -.2)
    valance.inset('Rear valance', satin, dark, .004)
    for x, z, r in shape.ARCHES:
        wheel_wells(uncut, (x,), z, r, paint, dark, .54, .16 if x < 1 else .27)
    surface('Undertray', [[(x, y, .17) for y in seq(-.82, .82, 6)] for x in (.42, 2.62)], dark)
    surface('Undertray', [[(x, y, z) for y in seq(-.54, .54, 6)] for x, z in ((-.62, .20), (.50, .19), (2.50, .19), (3.40, .24), (3.86, .300))], dark)
    body.emit('Body', paint)


def details():
    top = lambda s, x, y, d=.0004: tuple(uncut.at('top', s, x, y, d))
    side = lambda s, pts, d=.0004: [tuple(uncut.at(90, s, x, z, d)) for x, z in spline(pts)]
    for s in SIDES:
        for path in (DOOR_FRONT, DOOR_MIDDLE, DOOR_REAR):
            line('Door gap', side(s, path), .0019, dark)
        line('Door sill gap', side(s, [(.708, .251), (1.191, .254), (1.847, .267), (2.300, .273), (2.527, .277)]), .0017, dark)
        line('Bumper gap', side(s, [(-.464, .850), (-.395, .808), (-.319, .768), (-.260, .733), (-.205, .700)]), .0016, dark)
        line('Bumper gap', side(s, [(3.812, .848), (3.700, .821), (3.587, .797), (3.420, .760), (3.255, .727)]), .0016, dark)
        line('Hood gap', [top(s, *q, .0006) for q in spline(HOOD[6:12])], .0018, dark)
        line('Boot gap', [top(s, *q) for q in spline([(3.470, .622), (3.560, .610), (3.700, .590), (3.800, .581), (3.880, .578)])], .0017, dark)
        # The boot lid: down through the lamps, round the corner and along the bumper.
        line('Boot gap', [tuple(uncut.at(180, s, y, z, .0006)) for y, z in spline([(.579, 1.030), (.577, .985), (.561, .909), (.548, .809), (.533, .772), (.508, .740), (.470, .724),
                                                                                   (.400, .720), (.184, .7205), (0, .721)])], .0022, dark)
        for x, z in ((1.692, .832), (2.689, .907)):
            handle(s, x, z)
        for name, quad, mat in (('Side marker front', [(-.310, .983, .586), (-.336, .970, .588), (-.375, .960, .520), (-.404, .956, .449), (-.398, .967, .432), (-.378, .967, .432),
                                                       (-.350, .975, .500)], amber),
                                ('Side marker rear', [(3.352, .965, .655), (3.378, .957, .655), (3.422, .950, .590), (3.462, .944, .510), (3.458, .942, .494), (3.438, .946, .491),
                                                      (3.400, .955, .570)], ruby)):
            q = soften(seen(quad, 90), .004, .003)
            c = q.mean(0)
            near = lambda p: q[np.linalg.norm(q-p, axis=1).argmin()]
            spine = [near(p) for p in seen(quad, 90)]
            surface(name, [[tuple(uncut.at(90, s, *(c+(p-c)*k), d)) for p in q] for k, d in ((1.01, -.003), (1, .0015), (.95, .0030), (.7, .0034), (.35, .0034), (.02, .0034))], mat, True)
        shield('Fender shield', lambda u, z, d: tuple(uncut.at(90, s, .554-s*u, z, d+.001)), (0, .688), .078, s, black, steel, steel, .001)
    line('Hood gap', [top(1, x, y, .0006) for x, y in np.concatenate([spline(HOOD[:7])[::-1]*(1, -1), spline(HOOD[:7])[1:]])], .0018, dark)
    fin = [(2.520, 1.420), (2.534, 1.452), (2.556, 1.482), (2.572, 1.490), (2.584, 1.484), (2.600, 1.462), (2.668, 1.440), (2.690, 1.400)]
    slab('Aerial', soften(fin, .006, .003), lambda x, z, t: (x, t*(1-.75*np.clip((z-1.430)/.04, 0, 1)**.7)*(.30+.70*smooth(2.520, 2.625, x)), z), .060, black, .008)
    for a, b in (((.545, -.560), (.590, .030)), ((.512, -.030), (.602, .560))):
        a, b = np.array(a), np.array(b)
        line('Wiper', [top(1, *(a+(b-a)*k), .010) for k in seq(0, 1, 24)], .0050, black)
    fuel = outline([(3.080, .925), (3.262, .925), (3.262, 1.030), (3.080, 1.030)], .28, .006)
    line('Fuel door', [tuple(uncut.at(90, -1, *q, .0004)) for q in fuel], .0014, dark, True)
    for y in (.317, .644):
        for s in SIDES:
            c = np.array((y, .594))
            ring = lambda r, d: [tuple(uncut.at(180, s, *(c+r*np.array((cos(a), sin(a)))), d-(pocket_depth(np.array([(4, y, .594)]))[0] if y > .4 else 0))) for a in seq(0, 2*pi, 24, endpoint=False)]
            surface('Parking sensor', [ring(.0105, .0002), ring(.0100, .0012), ring(.0088, .0014), ring(.0002, .0014)], paint, True)
            line('Parking sensor ring', ring(.0108, .0004), .0007, dark, True)
    shield('Front shield', lambda y, z, d: (nose_x(0, .685)+.012-d, y, z), (0, .684), .088, -1, black, badge_front, steel, .002)
    shield('Rear shield', lambda y, z, d: (tail_x(abs(y), z)+d+.001, y, z), (0, .815), .100, 1, black, badge_rear, steel, .003)
    slab('Plate', outline([(-.152, .503), (.152, .503), (.152, .653), (-.152, .653)], .06), lambda y, z, t: (plate_x(z)+t, y, z), .006, black, .002)
    nameplate(spec['name'], lambda y, z, d: (plate_x(z)+.004+d, y, z), (0, .578), (.262, .040), letters, .004)


plate_x = lambda z: tail_x(0, .578)-plate_sunk(z)+.010


def handle(s, x0, z0):
    """Pull handle over a dark cup."""
    at = lambda x, z, d=0: np.array(uncut.at(90, s, x, z, d))
    rows = []
    for t in seq(0, 1, 40):
        x = x0-.086+.172*t
        z = z0+.012
        lift = .003+.026*np.sin(pi*np.clip(t, 0, 1))**.45
        h = .0205*(1-.30*abs(2*t-1)**5)
        ring = [(h*np.sign(cos(a))*abs(cos(a))**.6, .009*sin(a)) for a in seq(0, 2*pi, 24, endpoint=False)]
        rows.append([tuple(at(x, z+u, lift+v)) for u, v in ring])
    rows = [[tuple(np.mean(rows[0], 0))]*24]+rows+[[tuple(np.mean(rows[-1], 0))]*24]
    surface('Door handle', rows, paint, True)
    c = np.array((x0, z0-.008))
    cup = [c+(.078*np.sign(cos(a))*abs(cos(a))**.7, .034*np.sign(sin(a))*abs(sin(a))**.8) for a in seq(0, 2*pi, 50, endpoint=False)]
    surface('Handle cup', [[tuple(at(*(c+(q-c)*k), .0006)) for q in cup] for k in (1, .5, .01)], dark, True)


def hood_parts():
    """Mesh inside the intake and slats in the two vents."""
    lid = soften(flow(SCOOP), .010)
    ground = lambda x, y: float(uncut.at('top', 1, x, abs(y))[2])
    for x in seq(-.505, -.375, 6):
        w = .225 if x > -.47 else .195
        line('Scoop bar', [(x+.030, y, ground(x, y)-.026) for y in seq(-w, w, 40)], .0026, satin)
    for y in seq(-.21, .21, 13):
        line('Scoop bar', [(x+.030, y, ground(x, y)-.027) for x in seq(-.515, -.365, 12)], .0018, satin)
    surface('Scoop lip', [[(x+dx, y, ground(x, y)+dz) for x, y in lid] for dx, dz in ((0, 0), (0, .0025), (0, .0015))], satin, True)
    q = np.array(VENT)
    for s in SIDES:
        for k in seq(.12, .88, 6):
            a, b = q[0]+(q[3]-q[0])*k, q[1]+(q[2]-q[1])*k
            bar('Vent slat', [tuple(np.array(uncut.at('top', s, *(a+(b-a)*t)))-(0, 0, .006)) for t in seq(.02, .98, 14)], (.0075, .0012), satin, (-.5, 0, 1), .5)


def lamps():
    for s in SIDES:
        at = lambda p, d=0: tuple(uncut.at(LAMP_VIEW, s, *p, d, .5))
        flat = lambda pts: seen(pts, LAMP_VIEW)
        path = soft_path(flat([(-.700, .560, .7245), (-.590, .682, .7410), (-.486, .783, .7535), (-.446, .824, .7480), (-.420, .853, .7220), (-.412, .861, .6960), (-.428, .848, .6740),
                               (-.480, .802, .6560), (-.605, .677, .6360), (-.722, .541, .6130)]), 5)
        t = np.gradient(path, axis=0)
        n = np.stack([-t[:, 1], t[:, 0]], 1)/np.linalg.norm(t, axis=1)[:, None]
        w = .0078
        surface('Daytime guide', [[at(p+m*h, d) for h, d in ((-w, -.030), (-w, -.015), (-w*.7, -.0115), (0, -.0100), (w*.7, -.0115), (w, -.015), (w, -.030))] for p, m in zip(path, n)], drl)
        floor = look([(X, y, z) for X, y, z in ((-.712, .535, .733), (-.594, .690, .752), (-.470, .800, .762), (-.420, .858, .725), (-.408, .868, .693), (-.425, .855, .665), (-.520, .765, .632),
                                                (-.640, .637, .612), (-.735, .520, .592))], LAMP_VIEW, .008)
        c0 = floor.mean(0)
        surface('Lamp bed', [[at(c0+(p-c0)*k, -.028) for p in floor] for k in (1, .8, .6, .4, .2, .01)], smoke, True)
        c = flat([(-.528, .752, .690)])[0]
        ring = lambda r, d: [at(c+r*np.array((cos(v), sin(v))), d) for v in seq(0, 2*pi, 48, endpoint=False)]
        surface('Projector bezel', [ring(.040, -.029), ring(.037, -.018), ring(.0330, -.016), ring(.0305, -.022)], black, True)
        surface('Projector lens', [ring(.0305, -.022), ring(.026, -.013), ring(.018, -.0075), ring(.009, -.005), ring(.0003, -.0045)], projector, True)
        # Long U-shaped bezel next to the projector, with the ribbed turn signal at its inner end.
        loop = flat([(-.716, .546, .704), (-.640, .628, .709), (-.590, .682, .703), (-.572, .702, .688), (-.588, .686, .672), (-.650, .620, .657), (-.722, .541, .643)])
        line('Lamp bezel', [at(p, -.0205) for p in spline(loop, .005)], .0024, chrome)
        inner = spline(loop, .005)
        mid = inner.mean(0)
        line('Lamp bezel', [at(mid+(p-mid)*(.92, .72), -.0225) for p in inner], .0014, smoke)
        a, b = flat([(-.718, .545, .700), (-.724, .539, .647)])
        for k in range(6):
            line('Turn signal', [at(a+(b-a)*v+(.004+.0042*k, 0), -.0195) for v in seq(.02, .98, 12)], .0018, turn[s])
        # Raised fin block outside the projector.
        block = look([(-.505, .775, .722), (-.440, .832, .712), (-.428, .846, .692), (-.446, .832, .680), (-.500, .780, .686)], LAMP_VIEW, .006)
        m0 = block.mean(0)
        surface('Lamp block', [[at(m0+(p-m0)*k, d) for p in block] for k, d in ((1.05, -.028), (1, -.018), (.92, -.0165), (.5, -.0165), (.01, -.0165))], smoke, True)
        eye = np.array(at(c, .02))
        beam('Low beam '+NAME[s], (eye[0]-.03, eye[1], eye[2]), (-1, s*.03, -.075), {'low': 130}, 92)
        beam('High beam '+NAME[s], (eye[0]-.03, eye[1], eye[2]+.005), (-1, 0, -.012), {'high': 420}, 26)
        tail_lamp(s)
    cover = Shell(uncut.v.copy(), uncut.f.copy())
    for s in SIDES:
        cover.take(0, s, soften(LAMP, .006), near_nose, 0).panel('Lamp cover', lens, -.002)
        poly = shrink(soften(BAND+[(0, .955)], .010), .001)
    cover.take(180, 1, soften(full(BAND), .010), near_tail, .02).panel('Tail cover', lens, -.0005)


def tail_lamp(s):
    """Racetrack loop over the full width. The boot gap cuts it on each side."""
    at = lambda p, d=0: tuple(uncut.at(180, s, *p, d, .4))
    loop = [(0, .9845), (.176, .981), (.389, .971), (.536, .961), (.653, .946), (.735, .926), (.782, .902), (.800, .872), (.796, .8425), (.699, .8420), (.547, .8405), (.503, .843),
            (.474, .855), (.429, .889), (.384, .911), (.334, .920), (.248, .923), (0, .924)]
    path = np.concatenate([soft_path(loop[:9], 5), soft_path(loop[8:], 5)[1:]])
    cut = lambda p: abs(p[0]-(.548+.030*(p[1]-.81)/.175)) < .0055
    run, w = [], .0100
    t = np.gradient(path, axis=0)
    n = np.stack([-t[:, 1], t[:, 0]], 1)/np.linalg.norm(t, axis=1)[:, None]
    for p, m in [*zip(path, n), (None, None)]:
        if p is not None and not cut(p):
            run.append([at(p+m*h, d) for h, d in ((-w, -.012), (-w, -.0035), (-w*.75, -.0022), (0, -.0016), (w*.75, -.0022), (w, -.0035), (w, -.012))])
        elif run:
            surface('Tail guide', run, tail[s])
            run = []
    for low, up, mats in (([(.455, .899), (.700, .898), (.760, .899)], [(.418, .938), (.544, .932), (.752, .913)], (reverse, turn[s])),
                          ([(.503, .871), (.640, .871), (.757, .872)], [(.476, .890), (.620, .891), (.757, .891)], (ruby, ruby))):
        rows = [[at(p+(q-p)*k, -.0030) for k in seq(0, 1, 5)] for p, q in between(spline(low, .006), spline(up, .006), 60)]
        split = [i for i, (p, q) in enumerate(between(spline(low, .006), spline(up, .006), 60)) if cut((p+q)/2)]
        a, b = split[0], split[-1]+1
        surface('Tail panel', rows[:a], mats[0])
        surface('Tail panel', rows[b:], mats[1])
        if mats[0] is reverse:
            for p, q in between(spline(low, .006), spline(up, .006), 44):
                if not cut((p+q)/2):
                    line('Tail optic', [at(p+(q-p)*k, -.0026) for k in seq(.04, .96, 5)], .0006, smoke)


def front_end():
    face = lambda y, z: nose_x(min(abs(y), .80), np.clip(z, .59, .73))
    poly = shrink(soften(full(HEADER), .008), .003)
    inner = np.clip(poly, (-.528, 0), (.528, 1))
    bricks('Upper grille mesh', inner, lambda y, z: face(y, z)+.014, grille, .0195, .050, .0044, .018, True)
    surface('Cooler', [[(nose_x(y, .68)+.068, y, z) for z in (.640, .720)] for y in seq(-.34, .34, 20)], core)
    low = shrink(soften(full(MOUTH), .010), .003)
    deep = lambda y, z: nose_x(min(abs(y), .50), np.clip(z, .24, .425))
    bricks('Lower grille mesh', low, lambda y, z: deep(y, z)+.030, grille, .0230, .058, .0046, .018, True)
    for z0, z1 in ((.250, .325), (.333, .410)):
        surface('Cooler', [[(nose_x(y, .33)+.095, y, z) for z in (z0, z1)] for y in seq(-.33, .33, 20)], core)
        for y in seq(-.328, .328, 140):
            line('Cooler fin', [(nose_x(y, .33)+.093, y, z) for z in (z0+.002, z1-.002)], .0008, dark)
    for z in (.583, .592, .601):
        line('Slot bar', [(nose_x(abs(y), z)+.020, y, z) for y in seq(-.33, .33, 60)], .0018, grille)
    for s in SIDES:
        at = lambda u, z, d: tuple(uncut.at(FOG_VIEW, s, u, z, d, .8))
        poly = shrink(look(FOG, FOG_VIEW, .012), .004)
        u0, u1 = poly[:, 0].min(), poly[:, 0].max()
        bound = lambda u, up: np.interp(u, *np.array(sorted((p[0], p[1]) for p in poly if (p[1] > .345) == up)).T)
        # The upper half is a flat shelf, the lower one a grille.
        us = seq(u0+.012, u1-.006, 40)
        surface('Fog shelf', [[at(u, z, d) for z, d in ((bound(u, True)-.012, -.060), (min(bound(u, True)-.018, .430), -.034), (.404, -.030), (.398, -.037), (.392, -.028), (.372, -.026), (.362, -.032), (.360, -.060))] for u in us], satin, reverse=s < 0)
        for k in range(5):
            z = .345-.0225*k
            zig = [(u, z+.0085*np.clip(np.abs((u/.052+.5*(k % 2)) % 1-.5)*4-1, -.55, .55)/.55) for u in seq(u0, u1, 90)]
            keep = [q for q in zig if bound(q[0], False)+.003 < q[1] and q[0] > u0+.004]
            if len(keep) > 3:
                bar('Fog mesh', [at(*q, -.030) for q in keep], (.0021, .007), grille, (0, 0, 1), .5)
    lip()


def lip():
    """Black chin under the bumper."""
    edge = lambda a: nose_x(min(a, .78), .215)+.038
    rows = []
    for y in seq(-.80, .80, 140):
        x = edge(abs(y))
        k = smooth(.80, .62, abs(y))
        rows.append([(x-.012, y, .212), (x, y, .200), (x+.012, y, .180-.012*k), (x+.030, y, .172-.012*k), (x+.16, y, .190)])
    surface('Chin', rows, satin, reverse=True)


def tail_end():
    for s in SIDES:
        at = lambda y, z, d=0: tuple(uncut.at(180, s, y, max(z, .292), d))
        # Raised collar over each tip.
        rows = []
        for a in seq(-.12, pi+.12, 60):
            p = lambda r: (TIP[0]+r*cos(a), TIP[1]+r*sin(a))
            fade = smooth(-.12, .45, a)*smooth(pi+.12, pi-.45, a)
            rows.append([at(*p(.128), -.002), at(*p(.110), .006*fade), at(*p(.088), .026*fade), at(*p(.074), .034*fade), at(*p(.064), .030*fade), at(*p(.0625), -.030)])
        surface('Exhaust collar', rows, satin, reverse=s < 0)
        x0 = 4.052
        ring = lambda r, d: [(x0+d-.10*(TIP[1]-.002+r*sin(a)-TIP[1]), s*(TIP[0]+r*cos(a)), TIP[1]-.002+r*sin(a)) for a in seq(0, 2*pi, 64, endpoint=False)]
        surface('Exhaust tip', [ring(.0500, -.24), ring(.0505, -.02), ring(.0502, -.003), ring(.0490, 0), ring(.0470, 0), ring(.0455, -.004), ring(.0445, -.06)], tip, True, reverse=s > 0)
        surface('Exhaust bore', [ring(.0445, -.06), ring(.042, -.20), ring(.0005, -.20)], dark, True, reverse=s > 0)
        line('Exhaust pipe', spline([(3.83, s*.50, .290), (3.70, s*.42, .270), (3.55, s*.33, .255), (3.40, s*.27, .250)], .02), .034, tip)
        vent = shrink(look(CORNER, REAR_VIEW, .008), .003)
        deep = lambda u, z, d: np.array(uncut.at(REAR_VIEW, s, u, z, d, .8))
        lo, hi = vent[:, 1].min(), vent[:, 1].max()
        for k, z in enumerate(np.arange(lo+.010, hi, .0165)):
            hit = [(vent[i-1]+(vent[i]-vent[i-1])*(z-vent[i-1][1])/(vent[i][1]-vent[i-1][1]))[0] for i in range(len(vent)) if (vent[i-1][1] <= z) != (vent[i][1] <= z)]
            if len(hit) > 1 and max(hit)-min(hit) > .012:
                us = seq(min(hit), max(hit), 40)
                pts = []
                for u in us:
                    zz = z+.0060*np.clip(np.abs((u/.044+.5*(k % 2)) % 1-.5)*4-1, -.55, .55)/.55
                    q = deep(u, zz, 0)
                    pts.append(tuple(deep(u, zz, -.012-float(pocket_depth(np.array([np.abs(q)]))[0]))))
                bar('Corner mesh', pts, (.0019, .006), grille, (0, 0, 1), .5)
    strip = soft_path([(-.292, .440), (-.264, .364), (-.232, .345), (.232, .345), (.264, .364), (.292, .440)], 4)
    bar('Skid edge', [(tail_x(abs(y), z)+.001, y, z) for y, z in strip], (.0075, .004), grey, (1, 0, 0), .5)
    for a, b in ((-.452, .452),):
        rows = []
        for y in seq(a, b, 60):
            x = tail_x(abs(y), .295)-.004
            rows.append([(x, y, .298), (x-.004, y, .288), (x-.018, y, .278), (x-.032, y, .275), (x-.20, y, .285)])
        surface('Rear lower edge', rows, satin)


def spoiler():
    """Satin lip over the boot and the rear corners."""
    trail_x = pchip([(0, 4.092), (.30, 4.074), (.47, 4.042), (.60, 3.998), (.71, 3.926), (.77, 3.862), (.806, 3.785)])
    trail_z = pchip([(0, 1.118), (.256, 1.113), (.47, 1.101), (.60, 1.081), (.71, 1.056), (.77, 1.036), (.806, 1.016)])
    lead = pchip([(0, 3.790), (.40, 3.792), (.60, 3.782), (.74, 3.755), (.806, 3.735)])
    rows = []
    for y in np.r_[seq(-.806, -.60, 40), seq(-.59, .59, 90), seq(.60, .806, 40)]:
        a = abs(y)
        x0, x1, z1 = lead(a), trail_x(a), trail_z(a)
        skin = lambda x: float(uncut.at('top', 1, min(x, 3.92-.30*a**4), min(a, .785))[2])
        z0 = skin(x0)
        ramp = lambda t: z0+(z1-z0)*t**1.35
        upper = [(x0+(x1-x0)*t, y, ramp(t)+.0015+.008*np.sin(pi*t)*(1-.6*smooth(.6, .806, a))) for t in seq(0, 1, 16)]
        thick = .034-.018*smooth(.55, .80, a)
        foot = x1-.075-.03*smooth(.7, .806, a)
        z2 = min(skin(min(foot, 3.98))-.002, z1-thick)
        edge = [(x1+.002, y, z1-.004), (x1+.001, y, z1-thick*.6), (x1-.006, y, z1-thick)]
        lower = [(x1-.006+(foot-x1+.006)*t, y, z1-thick+(z2-z1+thick)*t) for t in seq(.2, 1, 5)]
        rows.append(upper+edge+lower)
    surface('Spoiler', rows, satin, reverse=True)
    for end in (rows[0], rows[-1]):
        mesh('Spoiler end', end, [tuple(range(len(end)))], satin, False)
    for s in SIDES:                                      # joints of the three pieces
        i = np.abs(np.array([q[0][1] for q in rows])-s*.588).argmin()
        line('Spoiler joint', [(x, y, z+.0004) for x, y, z in rows[i][1:18]], .0010, dark)
    pod = outline([(-.028, 1.042), (.028, 1.042), (.022, 1.020), (-.022, 1.020)], .3, .004)
    slab('Camera pod', pod, lambda y, z, t: (tail_x(0, 1.031)+.10*(z-1.031)+t, y, z), .010, paint, .003)
    eye = lambda r, d: [(tail_x(0, 1.031)+.006+d, r*cos(a), 1.031+r*sin(a)) for a in seq(0, 2*pi, 30, endpoint=False)]
    surface('Camera eye', [eye(.008, -.004), eye(.008, .002), eye(.006, .003), eye(.0004, .002)], glass, True)


def mirrors():
    for s in SIDES:
        rows = []
        cy, cz = .962, 1.056
        for t in seq(0, 1, 50):                          # sections from the glass (rear) to the front
            k = np.sqrt(max(0, 1-t**2.6))
            x = 1.040-.155*t
            ring = []
            for a in seq(0, 2*pi, 72, endpoint=False):
                c, d = np.sign(cos(a))*abs(cos(a))**.62, np.sign(sin(a))*abs(sin(a))**.62
                h = .063*(1-.10*c)
                ring.append((x+.010*c*(1-t), s*(cy+.100*c*k+.012*t), cz+h*d*k**1.2))
            rows.append(ring)
        surface('Mirror cap', rows, black, True, reverse=s < 0)
        flat = lambda f, dx: [(p[0]+dx, s*(cy+(abs(p[1])-cy)*f), cz+(p[2]-cz)*f) for p in rows[0]]
        surface('Mirror rim', [flat(1, 0), flat(.975, .003), flat(.93, .002), flat(.91, -.006)], black, True)
        mesh('Mirror glass', flat(.915, -.005), [tuple(range(72))], steel, False)
        line('Mirror seam', [rows[i][j] for i, j in [(i, 63) for i in range(0, 44)]], .0012, dark)
        foot = [(.905, .800, 1.003), (.925, .845, 1.008), (.950, .890, 1.018), (.965, .925, 1.030)]
        bar('Mirror stalk', np.array(spline(foot, .008))*(1, s, 1), (.034, .014), black, (1, 0, 0), .7)


def wheel(i, s):
    R = spec['estimated_m'][('front' if i == 0 else 'rear')+'_wheel_radius']
    rim = .2620
    w = Wheel(shape.AXLES[i], dims[('front' if i == 0 else 'rear')+'_track']/2, s, R, .305, rim, dict(rubber=rubber, wheel=wheel_black, disc=rotor, trim=trim, dark=dark))
    w.tyre()
    w.barrel(wheel_black)
    w.brake(.198 if i == 0 else .178, caliper, i == 1, .110)
    f0 = w.w-.010
    w.spin('Rim face', [(rim-.002, f0+.004), (rim-.008, f0+.007), (rim-.017, f0+.005), (rim-.024, f0-.006), (rim-.028, f0-.026), (rim-.032, f0-.060), (rim-.036, f0-.17)], wheel_black, 160)
    rot = lambda p, a: np.array((p[0]*cos(a)-p[1]*sin(a), p[0]*sin(a)+p[1]*cos(a)))
    face = pchip([(0, -.030), (.05, -.029), (.09, -.022), (.15, -.012), (.21, -.004), (.245, -.002)])
    for j in range(5):
        a0 = pi/2+2*pi/5*j+.10
        put = lambda p, d: w.flat(rot(np.array(p), a0), f0+face(np.hypot(*p))+d)
        for side_ in (1, -1):
            rows = []
            for t in seq(0, 1, 26):
                r = .048+(.250-.048)*t
                mid = side_*(.0245+.0290*t**.9)
                h = .0098+.0026*(1-smooth(0, .25, t))+.0025*t+.0100*smooth(.82, 1, t)
                out = side_*(.004*smooth(.78, 1, t))
                profile = ((-h-.0075, -.052), (-h-.0050, -.020), (-h, -.0030), (-h+.0022, 0), (h-.0022, 0), (h, -.0030), (h+.0050, -.020), (h+.0075, -.052))
                rows.append([put((r, mid+out+u), d) for u, d in profile])
            surface('Spoke', rows, wheel_black, reverse=s < 0)
        # Webs: inside each pair next to the hub, and the broad foot at the rim.
        for r0, r1, y0, y1, d in ((.040, .098, .026, .031, -.012), (.234, .250, .053, .054, -.004)):
            surface('Spoke web', [[put((r, u*(y0+(y1-y0)*k)), d-.030*smooth(.75, 1, k)*(r0 < .1)) for u in seq(-1, 1, 7)] for k, r in zip(seq(0, 1, 10), seq(r0, r1, 10))], wheel_black, reverse=s < 0)
        c = rot(np.array((.0587, 0)), a0)
        ring = lambda r, d: [w.flat(c+r*np.array((cos(u), sin(u))), f0+d) for u in seq(0, 2*pi, 28, endpoint=False)]
        surface('Bolt seat', [ring(.0165, -.0280), ring(.0150, -.030), ring(.0142, -.046), ring(.001, -.046)], dark, True)
        surface('Bolt', [ring(.0105, -.046), ring(.0105, -.028), ring(.0092, -.022), ring(.0050, -.0195), ring(.0004, -.019)], steel, True)
    w.spin('Hub', [(.0002, f0-.0310), (.036, f0-.0310), (.042, f0-.0290), (.056, f0-.0290), (.072, f0-.0310), (.080, f0-.042), (.082, f0-.10)], wheel_black)
    w.spin('Cap', [(.0320, f0-.033), (.0315, f0-.0225), (.0285, f0-.0205), (.0002, f0-.0195)], black)
    shield('Cap shield', lambda u, v, d: w.flat((s*u, v), f0-.0193+d*.35), (0, 0), .040, s*1, black, steel, black, .001)


def build():
    global uncut
    uncut = press(Shell(*shape.mesh()), EDGES)
    shell()


group('Body', build)
group('Details', details)
group('Hood parts', hood_parts)
group('Lamps', lamps)
group('Front end', front_end)
group('Tail', tail_end)
group('Spoiler', spoiler)
group('Mirrors', mirrors)
for axle in range(2):
    for sign in SIDES:
        group(('Front ' if axle == 0 else 'Rear ')+NAME[sign], wheel, axle, sign)
finish(spec, VEHICLE, 'Dodge-Charger-SRT-Hellcat-Redeye-2023.blend')
