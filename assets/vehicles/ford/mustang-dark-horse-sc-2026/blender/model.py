"""2026 Dark Horse SC Track Pack. Coordinates in metres from the splitter."""
import sys
import os
import math
from pathlib import Path
import json

VEHICLE = Path(__file__).resolve().parents[1]
ROOT = VEHICLE.parents[3]
sys.path.insert(0, str(ROOT / "tools/blender/shared"))
from vehicle_geometry import bpy, np, Vector, mesh, surface, material, line, block, oval, panel, rounded
from vehicle_lights import switches, lamp, beam
from badge import shield
from plate import nameplate
from math import sin, cos, pi, exp, sqrt, hypot

bpy.ops.wm.read_factory_settings(use_empty=True)
spec = json.loads((VEHICLE / "vehicle.json").read_text(encoding="utf-8"))
dims = spec["dimensions_m"]
front = spec["estimated_m"]["front_axle_from_nose"]
L = dims["length"]
AX = (front, front + dims["wheelbase"])
TRACK = (dims["front_track"]/2, dims["rear_track"]/2)
R = spec["estimated_m"]["wheel_radius"]
SIDES = (-1,1)
paint = material('Velocity blue | clear coat',(.005,.073,.374),.22,.61,.59)
black = material('Piano black',(.006,.008,.011),.249,.35,.36)
letters = material('Plate letters',(.80,.81,.82),.35,0,.3)
glass = material('Privacy glass | opaque',(.003,.006,.010),.115,.18,.22)
rubber = material('Soft compound',(.018,.019,.021),.535)
dark = material('Recess',(.0009,.001,.0013),.92)
trim = material('Graphite aero',(.023,.028,.036),.36,.53,.19)
metal = material('Dark forged metal',(.071,.074,.078),.315,.78,.25)
alloy = material('Machined edge',(.36,.40,.43),.245,.87)
ceramic = material('Carbon ceramic',(.12,.108,.098),.39,.72)
green = material('Acid green',(.038,.48,.24),.245,.35,.32)
# Lamps. The car faces -X, so its left side is -Y.
switches()
SIDE = {-1:'left',1:'right'}
red = lamp(material('Red lens',(.44,.004,.007),.19,.25,.6),{'tail':.16,'brake':.5},(.9,.006,.004))
tail = {s:lamp(material('Light guide '+SIDE[s],(.42,.004,.002),.21,.1,.4),
               {'tail':1.8,'brake':9,'turn_'+SIDE[s]:9},(1,.012,.004)) for s in SIDES}
led = lamp(material('Cool LED',(.62,.66,.70),.2,0,.25),{'drl':9},(.80,.91,1))
projector = lamp(material('Projector emitter',(.05,.055,.062),.08,.1,.6),{'low':26,'high':42},(.84,.92,1))
# Illuminated JasubiP shield: white on the grille, red on the deck lid.
badge_front = lamp(material('Badge light front',(.78,.80,.82),.25,0,.3),{'badge':3},(.86,.93,1))
badge_rear = lamp(material('Badge light rear',(.78,.76,.75),.25,0,.3),{'badge':3.2},(1,.02,.008))
amber = {s:lamp(material('Side marker '+SIDE[s],(.62,.10,.006),.22,.05,.35),
                {'tail':.5,'turn_'+SIDE[s]:7},(1,.20,.006)) for s in SIDES}
seq = np.linspace

def ease(a,b,x):
    t = min(1,max(0,(x-a)/(b-a)))
    return t*t*(3-2*t)

def curve(points):
    # Cubic Hermite interpolation with flat tangents at extrema.
    x,y = np.array(points).T
    d = np.diff(y)/np.diff(x)
    slopes = [d[0]]+[2*a*b/(a+b) if a*b>0 else 0 for a,b in zip(d,d[1:])]+[d[-1]]
    import bisect
    def sample(z):
        i = min(len(x)-2,max(0,bisect.bisect_right(x,z)-1))
        h = x[i+1]-x[i]
        t = min(1,max(0,(z-x[i])/h))
        return y[i]+(y[i+1]-y[i])*t*t*(3-2*t)+h*t*(1-t)*((1-t)*slopes[i]-t*slopes[i+1])
    return sample

