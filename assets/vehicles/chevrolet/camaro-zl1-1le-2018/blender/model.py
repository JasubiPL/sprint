"""Maro ZL1 1LE, based on the 2018 Chevrolet Camaro ZL1 1LE. Metres, front axle at X = 0, nose towards -X."""
import sys
from math import cos, pi, sin
from pathlib import Path

import numpy as np

VEHICLE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(VEHICLE.parents[3]/'tools/blender/shared'), str(Path(__file__).parent)]
from kit import (NAME, SIDES, Shell, Wheel, axes, bar, beam, clear_lens, clip, finish, group, lamp, line, material, mesh, outline, seen, seq,
                 shrink, slab, soften, spline, start, surface, switches, twin, weave, wheel_wells)
from mathutils import Vector

from badge import shield
from forms import between, look, press, soft_path
from plate import nameplate
from skin import crossings, full, honeycomb
from loft import pchip, smooth
import surface as shape

spec = start(VEHICLE)
Shell.tidy = True
dims = spec['dimensions_m']
paint = material('Summit white | clear coat', (.80, .81, .82), .26, 0, 1)
satin = material('Satin black hood', (.0105, .011, .012), .42, 0, .12)
black = material('Piano black', (.006, .007, .009), .16, 0, .6)
glass = material('Privacy glass | opaque', (.003, .005, .008), .05)
rubber = material('Soft compound', (.018, .019, .021), .7)
dark = material('Recess', (.0012, .0013, .0016), .9)
trim = material('Graphite aero', (.011, .0115, .0125), .38, 0, .3)
grain = material('Grained plastic', (.014, .0145, .0155), .62)
carbon = weave(material('Carbon lacquer', (.016, .017, .019), .30, .1, .9), .0032, .008, .023)
grille = material('Grille satin', (.0095, .010, .011), .34, .1, .2)
steel = material('Machined aluminium', (.62, .63, .65), .24, 1)
core = material('Radiator core', (.20, .205, .21), .45, .8)
tip = material('Exhaust steel', (.60, .60, .61), .12, 1)
wheel_black = material('Wheel black', (.010, .0105, .012), .24, .3, .5)
rotor = material('Brake steel', (.24, .24, .245), .36, 1)
caliper = material('Caliper red', (.36, .006, .005), .26, 0, .7)
letters = material('Plate letters', (.80, .81, .82), .35, 0, .3)
chrome = material('Lamp chrome', (.80, .81, .82), .14, 1)
smoke = material('Lamp smoked chrome', (.085, .09, .10), .20, .85, .6)
switches()
drl = lamp(material('White LED', (.93, .95, 1), .18, 0, .6), {'drl': 3.2}, (.86, .93, 1))
projector = lamp(material('Projector lens', (.05, .06, .075), .04, .2, 1), {'low': 12, 'high': 50}, (.84, .92, 1))
ruby = lamp(material('Reflector ruby', (.30, .003, .003), .14, 0, 1), {'tail': .05, 'brake': .5}, (1, .012, .004))
amber = material('Reflector amber', (.55, .13, .003), .16, 0, 1)
stop = lamp(material('High brake light', (.10, .002, .002), .16, 0, 1), {'brake': 14}, (1, .012, .004))
tail = {s: lamp(material('Light guide '+NAME[s], (.42, .010, .006), .2, .1, .5), {'tail': 3.6, 'brake': 14}, (1, .018, .008)) for s in SIDES}
turn = {s: lamp(material('Turn signal '+NAME[s], (.34, .34, .345), .16, .4, .9), {'turn_'+NAME[s]: 5}, (1, .2, .006)) for s in SIDES}
reverse = lamp(material('Reverse lens', (.34, .345, .35), .16, .5, 1), {'reverse': 9}, (1, .97, .92))
badge_front = lamp(material('Badge light front', (.78, .80, .82), .25, 0, .3), {'badge': 3}, (.86, .93, 1))
badge_rear = lamp(material('Badge light rear', (.78, .76, .75), .25, 0, .3), {'badge': 3.2}, (1, .02, .008))
lens = clear_lens()

# Outlines traced on photographs with solved cameras and projected on the body: (X, |Y|, Z), or (X, |Y|) from above.
WINDSHIELD = [(.438, 0), (.448, .175), (.470, .383), (.500, .545), (.590, .668), (.70, .703), (.832, .688), (.965, .650), (1.15, .607), (1.27, .580),
              (1.303, .560), (1.292, .50), (1.262, .42), (1.234, .24), (1.220, 0)]
REAR_GLASS = [(2.630, 0), (2.628, .25), (2.614, .46), (2.622, .510), (2.70, .527), (2.94, .537), (3.085, .526), (3.200, .505), (3.244, .475),
              (3.292, .364), (3.312, .150), (3.316, 0)]
SIDE_GLASS = [(.88, .765, .926), (1.068, .696, 1.050), (1.317, .655, 1.150), (1.501, .632, 1.201), (1.715, .622, 1.223), (1.923, .619, 1.225),
              (2.110, .619, 1.212), (2.288, .620, 1.190), (2.424, .626, 1.160), (2.500, .648, 1.116), (2.537, .663, 1.078), (2.469, .681, 1.052),
              (2.282, .711, .999), (2.108, .758, .953), (1.557, .767, .940)]
PILLAR = [(2.108, .758, .953), (2.099, .632, 1.198)]
HOOD = [(-.745, 0), (-.725, .191), (-.660, .339), (-.590, .460), (-.470, .572), (-.300, .660), (-.060, .738), (.200, .757), (.470, .765), (.515, .735),
        (.515, 0)]
INSERT = [(-.330, 0), (-.318, .150), (-.280, .285), (-.225, .340), (-.10, .372), (.190, .415), (.450, .448), (.450, 0)]
SLOT = [(0, .634), (.125, .637), (.320, .647), (.452, .654), (.462, .601), (.414, .600), (.220, .589), (0, .578)]
LAMP = [(-.758, .451, .654), (-.671, .583, .670), (-.591, .669, .677), (-.500, .751, .684), (-.469, .777, .687), (-.468, .784, .683), (-.493, .790, .663),
        (-.553, .788, .624), (-.587, .779, .601), (-.633, .739, .593), (-.692, .677, .587), (-.744, .610, .582), (-.772, .558, .586), (-.806, .461, .600)]
MOUTH = [(0, .500), (.320, .504), (.404, .506), (.439, .506), (.463, .498), (.487, .457), (.496, .436), (.493, .412), (.439, .238), (.423, .225), (.322, .224),
         (0, .223)]
