"""VYD Seal, based on the 2022 BYD Seal Performance. Metres, front axle at X = 0, nose towards -X."""
import sys
from math import cos, pi, sin
from pathlib import Path

import numpy as np

VEHICLE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(VEHICLE.parents[3]/'tools/blender/shared'), str(Path(__file__).parent)]
from kit import (NAME, SIDES, Shell, Wheel, bar, beam, bpy, cabin_shell, clear_lens, clip, emit, finish, group, lamp, line, material, mesh,
                 outline, seen, seq, shrink, slab, soften, spline, start, surface, switches, twin, wheel_wells)
from badge import shield
from plate import nameplate
from skin import full
from loft import pchip, smooth
import surface as shape

spec = start(VEHICLE)
dims = spec['dimensions_m']
paint = material('Arctic blue | clear coat', (.30, .42, .56), .28, .25, 1)
black = material('Piano black', (.006, .007, .009), .16, 0, .6)
glass = material('Privacy glass | opaque', (.003, .005, .008), .05)
rubber = material('Soft compound', (.018, .019, .021), .7)
dark = material('Recess', (.0012, .0013, .0016), .9)
trim = material('Graphite aero', (.011, .0115, .0125), .38, 0, .3)
satin = material('Satin graphite', (.060, .063, .068), .34, .5, .4)
steel = material('Machined aluminium', (.62, .63, .65), .24, 1)
machined = material('Machined rim', (.80, .80, .81), .36, .85, .4)
wheel_black = material('Wheel black', (.010, .0105, .012), .24, .3, .5)
iron = material('Brake disc', (.30, .30, .30), .34, .9)
caliper = material('Caliper', (.045, .047, .050), .34, .5, .5)
letters = material('Plate letters', (.80, .81, .82), .35, 0, .3)
smoke = material('Lamp smoked chrome', (.030, .032, .036), .22, .7, .6)
chrome = material('Lamp chrome', (.80, .81, .82), .14, 1)
switches()
drl = lamp(material('White LED', (.93, .95, 1), .18, 0, .6), {'drl': 5}, (.80, .91, 1))
projector = lamp(material('Projector lens', (.05, .06, .075), .04, .2, 1), {'low': 12, 'high': 50}, (.84, .92, 1))
ruby = lamp(material('Reflector ruby', (.30, .003, .003), .14, 0, 1), {'tail': .05, 'brake': .5}, (1, .012, .004))
reverse = lamp(material('Reverse lens', (.42, .43, .44), .12, .3, 1), {'reverse': 9}, (1, .97, .92))
tail = {s: lamp(material('Light guide '+NAME[s], (.36, .003, .002), .2, .1, .5), {'tail': 2.4, 'brake': 14}, (1, .010, .004))
        for s in SIDES}
dots = {s: lamp(material('Light dots '+NAME[s], (.20, .003, .002), .2, .1, .5), {'tail': .75, 'brake': 5}, (1, .010, .004))
        for s in SIDES}
turn = {s: lamp(material('Turn signal '+NAME[s], (.09, .030, .006), .16, 0, .9), {'turn_'+NAME[s]: 5}, (1, .2, .006)) for s in SIDES}
badge_front = lamp(material('Badge light front', (.78, .80, .82), .25, 0, .3), {'badge': 3}, (.86, .93, 1))
badge_rear = lamp(material('Badge light rear', (.78, .76, .75), .25, 0, .3), {'badge': 3.2}, (1, .02, .008))
lens = clear_lens()

# Outlines traced on photographs with solved cameras and projected on the body.
LAMP = np.array([  # (X, |Y|, Z): tip, brow, outer corner, lower arm and back along the lower edge
    (-.728, .351, .666), (-.696, .378, .691), (-.661, .408, .722), (-.622, .446, .750), (-.567, .494, .770), (-.484, .566, .789),
    (-.413, .646, .796), (-.340, .746, .800), (-.310, .798, .798), (-.303, .818, .790), (-.321, .827, .770), (-.367, .824, .721),
    (-.411, .815, .671), (-.441, .802, .643), (-.478, .778, .624), (-.536, .721, .617), (-.614, .647, .608), (-.650, .609, .605),
    (-.654, .588, .618), (-.639, .592, .629), (-.597, .637, .635), (-.522, .713, .642), (-.482, .754, .647), (-.457, .771, .660),
    (-.426, .781, .689), (-.406, .786, .711), (-.464, .719, .703), (-.559, .613, .692), (-.645, .502, .679), (-.699, .412, .667)])
LAMP_VIEW = (35, 25)
LAMP_CUT = seen(LAMP, LAMP_VIEW)
INTAKE = [(.486, .437), (.508, .477), (.532, .516), (.557, .543), (.604, .549), (.642, .537), (.677, .508), (.717, .461), (.746, .406),
          (.771, .361), (.797, .325), (.762, .314), (.717, .318), (.680, .332), (.632, .360), (.575, .397), (.515, .421)]
