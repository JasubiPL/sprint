"""Ferri SF90 XX, based on the 2023 Ferrari SF90 XX Stradale. Metres, front axle at X = 0, nose towards -X."""
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import numpy as np

VEHICLE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(VEHICLE.parents[3]/'tools/blender/shared'), str(Path(__file__).parent)]
from kit import (NAME, SIDES, Shell, Wheel, bar, beam, clear_lens, emit, finish, group, lamp, line, material, mesh, outline, seen, seq,
                 shrink, slab, soften, spline, start, surface, switches, twin, weave, wheel_wells)
from badge import shield
from plate import nameplate
from skin import crossings, full, honeycomb
from loft import pchip, smooth
import surface as shape

spec = start(VEHICLE)
dims = spec['dimensions_m']
paint = material('Launch silver | clear coat', (.47, .48, .495), .28, .25, 1)
orange = material('Livery orange', (.52, .053, .0005), .30, 0, .45)
black = material('Piano black', (.006, .007, .009), .16, 0, .6)
glass = material('Privacy glass | opaque', (.003, .005, .008), .05)
rubber = material('Soft compound', (.018, .019, .021), .7)
dark = material('Recess', (.0012, .0013, .0016), .9)
trim = material('Graphite aero', (.011, .0115, .0125), .38, 0, .3)
carbon = weave(material('Carbon lacquer', (.016, .017, .019), .30, .1, .9), .0032, .008, .023)
grille = material('Grille satin', (.020, .021, .023), .42, .2)
steel = material('Machined aluminium', (.62, .63, .65), .24, 1)
tip = material('Exhaust titanium', (.40, .385, .37), .30, 1)
wheel_black = material('Wheel black', (.010, .0105, .012), .20, .3, .7)
ceramic = material('Carbon ceramic', (.10, .098, .095), .45, .5)
caliper = material('Caliper', (.008, .008, .009), .28, .05, .6)
yellow = material('Wheel cap yellow', (.75, .47, .008), .28, 0, .6)
letters = material('Plate letters', (.80, .81, .82), .35, 0, .3)
chrome = material('Lamp chrome', (.80, .81, .82), .14, 1)
smoke = material('Lamp smoked chrome', (.085, .09, .10), .20, .85, .6)
switches()
drl = lamp(material('White LED', (.93, .95, 1), .18, 0, .6), {'drl': 5}, (.86, .93, 1))
projector = lamp(material('Projector lens', (.05, .06, .075), .04, .2, 1), {'low': 12, 'high': 50}, (.84, .92, 1))
ruby = lamp(material('Reflector ruby', (.30, .003, .003), .14, 0, 1), {'tail': .05, 'brake': .5}, (1, .012, .004))
stop = lamp(material('High brake light', (.10, .002, .002), .16, 0, 1), {'brake': 14}, (1, .012, .004))
tail = {s: lamp(material('Light guide '+NAME[s], (.42, .030, .004), .2, .1, .5), {'tail': 3.0, 'brake': 14}, (1, .055, .006)) for s in SIDES}
turn = {s: lamp(material('Turn signal '+NAME[s], (.09, .030, .006), .16, 0, .9), {'turn_'+NAME[s]: 5}, (1, .2, .006)) for s in SIDES}
reverse = lamp(material('Reverse lens', (.22, .23, .24), .12, .5, 1), {'reverse': 9}, (1, .97, .92))
badge_front = lamp(material('Badge light front', (.78, .80, .82), .25, 0, .3), {'badge': 3}, (.86, .93, 1))
badge_rear = lamp(material('Badge light rear', (.78, .76, .75), .25, 0, .3), {'badge': 3.2}, (1, .02, .008))
lens = clear_lens()

# Outlines traced on photographs with solved cameras and projected on the body: (X, |Y|, Z).
WINDSHIELD = [(-.195, 0), (-.180, .233), (-.088, .447), (-.015, .559), (.095, .652), (.25, .718), (.40, .748), (.526, .733), (.606, .700),
              (.698, .665), (.787, .636), (.859, .605), (.905, .555), (.911, .487), (.898, .389), (.892, .268), (.895, 0)]
CANOPY = [(-.213, 0), (-.197, .233), (-.105, .455), (-.030, .570), (.085, .672), (.242, .743), (.410, .786), (.62, .806), (.826, .821), (1.098, .838),
          (1.32, .831), (1.516, .768), (1.665, .714), (1.843, .615), (1.927, .554), (1.965, .492), (2.008, .296), (2.030, .15), (2.036, 0)]
DOOR_GLASS = [(.540, .799, .791), (.704, .734, .900), (.834, .674, .993), (.997, .614, 1.062), (1.152, .583, 1.089), (1.301, .575, 1.094),
              (1.446, .579, 1.085), (1.626, .576, 1.064), (1.591, .655, 1.005), (1.509, .733, .913), (1.430, .781, .845), (1.321, .809, .816),
              (1.119, .818, .808), (.932, .812, .803), (.676, .803, .795)]
QUARTER = [(1.665, .575, 1.058), (1.780, .580, 1.040), (1.812, .602, 1.022), (1.701, .667, .970), (1.575, .728, .904), (1.480, .768, .862),
           (1.535, .728, .917), (1.612, .653, 1.002)]
LAMP = [(-.505, .930, .624), (-.600, .868, .624), (-.685, .765, .604), (-.755, .655, .579), (-.802, .607, .561), (-.838, .594, .541), (-.832, .615, .537),
        (-.795, .685, .551), (-.738, .765, .568), (-.708, .800, .579), (-.765, .785, .502), (-.662, .902, .535), (-.568, .923, .590)]
BLADE = [(-.708, .800, .579), (-.765, .785, .502), (-.808, .758, .465), (-.826, .748, .430), (-.816, .762, .350), (-.792, .777, .262), (-.775, .800, .205),
         (-.700, .905, .205), (-.728, .895, .260), (-.738, .897, .350), (-.742, .886, .430), (-.700, .900, .500), (-.655, .904, .540)]
LAMP_VIEW = (40, 16)
NOSE = [(0, .403), (.166, .403), (.295, .413), (.369, .423), (.483, .439), (.643, .460), (.830, .468), (.830, .05), (0, .05)]
HOOD_VENT = [(-.853, .468), (-.862, .420), (-.868, .360), (-.880, .305), (-.908, .250), (-.941, .253), (-.946, .300), (-.922, .360),
             (-.890, .420), (-.864, .478)]
S_DUCT = [(-.338, .262), (-.335, .224), (-.345, .065), (-.360, .040), (-.401, .033), (-.562, .029), (-.592, .045), (-.605, .090), (-.595, .213),
          (-.578, .249), (-.540, .264), (-.372, .280)]