width = curve([(0,.906),(.38,.945),(1.01,.97155),(1.63,.928),(2.4,.919),
               (2.96,.934),(3.72,.97155),(4.22,.958),(L,.903)])
belt = curve([(0,.775),(.36,.85),(.92,.915),(1.32,.921),(1.72,.907),(2.4,.914),
              (2.9,.937),(3.33,.991),(3.74,1.024),(4.28,1.012),(L,1.022)])
crown = curve([(0,.789),(.15,.84),(.6,.916),(1.32,.956),(1.69,.967),(2.5,.947),
               (3.8,1.009),(4.38,1.032),(4.66,1.045),(L,1.097)])
def arc(x):
    return min(abs(x-a) for a in AX)

def side_y(x,z):
    h = belt(x)
    rear = ease(2.8,3.55,x)*ease(4.65,4.05,x)
    door = ease(1.31,1.78,x)*ease(3.43,2.98,x)
    a = arc(x)
    wheel = exp(-(a/.482)**4)
    flare = hypot(a,max(0,z-R))
    crease = .755 + .033*(x-1.5) + .056*rear
    low = .285 + .072*(x-1.55)
    y = width(x)-(.073-.042*wheel)*ease(.535,.145,z)
    y -= (.084+.015*rear)*ease(h-.188,h+.02,z)
    y -= .032*door*exp(-((z-.435)/.215)**2)
    y += .008*(.95-.65*wheel)*exp(-((z-crease)/.045)**2)
    y -= .028*door*exp(-((z-low)/.033)**2)
    y += .014*exp(-((flare-.399)/.026)**2)
    return y

def sweep(x,y,z):
    a = abs(y)
    front = .062+.095*a*a+.16*(a/.94)**7+.009*ease(.58,.765,z)+.078*ease(.765,.835,z)
    front += .018*ease(.45,.31,z)-.021*ease(.29,.16,z)
    back = .019+.061*a*a+.087*(a/.94)**7+.065*exp(-((z-.825)/.095)**2)
    back += .082*ease(.52,.13,z)-.031*ease(.97,1.09,z)
    return x+front*ease(.71,0,x)-back*ease(L-.69,L,x)

def side(x,z,s,offset=0):
    y = side_y(x,z)
    return (sweep(x,y,z), s*(y+offset),z)

def top(x,y,dz=0):
    a = abs(y)
    h = belt(x)
    w = side_y(x,h)
    z = crown(x)+(h-crown(x))*(a/w)**2
    k = ease(0,.25,x)*ease(1.77,1.48,x)
    z += k*(.033*ease(.54,.343,a)-.022*exp(-((a-.598)/.066)**2))
    z += .012*ease(.3,.76,x)*ease(1.76,1.46,x)*exp(-((a-.77)/.055)**2)
    return (sweep(x,y,z),y,z+dz)

def end(y,z,rear=False,d=.0):
    x = L if rear else 0
    return (sweep(x,y,z)+(d if rear else -d),y,z)

def shell():
    stations = list(seq(0,L,365))
    for axle in AX:
        stations.extend(axle+.379*sin(t) for t in seq(-pi/2,pi/2,101))
    stations = sorted(set(round(x,7) for x in stations))
    sides = {s:[] for s in SIDES}
    deck = []
    for x in stations:
        a = arc(x)
        low = R+sqrt(max(0,.379**2-a*a)) if a<=.379 else .159+.052*ease(4.19,L,x)
        for s in SIDES:
            sides[s].append([side(x,z,s) for z in seq(low,belt(x),58)])
        w = side_y(x,belt(x))
        deck.append([top(x,y) for y in seq(-w,w,95)])
    surface('Sculpted hood and deck',deck,paint,reverse=True)
    for s in SIDES:
        surface('Quarter panels',sides[s],paint,reverse=s<0)
        rim = [row[0] for row in sides[s]]
        surface('Return lip',[rim,[(x,y-s*.021,z+.002) for x,y,z in rim]],paint)
        surface('Wheel wells',[[(x,y-s*.021,z+.002) for x,y,z in rim],
                               [(x,s*.575,z) for x,y,z in rim]],dark)
        for a in AX:
            block('Inner liner',(a,s*.56,.406),(.84,.06,.58),dark)
    for rear,x in ((False,0),(True,L)):
        rows = []
        for u in seq(0,1,64):
            row = []
            for v in seq(-1,1,99):
                zt = top(x,v*side_y(x,belt(x)))[2]
                z = (.211 if rear else .159)*(1-u)+zt*u
                y = v*side_y(x,min(z,belt(x)))
                row.append(end(y,z,rear))
            rows.append(row)
        surface('Rear valance' if rear else 'Front valance',rows,paint,reverse=not rear)
    block('Undertray',(2.44,0,.176),(4.36,1.32,.07),dark,.017)

