"""Render Sierra Alta con Cycles. Uso: python sierra_render.py pista.glb polyhaven salida [ancho] [muestras] [1,2,...]."""
import sys, math, json, struct, random, time, os
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Quaternion
from math import sin, cos, pi

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
source,assets,out=map(lambda s:Path(s).resolve(),args[:3])
out.mkdir(parents=True,exist_ok=True)
width=int(args[3]) if len(args)>3 else 1920
samples=int(args[4]) if len(args)>4 else 256
views=json.loads(Path(__file__).with_name('sierra_views.json').read_text())
selected=list(map(int,args[5].split(','))) if len(args)>5 else range(1,11)
names=['Meta','Publico','Subida','Horquilla','Bosque','Mirador','Paso','Descenso','Valle','Recta']
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type=os.getenv('CYCLES_BACKEND','OPTIX')
prefs.get_devices()
for d in prefs.devices:
    d.use=d.type==prefs.compute_device_type
    if d.use: print('GPU',d.name,d.type,flush=True)
sc.render.engine='CYCLES'
cy=sc.cycles
cy.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
cy.samples=samples
cy.use_adaptive_sampling=True
cy.adaptive_threshold=.012
cy.use_denoising=True
cy.denoiser='OPENIMAGEDENOISE'
cy.denoising_input_passes='RGB_ALBEDO_NORMAL'
cy.denoising_prefilter='ACCURATE'
cy.max_bounces=12
cy.glossy_bounces=8
cy.transparent_max_bounces=16
cy.sample_clamp_indirect=10
cy.blur_glossy=.3
sc.render.use_persistent_data=True
sc.render.resolution_x=width
sc.render.resolution_y=round(width*9/16)
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_depth='16'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=float(os.getenv('EXPOSURE','.35'))
# Separar las instancias para conservar una sola malla por especie.
data=source.read_bytes()
size=struct.unpack_from('<I',data,12)[0]
doc=json.loads(data[20:20+size])
def array(index):
    a=doc['accessors'][index]
    b=doc['bufferViews'][a['bufferView']]
    n=int(a['type'][-1])
    return np.frombuffer(data,'<f4',a['count']*n,28+size+b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
instances={}
for node in doc['nodes']:
    ext=node.get('extensions',{}).pop('EXT_mesh_gpu_instancing',None)
    if ext: instances[node['name']]={k:array(v) for k,v in ext['attributes'].items()}
for key in ['extensionsRequired','extensionsUsed']:
    if 'EXT_mesh_gpu_instancing' in doc[key]: doc[key].remove('EXT_mesh_gpu_instancing')
header=json.dumps(doc).encode()
header+=b' '*(-len(header)%4)
tmp=assets/'sierra-base.glb'
tmp.write_bytes(data[:8]+struct.pack('<II',len(data)+len(header)-size,len(header))+b'JSON'+header+data[20+size:])
bpy.ops.import_scene.gltf(filepath=str(tmp))
print('Imported',len(sc.objects),flush=True)
def surface(name,color,rough=.78):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough
    return m
def scan(name,kind,scale,relief,brightness):
    m=surface(name,(.1,.1,.1))
    t=m.node_tree
    bs=t.nodes.get('Principled BSDF')
    coord=t.nodes.new('ShaderNodeTexCoord')
    vec=t.nodes.new('ShaderNodeVectorMath')
    vec.operation='SCALE'
    vec.inputs['Scale'].default_value=scale
    t.links.new(coord.outputs['Object'],vec.inputs[0])
    def tex(prop):
        im=t.nodes.new('ShaderNodeTexImage')
        im.image=bpy.data.images.load(str(assets/(kind+'_'+prop+('_4k.jpg' if kind=='asphalt_track' else '_2k.jpg'))),check_existing=True)
        if prop!='diff':im.image.colorspace_settings.name='Non-Color'
        im.projection='BOX'
        im.projection_blend=.3
        t.links.new(vec.outputs[0],im.inputs[0])
        return im.outputs[0]
    mix=t.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1
    mix.inputs[2].default_value=(*brightness,1)
    t.links.new(tex('diff'),mix.inputs[1])
    t.links.new(mix.outputs[0],bs.inputs['Base Color'])
    t.links.new(tex('rough'),bs.inputs['Roughness'])
    bump=t.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=relief
    t.links.new(tex('disp'),bump.inputs['Height'])
    t.links.new(bump.outputs[0],bs.inputs['Normal'])
    return m
road=scan('Asphalt','asphalt_track',.5,.02,(.78,.78,.78))
stone=scan('Granite','rock_face_03',.23,.14,(.84,.84,.84))
soil=scan('Soil','forest_ground_04',.27,.07,(.74,.79,.64))
peaks=scan('Massif','rock_face_03',.015,1.2,(.84,.9,1))
for ob in list(sc.objects):
    if ob.type!='MESH':continue
    if ob.name.startswith(('Center','Edge','Timing line','Grid ')):
        ob.visible_shadow=False
    if ob.name.startswith('Rail'):
        bevel=ob.modifiers.new('Rolled edge','BEVEL')
        bevel.width=.009;bevel.segments=3
    for prefix,mat in [('Road',road),('Valley',soil),('Summits',peaks),('Talus',stone),('Shoulder',soil)]:
        if ob.name.startswith(prefix):
            ob.data.materials.clear()
            ob.data.materials.append(mat)
            break

# La huella sigue las UV de la calzada, con cuatro metros por unidad.
def modulate(mat, vector, scale, low, high):
    t=mat.node_tree
    link=t.links.new
    noise=t.nodes.new('ShaderNodeTexNoise')
    link(vector,noise.inputs['Vector'])
    noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=6
    ramp=t.nodes.new('ShaderNodeValToRGB')
    a,b=ramp.color_ramp.elements
    a.position=.29;b.position=.71
    a.color=(*low,1);b.color=(*high,1)
    link(noise.outputs[0],ramp.inputs[0])
    multiply(mat,ramp.outputs[0])
def multiply(mat,value):
    t=mat.node_tree
    bs=t.nodes.get('Principled BSDF')
    m=t.nodes.new('ShaderNodeMixRGB')
    m.blend_type='MULTIPLY';m.inputs[0].default_value=1
    t.links.new(bs.inputs[0].links[0].from_socket,m.inputs[1])
    t.links.new(value,m.inputs[2])
    t.links.new(m.outputs[0],bs.inputs[0])
for m in [road,soil,peaks]:
    t=m.node_tree
    xyz=t.nodes.new('ShaderNodeTexCoord').outputs['Object']
    if m==road:
        modulate(m,xyz,.38,(.62,.64,.66),(1.42,1.43,1.4))
        modulate(m,xyz,45,(.32,.32,.32),(1.95,1.92,1.87))
        split=t.nodes.new('ShaderNodeSeparateXYZ')
        t.links.new(t.nodes.new('ShaderNodeTexCoord').outputs['UV'],split.inputs[0])
        def mathnode(op,a,b):
            node=t.nodes.new('ShaderNodeMath');node.operation=op
            t.links.new(a,node.inputs[0]);node.inputs[1].default_value=b
            return node.outputs[0]
        lateral=mathnode('ABSOLUTE',split.outputs[0],0)
        lateral=mathnode('MULTIPLY',lateral,.8)
        ramp=t.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.interpolation='EASE'
        for dist,v in [(.16,1),(.29,.68),(.45,1),(.61,.67),(.78,1),(.97,1.32)]:
            ramp.color_ramp.elements.new(dist).color=(v,v,v,1)
        ramp.color_ramp.elements[0].color=(1,1,1,1)
        t.links.new(lateral,ramp.inputs[0]);multiply(m,ramp.outputs[0])
    else:
        modulate(m,xyz,.089 if m==soil else .017,(.18,.3,.16),(.87,.92,.94))
        modulate(m,xyz,.46,(.44,.53,.37),(1.35,1.13,1.05))
# Hierbas y matas perennes a los lados del asfalto.
def verges():
    roadpoints=array(doc['meshes'][0]['primitives'][0]['attributes']['POSITION']).reshape(-1,11,3)
    rng=random.Random(390)
    vertices=[];faces=[];shades=[]
    for row in roadpoints:
        x,_,neg_y=map(float,row[5])
        if min((x-v[0][0])**2+(neg_y+v[0][1])**2 for v in views)>110**2:continue
        for side in [-1,1]:
            for _ in range(9):
                d=side*rng.uniform(5.77,7.78)
                dx=float(row[6][0])-x;dy=neg_y-float(row[6][2])
                off=rng.uniform(-.5,.5)
                X=x+dx*d-dy*off;Y=-neg_y+dy*d+dx*off
                H=.125*(math.hypot(32,Y)-32)-.065
                size=rng.uniform(.045,.33)*(.72+.28*sin(X*.8+Y*.5))
                if abs(d)<6.4:size*=.45
                shade=rng.randrange(4)
                for k in range(19):
                    a=rng.random()*pi*2
                    length=size*rng.uniform(.45,1.2)
                    u=X+rng.uniform(-.1,.1);v=Y+rng.uniform(-.1,.1)
                    b=len(vertices)
                    vertices.extend([(u-.009*cos(a),v-.009*sin(a),H),(u+.009*cos(a),v+.009*sin(a),H),
                                     (u+length*.56*sin(a),v-length*.56*cos(a),H+length)])
                    faces.append((b,b+1,b+2));shades.append(shade)
    g=bpy.data.meshes.new('Verge')
    g.from_pydata(vertices,[],faces)
    for col in [(.083,.106,.028),(.22,.178,.056),(.14,.17,.045),(.32,.26,.093)]:
        g.materials.append(surface('Grass',col))
    g.polygons.foreach_set('material_index',np.array(shades,dtype=np.int32))
    g.update()
    sc.collection.objects.link(bpy.data.objects.new('Grasses',g))
verges()

rng=random.Random(332)
bark=surface('Bark',(.093,.049,.023))
needles=[surface('Fir',v) for v in [(.016,.044,.019),(.033,.081,.036),(.063,.108,.044),(.077,.139,.057)]]
def conifer(index):
    vs=[];fs=[];ids=[]
    def face(points,j):
        k=len(vs);vs.extend(points);fs.append(tuple(range(k,len(vs))));ids.append(j)
    for k in range(9):
        face([(r*cos(i*pi*2/9),r*sin(i*pi*2/9),z) for i,r,z in [(k,.014,0),(k+1,.014,0),(k+1,.002,.98),(k,.002,.98)]],0)
    height=.14+.035*index
    for j in range(157):
        z=height+(1-height)*j/157
        theta=j*2.39996+rng.uniform(-.25,.25)
        a=Vector((cos(theta),sin(theta),0))
        b=Vector((-sin(theta),cos(theta),0))
        length=(1-z)**.72*rng.uniform(.117,.235)
        root=Vector((0,0,z))
        end=root+length*a+Vector((0,0,length*(z-.57)))
        face([root-b*.003,root+b*.003,end],0)
        for k in range(16):
            f=(k+rng.random())/16
            origin=root.lerp(end,f)
            origin.z-=.024*sin(pi*f)
            size=(.014+.31*length)*(1-.59*f)
            tip=origin+size*(a*rng.uniform(.36,1)+b*(-1)**k*rng.uniform(.4,1.2))
            tip.z+=size*rng.uniform(-.65,.42)
            col=rng.choice([1,1,2,2,3,4])
            for m in range(5):
                q=origin.lerp(tip,m/6)
                axis=(a*(-1)**m+b*.47)*size*.22
                v=tip+axis*rng.uniform(-1.6,1.6)
                v.z+=size*rng.uniform(-.42,.56)
                face([q-axis,q+axis,v],col)
    mesh=bpy.data.meshes.new('Fir')
    mesh.from_pydata(vs,[],fs)
    for m in [bark]+needles:mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',np.array(ids,dtype=np.int32))
    mesh.update()
    return mesh
firs=[conifer(i) for i in range(3)]
for name,attrs in instances.items():
    ob=bpy.data.objects[name]
    ob.hide_render=True
    if name.startswith('treesCross'):continue
    geo=firs[int(name[-1])] if name.startswith('trees') else ob.data
    for tr,rot,scale in zip(attrs['TRANSLATION'],attrs['ROTATION'],attrs['SCALE']):
        x,z,ny=tr
        q=bpy.data.objects.new(name,geo)
        q.location=(x,-ny,z)
        q.scale=(scale[0],scale[2],scale[1])
        q.rotation_mode='QUATERNION'
        q.rotation_quaternion=Quaternion((rot[3],rot[0],-rot[2],rot[1]))
        sc.collection.objects.link(q)
print('Instances',len(sc.objects),flush=True)
# Perspectiva aérea para los rayos de cámara, sin alterar la luz indirecta.
for obj in sc.objects:
    if obj.name=='Summits':obj.scale.z=.64
for mat in list(bpy.data.materials):
    if not mat.node_tree:continue
    t=mat.node_tree
    output=next((n for n in t.nodes if n.type=='OUTPUT_MATERIAL'),None)
    if not output or not output.inputs[0].is_linked:continue
    link=t.links.new
    base=output.inputs[0].links[0].from_socket
    path=t.nodes.new('ShaderNodeLightPath')
    distance=t.nodes.new('ShaderNodeMath')
    distance.operation='MULTIPLY'
    distance.inputs[1].default_value=-.0011
    link(path.outputs['Ray Length'],distance.inputs[0])
    trans=t.nodes.new('ShaderNodeMath')
    trans.operation='EXPONENT'
    link(distance.outputs[0],trans.inputs[0])
    haze=t.nodes.new('ShaderNodeMath')
    haze.operation='SUBTRACT'
    link(path.outputs['Is Camera Ray'],haze.inputs[0])
    link(trans.outputs[0],haze.inputs[1])
    haze.use_clamp=True
    mist=t.nodes.new('ShaderNodeEmission')
    mist.inputs[0].default_value=(.37,.49,.65,1)
    mix=t.nodes.new('ShaderNodeMixShader')
    link(haze.outputs[0],mix.inputs[0])
    link(base,mix.inputs[1])
    link(mist.outputs[0],mix.inputs[2])
    link(mix.outputs[0],output.inputs[0])
world=bpy.data.worlds.new('Driving School 8K')
world.use_nodes=True;sc.world=world
nt=world.node_tree
env=nt.nodes.new('ShaderNodeTexEnvironment')
env.image=bpy.data.images.load(str(assets/'driving_school_8k.hdr'))
mapping=nt.nodes.new('ShaderNodeMapping')
coord=nt.nodes.new('ShaderNodeTexCoord')
nt.links.new(coord.outputs['Generated'],mapping.inputs[0])
nt.links.new(mapping.outputs[0],env.inputs[0])
nt.links.new(env.outputs[0],nt.nodes['Background'].inputs[0])
mapping.inputs['Rotation'].default_value[2]=math.radians(float(os.getenv('SUN',-10)))
world.cycles.sampling_method='MANUAL'
world.cycles.sample_map_resolution=4096
cam=bpy.data.objects.new('Track view',bpy.data.cameras.new('Camera'))
sc.collection.objects.link(cam);sc.camera=cam
cam.data.clip_end=3600
cam.data.sensor_width=36
cam.data.dof.use_dof=True
cam.data.dof.aperture_fstop=8
for index in selected:
    loc,target,lens=views[index-1]
    cam.location=loc
    direction=Vector(target)-Vector(loc)
    cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    cam.data.dof.focus_distance=direction.length
    cam.data.lens=lens
    sc.render.filepath=str(out/f'{index:02}-{names[index-1]}.png')
    if os.getenv('CROP'):
        sc.render.use_border=sc.render.use_crop_to_border=True
        sc.render.border_min_x,sc.render.border_max_x,sc.render.border_min_y,sc.render.border_max_y=map(float,os.environ['CROP'].split(','))
    print('Render',sc.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
