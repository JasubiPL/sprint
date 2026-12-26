"""VYD Yangwang U9, based on the 2024 Yangwang U9. Metres, front axle at X = 0, nose towards -X."""
import sys
from math import cos, pi, sin
from pathlib import Path

import numpy as np

VEHICLE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(VEHICLE.parents[3]/'tools/blender/shared'), str(Path(__file__).parent)]
from kit import (NAME, SIDES, Shell, Wheel, bar, beam, bpy, cabin_shell, clear_lens, finish, group, lamp, line, material, mesh, outline, seen, seq, slab,
                 spline, start, surface, switches, twin, warp,
                 weave, wheel_wells)
from badge import shield
from plate import nameplate
from skin import full, honeycomb
from loft import pchip, smooth
import surface as shape

spec = start(VEHICLE)
dims = spec['dimensions_m']
paint = material('Periwinkle silver | clear coat', (.145, .195, .37), .28, .25, 1)
black = material('Piano black', (.006, .007, .009), .16, 0, .6)
glass = material('Privacy glass | opaque', (.003, .005, .008), .05)
rubber = material('Soft compound', (.018, .019, .021), .7)
dark = material('Recess', (.0012, .0013, .0016), .9)
trim = material('Graphite aero', (.011, .0115, .0125), .38, 0, .3)
carbon = material('Carbon lacquer', (.016, .017, .019), .30, .1, .9)
weave(carbon)
grille = material('Grille satin', (.020, .021, .023), .42, .2)
steel = material('Machined aluminium', (.62, .63, .65), .24, 1)
machined = material('Machined rim', (.80, .80, .81), .36, .85, .4)
wheel_black = material('Wheel black', (.010, .0105, .012), .24, .3, .5)
ceramic = material('Carbon ceramic', (.13, .125, .12), .42, .6)
caliper = material('Caliper', (.55, .006, .006), .3, .05, .6)
letters = material('Plate letters', (.80, .81, .82), .35, 0, .3)
chrome = material('Lamp chrome', (.80, .81, .82), .14, 1)
smoke = material('Lamp smoked chrome', (.085, .09, .10), .20, .85, .6)
grey = material('Air blade grey', (.17, .18, .20), .34, .3, .6)
switches()
drl = lamp(material('White LED', (.93, .95, 1), .18, 0, .6), {'drl': 4.5}, (.80, .91, 1))
fins = lamp(material('Light fins', (.40, .44, .50), .14, .8, .8), {'drl': .06}, (.80, .91, 1))
projector = lamp(material('Projector lens', (.05, .06, .075), .04, .2, 1), {'low': 12, 'high': 50}, (.84, .92, 1))
ruby = lamp(material('Reflector ruby', (.30, .003, .003), .14, 0, 1), {'tail': .05, 'brake': .5}, (1, .012, .004))
reverse = lamp(material('Reverse lens', (.22, .23, .24), .12, .5, 1), {'reverse': 9}, (1, .97, .92))
tail = {s: lamp(material('Light guide '+NAME[s], (.36, .003, .002), .2, .1, .5), {'tail': 1.7, 'brake': 14}, (1, .010, .004))
        for s in SIDES}
turn = {s: lamp(material('Turn signal '+NAME[s], (.09, .030, .006), .16, 0, .9), {'turn_'+NAME[s]: 5}, (1, .2, .006)) for s in SIDES}
badge_front = lamp(material('Badge light front', (.78, .80, .82), .25, 0, .3), {'badge': 3}, (.86, .93, 1))
badge_rear = lamp(material('Badge light rear', (.78, .76, .75), .25, 0, .3), {'badge': 3.2}, (1, .02, .008))
lens = clear_lens()

# Outlines traced on photographs with solved cameras and projected on the body.
LAMP = [(-.414, .545), (-.233, .592), (-.112, .630), (-.025, .662), (.054, .691), (.137, .720), (.236, .748), (.309, .762), (.372, .760),
        (.398, .738), (.374, .680), (.352, .604), (.327, .529), (.293, .467), (.260, .420), (.220, .392), (.155, .368), (.027, .352),
        (-.099, .343), (-.174, .339), (-.229, .355), (-.275, .373), (-.212, .397), (-.135, .421), (-.046, .448), (.073, .481),
        (.146, .516), (.187, .558), (.202, .589), (.190, .605), (.158, .606), (-.003, .589), (-.125, .577), (-.236, .562), (-.312, .550)]
# The same corners on the body, to cut the lamp from a higher view where no edge is grazing.
LAMP_BODY = [(-1.039, .331, .544), (-.860, .414, .590), (-.752, .492, .628), (-.690, .575, .667), (-.645, .643, .699), (-.592, .728, .731),
             (-.548, .795, .752), (-.500, .855, .762), (-.463, .881, .757), (-.451, .904, .738), (-.505, .908, .680), (-.542, .914, .604),
             (-.580, .913, .529), (-.621, .903, .467), (-.650, .884, .418), (-.678, .856, .392), (-.707, .795, .368), (-.803, .709, .354),
             (-.898, .624, .346), (-.948, .568, .342), (-.982, .525, .357), (-1.012, .482, .373), (-.977, .543, .397), (-.934, .607, .421),
             (-.876, .674, .448), (-.777, .748, .481), (-.724, .798, .516), (-.694, .826, .558), (-.678, .831, .589), (-.682, .819, .604),
             (-.699, .794, .605), (-.815, .680, .589), (-.892, .586, .577), (-.944, .484, .560), (-.972, .409, .548)]
