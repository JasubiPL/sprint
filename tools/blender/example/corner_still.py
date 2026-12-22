"""Cuadro de referencia: dos autos en una curva.

python corner_still.py <muestras> <ancho> <salida.png> [recorte x0,x1,y0,y1 de 0 a 1]
"""
import os,sys,time,math,random,numpy as np,bpy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import car_base as car, car_detail as car2, track_kit as race
from track_kit import pos,cen,ribbon,N,link,S1,R0,ANG
from car_base import mat,prim,box
from car_detail import G
from mathutils import Vector,Euler
D=car.OUT; FPS=24
RUB=(.012,.012,.012)
def asphalt2():
    m=mat('asphalt',rough=.8); k=G(m); uv=k.n('UVMap').outputs[0]; g=k.n('NewGeometry').outputs[0]; q=k.n('SeparateXYZ',{0:uv}); s,d=q.outputs[0],q.outputs[1]
    vo=k.n('TexVoronoi',{'Vector':g,'Scale':95}); cell=k.n('SeparateColor',{0:vo.outputs['Color']}).outputs[0]; ds=vo.outputs['Distance']
    c=k.mix(cell,(.030,.029,.028),(.105,.101,.095)); c=k.mix(k.rng(ds,.38,.62),c,(.014,.014,.014)); c=k.mix(k.m('GREATER_THAN',cell,.93),c,(.22,.20,.18))
    big=k.noise(g,.35,6,.6); c=k.mix(k.m('MULTIPLY',k.rng(big,.35,.7),.5),c,(.085,.080,.074))
    # resurfaced patches with a tar seam
    pv=k.n('CombineXYZ',{0:k.m('MULTIPLY',s,.055),1:k.m('MULTIPLY',d,.21)}).outputs[0]; br=k.n('TexVoronoi',{'Vector':pv,'Scale':1.3},distance='CHEBYCHEV'); pr=k.n('SeparateColor',{0:br.outputs['Color']}).outputs[1]
    c=k.mix(k.m('MULTIPLY',k.m('GREATER_THAN',pr,.72),.55),c,(.022,.022,.023))
    wob=k.m('MULTIPLY',k.m('SUBTRACT',k.noise(g,1.1,4),.5),.12)
    seam=0
    for off in(-2.1,1.75): seam=k.m('MAXIMUM',seam,k.rng(k.m('ABSOLUTE',k.m('ADD',k.m('SUBTRACT',d,off),wob)),.045,.03))
    ck=k.n('TexVoronoi',{'Vector':k.n('VectorMath',{0:g,1:k.n('CombineXYZ',{0:k.m('MULTIPLY',wob,3)}).outputs[0]},operation='ADD').outputs[0],'Scale':.42},feature='DISTANCE_TO_EDGE').outputs[0]
    crack=k.m('MULTIPLY',k.rng(ck,.011,.004),k.rng(k.noise(g,.22,3),.50,.60)); seam=k.m('MAXIMUM',seam,crack); c=k.mix(k.m('MULTIPLY',seam,.9),c,(.008,.008,.008))
    # rubber line + individual skid marks
    st=k.noise(k.n('CombineXYZ',{0:k.m('MULTIPLY',s,.02),1:k.m('MULTIPLY',d,3.2)}).outputs[0],1.7,6,.7); ln=k.rng(k.m('ABSOLUTE',k.m('ADD',d,.8)),4.8,.8); rb=k.m('MULTIPLY',k.m('MULTIPLY',ln,k.rng(st,.36,.62)),.60)
    rnd=random.Random(4); sk=0
    for i in range(9):
        d0=rnd.uniform(-5,5); s0=rnd.uniform(525,600); L=rnd.uniform(9,30); a=rnd.uniform(-.0035,.0035)
        t=k.m('SUBTRACT',s,s0); path=k.m('ADD',k.m('MULTIPLY',k.m('MULTIPLY',t,t),a),d0); e=k.m('SUBTRACT',d,path); lm=k.m('MULTIPLY',k.rng(t,0,3),k.rng(t,L,L-6))
        for w in(-.8,.8): sk=k.m('MAXIMUM',sk,k.m('MULTIPLY',k.rng(k.m('ABSOLUTE',k.m('SUBTRACT',e,w)),.13,.09),lm))
    sk=k.m('MULTIPLY',sk,k.rng(k.noise(k.n('CombineXYZ',{0:k.m('MULTIPLY',s,.3),1:k.m('MULTIPLY',d,22)}).outputs[0],1,4,.7),.30,.60)); rb=k.m('MAXIMUM',rb,k.m('MULTIPLY',sk,.85))
    c=k.mix(rb,c,RUB)
    ad=k.m('ABSOLUTE',d); wl=k.m('MULTIPLY',k.m('MULTIPLY',k.m('GREATER_THAN',ad,6.70),k.m('LESS_THAN',ad,6.88)),k.rng(k.noise(g,9,6,.75),.36,.50)); c=k.mix(k.m('MULTIPLY',wl,.92),c,(.55,.54,.50))
    du=k.m('MULTIPLY',k.rng(ad,4.4,7),k.rng(k.noise(g,.8,6,.7),.35,.75)); c=k.mix(k.m('MULTIPLY',du,.35),c,(.20,.165,.12)); k.l(c,'Base Color')
    k.l(k.m('SUBTRACT',.86,k.m('MULTIPLY',rb,.36)),'Roughness'); h=k.m('ADD',k.m('MULTIPLY',ds,-1),k.m('MULTIPLY',cell,.5)); h=k.m('MULTIPLY',h,k.m('SUBTRACT',1,k.m('MULTIPLY',k.m('MAXIMUM',rb,wl),.6)))
    b1=k.n('Bump',{'Strength':.8,'Distance':.0045,'Height':h}).outputs[0]; k.l(k.n('Bump',{'Strength':.35,'Distance':.05,'Height':big,'Normal':b1}).outputs[0],'Normal'); return m
