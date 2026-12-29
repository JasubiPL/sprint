"""Hornea oclusion ambiental por vertice y escribe un GLB estandar. uso: pack.py base_simplificada base_oclusor salida.glb nombre [rayos]"""
import sys,json,struct,numpy as np
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
base,occ,out,title=sys.argv[1:5]; RAYS=int(sys.argv[5]) if len(sys.argv)>5 else 96
def load(b):
    j=json.load(open(b+'.json')); d=open(b+'.bin','rb').read()
    for p in j['prims']:
        o=p['off']; n=p['nv']*3
        p['P']=np.frombuffer(d,'<f4',n,o).reshape(-1,3).copy(); p['N']=np.frombuffer(d,'<f4',n,o+n*4).reshape(-1,3).copy(); p['I']=np.frombuffer(d,'<u4',p['ni'],o+n*8).reshape(-1,3).copy()
    return j
J=load(base); O=load(occ) if occ!=base else J
C=J['centers']; cx=(C['FL'][0]+C['RL'][0])/2
for j in ([J] if O is J else [J,O]):
    for p in j['prims']: p['P'][:,0]-=cx
def scene(ps,ground):
    T=[p['P'][p['I']] for p in ps if not J['mats'].get(p['mat'],{}).get('lens')]
    if ground: g=8.; T.append(np.array([[[-g,0,-g],[-g,0,g],[g,0,g]],[[-g,0,-g],[g,0,g],[g,0,-g]]],'f4'))
    s=rs.EmbreeScene(); TriangleMesh(s,np.concatenate(T).astype('f4')); return s