LAMP_VIEW = (28, 22)
LAMP_CUT = seen(LAMP_BODY, LAMP_VIEW)
LAMP_MAP = warp(LAMP, LAMP_CUT)
MOUTH = [(0, .434), (.173, .434), (.280, .428), (.348, .409), (.404, .374), (.467, .327), (.505, .299), (.505, .20), (0, .20)]
CURTAIN = [(.712, .345), (.745, .359), (.822, .361), (.905, .352), (.945, .30), (.945, .20), (.690, .20), (.695, .30)]
STRIP = [(.524, .612), (.545, .626), (.792, .638), (1.42, .664), (1.868, .683), (2.403, .708), (2.665, .718), (2.665, .702), (2.403, .690),
         (1.868, .667), (1.42, .648), (.792, .624), (.545, .610)]
STRIP_REAR = [(3.05, .738), (3.05, .754), (3.45, .778), (3.45, .760)]
CARBON = [(1.868, .667), (1.719, .661), (1.669, .568), (1.582, .442), (1.506, .368), (1.418, .332), (1.216, .291), (.911, .250), (.62, .232),
          (.36, .215), (.36, .10), (2.56, .10), (2.56, .300), (2.35, .290), (2.29, .268), (2.226, .268), (1.918, .294), (1.694, .309),
          (1.661, .323), (1.656, .345)]
SCOOP = [(2.022, .672), (1.872, .664), (1.662, .345), (1.668, .324), (1.700, .312), (1.918, .297), (2.226, .271), (2.311, .302)]
DOOR = [(.797, .622), (1.42, .646), (1.712, .656), (1.660, .566), (1.573, .440), (1.498, .374), (1.412, .340), (1.216, .299), (.911, .259),
        (.655, .238)]
BAND = [(0, .922), (.396, .920), (.654, .909), (.880, .888), (.908, .870), (.918, .770), (.881, .741), (.664, .755), (.396, .771), (0, .780)]
APRON = [(0, .790), (.396, .781), (.664, .765), (.880, .748), (.818, .702), (.651, .686), (.495, .670), (.397, .658), (.355, .643),
         (.327, .611), (.322, .558), (.322, .30), (0, .30)]
UNDER = [(.322, .557), (.515, .526), (.70, .487), (.86, .425), (.975, .365), (1.03, .28), (1.03, .10), (.322, .10)]
FUEL = [(2.669, .954), (2.521, .957), (2.439, .908), (2.382, .822), (2.392, .800), (2.537, .803), (2.600, .833), (2.660, .918)]
BUTTRESS = [(1.966, 1.171), (2.369, .975), (2.637, .985), (2.900, .990), (2.872, 1.012), (2.768, 1.036), (2.574, 1.068), (2.361, 1.106),
            (2.204, 1.139), (2.046, 1.171)]
DOOR_GLASS = [(1.848, 1.165), (1.778, .935), (1.543, .885), (1.285, .855), (1.027, .835), (.790, .830), (.655, .835), (.735, 1.045),
              (.90, 1.115), (1.085, 1.156), (1.299, 1.174), (1.513, 1.178), (1.726, 1.172)]
FRONT_GLASS = [(.610, .845), (.330, .872), (.420, .925), (.560, .990), (.695, 1.032)]
QUARTER = [(1.945, 1.156), (2.330, .975), (1.800, .930), (1.868, 1.163)]
WINDSHIELD = [(.045, 0), (.050, .22), (.095, .43), (.180, .60), (.262, .688), (.45, .650), (.70, .592), (.93, .545), (1.02, .515),
              (1.055, .30), (1.065, 0)]


def both(half):
    return outline(full(half), .0)


body = cab = None