CHIN = [(-.968, -.09, .224), (-.919, .322, .224), (-.883, .423, .225), (-.864, .458, .166), (-.783, .611, .178), (-.614, .812, .190), (-.467, .884, .206),
        (-.330, .930, .235), (-.300, .930, .05), (-.968, -.09, .05)]
FOG = [(-.823, .545, .257), (-.807, .564, .317), (-.796, .582, .366), (-.787, .598, .391), (-.768, .628, .403), (-.700, .715, .424), (-.648, .776, .438),
       (-.620, .805, .443), (-.605, .818, .437), (-.598, .824, .417), (-.585, .832, .326), (-.533, .864, .346), (-.520, .885, .262), (-.600, .820, .247),
       (-.699, .723, .238), (-.776, .624, .227), (-.815, .559, .243)]
TAIL = [(3.748, .312, .872), (3.736, .359, .884), (3.707, .447, .893), (3.658, .563, .902), (3.606, .657, .906), (3.552, .735, .905), (3.517, .759, .900),
        (3.494, .779, .887), (3.495, .787, .871), (3.506, .792, .833), (3.508, .791, .790), (3.553, .734, .788), (3.610, .648, .789), (3.683, .504, .789),
        (3.742, .332, .789), (3.744, .322, .816)]
LOWER = [(3.784, -.09, .430), (3.776, .263, .433), (3.722, .560, .432), (3.656, .708, .429), (3.632, .738, .406), (3.600, .768, .358), (3.575, .792, .344),
         (3.530, .830, .350), (3.348, .897, .345), (3.180, .932, .345), (3.180, .932, .10), (3.784, -.09, .10)]
TIPS = [(.384, .20), (.390, .295), (.406, .336), (.446, .350), (.574, .350), (.614, .334), (.632, .295), (.640, .20)]
PLATE = [(0, .660), (.222, .658), (.320, .659), (.340, .653), (.354, .634), (.370, .570), (.395, .480), (.402, .456), (0, .456)]
DOOR_FRONT = [(.700, .930), (.775, .914), (.796, .893), (.789, .809), (.767, .718), (.766, .627), (.783, .526), (.822, .420), (.829, .360), (.820, .300), (.818, .235)]
DOOR_REAR = [(2.108, .940), (2.165, .877), (2.204, .789), (2.207, .697), (2.204, .629), (2.186, .509), (2.150, .390), (2.110, .330), (2.000, .285)]
LAMP_VIEW, TAIL_VIEW, SIDE_VIEW = (35, 6), (140, 4), (90, 30)

front_x = lambda y: -.968+.47*np.asarray(y)**2+.15*np.abs(y)**6
rear_x = lambda y: 3.858-.13*np.asarray(y)**2-.48*np.abs(y)**6
body = uncut = None


# Pressed edges of the bodywork: (path, height, reach). Paths are snapped to the skin.
FRONT_EDGES = [
    ([(-.963, 0, .536), (-.930, .200, .536), (-.872, .405, .539), (-.826, .506, .551), (-.765, .610, .566), (-.690, .716, .577), (-.612, .800, .574)], .010, .085),
    ([(-.462, .790, .688), (-.505, .808, .650), (-.560, .822, .600), (-.605, .815, .565), (-.585, .838, .510), (-.575, .850, .460), (-.570, .856, .400),
      (-.575, .852, .335), (-.560, .862, .250)], .010, .110),
    ([(-.900, .260, .536), (-.868, .419, .535), (-.857, .474, .514), (-.843, .512, .463), (-.836, .521, .421), (-.847, .492, .290), (-.860, .465, .205),
      (-.858, .462, .165)], .007, .040),
    ([(-.900, 0, .651), (-.868, .200, .655), (-.812, .330, .662), (-.752, .452, .668), (-.668, .586, .683), (-.590, .674, .690), (-.500, .752, .697), (-.455, .790, .699)],
     .008, .055),
    ([(-.780, .205, .715), (-.600, .275, .748), (-.400, .335, .775), (-.200, .385, .806), (.050, .425, .850)], .007, .120),
    ([(-.930, 0, .640), (-.800, 0, .705), (-.600, 0, .742), (-.400, 0, .770)], .004, .080)]
REAR_EDGES = [
    ([(3.836, 0, .704), (3.827, .221, .705), (3.800, .440, .708), (3.757, .568, .724), (3.697, .686, .735), (3.608, .784, .747)], .006, .045),
    ([(3.592, .791, .468), (3.532, .841, .474), (3.425, .888, .470), (3.300, .918, .466)], .005, .060),
    ([(3.770, 0, .957), (3.752, .250, .957), (3.700, .450, .953), (3.625, .610, .945), (3.545, .700, .930)], .007, .055)]
# Flat face of the rear bumper, raised over the shelf, the corner and the tuck above the black trim.
REAR_FACE = [(3.836, -.08, .701), (3.820, .300, .699), (3.812, .358, .668), (3.753, .602, .677), (3.676, .735, .690), (3.628, .783, .700), (3.612, .787, .620),
             (3.600, .790, .540), (3.592, .791, .468), (3.652, .728, .462), (3.735, .570, .470), (3.775, .395, .474), (3.784, -.08, .462)]


def plateau(skin, loop, view, height, reach):
    """Raise a flat face inside a loop. Its border becomes a sharp edge and the skin falls away outside it."""
    total = np.zeros(len(skin.v))
    for s in SIDES:
        p = outline(np.array(loop, float), 0, .006)*(1, s, 1)
        p = np.array([np.array(skin.tree.find_nearest(Vector(q))[0]) for q in p])
        near = np.flatnonzero(((skin.v > p.min(0)-reach) & (skin.v < p.max(0)+reach)).all(1) & (skin.v[:, 1]*s > -1e-6))
        ray, a, b = axes(view, s)
        inside = crossings(np.stack([skin.v[near]@a, skin.v[near]@b], 1), np.stack([p@a, p@b], 1)) & (skin.n[near]@ray < 0)
        gap = np.array([np.linalg.norm(p-q, axis=1).min() for q in skin.v[near]])
        u = np.where(inside, 1, np.clip(1-gap/reach, 0, 1))
        total[near] = np.maximum(total[near], height*np.where(u > .4, u-.2, u*u/.8)/.8)
    return Shell(skin.v+skin.n*total[:, None], skin.f)