MOUTH = [(0, .358), (.28, .347), (.40, .338), (.470, .322), (.525, .288), (.545, .262), (.42, .247), (0, .240)]
CHIN = [(0, .370), (.28, .358), (.404, .350), (.489, .334), (.564, .284), (.627, .244), (.678, .232), (.783, .230), (.87, .238), (.95, .24),
        (.95, .1), (0, .1)]
VENT = [(.471, .794), (.366, .778), (.325, .739), (.308, .723), (.337, .684), (.417, .635), (.530, .638), (.481, .696), (.425, .742),
        (.443, .767)]
SKIRT = [(.34, .231), (.865, .248), (1.225, .261), (1.459, .270), (1.810, .277), (1.935, .272), (2.027, .248), (2.135, .218), (2.242, .190),
         (2.394, .181), (2.58, .182), (2.58, .10), (.34, .10)]
TAIL = np.array([  # (X, |Y|, Z): centre top to the outer tip and back underneath
    (3.826, 0, .919), (3.805, .163, .917), (3.758, .332, .918), (3.690, .515, .921), (3.655, .609, .922), (3.585, .697, .920),
    (3.480, .765, .911), (3.330, .843, .889), (3.365, .838, .862), (3.410, .825, .845), (3.470, .792, .826), (3.535, .738, .812),
    (3.650, .595, .806), (3.690, .499, .823), (3.735, .381, .844), (3.772, .282, .856), (3.801, .164, .865), (3.818, 0, .868)])
TAIL_VIEW = (142, 0)
UNDER = [(0, .525), (.167, .522), (.324, .517), (.425, .509), (.530, .496), (.579, .474), (.630, .438), (.690, .376), (.730, .317), (.748, .284),
         (.766, .258), (.80, .243), (.86, .238), (.95, .236), (.95, .1), (0, .1)]
SLOT = [(3.553, .832, .648), (3.537, .845, .620), (3.505, .860, .560), (3.480, .869, .505), (3.467, .862, .450), (3.482, .848, .408), (3.512, .838, .385)]
GLASS = [(.582, .966), (.942, .970), (1.227, .990), (1.736, 1.001), (2.243, 1.021), (2.629, 1.041), (2.777, 1.054), (2.900, 1.068),
         (3.040, 1.094), (3.036, 1.106), (2.985, 1.141), (2.890, 1.191), (2.783, 1.243), (2.652, 1.299), (2.470, 1.347), (2.201, 1.380), (1.928, 1.390),
         (1.743, 1.383), (1.558, 1.357), (1.371, 1.315), (1.182, 1.261), (.992, 1.192), (.850, 1.128), (.663, 1.033)]
ROOF = [(.215, 0), (.232, .25), (.330, .50), (.415, .655), (.480, .712), (.80, .670), (1.27, .608), (1.80, .588), (2.30, .584), (2.60, .597),
        (2.95, .600), (3.20, .611), (3.315, .616), (3.400, .606), (3.500, .50), (3.580, .30), (3.597, 0)]  # runs on under the trunk lid


def both(half):
    return outline(full(half), .0)


def side(s, pts, d=.0004):
    return [tuple(uncut.at(90, s, x, z, d)) for x, z in pts]


def shell():
    body = Shell(*shape.body().mesh())
    ahead, behind = (lambda p: p[:, 0] < -.20), (lambda p: p[:, 0] > 3.1)
    for s in SIDES:
        socket = body.take(LAMP_VIEW, s, soften(LAMP_CUT), ahead, -.25)
        socket.recess('Lamp socket', black, dark, .060, .5)
        socket.panel('Lamp cover', lens, -.002)
        intake = body.take(0, s, soften(INTAKE, .006), ahead, -.2)
        intake.recess('Corner intake', paint, dark, .070, .9)
    body.take(0, 1, both(MOUTH), ahead).recess('Mouth', black, dark, .11, 1)
    body.take(0, 1, both(CHIN), ahead, -.3).inset('Chin', black, black, .006)
    for s in SIDES:
        body.take(TAIL_VIEW, s, outline(seen(TAIL, TAIL_VIEW, s)*(1, 1), 0), lambda p, s=s: (p[:, 0] > 3.1) & (p[:, 1]*s > -.004), -.3).recess(
            'Tail band', black, black, .030, .6)
    body.take(180, 1, both(UNDER), behind, -.3).recess('Rear valance', black, dark, .10, 1)
    for s in SIDES:
        body.take(90, s, outline(VENT, .08)).recess('Fender vent', black, black, .020, .5)
        body.take(90, s, outline(SKIRT, .05)).inset('Sill', trim, black, .008)
    wheel_wells(uncut, shape.AXLES, .338, .378, paint, dark, floor=.22)
    for a, b, h in ((.40, 2.52, .165), (-.80, -.40, .21), (3.32, 3.60, .25)):
        surface('Undertray', [[(x, y, h) for y in seq(-.56, .56, 6)] for x in (a, b)], dark)
    body.emit('Body', paint)

    cab = cabin_shell(shape.cabin())
    top = cab.take('top', 1, twin(ROOF))
    top.inset('Glass roof', glass, dark, .003)
    inner = shrink(soften(GLASS, .012), .015)
    front = clip(inner, (1.700, .9), (1.700, 1.5))
    rear = clip(clip(inner, (1.800, 1.5), (1.800, .9)), (2.640, .9), (2.455, 1.5))
    quarter = clip(inner, (2.500, 1.5), (2.685, .9))
    for s in SIDES:
        for name, poly in (('Front glass', front), ('Rear glass', rear), ('Quarter glass', quarter)):
            cab.take(90, s, outline(poly, 0)).inset(name, glass, black, .0045)
        cab.take(90, s, soften(GLASS, .010)).inset('Window frame', black, black, .002)
    cab.emit('Cabin', paint)


