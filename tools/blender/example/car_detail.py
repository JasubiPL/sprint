"""Autos completos: pintura, vidrio, faros, ruedas, cabina y piloto."""
import bpy,bmesh,math,random,numpy as np
import car_base as K
from car_base import prim,box,lathe,join,tab,S,W,H,OFF,Atlas,SPEC
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from shapely.geometry import Polygon,LineString,Point
SPEC['red'].update(R=.12,bend=.46,cr=1); SPEC['blue'].update(R=.085,bend=.20,cr=2)
_n=bpy.data.materials
def sm(p,r=.25,n=7):
    out=[];N=len(p)
    for i in range(N):
        a,b,c=[np.array(p[j%N],float) for j in(i-1,i,i+1)]; A=b+(a-b)*r;B=b+(c-b)*r
        for t in np.linspace(0,1,n): out.append(tuple((1-t)**2*A+2*t*(1-t)*b+t*t*B))
    return out
def dense(p,st=.012):
    o=[]
    for i in range(len(p)):
        a,b=np.array(p[i-1]),np.array(p[i]); n=max(1,int(np.linalg.norm(b-a)/st)); o+= [tuple(a+(b-a)*k/n) for k in range(n)]
    return o
mir=lambda p:[(-a,b) for a,b in p]
# ----- openings (front/back: (y,z), side: (x,z)) -----
def openings(kind):
    if kind=='red':
        return dict(lampF=[sm([(.50,.455),(.86,.555),(.885,.625),(.72,.60),(.52,.505)],.2)],
          holeF=[sm([(.42,.165),(.80,.185),(.80,.335),(.47,.30)],.25)],meshF=[sm([(-.33,.16),(.33,.16),(.29,.27),(-.29,.27)],.2)],
          holeS=[sm([(-.99,.36),(-.92,.70),(-.52,.655),(-.16,.53),(-.42,.40)],.3)],
          meshB=[sm([(-.40,.60),(.40,.60),(.36,.73),(-.36,.73)],.15)],lampB=[[(y+.072*math.cos(a),.675+.072*math.sin(a)) for a in np.linspace(0,2*math.pi,40,False)] for y in(.50,.68)])
    return dict(lampF=[sm([(.60,.655),(.86,.665),(.87,.79),(.58,.775)],.18)],
          holeF=[sm([(.68,.25),(.88,.28),(.86,.43),(.72,.41)],.22)],meshF=[sm([(-.545,.52),(.545,.52),(.515,.77),(-.515,.77)],.12),sm([(-.60,.215),(.60,.215),(.53,.42),(-.53,.42)],.12)],
          holeS=[sm([(-.80,.77),(-.57,.81),(-.64,.61),(-.87,.57)],.2)],meshB=[],lampB=[sm([(.36,.70),(.78,.70),(.76,.85),(.36,.85)],.12)])