SCOOP = [(2.180, .276), (2.133, .240), (2.127, .070), (2.156, .044), (2.250, .042), (2.336, .048), (2.350, .085), (2.346, .240), (2.308, .268)]
LOUVRES = [[(-.147, .967, .727), (-.055, .865, .775), (.024, .873, .779), (-.080, .973, .731)],
           [(.009, .961, .748), (.104, .891, .776), (.156, .891, .774), (.071, .962, .742)],
           [(.149, .959, .731), (.222, .913, .759), (.278, .911, .751), (.198, .964, .709)],
           [(2.532, .948, .794), (2.671, .910, .874), (2.724, .906, .874), (2.607, .948, .799)],
           [(2.698, .946, .801), (2.817, .909, .855), (2.881, .901, .852), (2.753, .945, .793)],
           [(2.830, .943, .774), (2.955, .905, .822), (3.050, .880, .812), (2.876, .943, .755)]]
INTAKE = [(1.726, .875, .735), (1.809, .819, .785), (1.899, .777, .841), (2.020, .724, .916), (2.104, .733, .922), (2.225, .790, .907),
          (2.271, .824, .897), (2.269, .848, .878), (2.206, .859, .842), (2.053, .853, .789), (1.884, .870, .743), (1.786, .877, .733)]
INTAKE_VIEW = (90, 30)
ENGINE = [(2.459, 0), (2.463, .100), (2.500, .270), (2.560, .350), (2.660, .432), (2.735, .465), (2.885, .548), (2.945, .535), (3.028, .465),
          (3.085, .428), (3.165, .335), (3.205, .200), (3.222, 0)]
ENGINE_GLASS = [(2.500, 0), (2.505, .110), (2.540, .215), (2.600, .290), (2.720, .335), (2.950, .355), (3.070, .325), (3.130, .250), (3.150, 0)]
DECK_SLOT = [(3.135, .800), (3.215, .745), (3.290, .640), (3.340, .520), (3.322, .512), (3.262, .620), (3.190, .720), (3.110, .785)]
BAND = [(0, .874), (.22, .8735), (.501, .869), (.646, .859), (.806, .836), (.888, .811), (.908, .796), (.905, .766), (.881, .756), (.786, .768), (.634, .777),
        (.364, .782), (0, .784)]
CORNER = [(.873, .705), (.750, .720), (.668, .704), (.684, .688), (.720, .664), (.738, .643), (.750, .602), (.766, .519), (.774, .424), (.772, .343),
          (.768, .240), (.775, .10), (.905, .10), (.902, .312), (.907, .399), (.895, .500), (.881, .627)]
MOUTH = [(0, .732), (.206, .731), (.245, .725), (.290, .692), (.318, .640), (.417, .651), (.498, .656), (.566, .642), (.607, .623), (.635, .600),
         (.656, .572), (.671, .532), (.695, .440), (.735, .330), (.760, .230), (.765, .05), (0, .05)]
SILL = [(.43, .185), (.763, .190), (1.171, .212), (1.539, .230), (1.784, .234), (1.989, .200), (2.191, .165), (2.33, .150), (2.33, .02), (.43, .02)]
DOOR_FRONT = [(.483, .789), (.436, .756), (.402, .681), (.402, .529), (.430, .362), (.452, .240), (.460, .196)]
DOOR_REAR = [(1.653, .926), (1.693, .846), (1.698, .765), (1.722, .737)]
DOOR_LOW = [(1.780, .733), (1.774, .665), (1.758, .549), (1.711, .447), (1.641, .331), (1.560, .232)]
HOOD_GAP = [(.100, .692), (.024, .747), (-.049, .775), (-.119, .785), (-.279, .764), (-.479, .740), (-.669, .708), (-.735, .690)]
COVER_GAP = [(1.985, .485), (2.120, .462), (2.288, .432), (2.430, .392), (2.566, .350)]

front_x = lambda y: -1.17+.55*np.minimum(np.abs(y), .80)**2+.18*np.abs(y)**6
rear_x = lambda y: 3.55-.17*np.asarray(y)**2-.34*np.abs(y)**6
body = uncut = None


def look(points, view, reach=.010, step=.004):
    return soften(seen(points, view), reach, step)


def drop(patch, name, face, wall, depth, along=.5):
    """Push a region inwards by depth(points) and close the step around it."""
    patch.base = patch.v.copy()
    n = patch.n*(1-along)-patch.ray*along
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    ids = np.unique(patch.f)
    patch.v[ids] -= n[ids]*np.broadcast_to(depth(patch.v[ids]), (len(ids),))[:, None]
    patch.step(name+' edge', wall)
    return patch.panel(name, face)


def bowl(name, poly, project, depth, mat, rings=26, sharp=7):
    """Rounded cavity inside an outline; depth(u, v) is reached away from the rim."""
    poly = np.array(poly, float)
    c = poly.mean(0)
    rows = []
    for k in np.r_[1, .995, .985, .97, .95, seq(.92, .02, rings)]:
        rows.append([project(*(c+(p-c)*k), -depth(*(c+(p-c)*k))*(1-k**sharp)) for p in poly])
    return surface(name, rows, mat, True)


def shell():
    global body
    body = Shell(uncut.v.copy(), uncut.f.copy())
    ahead, behind = (lambda p: p[:, 0] < -.30), (lambda p: p[:, 0] > 2.95)
    high = lambda p: p[:, 2] > .70
    # Greenhouse: glass first, then everything black around it.
    body.take('top', 1, soften(twin(WINDSHIELD), .018), high).inset('Windshield', glass, dark, .003)
    for s in SIDES:
        body.take((90, 35), s, look(DOOR_GLASS, (90, 35), .014), high).inset('Door glass', glass, dark, .005)
        body.take((90, 35), s, look(QUARTER, (90, 35), .008), high).inset('Quarter glass', glass, dark, .003)
    body.take('top', 1, soften(twin(CANOPY), .018), high).inset('Canopy', black, dark, .0025)
    for s in SIDES:
        body.take(LAMP_VIEW, s, look(LAMP, LAMP_VIEW, .005), ahead, 0).recess('Lamp socket', black, dark, .050, .5)
        drop(body.take(LAMP_VIEW, s, look(BLADE, LAMP_VIEW, .006), ahead, -.2), 'Front blade', carbon, black,
             lambda p: .004+.050*smooth(.765, .87, np.abs(p[:, 1])), .8)
    body.take(0, 1, outline(full(NOSE), 0), lambda p: p[:, 0] < -.60).recess('Nose opening', dark, dark, .14, 1)
    for s in SIDES:
        body.take('top', s, soften(HOOD_VENT, .004, .004), high_front).recess('Hood vent', black, dark, .045, .7)
        body.take('top', s, soften(S_DUCT, .012, .005))
        body.take('top', s, soften(SCOOP, .011, .005))
        for i, p in enumerate(LOUVRES):
            view = (90, 45)
            body.take(view, s, look(p, view, .005)).recess('Louvre', black, dark, .026, .3)
        drop(body.take(INTAKE_VIEW, s, look(INTAKE, INTAKE_VIEW, .010)), 'Side intake', black, black,
             lambda p: .006+.115*smooth(1.76, 2.12, p[:, 0])*smooth(2.45, 2.05, p[:, 0])**.3, .7)
        body.take(90, s, outline(SILL, 0)).inset('Sill', carbon, dark, .006)
        body.take('top', s, outline(DECK_SLOT, .2), lambda p: p[:, 2] > .8).recess('Deck slot', black, dark, .014, .6)
    body.take('top', 1, soften(twin(ENGINE), .024), lambda p: p[:, 2] > .8).recess('Engine bay', black, dark, .040, .9)
    band = body.take(180, 1, outline(full(BAND), .0), behind, -.03)
    band.recess('Tail band', black, black, .040, .8)
    band.panel('Tail lens', lens, -.004)
    for s in SIDES:
        body.take(180, s, soften(CORNER, .010), behind, -.03).recess('Corner outlet', black, dark, .13, .95)
    mouth = body.take(180, 1, soften(full(MOUTH), .011), behind, -.1)
    mouth.wall('Tail opening edge', paint, 0, -.012, 1)
    mouth.recess('Tail opening', dark, dark, .16, 1)
    for x, (_, z, r) in zip(shape.AXLES, shape.ARCHES):
        wheel_wells(uncut, (x,), z, r, paint, dark, .56, .12)
    surface('Undertray', [[(x, y, .135) for y in seq(-.86, .86, 6)] for x in (.40, 2.30)], dark)
    surface('Undertray', [[(x, y, .15) for y in seq(-.58, .58, 6)] for x in (-.62, 3.10)], dark)
    body.emit('Body', paint)


