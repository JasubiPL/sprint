"""Forma por secciones, atlas de pintura y piezas básicas. Autos originales, sin marcas."""
import bpy, math, numpy as np, cairocffi as C, os
from pathlib import Path
OUT=str(Path(__file__).resolve().parents[3]/'_out')+os.sep; os.makedirs(OUT,exist_ok=True)
from scipy.interpolate import PchipInterpolator as P, BSpline
S=787; W=4096; HS=1180; HT=1732; H=HS*3+HT
OFF={'L':0,'R':HS,'T':2*HS,'F':2*HS+HT}
def tab(d): k=sorted(d); return P(k,[d[i] for i in k],extrapolate=True)
SPEC={}
SPEC['red']=dict(x0=-2.22,x1=2.33,fa=1.25,ra=-1.40,rf=.345,rr=.36,wf=.30,wr=.36,bend=.50,rbend=.16,
 wm={-2.22:.89,-1.4:.985,-.7:.93,.1:.885,.7:.92,1.25:.97,1.8:.93,2.33:.82},
 zb={-2.22:.26,-1.9:.16,-1.4:.12,2.0:.11,2.33:.13},
 zm={-2.22:.62,-1.4:.60,0:.44,1.25:.50,2.33:.33},
 zs={-2.22:.88,-1.4:.945,-.7:.83,.1:.735,.7:.755,1.25:.80,1.8:.68,2.33:.45},
 zc={-2.22:.86,-1.4:.90,-.6:.84,.2:.78,1.25:.67,1.8:.55,2.33:.41},
 gx0=-1.95,gx1=1.22,
 zr={-1.95:.84,-1.3:1.0,-.7:1.12,-.2:1.18,.1:1.175,.45:1.08,.85:.87,1.22:.62},
 gb={-1.95:.40,-1.3:.58,-.5:.73,.3:.76,.85:.70,1.22:.56},
 gr={-1.95:.26,-1.3:.40,-.5:.51,.3:.53,.85:.53,1.22:.44},gz=.60)
SPEC['blue']=dict(x0=-2.40,x1=2.38,fa=1.42,ra=-1.30,rf=.35,rr=.355,wf=.29,wr=.32,bend=.26,rbend=.12,
 wm={-2.4:.87,-1.3:.975,-.5:.925,.5:.92,1.42:.965,2.0:.94,2.38:.88},
 zb={-2.4:.30,-2.0:.18,-1.3:.15,2.38:.15},
 zm={-2.4:.66,-1.3:.64,0:.55,1.42:.60,2.38:.56},
 zs={-2.4:.96,-1.3:1.04,-.5:.95,.5:.93,1.42:.98,2.0:.92,2.38:.84},
 zc={-2.4:1.02,-1.3:1.02,-.4:.96,.5:1.0,1.42:1.0,2.0:.93,2.38:.85},
 gx0=-2.12,gx1=.98,
 zr={-2.12:.98,-1.6:1.16,-1.0:1.31,-.5:1.375,-.1:1.375,.25:1.29,.6:1.11,.98:.88},
 gb={-2.12:.55,-1.4:.68,-.6:.76,.2:.77,.6:.74,.98:.62},
 gr={-2.12:.42,-1.4:.50,-.6:.55,.2:.56,.6:.58,.98:.52},gz=.82)

def section(pts,n):
    pts=np.array(pts); m=len(pts);k=3
    t=np.r_[[0]*k,np.linspace(0,1,m-k+1),[1]*k]
    return BSpline(t,pts,k)(np.linspace(0,1,n))
def grid_mesh(name,rows,cap0=True,cap1=True):
    # rows: (nx, nv, 3) closed loops in v
    nx,nv,_=rows.shape; v=rows.reshape(-1,3).tolist(); f=[]
    for i in range(nx-1):
        for j in range(nv):
            a=i*nv+j;b=i*nv+(j+1)%nv; f.append((a,b,b+nv,a+nv))
    for i,c in((0,cap0),(nx-1,cap1)):
        if c:
            o=len(v); v.append(rows[i].mean(0).tolist())
            for j in range(nv):
                a=i*nv+j;b=i*nv+(j+1)%nv; f.append((b,a,o) if i==0 else (a,b,o))
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.update()
    ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob)
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); return ob
def recalc(ob):
    import bmesh
    b=bmesh.new(); b.from_mesh(ob.data); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(ob.data); b.free()