def kerbmat():
    m=mat('kerb',rough=.5); k=G(m); q=k.n('SeparateXYZ',{0:k.n('UVMap').outputs[0]}); s,d=q.outputs[0],q.outputs[1]; g=k.n('NewGeometry').outputs[0]
    f=k.m('GREATER_THAN',k.m('FRACT',k.m('DIVIDE',s,3.)),.5); c=k.mix(f,(.40,.016,.013),(.58,.57,.53)); c=k.mix(k.m('MULTIPLY',k.rng(k.noise(g,1.5,5),.3,.8),.35),c,(.32,.24,.20))
    chip=k.rng(k.noise(g,5,9,.78),.56,.60); c=k.mix(chip,c,(.23,.22,.20)); st=k.noise(k.n('CombineXYZ',{0:k.m('MULTIPLY',s,.10),1:k.m('MULTIPLY',d,7)}).outputs[0],2,5,.7); c=k.mix(k.m('MULTIPLY',k.rng(st,.45,.68),.80),c,(.020,.019,.018)); k.l(c,'Base Color')
    j=k.m('LESS_THAN',k.m('FRACT',k.m('DIVIDE',s,1.5)),.012); rib=k.m('ABSOLUTE',k.m('SUBTRACT',k.m('FRACT',k.m('DIVIDE',s,.18)),.5)); k.l(k.n('Bump',{'Strength':.8,'Distance':.02,'Height':k.m('SUBTRACT',k.m('SUBTRACT',rib,k.m('MULTIPLY',chip,.25)),j)}).outputs[0],'Normal'); return m
