"""Línea central (s, d), cintas, valla, anuncios inventados y árboles."""
import os,bpy,math,sys,time,random,numpy as np,cairocffi as C
import car_base as car
from car_base import mat,prim,box
from mathutils import Vector,Matrix,Euler
D=car.OUT
R0=60.; S1=500.; ANG=math.radians(115)
def cen(s):
    if s<S1: return s,0.,0.
    a=min((s-S1)/R0,ANG); x=S1+R0*math.sin(a); y=-R0+R0*math.cos(a); e=max(0,s-S1-R0*ANG)
    return x+e*math.cos(a),y-e*math.sin(a),-a
def pos(s,d,z=0):
    x,y,h=cen(s); return Vector((x-d*math.sin(h),y+d*math.cos(h),z))
def ribbon(name,s0,s1,prof,m,ds=None):
    ds=ds or 3; n=max(1,int(round((s1-s0)/ds))); v=[];f=[];uv=[];k=None
    for i in range(n+1):
        s=s0+(s1-s0)*i/n; p=prof(s) if callable(prof) else prof; k=len(p)
        for d,z in p: v.append(pos(s,d,z)); uv.append((s,d if abs(p[0][0]-p[-1][0])>.3 else z))
        if i: q=k*(i-1); f+=[(q+j,q+k+j,q+k+j+1,q+j+1) for j in range(k-1)]
    o=prim(name,v,f,m); l=o.data.uv_layers.new(name='A')
    for lp in o.data.loops: l.data[lp.index].uv=uv[lp.vertex_index]
    return o
class N:
    def __init__(s,m): s.m=m; s.t=m.node_tree; s.b=s.t.nodes.get('Principled BSDF')
    def n(s,typ,ins=None,**k):
        q=s.t.nodes.new('ShaderNode'+typ)
        for a,b in k.items(): setattr(q,a,b)
        for a,b in (ins or {}).items():
            if hasattr(b,'is_output'): s.t.links.new(b,q.inputs[a])
            else: q.inputs[a].default_value=b
        return q
    def l(s,a,b): s.t.links.new(a,s.b.inputs[b])
    def math(s,op,a,b=0,c=0): return s.n('Math',{0:a,1:b,2:c},operation=op).outputs[0]
    def noise(s,vec,sc,det=3,rough=.55): return s.n('TexNoise',{'Vector':vec,'Scale':sc,'Detail':det,'Roughness':rough}).outputs[0]
    def ramp(s,f,*st):
        r=s.n('ValToRGB',{0:f}); e=r.color_ramp.elements
        while len(e)<len(st): e.new(.5)
        for q,(p,c) in zip(e,st): q.position=p; q.color=(*c,1)
        return r.outputs[0]
    def mix(s,f,a,b,blend='MIX'):
        q=s.n('Mix',data_type='RGBA',blend_type=blend)
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'is_output'): s.t.links.new(v,q.inputs[i])
            else: q.inputs[i].default_value=v if i==0 else (*v,1)
        return q.outputs[2]
    def bump(s,h,st,dist=.01): s.l(s.n('Bump',{'Strength':st,'Distance':dist,'Height':h}).outputs[0],'Normal')
def simple(name,c1,c2,sc,rough=.9,sc2=.15,c3=None,b=.6):
    m=mat(name,rough=rough); k=N(m); g=k.n('NewGeometry').outputs[0]; f=k.noise(g,sc,4,.7)
    col=k.ramp(f,(.32,c1),(.68,c2))
    if c3: col=k.mix(k.ramp(k.noise(g,sc2,4),(.4,(0,0,0)),(.6,(.75,.75,.75))),col,c3)
    k.l(col,'Base Color'); k.bump(f,b,.03); return m
def stripe(name,per,a,b,axis=0,rough=.45):
    m=mat(name,rough=rough); k=N(m); sp=k.n('SeparateXYZ',{0:k.n('UVMap').outputs[0]})
    f=k.math('GREATER_THAN',k.math('FRACT',k.math('DIVIDE',sp.outputs[axis],per)),.5)
    dirt=k.noise(k.n('NewGeometry').outputs[0],3,4,.7)
    col=k.mix(f,a,b); col=k.mix(k.ramp(dirt,(.45,(0,0,0)),(.75,(.7,.7,.7))),col,(.05,.045,.04)); k.l(col,'Base Color'); return m