def mirror(h): # half curve from bottom center to top center
    o=h[::-1][1:-1].copy(); o[:,0]*=-1; return np.vstack([h,o])
def body(s,name):
    T={k:tab(s[k]) for k in('wm','zb','zm','zs','zc')}
    x0,x1=s['x0'],s['x1']; R=s.get('R',.17)
    u=np.linspace(0,1,34); e=R*(1-np.cos(u*np.pi/2))
    xs=np.r_[x0+e[:-1],np.linspace(x0+R,x1-R,380),(x1-e[::-1])[1:]]
    rows=[]
    for x in xs:
        w,zb,zm,zs,zc=[float(T[k](x)) for k in('wm','zb','zm','zs','zc')]
        h=section([(0,zb),(w*.5,zb),(w*.90,zb),(w*.955,zb+.03),(w*.95,zb+.12),(w*1.0,zm-.06),(w*1.015,zm+.03),
                   (w*.968,(zm+zs)/2+.03),(w*.94,zs-.03),*([(w*.925,zs-.004)]*s.get('cr',1)),(w*.86,zs+.012),(w*.72,zs+.004),(w*.5,(zs+zc)/2+.004),(w*.25,zc),(0,zc)],104)
        d=min(x-x0,x1-x)
        if d<R:
            q=max(0,1-d/R); sc=(1-q**2.6)**(1/2.6); lo=.0
            c=(zb+zs)/2; sy=.80+.20*sc; sz=.52+.48*sc
            h=np.c_[h[:,0]*sy,c+(h[:,1]-c)*sz]
        l=mirror(h); X=np.full(len(l),x)
        yy=np.clip(np.abs(l[:,0])/w,0,1.05)
        wf=np.clip((x-1.62)/(x1-1.62),0,1)**1.3; wr=np.clip((x0+.6-x)/.6,0,1)**1.3
        X=X-s['bend']*yy**2.6*wf+s['rbend']*yy**2.6*wr
        rows.append(np.c_[X,l])
    ob=grid_mesh(name,np.array(rows)); recalc(ob); return ob
def green(s,name):
    T={k:tab(s[k]) for k in('zr','gb','gr')}
    rows=[]
    for x in np.linspace(s['gx0'],s['gx1'],520):
        z,b,r=[float(T[k](x)) for k in('zr','gb','gr')]; g=min(s['gz'],z-.05)
        h=section([(0,g),(b*.6,g),(b,g),(b,g+.02),(b*.985,g+(z-g)*.3),((b+r)/2+.03,g+(z-g)*.66),(r+.045,z-.05),(r-.03,z-.012),(r*.6,z),(0,z+.004)],150)
        l=mirror(h); X=x-.20*(l[:,0]/b)**2*np.clip((x-.0)/.6,0,1); rows.append(np.c_[X,l])
    ob=grid_mesh(name,np.array(rows)); recalc(ob); return ob