def shell():
    global body, cab
    verts, faces = shape.body().mesh()
    body = Shell(verts, faces)
    ahead, behind = (lambda p: p[:, 0] < -.30), (lambda p: p[:, 0] > 3.0)
    sockets = {s: body.take(LAMP_VIEW, s, outline(LAMP_CUT, .25), ahead, -.25) for s in SIDES}
    mouth = body.take(0, 1, both(MOUTH), lambda p: p[:, 0] < -.7)
    curtains = {s: body.take(0, s, outline(CURTAIN, .12), ahead, -.2) for s in SIDES}
    band = body.take(180, 1, both(BAND), behind, 0)
    apron = body.take(180, 1, both(APRON), behind, 0)
    for s in SIDES:
        body.take(180, s, outline(UNDER, 0), behind, -.3)
        strip = body.take(90, s, outline(STRIP, .05))
        strip.inset('Waist strip', carbon, black, .005)
        body.take(90, s, outline(STRIP_REAR, 0)).inset('Waist strip', carbon, black, .005)
        body.take(90, s, outline(CARBON, .06)).inset('Sill', carbon, black, .006)
        edge = lambda z: .655+.142*(z-.238)/.384
        door = body.take(90, s, outline(DOOR, .05)).sink(
            lambda x, z: .009+.034*np.exp(-np.maximum(x-edge(z), 0)/.22)+.010*np.exp(-((z-.42)/.09)**2)*smooth(.75, 1.0, x)*smooth(1.65, 1.35, x))
        door.panel('Lower door', paint)
        door.step('Lower door edge', paint)
        front = lambda z: 1.662+.210*(z-.345)/.319
        rear = lambda z: 2.311-.289*(z-.302)/.37
        scoop = body.take(90, s, outline(SCOOP, .06)).sink(
            lambda x, z: .008+.125*np.clip((x-front(z))/np.maximum(rear(z)-front(z), .02), 0, 1)**1.15*smooth(.268, .385, z))
        scoop.panel('Scoop', paint)
        scoop.step('Scoop edge', paint)
        mouth_line = [(rear(z)-.012, z) for z in seq(.655, .345, 14)]
        deep = [(rear(z)-.012-.060*smooth(.655, .50, z), z) for z in seq(.345, .655, 14)]
        wall = lambda x, z, d: tuple(np.array(body_point(s, x, z))-(0, s*d, 0))
        surface('Scoop throat', [[wall(a[0], a[1], .02+.11*smooth(.30, .40, a[1])), wall(b[0], b[1], .10*smooth(.30, .40, b[1])+.018)]
                                 for a, b in zip(mouth_line, deep[::-1])], dark)
    for s in SIDES:
        socket = sockets[s]
        socket.recess('Lamp socket', black, dark, .075, .55)
        socket.panel('Lamp cover', lens, -.003)
        curtains[s].recess('Air curtain', black, dark, .10, .9)
    mouth.recess('Mouth', black, dark, .12, 1)
    band.recess('Tail band', black, black, .040, .8)
    band.panel('Tail lens', lens, -.004)
    apron.wall('Rear apron step', carbon, 0, -.020, 1)
    apron.panel('Rear apron', carbon, -.020, 1)
    # Wheel openings.
    wheel_wells(uncut, shape.AXLES, .345, .402, paint, dark)
    surface('Undertray', [[(x, y, .150) for y in seq(-.88, .88, 6)] for x in (.42, 2.48)], dark)
    surface('Undertray', [[(x, y, .20) for y in seq(-.55, .55, 6)] for x in (-1.0, 3.5)], dark)
    body.emit('Body', paint)

    cab = cabin_shell(shape.cabin())
    cab.take('top', 1, twin(WINDSHIELD)).inset('Windshield', glass, dark, .003)
    for s in SIDES:
        cab.take(90, s, outline(DOOR_GLASS, .10)).inset('Door glass', glass, dark, .004)
        cab.take(90, s, outline(FRONT_GLASS, .10)).inset('Front glass', glass, dark, .004)
        cab.take(90, s, outline(QUARTER, .06)).inset('Quarter glass', glass, dark, .004)
        wing = cab.take(90, s, outline(BUTTRESS, .04))
        wing.panel('Buttress', paint, .002)
        wing.wall('Buttress edge', paint, .002, -.004)
    cab.take('top', 1, twin([(2.03, 0), (2.04, .30), (2.08, .50), (2.13, .585), (2.45, .66), (3.5, .75), (3.5, 0)]), lambda p: p[:, 2] > .9, .3).panel('Engine cover', carbon)
    cab.emit('Cabin', black)


def body_point(s, x, z, d=0):
    return uncut.at(90, s, x, z, d)


def details():
    top = lambda x, y, d=0: tuple(uncut.at('top', 1, x, y, d))
    side = lambda s, pts, d=.0004: [tuple(uncut.at(90, s, x, z, d)) for x, z in pts]
    hood = [(-1.0, 0), (-1.001, .10), (-.990, .22), (-.950, .325), (-.925, .347), (-.776, .374), (-.535, .430), (-.292, .487), (-.059, .560), (.10, .640)]
    path = spline(hood, .012)
    for s in SIDES:
        line('Hood gap', [top(x, s*y, .0004) for x, y in path], .0013, dark)
        line('Door gap', side(s, spline([(.640, .850), (.623, .835), (.558, .739), (.463, .627), (.385, .525)])), .0020, dark)
        line('Door gap', side(s, spline([(1.925, .935), (1.985, .928), (2.012, .905), (2.010, .858), (1.955, .760), (1.880, .678)])), .0020, dark)
        line('Bumper gap', side(s, spline([(-.560, .578), (-.480, .570), (-.392, .560)])), .0014, dark)
        line('Fuel door', side(s, outline(FUEL, .35)), .0014, dark, True)
        line('Deck gap', [top(x, s*y, .0004) for x, y in spline([(3.500, .672), (3.44, .655), (3.322, .590), (3.24, .555)])], .0016, dark)
        line('Rear sensor', [tuple(uncut.at(90, s, 3.32+.011*cos(a), .545+.011*sin(a), .0003)) for a in seq(0, 2*pi, 28, endpoint=False)], .0009, dark, True)
    # Shield laid by arc length on the nose.
    xs = seq(-1.185, -.80, 200)
    pts = np.array([uncut.at('top', 1, x, 0) for x in xs])
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    middle = float(np.interp(-1.085, xs, arc))
    shield('Front shield', lambda y, v, d: tuple(uncut.at('top', 1, float(np.interp(middle+v, arc, xs)), y, d)), (0, 0), .100, -1, black,
           badge_front, steel, .0015)