def ads():
    W,H=4096,256; s=C.ImageSurface(C.FORMAT_RGB24,W,H); c=C.Context(s)
    A=[('VOLTRA',(.02,.05,.35),(1,1,1)),('RAYO OIL',(.95,.75,.02),(.05,.05,.05)),('NEXO',(.92,.92,.92),(.75,.03,.05)),('PISTA 10',(.05,.05,.05),(.2,.95,.5)),('KUMO TYRES',(.8,.03,.04),(1,1,1)),('ALTAVIA',(.9,.92,.95),(.03,.2,.5))]
    w=W/len(A)
    for i,(t,b,f) in enumerate(A):
        c.set_source_rgb(*b); c.rectangle(i*w,0,w+1,H); c.fill(); c.set_source_rgb(*f); c.select_font_face('Montserrat',C.FONT_SLANT_ITALIC,C.FONT_WEIGHT_BOLD)
        c.set_font_size(150); e=c.text_extents(t); k=min(1,w*.86/e[2]); c.set_font_size(150*k); e=c.text_extents(t); c.move_to(i*w+w/2-e[2]/2-e[0],H/2-e[1]-e[3]/2); c.show_text(t)
    s.write_to_png(D+'ads.png'); im=bpy.data.images.load(D+'ads.png')
    r=[]
    for nm,sg in(('adsL',1),('adsR',-1)):
        m=mat(nm,rough=.4); k=N(m); mp=k.n('Mapping',{'Vector':k.n('UVMap').outputs[0],'Scale':(sg/17,1/1.05,1),'Location':(0,0,0)})
        k.l(k.n('TexImage',{0:mp.outputs[0]},image=im).outputs[0],'Base Color'); r.append(m)
    return r
def link(o): bpy.context.scene.collection.objects.link(o); return o
def inst(o,loc,rot=0,sc=1):
    q=o.copy(); link(q); q.location=loc; q.rotation_euler=(0,0,rot); q.scale=(sc,)*3; return q
def attrmat(name,rough):
    m=mat(name,rough=rough); k=N(m); a=k.n('Attribute',attribute_name='col'); r=k.n('ObjectInfo').outputs['Random']
    k.l(k.n('HueSaturation',{'Color':a.outputs[0],'Hue':k.math('ADD',.47,k.math('MULTIPLY',r,.06))}).outputs[0] if name=='people' else a.outputs[0],'Base Color'); return m
def colmesh(name,v,f,c,m):
    o=prim(name,v,f,m); a=o.data.color_attributes.new('col','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[np.array(c),np.ones(len(c))].astype('f').ravel()); return o
def tree(seed):
    r=random.Random(seed); v=[];f=[];c=[]
    H=r.uniform(8,12)
    for i in range(8):
        a=i*math.pi/4; v+=[(.25*math.cos(a),.25*math.sin(a),0),(.1*math.cos(a),.1*math.sin(a),H*.7)]; c+=[(.07,.05,.035)]*2
    f+=[(2*i,2*((i+1)%8),2*((i+1)%8)+1,2*i+1) for i in range(8)]
    bl=[(r.uniform(-1.9,1.9),r.uniform(-1.9,1.9),H*r.uniform(.35,.92),r.uniform(1.1,2.1)) for _ in range(16)]
    for _ in range(15000):
        x,y,z,R=r.choice(bl); d=Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized(); p=Vector((x,y,z))+d*R*r.uniform(.7,1.05)
        t=d.cross(Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1)))).normalized(); u=(d.cross(t)+d*r.uniform(-.6,.6)).normalized(); s=r.uniform(.07,.15); o=len(v)
        g=r.uniform(.6,1.3)*(.6+.5*(z/H)); v+=[p-t*s,p-u*s*.6,p+t*s,p+u*s*.6]; c+=[(.040*g,.068*g,.016*g)]*4; f.append((o,o+1,o+2,o+3))
    return colmesh('tree',v,f,c,attrmat('leaf',.7))
def fence(s0,s1,df,side):
    mm=mat('wire',(.22,.23,.24),.5,.6,alpha=.16); po=mat('post',(.35,.36,.37),.4,.8)
    ribbon('fw',s0,s1,lambda s:[(df(s),1.05),(df(s),3.4),(df(s)-side*.7,4.1)],mm)
    for z in(1.5,2.1,2.7,3.3): ribbon('cb',s0,s1,lambda s:[(df(s)-side*.05,z-.012),(df(s)-side*.05,z+.012)],po)
    v=[];f=[]
    for s in np.arange(s0,s1,4):
        o=len(v); d=df(s)+side*.06
        for z,dd in((0,0),(3.4,0),(4.15,-side*.75)):
            for a,b in((-.05,-.05),(.05,-.05),(.05,.05),(-.05,.05)): v.append(pos(s+a,d+dd+b,z))
        for l in(0,4): f+=[(o+l+i,o+l+(i+1)%4,o+l+4+(i+1)%4,o+l+4+i) for i in range(4)]
    prim('posts',v,f,po)
