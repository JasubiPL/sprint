"""Measured feature lines of the BYD Seal. Metres, front axle at X = 0."""
import numpy as np

from loft import Body, Loft, pchip, place, smooth

X0, X1 = -.898, 3.850
AXLES = (0, 2.92)
WHEEL = .338


LIP = pchip([(0, .998), (.17, .997), (.42, .980), (.60, .965), (.73, .935), (.86, .900)])  # height of the trunk lip across the car


def sweep(x, y, z):
    a = np.minimum(np.abs(y), .86)
    nose = .48*a**2+.15*a**6
    # Plan curve of the tail measured on photographs: a parabola in the bumper that closes faster at the lamps.
    tail = .42*a**2+.92*a**9*smooth(.66, .84, z)
    ahead = np.clip((-.24-x)/(-.24-X0), 0, 1)**1.25
    behind = np.clip((x-3.10)/(X1-3.10), 0, 1)**1.35
    # The nose leans back above the bumper; the tail face hangs below a small lip.
    lean = (.090*smooth(.50, .72, z)+.045*smooth(.36, .22, z))*(1-.8*smooth(.40, .80, np.abs(y)))
    edge = LIP(np.abs(y))
    lip = .020*smooth(edge-.015, edge-.070, z)*(1-.6*smooth(.62, .80, np.abs(y)))-.036*smooth(.56, .42, z)
    return x+(nose+lean)*ahead-(tail+lip)*behind


LINES = [  # sill to centre: (X, half width, height)
    ([('nose', .60, .205), (-.42, .83, .20), (0, .87, .17), (.42, .86, .15), (1.46, .855, .15), (2.5, .86, .16), (2.92, .885, .22),
      (3.23, .872, .225), (3.45, .79, .24), ('tail', .71, .26)], False),
    ([('nose', .70, .30), (-.38, .888, .32), (0, .925, .36), (.42, .915, .30), (1.46, .903, .30), (2.5, .912, .33), (2.92, .932, .40),
      (3.23, .912, .40), (3.49, .838, .40), ('tail', .775, .40)], False),
    ([('nose', .72, .42), (-.37, .900, .50), (0, .935, .58), (.5, .935, .60), (1.46, .915, .56), (2.5, .922, .58), (2.92, .9375, .62),
      (3.23, .922, .58), (3.49, .857, .56), ('tail', .80, .55)], False),
    ([('nose', .71, .51), (-.36, .872, .67), (0, .920, .755), (.5, .925, .78), (1.526, .908, .840), (2.566, .893, .865), (2.92, .905, .855),
      (3.23, .890, .810), ('tail', .775, .73)], False),
    ([('nose', .64, .560), (-.30, .820, .795), (0, .850, .880), (.46, .845, .935), (1.0, .848, .955), (1.723, .848, .980), (2.5, .845, 1.0),
      (2.92, .838, .992), (3.12, .828, .955), (3.30, .818, .922), (3.45, .765, .928), ('tail', .60, .962)], False),
    ([('nose', .42, .590), (-.60, .50, .745), (-.30, .60, .866), (0, .66, .938), (.35, .70, .985), (1.0, .70, .97), (2.5, .72, 1.02),
      (3.0, .72, 1.005), (3.20, .665, 1.012), (3.36, .60, 1.040), (3.46, .555, 1.044), (3.60, .50, 1.014), ('tail', .46, .977)], False),
    ([('nose', .21, .596), (-.775, .20, .686), (-.60, .25, .755), (-.30, .30, .867), (0, .34, .942), (.30, .35, .991), (1.0, .35, .97),
      (2.6, .36, 1.015), (3.2, .35, .985), (3.42, .32, 1.043), (3.545, .30, 1.064), (3.70, .27, 1.032), ('tail', .24, .994)], False),
    ([('nose', 0, .600), (-.80, 0, .680), (-.60, 0, .762), (-.30, 0, .866), (0, 0, .940), (.15, 0, .97), (.30, 0, .99), (1, 0, .97), (2.6, 0, 1.0),
      (3.2, 0, .985), (3.45, 0, 1.047), (3.575, 0, 1.067), (3.72, 0, 1.036), ('tail', 0, .998)], False),
]

CABIN = [  # belt to centre
    [(-.02, .68, .80), (.50, .77, .90), (1.7, .80, .92), (2.45, .828, .965), (2.80, .836, .985), (3.0, .832, .972), (3.20, .805, .938), (3.346, .775, .918), (3.60, .62, .88)],
    [(-.02, .68, .87), (.30, .745, .935), (.536, .775, .972), (1.0, .802, .985), (1.723, .812, 1.003), (2.45, .797, 1.034),
     (2.80, .769, 1.043), (3.0, .755, 1.042), (3.20, .735, 1.004), (3.346, .705, .985), (3.60, .55, .915)],
    [(-.02, .66, .885), (.30, .72, .945), (.50, .737, .985), (.62, .724, 1.035), (.80, .697, 1.135), (1.0, .667, 1.235), (1.25, .637, 1.325),
     (1.52, .634, 1.378), (1.79, .640, 1.394), (2.05, .648, 1.385), (2.34, .655, 1.352), (2.59, .664, 1.298), (2.80, .672, 1.230),
     (3.0, .692, 1.135), (3.20, .668, 1.074), (3.346, .632, 1.045), (3.47, .572, 1.030), (3.60, .50, 1.000)],
    [(-.02, .36, .915), (.10, .36, .945), (.384, .355, 1.060), (.696, .345, 1.210), (1.0, .335, 1.336), (1.292, .325, 1.412),
     (1.612, .32, 1.441), (1.958, .32, 1.441), (2.296, .32, 1.424), (2.627, .32, 1.382), (2.952, .32, 1.300), (3.272, .31, 1.184),
     (3.45, .30, 1.112), (3.60, .28, 1.035)],
    [(-.02, 0, .925), (.084, 0, .955), (.384, 0, 1.078), (.696, 0, 1.230), (1.0, 0, 1.358), (1.292, 0, 1.433), (1.612, 0, 1.460),
     (1.958, 0, 1.460), (2.296, 0, 1.443), (2.627, 0, 1.402), (2.952, 0, 1.322), (3.272, 0, 1.206), (3.45, 0, 1.128), (3.60, 0, 1.052)],
]