# Glasshouse. A longitudinal spline traces the roof ridge. Cross sections
# transition from the side glass to the roof through a rolled cant rail.
ridge = curve([(1.49,.923),(1.73,1.018),(2.28,1.284),(2.51,1.348),(2.83,1.364),
               (3.10,1.348),(3.49,1.26),(3.99,1.096),(4.26,1.025)])
def sill(x):
    return .902+.024*(x-1.6)+.045*ease(2.86,3.6,x)
def cabwidth(x):
    return .833-.021*ease(2.6,3.7,x)-.053*ease(3.68,4.25,x)
def rail(x):
    return cabwidth(x)-.41*(ridge(x)-sill(x))-.054
def roof(x,y,d=0):
    return (x,y,ridge(x)-.031*(y/rail(x))**2+d)
def flank(x,z,s,d=.0):
    return (x,s*(cabwidth(x)-.41*(z-sill(x))+d),z)

def cabin():
    rows = []
    for x in seq(1.49,4.26,240):
        w = rail(x)
        z = ridge(x)-.031
        p = np.array((x,w,z))
        q = np.array((x,w+.054,z-.005))
        r = np.array(flank(x,z-.075,1))
        corner = [(1-t)**2*p+2*t*(1-t)*q+t*t*r for t in seq(0,1,13)]
        half = [roof(x,y) for y in seq(0,w,26)[:-1]]+corner+[flank(x,h,1) for h in seq(z-.075,sill(x)-.079,14)[1:]]
        rows.append([(a,-b,c) for a,b,c in half[:0:-1]]+half)
    surface('Fastback greenhouse',rows,paint,reverse=True)
    for rear in (False,True):
        grid = []
        for t in seq(0,1,50):
            row = []
            for v in seq(-1,1,72):
                x0 = 1.627+.127*v*v if not rear else 3.186+.043*v*v
                x1 = 2.455+.023*v*v if not rear else 4.124-.127*v*v
                x = x0+t*(x1-x0)
                y = (rail(x)-.006)*v
                row.append(roof(x,y,.004))
            grid.append(row)
        surface('Backlight' if rear else 'Windshield',grid,glass,reverse=True)
        for edge in [grid[0],grid[-1],[r[0] for r in grid],[r[-1] for r in grid]]:
            line('Screen gasket',edge,.005,black)
    for s in SIDES:
        shape = [(1.768,.93),(2.19,1.139),(2.47,1.238),(2.69,1.272),
                 (2.98,1.261),(3.267,1.196),(3.683,1.093),(3.573,1.028),(3.028,.96)]
        project = lambda x,z:flank(x,z,s,.006)
        panel('Opaque tinted glazing',shape,project,glass,black,.012,.33,21)
        line('B pillar',[flank(x,z,s,.011) for x,z in [(3.013,.96),(3.122,1.226)]],.013,black)
        line('Window seal',[flank(x,sill(x)+.018,s,.006) for x in seq(1.81,3.037,38)],.009,black)

