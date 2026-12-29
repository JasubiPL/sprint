"""Cover images of the landing page: the same frame with the car and with its plane.

The page wipes one image over the other, so camera, ground and light never change between both.

blender -b <car.blend> --python-exit-code 1 -P tools/blender/landing.py
Environment: AIR (aircraft .blend), OUT (folder), VIEWS (car,plane), FRAMES (wide,tall), WIDTH, SAMPLES, SUN (degrees), SPRINT_HEAVY
Needs in SPRINT_HEAVY/polyhaven: zwartkops_curve_sunset_4k.hdr and the asphalt_track maps, CC0 from polyhaven.com
"""
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender/shared'))
from vehicle_lights import switches

HEAVY = Path(os.getenv('SPRINT_HEAVY', ROOT / '_out')).resolve()
AIR = Path(os.getenv('AIR', HEAVY / 'assets/vehicles/mclaren/750s-2023/concepts/flight/Claren-750S-Aircraft.blend'))
OUT = Path(os.getenv('OUT', HEAVY / 'landing')).resolve()
OUT.mkdir(parents=True, exist_ok=True)
MAPS = HEAVY / 'polyhaven'
scene = bpy.context.scene
CX = 2.2
# Camera position, aim, lens and height over width.
FRAMES = {
    'wide': ((CX - 7.6, -6.4, 2.7), (CX - 1.12, .78, .72), 37, .5625),
    'tall': ((CX - 8.6, -7.2, 3.3), (CX + .1, 0, 1.55), 46, 1.25),
}


def studio_out():
    for obj in list(scene.objects):
        if obj.name.startswith(('Softbox', 'Cyclorama')) or obj.type == 'LIGHT' and obj.name.startswith('Studio'):
            bpy.data.objects.remove(obj, do_unlink=True)


def image(name, data=False):
    img = bpy.data.images.load(str(MAPS / name), check_existing=True)
    if data:
        img.colorspace_settings.name = 'Non-Color'
    return img


def ground():
    bpy.ops.mesh.primitive_plane_add(size=600, location=(CX, 0, 0))
    obj = bpy.context.object
    m = bpy.data.materials.new('Landing asphalt')
    m.use_nodes = True
    t, link = m.node_tree, m.node_tree.links.new
    bs = t.nodes['Principled BSDF']
    pos = t.nodes.new('ShaderNodeNewGeometry')

    def tex(name, scale, data, turn=0):
        mp = t.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (scale,) * 3
        mp.inputs['Rotation'].default_value[2] = turn
        link(pos.outputs['Position'], mp.inputs[0])
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = image(name, data)
        link(mp.outputs[0], n.inputs[0])
        return n.outputs[0]

    def mix(a, b, f, kind='MIX'):
        n = t.nodes.new('ShaderNodeMix')
        n.data_type, n.blend_type = 'RGBA', kind
        n.inputs[0].default_value = f if isinstance(f, float) else 0
        if not isinstance(f, float):
            link(f, n.inputs[0])
        for s, v in ((6, a), (7, b)):
            if isinstance(v, tuple):
                n.inputs[s].default_value = (*v, 1)
            else:
                link(v, n.inputs[s])
        return n.outputs[2]

    def noise(scale, lo, hi):
        n = t.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = scale, 6
        link(pos.outputs['Position'], n.inputs[0])
        r = t.nodes.new('ShaderNodeMapRange')
        r.inputs[1].default_value, r.inputs[2].default_value = lo, hi
        link(n.outputs[0], r.inputs[0])
        return r.outputs[0]

    # Two sizes of the same scan hide the repetition towards the horizon.
    big = noise(.35, .4, .6)
    color = mix(tex('asphalt_track_diff_4k.jpg', .36, False), tex('asphalt_track_diff_4k.jpg', .13, False, 1.1), big)
    color = mix(color, (.55, .54, .56), 1.0, 'MULTIPLY')
    rough = mix(tex('asphalt_track_rough_4k.jpg', .36, True), tex('asphalt_track_rough_4k.jpg', .13, True, 1.1), big)
    # Damp patches: darker and glossier.
    damp = noise(.16, .56, .74)
    link(mix(color, mix(color, (.45, .45, .47), 1.0, 'MULTIPLY'), damp), bs.inputs['Base Color'])
    link(mix(rough, (.3, .3, .3), damp), bs.inputs['Roughness'])
    nm = t.nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = .9
    link(tex('asphalt_track_nor_gl_4k.jpg', .36, True), nm.inputs['Color'])
    link(nm.outputs[0], bs.inputs['Normal'])
    obj.data.materials.append(m)
    markings(m)