high_front = lambda p: (p[:, 2] > .40) & (p[:, 0] < -.5)


def details():
    top = lambda s, x, y, d=.0004: tuple(uncut.at('top', s, x, y, d))
    side = lambda s, pts, d=.0004: [tuple(uncut.at(90, s, x, z, d)) for x, z in spline(pts)]
    for s in SIDES:
        line('Hood gap', [top(s, x, y) for x, y in spline(HOOD_GAP)], .0015, dark)
        line('Cover gap', [top(s, x, y) for x, y in spline(COVER_GAP)], .0015, dark)
        line('Door gap', side(s, DOOR_FRONT), .0019, dark)
        line('Door gap', side(s, DOOR_LOW), .0019, dark)
        line('Door gap', [tuple(uncut.at((90, 30), s, *q, .0004)) for q in spline(seen([(1.653, .706, .926), (1.690, .758, .850), (1.700, .800, .795),
                                                                                    (1.726, .868, .742)], (90, 30)))], .0019, dark)
        line('Sill gap', side(s, [(1.690, .405), (1.871, .406), (2.10, .414), (2.262, .426)]), .0014, dark)
        line('Bumper gap', side(s, [(-.505, .622), (-.440, .624), (-.365, .628), (-.318, .630)]), .0014, dark)
        cap = [(2.611+.056*cos(a), .515+.056*sin(a)) for a in seq(0, 2*pi, 60, endpoint=False)]
        line('Deck cap', [top(s, *q) for q in cap], .0013, dark, True)
        shield('Side shield', lambda x, z, d: tuple(uncut.at(90, s, x, z, d)), (.333, .686), .092, -s, black, steel, steel, .0012)
    line('Deck gap', [top(1, x, y) for x, y in spline([(3.340, -.520), (3.336, -.193), (3.337, 0), (3.336, .193), (3.340, .520)])], .0014, dark)
    # Hood front edge between the two vents.
    line('Hood front', [top(1, x, y) for x, y in spline([(-.924, -.248), (-.949, -.102), (-.953, 0), (-.949, .102), (-.924, .248)])], .0014, dark)
    for s in SIDES:
        line('Hood front', [top(s, x, y) for x, y in spline([(-.860, .465), (-.850, .510), (-.835, .555), (-.818, .598)])], .0022, dark)
    xs = seq(-1.165, -.80, 200)
    pts = np.array([uncut.at('top', 1, x, 0) for x in xs])
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    middle = float(np.interp(-1.080, xs, arc))
    shield('Front shield', lambda y, v, d: tuple(uncut.at('top', 1, float(np.interp(middle+v, arc, xs)), y, d)), (0, 0), .092, -1, black,
           badge_front, steel, .0015)
    # Shark fin aerial on the roof.
    fin = [(1.605, 1.150), (1.660, 1.176), (1.735, 1.200), (1.790, 1.203), (1.800, 1.190), (1.806, 1.130)]
    slab('Aerial', soften(fin, .006, .003), lambda x, z, t: (x, t*(1-.55*np.clip((z-1.15)/.055, 0, 1)), z), .036, black, .006)
    for a, b in (((-.045, -.500), (-.130, .020)), ((-.140, .080), (-.035, .500))):
        a, b = np.array(a), np.array(b)
        line('Wiper', [top(1, *(a+(b-a)*k), .012) for k in seq(0, 1, 24)], .0045, black)
        line('Wiper arm', [top(1, *(a+(b-a)*k-(.010, 0)), .010+.012*sin(pi*k)) for k in seq(0, .75, 12)], .0060, black)


def hood_ducts():
    for s in SIDES:
        on = lambda x, y, d=0: tuple(uncut.at('top', s, x, y, d, .5))
        rim = soften(S_DUCT, .012, .005)
        deep = lambda x, y: .010+.075*smooth(-.36, -.545, x)
        line('Duct flange', [on(*p, .0006) for p in rim], .0030, orange, True)
        bowl('Hood duct', rim, on, deep, orange)
        inner = shrink(rim, .020)
        for y0, y1 in ((.050, .140), (.168, .255)):
            hole = outline([(-.588, y0), (-.588, y1), (-.505, y1-.004), (-.490, (y0+y1)/2), (-.505, y0+.004)], .22, .008)
            hole = hole[crossings(hole, inner)]
            c = hole.mean(0)
            surface('Duct mouth', [[on(*(c+(p-c)*k), -deep(*(c+(p-c)*k))+.0045) for p in hole] for k in (1, .7, .35, .01)], dark, True)
        vane = []
        for x in seq(-.594, -.400, 26):
            t = (x+.594)/.194
            lift = -.005-.034*t**2.2
            wide = .0065*(1-.75*t)
            low = -deep(x, 0)-.004
            vane.append([on(x, .154-wide*1.4, low), on(x, .154-wide, lift-.004), on(x, .154, lift), on(x, .154+wide, lift-.004), on(x, .154+wide*1.4, low)])
        surface('Duct vane', vane, orange)
        # Outlets behind the roof.
        rim = soften(SCOOP, .011, .005)
        fall = lambda x, y: .012+.052*smooth(2.335, 2.20, x)
        line('Scoop flange', [on(*p, .0004) for p in rim], .0028, orange, True)
        bowl('Roof scoop', rim, on, fall, orange)
        net = outline([(2.142, .070), (2.142, .232), (2.180, .262), (2.262, .252), (2.268, .062), (2.170, .058)], .2, .008)
        c = net.mean(0)
        surface('Scoop mouth', [[on(*(c+(p-c)*k), -fall(*(c+(p-c)*k))+.006) for p in net] for k in (1, .7, .35, .01)], dark, True)
        honeycomb('Scoop grille', net, .0105, lambda x, y, d: on(x, y, -.030-.35*(2.26-x)*0+d), grille, .20, .003)