def flow(half, corners=()):
    """Smooth centred outline seen from above; the listed points stay as corners."""
    cuts = [0, *corners, len(half)-1]
    runs = [spline(half[a:b+1], .006) if b-a > 1 else np.array(half[a:b+1], float) for a, b in zip(cuts, cuts[1:])]
    return twin(np.concatenate(runs))


def take_half(view, s, poly, where, facing, edges):
    """Take one half of a region that crosses the centre line.

    Only the centre points next to the outline (at the heights in edges) may move to it; the rest would open a gap."""
    ids = np.flatnonzero(np.abs(body.v[:, 1]) < 1e-5)
    kept = body.v[ids].copy()
    patch = body.take(view, s, poly, lambda p: where(p) & (p[:, 1]*s > 0), facing)
    moved = np.linalg.norm(body.v[ids]-kept, axis=1) > 1e-9
    for z in edges:
        gap = np.where(moved, np.abs(kept[:, 2]-z), 9)
        moved[gap == gap.min()] = False
    body.v[ids[moved]] = patch.v[ids[moved]] = kept[moved]
    return patch


def half_inset(patch, name, face, wall, depth):
    """Inset for a region taken in two halves: no step along the centre line."""
    patch.edge = patch.edge[np.abs(patch.v[patch.edge][:, :, 1]).max(1) > .0015]
    patch.inset(name, face, wall, depth)


def drop(patch, name, face, wall, depth, along=.5):
    """Push a region inwards by depth(points) and close the step around it."""
    patch.base = patch.v.copy()
    n = patch.n*(1-along)-patch.ray*along
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    ids = np.unique(patch.f)
    patch.v[ids] -= n[ids]*np.broadcast_to(depth(patch.v[ids]), (len(ids),))[:, None]
    patch.step(name+' edge', wall)
    return patch.panel(name, face)


def side_glass():
    """Door and quarter glass with the black pillar between them."""
    whole = look(SIDE_GLASS, SIDE_VIEW, .012)
    inner = shrink(whole, .013)
    low, high = seen(PILLAR, SIDE_VIEW)
    gap = np.array((.017, 0))
    return whole, clip(inner, low-gap, high-gap), clip(inner, high+gap, low+gap)


def shell():
    global body
    body = Shell(uncut.v.copy(), uncut.f.copy())
    ahead, behind = (lambda p: p[:, 0] < -.25), (lambda p: p[:, 0] > 2.95)
    high = lambda p: p[:, 2] > .70
    body.take('top', 1, soften(twin(WINDSHIELD), .012), high).inset('Windshield', glass, dark, .004)
    body.take('top', 1, soften(flow(REAR_GLASS, (3, 8)), .012), high).inset('Rear glass', glass, dark, .003)
    whole, door, quarter = side_glass()
    for s in SIDES:
        for name, poly in (('Door glass', door), ('Quarter glass', quarter)):
            body.take(SIDE_VIEW, s, soften(poly, .006), high).inset(name, glass, dark, .006)
        body.take(SIDE_VIEW, s, whole, high).inset('Window trim', black, dark, .003)
    # Heat extractor: the carbon panel starts below the hood and rises to meet it.
    drop(body.take('top', 1, soften(twin(INSERT), .020), high), 'Hood extractor', carbon, dark,
         lambda p: .004+.030*smooth(.30, -.30, p[:, 0]), .9)
    body.take('top', 1, soften(flow(HOOD, (8, 9)), .010), high).inset('Hood', satin, dark, .0015)
    body.take(0, 1, soften(full(SLOT), .004), ahead).recess('Upper grille', black, dark, .050, 1)
    body.take(0, 1, soften(full(MOUTH), .008), ahead).recess('Lower grille', black, dark, .150, 1)
    for s in SIDES:
        body.take(LAMP_VIEW, s, look(LAMP, LAMP_VIEW, .0035), ahead, 0).recess('Lamp socket', black, dark, .055, .5)
        body.take((35, 0), s, look(FOG, (35, 0), .006), ahead, 0).recess('Fog opening', black, dark, .085, .7)
        chin = take_half((35, 0), s, outline(seen(CHIN, (35, 0)), 0), ahead, -.3, [max(q[2] for q in CHIN[:3])])
        half_inset(chin, 'Chin', satin, dark, .003)
        body.take(TAIL_VIEW, s, look(TAIL, TAIL_VIEW, .006), behind, -.1).recess('Tail lamp socket', black, dark, .040, .5)
        hole = body.take(180, s, soften(TIPS, .008), behind)
        hole.edge = hole.edge[hole.v[hole.edge][:, :, 2].max(1) > .305]       # open at the bottom
        hole.recess('Tip opening', satin, dark, .16, 1)
        half_inset(take_half((145, 0), s, look(LOWER, (145, 0), .011), behind, -.4, [LOWER[0][2]]), 'Rear lower trim', satin, dark, .004)
    drop(body.take(180, 1, soften(full(PLATE), .008), behind), 'Plate recess', paint, paint, lambda p: sunk(p[:, 2]), 1)
    body.take(180, 1, soften(full([(0, .947), (.150, .944), (.158, .938), (.158, .929), (.150, .923), (0, .925)]), .003), behind).recess('Stop light', black, dark, .012, .8)
    for x, (_, z, r) in zip(shape.AXLES, shape.ARCHES):
        wheel_wells(uncut, (x,), z, r, paint, dark, .56, .12)
    surface('Undertray', [[(x, y, .15) for y in seq(-.82, .82, 6)] for x in (.40, 2.42)], dark)
    surface('Undertray', [[(x, y, .16) for y in seq(-.58, .58, 6)] for x in (-.60, 3.45)], dark)
    body.emit('Body', paint)