def paint(kind):
    red=kind=='red'; s=SPEC[kind]; pc=(.47,.0035,.005) if red else (.008,.045,.30); pm=(.24,.0,0) if red else (.24,.35,0)
    a=Atlas(pc,pm); g=Atlas((0,0,0),(1,1,1)); op=openings(kind) # g.col = masks R glass G lamp B hole ; g.mr = height
    WH=(.72,.72,.70); wm=(.3,0,0); BK=(.012,.012,.013); bm=(.42,0,0)
    def gap(p,close=False,w=.0065):
        a.shape(p,(.004,.004,.004),(.8,0,0),line=w,close=close); g.shape(p,g_keep,(0,0,0),line=w*1.5,close=close)
    g_keep=(0,0,0)
    def mask(p,ch,seal=.012):
        a.shape(p,BK,(.6,0,0),line=seal*2); g.shape(p,tuple(1. if i==ch else 0. for i in range(3)),(1,1,1))
    zr,gr,gb,zs=[tab(s[k]) for k in('zr','gr','gb','zs')]
    # stripes and livery
    a.view('T'); g.view('T')
    if red:
        a.shape([(-2.6,-.07),(2.6,-.07),(2.6,.07),(-2.6,.07)],(.70,.70,.68),wm)
    else:
        a.shape([(-2.6,-.60),(2.6,-.60),(2.6,-.36),(-2.6,-.36)],WH,wm); a.shape([(-2.6,-.32),(2.6,-.32),(2.6,-.285),(-2.6,-.285)],WH,wm)
    gx=np.linspace(.12 if red else -.02,(1.13 if red else .90),24); shift=lambda x,y:x-.20*(y/float(gb(x)))**2*np.clip(x/.6,0,1)
    L=[(shift(x,gr(x)-.012),float(gr(x))-.012) for x in gx]
    ws=[(p[0],-p[1]) for p in L]+L[::-1]; a.shape(ws,BK,(.12,0,0)); 
    c=Polygon(ws).buffer(-.045); mask(list(c.exterior.coords),0,.0)
    rx=np.linspace(-1.55,-.78,16) if red else np.linspace(-1.95,-1.05,16)
    rw=[(x,float(gr(x))-.015) for x in rx]; rw=rw+[(x,-y) for x,y in rw[::-1]]; a.shape(rw,BK,(.12,0,0))
    if red:
        for i in range(6): x=-.88-i*.11; w=float(gr(x))-.06; a.shape([(x,-w),(x,w)],pc,pm,line=.034,close=False); g.shape([(x-.03,-w),(x-.03,w)],(0,0,0),(0,0,0),line=.02,close=False)
        gap([(1.30,-.50),(1.42,-.30),(1.46,0),(1.42,.30),(1.30,.50),(1.16,.80)]); gap([(1.30,-.50),(1.16,-.80)])
        v=sm([(1.60,-.34),(1.60,.34),(1.76,.27),(1.76,-.27)],.2); a.shape(v,BK,bm); g.shape(v,(0,0,0),(0,0,0)); gap([(-1.86,-.84),(-1.86,.84)])
    else:
        gap([(1.12,.0),(1.06,.60),(.98,.86)]);gap([(1.12,.0),(1.06,-.60),(.98,-.86)]); gap([(2.17,-.95),(2.17,.95)]); gap([(-2.04,-.80),(-2.04,.80)])
        for sg in(1,-1):
            gap([(1.06,sg*.78),(1.6,sg*.795),(2.17,sg*.78)])
            v=[(x,y*sg) for x,y in sm([(1.70,.13),(1.66,.33),(1.40,.33),(1.36,.13)],.2)]; a.shape(v,BK,bm); g.shape(v,(0,0,0),(0,0,0))
            a.disc(2.0,sg*.62,.022,(.4,.4,.4),(.25,1,0))
    for v in'LR':
        a.view(v); g.view(v); fl=v=='L'
        # side glass
        X=np.linspace(-.70,.74,22) if red else np.linspace(-1.0,.60,22)
        up=[(x,float(zr(x))-.095-.02*abs(x)) for x in X]; lo=[(x,max(float(zs(x))+.028,.0)+(.05 if red and x<-.4 else 0)) for x in X]
        up=[(x,max(z,l[1]+.004)) for (x,z),l in zip(up,lo)]; sg=lo+up[::-1]; a.shape(sg,BK,(.12,0,0)); c=Polygon(sg).buffer(0).buffer(-.022)
        if not red: c=c.difference(LineString([(-.60,.8),(-.56,1.5)]).buffer(.035))
        for q in(c.geoms if hasattr(c,'geoms') else [c]): mask(list(q.exterior.coords),0,.0)
        bot=.175 if red else .215
        if red:
            a.shape([(-2.6,0),(2.6,0),(2.6,bot),(-1,bot+.02),(-2.6,bot+.06)],BK,bm)
            gap([(.74,.22),(.83,.50),(.66,.79)]); gap([(-.36,.24),(.74,.22)]); gap([(-.36,.24),(-.44,.5),(-.60,.88)]); gap([(1.72,.2),(1.70,.40),(1.66,.66)])
            gap(sm([(-1.62,.78),(-1.78,.78),(-1.80,.72),(-1.64,.72)],.3),True)
            a.disc(.19,.475,.165,WH,wm); a.text('7',.19,.475,.25,BK,wm,flip=fl); a.shape([(.05,.655),(.18,.66)],(.004,)*3,(.8,0,0),line=.02,close=False)
        else:
            a.shape([(-2.6,0),(2.6,0),(2.6,bot),(-1,bot+.02),(-2.6,bot+.08)],BK,bm); a.shape([(-1.0,.265),(1.05,.265),(1.05,.325),(-1.0,.325)],WH,wm)
            gap([(.96,.24),(.93,.60),(.84,.95)]); gap([(-.42,.24),(-.47,.6),(-.40,.96)]); gap([(-.42,.24),(.96,.24)]); gap([(1.97,.2),(1.95,.50),(1.99,.90)]); gap([(-2.02,.3),(-1.98,.62),(-2.02,.98)])
            a.disc(.27,.62,.185,WH,wm); a.text('23',.27,.62,.215,BK,wm,flip=fl); a.shape([(-.32,.80),(-.18,.80)],(.35,)*3,(.25,1,0),line=.022,close=False)
        a.text('RAYO OIL',1.0 if red else 1.45,.0,.01,WH,wm)
        for i,(t,cc) in enumerate((('NEXO',WH),('KUMO',WH))):
            a.text(t,(-1.98,-1.98)[i] if red else (1.23,-1.75)[i],(.52,.44)[i] if red else (.87,.88)[i],.055,cc,wm,flip=fl)
        for p in op['holeS']: mask(p,2)
    for vv,ks in(('F',('lampF','holeF','meshF')),('B',('lampB','meshB'))):
        a.view(vv); g.view(vv)
        a.shape([(-1.1,0),(1.1,0),(1.1,.150 if vv=='F' else .36),(-1.1,.150 if vv=='F' else .36)],BK,bm)
        if not red:
            a.shape([(-.60,.44),(-.36,.44),(-.36,1.2),(-.60,1.2)],WH,wm); a.shape([(-.32,.44),(-.285,.44),(-.285,1.2),(-.32,1.2)],WH,wm)
            if vv=='F': a.shape(sm([(-.93,.495),(.93,.495),(.93,.805),(-.93,.805)],.1),(.006,.006,.007),(.22,0,0))   # black fascia band
            else: a.shape(sm([(-.82,.675),(.82,.675),(.80,.875),(-.80,.875)],.1),BK,(.2,0,0)); a.text('V8',0,.77,.11,WH,wm,flip=True)
            if vv=='F': gap([(-1,.47),(1,.47)])
        elif vv=='F':
            a.shape([(-.07,.32),(.07,.32),(.07,1),(-.07,1)],(.70,.70,.68),wm); gap([(-1.0,.42),(-.5,.36),(.5,.36),(1.0,.42)])
        for k in ks:
            for p in op[k]:
                sy=abs(sum(q[0] for q in p)/len(p))<.05
                for q in([p] if sy else [p,mir(p)]): mask(q,1 if 'lamp' in k else 2)
    out=[]
    for at,nm in((a,kind),(g,kind+'_g')):
        for q,t in zip(at.s,('col','mr')):
            f=f'{K.OUT}{nm}_{t}.png'; q.write_to_png(f); im=bpy.data.images.load(f)
            if (nm,t)!=(kind,'col'): im.colorspace_settings.name='Non-Color'
            out.append(im)
    return out,pc,op
class G:
    def __init__(s,m): s.t=m.node_tree if hasattr(m,'node_tree') else m; s.b=s.t.nodes.get('Principled BSDF')
    def n(s,typ,ins=None,**k):
        q=s.t.nodes.new('ShaderNode'+typ)
        for a,b in k.items(): setattr(q,a,b)
        for a,b in(ins or {}).items():
            if hasattr(b,'is_output'): s.t.links.new(b,q.inputs[a])
            else: q.inputs[a].default_value=b
        return q
    def m(s,op,a,b=0,c=0,cl=False): return s.n('Math',{0:a,1:b,2:c},operation=op,use_clamp=cl).outputs[0]
    def noise(s,v,sc,det=3,ro=.55): return s.n('TexNoise',{'Vector':v,'Scale':sc,'Detail':det,'Roughness':ro}).outputs[0]
    def rng(s,f,a,b,c=0.,d=1.): return s.n('MapRange',{0:f,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s,f,a,b,bl='MIX'):
        q=s.n('Mix',data_type='RGBA',blend_type=bl)
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'is_output'): s.t.links.new(v,q.inputs[i])
            else: q.inputs[i].default_value=v if i==0 else (*v,1)
        return q.outputs[2]
    def l(s,a,b): s.t.links.new(a,s.b.inputs[b])
DUST=(.23,.175,.12)
def glass_group(k,tint):
    """solid refractive glass; shadow rays pass through so the cabin is lit"""
    gl=k.n('BsdfGlass',{0:(*tint,1),1:.0,2:1.5}); tr=k.n('BsdfTransparent',{0:(*[c*.9 for c in tint],1)}); lp=k.n('LightPath')
    f=k.m('MAXIMUM',lp.outputs['Is Shadow Ray'],lp.outputs['Is Diffuse Ray']); return k.n('MixShader',{0:f,1:gl.outputs[0],2:tr.outputs[0]}).outputs[0]