def lamps():
    for s in SIDES:
        at = lambda p, d=0: np.array(uncut.at(LAMP_VIEW, s, *p, d, .6))
        flat = lambda pts: seen(pts, LAMP_VIEW)
        # Light bars across the vertical blade.
        bars = ([(-.584, .921, .582), (-.698, .825, .584), (-.713, .821, .573), (-.600, .916, .577)],
                [(-.619, .912, .569), (-.728, .813, .559), (-.741, .804, .543), (-.635, .907, .562)],
                [(-.650, .905, .550), (-.751, .797, .527), (-.761, .788, .510), (-.665, .900, .542)])
        for quad in bars:
            a, b, c, d = flat(quad)
            row = []
            for t in seq(.045, .965, 30):
                p, q = a+(b-a)*t, d+(c-d)*t
                m = (p+q)/2
                p, q = m+(p-m)*1.05, m+(q-m)*1.05
                row.append([tuple(at(p+(q-p)*k, h)) for k, h in ((-.10, -.030), (0, -.011), (.08, -.0085), (.92, -.0085), (1, -.011), (1.10, -.030))])
            surface('Daytime bar', row, drl)
        # Dark shelves between the bars.
        a, b = flat([(-.560, .924, .596), (-.770, .782, .500)])
        rows = []
        left = flat([(-.560, .925, .596), (-.612, .915, .572), (-.660, .902, .537)])
        right = flat([(-.705, .803, .583), (-.735, .800, .548), (-.766, .784, .503)])
        lp, rp = spline(left, .006), spline(right, .006)
        t = seq(0, 1, 30)
        pick = lambda q: np.stack([np.interp(t, seq(0, 1, len(q)), q[:, i]) for i in (0, 1)], 1)
        surface('Bar bed', [[tuple(at(p+(q-p)*k, -.022)) for k in seq(0, 1, 16)] for p, q in zip(pick(lp), pick(rp))], black)
        # Slim projector strip.
        path = spline(flat([(-.590, .885, .612), (-.660, .800, .601), (-.725, .705, .583), (-.785, .630, .562), (-.815, .608, .550)]), .004)
        surface('Lamp tray', [[tuple(at(p+(0, h), d)) for h, d in ((.012, -.012), (.010, -.026), (-.008, -.026), (-.010, -.016))] for p in path], smoke)
        for k, w in ((.16, .013), (.40, .012), (.62, .010)):
            c = path[int(k*len(path))]
            loop = lambda f, d: [tuple(at(c+(w*1.5*f*np.sign(cos(v))*abs(cos(v))**.6, w*.62*f*np.sign(sin(v))*abs(sin(v))**.6), d))
                                 for v in seq(0, 2*pi, 32, endpoint=False)]
            surface('Projector frame', [loop(1.25, -.024), loop(1.18, -.014), loop(1.05, -.014), loop(1, -.018)], smoke, True)
            surface('Projector lens', [loop(1, -.018), loop(.7, -.014), loop(.35, -.0125), loop(.01, -.012)], projector, True)
        surface('Turn strip', [[tuple(at(p+(0, h), -.020)) for h in (-.0125, -.0095)] for p in path[8:-6]], turn[s])
        out = at(path[int(.3*len(path))], .03)
        beam('Low beam '+NAME[s], (out[0]-.03, out[1], out[2]), (-1, s*.03, -.075), {'low': 130}, 92)
        beam('High beam '+NAME[s], (out[0]-.03, out[1], out[2]+.005), (-1, 0, -.012), {'high': 420}, 26)
    # One clear cover per side, slightly under the paint.
    cover = Shell(uncut.v.copy(), uncut.f.copy())
    for s in SIDES:
        cover.take(LAMP_VIEW, s, look(LAMP, LAMP_VIEW, .005), lambda p: p[:, 0] < -.30, 0).panel('Lamp cover', lens, -.0025)