def uv(ob,s):
    me=ob.data
    lay=me.uv_layers.new(name='A') if not me.uv_layers else me.uv_layers[0]
    n=len(me.loops); co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    li=np.empty(n,int); me.loops.foreach_get('vertex_index',li)
    N=np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal',N); N=N.reshape(-1,3)
    ce=np.empty(len(me.polygons)*3); me.polygons.foreach_get('center',ce); ce=ce.reshape(-1,3)
    ls=np.empty(len(me.polygons),int); me.polygons.foreach_get('loop_total',ls)
    p=np.repeat(np.arange(len(ls)),ls); c=co[li]
    isg='green' in ob.name
    side=np.abs(N[:,1])>.62
    if isg: side=(np.abs(N[:,1])>.60)&(N[:,0]<.42)
    fr=(N[:,0]>.52)&(ce[:,0]>s['x1']-.75)&~isg; re=(N[:,0]<-.55)&(ce[:,0]<s['x0']+.4)&~isg
    k=np.where(fr,3,np.where(re,4,np.where(side,np.where(N[:,1]>0,0,1),2)))[p]
    px=(c[:,0]+2.6)*S; U=np.empty(n);V=np.empty(n)
    for i,o in((0,OFF['L']),(1,OFF['R'])):
        m=k==i; U[m]=px[m]; V[m]=o+(1.5-c[m,2])*S
    m=k==2; U[m]=px[m]; V[m]=OFF['T']+(1.1-c[m,1])*S
    m=k==3; U[m]=(c[m,1]+1.1)*S; V[m]=OFF['F']+(1.5-c[m,2])*S
    m=k==4; U[m]=1760+(c[m,1]+1.1)*S; V[m]=OFF['F']+(1.5-c[m,2])*S
    out=np.empty(n*2); out[0::2]=U/W; out[1::2]=1-V/H; lay.data.foreach_set('uv',out)

class Atlas:
    """col = colour, mrp: R rough, G metallic, B emission"""
    def __init__(a,base,mr):
        a.s=[C.ImageSurface(C.FORMAT_RGB24,W,H) for _ in 'ab']; a.c=[C.Context(q) for q in a.s]
        for c,k in zip(a.c,(base,mr)): c.set_source_rgb(*k); c.paint()
    def view(a,v):
        a.v=v
        for c in a.c:
            c.identity_matrix(); c.reset_clip()
            if v in'LR': c.rectangle(0,OFF[v],W,HS); c.clip(); c.translate(2.6*S,OFF[v]+1.5*S); c.scale(S,-S)
            elif v=='T': c.rectangle(0,OFF['T'],W,HT); c.clip(); c.translate(2.6*S,OFF['T']+1.1*S); c.scale(S,-S)
            else:
                o=0 if v=='F' else 1760
                c.rectangle(o,OFF['F'],1735,HS); c.clip(); c.translate(o+1.1*S,OFF['F']+1.5*S); c.scale(S,-S)
    def shape(a,pts,col,mr,smooth=0,line=None,close=True,mir=False):
        for sg in((1,-1) if mir else (1,)):
            q=[(x,y*sg) if a.v=='T' else (x*sg,y) for x,y in pts]
            for c,k in zip(a.c,(col,mr)):
                c.set_source_rgb(*k); c.new_path(); n=len(q)
                if smooth and close:
                    mid=lambda i:((q[i%n][0]+q[(i+1)%n][0])/2,(q[i%n][1]+q[(i+1)%n][1])/2)
                    r=smooth
                    for i in range(n):
                        p0,p1,p2=q[i-1],q[i],q[(i+1)%n]
                        A=(p1[0]+(p0[0]-p1[0])*r,p1[1]+(p0[1]-p1[1])*r);B=(p1[0]+(p2[0]-p1[0])*r,p1[1]+(p2[1]-p1[1])*r)
                        (c.move_to if i==0 else c.line_to)(*A)
                        c.curve_to(A[0]+(p1[0]-A[0])*.66,A[1]+(p1[1]-A[1])*.66,B[0]+(p1[0]-B[0])*.66,B[1]+(p1[1]-B[1])*.66,*B)
                else:
                    c.move_to(*q[0]); [c.line_to(*z) for z in q[1:]]
                if close:c.close_path()
                if line: c.set_line_width(line); c.set_line_join(C.LINE_JOIN_ROUND); c.stroke()
                else: c.fill()
    def disc(a,x,y,r,col,mr,line=None):
        for c,k in zip(a.c,(col,mr)):
            c.set_source_rgb(*k); c.new_path(); c.arc(x,y,r,0,7); 
            if line: c.set_line_width(line);c.stroke()
            else:c.fill()
    def text(a,t,x,y,size,col,mr,flip=False,rot=0):
        for c,k in zip(a.c,(col,mr)):
            c.save(); c.set_source_rgb(*k); c.select_font_face('DejaVu Sans',C.FONT_SLANT_OBLIQUE,C.FONT_WEIGHT_BOLD)
            c.translate(x,y); c.rotate(rot); c.scale(-1 if flip else 1,-1); c.set_font_size(size)
            e=c.text_extents(t); c.move_to(-e[0]-e[2]/2,-e[1]-e[3]/2); c.show_text(t); c.restore()
    def mesh(a,pts,step,lw):
        for c in a.c:
            c.save(); c.new_path(); [c.line_to(*p) for p in pts]; c.close_path(); c.clip()
        xs=[p[0] for p in pts]; ys=[p[1] for p in pts]; h=max(ys)-min(ys); x=min(xs)-h
        while x<max(xs)+h:
            for q in(((x,min(ys)),(x+h,max(ys))),((x+h,min(ys)),(x,max(ys)))):
                a.shape(q,(.10,.10,.11),(.35,.8,0),line=lw,close=False)
            x+=step
        for c in a.c:c.restore()
    def images(a,name):
        r=[]
        for q,t in zip(a.s,('col','mr')):
            f=f'{OUT}{name}_{t}.png'; q.write_to_png(f); im=bpy.data.images.load(f,check_existing=False)
            if t=='mr': im.colorspace_settings.name='Non-Color'
            r.append(im)
        return r