def details():
    top = lambda s, x, y, d=.0004: tuple(uncut.at('top', s, x, y, d))
    side = lambda s, pts, d=.0004: [tuple(uncut.at(90, s, x, z, d)) for x, z in spline(pts)]
    for s in SIDES:
        line('Door gap', side(s, DOOR_FRONT), .0019, dark)
        line('Door gap', side(s, DOOR_REAR), .0019, dark)
        line('Bumper gap', side(s, [(-.210, .817), (-.303, .762), (-.394, .648), (-.450, .552), (-.460, .518), (-.448, .508), (-.428, .5045)]), .0016, dark)
        line('Bumper gap', side(s, [(3.505, .784), (3.471, .753), (3.393, .684), (3.305, .634), (3.228, .615), (3.120, .607)]), .0016, dark)
        cap = [(2.550+.082*cos(a), .840+.074*sin(a)) for a in seq(0, 2*pi, 70, endpoint=False)]
        line('Fuel door', [tuple(uncut.at(90, s, *q, .0004)) for q in cap] if s > 0 else side(s, [(2.55, .84), (2.551, .84)]), .0013, dark, s > 0)
        rear_deck = spline([(3.223, .505), (3.240, .545), (3.290, .590), (3.390, .618), (3.500, .636), (3.590, .648)])
        line('Deck gap', [top(s, *q) for q in rear_deck], .0017, dark)
        line('Deck gap', [tuple(uncut.at(180, s, y, z, .0004)) for y, z in spline([(0, .795), (.16, .793), (.33, .789)])], .0017, dark)
        handle(s)
        # Side markers in both bumpers.
        for name, quad, view, mat in (('Side marker front', [(-.432, .905, .500), (-.386, .925, .505), (-.378, .930, .420), (-.420, .915, .395)], (70, 0), amber),
                                      ('Side marker rear', [(3.144, .934, .585), (3.180, .931, .581), (3.232, .927, .520), (3.250, .926, .452), (3.213, .930, .458),
                                                            (3.190, .932, .525)], (90, 0), ruby)):
            q = shrink(soften(seen(quad, view), .004, .003), .0)
            c = q.mean(0)
            surface(name, [[tuple(uncut.at(view, s, *(c+(p-c)*k), d)) for p in q] for k, d in ((1.02, -.002), (1, .0008), (.93, .0016), (.5, .0018), (.01, .0018))], mat, True)
        for y, z in ((.287, .540), (.637, .546)):
            ring = [tuple(uncut.at(180, s, y+.0115*cos(a), z+.0115*sin(a), .0005-(sunk(z) if y < .4 else 0), 1)) for a in seq(0, 2*pi, 30, endpoint=False)]
            line('Parking sensor', ring, .0009, dark, True)
    # Shark fin aerial on the roof.
    fin = [(2.400, 1.225), (2.412, 1.262), (2.470, 1.284), (2.545, 1.312), (2.588, 1.320), (2.600, 1.312), (2.603, 1.200), (2.500, 1.200)]
    slab('Aerial', soften(fin, .006, .003), lambda x, z, t: (x, t*(1-.72*np.clip((z-1.225)/.075, 0, 1)**.7), z), .062, paint, .008)
    for a, b in (((.500, -.520), (.545, .060)), ((.470, .030), (.560, .600))):
        a, b = np.array(a), np.array(b)
        line('Wiper', [top(1, *(a+(b-a)*k), .010) for k in seq(0, 1, 24)], .0050, black)
    # Hood nozzle and seams of the extractor.
    line('Extractor frame', [tuple(uncut.at('top', 1, *p, -.0005)) for p in soften(twin(INSERT), .020)], .0035, satin, True)
    shield('Front shield', lambda y, z, d: (nose_x(0, .600)-.006-d+.35*(z-.607), y, z), (0, .603), .084, -1, black, badge_front, steel, .002)
    shield('Rear shield', lambda y, z, d: tuple(uncut.at(180, 1, y, z, d+.002, .8)), (0, .846), .072, 1, black, badge_rear, steel, .003)
    nameplate(spec['name'], lambda y, z, d: (plate_x(z)+d, y, z), (0, .562), (.268, .050), letters, .004)
    slab('Plate', outline([(-.152, .490), (.152, .490), (.152, .635), (-.152, .635)], .06), lambda y, z, t: (plate_x(z)+t, y, z), .006, black, .002)


sunk = lambda z: .005+.034*smooth(.462, .660, z)
plate_x = lambda z: float(uncut.at(180, 1, 0, z)[0])-sunk(z)+.004


nose_x = lambda y, z: float(uncut.at(0, 1, y, z)[0])


def handle(s):
    """Pull handle over its scooped cup."""
    at = lambda x, z, d=0: np.array(uncut.at(90, s, x, z, d))
    rows = []
    for t in seq(0, 1, 40):
        x = 1.842+.240*t
        z = .818+.006*t
        lift = .004+.030*np.sin(pi*np.clip(t, 0, 1))**.45
        h = .0145*(1-.35*abs(2*t-1)**4)
        ring = [(h*np.sign(cos(a))*abs(cos(a))**.7, .009*sin(a)) for a in seq(0, 2*pi, 24, endpoint=False)]
        rows.append([tuple(at(x, z+u, lift+v)) for u, v in ring])
    rows = [[tuple(np.mean(rows[0], 0))]*24]+rows+[[tuple(np.mean(rows[-1], 0))]*24]
    surface('Door handle', rows, paint, True)
    cup = [(1.962+.088*np.sign(cos(a))*abs(cos(a))**.8, .819+.026*np.sign(sin(a))*abs(sin(a))**.8) for a in seq(0, 2*pi, 50, endpoint=False)]
    line('Handle cup', [tuple(at(*q, .0003)) for q in cup], .0011, dark, True)