def front_end():
    # Painted blade across the nose, with a black slot above it.
    top = pchip([(0, .352), (.166, .352), (.351, .357), (.484, .376), (.582, .394), (.790, .424)])
    low = pchip([(0, .328), (.166, .328), (.370, .335), (.583, .360), (.790, .400)])
    rows = []
    for y in seq(-.760, .760, 180):
        x, a, b = front_x(y)+.008, top(abs(y)), low(abs(y))
        rows.append([(x+.10, y, a-.034), (x+.020, y, a-.0025), (x+.006, y, a), (x+.001, y, a-.004), (x, y, (a+b)/2), (x+.002, y, b+.002), (x+.010, y, b-.004),
                     (x+.050, y, b-.022), (x+.095, y, b-.040)])
    surface('Nose blade', rows, paint, reverse=True)
    # Lower lip on each side; its inner end sweeps up into the blade.
    fx = pchip([(.112, -1.180), (.206, -1.160), (.35, -1.112), (.49, -1.050), (.65, -.952), (.78, -.835), (.835, -.765)])
    fz = pchip([(.112, .146), (.206, .134), (.35, .134), (.49, .142), (.65, .156), (.78, .180), (.835, .200)])
    bx = pchip([(.112, -1.110), (.150, -1.080), (.209, -1.035), (.307, -.980), (.503, -.880), (.664, -.795), (.780, -.752), (.835, -.738)])
    bz = pchip([(.112, .338), (.135, .306), (.165, .262), (.209, .226), (.307, .205), (.503, .203), (.664, .210), (.780, .222), (.835, .212)])
    curl = pchip([(.112, -.045), (.150, -.036), (.209, -.012), (.307, .010), (.835, .008)])
    for s in SIDES:
        rows = []
        for y in np.r_[seq(.112, .30, 36), seq(.31, .835, 60)]:
            f, b = np.array((fx(y), fz(y))), np.array((bx(y), bz(y)))
            d = b-f
            n = np.array((-d[1], d[0]))/np.linalg.norm(d)
            face = [f+d*t+n*curl(y)*4*t*(1-t) for t in seq(.05, 1, 14)]
            sec = [f+(.10, -.004), f+(.010, -.010), f+(.001, -.006), f+(-.001, 0)]+face+[b+(.010, -.004), b+(.016, -.018)]
            rows.append([(x, s*y, z) for x, z in sec])
        surface('Lower lip', rows, paint, reverse=s < 0)
        end = rows[0]
        mesh('Lower lip end', end, [tuple(range(len(end)))[::s]], paint, False)
        poly = outline([(.150, .345), (.35, .352), (.58, .375), (.690, .395), (.722, .380), (.728, .300), (.715, .200), (.60, .18), (.25, .18), (.16, .22)], .08, .01)
        slope = lambda y, z: bx(y)+.016+(front_x(y)+.070-bx(y)-.016)*np.clip((z-.20)/.16, 0, 1)
        honeycomb('Nose grille', poly, .0185, lambda y, z, d: (slope(y, z)-d, s*y, z), grille, .17, .006)
    # Orange tow bracket with the radar behind it.
    path = spline([(-.108, .352), (-.106, .290), (-.096, .232), (-.070, .205), (0, .199), (.070, .205), (.096, .232), (.106, .290), (.108, .352)], .006)
    t = np.gradient(path, axis=0)
    inward = np.stack([-t[:, 1], t[:, 0]], 1)/np.linalg.norm(t, axis=1)[:, None]
    rows = []
    for p, n in zip(path, inward):
        x = -1.120-.045*smooth(.27, .20, p[1])
        q = p+n*.009
        rows.append([(-1.00, *p), (x+.004, *p), (x, *(p+n*.002)), (x, *(p+n*.007)), (x+.004, *q), (-1.00, *(q+n*.006))])
    surface('Tow bracket', rows, orange)
    for s in SIDES:
        slab('Bracket rib', outline([(-1.118, .222), (-1.000, .222), (-1.000, .335), (-1.070, .335), (-1.085, .262)], .2, .01),
             lambda x, z, t: (x, s*(.066+t+.10*(z-.22)), z), .008, orange, .002)
    slab('Radar', outline([(-.046, .236), (.046, .236), (.046, .322), (-.046, .322)], .15), lambda y, z, t: (-1.060+t, y, z), .080, trim, .006)
    slab('Radar face', outline([(-.034, .246), (.034, .246), (.034, .312), (-.034, .312)], .15), lambda y, z, t: (-1.101+t, y, z), .006, black, .002)
    surface('Bracket back', [[(-1.0, y, z) for z in (.19, .36)] for y in (-.12, .12)], dark)
    # Carbon splitter.
    edge = pchip([(0, -1.240), (.20, -1.226), (.40, -1.172), (.60, -1.095), (.72, -1.000), (.82, -.860), (.90, -.710), (.940, -.560), (.952, -.390)])
    rise = pchip([(0, .118), (.60, .120), (.85, .124), (.952, .128)])
    back = pchip([(0, -.70), (.60, -.70), (.85, -.55), (.952, -.36)])
    rows = []
    for y in np.r_[seq(-.952, -.80, 50), seq(-.79, .79, 160), seq(.80, .952, 50)]:
        a = abs(y)
        x, z, x1 = edge(a), rise(a), back(a)
        rows.append([(x1, y, z+.030), (x+.16*min(1, (x1-x)/.3), y, z+.016), (x+.045, y, z+.011), (x+.008, y, z+.009), (x, y, z+.003), (x+.002, y, z-.005),
                     (x+.02, y, z-.011), (x1, y, z-.012)])
    surface('Splitter', rows, carbon, True)
    for s in SIDES:
        for x, y in ((-.640, .915), (-.580, .930), (-.520, .940), (-.460, .946)):
            slab('Splitter rib', outline([(x-.030, .130), (x+.030, .130), (x+.022, .205), (x-.012, .205)], .1, .02),
                 lambda u, z, t: (u, s*(y+t-.10*(z-.13)), z), .005, trim)
        fin = [(-.445, .118), (-.385, .118), (-.378, .240), (-.395, .330), (-.408, .330), (-.425, .220)]
        slab('Wheel deflector', outline(fin, .2, .02), lambda u, z, t: (u, s*(.955+t), z), .010, trim, .003)


def tail_end():
    back = lambda y, z, d=0, k=.8: tuple(uncut.at(180, 1, y, z, d, k))
    outlet = lambda y: 3.400-1.55*(y-.74)       # plane of the corner openings
    low = pchip([(0, .790), (.364, .788), (.634, .783), (.786, .775), (.895, .768)])
    for s in SIDES:
        for a, b in ((0, .492), (.508, .893)):
            path = seq(a, b, 90)
            surface('Light bar', [[back(s*y, low(y)+h, d) for h, d in ((0, -.026), (.0006, -.010), (.002, -.0085), (.0095, -.0085), (.011, -.010), (.0116, -.026))]
                                  for y in path], tail[s])
        slab('Light bar joint', outline([(.491, .782), (.509, .782), (.512, .832), (.494, .832)], .1), lambda y, z, t: (back(s*y, z, -.008)[0]+t, s*y, z), .010, black, .002)
        surface('Lamp shelf', [[back(s*y, low(y)+h, d) for h, d in ((-.003, -.004), (-.002, -.028))] for y in seq(0, .89, 70)], smoke)
        surface('Lamp brow', [[back(s*y, low(y)+h, d) for h, d in ((.018, -.036), (.0185, -.018), (.026, -.016), (.027, -.036))] for y in seq(0, .885, 70)], smoke)
        surface('High brake light', [[back(s*y, z, -.022) for z in (.853, .862)] for y in seq(.062, .190, 20)], stop)
        surface('Turn strip', [[back(s*y, low(y)+h, -.020) for h in (.021, .0245)] for y in seq(.50, .86, 24)], turn[s])
        surface('Reverse lamp', [[back(s*y, low(y)+h, -.020) for h in (.021, .0245)] for y in seq(.20, .34, 20)], reverse)
        # Blades in the corner outlets.
        for z in (.612, .512, .415):
            rows = []
            for y in seq(.745, .900, 14):
                x = outlet(y)
                rows.append([(x-.130, s*y, z+.028), (x-.028, s*y, z+.007), (x-.016, s*y, z+.002), (x-.018, s*y, z-.004), (x-.130, s*y, z+.012)])
            surface('Outlet blade', rows, trim)
        poly = outline([(.755, .705), (.868, .695), (.880, .600), (.898, .480), (.900, .30), (.785, .28), (.782, .45), (.765, .60)], .05, .01)
        honeycomb('Outlet grille', poly, .013, lambda y, z, d: (outlet(y)-.100+d, s*y, z), grille, .2, .004)
    shield('Rear shield', lambda y, z, d: back(y, z, d-.022, 1), (0, .834), .064, 1, black, badge_rear, steel, .003)
    mouth = outline(full([(0, .72), (.24, .71), (.30, .64), (.498, .648), (.60, .615), (.655, .54), (.69, .42), (.72, .33), (0, .33)]), 0, .01)
    honeycomb('Tail grille', mouth, .013, lambda y, z, d: (rear_x(y)-.085-.10*abs(z-.6)+d, y, z), grille, .2, .004)
    # Carbon exhaust panel around both tips.
    xp = lambda y: rear_x(y)-.018
    panel = soften(full([(0, .727), (.200, .727), (.240, .721), (.280, .690), (.303, .640), (.296, .592), (.265, .560), (.221, .549), (.178, .558),
                          (.145, .592), (.110, .606), (0, .606)]), .009)
    slab('Exhaust panel', panel, lambda y, z, t: (xp(y)+t, y, z), .030, carbon, .006)
    for z in (.692, .652):
        slab('Panel slot', outline([(-.122, z-.0085), (.122, z-.0085), (.122, z+.0085), (-.122, z+.0085)], .3), lambda y, z, t: (xp(y)+.0155+t, y, z), .002, dark)
    for s in SIDES:
        ring = lambda r, x: [(x, s*.221+r*cos(a), .636+r*sin(a)) for a in seq(0, 2*pi, 72, endpoint=False)]
        x = xp(.221)+.050
        surface('Exhaust tip', [ring(.0500, x-.14), ring(.0530, x-.02), ring(.0545, x), ring(.0535, x+.003), ring(.0500, x+.003), ring(.0485, x), ring(.0470, x-.12)],
                tip, True, reverse=True)
        surface('Exhaust bore', [ring(.0470, x-.12), ring(.001, x-.12)], dark, True, reverse=True)
        surface('Exhaust well', [ring(.066, xp(.221)+.0162), ring(.054, xp(.221)+.0162)], dark, True, reverse=True)