def wheel(i,s):
    x,y = AX[i],TRACK[i]
    w = .1525 if i==0 else .1575
    def pos(a,r,t):
        return (x+r*cos(a),s*(y+t),max(.0005,R+r*sin(a)))
    def spin(name,profile,mat,steps=112):
        surface(name,[[pos(a,r,t) for a in seq(0,2*pi,steps,endpoint=False)]
                      for r,t in profile],mat,True,reverse=s>0)
    tread = [(.254,-w+.014),(.295,-w),(.323,-w+.004),(.34,-w+.018)]
    for v in (-.102,-.054,.017,.084):
        tread.extend([(R,v-.005),(R-.005,v-.004),(R-.005,v+.004),(R,v+.005)])
    tread.extend([(.344,w-.022),(.337,w-.012),(.327,w-.006),(.299,w),
                  (.294,w-.001),(.287,w),(.271,w),(.261,w-.007),(.253,w-.01)])
    spin('Track rubber',tread,rubber,160)
    for r in (.27,.274,.309,.316):
        spin('Sidewall rib',[(r,w-.002),(r+.001,w+.0005),(r+.002,w-.002)],rubber)
    spin('Barrel',[(.26,-w),(.26,w-.006),(.251,w-.003),(.241,w-.009),(.239,-w)],metal)
    spin('Turned lip',[(.255,w-.005),(.253,w-.0025),(.251,w-.004)],alloy)
    rotor = .185 if i else .21
    spin('Brake disc',[(.06,.061),(rotor,.061),(rotor,.085),(.065,.085)],ceramic)
    spin('Brake hat',[(.098,.084),(.096,.092),(.033,.094)],metal)
    for j in range(36):
        for k in range(3):
            a = (j+k*.19)*pi/18
            line('Drilling',[pos(a,rotor-.015-k*.017,t) for t in (.084,.086)],.0036,dark)
    block('Brake caliper', (x+rotor-.028,s*(y+.076),R+.016),(.081,.069,.207),green,.026)
    spin('Hub',[(.001,.065),(.084,.072),(.082,.111),(.043,.119),(.001,.119)],metal)
    spin('Cap',[(.001,.12),(.033,.12),(.031,.124),(.001,.124)],black)
    for k in range(5):
        a = k*2*pi/5
        line('Wheel stud',[pos(a,.053,t) for t in (.116,.128)],.009,alloy)
    for j in range(5):
        a = j*2*pi/5+.30
        for sign in SIDES:
            rows = []
            for r,d,b,t in [(.064,.132,.026,.116),(.107,.168,.024,.122),
                              (.145,.261,.013,.131),(.236,.375,.011,.146),(.251,.38,.014,.144)]:
                rows.append([pos(a+sign*d+f*b/r,r,t-h) for f,h in
                             [(-1,.032),(-1,.004),(-.77,0),(.77,0),(1,.004),(1,.032)]])
            surface('Forged split spoke',rows,metal,True)
    for a in seq(0,2*pi,84,endpoint=False):
        line('Shoulder sipe',[pos(a,.344,w-.022),pos(a+.032,.345,w-.044)],.00105,dark)

def details():
    for s in SIDES:
        # Door shutlines and lower scallop, traced on the quarter loft.
        p = [(1.685,.902),(1.612,.828),(1.58,.724),(1.59,.41),(1.641,.226),
             (2.787,.22),(2.87,.264),(2.932,.354),(3.086,.755),(3.028,.931)]
        line('Door gap',[side(x,z,s,.002) for a,b in zip(p,p[1:]) for x,z in seq(a,b,24)],.0027,dark)
        line('Belt molding',[side(x,belt(x)-.007,s,.002) for x in seq(1.60,3.053,65)],.003,black)
        oval('Handle cup',side(2.925,.806,s,.001),(.111,.012,.026),black)
        block('Release',side(2.927,.811,s,.019),(.203,.032,.029),black,.011)
        line('Mirror stem',[(1.744,s*.808,.91),(1.77,s*.947,.952)],.026,black)
        block('Mirror housing',(1.771,s*.998,.982),(.139,.203,.088),black,.036)
        block('Mirror glass',(1.841,s*1.001,.983),(.006,.169,.063),metal,.003)
        line('Indicator',[(1.705,s*.945,.968),(1.706,s*1.062,.968)],.0035,alloy)
        rows = []
        for x in seq(1.4,3.35,70):
            k = ease(1.42,1.74,x)*ease(3.34,3.05,x)
            rows.append([(x,s*y,z) for y,z in [(.79,.233),(.909,.23-.041*k),(.944,.154),
                          (.979-.027*k,.129),(.976-.026*k,.105),(.736,.122)]])
        surface('Rocker blade',rows,black,True)
        for a,z,m in [(.499,.393,amber[s]),(4.174,.394,red)]:
            line('Marker',[side(a+(.019 if a<1 else -.021)*t,z+.06*t,s,.004) for t in seq(-1,1,12)],.008,m)
        line('Hood seam',[top(x,s*(.647+.106*x/1.7),.0015) for x in seq(.10,1.625,90)],.0022,dark)
        line('Fender break',[side(x,.714+.088*(x-.38),s,.002) for x in seq(.16,.635,25)],.002,dark)
        for x0,x1 in [(1.417,1.461),(1.463,1.502)]:
            panel('Fender emblem',[(x0,.757),(x1,.757),(x1,.697),(x0,.697)],
                  lambda x,z:side(x,z,s,.004),metal,black,.0013)
    line('Fuel flap',[side(4.098+.093*cos(t),.843+.093*sin(t),-1,.0015)
                      for t in seq(0,2*pi,65)],.0021,black)