def lamps():
    for s in SIDES:
        at = lambda p, d=0: tuple(uncut.at(LAMP_VIEW, s, *p, d, .6))
        flat = lambda pts: seen(pts, LAMP_VIEW)
        def strip(name, a, b, d, mat, bulge=.004, count=50):
            rows = []
            for p, q in between(spline(flat(a), .004), spline(flat(b), .004), count):
                rows.append([at(p, d-.014)]+[at(p+(q-p)*k, d+bulge*4*k*(1-k)) for k in seq(0, 1, 7)]+[at(q, d-.014)])
            surface(name, rows, mat)
        strip('Turn lamp', [(-.754, .462, .650), (-.673, .588, .661)], [(-.780, .474, .620), (-.700, .602, .629)], -.016, turn[s], .003)
        for k in seq(.06, .94, 15):                    # ribs of the turn lamp
            a, b = flat([(-.754, .462, .650), (-.780, .474, .620)])+(flat([(-.673, .588, .661), (-.700, .602, .629)])-flat([(-.754, .462, .650), (-.780, .474, .620)]))*k
            line('Turn rib', [at(a+(b-a)*v, -.0125) for v in seq(.05, .95, 6)], .0011, chrome)
        strip('Lamp wedge', [(-.784, .466, .616), (-.757, .533, .610), (-.741, .587, .597), (-.719, .640, .588)],
              [(-.805, .466, .602), (-.772, .558, .588), (-.744, .610, .584), (-.721, .642, .586)], -.010, smoke, .002)
        strip('Daytime guide', [(-.752, .540, .611), (-.699, .608, .624), (-.669, .676, .607), (-.624, .733, .606), (-.581, .772, .612), (-.549, .783, .629),
                                (-.505, .784, .659), (-.476, .780, .680)],
              [(-.744, .580, .600), (-.717, .643, .589), (-.692, .677, .589), (-.633, .739, .595), (-.589, .777, .603), (-.555, .786, .625), (-.496, .788, .662),
               (-.471, .783, .682)], -.007, drl, .005, 80)
        c = flat([(-.595, .719, .648)])[0]
        ring = lambda r, d: [at(c+r*np.array((cos(v), sin(v)*.98)), d) for v in seq(0, 2*pi, 48, endpoint=False)]
        surface('Projector bezel', [ring(.040, -.040), ring(.034, -.022), ring(.0305, -.019), ring(.0275, -.024)], smoke, True)
        surface('Projector lens', [ring(.0275, -.024), ring(.024, -.015), ring(.017, -.009), ring(.008, -.0065), ring(.0003, -.006)], projector, True)
        for f, x in ((1, .062), (-1, .058)):            # louvred walls next to the projector
            for k in range(6):
                u = c+(f*(x+.004*k), 0)
                line('Lamp louvre', [at(u+(0, h), -.030) for h in seq(-.018, .020, 6)], .0012, smoke)
        eye = np.array(at(c, .03))
        beam('Low beam '+NAME[s], (eye[0]-.03, eye[1], eye[2]), (-1, s*.03, -.075), {'low': 130}, 92)
        beam('High beam '+NAME[s], (eye[0]-.03, eye[1], eye[2]+.005), (-1, 0, -.012), {'high': 420}, 26)
        # Tail lamps: two folded light guides over smoked glass.
        rear = lambda p, d=0: tuple(uncut.at(180, s, *p, d, .5))
        for a, b, c1, c2 in (((.338, .812), (.490, .813), (.520, .830), (.540, .862)), ((.552, .813), (.685, .814), (.712, .832), (.730, .862))):
            path = soft_path([a, b, c1, c2])
            t = np.gradient(path, axis=0)
            n = np.stack([-t[:, 1], t[:, 0]], 1)/np.linalg.norm(t, axis=1)[:, None]
            surface('Tail guide', [[rear(p+m*h, d) for h, d in ((-.0045, -.026), (-.004, -.012), (0, -.0095), (.004, -.012), (.0045, -.026))] for p, m in zip(path, n)], tail[s])
            mat = reverse if a[0] < .5 else turn[s]
            inner = [(a[0]+.004, .824), (b[0]-.004, .825), (c1[0]-.012, .838), (c2[0]-.012, .866)]
            upper = [(a[0]+.004, .858), (b[0]-.02, .868), (c1[0]-.02, .872), (c2[0]-.014, .876)]
            line('Tail chrome', [rear(p, -.0155) for p in soft_path(inner)], .0016, chrome)
            line('Tail chrome', [rear(p, -.0165) for p in soft_path(upper)], .0009, smoke)
            for v in seq(.12, .88, 9):                 # vertical optics behind the clear panel
                a0, b0 = np.array(inner[0])*(1-v)+np.array(inner[1])*v, np.array(upper[0])*(1-v)+np.array(upper[1])*v
                line('Tail optic', [rear(a0+(b0-a0)*q, -.0175) for q in seq(.06, .94, 5)], .0008, smoke)
            surface('Tail panel', [[rear(p+(q-p)*k, -.018) for k in seq(0, 1, 5)] for p, q in between(spline(inner, .006), spline(upper, .006))], mat)
    cover = Shell(uncut.v.copy(), uncut.f.copy())
    for s in SIDES:
        cover.take(LAMP_VIEW, s, look(LAMP, LAMP_VIEW, .0035), lambda p: p[:, 0] < -.25, 0).panel('Lamp cover', lens, -.002)
        cover.take(TAIL_VIEW, s, look(TAIL, TAIL_VIEW, .006), lambda p: p[:, 0] > 2.95, -.1).panel('Tail cover', lens, -.002)
    surface('High brake light', [[tuple(uncut.at(180, 1, y, z, -.004)) for z in (.929, .939)] for y in seq(-.146, .146, 30)], stop)


def lattice_bars(name, columns, rows, x, mat, half, lift=lambda y: 0):
    """Stretched hexagons: horizontal bars at staggered heights joined by diagonals."""
    for s in SIDES:
        for i, (a, b) in enumerate(columns):
            levels = rows[i % 2]
            for z in levels:
                ys = seq(max(a, 0) if i else 0, b, 12)
                bar(name, [(x(y), s*y, z+lift(y)) for y in ys], half, mat, (1, 0, 0), .45)
            if i+1 < len(columns):
                c, other = columns[i+1][0], rows[(i+1) % 2]
                for z in levels:
                    for w in other:
                        if abs(w-z) < 1.2*abs(rows[0][0]-rows[1][0]):
                            bar(name, [(x(y), s*y, z+(w-z)*k+lift(y)) for k, y in zip(seq(0, 1, 5), seq(b, c, 5))], (half[0]*.8, half[1]*.9), mat, (1, 0, 0), .45)