def lamps():
    for s in SIDES:
        at = lambda u, z, d=0: uncut.at(LAMP_VIEW, s, *LAMP_MAP(u, z), d, 1)
        rim = np.array(LAMP)
        # Light contour: along the brow, down the outer edge and into the lower blade.
        run = spline(rim[[2, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]], .008)
        t = np.gradient(run, axis=0)
        inward = np.stack([t[:, 1], -t[:, 0]], 1)/np.linalg.norm(t, axis=1)[:, None]
        surface('Daytime strip', [[tuple(at(*(p+q*a), d)) for a, d in ((.0120, -.016), (.0125, -.011), (.0165, -.010), (.0185, -.016))]
                                  for p, q in zip(run, inward)], drl)
        surface('Strip bed', [[tuple(at(*(p+q*a), d)) for a, d in ((.001, -.006), (.0100, -.017), (.0200, -.017), (.028, -.030))]
                              for p, q in zip(run, inward)], black)
        # Glass guides that run together down the outer edge and along the lower blade.
        outer = spline([(.384, .728), (.366, .680), (.344, .604), (.319, .531), (.285, .472), (.254, .430), (.213, .403), (.150, .380), (.027, .364),
                        (-.099, .354), (-.172, .350), (-.222, .358)], .008)
        inner = spline([(.330, .735), (.300, .690), (.245, .640), (.207, .589), (.192, .555), (.152, .511), (.080, .477), (-.040, .444), (-.128, .417),
                        (-.200, .394), (-.238, .379), (-.248, .371)], .008)
        t = seq(0, 1, 150)
        pick = lambda c: np.stack([np.interp(t, seq(0, 1, len(c)), c[:, i]) for i in (0, 1)], 1)
        outer, inner = pick(outer), pick(inner)
        count = 6
        surface('Guide bed', [[tuple(at(*(p+(q-p)*k), -.028-.028*k)) for k in seq(.06, 1, 9)] for p, q in zip(outer, inner)], smoke)
        for j in range(count):
            k0, k1 = (j+.40)/count, (j+.60)/count
            deep = lambda k: -.018-.030*k
            row = []
            for p, q in zip(outer, inner):
                mix = lambda k: p+(q-p)*(.09+.88*k)
                row.append([tuple(at(*mix(k0), deep(k0)-.004)), tuple(at(*mix(k0+.01), deep(k0))), tuple(at(*mix((k0+k1)/2), deep(k0)+.0016)),
                            tuple(at(*mix(k1), deep(k1)-.004))])
            surface('Light guide', row, fins)
        for k in seq(.02, .97, 24):
            p, q = (np.array([np.interp(k, t, c[:, i]) for i in (0, 1)]) for c in (outer, inner))
            p2, q2 = (np.array([np.interp(min(1, k+.035), t, c[:, i]) for i in (0, 1)]) for c in (outer, inner))
            line('Guide slat', [tuple(at(*(p*(1-h)+q2*h+(q-p)*0), -.022-.032*h)) for h in seq(.10, .95, 8)], .0008, fins)
        # Projector modules in the upper blade.
        tray = [(-.235, .572), (-.02, .632), (.145, .690), (.268, .718), (.262, .640), (.225, .618), (.02, .603), (-.12, .586)]
        c = np.mean(tray, 0)
        ring = lambda k, d: [tuple(at(*(c+(np.array(p)-c)*k), d)) for p in outline(tray, .2)]
        surface('Lamp tray', [ring(1, -.034), ring(.97, -.030), ring(.94, -.046), ring(.6, -.050), ring(.01, -.050)], smoke, True)
        for u, z, w in ((-.060, .604, .012), (.035, .626, .015), (.135, .654, .017)):
            loop = lambda k, d: [tuple(at(u+w*k*np.sign(cos(a))*abs(cos(a))**.55+.25*w*k*sin(a), z+w*.42*k*np.sign(sin(a))*abs(sin(a))**.55, d))
                                 for a in seq(0, 2*pi, 32, endpoint=False)]
            surface('Projector frame', [loop(1.30, -.046), loop(1.22, -.028), loop(1.08, -.028), loop(1.0, -.034)], chrome, True)
            surface('Projector lens', [loop(1.0, -.034), loop(.7, -.029), loop(.35, -.027), loop(.01, -.0265)], projector, True)
        surface('Turn strip', [[tuple(at(u, z+h, -.040)) for h in (.004, .009)] for u, z in spline([(-.10, .608), (.02, .641), (.14, .680), (.22, .700)])],
                turn[s])
        out = at(.10, .63, .03)
        beam('Low beam '+NAME[s], (out[0]-.03, out[1], out[2]), (-1, s*.03, -.075), {'low': 130}, 92)
        beam('High beam '+NAME[s], (out[0]-.03, out[1], out[2]+.005), (-1, 0, -.012), {'high': 420}, 26)