def people(rows,wid,rise,dep,seed,fill=.8):
    """spectators with shoulders, arms, necks, hair or caps; seated and standing"""
    r=random.Random(seed); v=[];f=[];c=[]
    pal=[(.30,.02,.02),(.42,.42,.40),(.02,.03,.09),(.02,.02,.022),(.28,.20,.07),(.16,.16,.17),(.05,.09,.15),(.40,.38,.34),(.03,.03,.035),(.07,.08,.05),(.18,.13,.09),(.10,.02,.03),(.05,.12,.10)]
    skin=[(.40,.23,.15),(.24,.12,.07),(.46,.29,.20),(.13,.065,.04)]; hair=[(.012,.009,.007),(.04,.022,.012),(.14,.09,.04),(.10,.10,.10)]
    def loft(secs,col,n=8):
        o=len(v)
        for (x,y,z,a,b) in secs:
            for i in range(n): t=2*math.pi*i/n; v.append((x+a*math.cos(t),y+b*math.sin(t),z)); c.append(col)
        for l in range(len(secs)-1): f.extend([(o+l*n+i,o+l*n+(i+1)%n,o+(l+1)*n+(i+1)%n,o+(l+1)*n+i) for i in range(n)])
        f.append(tuple(o+(len(secs)-1)*n+i for i in range(n)))
    def limb(p,q,ra,rb,col):
        o=len(v); p,q=Vector(p),Vector(q); t=(q-p).normalized(); u=t.orthogonal().normalized(); w=t.cross(u)
        for P,R in((p,ra),(q,rb)):
            for i in range(6): a=i*math.pi/3; v.append(tuple(P+u*R*math.cos(a)+w*R*math.sin(a))); c.append(col)
        f.extend([(o+i,o+(i+1)%6,o+6+(i+1)%6,o+6+i) for i in range(6)]); f.append(tuple(o+6+i for i in range(6)))
    for R in range(rows):
        x=.3
        while x<wid:
            x+=.50+r.uniform(-.04,.10)
            if r.random()>fill: continue
            st=r.random()<.35; k=r.uniform(.92,1.08); y=R*dep+.40+r.uniform(-.08,.08); z=R*rise+(.86 if st else .42); X=x; sh=r.choice(pal); pa=r.choice([(.02,.025,.05),(.02,.02,.02),(.13,.11,.08)]); sk=r.choice(skin); ln=r.uniform(-.06,.06); fw=-r.uniform(.0,.10)
            if st: limb((X-.09,y,z),(X-.10,y,z-.84),.085,.055,pa); limb((X+.09,y,z),(X+.10,y,z-.84),.085,.055,pa)
            else: limb((X-.10,y,z),(X-.11,y-.40,z+.02),.085,.065,pa); limb((X+.10,y,z),(X+.11,y-.40,z+.02),.085,.065,pa); limb((X-.11,y-.40,z),(X-.11,y-.42,z-.40),.06,.045,pa); limb((X+.11,y-.40,z),(X+.11,y-.42,z-.40),.06,.045,pa)
            T=.52*k; loft([(X,y,z-.02,.155,.115),(X+ln*.5,y+fw*.5,z+T*.5,.165,.12),(X+ln,y+fw,z+T*.82,.205,.115),(X+ln,y+fw,z+T*.97,.15,.09),(X+ln,y+fw,z+T*1.02,.055,.055)],sh)
            hx,hy,hz=X+ln+r.uniform(-.03,.03),y+fw-.02,z+T+.17
            loft([(hx,hy,hz-.15,.05,.05),(hx,hy-.01,hz-.10,.062,.075),(hx,hy,hz-.02,.077,.092),(hx,hy,hz+.05,.075,.090),(hx,hy,hz+.10,.045,.055)],sk); ha=r.choice(hair) if r.random()<.6 else r.choice(pal)
            loft([(hx,hy+.012,hz+.015,.083,.098),(hx,hy+.012,hz+.07,.078,.094),(hx,hy+.01,hz+.118,.042,.055)],ha)
            pose=r.random()
            for sg in(-1,1):
                s0=(X+ln+sg*.19,y+fw,z+T*.86)
                if pose<.10: el=(s0[0]+sg*.10,s0[1]-.05,s0[2]+.22); ha_=(el[0]-sg*.03,el[1]-.03,el[2]+.25)
                elif pose<.32: el=(s0[0]+sg*.05,s0[1]-.12,s0[2]-.20); ha_=(X+ln+sg*.07,s0[1]-.30,s0[2]+.10)
                else: el=(s0[0]+sg*.06,s0[1]-.04,s0[2]-.27); ha_=(X+ln+sg*.10,s0[1]-.24,s0[2]-.36)
                limb(s0,el,.052,.042,sh); limb(el,ha_,.038,.03,sk if r.random()<.6 else sh)
    return race.colmesh('people',v,f,c,race.attrmat('people',.85))