BLK=(.012,.012,.014); GL=(.05,0,0); MAT=(.55,0,0); GAP=(.008,.008,.008)
def paint_red():
    pc=(.80,.02,.015); pm=(.28,.0,0); a=Atlas(pc,pm)
    lamp=((1,.96,.9),(.1,0,.85)); tail=((1,.03,.02),(.2,0,.55)); WH=(.9,.9,.9)
    for v in'LR':
        a.view(v)
        a.shape([(-2.6,.0),(2.6,0),(2.6,.175),(1.6,.175),(-1.0,.20),(-2.6,.24)],BLK,(.35,0,0))
        a.shape([(-.98,.36),(-.90,.70),(-.50,.655),(-.12,.52),(-.40,.40)],BLK,MAT,.25)          # side intake
        a.shape([(-1.02,.30),(-.95,.735),(-.45,.69),(.62,.56)],GAP,MAT,line=.006,close=False)
        a.shape([(.72,.24),(.80,.52),(.62,.80)],GAP,MAT,line=.006,close=False)                 # door front
        a.shape([(-.38,.26),(.72,.24)],GAP,MAT,line=.006,close=False)
        a.shape([(-.38,.26),(-.46,.5),(-.62,.9)],GAP,MAT,line=.006,close=False)
        a.shape([(-1.55,.80),(-1.72,.80),(-1.76,.74),(-1.60,.74)],BLK,MAT,.2)
        # side glass
        a.shape([(.93,.80),(.60,.965),(.25,1.075),(-.12,1.10),(-.52,1.04),(-.80,.93),(-.60,.86),(.10,.815)],BLK,GL,.22)
        a.shape([(-.92,.93),(-1.12,.97),(-1.38,.93),(-1.05,.90)],BLK,GL,.2)
        a.shape([(1.72,.60),(2.05,.52),(2.12,.47),(1.78,.52)],*lamp,.2)
        a.disc(.17,.475,.17,WH,(.3,0,0)); a.text('7',.17,.475,.26,BLK,(.3,0,0),flip=(v=='L'))
    a.view('T')
    a.shape([(1.30,0),(1.22,.45),(.92,.70),(.42,.475),(.36,0)],BLK,GL,.12,mir=True)
    a.shape([(1.30,-.3),(1.30,.3),(.36,.3),(.36,-.3)],BLK,GL)
    a.shape([(-.80,-.40),(-.80,.40),(-1.55,.27),(-1.55,-.27)],BLK,(.12,0,0),.1)
    for i in range(6): x=-.9-i*.105; w=.36-i*.022; a.shape([(x,-w),(x,w)],pc,pm,line=.028,close=False)
    a.shape([(1.95,.12),(1.90,.58),(1.60,.50),(1.64,.12)],BLK,MAT,.25,mir=True)      # hood vents
    a.shape([(1.32,0),(1.40,.55),(1.22,.78)],GAP,MAT,line=.006,close=False,mir=True)
    a.shape([(1.70,.70),(2.06,.66),(2.10,.58),(1.76,.80)],*lamp,.2,mir=True)
    a.shape([(-1.86,-.84),(-1.86,.84)],GAP,MAT,line=.008,close=False)
    a.view('F')
    a.shape([(-1.1,0),(1.1,0),(1.1,.155),(-1.1,.155)],BLK,(.35,0,0))
    a.shape([(.40,.17),(.86,.19),(.84,.35),(.46,.31)],BLK,MAT,.25,mir=True); a.shape([(-.34,.17),(.34,.17),(.30,.27),(-.30,.27)],BLK,MAT,.2)
    a.mesh([(-.34,.17),(.34,.17),(.30,.27),(-.30,.27)],.03,.005)
    a.shape([(.52,.44),(.86,.50),(.90,.58),(.60,.49)],*lamp,.2,mir=True)
    a.view('B')
    a.shape([(-.9,0),(.9,0),(.9,.40),(-.9,.40)],BLK,MAT,.1); a.shape([(-.78,.60),(.78,.60),(.74,.74),(-.74,.74)],BLK,MAT,.2)
    a.mesh([(-.78,.60),(.78,.60),(.74,.74),(-.74,.74)],.035,.005)
    for y in(-.66,-.47,.47,.66): a.disc(y,.67,.075,BLK,GL); a.disc(y,.67,.056,*tail,line=.026)
    return a.images('red'),pc