def bodymat(kind,imgs,shell):
    m=K.mat(f'paint_{kind}_{shell}'); k=G(m); T=[k.n('TexImage',image=i,extension='EXTEND') for i in imgs]; col=T[0].outputs[0]
    sp=k.n('SeparateColor',{0:T[1].outputs[0]}); rough,metal=sp.outputs[0],sp.outputs[1]; ms=k.n('SeparateColor',{0:T[2].outputs[0]})
    ob=k.n('TexCoord').outputs['Object']; xyz=k.n('SeparateXYZ',{0:ob}); x,z=xyz.outputs[0],xyz.outputs[2]; s=SPEC[kind]
    # dirt: low sills, behind the wheels, streaked along x
    st=k.noise(k.n('Mapping',{'Vector':ob,'Scale':(1.6,9,9)}).outputs[0],3.4,9,.72); sp_=k.noise(ob,70,2,.6)
    low=k.rng(z,.50,.12); 
    wh=0
    for ax in(s['fa'],s['ra']): 
        b=k.m('MULTIPLY',k.rng(x,ax-.95,ax-.30),k.rng(x,ax-.28,ax-.33)); b=k.m('MULTIPLY',b,k.rng(z,.80,.25)); wh=k.m('MAXIMUM',wh,b)
    d=k.m('MULTIPLY',k.m('MAXIMUM',k.m('MULTIPLY',low,.20),k.m('MULTIPLY',wh,.50)),k.rng(st,.30,.68)); d=k.m('ADD',d,k.m('MULTIPLY',k.rng(st,.45,.85),.03),cl=True)
    specks=k.m('MULTIPLY',k.rng(sp_,.70,.76),k.m('ADD',.10,k.m('MULTIPLY',k.m('MAXIMUM',low,wh),.8)),cl=True)
    c=k.mix(d,col,DUST); c=k.mix(specks,c,(.012,.011,.010)); k.l(c,'Base Color')
    R=k.m('ADD',rough,k.m('MULTIPLY',d,.5),cl=True); k.l(R,'Roughness'); k.l(k.m('MULTIPLY',metal,k.m('SUBTRACT',1,d)),'Metallic')
    coat=k.m('MULTIPLY',k.rng(rough,.40,.34),k.m('SUBTRACT',1,k.m('MULTIPLY',d,1.0,cl=True)),cl=True); k.l(coat,'Coat Weight'); 
    smear=k.noise(ob,6,5,.65); k.l(k.m('ADD',.018,k.m('MULTIPLY',k.rng(smear,.45,.8),.10)),'Coat Roughness')
    # panel gaps, orange peel, slow waviness of the pressed panels
    ge=k.n('Bump',{'Strength':.9,'Distance':.004,'Height':T[3].outputs[0]}).outputs[0]
    pe=k.n('Bump',{'Strength':.05,'Distance':.0006,'Height':k.noise(ob,380,1),'Normal':ge}).outputs[0]
    wa=k.n('Bump',{'Strength':.10,'Distance':.010,'Height':k.noise(ob,5.5,1),'Normal':pe}).outputs[0]; k.l(ge,'Normal'); k.l(wa,'Coat Normal')
    tr=k.n('BsdfTransparent'); out=k.b.outputs[0]
    if shell=='g':
        dg=k.n('BsdfDiffuse',{0:(*DUST,1)}); gg=glass_group(k,(.80,.86,.85)); gg=k.n('MixShader',{0:k.m('ADD',.012,k.m('MULTIPLY',k.rng(smear,.5,.8),.05)),1:gg,2:dg.outputs[0]}).outputs[0]
        out=k.n('MixShader',{0:k.m('GREATER_THAN',ms.outputs[0],.5),1:out,2:gg}).outputs[0]
    else:
        gs=k.n('BsdfGlossy',{0:(1,1,1,1),1:.02}); fr=k.n('Fresnel',{0:1.5}); cl=k.n('MixShader',{0:k.m('MULTIPLY',fr.outputs[0],1.0),1:tr.outputs[0],2:gs.outputs[0]}).outputs[0]
        cl=k.n('MixShader',{0:k.m('ADD',.01,k.m('MULTIPLY',d,.25)),1:cl,2:k.n('BsdfDiffuse',{0:(*DUST,1)}).outputs[0]}).outputs[0]
        out=k.n('MixShader',{0:k.m('GREATER_THAN',ms.outputs[1],.5),1:out,2:cl}).outputs[0]; out=k.n('MixShader',{0:k.m('GREATER_THAN',ms.outputs[2],.5),1:out,2:tr.outputs[0]}).outputs[0]
    o=[n for n in k.t.nodes if n.type=='OUTPUT_MATERIAL'][0]; k.t.links.new(out,o.inputs[0]); return m
def dirty(name,col,rough,metal=0,coat=0,amt=.35,sc=9,dcol=DUST):
    if name in K._m: return K._m[name]
    m=K.mat(name,col,rough,metal,coat); k=G(m); ob=k.n('TexCoord').outputs['Object']; f=k.m('MULTIPLY',k.rng(k.noise(ob,sc,6,.65),.42,.72),amt)
    k.l(k.mix(f,col,dcol),'Base Color'); k.l(k.m('ADD',rough,k.m('MULTIPLY',f,.6),cl=True),'Roughness')
    if metal: k.l(k.m('MULTIPLY',metal,k.m('SUBTRACT',1,f)),'Metallic')
    k.l(k.n('Bump',{'Strength':.25,'Distance':.001,'Height':k.noise(ob,sc*30,2)}).outputs[0],'Normal'); return m
def tube(pts,r,m,n=8,closed=False,name='tb'):
    P=[Vector(p) for p in pts];v=[];f=[];N=len(P); up=Vector((0,0,1))
    for i,p in enumerate(P):
        t=((P[(i+1)%N] if closed or i<N-1 else P[i])-(P[i-1] if closed or i>0 else P[i])).normalized(); u=t.cross(up)
        if u.length<.05: u=t.cross(Vector((1,0,0)))
        u.normalize(); w=u.cross(t); v+=[p+u*r*math.cos(a)+w*r*math.sin(a) for a in np.linspace(0,2*math.pi,n,False)]
        if i or closed: q=(i-1)%N; f+=[(q*n+j,q*n+(j+1)%n,i*n+(j+1)%n,i*n+j) for j in range(n)]
    return prim(name,v,f,m,True)