def diffuser():
    lean = lambda y, z: 3.556-.17*np.asarray(y)**2-.16*np.abs(y)**6+.10*(z-.53)
    for s in SIDES:
        outer = spline([(.752, .215), (.752, .300), (.744, .400), (.728, .475), (.690, .522), (.630, .538), (.500, .543), (.400, .543), (.350, .528), (.322, .480),
                        (.300, .400), (.284, .300), (.274, .200)], .01)
        inner = spline([(.298, .245), (.310, .330), (.330, .400), (.362, .440), (.420, .452), (.520, .452), (.620, .449), (.672, .430), (.700, .375),
                        (.716, .300), (.730, .230)], .01)
        # Rounded carbon arch, lofted between its outer and inner outline.
        t = seq(0, 1, 160)
        pick = lambda q: np.stack([np.interp(t, seq(0, 1, len(q)), q[:, i]) for i in (0, 1)], 1)
        rows = []
        for p, q in zip(pick(outer), pick(inner[::-1])):
            put = lambda k, d: (lean(p[0]+(q[0]-p[0])*k, p[1]+(q[1]-p[1])*k)+d, s*(p[0]+(q[0]-p[0])*k), p[1]+(q[1]-p[1])*k)
            rows.append([put(0, -.10), put(0, -.012), put(.03, -.003), put(.10, 0), put(.5, .001), put(.90, -.004), put(.97, -.010), put(1, -.020), put(1, -.10)])
        surface('Diffuser arch', rows, carbon, reverse=s > 0)
        for end in (rows[0], rows[-1]):
            mesh('Diffuser arch end', end, [tuple(range(len(end)))], carbon, False)
        slab('Rear reflector', outline([(.390, .489), (.628, .487), (.618, .467), (.405, .467)], .12), lambda y, z, t: (lean(y, z)+t, s*y, z), .006, ruby, .001)
        line('Reflector frame', [(lean(y, z)+.001, s*y, z) for y, z in outline([(.382, .493), (.638, .491), (.625, .462), (.398, .462)], .12)], .0022, black, True)
        for y, z in ((.352, .505), (.668, .505)):
            line('Parking sensor', [(lean(y, z)+.001, s*(y+.0125*cos(a)), z+.0125*sin(a)) for a in seq(0, 2*pi, 30, endpoint=False)], .0011, dark, True)
        slab('Diffuser strake', outline([(3.10, .15), (3.44, .33), (3.452, .325), (3.425, .235), (3.36, .195), (3.10, .13)], .1, .02),
             lambda x, z, t: (x, s*(.512+t), z), .008, carbon, .002)
        # Small winglet behind the wheel.
        rows = []
        for y in seq(.755, .915, 16):
            x = 3.330-.06*(y-.755)/.16
            rows.append([(3.06, s*y, .318), (x-.02, s*y, .338), (x, s*y, .336), (x+.002, s*y, .330), (x-.004, s*y, .300), (x-.03, s*y, .292), (3.06, s*y, .300)])
        surface('Wheel winglet', rows, trim)
        slab('Wheel winglet end', outline([(3.13, .345), (3.255, .358), (3.275, .342), (3.262, .285), (3.235, .272), (3.14, .285)], .2, .02),
             lambda x, z, t: (x, s*(.918+t+.10*(z-.3)), z), .007, carbon, .002)
    rows = []
    for y in seq(-.735, .735, 60):
        x = lean(y, .33)-.012
        rows.append([(2.98, y, .165), (x-.10, y, .300), (x-.004, y, .336), (x, y, .333), (x-.002, y, .326), (x-.10, y, .288), (2.98, y, .150)])
    surface('Diffuser blade', rows, carbon)
    surface('Diffuser roof', [[(x, y, z) for x, z in ((3.36, .34), (3.36, .56))] for y in seq(-.74, .74, 20)], dark)
    # Plate and its shelf.
    px = 3.470
    rows = []
    for y in seq(-.300, .300, 40):
        rows.append([(3.38, y, .530), (px+.045, y, .517), (px+.052, y, .511), (px+.050, y, .503), (px+.012, y, .490), (px-.010, y, .345), (px-.05, y, .335)])
    surface('Plate shelf', rows, carbon)
    slab('Plate', outline([(-.258, .350), (.258, .350), (.258, .480), (-.258, .480)], .05), lambda y, z, t: (px+.010+.13*(z-.415)+t, y, z), .012, black, .003)
    nameplate(spec['name'], lambda y, z, d: (px+.016+.13*(z-.415)+d, y, z), (0, .415), (.440, .066), letters, .0005)
    slab('Rain light', outline([(-.050, .262), (.050, .262), (.062, .295), (-.062, .295)], .12), lambda y, z, t: (3.435+t, y, z), .040, trim, .003)
    slab('Rain light lens', outline([(-.030, .272), (.030, .272), (.034, .285), (-.034, .285)], .2), lambda y, z, t: (3.4555+t, y, z), .003, ruby)


def skirts():
    out = pchip([(.42, .955), (.80, .944), (1.20, .938), (1.60, .944), (1.90, .962), (2.10, .980), (2.27, .985)])
    z = pchip([(.42, .124), (1.50, .128), (1.80, .136), (2.00, .152), (2.15, .172), (2.27, .200)])
    for s in SIDES:
        rows = []
        for x in seq(.42, 2.27, 90):
            y, h = out(x), z(x)
            rows.append([(x, s*.820, h+.055), (x, s*(y-.060), h+.022), (x, s*(y-.012), h+.009), (x, s*y, h+.003), (x, s*(y+.001), h-.004), (x, s*(y-.008), h-.012),
                         (x, s*(y-.060), h-.016), (x, s*.80, h-.014)])
        surface('Skirt', rows, carbon, True)
        for end in (rows[0], rows[-1]):
            mesh('Skirt end', end, [tuple(range(len(end)))], carbon, False)