def paint_blue():
    pc=(.012,.07,.42); pm=(.28,.25,0); a=Atlas(pc,pm); WH=(.88,.88,.88); wm=(.28,0,0)
    lamp=((1,.97,.92),(.1,0,.8)); tail=((1,.03,.02),(.2,0,.55))
    for v in'LR':
        a.view(v)
        a.shape([(-2.6,0),(2.6,0),(2.6,.20),(-1,.22),(-2.6,.30)],BLK,(.35,0,0))
        a.shape([(-1.0,.27),(1.05,.27),(1.05,.33),(-1.0,.33)],WH,wm); 
        a.shape([(.98,.25),(.95,.60),(.86,.98)],GAP,MAT,line=.007,close=False)
        a.shape([(-.42,.25),(-.46,.6),(-.38,.98)],GAP,MAT,line=.007,close=False); a.shape([(-.42,.25),(.98,.25)],GAP,MAT,line=.007,close=False)
        a.shape([(-.78,.76),(-.55,.80),(-.62,.60),(-.85,.56)],BLK,MAT,.2)
        a.shape([(1.86,.60),(2.0,.62),(1.98,.52),(1.87,.50)],BLK,MAT,.2)
        a.shape([(.62,.99),(.28,1.20),(-.10,1.295),(-.55,1.295),(-.95,1.20),(-1.02,1.03),(-.5,1.0)],BLK,GL,.15)
        a.shape([(-.62,.95),(-.62,1.32)],pc,pm,line=.05,close=False)
        a.shape([(-1.12,1.05),(-1.10,1.18),(-1.42,1.12),(-1.55,1.07)],BLK,GL,.15)
        a.shape([(2.03,.70),(2.20,.70),(2.20,.80),(2.03,.82)],*lamp,.2)
        a.shape([(-2.30,.72),(-2.14,.74),(-2.14,.86),(-2.30,.86)],*tail,.2)
        a.disc(.27,.62,.20,WH,(.3,0,0)); a.text('23',.27,.62,.235,BLK,(.3,0,0),flip=(v=='L'))
    a.view('T')
    a.shape([(-2.6,-.62),(2.6,-.62),(2.6,-.36),(-2.6,-.36)],WH,wm)      # single offset stripe
    a.shape([(-2.6,-.31),(2.6,-.31),(2.6,-.275),(-2.6,-.275)],WH,wm)
    a.shape([(1.06,-.4),(1.06,.4),(.92,.66),(.68,.73),(.10,.54),(.06,0),(.10,-.54),(.68,-.73),(.92,-.66)],BLK,GL,.1)
    a.shape([(-1.02,-.44),(-1.02,.44),(-1.92,.40),(-1.92,-.40)],BLK,GL,.08)
    a.shape([(1.72,.14),(1.68,.40),(1.36,.40),(1.32,.14)],BLK,MAT,.25,mir=True)
    a.shape([(1.10,.0),(1.02,.72),(.95,.80)],GAP,MAT,line=.007,close=False,mir=True)
    a.shape([(-2.02,-.78),(-2.02,.78)],GAP,MAT,line=.008,close=False)
    a.view('F')
    a.shape([(-.62,.3),(-.36,.3),(-.36,1.2),(-.62,1.2)],WH,wm); a.shape([(-.31,.3),(-.275,.3),(-.275,1.2),(-.31,1.2)],WH,wm)
    a.shape([(-1.1,0),(1.1,0),(1.1,.19),(-1.1,.19)],BLK,(.35,0,0))
    g=[(-.60,.54),(.60,.54),(.56,.76),(-.56,.76)]; a.shape(g,BLK,MAT,.12); a.mesh(g,.045,.007)
    g=[(-.62,.23),(.62,.23),(.54,.44),(-.54,.44)]; a.shape(g,BLK,MAT,.12); a.mesh(g,.045,.007)
    a.shape([(.66,.66),(.95,.67),(.95,.78),(.64,.755)],*lamp,.2,mir=True)
    a.shape([(.70,.28),(.92,.30),(.90,.44),(.74,.42)],BLK,MAT,.2,mir=True)
    a.view('B')
    a.shape([(-.9,0),(.9,0),(.9,.42),(-.9,.42)],BLK,MAT,.08); a.shape([(-.80,.66),(.80,.66),(.80,.87),(-.80,.87)],BLK,(.2,0,0),.1)
    for i in range(3):
        y=.34+i*.155; a.shape([(y,.685),(y+.11,.685),(y+.11,.85),(y,.85)],*tail,.15,mir=True)
    a.text('V8',0,.765,.11,WH,wm,flip=True)
    return a.images('blue'),pc