def markings(asphalt):
    """Track edge and grid slot: worn paint that lets the asphalt through."""
    def paint(name, color):
        m = asphalt.copy()
        m.name = 'Landing ' + name
        t, link = m.node_tree, m.node_tree.links.new
        bs = t.nodes['Principled BSDF']
        old = bs.inputs['Base Color'].links[0].from_socket
        pos = next(n for n in t.nodes if n.type == 'NEW_GEOMETRY')
        n = t.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value, n.inputs['Roughness'].default_value = 9, 14, .86
        link(pos.outputs['Position'], n.inputs[0])
        r = t.nodes.new('ShaderNodeMapRange')
        r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[4].default_value = .3, .5, .85
        link(n.outputs[0], r.inputs[0])
        x = t.nodes.new('ShaderNodeMix')
        x.data_type = 'RGBA'
        link(r.outputs[0], x.inputs[0])
        link(old, x.inputs[6])
        x.inputs[7].default_value = (*color, 1)
        link(x.outputs[2], bs.inputs['Base Color'])
        return m
    white, red = paint('white', (.62, .61, .58)), paint('red', (.42, .018, .02))

    def slab(x0, x1, y0, y1, h, m):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, h / 2))
        o = bpy.context.object
        o.scale = (x1 - x0, y1 - y0, h)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.data.materials.append(m)
        if h > .02:
            b = o.modifiers.new('Edge', 'BEVEL')
            b.width, b.segments = .02, 3
    slab(-60, 140, 4.3, 4.45, .002, white)
    for i in range(-30, 70):
        slab(i * 2, i * 2 + 1.99, 4.5, 5.5, .05, red if i % 2 else white)
    slab(-.62, -.5, -1.35, 1.35, .002, white)
    for y in (-1.35, 1.23):
        slab(-.5, 1.1, y, y + .12, .002, white)


def world(sun):
    w = bpy.data.worlds.new('Landing sunset')
    w.use_nodes = True
    t = w.node_tree
    env = t.nodes.new('ShaderNodeTexEnvironment')
    env.image = image('zwartkops_curve_sunset_4k.hdr')
    mp, co = t.nodes.new('ShaderNodeMapping'), t.nodes.new('ShaderNodeTexCoord')
    # The sun is at 60 % of the width of the map: 36 degrees to the right of its centre, +X.
    mp.inputs['Rotation'].default_value[2] = math.radians(-36 - sun)
    t.links.new(co.outputs['Generated'], mp.inputs[0])
    t.links.new(mp.outputs[0], env.inputs[0])
    t.links.new(env.outputs[0], t.nodes['Background'].inputs[0])
    t.nodes['Background'].inputs[1].default_value = float(os.getenv('SKY', 1))
    scene.world = w


def plane():
    with bpy.data.libraries.load(str(AIR), link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c.startswith('01 |')]
    col = dst.collections[0]
    scene.collection.children.link(col)
    bpy.context.view_layer.update()
    # Nose to -X like the car, at flying height with a slight bank.
    turn = Matrix.Translation((CX - .15, -.1, .8)) @ Matrix.Rotation(math.radians(float(os.getenv('BANK', 7))), 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Z')
    for obj in col.all_objects:
        if obj.parent is None:
            obj.matrix_world = turn @ obj.matrix_world
    # Hidden and shown as a whole: some parts carry their own visibility.
    return next(c for c in bpy.context.view_layer.layer_collection.children if c.collection == col)


def setup(width, ratio, samples):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'METAL'
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'GPU', samples, True, .015
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, 'OPENIMAGEDENOISE', 'RGB_ALBEDO_NORMAL'
    c.sample_clamp_indirect, c.blur_glossy = 8, .3
    scene.render.film_transparent = False
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * ratio), 100
    r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGB'
    scene.view_settings.view_transform, scene.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    scene.view_settings.exposure = float(os.getenv('EXPOSURE', -.35))


def main():
    studio_out()
    os.environ.setdefault('LIGHTS', 'drl,badge')
    switches()
    own = set(bpy.data.materials)
    car = [o for o in scene.objects if o.type != 'CAMERA']
    paint = next(m for m in bpy.data.materials if m.name.endswith('| clear coat')).node_tree.nodes['Principled BSDF']
    for key, value in (('Coat Weight', 1), ('Coat Roughness', .02), ('Coat IOR', 1.52), ('Roughness', .32)):
        paint.inputs[key].default_value = value
    ground()
    air = plane()
    # Same orange in both shapes.
    skin = next(m for m in bpy.data.materials if m not in own and m.use_nodes and 'orange' in m.name.lower())
    for key in ('Base Color', 'Metallic'):
        paint.inputs[key].default_value = skin.node_tree.nodes['Principled BSDF'].inputs[key].default_value
    cam = scene.camera
    cam.data.type, cam.data.sensor_width, cam.data.clip_end = 'PERSP', 36, 1000
    cam.data.shift_x = cam.data.shift_y = 0
    for sun in os.getenv('SUN', '-110').split(','):
        world(float(sun))
        for frame in os.getenv('FRAMES', 'wide').split(','):
            at, aim, lens, ratio = FRAMES[frame]
            cam.location, cam.data.lens = at, lens
            cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
            cam.data.dof.use_dof, cam.data.dof.aperture_fstop = True, 4
            cam.data.dof.focus_distance = (Vector((CX - 1, -.5, .7)) - Vector(at)).length
            setup(int(os.getenv('WIDTH', 2560)), ratio, int(os.getenv('SAMPLES', 160)))
            for view in os.getenv('VIEWS', 'car,plane').split(','):
                for o in car:
                    o.hide_render = view != 'car'
                air.exclude = view != 'plane'
                tag = f'-{sun}' if ',' in os.getenv('SUN', '') else ''
                scene.render.filepath = str(OUT / f'{view}-{frame}{tag}.png')
                bpy.ops.render.render(write_still=True)


main()