def runoff():
    m=mat('runoff',rough=.7); k=G(m); g=k.n('NewGeometry').outputs[0]; q=k.n('SeparateXYZ',{0:k.n('UVMap').outputs[0]}); s,d=q.outputs[0],q.outputs[1]
    vo=k.n('TexVoronoi',{'Vector':g,'Scale':95}); cell=k.n('SeparateColor',{0:vo.outputs['Color']}).outputs[0]
    c=k.mix(k.rng(k.noise(g,.6,5),.3,.7),(.030,.085,.17),(.045,.115,.21)); worn=k.rng(k.noise(g,7,9,.8),.55,.61); c=k.mix(worn,c,(.075,.073,.07)); c=k.mix(k.m('MULTIPLY',cell,.35),c,(.02,.03,.045))
    st=k.noise(k.n('CombineXYZ',{0:k.m('MULTIPLY',s,.07),1:k.m('MULTIPLY',k.m('ADD',d,k.m('MULTIPLY',s,.05)),4)}).outputs[0],1.6,5,.7); c=k.mix(k.m('MULTIPLY',k.rng(st,.52,.66),.75),c,(.016,.016,.018))
    c=k.mix(k.m('MULTIPLY',k.rng(k.noise(g,1.3,7,.72),.42,.68),.65),c,(.26,.21,.15)); k.l(c,'Base Color'); k.l(k.n('Bump',{'Strength':.6,'Distance':.004,'Height':vo.outputs['Distance']}).outputs[0],'Normal'); return m