def front_end():
    # Lower grille with its frame and the coolers behind it.
    deep = lambda y: nose_x(y, .36)+.036
    lattice_bars('Lower grille bar', [(0, .075), (.112, .247), (.300, .478)], [(.429, .354, .280), (.4635, .391, .317, .247)], deep, grille, (.0072, .024))
    rim = soften(full(MOUTH), .008)
    rim_in = shrink(rim, .016)
    face = lambda p, d: (front_x(p[0])+d+.10*(.5-p[1])*0, p[0], p[1])
    skin = lambda p, d: tuple(np.array(uncut.at(0, 1, *p))+(d, 0, 0))
    ring = [[skin(p, .002), skin(p+(q-p)*.15, -.003), skin(p+(q-p)*.7, -.002), skin(q, .008), skin(q, .070)] for p, q in zip(rim, rim_in)]
    surface('Grille frame', ring+[ring[0]], satin)
    for z0, z1 in ((.250, .305), (.322, .375)):
        surface('Cooler', [[(front_x(y)+.115, y, z) for z in (z0, z1)] for y in seq(-.26, .26, 20)], core)
        for y in seq(-.258, .258, 120):
            line('Cooler fin', [(front_x(y)+.113, y, z) for z in (z0+.002, z1-.002)], .0008, dark)
    surface('Grille blank', [[(front_x(y)+.085, y, z) for z in (.388, .498)] for y in seq(-.47, .47, 30)], grain)
    lattice_bars('Upper grille bar', [(0, .055), (.105, .240), (.285, .425)], [(.622, .590), (.606,)], lambda y: nose_x(y, .600+.024*(y/.44)**2)+.016, grille, (.0036, .012),
                 lambda y: .024*(y/.44)**2)
    for s in SIDES:
        # Fog openings: textured outer wall, lamp and the tray that becomes the dive plane.
        w = lambda pts: spline(np.array(pts, float), .01)
        inner = w([(-.735, .700, .420), (-.700, .700, .350), (-.690, .690, .262)])
        outer = w([(-.622, .800, .438), (-.603, .818, .380), (-.585, .832, .290)])
        rows = [[tuple((p+(q-p)*k+np.array((.030*(1-k)**2, 0, 0)))*(1, s, 1)) for k in seq(0, 1, 12)] for p, q in between(inner, outer)]
        surface('Fog wall', rows, grain)
        net = outline([(.560, .250), (.600, .400), (.760, .430), (.730, .250)], .1, .01)
        honeycomb('Fog mesh', net, .013, lambda y, z, d: (front_x(y)+.060-d, s*y, z), grille, .2, .004)
        fog = lambda r, d: [(front_x(.640)+.034+d, s*(.640+r*cos(a)), .368+r*sin(a)) for a in seq(0, 2*pi, 40, endpoint=False)]
        surface('Fog lamp', [fog(.034, .03), fog(.033, .002), fog(.027, 0), fog(.026, .010)], smoke, True)
        surface('Fog lamp lens', [fog(.026, .010), fog(.018, .007), fog(.0004, .006)], projector, True)
        dive_plane(s)
        splitter_end(s)
    # Splitter: deep satin blade with a thin lower lip.
    ys = seq(-.94, .94, 377)
    plan = np.interp(np.abs(ys), (0, .470, .862, .930, .94), (-1.006, -.905, -.650, -.480, -.400))
    w = np.exp(-.5*((ys[:, None]-ys[None])/.010)**2)
    plan = w@plan/w.sum(1)
    edge = lambda a: float(np.interp(a, ys, plan))
    top_x = pchip([(0, -.935), (.30, -.898), (.46, -.856), (.61, -.785), (.80, -.625), (.88, -.490), (.930, -.395)])
    top_z = pchip([(0, .205), (.43, .190), (.46, .164), (.61, .176), (.81, .188), (.88, .198), (.930, .207)])
    tilt = lambda a: .030*smooth(.45, .90, a)          # the outer ends kick up
    rows = []
    for y in np.r_[seq(-.930, -.80, 40), seq(-.79, .79, 140), seq(.80, .930, 40)]:
        a = abs(y)
        x, b, z = edge(a), top_x(a), top_z(a)
        e = tilt(a)
        curve = [(x+(b-x)*k, y, .122+e+(z-.122-e)*(.45*k+.55*k**2)) for k in seq(.10, 1, 10)]
        rows.append([(-.35, y, .098), (x+.03, y, .096+e), (x+.004, y, .098+e), (x, y, .102+e), (x, y, .114+e), (x+.003, y, .119+e)]+curve+[(b+.03, y, z+.004)])
    surface('Splitter', rows, satin, reverse=True)


def dive_plane(s):
    """Folded blade: a shelf that grows out of the fog opening and a fin along the wheel arch."""
    flip = np.array((1, s, 1))
    legs = (([(-.815, .559, .252), (-.760, .650, .268), (-.700, .737, .290), (-.592, .838, .326)],
             [(-.822, .560, .243), (-.784, .632, .230), (-.700, .760, .247), (-.580, .934, .290)]),
            ([(-.592, .838, .326), (-.533, .866, .352), (-.485, .886, .394), (-.450, .899, .445), (-.418, .905, .489)],
             [(-.580, .934, .290), (-.549, .938, .320), (-.509, .941, .374), (-.462, .945, .432), (-.430, .947, .474)]))
    for root, free in legs:
        front, back = [], []
        pairs = [(np.array(p), np.array(q)) for p, q in between(spline(root, .008), spline(free, .008), 46)]
        mid = np.gradient(np.array([(p+q)/2 for p, q in pairs]), axis=0)
        for (p, q), t in zip(pairs, mid):
            n = np.cross(t, q-p)
            n /= max(np.linalg.norm(n), 1e-9)
            n = n if n@np.array((-.6, 0, .8)) > 0 else -n
            p = p+(p-q)/np.linalg.norm(q-p)*.012        # root buried in the skin
            front.append([tuple((p+(q-p)*k)*flip) for k in seq(0, 1, 8)]+[tuple((q-n*.007)*flip)])
            back.append([tuple((p+(q-p)*k-n*.007)*flip) for k in seq(0, 1, 8)])
        surface('Dive plane', front, satin, reverse=s < 0)
        surface('Dive plane back', back, satin, reverse=s > 0)
    end = front[-1]+back[-1][::-1]
    mesh('Dive plane top', end, [tuple(range(len(end)))], satin, False)


def splitter_end(s):
    fence = outline([(-.625, .118), (-.392, .100), (-.385, .212), (-.440, .216), (-.560, .185), (-.625, .150)], .10, .02)
    y = lambda x: float(np.interp(x, (-.655, -.480, -.385), (.860, .931, .938)))
    slab('Splitter end', fence, lambda x, z, t: (x, s*(y(x)+t), z), .010, satin, .0012)