AIR=J.get('air') # la nave no tiene piso ni ruedas: trae toberas, rotores y puntas de ala
allS=scene(O['prims'],not AIR); wh={} if AIR else {w:scene([p for p in O['prims'] if p['node'].endswith('_'+w)],False) for w in C}
rng=np.random.default_rng(3); u=(np.arange(RAYS)+.5)/RAYS; ph=np.arange(RAYS)*2.399963; r=np.sqrt(u)
H=np.stack([r*np.cos(ph),r*np.sin(ph),np.sqrt(1-u)],1)
def ao(p):
    paint='clear coat' in p['mat'] or J['mats'].get(p['mat'],{}).get('role')=='paint'; EPS=.02 if paint else .0015
    P,N=p['P'],p['N']; N=N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-9); isw=p['node'].startswith(('wheel_','caliper_')); s=wh[p['node'][-2:]] if isw else allS; R=.25 if isw else .9
    up=np.where(np.abs(N[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]); t=np.cross(up,N); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; b=np.cross(N,t); acc=np.zeros(len(P))
    for h in H:
        d=(t*h[0]+b*h[1]+N*h[2]).astype('f4'); q=s.run((P+N*EPS).astype('f4'),d,dists=np.full(len(P),R,'f4'),query='DISTANCE')
        acc+=np.where(q<R,(q/R)**.7,1)
    a=acc/len(H)
    if isw: a*=.85
    if paint: a=.30+.70*a
    return np.clip(a,0,1)
gl=dict(asset=dict(version='2.0',generator='Sprint tools/web'),extensionsUsed=['KHR_mesh_quantization','KHR_materials_clearcoat','KHR_materials_emissive_strength'],extensionsRequired=['KHR_mesh_quantization'],scene=0,scenes=[dict(name=title,nodes=[0])],nodes=[dict(name=title,children=[])],meshes=[],materials=[],accessors=[],bufferViews=[],buffers=[{}])
B=bytearray(); mid={}
def view(a,target,stride=None):
    while len(B)%4: B.append(0)
    v=dict(buffer=0,byteOffset=len(B),byteLength=a.nbytes,target=target)
    if stride: v['byteStride']=stride
    B.extend(a.tobytes()); gl['bufferViews'].append(v); return len(gl['bufferViews'])-1
def acc(**k): gl['accessors'].append(k); return len(gl['accessors'])-1
def mat(n):
    if n in mid: return mid[n]
    m=J['mats'][n]; g=dict(name=n.split(' | ')[0],pbrMetallicRoughness=dict(baseColorFactor=[*m['base'],.18 if m.get('lens') else 1],metallicFactor=m['metal'],roughnessFactor=m['rough']),extensions={})
    if m.get('lens'): g['alphaMode']='BLEND'
    if m['coat']>.02: g['extensions']['KHR_materials_clearcoat']=dict(clearcoatFactor=m['coat'],clearcoatRoughnessFactor=.03)
    if m['es']>0: g['emissiveFactor']=m['emis']; g['extensions']['KHR_materials_emissive_strength']=dict(emissiveStrength=m['es'])
    if not g['extensions']: del g['extensions']
    if m.get('role'): g['extras']=dict(role=m['role'])
    mid[n]=len(gl['materials']); gl['materials'].append(g); return mid[n]
groups={}
for p in J['prims']: groups.setdefault(p['node'],[]).append(p)
gl['nodes'][0]['extras']=dict(wheels={} if AIR else {k:[c[0]-cx,c[2],-c[1],c[3]] for k,c in C.items()})
W={}
for n,ms in J['wing'].items():
    ms=[np.array(m) for m in ms]; W[n.replace(' ','_')]=dict(pos=[[m[0,3]-cx,m[2,3],-m[1,3]] for m in ms],tilt=[float(np.arctan2(-m[2,0],m[0,0])) for m in ms])
gl['nodes'][0]['extras']['wing']=W
if AIR:
    mv=lambda p:[round(p[0]-cx,4),round(p[1],4),round(p[2],4)]
    # Tono propio de la nave, el de su lamina. `reach`: hasta donde llega el barrido de la transformacion.
    big=lambda p:np.linalg.norm(np.cross(*(p['P'][p['I'][:,k]]-p['P'][p['I'][:,0]] for k in (1,2))),axis=1).sum()
    m=J['mats'][max((p for p in J['prims'] if J['mats'][p['mat']]['role']=='paint' and not p['mat'].startswith('Scoop')),key=big)['mat']]
    Q=np.concatenate([p['P'] for p in O['prims']])
    gl['nodes'][0]['extras']['air']=dict(jets=[dict(at=mv(j['at']),half=j['half']) for j in AIR['jets']],tips=[mv(t) for t in AIR['tips']],
        paint=dict(color=m['base'],metal=m['metal'],rough=m['rough'],coat=m['coat']),span=round(float(np.ptp(Q[:,2])),2),
        reach=round(float(((Q[:,0]+.265)*.096+np.abs(Q[:,2])*.082+(Q[:,1]+.45)*.045).max()+.19),3))
tris=0
for nd,ps in groups.items():
    piv=np.zeros(3)
    if nd[:3] in('whe','cal'): c=C[nd[-2:]]; piv=np.array([c[0]-cx,c[2],-c[1]])
    elif nd in W: piv=np.array(W[nd]['pos'][0])
    elif AIR and nd in AIR['fans']: piv=np.array(AIR['fans'][nd])-[cx,0,0]
    if occ!=base: # en niveles reducidos el cristal sale unos mm para que la chapa no lo atraviese
        for p in ps:
            if 'Privacy glass' in p['mat']: p['P']=p['P']+p['N']*(.006 if '.md' in base else .014)
    A=np.concatenate([p['P'] for p in ps])-piv; lo,hi=A.min(0),A.max(0); ctr=(lo+hi)/2; sc=float((hi-lo).max()/2)
    pr=[]
    for p in ps:
        n=p['nv']; tris+=p['ni']//3; q=np.zeros((n,4),'<i2'); q[:,:3]=np.round(np.clip((p['P']-piv-ctr)/sc,-1,1)*32767)
        nn=p['N']/(np.linalg.norm(p['N'],axis=1,keepdims=True)+1e-9); qn=np.zeros((n,4),'i1'); qn[:,:3]=np.round(nn*127)
        a=np.round(ao(p)*255).astype('u1'); qc=np.stack([a,a,a,np.full(n,255,'u1')],1)
        ip=acc(bufferView=view(q,34962,8),componentType=5122,normalized=True,count=n,type='VEC3',min=(q[:,:3].min(0)/1).tolist(),max=(q[:,:3].max(0)/1).tolist())
        inn=acc(bufferView=view(qn,34962,4),componentType=5120,normalized=True,count=n,type='VEC3'); ic=acc(bufferView=view(qc,34962,4),componentType=5121,normalized=True,count=n,type='VEC4')
        I=p['I'].ravel().astype('<u2' if n<65535 else '<u4'); ii=acc(bufferView=view(I,34963),componentType=5123 if n<65535 else 5125,count=len(I),type='SCALAR')
        pr.append(dict(attributes=dict(POSITION=ip,NORMAL=inn,COLOR_0=ic),indices=ii,material=mat(p['mat'])))
    gl['meshes'].append(dict(name=nd,primitives=pr))
    gl['nodes'].append(dict(name=nd+'_mesh',mesh=len(gl['meshes'])-1,translation=ctr.tolist(),scale=[sc]*3)); k=len(gl['nodes'])-1
    gl['nodes'].append(dict(name=nd,children=[k],translation=piv.tolist())); gl['nodes'][0]['children'].append(k+1)
while len(B)%4: B.append(0)
gl['buffers'][0]=dict(byteLength=len(B)); js=json.dumps(gl,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
open(out,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(B))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(B),b'BIN\0')+B)
print(out,tris,'tris',(28+len(js)+len(B))//1024,'KB','wing',W and {k:(v['pos'],v['tilt']) for k,v in W.items()})