def front_end():
    face = lambda y, z, d=0: tuple(uncut.at(0, 1, y, z, d, 1))
    top = pchip([(0, .434), (.173, .434), (.280, .428), (.348, .409), (.404, .374), (.467, .327), (.505, .299)])
    for j, z in enumerate(np.arange(.290, .434, .0088)):
        for y in np.arange(-.52+.018*(j % 2), .52, .036):
            if z+.004 < top(abs(y)) and z+.004 < top(abs(y+.034)):
                w = seq(0, .034, 5)
                surface('Grille scale', [[face(y+v, z+h, d-.030*abs(2*v/.034-1)**2*.12) for v in w] for h, d in ((.0068, -.050), (.0040, -.034), (.0010, -.030), (0, -.036))],
                        grille)
    lip = [p for p in outline(MOUTH[:7], .25, .008, False)]
    for s in SIDES:
        surface('Mouth rim', [[face(s*y, z, d) for d in (.0015, -.012, -.05)] for y, z in lip], black)
        surface('Mouth rim', [[face(s*y, z-h, -.006) for h in (0, .010)] for y, z in lip], black)
    line('Camera', [face(.012*cos(a), .427+.009*sin(a), .002) for a in seq(0, 2*pi, 24, endpoint=False)], .003, black, True)
    # Carbon splitter: lip, shelf and end fins that rise in front of the wheels.
    lip_x = pchip([(0, -1.205), (.20, -1.192), (.39, -1.140), (.54, -1.085), (.62, -1.045), (.76, -.930), (.86, -.760), (.905, -.600), (.925, -.44)])
    lip_z = pchip([(0, .263), (.15, .262), (.25, .257), (.31, .246), (.41, .219), (.52, .200), (.60, .202), (.73, .222), (.83, .243), (.88, .262),
                   (.925, .330)])
    in_x = pchip([(0, -1.09), (.37, -1.00), (.46, -.965), (.60, -.880), (.73, -.720), (.86, -.52), (.925, -.40)])
    in_z = pchip([(0, .322), (.36, .318), (.46, .300), (.60, .282), (.73, .280), (.86, .300), (.925, .345)])
    rows = []
    for y in np.concatenate([seq(-.925, -.80, 60), seq(-.79, .79, 220), seq(.80, .925, 60)]):
        a = abs(y)
        x0, z0, x1, z1 = lip_x(a), lip_z(a), in_x(a), in_z(a)
        mix = lambda k, h: (x0+(x1-x0)*k, y, z0+(z1-z0)*k**1.6+h)
        rows.append([mix(1, 0), mix(.7, 0), mix(.35, .001), mix(.08, .0015), (x0-.002, y, z0-.001), (x0+.002, y, z0-.007), mix(.3, -.012), mix(1, -.030)])
    surface('Splitter', rows, carbon, True)
    for s in SIDES:
        prof = [(-.56, .262), (-.50, .305), (-.435, .345), (-.395, .335), (-.385, .180), (-.43, .175), (-.50, .215)]
        slab('Splitter fin', outline(prof, .15, .02), lambda x, z, t: (x, s*(.925+.12*(x+.47)+t), z), .008, carbon)
        put = lambda y, z, d=0: tuple(uncut.at(0, s, y, z, d, 1))
        blade = [(.752, .346), (.868, .347), (.850, .318), (.826, .278), (.805, .274), (.785, .285)]
        c = np.mean(blade, 0)
        loop = lambda k, d: [put(*(c+(np.array(p)-c)*k), d) for p in outline(blade, .2)]
        surface('Air blade', [loop(1, -.06), loop(1, -.012), loop(.96, -.008), loop(.5, -.006), loop(.01, -.006)], grey, True)
    rows = []
    for y in seq(-.42, .42, 80):
        x, z = lip_x(abs(y))+.055, .219+.012*(1-(abs(y)/.42)**2)
        rows.append([(x+.16, y, z+.004), (x, y, z+.002), (x-.004, y, z-.003), (x, y, z-.008), (x+.16, y, z-.010)])
    surface('Lower lip', rows, trim)