def world_corner():
    grass=race.simple('grass',(.020,.032,.007),(.060,.075,.020),9,.95,.12,(.11,.095,.045)); grav=race.simple('gravel',(.16,.125,.085),(.40,.33,.25),16,.95,.3,(.24,.20,.145),1); conc=race.simple('conc',(.22,.22,.21),(.36,.35,.33),5,.85); green=runoff()
    aL,aR=race.ads(); a,b=420,S1+R0*ANG+150; BL=lambda s:11+21*max(0,min(1,(s-430)/60)); BR=lambda s:-10-14*max(0,min(1,(s-430)/60)); steel=mat('steel',(.25,.26,.27),.5,.7)
    prim('land',[(-1500,-1500,-.06),(2000,-1500,-.06),(2000,1500,-.06),(-1500,1500,-.06)],[(0,1,2,3)],grass); ribbon('trk',a,b,[(-7,0),(0,0),(7,0)],mat('asphalt'),1)
    for sg in(1,-1): ribbon('kf',a,b,[(sg*7,.0),(sg*7.12,.03),(sg*7.6,.055),(sg*8.3,.075),(sg*8.42,.0)],mat('kerb'),.5)
    ribbon('ro',a,b,[(8.42,.0),(11.5,.0)],green); ribbon('gv',a,b,lambda s:[(11.5,0),(max(11.6,BL(s)-4),.02)],grav); ribbon('ri',a,b,[(-10.0,.0),(-8.42,.0)],green)
    for df,sd,m in((BL,1,aL),(BR,-1,aR)): ribbon('wl',a,b,lambda s:[(df(s),0),(df(s),1.0)],conc); ribbon('wt',a,b,lambda s:[(df(s),1.0),(df(s)+sd*.35,1.0)],conc)
    race.fence(a,b,BL,1)
    # corrugated double guard rail in front of a belt-faced tyre wall
    rl=car2.dirty('rail',(.34,.35,.36),.42,1,0,.5,3,(.20,.13,.08)); ty=[car.lathe('tw',[(.17,0),(.17,.05),(.29,.0),(.325,.05),(.325,.19),(.29,.24),(.17,.19)],m,20) for m in(car2.dirty('twb',(.022,.022,.022),.85,0,0,.7,4),car2.dirty('tww',(.45,.44,.41),.7,0,0,.75,4),car2.dirty('twr',(.33,.02,.015),.7,0,0,.6,4))]
    for o in ty: o.rotation_euler=(math.radians(90),0,0); bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.rotation_euler=(0,0,0); o.location=(0,0,-60)
    r=random.Random(3); i=0
    for s in np.arange(488,S1+R0*ANG+20,.50):
        i+=1; 
        for q in range(2):
            for z in range(4): k=0 if (i//9)%3 else (1 if (i//27)%2 else 2); p=pos(s+q*.25+r.uniform(-.03,.03),BL(s)-1.0-q*.55+r.uniform(-.035,.035),.0+z*.245); o=ty[k].copy(); link(o); o.location=p; o.rotation_euler=(r.uniform(-.05,.05),r.uniform(-.05,.05),r.uniform(0,6))
    # advertising boards behind the fence, slightly misaligned
    for s in np.arange(480,S1+R0*ANG+60,8.7):
        if r.random()<.25: continue
        d=BL(s)+1.6; p0,p1=pos(s,d),pos(s+8.2,d); z0=1.25+r.uniform(-.05,.05); o=prim('ad',[(p0.x,p0.y,z0),(p1.x,p1.y,z0+r.uniform(-.04,.04)),(p1.x,p1.y,z0+1.05),(p0.x,p0.y,z0+1.05)],[(0,1,2,3)],aL); l=o.data.uv_layers.new(name='A'); u0=r.choice([0,2.83,5.67,8.5,11.33,14.17])
        for j,u in enumerate([(u0,0),(u0+8.5*.98,0),(u0+8.5*.98,1.05),(u0,1.05)]): l.data[j].uv=u
    # grandstand set back from the fence, with trees around and behind it
    pp=[people(14,10,.42,.8,j,.78) for j in range(4)]; G0=float(os.environ.get('GS',466))
    v=[];f=[]
    for R in range(14):
        o=len(v); v+=[(0,R*.8,R*.42-.42),(10,R*.8,R*.42-.42),(10,R*.8,R*.42),(0,R*.8,R*.42),(10,R*.8+.8,R*.42),(0,R*.8+.8,R*.42)]; f+=[(o,o+1,o+2,o+3),(o+3,o+2,o+4,o+5)]
    stp=prim('step',v,f,conc); h=cen(G0)[2]; base=pos(G0,BL(G0)+9)
    for j in range(5):
        p=base+Vector((math.cos(h),math.sin(h),0))*(j-2.5)*11.2
        for o in(pp[j%4],stp): q=o.copy(); link(q); q.location=(p.x,p.y,2.0); q.rotation_euler=(0,0,h)
        q=box('sf',0,11.2,-.1,0,-2,.9,conc,0); q.location=(p.x,p.y,2.0); q.rotation_euler=(0,0,h); q=box('rl',0,11.2,-.12,-.07,1.0,1.06,steel,0); q.location=(p.x,p.y,2.0); q.rotation_euler=(0,0,h); 
        for xx in(-.4,): q=box('ps',xx-.12,xx+.12,11.4,11.7,-2,9.6,steel,0); q.location=(p.x,p.y,2.0); q.rotation_euler=(0,0,h)
        q=box('rf',0,11.2,1.5,12.4,9.2,9.5,mat('roof',(.45,.45,.44),.5),0); q.location=(p.x,p.y,2.0); q.rotation_euler=(0,0,h)
    for o in pp+[stp]: o.location=(0,0,-60)
    # grass bank and hedge close the gap under the trees
    ribbon('bank',a,b,lambda s:[(BL(s)+27,-.1),(BL(s)+36,2.6),(BL(s)+60,6.5),(BL(s)+90,9)],grass)
    ribbon('bank2',499,b,lambda s:[(BL(s)+3.2,-.1),(BL(s)+7,1.3),(BL(s)+12,1.9),(BL(s)+27,1.9)],grass)
    T=[race.tree(i) for i in range(7)]
    for i in range(170):
        s=r.uniform(497,b); 
        if s>548: continue
        o=T[i%7].copy(); link(o); k=r.uniform(.24,.42); o.location=pos(s,BL(s)+r.uniform(6,16),.2); o.rotation_euler=(0,0,r.uniform(0,6)); o.scale=(k*1.7,k*1.7,k*r.uniform(.8,1.3))
    for i in range(760):
        s=r.uniform(a+20,b); d=BL(s)+(r.uniform(12,60) if i<420 else r.uniform(45,75)); p=pos(s,d,-.1); q=(p-base); 
        if abs(q.x*math.cos(h)+q.y*math.sin(h))<31 and d<BL(s)+25: continue
        w=(p-pos(565,0)).to_2d().normalized(); az_=math.radians(float(os.environ.get('AZ',118)))
        if w.x*math.sin(az_)+w.y*math.cos(az_)>.80: continue
        o=T[i%7].copy(); link(o); o.location=p; o.rotation_euler=(r.uniform(-.05,.05),r.uniform(-.05,.05),r.uniform(0,6)); k=r.uniform(.6,1.5); o.scale=(k*r.uniform(.85,1.2),k*r.uniform(.85,1.2),k*r.uniform(.85,1.15))
    for o in T:o.location=(0,0,-60)
    # verge weeds against the barrier
    v=[];f=[];c=[]
    for i in range(26000):
        s=r.uniform(490,650); d=BL(s)-r.uniform(2.0,4.2); p=pos(s,d); hh=r.uniform(.08,.32); an=r.uniform(0,6); w=.006; o=len(v); lx,ly=r.uniform(-.09,.09),r.uniform(-.09,.09); g=r.uniform(.6,1.4)
        v+=[(p.x-w*math.cos(an),p.y-w*math.sin(an),0),(p.x+w*math.cos(an),p.y+w*math.sin(an),0),(p.x+lx,p.y+ly,hh)]; c+=[(.09*g,.10*g,.025*g)]*3; f.append((o,o+1,o+2))
    race.colmesh('weeds',v,f,c,race.attrmat('leaf',.7))
def debris():
    rnd=random.Random(8); v=[];f=[];v2=[];f2=[]
    for i in range(5200):
        s=rnd.uniform(520,650); r=rnd.random(); d=rnd.gauss(0,1)*1.0+(5.6 if r<.6 else -6.0)
        if abs(d)>7: d=math.copysign(7-rnd.random()*1.5,d)
        p=pos(s,d); st=rnd.random()<.45; A,B=(v,f) if st else (v2,f2); sz=rnd.uniform(.004,.011)*(1.5 if rnd.random()<.1 else 1); o=len(A); e=rnd.uniform(1,3.5) if not st else 1; an=rnd.uniform(0,6); ca,sa=math.cos(an),math.sin(an)
        for x,y,z in((1,0,.3),(0,1,.25),(-1,0,.3),(0,-1,.25),(0,0,1),(0,0,-.2)): X=x*sz*e*rnd.uniform(.7,1.2);Y=y*sz*rnd.uniform(.7,1.2); A.append((p.x+X*ca-Y*sa,p.y+X*sa+Y*ca,.001+z*sz*.8+sz*.15))
        B.extend([(o+a,o+(a+1)%4,o+4) for a in range(4)])
    prim('stones',v,f,mat('stone',(.26,.23,.19),.9)); prim('marbles',v2,f2,mat('marb',(.014,.014,.014),.85))
def smoke(srcs):
    m=bpy.data.materials.new('vol'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); k=G(m); ob=k.n('TexCoord').outputs['Object']; w=k.n('NewGeometry').outputs[0]
    r=k.n('VectorMath',{0:ob},operation='LENGTH').outputs['Value']; warp=k.noise(w,1.1,3); n=k.noise(w,2.3,6,.62)
    den=k.m('MULTIPLY',k.rng(k.m('ADD',r,k.m('MULTIPLY',k.m('SUBTRACT',warp,.5),.9)),1.0,.25),k.rng(n,.44,.74))
    v=k.n('VolumePrincipled',{'Color':(.88,.86,.84,1),'Density':k.m('MULTIPLY',den,k.m('MULTIPLY',k.n('ObjectInfo').outputs['Alpha'],1.)),'Anisotropy':.35}); t.links.new(v.outputs[0],k.n('OutputMaterial').inputs[1])
    for c,ra,rot,dn in srcs:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1,location=c,rotation=(0,0,rot)); o=bpy.context.object; o.scale=ra; o.data.materials.append(m); o.color=(1,1,1,dn)
