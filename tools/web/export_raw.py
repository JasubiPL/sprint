"""Extrae un auto de Sprint a mallas crudas por (nodo, material). uso: blender -b --python export_raw.py -- ENTRADA.blend SALIDA_BASE [AUTO.json]

Con AUTO.json (la malla cruda del auto) exporta su forma aerea en los ejes del auto y centrada en el.
"""
import bpy,sys,json,re,numpy as np
src,out,*road=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=src,use_scripts=True)
sc=bpy.context.scene
WHEEL={'Front left':'FL','Front right':'FR','Rear left':'RL','Rear right':'RR','Front -Y':'FL','Front +Y':'FR','Rear -Y':'RL','Rear +Y':'RR'}
SKIP={'Cyclorama'}
wing={}
if 'wing' in sc:
    for w in (0,1,2):
        sc['wing']=float(w); sc.update_tag(); sc.frame_set(sc.frame_current); bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        for n in ('Wing lift','Wing pivot','Wing sleeve lift'):
            o=bpy.data.objects.get(n)
            if o: wing.setdefault(n,[]).append([list(r) for r in o.evaluated_get(dg).matrix_world])
    sc['wing']=0.0; sc.update_tag(); sc.frame_set(sc.frame_current); bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
groups={}; mats={}; centers={}
# Forma aerea: la nave se centra en el auto, para que camara, alabeo y choques giren sobre su centro.
AIR=np.eye(4); air={}; spin={}
# Materiales que llevan el color del jugador; el resto conserva el suyo.
PAINT=re.compile(r'aircraft lacquer|^Satin silver|^MUST \||^Arger \||^Demon silver|^Silver titanium|^Seal black|^Black mirror|^Scoop')
def role(name,d):
    if PAINT.search(name): return 'paint'
    if re.search(r'^Canopy \| (opaque|flat)',name): return 'glass'
    if d['es']>0: return 'tail' if re.search(r'^Red|^Tail light',name) else 'lamp'
    return 'trim'
if road:
    C=json.load(open(road[0]))['centers']
    root=next(o for o in bpy.data.objects if 'jets' in o)
    AIR=np.array([[-1,0,0,(C['FL'][0]+C['RL'][0])/2-.13],[0,-1,0,0],[0,0,1,-.45],[0,0,0,1.]])
    at=lambda p:(lambda q:[float(q[0]),float(q[2]),float(-q[1])])(AIR@[*p,1]) # ya en ejes glTF
    air=dict(jets=[dict(at=at(j['at']),half=j['half']) for j in json.loads(root['jets'])],tips=[at(t) for t in json.loads(root['tips'])])
    spin={'fan_'+f['name'].split()[-1]:dict(name=f['name']+' ',at=at(f['at'])) for f in json.loads(root.get('fans','[]'))}
    air['fans']={k:v['at'] for k,v in spin.items()}
def node_of(o,col):
    for k,f in spin.items():
        if o.name.startswith(f['name']): return k
    if o.parent and o.parent.name in wing: return o.parent.name.replace(' ','_')
    if col in WHEEL:
        return ('caliper_' if o.name.split('.')[0] in('Caliper','Brake caliper') else 'wheel_')+WHEEL[col]
    return 'body'
for col in sc.collection.children:
    if road and not col.name.startswith('01 |'): continue
    for o in col.objects:
        if o.type not in('MESH','CURVE','FONT') or o.hide_render or o.name in SKIP: continue
        e=o.evaluated_get(dg); m=e.to_mesh(); m.calc_loop_triangles()
        nt=len(m.loop_triangles)
        if not nt: continue
        co=np.empty(len(m.vertices)*3,np.float32); m.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        cn=np.empty(len(m.loops)*3,np.float32); m.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)
        tv=np.empty(nt*3,np.int32); m.loop_triangles.foreach_get('vertices',tv)
        tl=np.empty(nt*3,np.int32); m.loop_triangles.foreach_get('loops',tl)
        mi=np.empty(nt,np.int32); m.loop_triangles.foreach_get('material_index',mi)
        M=np.array(e.matrix_world); M=AIR@M if road else M; N=np.linalg.inv(M[:3,:3]).T
        P=co[tv]@M[:3,:3].T+M[:3,3]; Q=cn[tl]@N.T; Q/=np.linalg.norm(Q,axis=1,keepdims=True)+1e-12
        P=P.reshape(-1,3,3); Q=Q.reshape(-1,3,3)
        if np.linalg.det(M[:3,:3])<0: P=P[:,::-1]; Q=Q[:,::-1]
        nd=node_of(o,col.name); base=o.name.split('.')[0]
        if base in('Tyre','Track rubber'):
            q=P.reshape(-1,3); lo,hi=q.min(0),q.max(0); centers[WHEEL[col.name]]=[*((lo+hi)/2).tolist(),float((hi[2]-lo[2])/2)]
        for k in np.unique(mi):
            mt=m.materials[k] if k<len(m.materials) else None; name=mt.name if mt else 'Recess'
            if mt and name not in mats:
                d=dict(base=[.8,.85,.9],metal=0,rough=.05,coat=0,emis=[0,0,0],es=0,lens=True)
                for n in mt.node_tree.nodes:
                    if n.type=='BSDF_PRINCIPLED':
                        g=lambda s:n.inputs[s].default_value
                        d=dict(base=list(g('Base Color'))[:3],metal=g('Metallic'),rough=g('Roughness'),coat=g('Coat Weight'),emis=list(g('Emission Color'))[:3],es=g('Emission Strength'))
                if road: d['role']=role(name,d)
                mats[name]=d
            s=mi==k; groups.setdefault((nd,name),[]).append((P[s],Q[s],base))
        e.to_mesh_clear()
buf=open(out+'.bin','wb'); idx=[]; off=0
for (nd,name),l in groups.items():
    P=np.concatenate([a for a,_,_ in l]).astype('<f4'); Q=np.concatenate([b for _,b,_ in l]).astype('<f4')
    # Blender (x,y,z) -> glTF (x,z,-y)
    f=lambda a:np.stack([a[...,0],a[...,2],-a[...,1]],-1).reshape(-1,3)
    P,Q=f(P),f(Q); buf.write(P.tobytes()); buf.write(Q.tobytes())
    idx.append(dict(node=nd,mat=name,n=len(P),off=off,parts=[(b,len(a)) for a,_,b in l])); off+=len(P)*24
buf.close() # con bpy de pip el proceso puede terminar sin vaciar el archivo
if road: centers=json.load(open(road[0]))['centers']
json.dump(dict(air=air,prims=idx,mats=mats,centers=centers,wing=wing),open(out+'.json','w'))
print('RAW',out,off//72,centers,list(wing))