def tail_end():
    skin = lambda y, z: float(uncut.at(180, 1, y, z)[0])
    # Lower lip in three pieces: the centre and a fang outside each pair of tips.
    centre = pchip([(0, .238), (.24, .234), (.33, .226), (.375, .230), (.392, .262)])
    fang = pchip([(.640, .286), (.655, .258), (.70, .262), (.76, .276), (.805, .298)])
    for ys, low in ((seq(-.392, .392, 90), centre), (seq(.640, .805, 30), fang), (seq(-.805, -.640, 30), fang)):
        rows = []
        for y in ys:
            z0, z1 = low(abs(y)), .318
            x = skin(y, z1)-.006
            rows.append([(x-.030, y, z1+.020), (x, y, z1), (x-.012, y, z0+(z1-z0)*.55), (x-.040, y, z0+.006), (x-.048, y, z0), (x-.16, y, z0+.022)])
        surface('Diffuser', rows, satin)
        for end in (rows[0], rows[-1]):
            mesh('Diffuser end', end+[(end[-1][0], end[-1][1], .355)], [tuple(range(len(end)+1))], satin, False)
    bar('Diffuser blade', [(skin(y, .318)-.004, y, .306) for y in seq(-.300, .300, 40)], (.011, .010), satin, (1, 0, 0), .5, np.r_[seq(.3, 1, 5), np.ones(30), seq(1, .3, 5)])
    surface('Tip cave', [[(x, y, z) for x, z in ((3.45, .25), (3.47, .40), (3.60, .40))] for y in seq(-.72, .72, 12)], dark)
    bar('Trim lip', [(skin(y, .416)-.003, y, .416-.004*(abs(y)/.7)**2) for y in seq(-.690, .690, 90)], (.007, .009), satin, (1, 0, 0), .6)
    for s in SIDES:
        at = lambda y, z, d=0: tuple(uncut.at(180, s, y, z, d))
        for z, d, r in ((.402, .001, .0030), (.389, .001, .0024)):
            line('Trim groove', [at(y, z-.004*(y/.4)**2, d) for y in seq(0, .405, 40)], r, black)
        quad = [(.398, .373), (.406, .399), (.566, .401), (.594, .390), (.584, .375)]
        q = soften(quad, .003, .003)
        c = q.mean(0)
        surface('Rear reflector', [[at(*(c+(p-c)*k), d) for p in q] for k, d in ((1.03, -.004), (1, .001), (.9, .002), (.01, .002))], ruby, True)
        for y, r in ((.450, .056), (.567, .056)):
            x = 3.762-.32*(y-.45)
            ring = lambda r, d, z=.292: [(x+d, s*y+r*cos(a), z+r*sin(a)) for a in seq(0, 2*pi, 72, endpoint=False)]
            surface('Exhaust tip', [ring(r-.004, -.16), ring(r-.001, -.03), ring(r+.001, -.006), ring(r-.001, 0), ring(r-.005, -.001), ring(r-.012, -.018), ring(r-.013, -.05)],
                    tip, True, reverse=True)
            surface('Exhaust bore', [ring(r-.013, -.05), ring(r-.015, -.14), ring(.001, -.14)], dark, True, reverse=True)


def skirts():
    out = pchip([(.36, .905), (.90, .902), (1.50, .905), (1.95, .915), (2.20, .930), (2.40, .940)])
    top = pchip([(.36, .225), (.90, .230), (1.50, .255), (1.95, .276), (2.10, .262), (2.40, .232)])
    low = pchip([(.36, .190), (.90, .188), (1.50, .200), (1.95, .205), (2.40, .222)])
    for s in SIDES:
        rows = []
        for x in seq(.36, 2.40, 100):
            y, a, b = out(x), top(x), low(x)
            tuck = .052*smooth(1.9, .5, x)
            rows.append([(x, s*.80, a+.045), (x, s*(y-.055-tuck*.4), a+.006), (x, s*(y-.030-tuck*.4), a-.004), (x, s*y, b+.010), (x, s*(y+.001), b+.004), (x, s*(y-.006), b), (x, s*.78, b-.010)])
        surface('Skirt', rows, satin, reverse=s < 0)
        for end in (rows[0], rows[-1]):
            mesh('Skirt end', end, [tuple(range(len(end)))], satin, False)


def rear_wing():
    lead = pchip([(0, 3.655), (.20, 3.655), (.40, 3.622), (.56, 3.540), (.74, 3.442), (.80, 3.415)])
    trail = pchip([(0, 3.772), (.24, 3.772), (.36, 3.768), (.50, 3.735), (.62, 3.660), (.74, 3.612), (.80, 3.598)])
    high = pchip([(0, 1.104), (.35, 1.104), (.50, 1.112), (.70, 1.122), (.80, 1.124)])
    rows = []
    for y in seq(-.792, .792, 150):
        a = abs(y)
        x0, x1, h = lead(a), trail(a), high(a)
        c = x1-x0
        z = lambda t: h+.17*c*t**1.8
        ts = seq(0, 1, 18)
        upper = [(x0+c*t, y, z(t)+.06*c*np.sqrt(t)*(1-t)+.0014) for t in ts]
        lower = [(x0+c*t, y, z(t)-.17*c*np.sqrt(t)*(1-t)-.0014) for t in ts[::-1]]
        rows.append(upper+lower)
    surface('Wing blade', rows, carbon, True)
    plate = [(3.293, 1.110), (3.354, 1.052), (3.515, 1.050), (3.632, 1.153), (3.600, 1.156), (3.440, 1.132)]
    for s in SIDES:
        slab('Wing end plate', outline(plate, .10, .012), lambda x, z, t: (x, s*(.796+t+.16*(z-1.10)), z), .009, black, .003)
        pylon(s*.530, s*.05)
    pylon(0, 0, .105)


def pylon(y, lean, dx=.0):
    """Two thin legs joined at both ends, like the open cast stay of the car."""
    foot = float(uncut.at('top', 1, 3.62+dx*.6, abs(y))[2])-.006
    put = lambda x, z, t: (x, y+t+lean*(z-1.0), z)
    if dx:
        shape_ = [(3.640, foot), (3.752, foot-.012), (3.772, 1.110), (3.700, 1.100)]
        slab('Wing stay', outline(shape_, .10, .012), put, .012, black, .004)
        return
    front = [(3.535, foot+.012), (3.562, foot+.006), (3.655, 1.105), (3.632, 1.110)]
    back = [(3.640, foot-.004), (3.668, foot-.008), (3.738, 1.122), (3.710, 1.120)]
    base = [(3.532, foot-.004), (3.670, foot-.012), (3.672, foot+.010), (3.538, foot+.020)]
    head = [(3.618, 1.090), (3.728, 1.100), (3.742, 1.128), (3.628, 1.112)]
    for part in (front, back, base, head):
        slab('Wing stay', outline(part, .06, .012), put, .013, black, .003)