def place(c,s,d,v,yaw,rol,pit,steer,t0,ph):
    r=c['root']; R=c['spec']
    for f in(0,1,2):
        ss=s+v*(f-1)/FPS; r.location=pos(ss,d); r.rotation_euler=(0,0,cen(ss)[2]+yaw); r.keyframe_insert('location',frame=f); r.keyframe_insert('rotation_euler',frame=f)
        for h,sp,rad,fr in c['wheels']: sp.rotation_euler=(0,ph+v*(f-1)/FPS/rad,0); sp.keyframe_insert('rotation_euler',frame=f)
    c['ch'].rotation_euler=(rol,pit,0); c['ch'].location=(0,0,-.012)
    for h,sp,rad,fr in c['wheels']:
        if fr: h.rotation_euler=(0,0,steer)
def linear():
    for act in bpy.data.actions:
        for l in act.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation='LINEAR'
def use_gpu(c):
    try: p=bpy.context.preferences.addons['cycles'].preferences
    except KeyError: return
    for kind in('OPTIX','CUDA','METAL','HIP'):
        try: p.compute_device_type=kind
        except TypeError: continue
        p.refresh_devices()
        if any(d.type==kind for d in p.devices):
            for d in p.devices: d.use=d.type==kind
            c.device='GPU'; return