def nose(y,z,d=.005):
    return end(y,z,False,d)

def grille(name,pts,pitch,shade=metal):
    # Recess liner and a hexagonal open lattice projected onto the bumper.
    rim = panel(name,pts,lambda y,z:nose(y,z,.008),dark,trim,.011,.115,19)
    line(name+' lip',[(x-.008,y,z) for x,y,z in rim],.0045,black,True)
    poly = rounded(pts,.105)
    lo,hi = poly.min(0),poly.max(0)
    def inside(p):
        cross = [(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]) for a,b in zip(pts,pts[1:]+pts[:1])]
        return min(cross)>-.00001 or max(cross)<.00001
    verts,faces=[],[]
    for j,z in enumerate(np.arange(lo[1]+pitch*.33,hi[1],pitch*.302)):
        for i in range(-42,43):
            y = (i+.5*(j%2))*pitch*1.5
            if not lo[0]<y<hi[0] or not inside((y,z)):
                continue
            v = len(verts)
            for k,d in [(1,.021),(.886,.022),(.868,.012)]:
                for a in range(6):
                    yy = y+pitch*.50*k*cos(a*pi/3)
                    zz = z+pitch*.348*k*sin(a*pi/3)
                    verts.append(nose(yy,zz,d))
            for h in (0,6):
                for a in range(6):
                    b = (a+1)%6
                    faces.append(tuple(v+h+t for t in (a,b,b+6,a+6)))
    mesh(name+' lattice',verts,faces,shade,True)