def rear_wing():
    droop = lambda a: np.clip((a-.50)/.39, 0, 1)**1.55
    lead = lambda a: 3.262-.205*droop(a)-.03*max(0, a-.5)
    trail = lambda a: 3.500-.225*droop(a)
    height = lambda a: 1.084-.076*droop(a)
    rows = []
    for y in seq(-.880, .880, 140):
        a = abs(y)
        x0, x1, h = lead(a), trail(a), height(a)
        z = lambda t: h+.046*t**1.4
        ts = seq(0, 1, 20)
        upper = [(x0+(x1-x0)*t, y, z(t)+.012*np.sqrt(t)*(1-t)+.0014) for t in ts]
        lower = [(x0+(x1-x0)*t, y, z(t)-.050*np.sqrt(t)*(1-t)-.0014) for t in ts[::-1]]
        rows.append(upper+lower)
    surface('Wing blade', rows, carbon, True)
    plate = [(3.045, 1.042), (3.057, 1.056), (3.272, 1.094), (3.278, 1.078), (3.224, 1.029), (3.167, .990), (3.065, .974), (3.045, .989)]
    pylon = [(3.045, .870), (3.078, .905), (3.196, 1.080), (3.235, 1.098), (3.505, 1.139), (3.514, 1.133), (3.418, 1.056), (3.352, 1.010), (3.332, .960), (3.322, .880), (3.250, .870)]
    hole = [(3.112, .918), (3.180, 1.012), (3.194, 1.021), (3.278, 1.021), (3.284, 1.010), (3.258, .918), (3.246, .909), (3.122, .909)]
    for s in SIDES:
        slab('Wing end plate', outline(plate, .22, .012), lambda x, z, t: (x, s*(.884+t+.10*(z-1.03)), z), .012, orange, .004)
        # Pylon with its window: outer and inner outline joined as a ring.
        a, b = outline(pylon, .16, .004), outline(hole, .20, .004)
        n = 220
        even = lambda q: q[np.linspace(0, len(q), n, endpoint=False).astype(int)]
        c = np.array((3.20, .965))
        angle = lambda q: np.unwrap(np.arctan2(*(q-c).T[::-1]))
        ang = seq(0, 2*pi, n, endpoint=False)
        def polar(q):
            hits = []
            for v in ang:
                d = np.array((cos(v), sin(v)))
                e = np.roll(q, -1, 0)-q
                den = d[0]*e[:, 1]-d[1]*e[:, 0]
                den = np.where(np.abs(den) < 1e-12, 1e-12, den)
                w = q-c
                r = (w[:, 0]*e[:, 1]-w[:, 1]*e[:, 0])/den
                k = (w[:, 0]*d[1]-w[:, 1]*d[0])/den
                ok = (k >= 0) & (k <= 1) & (r > 0)
                hits.append(c+d*r[ok].max())
            return np.array(hits)
        o, i = polar(a), polar(b)
        put = lambda q, t: (q[0], s*(.497+t+.05*(q[1]-1.0)), q[1])
        h = .0085
        ring = []
        for p, q in zip(o, i):
            d = (q-p)/max(np.linalg.norm(q-p), 1e-6)*min(.003, .3*np.linalg.norm(q-p))
            ring.append([put(p+d, -h), put(p, -h+.003), put(p, h-.003), put(p+d, h), put(q-d, h), put(q, h-.003), put(q, -h+.003), put(q-d, -h)])
        surface('Wing pylon', ring+[ring[0]], carbon, True)
        for x, z in ((3.300, 1.085), (3.420, 1.100)):
            for f in (-1, 1):
                line('Pylon bolt', [put((x+.005*cos(v), z+.005*sin(v)), f*(h+.0004)) for v in seq(0, 2*pi, 16, endpoint=False)], .0016, dark, True)


def engine_cover():
    on = lambda x, y, d=0: tuple(uncut.at('top', 1, x, y, d, .9))
    pane = soften(twin(ENGINE_GLASS), .022, .008)
    c = pane.mean(0)
    surface('Engine glass', [[on(*(c+(p-c)*k), d) for p in pane] for k, d in ((1, -.030), (1, -.010), (.985, -.006), (.8, -.004), (.6, -.003), (.4, -.003), (.2, -.003), (.01, -.003))],
            glass, True)
    line('Engine glass seal', [on(*p, -.009) for p in soften(twin(np.array(ENGINE_GLASS)*(1, 1.02)), .022, .008)], .004, black, True)
    for s in SIDES:
        vent = outline([(2.640, .345), (2.690, .405), (2.780, .455), (2.885, .515), (2.945, .505), (3.020, .440), (3.060, .380), (2.950, .382), (2.780, .368)], .15, .01)
        honeycomb('Engine grille', vent, .012, lambda x, y, d: on(x, s*y, -.020+d), grille, .2, .003)
        for x in (2.76, 2.84, 2.92):
            line('Engine rib', [on(x+.30*(y-.38), s*y, -.014) for y in seq(.372, .470+.4*(x-2.76)*.5, 10)], .0045, black)
    fin = [(2.445, .985), (2.470, 1.022), (2.500, 1.030), (2.540, 1.014), (2.552, .985), (2.548, .955), (2.450, .980)]
    slab('Rear camera', soften(fin, .009, .003), lambda x, z, t: (x, t, z), .030, black, .010)


def mirrors():
    for s in SIDES:
        up = pchip([(0, .012), (.06, .034), (.20, .055), (.45, .071), (.70, .064), (.90, .042), (1, .010)])
        dn = pchip([(0, .050), (.15, .052), (.45, .044), (.75, .036), (.93, .022), (1, .004)])
        fr = pchip([(0, .600), (.10, .572), (.35, .552), (.65, .566), (.88, .612), (1, .690)])
        bk = pchip([(0, .745), (.10, .768), (.5, .782), (.85, .776), (1, .730)])
        cap, base = [], []
        for t in seq(0, 1, 44):
            y, z = .942+.212*t, .816+.004*t
            a, b, u, d = fr(t), bk(t), up(t), dn(t)
            arc = seq(0, 1, 26)
            high = [(a+(b-a)*k, s*y, z+u*(np.sin(pi*min(1, k*.72+.0)))**.78 if k < .97 else z+u*.80*(1-(k-.97)/.03)) for k in arc]
            deep = [(a+.012+(b-a-.018)*k, s*y, z-.003-d*min(1, (k/.10))**.6*(1 if k < .96 else max(0, 1-(k-.96)/.04)**.5)) for k in arc]
            cap.append(high)
            base.append(deep)
        surface('Mirror cap', cap+[[(np.mean([p[0] for p in cap[-1]]), s*1.156, .820)]*26], paint, reverse=s > 0)
        surface('Mirror base', base+[[(np.mean([p[0] for p in base[-1]]), s*1.156, .815)]*26], black, reverse=s < 0)
        surface('Mirror cap end', [cap[0], [(p[0], p[1], .816) for p in cap[0]]], paint)
        surface('Mirror base end', [base[0], [(p[0], p[1], .816) for p in base[0]]], black)
        surface('Mirror glass', [[(bk(t)+.0012, s*(.942+.212*t), .816+h) for h in seq(-dn(t)*.75, up(t)*.72, 8)] for t in seq(.08, .92, 20)], steel)
        foot = np.array(spline([(.688, .915, .628), (.672, .950, .672), (.645, .972, .715), (.622, .982, .752), (.625, .990, .800)]))*(1, s, 1)
        bar('Mirror stalk', foot, (.046, .021), black, (0, 1, 0), .7, seq(1.0, .98, len(foot)))
        ring = foot[int(.72*len(foot))]
        line('Mirror joint', [tuple(ring+np.array((.0462*np.sign(cos(a))*abs(cos(a))**.7, .0215*np.sign(sin(a))*abs(sin(a))**.7, .012*cos(a)))) for a in seq(0, 2*pi, 40, endpoint=False)],
             .0010, dark, True)