_m={}
def mat(name,col=(.5,.5,.5),rough=.5,metal=0,coat=0,emit=None,es=1,alpha=1):
    if name in _m: return _m[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.03; b.inputs['Alpha'].default_value=alpha
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    _m[name]=m; return m
def paintmat(name,imgs):
    m=mat(name); nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new
    t=[]
    for im in imgs:
        n=nt.nodes.new('ShaderNodeTexImage'); n.image=im; n.extension='EXTEND'; t.append(n)
    L(t[0].outputs[0],b.inputs['Base Color']); s=nt.nodes.new('ShaderNodeSeparateColor'); L(t[1].outputs[0],s.inputs[0])
    L(s.outputs[0],b.inputs['Roughness']); L(s.outputs[1],b.inputs['Metallic'])
    # clear coat only where it is smooth
    r=nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value=.33; r.inputs[2].default_value=.5; r.inputs[3].default_value=1; r.inputs[4].default_value=0
    L(s.outputs[0],r.inputs[0]); L(r.outputs[0],b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value=.02
    e=nt.nodes.new('ShaderNodeMath'); e.operation='MULTIPLY'; e.inputs[1].default_value=9; L(s.outputs[2],e.inputs[0])
    L(t[0].outputs[0],b.inputs['Emission Color']); L(e.outputs[0],b.inputs['Emission Strength'])
    return m
def prim(name,verts,faces,m,smooth=False,bevel=0):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update(); ob=bpy.data.objects.new(name,me)
    bpy.context.scene.collection.objects.link(ob); me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if bevel: b=ob.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=2
    return ob
def box(name,x0,x1,y0,y1,z0,z1,m,bevel=.008,dz=0):
    v=[(x,y,z+(dz if x==x0 else 0)) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]
    return prim(name,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,bevel=bevel)
def lathe(name,prof,m,n=72,smooth=True):  # profile (r,y), axis y
    v=[];f=[];k=len(prof)
    for i in range(n):
        a=2*math.pi*i/n; v+=[(r*math.cos(a),y,r*math.sin(a)) for r,y in prof]
        for j in range(k-1): q=(i+1)%n; f.append((i*k+j,i*k+j+1,q*k+j+1,q*k+j))
    return prim(name,v,f,m,smooth)
def join(obs,name):
    c=bpy.context; bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        c.view_layer.objects.active=o; o.select_set(True)
        for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    c.view_layer.objects.active=obs[0]; bpy.ops.object.join(); o=c.view_layer.objects.active; o.name=name; return o
def wheel(name,r,w,kind):
    ty=mat('tyre',(.018,.018,.019),.75); ri=mat('rim_'+kind,(.62,.62,.64) if kind=='red' else (.035,.035,.04),.25,1); lip=mat('lip',(.75,.75,.77),.18,1)
    h=w/2; ro=r*.735
    t=lathe('t',[(ro,-h*.86),(ro+.012,-h*.95),(r*.88,-h*1.02),(r*.965,-h*.93),(r,-h*.72),(r,-h*.36),(r-.007,-h*.34),(r-.007,-h*.28),(r,-h*.26),(r,h*.26),(r-.007,h*.28),(r-.007,h*.34),(r,h*.36),(r,h*.72),(r*.965,h*.93),(r*.88,h*1.02),(ro+.012,h*.95),(ro,h*.86)],ty)
    b=lathe('b',[(ro+.004,h*.90),(ro-.012,h*.92),(ro-.022,h*.80),(ro-.035,h*.3),(ro-.03,-h*.88)],lip)
    obs=[t,b]
    # yellow compound ring on the sidewall helps the wheel read as spinning
    n=10 if kind=='red' else 5
    for i in range(n):
        for d in((0,) if kind=='red' else (-.17,.17)):
            a=2*math.pi*i/n; w0,w1=(.024,.017) if kind=='red' else (.018,.024)
            r0,r1=.05,ro-.018; y0,y1=h*.62,h*.84
            R=lambda rr,off,y,aa=a:( rr*math.cos(aa+d*(rr/r1)**.4)-off*math.sin(aa), y, rr*math.sin(aa+d*(rr/r1)**.4)+off*math.cos(aa))
            v=[];f=[];K=6
            for j in range(K+1):
                q=j/K; rr=r0+(r1-r0)*q; o=w0+(w1-w0)*q; y=y0+(y1-y0)*q**1.6
                v+=[R(rr,-o,y-.03),R(rr,-o*.7,y),R(rr,o*.7,y),R(rr,o,y-.03)]
                if j: z=4*(j-1); f+=[(z+k,z+k+1,z+k+5,z+k+4) for k in range(3)]
            obs.append(prim('sp',v,f,ri))
    obs.append(lathe('hub',[(0,h*.66),(.035,h*.66),(.062,h*.6),(.07,h*.4)],ri,32))
    return join(obs,name)
def brake(name,r,w,col):
    h=w/2; d=lathe('d',[(.07,h*.22),(r*.58,h*.22),(r*.58,h*.05),(.07,h*.05)],mat('disc',(.35,.33,.31),.3,1),48)
    back=lathe('bk',[(0,-h*.3),(r*.7,-h*.3)],mat('blk',(.006,.006,.006),.8),32)
    v=[];f=[]; m=mat('cal_'+name,col,.3,0,1)
    for i in range(9):
        a=math.radians(140+i*9); 
        for rr,y in((r*.40,h*.36),(r*.63,h*.36),(r*.63,-.02),(r*.40,-.02)): v.append((rr*math.cos(a),y,rr*math.sin(a)))
        if i: z=4*(i-1); f+=[(z+k,z+(k+1)%4,z+(k+1)%4+4,z+k+4) for k in range(4)]
    f+=[(0,1,2,3),(35,34,33,32)]
    return join([d,back,prim('c',v,f,m)],name)