def fascia():
    grille('Upper grille',[(-.384,.773),(.384,.773),(.37,.575),(-.37,.575)],.064)
    grille('Lower intake',[(-.529,.443),(.529,.443),(.472,.205),(-.472,.205)],.069)
    shield('Front shield',lambda y,z,d:nose(y,z,d+.024),(0,.674),.168,-1,black,badge_front,metal,.005)
    for s in SIDES:
        def project(d):
            return lambda y,z:nose(s*y,z,d)
        def local(name,pts,d,m,edge=None,r=.003):
            panel(name,pts,project(d),m,edge,r,.10,15)
        local('Intake return',[(.37,.775),(.578,.772),(.535,.641),(.496,.58),(.364,.57)],.012,trim,black,.005)
        local('Ram air',[(.382,.77),(.508,.765),(.484,.587),(.386,.583)],.017,dark,metal,.005)
        local('Corner blade',[(.537,.451),(.854,.571),(.871,.187),(.565,.166),(.493,.213)],.009,black,trim,.009)
        grille('Brake duct',[(s*y,z) for y,z in [(.603,.414),(.823,.504),(.831,.228),(.655,.225),(.591,.262)]],.034,trim)
        local('Optical bezel',[(.508,.76),(.834,.757),(.856,.723),(.807,.643),(.561,.638)],.016,black,black,.005)
        for j in range(3):
            u = .55+.09*j
            local('Projector',[(u,.729),(u+.075,.726),(u+.068,.657),(u+.015,.657)],.021,trim,metal,.002)
            local('Projector lens',[(u+.009,.71),(u+.065,.708),(u+.053,.669),(u+.02,.669)],.025,projector,alloy,.002)
            line('LED signature',[nose(s*y,.747-.032*(y-.55),.03) for y in seq(u-.005,u+.072,10)],.008,led)
            line('Projector highlight',[nose(s*y,.69,.029) for y in seq(u+.024,u+.048,5)],.003,projector)
        # Low beam dips below the horizon, high beam runs level and tighter.
        for label,y,drop,angle,powers in (('Low beam',.63,-.075,92,{'low':130}),('High beam',.74,-.012,26,{'high':420})):
            beam(label+' '+SIDE[s],nose(s*y,.69,.075),(-1,s*.03,drop),powers,angle)
        def wrap_lamp(x,z):
            return side(x,z,s,.006)
        panel('Corner lens',[(.001,.754),(.384,.761),(.154,.646),(.001,.643)],
              wrap_lamp,glass,black,.004,.07)
        panel('Corner reflector',[(.026,.74),(.33,.743),(.169,.679),(.07,.672)],
              lambda x,z:side(x,z,s,.011),metal,None,.003,.07)
        line('Marker light',[side(x,.73,s,.015) for x in seq(.005,.289,15)],.004,led)
        line('Bumper fold',[nose(s*y,.469+.115*ease(.475,.88,y),.003) for y in seq(.49,.874,50)],.0022,black)
        line('Hood shutline',[nose(s*y,.766-.009*y,.003) for y in seq(0,.806,50)],.002,black)
        # Flush hood pins
        panel('Hood latch',[(.235,s*.478),(.255,s*.55),(.413,s*.567),(.408,s*.501)],
              lambda x,y:top(x,y,.004),trim,black,.003,.35)
        line('Pin',[top(x,s*.525,.011) for x in (.287,.321)],.006,alloy)
        # Side fences flow back into the wheel openings.
        surface('Corner air curtain',[[side(x,z,s,.007) for x in seq(.005,.09,9)]
                                       for z in seq(.15,.557,23)],trim)
    surface('Chin splitter', [[(sweep(0,y,.16)+dx,y,z) for y in seq(-.918,.918,120)]
                              for dx,z in [(.13,.175),(-.04,.158),(-.061,.143),(-.058,.118),(.16,.107)]],trim,True)
    # Heat extractor, transverse vanes, raised leading edge and painted hood ridges.
    vent = [(.523,-.341),(.523,.341),(1.302,.285),(1.302,-.285)]
    panel('Hood heat extractor',vent,lambda x,y:top(x,y,.006),dark,black,.009,.08,23)
    for x in seq(.592,1.251,9):
        w = .332-.076*(x-.59)
        surface('Vent vane',[[top(x+dx,y,dz) for y in seq(-w,w,42)]
                              for dx,dz in [(-.035,.012),(-.028,.03),(.019,.018),(.028,.009)]],trim)
    for s in SIDES:
        line('Vane rail',[top(x,.153*s,.034) for x in seq(.606,1.305,38)],.005,black)