def tail_end():
    back = lambda y, z, d=0, k=.8: tuple(uncut.at(180, 1, y, z, d, k))
    low = pchip([(0, .800), (.40, .791), (.66, .776), (.885, .762)])
    high = pchip([(0, .902), (.40, .900), (.66, .890), (.88, .868)])
    for s in SIDES:
        path = [(y, low(y)) for y in seq(.050, .890, 90)]
        surface('Light guide', [[back(s*y, z+h, d) for h, d in ((-.0050, -.026), (-.0045, -.018), (.0045, -.018), (.0050, -.026))] for y, z in path], tail[s])
        line('Light guide end', [back(s*.050, z, -.019) for z in seq(low(.05), high(.05), 12)], .0045, tail[s])
        for y in np.arange(.080, .892, .0255):
            lean = .010*(y/.9)**2
            line('Light bar', [back(s*(y-lean*k), low(y)+.004+(high(y)-low(y)-.010)*k, -.022-.010*k) for k in seq(0, 1, 6)], .0012, tail[s])
        # Crystal field behind the bars.
        for row, z in enumerate((.815, .834, .853, .872)):
            for y in np.arange(.065+.010*(row % 2), .86, .022):
                if z < high(y)-.006 and z > low(y)+.008:
                    p = np.array(back(s*y, z, -.036))
                    r = .0052
                    tip = p+(.006, 0, 0)
                    ring = [p+(0, r*a, r*b) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))]
                    mesh('Crystal', [tuple(q) for q in ring]+[tuple(tip)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], smoke, False)
        surface('Lamp shelf', [[back(s*y, low(y)-h, d) for h, d in ((.009, -.030), (.010, -.010), (.013, -.007))] for y in seq(0, .885, 60)], smoke)
        line('Lamp joint', [back(s*(.655+.004*k), .757+.150*k, -.0025) for k in seq(0, 1, 10)], .0018, dark)
        surface('Turn strip', [[back(s*y, low(y)-.018+h, -.0085) for h in (-.003, .003)] for y in seq(.52, .86, 24)], turn[s])
        surface('Reverse lamp', [[back(s*y, low(y)-.018+h, -.0085) for h in (-.003, .003)] for y in seq(.20, .42, 20)], reverse)
    # Shield between both light bars, plate below.
    line('Shield frame', [back(.034*a, .852+.050*b, -.006) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .003, black, True)
    surface('Shield bed', [[back(y, z, -.008) for y in (-.034, 0, .034)] for z in (.802, .85, .902)], black)
    shield('Rear shield', lambda y, z, d: back(y, z, d-.004, 1), (0, .851), .080, 1, black, badge_rear, steel, .003)
    px = back(.25, .674, 0, 1)[0]+.004
    flat = lambda y, z, d: (px+d, y, z)
    slab('Plate', outline([(-.258, .609), (.258, .609), (.258, .739), (-.258, .739)], .04), lambda y, z, t: (px+t, y, z), .014, black, .003)
    nameplate(spec['name'], lambda y, z, d: flat(y, z, .007+d), (0, .674), (.440, .066), letters, .0005)
    # Raised trapezoid around the plate.
    frame = lambda k, d: [back(y*k+0, .665+(z-.665)*k, d) for y, z in outline(full([(0, .748), (.415, .738), (.345, .672), (.300, .600), (.285, .582), (0, .578)]), .08)]
    surface('Plate surround', [frame(1, -.022), frame(.985, -.004), frame(.96, .001), frame(.93, .001)], carbon, True)
    surface('Plate recess', [frame(.93, .001), frame(.90, -.010), frame(.5, -.010), frame(.01, -.010)], black, True)
    for s in SIDES:
        shield('Side badge', lambda y, z, d: back(y, z, d-.019), (s*.60, .712), .036, 1, black, steel, steel, .001)


def diffuser():
    xd = lambda y: 3.772-.27*y*y-.27*abs(y)**6
    zt = pchip([(.085, .520), (.35, .526), (.54, .510), (.70, .481), (.86, .442), (.905, .425)])
    for s in SIDES:
        rows = []
        for y in seq(.085, .915, 90):
            x, z = xd(y), zt(y)
            rows.append([(x-.075, s*y, z+.034), (x-.020, s*y, z+.016), (x, s*y, z+.004), (x+.004, s*y, z-.006), (x-.003, s*y, z-.060+.030*smooth(.6, .9, y)),
                         (x-.020, s*y, z-.075+.034*smooth(.6, .9, y)), (x-.22, s*y, z-.110)])
        surface('Diffuser brow', rows, carbon)
        surface('Diffuser roof', [[(xd(y)-.22+.0*k, s*y, zt(y)-.110-(zt(y)-.110-.20)*k) for k in seq(0, 1, 6)] for y in seq(.085, .90, 40)], dark)
        fin = lambda y: [(xd(y)-.24, zt(y)-.020), (xd(y)-.004, zt(y)-.006), (xd(y)+.010, zt(y)-.050), (xd(y)+.004, zt(y)-.120), (xd(y)-.030, .290),
                         (xd(y)-.075, .222), (xd(y)-.105, .200), (xd(y)-.34, .175)]
        for y, thick, lean in ((.093, .020, .02), (.345, .012, .02), (.655, .012, .03)):
            slab('Diffuser fin', outline(fin(y), .22, .02), lambda x, z, t: (x, s*(y+t+lean*(.45-z)), z), thick, carbon, .003)
            if y > .1:
                tri = [(y-.026, zt(y)-.012), (y+.026, zt(y)-.012), (y+.004, zt(y)-.095), (y-.004, zt(y)-.095)]
                surface('Fin root', [[(xd(a)+.004-k*.03, s*(y+(a-y)*(1-.0*k)), b) for a, b in tri] for k in (0, 1)], carbon, True)
                mesh('Fin root face', [(xd(a)+.006, s*a, b) for a, b in tri], [(0, 1, 2, 3)], carbon, False)
                line('Fin sensor', [(xd(y)+.009, s*(y+.009*cos(a)), zt(y)-.034+.009*sin(a)) for a in seq(0, 2*pi, 20, endpoint=False)], .002, dark, True)
        # Corner panel that closes the diffuser against the wheel.
        rows = []
        for k in seq(0, 1, 24):
            y = .885+.075*np.sin(k*pi/2)
            x = xd(.885)-.01-(xd(.885)-.01-3.300)*k
            topz = zt(.885)-.004-.060*k
            rows.append([(x-.01, s*(y-.03), topz+.02), (x, s*y, topz), (x+.004*(1-k), s*(y+.004), topz-.08), (x-.05*(1-k), s*(y-.012), .235-.055*k),
                         (x-.07*(1-k), s*(y-.05), .205-.045*k)])
        surface('Diffuser corner', rows, carbon)
        for z, d, y1 in ((.352, .030, .875), (.290, .055, .870)):
            surface('Diffuser vane', [[(xd(y)-d-.13, s*y, z+.020), (xd(y)-d, s*y, z+.004), (xd(y)-d+.003, s*y, z), (xd(y)-d, s*y, z-.004), (xd(y)-d-.13, s*y, z+.004)]
                                      for y in seq(.10, y1, 50)], carbon)
        surface('Rear reflector', [[(xd(y)-.062+dx, s*y, z) for dx, z in ((0, .312), (.004, .314), (.004, .331), (0, .333))] for y in seq(.385, .625, 30)], ruby)
        for a, b in ((.36, .63), (.13, .32)):
            slab('Diffuser flap', [(a, 0), (b, 0), (b-.03, .12), (a+.02, .12)], lambda y, x, t: (3.50+x+.02, s*y, .195-.10*x+t), .006, trim)
    surface('Diffuser keel', [[(3.45, y, .55), (3.690, y, .555), (3.680, y, .50), (3.665, y, .24), (3.63, y, .205), (3.40, y, .19)] for y in seq(-.092, .092, 12)], black)
    slab('Rain light frame', outline([(-.030, .262), (.030, .262), (.030, .500), (-.030, .500)], .12), lambda y, z, t: (3.700+t, y, z), .040, carbon, .003)
    slab('Rain light', outline([(-.0165, .280), (.0165, .280), (.0165, .482), (-.0165, .482)], .12), lambda y, z, t: (3.719+t, y, z), .006, ruby, .001)

def skirts():
    for s in SIDES:
        rows = []
        for k in seq(0, 1, 40):
            x = 1.55+.93*k
            top = .262+.012*k+.115*smooth(.50, 1.08, k)
            y = .925+.060*smooth(0, .8, k)
            rows.append([(x, s*(y-.030), top+.002), (x, s*(y-.004), top), (x, s*y, top-.005), (x, s*(y+.004), top-.03*k-.02), (x, s*(y-.010), .165), (x, s*(y-.05), .150)])
        surface('Skirt blade', rows, carbon)
        end = rows[-1]
        mesh('Skirt blade end', end, [tuple(range(len(end)))], carbon, False)


def rear_wing():
    lead = lambda y: 3.405+.035*(abs(y)/.9)**2
    trail = lambda y: 3.700+.010*(abs(y)/.9)**2
    rows = []
    for y in seq(-.950, .950, 120):
        x0, x1 = lead(y), trail(y)
        z = lambda t: 1.192+.036*t**1.5
        ts = seq(0, 1, 18)
        upper = [(x0+(x1-x0)*t, y, z(t)+.020*np.sqrt(t)*(1-t)+.0015) for t in ts]
        lower = [(x0+(x1-x0)*t, y, z(t)-.052*np.sqrt(t)*(1-t)-.0015) for t in ts[::-1]]
        rows.append(upper+lower)
    surface('Wing blade', rows, carbon, True)
    plate = [(3.775, 1.286), (3.70, 1.292), (3.50, 1.280), (3.35, 1.265), (3.285, 1.205), (3.262, 1.165), (3.290, 1.125), (3.53, 1.085), (3.590, 1.106), (3.735, 1.238)]
    pylon = [(3.02, .93), (3.093, 1.036), (3.150, 1.140), (3.204, 1.222), (3.262, 1.275), (3.325, 1.304), (3.406, 1.317), (3.520, 1.316), (3.560, 1.295),
             (3.578, 1.226), (3.44, 1.221), (3.405, 1.175), (3.390, 1.12), (3.355, 1.06), (3.345, .93)]
    for s in SIDES:
        slab('Wing end plate', outline(plate, .30, .012), lambda x, z, t: (x, s*(.957+t+.10*(z-1.2)), z), .012, carbon, .004)
        slab('Wing pylon', outline(pylon, .22, .012), lambda x, z, t: (x, s*(.432+t+.05*(z-1.0)), z), .018, carbon, .005)
        for x, z in ((3.462, 1.292), (3.475, 1.268), (3.485, 1.244)):
            for f in (-1, 1):
                y = .432+.05*(z-1)+f*.0100
                line('Pylon bolt', [(x+.0055*cos(a), s*y, z+.0055*sin(a)) for a in seq(0, 2*pi, 16, endpoint=False)], .0018, dark, True)
    fin = [(2.30, 1.18), (2.50, 1.190), (2.86, 1.208), (3.30, 1.224), (3.575, 1.232), (3.618, 1.205), (3.50, 1.115), (3.330, 1.000), (3.10, .98), (2.6, 1.05)]
    slab('Shark fin', outline(fin, .10, .02), lambda x, z, t: (x, t, z), .012, carbon, .004)


def engine_cover():
    on = lambda x, y, d=0: tuple(cover.at('top', 1, x, y, d))
    for s in SIDES:
        for x0, x1, y0, y1 in ((2.18, 2.42, .21, .47), (2.50, 2.74, .20, .49), (2.82, 3.10, .19, .49)):
            hood = []
            for k in seq(0, 1, 16):
                x, rise = x0+(x1-x0)*k, .027*k**1.4
                row = []
                for v in seq(0, 1, 18):
                    y = y0+(y1-y0)*v+(.035*(1-k) if v < .5 else -.035*(1-k))*abs(2*v-1)
                    row.append(on(x-.020*np.sin(pi*v)*k, s*y, .002+rise*np.clip(np.minimum(v, 1-v)/.14, 0, 1)**.6))
                hood.append(row)
            surface('Louvre', hood, carbon, reverse=s < 0)
            edge = hood[-1]
            surface('Louvre mouth', [edge, [on(x1+.012, s*(y0+(y1-y0)*v), .0015) for v in seq(0, 1, 18)]], dark)
        line('Spine light', [on(x, s*.052, .004) for x in seq(2.48, 3.36, 40)], .0030, tail[s])
        line('Spine rail', [on(x, s*.075, .004) for x in seq(2.36, 3.38, 40)], .0055, black)
        line('Spine rail', [on(x, s*.030, .003) for x in seq(2.36, 3.38, 40)], .0045, black)
        line('Cover edge', [on(x, s*y, .002) for x, y in spline([(2.02, .02), (2.03, .30), (2.07, .50), (2.12, .565)])], .0022, dark)
    for y in (-.06, 0, .06):
        slab('Roof blade', outline([(1.86, 1.262), (1.95, 1.282), (1.985, 1.262), (1.97, 1.250)], .1, .02), lambda x, z, t: (x, y+t, z), .010, steel, .002)
    panel = [(1.80, -.115), (1.80, .115), (2.00, .100), (2.00, -.100)]
    line('Roof camera well', [on(x, y, .001) for x, y in outline(panel, .1)], .003, black, True)
    # Wipers at rest.
    for a, b in (((.040, -.50), (.100, .02)), ((.055, .06), (.125, .47))):
        p = [np.array(a)+(np.array(b)-a)*k for k in seq(0, 1, 24)]
        line('Wiper', [on(x+.030*sin(pi*k)*0-.0, y, .012) for k, (x, y) in zip(seq(0, 1, 24), p)], .0050, black)
        line('Wiper arm', [on(a[0]-.02, a[1]+.12, .010), on((a[0]+b[0])/2-.018, (a[1]+b[1])/2, .022), on(b[0]-.004, b[1]-.10, .018)], .0070, black)


def mirrors():
    for s in SIDES:
        span = seq(0, 1, 40)
        hx = pchip([(0, .070), (.15, .100), (.45, .128), (.75, .110), (.93, .060), (1, .004)])
        hz = pchip([(0, .040), (.15, .053), (.45, .059), (.75, .051), (.93, .027), (1, .002)])
        cx = pchip([(0, .800), (.5, .818), (1, .872)])
        cz = pchip([(0, .940), (.5, .952), (1, .962)])
        rows = []
        for t in span:
            y = .846+.176*t
            ring = []
            for a in seq(0, 2*pi, 48, endpoint=False):
                c, d = cos(a), sin(a)
                x = cx(t)+hx(t)*(np.sign(c)*abs(c)**(.45 if c > 0 else 1.15))*(.78 if c > 0 else 1.1)
                ring.append((x, s*y, cz(t)+hz(t)*np.sign(d)*abs(d)**.9))
            rows.append(ring)
        upper = [i for i in range(48) if sin(2*pi*i/48) > -.32]
        order = sorted(upper, key=lambda i: (i-40) % 48)
        surface('Mirror cap', [[tuple(np.mean(rows[0], 0))]*len(order)]+[[r[i] for i in order] for r in rows], paint)
        lower = sorted([i for i in range(48) if sin(2*pi*i/48) <= -.20], key=lambda i: i)
        surface('Mirror base', [[tuple(np.mean(rows[0], 0))]*len(lower)]+[[r[i] for i in lower] for r in rows], black)
        face = [[(cx(t)+hx(t)*.78+.0015, s*(.846+.176*t), cz(t)+hz(t)*.74*k) for k in seq(-1, 1, 7)] for t in seq(.10, .86, 16)]
        surface('Mirror glass', face, steel)
        foot = [np.array(p)*(1, s, 1) for p in spline([(.745, .770, .800), (.752, .820, .845), (.775, .870, .890), (.790, .900, .925)])]
        bar('Mirror stalk', foot, (.040, .014), paint, (1, 0, 0), .8, seq(1.15, .85, len(foot)))


def wheel(i, s):
    R = spec['estimated_m'][('front' if i == 0 else 'rear')+'_wheel_radius']
    width = .275 if i == 0 else .325
    track = dims[('front' if i == 0 else 'rear')+'_track']/2
    mats = dict(rubber=rubber, wheel=wheel_black, disc=ceramic, trim=trim, dark=dark)
    w = Wheel(shape.AXLES[i], track-(.010 if i else 0), s, R, width, .2667, mats)
    w.tyre()
    w.barrel(wheel_black)
    w.brake(.205 if i == 0 else .200, caliper, i == 1, .098 if i == 0 else .110)
    f0 = w.w-.012
    face = lambda r: f0-.030*(1-min(1, r/.25))**1.3
    deg = pi/180
    turn_ = lambda p, a: (p[0]*cos(a)-p[1]*sin(a), p[0]*sin(a)+p[1]*cos(a))
    for k in range(5):
        base = 72*k*deg
        # One bright loop: hub, double spoke, fork, rim arc and back.
        fork = [(.262*cos(12.5*deg), .262*sin(12.5*deg))]
        arc = [(.268*cos(a*deg), .268*sin(a*deg)) for a in seq(14, 58, 18)]
        mirror = lambda p: (p[0]*cos(72*deg)+p[1]*sin(72*deg), p[0]*sin(72*deg)-p[1]*cos(72*deg))
        hubv = [(.074*cos(a*deg), .074*sin(a*deg)) for a in (26, 36, 46)]
        first = [(.100, .034), (.118, .0255), (.160, .0232), (.204, .0228)]
        loop = hubv[1:2]+[(.088, .044)]+first+[(.215, .0265)]+fork+arc+[mirror(p) for p in (fork+[(.216, .0275)]+first[::-1]+[(.088, .044)])]
        pts = outline(loop, .16, .006)
        pts = np.array([turn_(p, base) for p in pts])
        w.spoke('Spoke loop', pts, .0080, face, machined, wheel_black, .034, closed=True)
        link = [turn_(p, base) for p in ((.2125, -.0245), (.2125, 0), (.2125, .0245))]
        w.spoke('Spoke link', link, .0066, face, machined, wheel_black, .030)
        # Black body between the pair of bright edges.
        web = [(.050, -.026), (.100, -.030), (.150, -.021), (.208, -.020), (.208, .020), (.150, .021), (.100, .030), (.050, .026)]
        w.plate('Spoke web', [turn_(p, base) for p in web], lambda r: face(r)-.020, wheel_black, .012)
        for v in (-1, 1):
            a = base+36*deg
            rib = [turn_((r, v*.0170), a) for r in seq(.070, .262, 14)]
            w.spoke('Inner spoke', rib, .0042, lambda r: face(r)-.020, wheel_black, wheel_black, .022)
    w.hub(face(.03)-.002, .056, black, 5, wheel_black, steel, .0365)


group('Body', lambda: (globals().update(uncut=Shell(*shape.body().mesh())), shell()))
cover = cabin_shell(shape.cabin())
group('Details', details)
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
finish(spec, VEHICLE, 'Yangwang-U9-2024.blend')