def wheel(i, s):
    R = spec['estimated_m'][('front' if i == 0 else 'rear')+'_wheel_radius']
    width = .265 if i == 0 else .318
    track = dims[('front' if i == 0 else 'rear')+'_track']/2
    mats = dict(rubber=rubber, wheel=wheel_black, disc=ceramic, trim=trim, dark=dark)
    w = Wheel(shape.AXLES[i], track-(.008 if i else 0), s, R, width, .2667, mats)
    w.tyre()
    w.barrel(wheel_black)
    w.brake(.199 if i == 0 else .190, caliper, i == 1, .108 if i == 0 else .120)
    f0 = w.w-.006
    w.spin('Rim stripe', [(.2690, f0-.002), (.2682, f0+.0032), (.2632, f0+.0032), (.2622, f0-.003)], orange, 160)
    w.spin('Rim slope', [(.2622, f0-.003), (.2560, f0-.012), (.2440, f0-.034), (.2380, f0-.075), (.2370, f0-.16)], wheel_black, 160)
    # Traced on a square-on photo of the right wheel; the left one is its mirror image.
    flat = lambda p, t: (w.x-p[0], s*(w.y+t), w.R+p[1])
    rot = lambda p, a: np.array((p[0]*cos(a)-p[1]*sin(a), p[0]*sin(a)+p[1]*cos(a)))
    k = .000655
    proud = spline(np.array([(-70, 104), (-93, 186), (-128, 236), (-160, 282), (-190, 336)])*k, .004)
    sunk = spline(np.array([(77, 98), (48, 114), (17, 140), (-33, 200), (-62, 268), (-70, 304), (-56, 345)])*k, .004)
    t = seq(0, 1, 40)
    pick = lambda q: np.stack([np.interp(t, seq(0, 1, len(q)), q[:, j]) for j in (0, 1)], 1)
    proud, sunk = pick(proud), pick(sunk)
    face = pchip([(0, -.036), (.06, -.034), (.10, -.024), (.16, -.013), (.22, -.012), (.27, -.018)])
    across = seq(0, 1, 14)
    for j in range(5):
        turn_ = 72*j*pi/180
        rows, left, right = [], [], []
        for h, a, b in zip(t, proud, sunk):
            fall = .034*smooth(.05, .75, h)
            row = []
            for v in across:
                p = a+(b-a)*v
                z = f0+face(np.hypot(*p))-fall*(v**1.6)+.004*np.sin(pi*v)*(1-h)
                edge = .003*(max(0, 1-v/.05)**2+max(0, (v-.95)/.05)**2)
                row.append((p, z-edge))
            rows.append([flat(rot(p, turn_), z) for p, z in row])
            left.append([flat(rot(row[0][0], turn_), row[0][1]-d) for d in (0, .012, .045)])
            right.append([flat(rot(row[-1][0], turn_), row[-1][1]-d) for d in (0, .010, .032)])
        surface('Spoke', rows, wheel_black, reverse=s > 0)
        surface('Spoke side', left, wheel_black, reverse=s < 0)
        surface('Spoke side', right, wheel_black, reverse=s > 0)
        # Small aero tab on the rim between two spokes.
        tab = spline(np.array([(64, 374), (120, 366), (170, 336), (204, 292)])*k, .004)
        low = spline(np.array([(92, 338), (118, 300), (142, 272), (168, 258)])*k, .004)
        q = seq(0, 1, 16)
        get = lambda c: np.stack([np.interp(q, seq(0, 1, len(c)), c[:, j_]) for j_ in (0, 1)], 1)
        rows = [[flat(rot(a+(b-a)*v, turn_), f0-.040-.018*v+.008*np.sin(pi*v)) for v in seq(0, 1, 8)] for a, b in zip(get(tab), get(low))]
        surface('Rim tab', rows, wheel_black, reverse=s > 0)
        surface('Rim tab edge', [[r[-1], tuple(np.array(r[-1])-(0, s*.014, 0))] for r in rows], wheel_black)
        c = rot(np.array((-18, 81))*k, turn_)
        loop = lambda r, d: [flat(c+r*np.array((cos(u), sin(u))), f0+d) for u in seq(0, 2*pi, 28, endpoint=False)]
        surface('Bolt seat', [loop(.0165, -.0300), loop(.0150, -.0315), loop(.0145, -.040), loop(.001, -.040)], dark, True)
        surface('Bolt', [loop(.0108, -.0400), loop(.0108, -.0285), loop(.0095, -.0262), loop(.0065, -.0262), loop(.0060, -.032), loop(.001, -.032)], steel, True)
    star = np.array([rot(p, 72*j*pi/180) for j in range(5) for p in (np.array((77, 98))*k, np.array((-70, 104))*k)])
    order = np.argsort(np.arctan2(star[:, 1], star[:, 0]))
    star = outline(star[order], 0, .006)
    surface('Hub', [[flat(p*v, f0+face(np.hypot(*p)*v)) for p in star] for v in seq(1, .02, 14)], wheel_black, True, reverse=s < 0)
    w.spin('Hub back', [(.085, f0-.034), (.085, f0-.10)], wheel_black)
    w.spin('Cap ring', [(.0290, f0-.034), (.0285, f0-.0285), (.0262, f0-.0280), (.0255, f0-.030)], steel)
    w.spin('Cap', [(.0257, f0-.030), (.0250, f0-.0288), (.012, f0-.0275), (.0005, f0-.0272)], yellow)
    shield('Cap shield', lambda u, v, d: flat((s*u, v), f0-.0275+d*.35), (0, 0), .036, s*1, black, steel, black, .001)


def build():
    global uncut
    uncut = Shell(*shape.mesh())
    shell()


group('Body', build)
group('Details', details)
group('Hood and roof ducts', hood_ducts)
group('Lamps', lamps)
group('Front end', front_end)
group('Tail', tail_end)
group('Diffuser', diffuser)
group('Skirts', skirts)
group('Rear wing', rear_wing)
group('Engine cover', engine_cover)
group('Mirrors', mirrors)
for axle in range(2):
    for sign in SIDES:
        group(('Front ' if axle == 0 else 'Rear ')+NAME[sign], wheel, axle, sign)
finish(spec, VEHICLE, 'Ferrari-SF90-XX-2023.blend')