def main(spp,rx,out,border=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); car._m.clear(); sc=bpy.context.scene; T=time.time()
    asphalt2(); kerbmat()
    a=car2.build('red'); b=car2.build('blue'); world_corner(); debris()
    s0=566; V=44
    place(a,s0,-1.6,V,-.050,-.026,.006,-.055,0,.3); place(b,s0-3.6,1.55,V-.5,-.085,-.040,.008,-.02,0,.9)
    h=cen(s0)[2]; f=Vector((math.cos(h),math.sin(h),0)); l=Vector((-f.y,f.x,0)); P0=pos(s0,-1.6)
    cp=P0+f*47+l*float(os.environ.get('CL',13)); cp.z=.95
    cam=link(bpy.data.objects.new('cam',bpy.data.cameras.new('cam'))); sc.camera=cam; cam.data.clip_end=4000; cam.data.lens=float(os.environ.get('LENS',240)); prev=None
    for fr in(0,1,2):
        t=(fr-1)/FPS; ta=(pos(s0+V*t*.97,-1.6)*.60+pos(s0-3.6+V*t*.97,1.55)*.40)+Vector((0,0,.70)); e=(ta-cp).to_track_quat('-Z','Y').to_euler('XYZ',prev) if prev else (ta-cp).to_track_quat('-Z','Y').to_euler(); prev=e.copy(); e.y+=0
        cam.location=cp; cam.rotation_euler=e; cam.keyframe_insert('location',frame=fr); cam.keyframe_insert('rotation_euler',frame=fr)
    b0=(ta-cp).to_2d().normalized(); C=Vector((S1,-R0))
    for q in range(30,220): 
        X=Vector((cp.x,cp.y))+b0*q
        if (X-C).length>R0+32 and q>60: print('>> hits barrier s=',round(S1+R0*math.atan2(X.x-C.x,X.y-C.y),1),'dist',q,'cam d',round((Vector((cp.x,cp.y))-C).length-R0,1)); break
    linear(); cam.data.dof.use_dof=True; cam.data.dof.aperture_fstop=2.8; cam.data.dof.focus_distance=(P0+f*2-cp).length; cam.data.dof.aperture_blades=9
    # tyre smoke and dust trailing from the blue car's loaded rear wheel
    hb=cen(s0-3.6)[2]-.085; fb=Vector((math.cos(hb),math.sin(hb),0)); lb=Vector((-fb.y,fb.x,0)); B=pos(s0-3.6,1.55)
    smoke([(B-fb*2.9+lb*.85+Vector((0,0,.42)),(1.8,.55,.50),hb,2.6),(B-fb*3.2-lb*.85+Vector((0,0,.36)),(1.7,.5,.42),hb,1.8),(B-fb*6.2+lb*.5+Vector((0,0,.75)),(3.2,1.5,.95),hb,.8)])
    # low sun + physical sky + thin cloud
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
    if not [n for n in nt.nodes if n.type=='OUTPUT_WORLD']: nt.links.new(bg.outputs[0],nt.nodes.new('ShaderNodeOutputWorld').inputs[0])
    az=float(os.environ.get('AZ',118)); k=G(nt); sk=k.n('TexSky',sky_type='MULTIPLE_SCATTERING',sun_elevation=math.radians(13),sun_rotation=math.radians(az)); sk.air_density=1.2; sk.aerosol_density=1.6
    g=k.n('TexCoord').outputs['Generated']; q=k.n('SeparateXYZ',{0:g}); z=k.m('ADD',k.m('MAXIMUM',q.outputs[2],0),.10); v=k.n('CombineXYZ',{0:k.m('DIVIDE',q.outputs[0],z),1:k.m('MULTIPLY',k.m('DIVIDE',q.outputs[1],z),2.2)}).outputs[0]
    cl=k.m('MULTIPLY',k.rng(k.noise(v,.55,9,.60),.48,.80),.55); nt.links.new(k.mix(cl,sk.outputs[0],(9.5,8.2,7.0)),bg.inputs[0]); bg.inputs[1].default_value=.10
    sc.render.engine='CYCLES'; c=sc.cycles; use_gpu(c); c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.012; c.adaptive_min_samples=min(48,spp); c.use_denoising=True; c.denoising_quality='HIGH'; c.denoising_prefilter='ACCURATE'
    c.max_bounces=12; c.diffuse_bounces=4; c.glossy_bounces=4; c.transmission_bounces=8; c.volume_bounces=1; c.transparent_max_bounces=24; c.sample_clamp_indirect=6; c.caustics_refractive=False; c.caustics_reflective=False
    r=sc.render; r.resolution_x=rx; r.resolution_y=rx*9//16; r.use_motion_blur=True; r.motion_blur_shutter=.12; r.fps=FPS; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=float(os.environ.get('EV',0)); r.image_settings.file_format='PNG'; r.image_settings.color_depth='16'
    if border: r.use_border=True; r.use_crop_to_border=True; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=border
    sc.frame_set(1); r.filepath=os.path.abspath(out); print('>> scene',round(time.time()-T),flush=True); T=time.time(); bpy.ops.render.render(write_still=True); print('>> render',round(time.time()-T),flush=True)
if __name__=='__main__': main(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],[float(x) for x in sys.argv[4].split(',')] if len(sys.argv)>4 else None)
