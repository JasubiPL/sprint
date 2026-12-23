"""Car name in raised letters on the licence plate, projected on any body surface."""
import os

import numpy as np

from vehicle_geometry import bpy, mesh


def nameplate(text, project, center, size, mat, lift=.004, relief=.0022, mirror=1):
    """project(y, z, d) returns a body point pushed d metres outwards.

    size is the free area (width, height). mirror is 1 on the tail and -1 on the nose.
    """
    curve = bpy.data.curves.new('Plate text', 'FONT')
    curve.body = text.upper()
    # Inter ships with Blender under the SIL Open Font License.
    fonts = bpy.utils.system_resource('DATAFILES', path='fonts')
    curve.font = bpy.data.fonts.load(os.path.join(fonts, 'Inter.woff2'))
    curve.offset, curve.extrude, curve.shear, curve.space_character = .018, .05, .12, 1.13
    obj = bpy.data.objects.new('Plate text', curve)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    data = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    verts = np.array([v.co for v in data.vertices])
    faces = [tuple(p.vertices) for p in data.polygons]
    bpy.data.objects.remove(obj)
    low, high = verts.min(0), verts.max(0)
    scale = min(size[0]/(high[0]-low[0]), size[1]/(high[1]-low[1]))
    middle = (low+high)/2
    points = [project(center[0]+mirror*(u-middle[0])*scale, center[1]+(v-middle[1])*scale,
                      lift+relief*(w-low[2])/(high[2]-low[2])) for u, v, w in verts]
    return mesh('Plate name', points, faces, mat, False)