def hit(bv,ax,a,b,sgn):
    # ax 'x': a=y b=z cast along x from the outside ; ax 'y': a=x b=z
    o,d=(Vector((sgn*4,a,b)),Vector((-sgn,0,0))) if ax=='x' else (Vector((a,sgn*3,b)),Vector((0,-sgn,0)))
    h=bv.ray_cast(o,d); return h[0]
def bucket(bv,poly,ax,sgn,dep,wall,floor,taper=.9):
    p=dense(poly); cx=np.mean([q[0] for q in p]);cy=np.mean([q[1] for q in p]); R=[]
    for q in p:
        h=hit(bv,ax,q[0],q[1],sgn); R.append(h if h else (R[-1] if R else Vector((0,0,0))))
    v=[tuple(h) for h in R]; n=len(R); deep=(min if sgn>0 else max)([h.x if ax=='x' else h.y for h in R])-sgn*dep
    for h,q in zip(R,p):
        a,b=cx+(q[0]-cx)*taper,cy+(q[1]-cy)*taper; t=(h.x if ax=='x' else h.y)-sgn*dep
        v.append((t,a,b) if ax=='x' else (a,t,b))
    v.append(tuple(np.mean(np.array(v[n:]),0))); f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]; fl=[(n+i,n+(i+1)%n,2*n) for i in range(n)]
    return [prim('bw',v,f,wall,True),prim('bf',v,fl,floor)]
def grille(bv,poly,sgn,step,r,rec,m,style):
    P=Polygon(poly).buffer(.004); x0,y0,x1,y1=P.bounds; h=y1-y0; L=[]
    if style=='x':
        x=x0-h
        while x<x1+h: L+=[LineString([(x,y0),(x+h,y1)]),LineString([(x+h,y0),(x,y1)])]; x+=step
    else:
        z=y0+step/2
        while z<y1: L.append(LineString([(x0,z),(x1,z)])); z+=step
    o=[]
    for l in L:
        c=l.intersection(P)
        for s in(c.geoms if hasattr(c,'geoms') else [c]):
            if s.is_empty or s.length<.01: continue
            n=max(2,int(s.length/.03)); pts=[]
            for t in np.linspace(0,1,n):
                q=s.interpolate(t,True); H_=hit(bv,'x',q.x,q.y,sgn)
                if H_: pts.append(H_-Vector((sgn*rec,0,0)))
            if len(pts)>1: o.append(tube(pts,r,m,6))
    return o