def cabin():
    """Greenhouse grid for Y >= 0, stations along X."""
    lines = [([(x, y) for x, y, _ in p], [(x, z) for x, _, z in p], False) for p in CABIN]
    loft = Loft(lines, -.02, 3.60, reach=.07)
    xs = np.linspace(-.02, 3.60, 420)
    rows = loft.rows(xs)
    return np.concatenate([np.repeat(xs[:, None, None], rows.shape[1], 1), rows], 2)


def cabin_grids():
    return [cabin()]


CREASE = pchip([(-.80, .112), (-.738, .100), (-.574, .139), (-.266, .282), (.133, .494), (.30, .575)])
HAUNCH = pchip([(.50, .735), (.60, .740), (1.0, .770), (1.37, .797), (1.75, .815), (1.98, .812), (2.16, .793), (2.35, .752), (2.52, .69)])
SLOT_X = pchip([(.30, 3.60), (.36, 3.535), (.385, 3.512), (.408, 3.482), (.45, 3.467), (.505, 3.480), (.56, 3.505), (.62, 3.537), (.66, 3.572), (.70, 3.62)])
SLOT_TOP = pchip([(0, .598), (.43, .600), (.535, .622), (.645, .640), (.76, .656), (.825, .662), (.90, .668)])


LIP_X = pchip([(0, 3.843), (.17, 3.837), (.42, 3.771), (.60, 3.643), (.648, 3.591), (.73, 3.495), (.86, 3.33)])
GLASS_X = pchip([(0, 3.578), (.30, 3.553), (.51, 3.465), (.606, 3.366), (.74, 3.25)])
GLASS_Z = pchip([(0, 1.063), (0.15, 1.064), (0.3, 1.058), (0.42, 1.057), (0.51, 1.052), (0.56, 1.050), (0.606, 1.048), (0.66, 1.044), (.74, .985)])  # the glass itself at that foot


def deck(x, a):
    """Height of the trunk lid between two measured edges: the foot of the rear glass and the lip."""
    weight = smooth(3.20, 3.32, x)*smooth(.80, .60, a)
    a = np.minimum(a, .74)
    t = np.minimum((x-GLASS_X(a))/(LIP_X(a)-GLASS_X(a)), 1)
    back = GLASS_Z(a)+(LIP(a)-GLASS_Z(a))*t-.012*t*(1-t)
    return np.where(t > 0, back, GLASS_Z(a)-.10*np.minimum(GLASS_X(a)-x, .008)-1.1*np.maximum(GLASS_X(a)-x-.008, 0)), weight


def relief(x, y, z):
    """Hood creases, the line that runs along both doors, the hollow above the sill and the pocket of the rear corner."""
    a, side = np.abs(y), np.sign(y)
    out = a-CREASE(x)
    hood = smooth(-.80, -.62, x)*smooth(.45, .30, x)*smooth(.62, .70, z)
    dz = hood*(.015*np.exp(-(np.maximum(out, 0)/.13)**2)*smooth(-.010, .012, out)-.004*smooth(.0, -.05, out))
    below = HAUNCH(x)-z
    doors = smooth(.45, .62, x)*smooth(2.58, 2.40, x)*(.35+.65*smooth(1.1, 1.8, x))
    dy = -.013*doors*smooth(-.012, .020, below)*np.exp(-(np.maximum(below, 0)/.16)**2)
    dy += .003*doors*smooth(-.10, -.012, below)*smooth(.012, -.012, below)
    dy -= .013*np.exp(-((z-.425)/.075)**2)*smooth(.62, 1.05, x)*smooth(2.45, 2.0, x)
    dy *= a > .8
    # Rear corner: everything behind the slot and under the bumper crease steps in, then comes back out below.
    behind, under = x-SLOT_X(z), SLOT_TOP(a)-z
    inside = smooth(-.004, .012, behind)*smooth(-.004, .012, under)*smooth(.33, .41, z)*(x > 3.3)
    deep = inside*np.maximum(.027*np.exp(-(np.maximum(behind, 0)/.11)**2), .017*np.exp(-(np.maximum(under, 0)/.085)**2)*smooth(.38, .60, a))
    turn = smooth(.55, .85, a)
    return -deep*(1-.45*turn), side*(dy-deep*.85*turn), dz


def body():
    lines = [(*place(points, sweep, X0, X1), crease) for points, crease in LINES]
    return Body(Loft(lines, X0, X1, step=.0065), sweep, [(a, .338, .378) for a in AXLES], relief, (4, deck))
