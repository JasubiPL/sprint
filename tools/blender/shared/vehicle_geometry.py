"""Mesh and material utilities for Blender 4.3."""
import math
import bpy
import numpy as np
from mathutils import Vector

def material(name, rgb, rough=.3, metal=0, coat=0, emission=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*rgb, 1)
    bs = m.node_tree.nodes.get('Principled BSDF').inputs
    bs['Base Color'].default_value = (*rgb, 1)
    bs['Roughness'].default_value = rough
    bs['Metallic'].default_value = metal
    bs['Coat Weight'].default_value = coat
    bs['Coat Roughness'].default_value = .105
    if emission:
        bs['Emission Color'].default_value = (*rgb, 1)
        bs['Emission Strength'].default_value = emission
    return m

def mesh(name, verts, faces, mat, smooth=True, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set('use_smooth', np.ones(len(data.polygons), dtype=bool))
    if bevel:
        mod = obj.modifiers.new('Edge radius', 'BEVEL')
        mod.width, mod.segments, mod.harden_normals = bevel, 3, True
    return obj

def surface(name, rows, mat, wrap=False, reverse=False):
    rows = np.array(rows)
    n, m, _ = rows.shape
    a = np.arange((n-1)*m).reshape(n-1, m)
    b = np.roll(a, -1, axis=1)
    faces = np.stack([a, b, b+m, a+m], axis=-1)
    if not wrap:
        faces = faces[:, :-1]
    faces = faces.reshape(-1,4)
    return mesh(name, rows.reshape(-1,3).tolist(), (faces[:,::-1] if reverse else faces).tolist(), mat)

def line(name, points, radius, mat, closed=False):
    c = bpy.data.curves.new(name,'CURVE')
    c.dimensions = '3D'
    c.bevel_depth = radius
    c.bevel_resolution = 2
    c.use_fill_caps = True
    s = c.splines.new('POLY')
    s.points.add(len(points)-1)
    for a,p in zip(s.points,points):
        a.co = (*p,1)
    s.use_cyclic_u = closed
    obj = bpy.data.objects.new(name,c)
    bpy.context.collection.objects.link(obj)
    c.materials.append(mat)
    return obj

def block(name, loc, size, mat, radius=.003):
    x,y,z = np.array(size)/2
    v = [(i*x,j*y,k*z) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f = [(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
    obj = mesh(name,v,f,mat,False,radius)
    obj.location = loc
    return obj

def oval(name, loc, radii, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = radii
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o

def rounded(poly, fraction=.12, steps=6):
    p = np.array(poly,dtype=float)
    result = []
    for i,b in enumerate(p):
        a = b + fraction*(p[i-1]-b)
        c = b + fraction*(p[(i+1)%len(p)]-b)
        result.extend((1-t)**2*a+2*t*(1-t)*b+t*t*c for t in np.linspace(0,1,steps))
    return np.array(result)

def panel(name, pts, project, mat, edge=None, radius=.003, rounding=.12, density=5):
    p = rounded(pts,rounding)
    p = np.array([a+t*(b-a) for a,b in zip(p,np.roll(p,-1,axis=0))
                  for t in np.linspace(0,1,max(1,math.ceil(np.linalg.norm(a-b)*30)),endpoint=False)])
    center = p.mean(axis=0)
    grid = [[project(*q) for q in center+(p-center)*u] for u in np.linspace(.0001,1,density+1)]
    surface(name, grid, mat, True)
    if edge:
        line(name+' | surround',grid[-1],radius,edge,True)
    return grid[-1]