def mirrors():
    for s in SIDES:
        rows = []
        for t in seq(0, 1, 46):                          # sections from the glass (rear) to the front
            k = np.sqrt(max(0, 1-t**2.4))
            x = 1.080-.150*t
            cy, cz = .920-.010*t, .986
            ring = []
            for a in seq(0, 2*pi, 60, endpoint=False):
                c, d = np.sign(cos(a))*abs(cos(a))**.72, np.sign(sin(a))*abs(sin(a))**.72
                w = .100 if c > 0 else .098
                h = .058-.018*max(0, c) if d > 0 else .050-.010*max(0, c)
                ring.append((x-.022*c*(1-t), s*(cy+w*c*k), cz+h*d*k))
            rows.append(ring)
        surface('Mirror cap', rows, black, True, reverse=s < 0)
        glass_ = lambda f, dx: [(p[0]+dx, s*(.920+(abs(p[1])-.920)*f), .986+(p[2]-.986)*f) for p in rows[0]]
        surface('Mirror rim', [glass_(1, 0), glass_(.97, .003), glass_(.92, .002), glass_(.90, -.006)], black, True)
        mesh('Mirror glass', glass_(.905, -.005), [tuple(range(60))], steel, False)
        foot = np.array(spline([(.985, .752, .890), (.992, .790, .898), (1.000, .830, .922), (1.005, .870, .955)]))*(1, s, 1)
        bar('Mirror stalk', foot, (.055, .021), black, (0, 0, 1), .7, seq(1.1, .9, len(foot)))
        # Black triangle at the corner of the window.
        tri = soften(seen([(.90, .765, .932), (1.045, .700, 1.030), (1.085, .735, .945)], SIDE_VIEW), .004, .004)
        c = tri.mean(0)
        surface('Mirror base', [[tuple(uncut.at(SIDE_VIEW, s, *(c+(p-c)*k), d)) for p in tri] for k, d in ((1, -.004), (.99, .002), (.5, .003), (.01, .003))], black, True)


def wheel(i, s):
    R = spec['estimated_m'][('front' if i == 0 else 'rear')+'_wheel_radius']
    width = .305 if i == 0 else .325
    track = dims[('front' if i == 0 else 'rear')+'_track']/2
    w = Wheel(shape.AXLES[i], track, s, R, width, .2500, dict(rubber=rubber, wheel=wheel_black, disc=rotor, trim=trim, dark=dark))
    w.tyre()
    w.barrel(wheel_black)
    w.brake(.195 if i == 0 else .182, caliper, i == 1, .105)
    f0 = w.w-.010
    w.spin('Rim slope', [(.2445, f0+.002), (.2400, f0-.008), (.2310, f0-.030), (.2270, f0-.070), (.2260, f0-.16)], wheel_black, 160)
    face = pchip([(0, -.030), (.05, -.028), (.09, -.018), (.15, -.010), (.20, -.008), (.236, -.012)])
    flat = lambda p, t: w.flat(p, t)
    rot = lambda p, a: np.array((p[0]*cos(a)-p[1]*sin(a), p[0]*sin(a)+p[1]*cos(a)))
    base = 2*pi/5
    for j in range(5):
        a0 = pi/2+base*j
        for f in (-1, 1):
            # Each blade is a channel: two raised edges with a machined valley between them.
            path = spline([(.030, f*.0165), (.085, f*.0205), (.150, f*.0300), (.236, f*.0480)], .008)
            t = np.gradient(path, axis=0)
            t /= np.linalg.norm(t, axis=1)[:, None]
            n = np.stack([-t[:, 1], t[:, 0]], 1)
            r = np.hypot(*path.T)
            half = np.interp(r, (.03, .09, .16, .24), (.0145, .0130, .0135, .0190))
            valley = .011*smooth(.075, .12, r)
            rows = []
            for p, m, h, v, q in zip(path, n, half, valley, r):
                z = f0+face(q)
                prof = ((-1, -.046), (-1, -.003), (-.86, 0), (-.66, 0), (-.50, -v), (0, -v*1.1), (.50, -v), (.66, 0), (.86, 0), (1, -.003), (1, -.046))
                rows.append([flat(rot(p+m*h*u, a0), z+d) for u, d in prof])
            surface('Spoke', rows, wheel_black, reverse=s > 0)
        c = rot(np.array((.0570, 0)), a0)
        loop = lambda r, d: [flat(c+r*np.array((cos(u), sin(u))), f0+d) for u in seq(0, 2*pi, 28, endpoint=False)]
        surface('Bolt seat', [loop(.0150, -.0215), loop(.0135, -.024), loop(.0130, -.034), loop(.001, -.034)], dark, True)
        surface('Bolt', [loop(.0100, -.034), loop(.0100, -.016), loop(.0085, -.011), loop(.0045, -.0085), loop(.0004, -.008)], steel, True)
    w.spin('Hub', [(.0002, f0-.0310), (.034, f0-.0310), (.052, f0-.0265), (.074, f0-.0235), (.080, f0-.030), (.082, f0-.09)], wheel_black)
    w.spin('Cap', [(.0305, f0-.030), (.0300, f0-.0240), (.0270, f0-.0222), (.0002, f0-.0215)], black)
    shield('Cap shield', lambda u, v, d: flat((s*u, v), f0-.0212+d*.35), (0, 0), .038, s*1, black, steel, black, .001)


def build():
    global uncut
    v, f = shape.mesh()
    # The roof has a shallow channel between two long ribs.
    x, y = v[:, 0], np.abs(v[:, 1])
    v[:, 2] -= (.007*smooth(.27, .21, y)-.003*np.exp(-((y-.285)/.045)**2))*smooth(1.30, 1.42, x)*smooth(2.60, 2.35, x)*(v[:, 2] > 1.1)
    # Two pressed creases along the doors.
    for z0, x0, x1, size, reach in ((.722, .30, 2.18, .0075, .085), (.352, .42, 2.22, .0060, .075)):
        k = np.clip(1-np.abs(v[:, 2]-z0-.012*np.sin((x-1.2)*1.6))/reach, 0, 1)**2
        v[:, 1] += np.sign(v[:, 1])*size*k*smooth(x0, x0+.30, x)*smooth(x1, x1-.30, x)*(y > .70)
    uncut = press(plateau(Shell(v, f), REAR_FACE, (150, 0), .011, .055), FRONT_EDGES+REAR_EDGES)
    shell()


group('Body', build)
group('Details', details)
group('Lamps', lamps)
group('Front end', front_end)
group('Tail', tail_end)
group('Skirts', skirts)
group('Rear wing', rear_wing)
group('Mirrors', mirrors)
for axle in range(2):
    for sign in SIDES:
        group(('Front ' if axle == 0 else 'Rear ')+NAME[sign], wheel, axle, sign)
finish(spec, VEHICLE, 'Chevrolet-Camaro-ZL1-1LE-2018.blend')