def rear_body():
    def skin(pts,mat,d=.006,edge=None,r=.004):
        panel('Deck fascia',pts,lambda y,z:end(y,z,True,d),mat,edge,r,.10,24)
    # Trunk shut lines continue from the outer tail lamps.
    skin([(-.54,.976),(.54,.976),(.485,.749),(.34,.725),(-.34,.725),(-.485,.749)],paint,.006,black,.003)
    skin([(-.38,.599),(.38,.599),(.444,.421),(-.444,.421)],trim,.008,black,.006)
    skin([(-.243,.58),(.243,.58),(.243,.448),(-.243,.448)],black,.013,metal,.003)
    nameplate(spec['name'],lambda y,z,d:end(y,z,True,.013+d),(0,.514),(.41,.060),letters)
    skin([(-.885,.439),(-.776,.487),(-.517,.454),(-.399,.401),
          (.399,.401),(.517,.454),(.776,.487),(.885,.439),(.86,.217),(-.86,.217)],trim,.019,black,.009)
    skin([(-.824,.343),(.824,.35),(.804,.154),(-.804,.154)],black,.027,trim,.008)
    for s in SIDES:
        def pair(points,material,d,edge=None,r=.003):
            skin([(y*s,z) for y,z in points],material,d,edge,r)
        pair([(.455,.974),(.824,.962),(.89,.865),(.824,.76),(.462,.747),(.512,.856)],black,.016,trim,.007)
        for j in range(3):
            u = .505+.113*j
            led_shape = [(u,.947),(u+.072,.949),(u+.129,.857),
                         (u+.066,.77),(u-.012,.767),(u+.045,.859)]
            pair(led_shape,red,.028,red,.006)
            for v in (.016,.037,.054):
                path = [(u+v,.941),(u+v+.055,.857),(u+v-.008,.778)]
                line('Tri-bar light', [end(y*s,z,True,.036) for a,b in zip(path,path[1:])
                                       for y,z in seq(a,b,11)],.007,tail[s])
        pair([(.485,.42),(.556,.446),(.773,.454),(.813,.431)],red,.029,black,.004)
        for j in range(2):
            y = .496+.147*j
            shape = rounded([(y,.319),(y+.118,.319),(y+.158,.176),(y+.042,.176)],.29)
            lip = [(end(s*b,c,True,.064)[0],s*b,c) for b,c in shape]
            line('Titanium exhaust bevel',lip,.0085,metal,True)
            line('Polished rim',[(a+.006,b,c) for a,b,c in lip],.002,alloy,True)
            surface('Exhaust bore',[lip,[(a-.068,b,c) for a,b,c in lip]],trim,True)
            mesh('Exhaust shadow',[(a-.014,b,c) for a,b,c in lip],[tuple(range(len(lip)))],dark,False)
        for y in (.145,.326,.437):
            block('Diffuser vane',(L-.206,s*y,.182),(.36,.016,.139),trim,.005)
        line('Deck edge',[top(x,s*(.503+.13*(x-4.03)),.002) for x in seq(4.03,L,32)],.002,black)
    shield('Rear shield',lambda y,z,d:end(y,z,True,d+.008),(0,.856),.150,1,black,badge_rear,metal,.004)
    for s in SIDES:
        pair_label = [(s*.42,.283),(s*.39,.292),(s*.31,.31)]
        line('Apron contour',[end(y,z,True,.043) for y,z in pair_label],.004,metal)
    # Antenna and the short side returns on the lower apron.
    panel('Antenna fin',[(3.11,1.325),(3.243,1.38),(3.27,1.29)],
          lambda x,z:(x,0,z),black,black,.009)
    for s in SIDES:
        panel('Fender extension',[(4.105,.167),(4.573,.235),(4.765,.47),(4.811,.462),
                                  (4.80,.221),(4.393,.147)],
              lambda x,z:side(x,z,s,.008),trim,black,.004,.15,16)
    # Track Pack elevated aerofoil, tapered supports and end plates.
    def wing_point(y,t):
        f = (y/.889)**2
        return (4.39+.116*f+t*(.31-.049*f),y,
                1.16+.018*f+.04*t-.016*sin(pi*t))
    rows = []
    for y in seq(-.889,.889,81):
        rows.append([wing_point(y,t) for t in seq(0,1,26)]+
                    [(x,v,z-.013-.019*sin(pi*t)) for t in seq(1,0,26)
                     for x,v,z in [wing_point(y,t)]])
    surface('Carbon wing',rows,black,True)
    for s in SIDES:
        for j in (0,1):
            panel('Swan neck',[(4.426,1.034),(4.66,1.058),(4.593,1.086),
                  (4.531,1.132),(4.653,1.16),(4.60,1.172),(4.442,1.155),(4.511,1.092)],
                  lambda x,z:(x,s*(.463+.021*j),z),trim,black,.008,.05)
        panel('Wing endplate',[(4.463,1.235),(4.80,1.25),(4.718,1.119),(4.368,1.107)],
              lambda x,z:(x,s*.888,z),trim,black,.006,.18)