def tyre(name,r,w,load=.014):
    """does not spin: contact patch and bulge stay at the bottom, the tread texture is rotated instead"""
    h=w/2; ro=r*.735; pr=[(ro,-.86),(ro+.012,-.95),(r*.80,-1.0),(r*.88,-1.02),(r*.935,-.985),(r*.968,-.92),(r*.988,-.82),(r,-.68)]
    T=[]
    for c in(-.52,-.18,.18,.52): T+=[(r,c-.030),(r-.0065,c-.022),(r-.0065,c+.022),(r,c+.030)]
    pr=pr+T+[(a,-b) for a,b in pr[::-1]]; pr=[(a,b*h) for a,b in pr]
    m=K._m.get('tyre2')
    if not m:
        m=K.mat('tyre2',(.02,.02,.02),.8); k=G(m); uv=k.n('SeparateXYZ',{0:k.n('UVMap').outputs[0]}); ang=uv.outputs[0]; ra=uv.outputs[1]
        g=k.n('Value',name='spin',label='spin'); g.outputs[0].default_value=0; an=k.m('ADD',ang,g.outputs[0]); ob=k.n('TexCoord').outputs['Object']
        yo=k.n('SeparateXYZ',{0:ob}).outputs[1]; V=k.n('CombineXYZ',{0:k.m('MULTIPLY',an,9),1:k.m('MULTIPLY',ra,16),2:k.m('MULTIPLY',yo,42)}).outputs[0]; ns=k.noise(V,1.3,7,.72); fine=k.noise(k.n('CombineXYZ',{0:k.m('MULTIPLY',an,420),1:k.m('MULTIPLY',ra,60),2:k.m('MULTIPLY',yo,190)}).outputs[0],1.5,3,.6)
        tread=k.rng(ra,.90,1.0) # outer band
        c=k.mix(k.rng(ns,.35,.7),(.011,.011,.011),(.040,.037,.034)); c=k.mix(k.m('MULTIPLY',tread,k.rng(ns,.3,.62)),c,(.050,.046,.042)); 
        c=k.mix(k.m('MULTIPLY',k.rng(fine,.55,.75),.13),c,DUST); k.l(c,'Base Color'); k.l(k.rng(ns,.2,.8,.62,.92),'Roughness')
        side=k.m('MULTIPLY',k.m('SINE',k.m('MULTIPLY',ra,190)),k.rng(ra,.93,.90)); k.l(k.n('Bump',{'Strength':.45,'Distance':.0022,'Height':k.m('ADD',k.m('MULTIPLY',fine,.5),k.m('MULTIPLY',side,.25))}).outputs[0],'Normal')
    o=lathe(name,pr,m,160); me=o.data; kk=len(pr); l=me.uv_layers.new(name='A'); 
    # u = turn, v = radius
    for p in me.polygons:
        us=[me.vertices[i].index//kk for i in p.vertices]; wrap=max(us)-min(us)>2
        for li,vi,u in zip(p.loop_indices,p.vertices,us): c=me.vertices[vi].co; l.data[li].uv=((u+(160 if wrap and u<2 else 0))/160,math.hypot(c.x,c.z)/r)
    # load deformation
    for v in me.vertices:
        c=v.co; lim=-(r-load)
        if c.z<0:
            f=max(0,(-c.z/r-.72)/.28); c.y*=1+.055*f*f*(1 if abs(c.y)>h*.5 else 0)
        if c.z<lim: c.z=lim
    # moulded letters
    cu=bpy.data.curves.new('tx','FONT'); 
    return o
def rim(name,r,w,kind):
    h=w/2; ro=r*.735; red=kind=='red'
    ri=dirty('rim2_'+kind,(.30,.30,.315) if red else (.030,.030,.033),.34,1 if red else .6,.3,.4,34,(.09,.075,.06)); lip=dirty('lip2',(.50,.50,.52),.30,1,0,.35,30,(.09,.075,.06)); nut=K.mat('nut',(.5,.05,.03) if red else (.5,.5,.5),.3,1)
    obs=[lathe('b',[(ro+.004,h*.90),(ro+.002,h*.94),(ro-.010,h*.94),(ro-.016,h*.86),(ro-.026,h*.78),(ro-.034,h*.3),(ro-.026,h*.1),(ro-.03,-h*.88),(ro,-h*.9)],lip,128)]
    n=10 if red else 5
    for i in range(n):
        a0=2*math.pi*i/n
        for d in((-.11,.11) if red else (-.20,.20)):
            v=[];f=[];Kk=9;r1=ro-.018
            for j in range(Kk+1):
                q=j/Kk; rr=.045+(r1-.045)*q; aa=a0+d*(.35+.65*q); o=(.013-.003*q) if red else (.021-.003*q+.008*q**4); y=h*(.60+.22*q**1.8); th=.028
                for off,yy in((-o,y-th),(-o,y-.004),(-o*.72,y),(o*.72,y),(o,y-.004),(o,y-th)): v.append((rr*math.cos(aa)-off*math.sin(aa),yy,rr*math.sin(aa)+off*math.cos(aa)))
                if j: z=6*(j-1); f+=[(z+k,z+k+1,z+k+7,z+k+6) for k in range(5)]
            obs.append(prim('sp',v,f,ri))
    obs.append(lathe('hub',[(0,h*.60),(.040,h*.60),(.046,h*.585),(.07,h*.56),(.078,h*.5),(.08,h*.2)],ri,48)); obs.append(lathe('cn',[(0,h*.74),(.020,h*.74),(.026,h*.70),(.030,h*.58)],nut,6,False))
    for i in range(5):
        a=2*math.pi*(i+.5)/5; q=lathe('ln',[(0,h*.60),(.008,h*.60),(.010,h*.57)],lip,6,False); q.location=(.058*math.cos(a),0,.058*math.sin(a)); obs.append(q)
    q=lathe('vs',[(0,h*.88),(.004,h*.88),(.004,h*.6)],K.mat('blk'),8); q.location=(ro-.035,0,0); obs.append(q)
    for o in obs: bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.location=(0,0,0)
    return join(obs,name)
def brake(name,r,w,col):
    h=w/2; dm=K._m.get('disc2')
    if not dm:
        dm=K.mat('disc2',(.30,.28,.26),.32,1); k=G(dm); ob=k.n('TexCoord').outputs['Object']; q=k.n('SeparateXYZ',{0:ob}); rr=k.m('SQRT',k.m('ADD',k.m('POWER',q.outputs[0],2),k.m('POWER',q.outputs[2],2)))
        an=k.m('ARCTAN2',q.outputs[2],q.outputs[0]); hx=k.m('SUBTRACT',k.m('FRACT',k.m('ADD',k.m('MULTIPLY',an,36/6.28318),k.m('MULTIPLY',rr,40))),.5); hy=k.m('SUBTRACT',k.m('FRACT',k.m('MULTIPLY',rr,42)),.5)
        hole=k.m('LESS_THAN',k.m('ADD',k.m('MULTIPLY',hx,hx),k.m('MULTIPLY',hy,hy)),.035); gr=k.noise(k.n('CombineXYZ',{0:k.m('MULTIPLY',rr,400)}).outputs[0],1,2)
        k.l(k.mix(hole,k.mix(gr,(.22,.20,.18),(.42,.40,.38)),(.004,.004,.004)),'Base Color'); k.l(k.m('SUBTRACT',1,hole),'Metallic')
    d=lathe('d',[(.085,h*.26),(r*.60,h*.26),(r*.605,h*.23),(r*.605,h*.09),(.085,h*.09)],dm,96); bell=lathe('be',[(.02,h*.45),(.075,h*.42),(.095,h*.26),(.095,h*.1)],K.mat('bell',(.05,.05,.05),.5,.5),48)
    back=lathe('bk',[(0,-h*.35),(r*.72,-h*.35)],K.mat('blk'),48); cm=dirty('cal2_'+name,col,.3,0,1,.5,14,(.05,.04,.035)); v=[];f=[]
    for i in range(15):
        a=math.radians(138+i*5.4); e=min(i,14-i); g=0 if e>1 else (.012,.004)[e]
        for rr,y in((r*.38+g,h*.30),(r*.40+g,h*.46-g),(r*.62-g,h*.46-g),(r*.655-g,h*.36),(r*.655-g,0),(r*.38+g,0)): v.append((rr*math.cos(a),y,rr*math.sin(a)))
        if i: z=6*(i-1); f+=[(z+k,z+(k+1)%6,z+(k+1)%6+6,z+k+6) for k in range(6)]
    f+=[tuple(range(6)),tuple(range(89,83,-1))]; return join([d,bell,back,prim('c',v,f,cm)],name)
def ell(name,c,rad,m,n=40,rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=n,ring_count=n//2,location=c,rotation=rot); o=bpy.context.object; o.scale=rad; o.data.materials.append(m); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.name=name; return o
def cabin(kind):
    red=kind=='red'; s=SPEC[kind]; blk=K.mat('blk'); al=dirty('alc',(.022,.022,.024),.9,0,0,.12); cg=K.mat('cage',(.045,.045,.05),.45,0,.3); o=[]
    x0,x1=(-.62,.98) if red else (-.98,.80); fz=.24; hz=.74 if red else .90
    v=[(x,y,z) for x in(x0,x1) for y in(-.70,.70) for z in(fz,hz)]; o.append(prim('tub',v,[(0,2,6,4),(0,1,3,2),(4,5,7,6),(0,4,5,1),(2,3,7,6)],al))
    dx=.62 if red else .50; dz=.70 if red else .90
    d=box('dash',dx-.14,x1+.04,-.68,.68,dz-.16,dz,al,.035); o.append(d); hy=.36
    o.append(box('bin',dx-.17,dx-.05,hy-.17,hy+.17,dz-.05,dz+.035,al,.02)); o.append(box('dsp',dx-.175,dx-.168,hy-.10,hy+.10,dz-.035,dz+.022,K.mat('dsp',(.01,.01,.01),.2,emit=(.25,.6,1),es=.8),.002))
    rf=float(tab(s['zr'])(0))-.05
    sw=Vector((dx-.30,hy,dz-.03)); tl=math.radians(66); ring=[sw+Vector((-.155*math.sin(a)*math.cos(tl),.165*math.cos(a),.155*math.sin(a)*math.sin(tl))) for a in np.linspace(0,2*math.pi,36,False)]
    o.append(tube(ring,.0145,al,10,True)); o.append(tube([ring[0],sw,ring[18]],.012,blk)); o.append(tube([sw,sw+Vector((.25,0,-.10))],.02,blk))
    sx=-.10 if red else -.36
    for y in(hy,-hy):
        o.append(box('sb',sx-.34,sx-.12,y-.24,y+.24,.30,dz+.18,al,.05,dz=.0)); o.append(box('sc',sx-.2,sx+.32,y-.24,y+.24,.28,.42,al,.04)); 
        for sg in(1,-1): o.append(box('hb',sx-.20,sx-.02,y+sg*.17-.018,y+sg*.17+.018,dz+.05,dz+.28,al,.012))
    # driver
    su=dirty('suit',(.55,.02,.02) if red else (.03,.05,.16),.85,0,0,.08); he=K.mat('helm_'+kind,(.75,.75,.73) if red else (.80,.30,.02),.15,0,1); vis=K.mat('vis',(.01,.01,.012),.04,0,1); gv=K.mat('glove',(.03,.03,.03),.8)
    hd=Vector((sx+.02,hy,dz+.225 if red else dz+.25)); hd.z=min(hd.z,rf-.15)
    o.append(ell('hm',hd,(.142,.122,.140),he)); o.append(ell('vs',hd+Vector((.022,0,.006)),(.128,.112,.062),vis)); o.append(ell('ch',hd+Vector((.055,0,-.075)),(.095,.088,.055),he)); 
    o.append(tube([hd+Vector((-.13,.0,.055)),hd+Vector((0,0,.142)),hd+Vector((.10,0,.098))],.012,su,8))
    o.append(ell('to',(sx-.03,hy,dz-.10),(.14,.225,.27),su)); o.append(ell('nk',hd+Vector((-.02,0,-.15)),(.075,.10,.07),gv))
    for sg in(1,-1):
        sh=Vector((sx-.01,hy+sg*.20,dz+.03)); el=Vector((sx+.17,hy+sg*.27,dz-.13)); ha=sw+Vector((-.01,sg*.16,.01))
        o+= [tube([sh,sh.lerp(el,.5),el],.052,su,12),tube([el,el.lerp(ha,.5),ha],.042,su,12),ell('gl',ha,(.045,.04,.05),gv,16)]
        o.append(tube([sh+Vector((.10,-sg*.09,.05)),Vector((sx+.12,hy+sg*.07,dz-.25))],.02,K.mat('belt',(.6,.02,.02) if not red else (.03,.03,.10),.8),6))
        # roll cage
        bx=sx-.30; g=lambda x:float(tab(s['gr'])(x))-.03; Z=lambda x:float(tab(s['zr'])(x))-.055
        fx=(.42 if red else .20); lx=(.92 if red else .74)
        o.append(tube([(bx,sg*.64,.3),(bx,sg*.63,dz+.05),(bx+.03,sg*g(bx),Z(bx)-.03),(fx,sg*(g(fx)-.0),Z(fx)-.03),(lx,sg*.60,dz-.02)],.019,cg,12))
        o.append(tube([(bx,sg*.63,.42),(lx-.1,sg*.64,.50)],.019,cg,12))
    o.append(tube([(bx+.03,-g(bx),Z(bx)-.03),(bx+.03,g(bx),Z(bx)-.03)],.019,cg,12)); o.append(tube([(bx,-.62,.35),(bx+.03,g(bx),Z(bx)-.04)],.019,cg,12)); o.append(tube([(fx,-g(fx),Z(fx)-.03),(fx,g(fx),Z(fx)-.03)],.019,cg,12))
    return o
def lampset(bv,kind,op):
    """projectors, reflector bowls and a daytime strip inside each headlight"""
    red=kind=='red'; o=[]; chrome=K.mat('chrome',(.85,.85,.86),.06,1); ld=K.mat('led',(1,1,1),.4,emit=(1,.97,.90),es=16); lh=K.mat('lhouse',(.05,.05,.055),.25,.3,.5); gl=K._m.get('lens')
    if not gl:
        gl=K.mat('lens'); k=G(gl); k.t.links.new(glass_group(k,(.97,.98,1)),[n for n in k.t.nodes if n.type=='OUTPUT_MATERIAL'][0].inputs[0])
    hot=K.mat('hot',(1,1,1),.4,emit=(1,.93,.80),es=60)
    for P in op['lampF']:
        for sg in(1,-1):
            p=[(a*sg,b) for a,b in P]; o+=bucket(bv,p,'x',1,.10,lh,lh,.92)
            for (y,z,rr) in(((.60,.518,.026),(.715,.553,.028),(.815,.585,.022)) if red else ((.665,.715,.044),(.785,.718,.044))):
                h=hit(bv,'x',y*sg,z,1)
                if not h: continue
                c=h-Vector((.050,0,0))
                b=lathe('rb',[(rr*.55,.0),(rr*.9,-.012),(rr*1.12,-.034),(rr*1.16,-.034),(rr*1.18,.01)],chrome,40); b.rotation_euler=(0,0,math.radians(90)); b.location=c+Vector((-.0,0,0)); o.append(b)
                o.append(ell('le',c+Vector((.0,0,0)),(.014,rr*.86,rr*.86),gl,28)); o.append(ell('ht',c-Vector((.022,0,0)),(.004,rr*.30,rr*.30),hot,16))
            Q=Polygon(p).buffer(-.013); e=[q for q in dense(list(Q.exterior.coords)[:-1],.01)]; cz=np.mean([q[1] for q in e]); ym,yM=min(abs(q[0]) for q in e),max(abs(q[0]) for q in e)
            low=sorted([q for q in e if q[1]<(np.interp(abs(q[0]),[ym,yM],[.485,.585]) if red else .69)],key=lambda q:abs(q[0])); 
            pts=[hit(bv,'x',a,b,1) for a,b in low]; pts=[q-Vector((.028,0,0)) for q in pts if q]; pts=pts[::2]
            if len(pts)>2: o.append(tube(pts,.0045,ld,8))
    tl=K.mat('tail',(.5,.005,.005),.15,0,1,emit=(1,.02,.01),es=5); rd=K.mat('tred',(.25,.003,.003),.1,0,1)
    for P in op['lampB']:
        for sg in(1,-1):
            p=[(a*sg,b) for a,b in P]; o+=bucket(bv,p,'x',-1,.05,rd,rd,.95); Q=Polygon(p)
            if red:
                r=Q.buffer(-.022).exterior.coords; pts=[hit(bv,'x',a,b,-1) for a,b in dense(list(r)[:-1],.008)]; o.append(tube([q+Vector((.02,0,0)) for q in pts if q],.007,tl,8,True))
            else:
                for i in range(3):
                    for a in(.42,.46): pts=[hit(bv,'x',(a+i*.135)*sg,z,-1) for z in np.linspace(.725,.83,8)]; o.append(tube([q+Vector((.02,0,0)) for q in pts if q],.008,tl,8))
    return o
def build(kind):
    s=SPEC[kind]; red=kind=='red'; imgs,pc,op=paint(kind); pb=bodymat(kind,imgs,'b'); pg=bodymat(kind,imgs,'g'); blk=K.mat('blk',(.005,.005,.005),.85); cf=dirty('carbon2',(.012,.012,.014),.32,0,.8,.55,7)
    b=K.body(s,kind+'_body'); b.data.materials.append(pb); b.data.materials.append(blk); bpy.context.view_layer.update()
    bm=bmesh.new(); bm.from_mesh(b.data); bv=BVHTree.FromBMesh(bm); bm.free(); ex=[]
    for ax,r in((s['fa'],s['rf']),(s['ra'],s['rr'])):
        for sg in(1,-1):
            R=r+.034; pts=[]
            for a in np.linspace(-.42,math.pi+.42,90):
                x,z=ax+R*math.cos(a),r+.012+R*math.sin(a); h=hit(bv,'y',x,z,sg)
                if h and z>.13: pts.append(h-Vector((0,sg*.002,0)))
            K.mat('archlip_'+kind,pc,.3,0 if red else .3,1); ex.append(tube(pts,.0042,K.mat('archseal',(.008,.008,.008),.6),8))
            cy=lathe('cut',[(0,.52),(R,.52),(R,1.4),(0,1.4)],blk,128,False); q=bmesh.new(); q.from_mesh(cy.data); bmesh.ops.remove_doubles(q,verts=q.verts,dist=1e-5)
            if sg<0: bmesh.ops.scale(q,vec=(1,-1,1),verts=q.verts)
            bmesh.ops.recalc_face_normals(q,faces=q.faces); q.to_mesh(cy.data); q.free(); cy.location=(ax,0,r+.012); bpy.context.view_layer.update()
            md=b.modifiers.new('x','BOOLEAN'); md.operation='DIFFERENCE'; md.object=cy; md.solver='EXACT'; md.material_mode='TRANSFER'; bpy.context.view_layer.objects.active=b; bpy.ops.object.modifier_apply(modifier='x'); bpy.data.objects.remove(cy)
    uv2(b,s); g=K.green(s,kind+'_green'); g.data.materials.append(pg); uv2(g,s)
    # open the body under the glasshouse, and the glasshouse floor
    gb=tab(s['gb']); lo,hi=(-.60,1.02) if red else (-.96,.82)
    q=bmesh.new(); q.from_mesh(b.data); bmesh.ops.delete(q,geom=[f for f in q.faces if f.normal.z>.3 and f.calc_center_median().z>.5 and lo<f.calc_center_median().x<hi and abs(f.calc_center_median().y)<float(gb(f.calc_center_median().x))-.045],context='FACES'); q.to_mesh(b.data); q.free()
    q=bmesh.new(); q.from_mesh(g.data); bmesh.ops.delete(q,geom=[f for f in q.faces if f.normal.z<-.6],context='FACES'); q.to_mesh(g.data); q.free()
    so=g.modifiers.new('s','SOLIDIFY'); so.thickness=.0045; so.offset=-1; so.use_rim=False
    x1,x0=s['x1'],s['x0']; ex+=lampset(bv,kind,op)
    gm=dirty('gmesh',(.012,.012,.013),.5,0,0,.10)
    for k,sgn in(('meshF',1),('meshB',-1),('holeF',1)):
        for P in op[k]:
            sy=abs(np.mean([z[0] for z in P]))<.05
            for p in([P] if sy else [P,mir(P)]):
                ex+=bucket(bv,p,'x',sgn,.16,blk,blk,.92)
                if k!='holeF' or red: ex+=grille(bv,p,sgn,.034 if red else .050,.0022 if red else .0038,.028,gm,'x')
    for P in op['holeS']:
        for sg in(1,-1): ex+=bucket(bv,P,'y',sg,.14,cf,blk,.8); ex.append(box('vn',-.75 if red else -.74,-.73 if red else -.72,*sorted((sg*(.80),sg*(.86))),.42 if red else .60,.66 if red else .78,cf,.004))
    def plate(xc,bend,wid,z,t,ext,back,m,sgn=1,up=0):
        v=[];f=[];n=40
        for i in range(n+1):
            y=wid*(2*i/n-1); xe=xc-sgn*bend*abs(y/wid)**2.6; u=up*max(0,abs(y/wid)-.86)/.14
            for a,zz in((ext-.004,z+t*.2),(ext,z+t*.5),(ext-.004,z+t),(-back,z+t),(-back,z)): v.append((xe+sgn*a,y,zz+u))
            if i: q=5*(i-1); f+=[(q+k,q+(k+1)%5,q+(k+1)%5+5,q+k+5) for k in range(5)]
        return prim('pl',v,f,m)
    wd=float(tab(s['wm'])(x1)); ex.append(plate(x1-.015,s['bend']*(1.0 if red else 1.25),wd*(.97 if red else .93),.100 if red else .118,.040,.035,.6,cf,1,.0))
    for sg in(1,-1):
        ex.append(box('sk',s['ra']+.44,s['fa']-.44,*sorted((sg*.78,sg*(.955 if red else .965))),.088,.108,cf,.006))
        mx,mz,my=(.62,.92,.80) if red else (.50,1.06,.86)
        mv=[];mf=[]; pr=[(-.115,.55,.50),(-.105,.86,.86),(-.03,1.,1.),(.06,.98,.98),(.105,.80,.84),(.122,.45,.50)]  # y, x-scale, z-scale
        sec=[(-.060,.052),(.020,.054),(.062,.030),(.074,-.006),(.056,-.034),(.010,-.048),(-.060,-.046)]
        for yy,xs,zs_ in pr: mv+=[(a*xs if a>0 else a,yy,b_*zs_+.010*(yy/.12)) for a,b_ in sec]
        for q in range(5): mf+=[(q*7+e,q*7+(e+1)%7,q*7+7+(e+1)%7,q*7+7+e) for e in range(7)]
        mf+=[tuple(range(7)),tuple(range(41,34,-1))]; me=prim('mi',mv,mf,cf if red else K.mat('archlip_'+kind),True); q=me.modifiers.new('s','SUBSURF'); q.levels=q.render_levels=2
        if sg<0: me.scale=(1,-1,1)
        me.location=(mx,sg*(my+.11),mz); ex.append(me)
        o_=ell('mg',(mx-.058,sg*(my+.11),mz),(.004,.092,.040),K.mat('chrome'),24); ex.append(o_)
        ex.append(tube([(mx+.03,sg*(my-.14),mz-.09),(mx+.02,sg*(my-.02),mz-.045),(mx,sg*(my+.05),mz-.02)],.012,cf,10))
        for yq in((.09,.20) if red else (.52,.65)):
            e=lathe('ex',[(.040,.0),(.046,.003),(.047,.01),(.047,.2),(.038,.2),(.038,.02)],dirty('exh',(.35,.30,.26),.35,1,0,.7,10,(.01,.01,.01)),40); e.rotation_euler=(0,0,math.radians(90)); e.location=(x0+.0,sg*yq,.40 if red else .30); ex.append(e)
    for i in range(7): y=-.60+i*.20; ex.append(box('df',x0+.02,x0+.5,y-.004,y+.004,.09,.27,cf,.002))
    bg=[]; 
    q=bmesh.new(); q.from_mesh(g.data); gv=BVHTree.FromBMesh(q); q.free()
    wp=[]
    for t in np.linspace(0,1,14):
        x=(1.10 if red else .88)-(.42 if red else .38)*t; y=-.10+.10*t; h=gv.ray_cast(Vector((x,y,2)),Vector((0,0,-1)))[0]
        if h: wp.append(h+Vector((.004,0,.012)))
    if len(wp)>2: ex.append(tube(wp,.006,blk,6))
    zr=float(tab(s['zr'])(-.35)); ex.append(tube([(-.35,.2,zr-.01),(-.42,.2,zr+.20)],.003,blk,6))
    zw=1.03 if red else 1.18; sp=.80 if red else .78
    n=36;v=[];f=[]
    prof=[(-.14,.0),(-.13,.016),(-.05,.030),(.05,.022),(.13,.004),(.05,-.004),(-.05,.006)]
    for i,y in enumerate(np.linspace(-sp,sp,n)):
        v+=[(x0+.12-a,y,zw-c*.9+.05*(a+.14)/.28) for a,c in prof]
        if i: z=7*(i-1); f+=[(z+k,z+(k+1)%7,z+(k+1)%7+7,z+k+7) for k in range(7)]
    f+=[tuple(range(7)),tuple(range(7*n-1,7*n-8,-1))]; ex.append(prim('wg',v,f,cf,False))
    for sg in(1,-1): ex.append(box('st',x0+.08,x0+.20,sg*.46-.005,sg*.46+.005,.84 if red else .98,zw+.01,cf,.002)); ex.append(box('ep',x0-.04,x0+.27,sg*(sp+.004)-.004,sg*(sp+.004)+.004,zw-.05,zw+.055,K.mat('archlip_'+kind),.003))
    cb=cabin(kind); shell=join([b,g]+ex+cb,kind+'_shell')
    link=bpy.context.scene.collection.objects.link; E=lambda n:(lambda o:(link(o),o)[1])(bpy.data.objects.new(n,None))
    root=E(kind); ch=E(kind+'_ch'); ch.parent=root; shell.parent=ch; wh=[]
    for ax,r,w,fr in((s['fa'],s['rf'],s['wf'],1),(s['ra'],s['rr'],s['wr'],0)):
        T=tyre(f'{kind}_t{fr}',r,w); R=rim(f'{kind}_r{fr}',r,w,kind); B=brake(f'{kind}_b{fr}',r,w,(.55,.36,.01) if red else (.5,.02,.015)); 
        for sg in(1,-1):
            # outer face just inside the arch lip
            h=hit(bv,'y',ax,r+.012+r+.05,sg); tw=abs(h.y)-w/2-.012
            hub=E(f'{kind}_hub{fr}{sg}'); hub.parent=root; hub.location=(ax,sg*tw,r-.014); sp_=E('spin'); sp_.parent=hub
            for o,p in((T,hub),(R,sp_),(B,hub)):
                if sg<0: o=o.copy(); link(o); o.scale=(1,-1,1)
                o.parent=p
            wh.append((hub,sp_,r,fr))
    return dict(root=root,ch=ch,wheels=wh,spec=s)
def uv2(ob,s):
    """like car.uv, but the whole nose is painted from the front so that lamps do not break at an edge"""
    me=ob.data; lay=me.uv_layers.new(name='A') if not me.uv_layers else me.uv_layers[0]; n=len(me.loops)
    co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); li=np.empty(n,int); me.loops.foreach_get('vertex_index',li)
    N=np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal',N); N=N.reshape(-1,3); ce=np.empty(len(me.polygons)*3); me.polygons.foreach_get('center',ce); ce=ce.reshape(-1,3); ls=np.empty(len(me.polygons),int); me.polygons.foreach_get('loop_total',ls)
    p=np.repeat(np.arange(len(ls)),ls); c=co[li]; g='green' in ob.name; red=s is SPEC['red']
    if g: side=(np.abs(N[:,1])>.60)&(N[:,0]<.42); fr=re=np.zeros(len(N),bool)
    else:
        side=np.abs(N[:,1])>.60; Y=np.abs(ce[:,1]); xl=s['x1']-s['bend']*np.clip(Y/float(tab(s['wm'])(s['x1'])),0,1.05)**2.6
        fr=(N[:,0]>(.16 if red else .30))&(ce[:,0]>xl-(.42 if red else .14))&(ce[:,2]<(.66 if red else .845))&(ce[:,0]>1.60); re=(N[:,0]<-.45)&(ce[:,0]<s['x0']+.3)
    k=np.where(fr,3,np.where(re,4,np.where(side,np.where(N[:,1]>0,0,1),2)))[p]; px=(c[:,0]+2.6)*S; U=np.empty(n);V=np.empty(n)
    for i,o in((0,OFF['L']),(1,OFF['R'])): m=k==i; U[m]=px[m]; V[m]=o+(1.5-c[m,2])*S
    m=k==2; U[m]=px[m]; V[m]=OFF['T']+(1.1-c[m,1])*S
    m=k==3; U[m]=(c[m,1]+1.1)*S; V[m]=OFF['F']+(1.5-c[m,2])*S
    m=k==4; U[m]=1760+(c[m,1]+1.1)*S; V[m]=OFF['F']+(1.5-c[m,2])*S
    out=np.empty(n*2); out[0::2]=U/W; out[1::2]=1-V/H; lay.data.foreach_set('uv',out)