def details():
    top = lambda x, y, d=.0004: tuple(uncut.at('top', 1, x, y, d))
    for s in SIDES:
        line('Hood gap', [tuple(uncut.at(LAMP_VIEW, s, *p, .0004)) for p in spline(seen([(-.322, .751, .810), (-.250, .765, .845), (-.165, .775, .872),
             (-.02, .810, .893), (.093, .832, .905), (.262, .851, .915), (.46, .856, .926), (.60, .850, .938)], LAMP_VIEW), .010)], .0014, dark)
        line('Bumper gap', side(s, spline([(-.442, .650), (-.400, .655), (-.352, .664)])), .0013, dark)
        front = [(.578, .955), (.566, .915), (.561, .852), (.565, .778), (.569, .690), (.570, .594), (.572, .428), (.576, .240)]
        line('Door gap', side(s, spline(front)), .0018, dark)
        line('Door gap', side(s, spline([(1.722, .985), (1.708, .940), (1.697, .884), (1.694, .665), (1.690, .440), (1.688, .285)])), .0018, dark)
        line('Door gap', side(s, spline([(2.745, 1.015), (2.792, .975), (2.800, .945), (2.760, .888), (2.640, .765), (2.535, .655), (2.470, .520), (2.420, .420),
                                         (2.375, .345), (2.317, .287), (2.242, .252), (2.119, .235), (2.04, .240)])), .0018, dark)
        for x0, z0, x1, z1 in ((1.412, .862, 1.625, .860), (2.462, .893, 2.672, .902)):
            c, h = np.array(((x0+x1)/2, (z0+z1)/2)), np.array(((x1-x0)/2, .0165))
            ring = lambda k, d: side(s, [c+h*(np.sign(cos(a))*abs(cos(a))**.22, np.sign(sin(a))*abs(sin(a))**.45)*np.array((k if k < 1 else 1, k)) +
                                         (0, (z1-z0)/(x1-x0)*cos(a)*h[0]) for a in seq(0, 2*pi, 56, endpoint=False)], d)
            line('Handle gap', ring(1, .0003), .0014, dark, True)
            surface('Handle', [ring(.97, .0002), ring(.93, .0022), ring(.5, .0026), ring(.01, .0026)], paint, True)
        line('Trunk gap', [tuple(uncut.at(180, s, y, z, .0004)) for y, z in spline([(.609, .800), (.603, .760), (.592, .720), (.562, .656), (.540, .624),
             (.507, .605), (.433, .595), (.342, .594), (.168, .600), (0, .604)], .006)], .0016, dark)
        line('Deck gap', [tuple(uncut.at('top', s, x, y, .0004)) for x, y in spline([(3.36, .640), (3.45, .632), (3.56, .618), (3.602, .610)])], .0015, dark)
        for y, z in ((.565, .585),):
            line('Front sensor', [tuple(uncut.at(0, s, y+.0075*cos(a), z+.0085*sin(a), .0003)) for a in seq(0, 2*pi, 24, endpoint=False)], .0008, dark, True)
        line('Rear sensor', [tuple(uncut.at(180, s, .640+.010*cos(a), .575+.010*sin(a), .0003)) for a in seq(0, 2*pi, 24, endpoint=False)], .0008, dark, True)
        # Slot of the rear corner.
        path = spline(seen(SLOT, (120, 0), s), .006)
        t = np.gradient(path, axis=0)
        n = np.stack([-t[:, 1], t[:, 0]], 1)/np.linalg.norm(t, axis=1)[:, None]
        put = lambda p, d: tuple(uncut.at((120, 0), s, *p, d))
        n *= np.sign(put(path[len(path)//2]+n[len(path)//2]*.01, 0)[0]-put(path[len(path)//2], 0)[0])  # towards the rear
        width = .029*np.sin(np.linspace(.12, pi-.06, len(path)))**.7
        surface('Corner slot', [[put(p+q*(w*k+.002), .0008) for k in (0, .33, .67, 1)] for p, q, w in zip(path, n, width)], dark)
        line('Corner slot lip', [put(p+q*(w+.002), .0008) for p, q, w in zip(path, n, width)], .0016, black)
        for k in range(4, len(path)-3, 2):
            p, q, w = path[k], n[k], width[k]
            line('Corner slot rib', [put(p+q*(w*h+.002), .0016) for h in (.1, .5, .9)], .0010, black)
        # Blade inside the fender vent.
        put = lambda x, z, d: tuple(uncut.at(90, s, x, z, d))
        surface('Vent blade', [[put(x-.030, z-.026, -.018), put(x-.004, z-.004, -.002), put(x, z, -.001), put(x+.004, z+.003, -.004), put(x+.010, z+.012, -.018)]
                               for x, z in spline([(.452, .774), (.405, .742), (.430, .708), (.505, .650)], .006)], satin)
        # Skirt blade with its three facets.
        rows = []
        for x in seq(.40, 2.36, 90):
            z = pchip([(.40, .200), (1.2, .205), (1.75, .206), (2.0, .200), (2.36, .186)])(x)
            y = float(abs(uncut.at(90, s, x, z)[1]))+.012*smooth(.40, .7, x)*smooth(2.36, 2.1, x)-.006
            rows.append([(x, s*(y-.03), z+.018), (x, s*(y-.002), z+.006), (x, s*y, z), (x, s*(y-.004), z-.022), (x, s*(y-.03), z-.034)])
        surface('Skirt blade', rows, black)
        for x in (1.60, 1.735, 1.87):
            tri = [(x, .214), (x+.115, .214), (x+.075, .262), (x+.050, .262)]
            surface('Skirt facet', [[put(*p, -.007) for p in tri], [put(x+.080, .222, .012), put(x+.105, .216, .012), put(x+.078, .256, .002), put(x+.070, .258, .002)]],
                    satin, True)
    line('Fuel door', side(1, [(3.122+.086*cos(a), .842+.083*sin(a)) for a in seq(0, 2*pi, 72, endpoint=False)]), .0014, dark, True)
    line('Hood edge', [tuple(uncut.at(0, 1, y, z, .0006, .5)) for y, z in spline([(-.345, .668), (-.18, .672), (0, .673), (.18, .672), (.345, .668)])], .0016, dark)
    # Shield laid by arc length on the nose.
    zs = seq(.52, .672, 160)
    pts = np.array([uncut.at(0, 1, 0, z) for z in zs])
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    middle = float(np.interp(.605, zs, arc))
    shield('Front shield', lambda y, v, d: tuple(uncut.at(0, 1, y, float(np.interp(middle+v, arc, zs)), d)), (0, 0), .092, -1, black,
           badge_front, steel, .0015)
    # Glass roof joints and wipers.
    on = lambda x, y, d=0: tuple(cover.at('top', 1, x, y, d))
    for x0, bow in ((1.170, .085), (2.545, -.075)):
        w = .598 if x0 < 2 else .536
        line('Roof joint', [on(x0+bow*(y/w)**2, y, -.0025) for y in seq(-w, w, 60)], .0022, dark)
        surface('Roof band', [[on(x0+bow*(y/w)**2+h, y, -.0024) for h in ((-.05, 0) if x0 < 2 else (0, .05))] for y in seq(-w, w, 60)], black)
    line('Antenna base', [on(2.44, y, .004) for y in (-.02, .02)], .004, black)
    for a, b in (((.275, -.38), (.330, .30)), ((.300, .16), (.445, .60))):
        a, b = np.array(a), np.array(b)
        line('Wiper', [on(*(a+(b-a)*k), .010) for k in seq(0, 1, 24)], .0048, black)
        line('Wiper arm', [on(a[0]-.035, a[1]+.05, .006), on(*((a+b)/2-(.016, 0)), .020), on(b[0]-.006, b[1]-.12, .016)], .0066, black)


def lamps():
    for s in SIDES:
        flat = seen(LAMP, LAMP_VIEW, s)
        at = lambda p, d=0: tuple(uncut.at(LAMP_VIEW, s, p[0], p[1], d, .9))
        def strip(name, pts, half, depth, mat, bed=.010):
            path = spline(pts, .006)
            t = np.gradient(path, axis=0)
            n = np.stack([-t[:, 1], t[:, 0]], 1)/np.linalg.norm(t, axis=1)[:, None]
            surface(name, [[at(p+q*a*half, depth+d) for a, d in ((-1.1, -.006), (-1, 0), (0, .0016), (1, 0), (1.1, -.006))] for p, q in zip(path, n)], mat)
            surface(name+' bed', [[at(p+q*a*(half+bed), depth+d) for a, d in ((-1, -.004), (-half/(half+bed)*1.1, -.007), (half/(half+bed)*1.1, -.007), (1, -.004))]
                                  for p, q in zip(path, n)], smoke)
        mid = lambda i, j, k=.5: flat[i]*(1-k)+flat[j]*k
        # Lower blade and slanted corner.
        arm = [mid(17, 18), mid(16, 20, .55), mid(15, 21), mid(14, 22), mid(13, 23), mid(12, 24), mid(11, 25, .55)]
        strip('Daytime arm', arm, .0034, -.010, drl, .007)
        for k in seq(.08, .92, 7):
            a, b = flat[12]*(1-k)+flat[10]*k, flat[24]*(1-k)+(flat[25]+(flat[8]-flat[25])*.35)*k
            c = b+(0, -.012)
            line('Corner rib', [at(a+(c-a)*h, -.012-.010*h) for h in seq(.22, .85, 8)], .0026, satin)
        # Bright double line at the foot of the main lamp.
        foot = [flat[29]*.6+flat[1]*.4, flat[28]*.86+flat[3]*.14, flat[27]*.86+flat[5]*.14, flat[26]*.86+flat[6]*.14, flat[25]*.88+flat[8]*.12]
        strip('Daytime line', foot, .0030, -.012, drl, .006)
        # Smoked tray with three projector modules.
        tray = [flat[28]*.72+flat[3]*.28, flat[4]*.70+flat[27]*.30, flat[5]*.72+flat[27]*.28, flat[6]*.74+flat[26]*.26, flat[7]*.70+flat[26]*.30,
                flat[8]*.60+flat[25]*.40, flat[25]*.72+flat[8]*.28, flat[26]*.72+flat[6]*.28, flat[27]*.72+flat[5]*.28]
        c = np.mean(tray, 0)
        ring = lambda k, d: [at(c+(p-c)*k, d) for p in outline(tray, .15)]
        surface('Lamp tray', [ring(1.02, -.022), ring(1, -.018), ring(.95, -.034), ring(.5, -.038), ring(.01, -.038)], smoke, True)
        run = spline([flat[27]*.56+flat[4]*.44, flat[26]*.55+flat[6]*.45, flat[25]*.62+flat[8]*.38], .004)
        for k, w in ((.16, .021), (.50, .023), (.82, .020)):
            p = run[int(k*(len(run)-1))]
            loop = lambda m, d: [at(p+(w*m*np.sign(cos(a))*abs(cos(a))**.4, w*.52*m*np.sign(sin(a))*abs(sin(a))**.5), d) for a in seq(0, 2*pi, 36, endpoint=False)]
            surface('Projector frame', [loop(1.35, -.034), loop(1.28, -.016), loop(1.14, -.016), loop(1.02, -.026)], black, True)
            surface('Projector rim', [loop(1.05, -.024), loop(1.02, -.021), loop(.97, -.024)], chrome, True)
            surface('Projector lens', [loop(.98, -.025), loop(.7, -.020), loop(.35, -.018), loop(.01, -.0175)], projector, True)
        brow = [flat[i]*.93+flat[j]*.07 for i, j in ((3, 28), (4, 27), (5, 27), (6, 26), (7, 26), (8, 25))]
        strip('Turn strip', brow, .0022, -.013, turn[s], .004)
        out = np.array(at(run[len(run)//2], .03))
        beam('Low beam '+NAME[s], (out[0]-.03, out[1], out[2]), (-1, s*.03, -.075), {'low': 130}, 92)
        beam('High beam '+NAME[s], (out[0]-.03, out[1], out[2]+.005), (-1, 0, -.012), {'high': 420}, 26)


def front_end():
    face = lambda y, z, d=0: tuple(uncut.at(0, 1, y, z, d, 1))
    # Curved slats of the corner intakes: they fall along the inner edge and run outwards.
    for s in SIDES:
        put = lambda y, z, d=0: tuple(uncut.at(0, s, y, z, d, 1))
        low = np.array([(.486, .437), (.560, .402), (.640, .358), (.717, .323), (.790, .325)])
        high = np.array([(.612, .546), (.655, .500), (.690, .455), (.735, .405), (.775, .350)])
        rise = np.array([(.486, .437), (.557, .543)])
        for j, k in enumerate(seq(.02, .84, 8)):
            corner = low[0]+(np.array((.640, .470))-low[0])*k
            start_ = np.array((.545, .535))+(np.array((.650, .530))-(.545, .535))*k
            end = low[-1]+(high[-1]-low[-1])*k*.9
            mid = low[2]+(high[2]-low[2])*k*.80
            path = outline([start_, corner, mid, end], 0, .006, False)
            k_ = np.exp(-.5*((np.arange(len(path))[:, None]-np.arange(len(path)))/4.)**2)
            path = k_@path/k_.sum(1)[:, None]
            deep = -.010-.030*k
            surface('Intake slat', [[put(y, z-.0075, deep-.030), put(y, z-.0055, deep-.002), put(y, z-.003, deep), put(y, z, deep-.002), put(y, z+.0015, deep-.030)]
                                    for y, z in path], black if j % 2 == 0 else satin)
        lip = soften(INTAKE, .006)
        surface('Intake rim', [[put(y, z, d) for d in (.0008, -.010)] for y, z in np.r_[lip, lip[:1]]], black)
        fin = [(-.02, .355), (-.055, .30), (-.070, .245), (.06, .245), (.06, .345)]
        x0 = put(.19, .30)[0]
        slab('Mouth fin', outline(fin, .12, .02), lambda x, z, t: (x0+.045+x, s*(.19+t+.10*(.3-z)), z), .010, satin)
        ear = [(.470, .324), (.530, .282), (.560, .250), (.600, .236), (.545, .236), (.500, .262), (.452, .300)]
        slab('Mouth ear', outline(ear, .2, .012), lambda y, z, t: tuple(np.array(put(y, z, -.012))+(t, 0, 0)), .012, satin)
    for z in (.268, .291, .314, .337):
        width = .455 if z < .32 else .40
        surface('Mouth bar', [[face(y, z+h, d) for h, d in ((-.006, -.075), (-.0045, -.036), (0, -.032), (.0045, -.036), (.006, -.075))] for y in seq(-width, width, 60)], trim)
    # Lower lip.
    rows = []
    for y in seq(-.70, .70, 160):
        x = face(y, .236)[0]+.060*smooth(.42, .70, abs(y))**2
        z, w = .222, 1-smooth(.52, .68, abs(y))  # its ends hide under the corner
        rows.append([(x+.020+.12*w, y, z-.004+.014*w), (x+.004, y, z-.004+.012*w), (x-.014, y, z), (x-.010, y, z-.008), (x+.14, y, z-.022)])
    surface('Front lip', rows, black)
    camera = [face(.010*cos(a), .520+.008*sin(a), .001) for a in seq(0, 2*pi, 24, endpoint=False)]
    line('Camera', camera, .0025, black, True)
    # Name plate on the bumper.
    px = face(0, .430)[0]-.004
    slab('Front plate', outline([(-.258, .374), (.258, .374), (.258, .486), (-.258, .486)], .04), lambda y, z, t: (px+t, y, z), .012, black, .003)
    nameplate(spec['name'], lambda y, z, d: (px-.0065-d, y, z), (0, .430), (.360, .070), letters, .0005, mirror=-1)


def tail_end():
    top = pchip([(0, .919), (.163, .915), (.332, .918), (.515, .921), (.609, .922), (.697, .920), (.765, .911), (.843, .890)])
    low = pchip([(0, .868), (.164, .865), (.282, .856), (.381, .844), (.499, .823), (.595, .806), (.665, .806), (.738, .812), (.792, .826), (.825, .845), (.843, .887)])
    # Points of the band are found from the corner, where neither the centre nor the tip is grazing.
    depth = pchip(np.r_[TAIL[:8, 1:2].T, TAIL[:8, 0:1].T].T)

    def back(s, y, z, d=0):
        side_ = s if y >= 0 else -s
        a = abs(y)
        return tuple(uncut.at(TAIL_VIEW, side_, *seen([(depth(a), a, z)], TAIL_VIEW, side_)[0], d, .75))

    guide = pchip([(0, .892), (.30, .890), (.60, .889), (.72, .887), (.800, .880)])
    for s in SIDES:
        ys = np.r_[seq(.0, .60, 60, endpoint=False), seq(.60, .800, 44)]
        surface('Light guide', [[back(s, y, guide(y)+h, d) for h, d in ((-.0050, -.024), (-.0040, -.012), (0, -.010), (.0040, -.012), (.0050, -.024))] for y in ys], tail[s])
        surface('Guide bed', [[back(s, y, guide(y)+h, d) for h, d in ((-.012, -.016), (-.0055, -.022), (.0055, -.022), (.012, -.016))] for y in ys], smoke)
        surface('Lamp inner', [[back(s, y, low(y)+(top(y)-low(y))*k, -.022) for k in (.03, .3, .6, .97)] for y in np.r_[ys, seq(.802, .832, 8)]], black)
        # Field of small lights that follows the shape of the lens.
        for y in np.arange(.300, .826, .0125):
            for j, z in enumerate(np.arange(.806, .915, .0085)):
                yy = y+.006*(j % 2)
                if low(yy)+.006 < z < top(yy)-.005 and abs(z-guide(yy)) > .012 and not (.60 < yy < .614):
                    c = np.array(back(s, yy, z, -.0195))
                    n = uncut.hit(180, s, yy, z)[1]
                    u = np.cross((0, 0, 1.), n)
                    u /= np.linalg.norm(u)
                    v = np.cross(n, u)
                    ring = [tuple(c+u*.0040*cos(a)+v*.0021*sin(a)) for a in seq(0, 2*pi, 8, endpoint=False)]
                    mesh('Light dot', ring, [tuple(range(8))], dots[s], False)
        surface('Reverse lamp', [[back(s, y, .846+h, -.0175) for h in (-.0025, .0025)] for y in seq(.640, .700, 12)], reverse)
        surface('Turn strip', [[back(s, y, low(y)+.008+h, -.0175) for h in (-.002, .002)] for y in seq(.625, .730, 24)], turn[s])
        line('Lamp joint', [back(s, .607, z, -.001) for z in seq(.800, .913, 14)], .0018, dark)
    # One lens over the whole band.
    ys = np.r_[seq(-.838, -.60, 56, endpoint=False), seq(-.60, .60, 120, endpoint=False), seq(.60, .838, 56)]
    surface('Tail lens', [[back(1, y, low(abs(y))+(top(abs(y))-low(abs(y)))*k, -.003) for k in seq(.0, 1, 7)] for y in ys], lens, reverse=True)
    surface('Shield bed', [[tuple(uncut.at(180, 1, y, z, -.0025, 1)) for y in (-.034, 0, .034)] for z in (.868, .893, .918)], black)
    shield('Rear shield', lambda y, z, d: tuple(uncut.at(180, 1, y, z, d-.001, 1)), (0, .8935), .064, 1, black, badge_rear, steel, .002)
    # Plate in the valance, as on the car.
    px = back(1, .24, .42)[0]+.012
    slab('Plate', outline([(-.262, .352), (.262, .352), (.262, .474), (-.262, .474)], .04), lambda y, z, t: (px+t, y, z), .014, black, .003)
    nameplate(spec['name'], lambda y, z, d: (px+.0075+d, y, z), (0, .413), (.360, .070), letters, .0005)
    slab('Release', outline([(-.030, .556), (.030, .556), (.024, .578), (-.024, .578)], .2), lambda y, z, t: tuple(np.array(back(1, y, z, .0002))+(t, 0, 0)), .002, paint)


def diffuser():
    x = lambda y: uncut.at(180, 1, y, .40, 0)[0]
    for s in SIDES:
        edge = outline(UNDER[:10], .12, .010, False)
        surface('Valance rim', [[tuple(uncut.at(180, s, y, z-h, d, 1)) for h, d in ((0, .001), (.007, .002), (.020, -.004), (.022, -.05))] for y, z in edge], black)
        for a, b, mat in ((.385, .532, ruby), (.268, .380, reverse)):
            surface('Rear reflector', [[tuple(uncut.at(180, s, y, z, d, 1)) for z, d in ((.460, -.03), (.462, -.011), (.482, -.011), (.484, -.03))] for y in seq(a, b, 24)], mat)
        for y in (.115, .345, .455, .565):
            top_ = .455 if y > .3 else .345
            prof = [(-.16, top_), (-.028, top_), (.012, top_-.030), (.030, .290), (.014, .222), (-.03, .196), (-.22, .190)]
            x0 = x(y)
            slab('Diffuser fin', outline(prof, .20, .015), lambda u, z, t: (x0+u, s*(y+t+.05*(.4-z)), z), .009, trim, .003)
    rows = []
    for y in seq(-.66, .66, 120):
        x0 = x(min(abs(y), .62))-.050*smooth(.40, .66, abs(y))
        lift = .030*smooth(.45, .66, abs(y))
        rows.append([(x0-.30, y, .200), (x0-.03, y, .218+lift), (x0-.006, y, .224+lift), (x0-.003, y, .232+lift), (x0-.014, y, .238+lift), (x0-.12, y, .242+lift)])
    surface('Diffuser blade', rows, trim)
    surface('Diffuser step', [[tuple(uncut.at(180, 1, y, z, d, 1)) for z, d in ((.500, -.06), (.490, -.030), (.350, -.036), (.330, -.09))] for y in seq(-.56, .56, 80)], trim)


def mirrors():
    for s in SIDES:
        wide = pchip([(0, .070), (.10, .098), (.35, .113), (.70, .100), (.90, .068), (1, .006)])
        tall = pchip([(0, .058), (.10, .073), (.35, .077), (.70, .062), (.90, .039), (1, .003)])
        cx = pchip([(0, .770), (.5, .785), (1, .835)])
        cz = pchip([(0, 1.052), (.5, 1.052), (1, 1.040)])
        rows = []
        for t in seq(0, 1, 44):
            ring = []
            for a in seq(0, 2*pi, 56, endpoint=False):
                c, d = cos(a), sin(a)
                ring.append((cx(t)+wide(t)*np.sign(c)*abs(c)**(.40 if c > 0 else 1.0)*(.62 if c > 0 else 1.05), s*(.885+.195*t),
                             cz(t)+tall(t)*np.sign(d)*abs(d)**.80))
            rows.append(ring)
        cap = [i for i in range(57) if True]
        order = sorted((i for i in range(56) if sin(2*pi*i/56) > -.50), key=lambda i: (i-42) % 56)
        surface('Mirror cap', [[tuple(np.mean(rows[0], 0))]*len(order)]+[[r[i] for i in order] for r in rows], paint)
        lower = [i for i in range(56) if sin(2*pi*i/56) <= -.40]
        surface('Mirror base', [[tuple(np.mean(rows[0], 0))]*len(lower)]+[[r[i] for i in lower] for r in rows], black)
        surface('Mirror glass', [[(cx(t)+wide(t)*.62+.0015, s*(.885+.195*t), cz(t)+tall(t)*.78*k) for k in seq(-1, 1, 7)] for t in seq(.08, .88, 16)], steel)
        front = lambda t, k: (cx(t)-wide(t)*1.05*np.sqrt(max(0, 1-k*k))-.0012, s*(.885+.195*t), cz(t)+tall(t)*k)
        surface('Mirror indicator', [[front(t, k) for k in (-.44, -.36, -.26, -.18)] for t in seq(.42, .90, 24)], black)
        surface('Turn strip', [[tuple(np.array(front(t, k))-(.0008, 0, 0)) for k in (-.33, -.29)] for t in seq(.46, .86, 20)], turn[s])
        foot = spline([(.745, .770, .960), (.752, .830, .975), (.768, .885, .990), (.780, .930, 1.000)])*(1, s, 1)
        bar('Mirror stalk', foot, (.052, .012), black, (1, 0, 0), .8, seq(1.2, .85, len(foot)))
        sail = [(.590, .975), (.760, .975), (.760, 1.045), (.735, 1.050)]
        surface('Mirror sail', [[tuple(cover.at(90, s, x, z, .001)) for x, z in sail], [tuple(cover.at(90, s, x, z, .0025)) for x, z in sail]], black, True)


def wheel(i, s):
    end = 'front' if i == 0 else 'rear'
    mats = dict(rubber=rubber, wheel=wheel_black, disc=iron, trim=trim, dark=dark)
    w = Wheel(shape.AXLES[i], dims[end+'_track']/2, s, spec['estimated_m'][end+'_wheel_radius'], .235, .2413, mats)
    w.tyre()
    w.barrel(wheel_black)
    w.brake(.176, caliper, i == 1, .105)
    f0 = w.w-.010
    face = lambda r: f0-.022*(1-min(1, r/.23))**1.4
    deg = pi/180
    k = .00237
    turn_ = lambda p, a: (p[0]*cos(a)+p[1]*sin(a), -p[0]*sin(a)+p[1]*cos(a))
    # Blade drawn once from the photograph (X to the right, Y up) and repeated five times.
    blade = np.array([(-1, 17), (-9.5, 60), (-9, 66), (-3, 72), (6, 73), (62, 73), (68, 71), (80, 57), (92, 37), (96, 30), (90, 28), (66, 22)])*k
    web = np.array([(-16, 14), (-26, 62), (-22, 80), (-8, 88), (60, 88), (84, 62), (98, 32), (96, 22), (66, 12), (62, 24), (88, 34), (62, 66), (2, 66), (6, 14)])*k
    plug = np.array([(64, 68), (90, 34), (66, 25), (58, 36), (40, 56), (22, 68)])*k
    for j in range(5):
        a = 72*j*deg
        rot = lambda pts: np.array([turn_(p, a) for p in pts])
        path = outline(blade, 0, .004, False)
        m = np.exp(-.5*((np.arange(len(path))[:, None]-np.arange(len(path)))/1.3)**2)
        path = m@path/m.sum(1)[:, None]
        half = np.interp(seq(0, 1, len(path)), (0, .28, .36, .75, .88, 1), (.0062, .0080, .0056, .0054, .0078, .0088))
        w.spoke('Spoke line', rot(path), half, face, machined, wheel_black, .040)
        # Dark body behind the bright line.
        for a0, a1 in ((0, 5), (5, 11)):
            part = outline(blade[a0:a1+1], 0, .006, False)
            t = np.gradient(part, axis=0)
            n = np.stack([-t[:, 1], t[:, 0]], 1)/np.linalg.norm(t, axis=1)[:, None]
            w.spoke('Spoke body', rot(part+n*.012), .0135, lambda r: face(r)-.004, wheel_black, wheel_black, .040)
        w.plate('Aero plug', [tuple(p) for p in rot(plug)], lambda r: face(r)-.016, wheel_black, .010)
        c0, c1 = plug[0], plug[5]
        for h in seq(.10, .92, 9):
            p, q = plug[1]*(1-h)+plug[0]*h, plug[2]*(1-h)+(plug[4]*.6+plug[5]*.4)*h
            w.spoke('Aero rib', rot(outline([p, q], 0, .01, False)), .0016, lambda r: face(r)-.0135, wheel_black, wheel_black, .006)
        arc = np.array([(cos(b), sin(b)) for b in seq(92*deg, 58*deg, 26)])*.2435
        w.spoke('Rim arc', rot(arc), .0046, lambda r: f0+.002, machined, wheel_black, .02)
    w.hub(face(.03)-.002, .050, black, 5, wheel_black, steel, .0300)


uncut = Shell(*shape.body().mesh())
cover = cabin_shell(shape.cabin())
group('Body', shell)
group('Details', details)
group('Lamps', lamps)
group('Front end', front_end)
group('Tail', tail_end)
group('Diffuser', diffuser)
group('Mirrors', mirrors)
for axle in range(2):
    for sign in SIDES:
        group(('Front ' if axle == 0 else 'Rear ')+NAME[sign], wheel, axle, sign)
finish(spec, VEHICLE, 'Seal-2022.blend')