def studio():
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new('Stage')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (.35,.4,.5,1)
    bg.inputs[1].default_value = .38
    ground = material('Smoked concrete',(.067,.077,.092),.279,.15)
    # Seamless radial sweep with a flat contact patch below the tires.
    profile = [(.001,-.0006),(8,-.0006)]
    profile += [(8+4*sin(a),4*(1-cos(a))-.0006) for a in seq(.01,pi/2,65)]
    profile += [(12,18)]
    surface('Cyclorama', [[(2.4+r*cos(a),r*sin(a),z) for a in seq(0,2*pi,140,endpoint=False)]
                          for r,z in profile],ground,True,True)
    def softbox(loc,size,power,tint=(1,1,1),target=(2.4,0,.6)):
        l = bpy.data.lights.new('Softbox','AREA')
        l.shape='RECTANGLE'
        l.size,l.size_y=size
        l.energy=power
        l.color=tint
        o=bpy.data.objects.new('Softbox',l)
        sc.collection.objects.link(o)
        o.location=loc
        o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    softbox((1,-2,5.9),(5.8,2.45),920)
    softbox((3,4,3.3),(6,.71),1080,(.78,.87,1))
    softbox((2.35,-6.3,2.25),(7,.52),485,(.84,.91,1))
    softbox((-3.1,3.8,5.55),(3.9,1.1),320,(1,.92,.83))
    softbox((7,-.4,3.5),(3,1.7),735)
    softbox((-4.6,-3.2,1.85),(1.1,2.4),195,(.86,.91,1))
    camera=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
    sc.collection.objects.link(camera)
    sc.camera=camera
    sc.render.engine='CYCLES'
    sc.cycles.samples=int(os.getenv('SAMPLES',12))
    sc.cycles.use_denoising=os.getenv('DENOISE','0')=='1'
    sc.cycles.max_bounces=6
    sc.cycles.sample_clamp_indirect=5
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.use_persistent_data=True
    sc.render.resolution_x=int(os.getenv('WIDTH',850))
    sc.render.resolution_y=round(sc.render.resolution_x*.5625)
    views={'hero':(-5.79,-6.78,1.41,62),'side':(2.42,-12.1,1.02,75),
           'front':(-5.66,0,1.04,66),'rear':(10.55,0,1.06,66),
           'back':(9.1,-7.29,1.38,62),'high':(-3.56,-6.56,4.05,54)}
    views.update({'ortho-side':(L/2,-8,.69,5.55),'ortho-top':(L/2,0,8,5.55),
                  'ortho-front':(-6,0,.69,3.07),'ortho-rear':(10,0,.69,3.07)})
    out=Path(os.getenv('SPRINT_HEAVY','_out')).resolve() / VEHICLE.relative_to(ROOT)
    out.mkdir(parents=True,exist_ok=True)
    def aim(view):
        x,y,z,lens=views[view]
        camera.data.lens=lens
        camera.location=(x,y,z)
        target=Vector((2.19 if view in ('hero','high') else 2.57 if view=='back' else 2.42,0,.69))
        camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.type='PERSP'
        if view.startswith('ortho-'):
            camera.data.type='ORTHO'
            camera.data.ortho_scale=lens
            camera.rotation_euler={'ortho-side':(pi/2,0,0),'ortho-top':(0,0,0),
                                   'ortho-front':(pi/2,0,-pi/2),'ortho-rear':(pi/2,0,pi/2)}[view]
        sc.render.filepath=str(out/(view+'.png'))
    aim('hero')
    sc.render.film_transparent=False
    sc.unit_settings.system='METRIC'
    bpy.context.view_layer.update()
    for ob in sc.objects:
        if ob.type=='MESH':
            assert all(math.isfinite(c) for corner in ob.bound_box for c in corner), ob.name
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='MATERIAL'
    bpy.ops.object.select_all(action='DESELECT')
    if os.getenv('SAVE'):
        sc.render.filepath='//hero.png'
        samples=sc.cycles.samples
        sc.cycles.samples=128
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'Dark-Horse-SC-2026.blend'),compress=True)
        sc.cycles.samples=samples
    for view in os.getenv('VIEWS','hero,side,back').split(','):
        aim(view)
        bpy.ops.render.render(write_still=True)

def group(name,fn,*args):
    scene=bpy.context.scene
    known=set(scene.objects)
    fn(*args)
    coll=bpy.data.collections.new(name)
    scene.collection.children.link(coll)
    for obj in set(scene.objects)-known:
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        coll.objects.link(obj)

group('Body',shell)
group('Glazing and roof',cabin)
for idx in range(2):
    for sign in SIDES:
        group(('Front' if idx==0 else 'Rear')+(' -Y' if sign<0 else ' +Y'),wheel,idx,sign)
group('Trim',details)
group('Front fascia',fascia)
group('Rear body',rear_body)
studio()
