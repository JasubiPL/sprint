"""Workshop where the game menus show the cars.

Works with any car of the catalogue: opens its .blend, keeps the geometry untouched and swaps the studio for a workshop
built here. The camera never moves between cars, so the menu can change one image for another.

blender -b <car.blend> --python-exit-code 1 -P tools/blender/garage.py
Views:
  menu  wide frame rendered twice, with black and white paint. Light adds up linearly, so the game gets any
        colour by mixing both. Saved with ENCODE, not with a view transform.
  lut   table that takes the encoded light to the AgX look of this scene. One for all the cars.
  side  profile with no background, for lists.
  hero  finished image, for documents.

Environment: OUT (folder), NAME (file prefix), VIEWS, WIDTH, SAMPLES, LIGHTS, SPRINT_HEAVY
"""
import json
import math
import os
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender/shared'))
from vehicle_lights import switches

HEAVY = Path(os.getenv('SPRINT_HEAVY', ROOT / '_out')).resolve()
OUT = Path(os.getenv('OUT', HEAVY / 'garage')).resolve()
OUT.mkdir(parents=True, exist_ok=True)
blend = Path(bpy.data.filepath).resolve()
folder = next(p for p in (ROOT / 'assets/vehicles').glob('*/*') if p.name == blend.parent.name)
LENGTH = json.loads((folder / 'vehicle.json').read_text(encoding='utf-8'))['dimensions_m']['length']
NAME = os.getenv('NAME', blend.stem)
CX = LENGTH / 2
scene = bpy.context.scene
rng = random.Random(7)
room = bpy.data.collections.new('Workshop')
scene.collection.children.link(room)


def mat(name, color, rough=.5, metal=0, coat=0, glow=0, grain=0, scale=6):
    m = bpy.data.materials.new('Workshop ' + name)
    m.use_nodes = True
    tree = m.node_tree
    bs = tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Coat Weight'].default_value = coat
    bs.inputs['Coat Roughness'].default_value = .08
    if glow:
        bs.inputs['Emission Color'].default_value = (*color, 1)
        bs.inputs['Emission Strength'].default_value = glow
    if grain:
        # Uneven wear: the same noise moves roughness and tone.
        coord = tree.nodes.new('ShaderNodeTexCoord')
        tex = tree.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = scale
        tex.inputs['Detail'].default_value = 9
        tex.inputs['Roughness'].default_value = .62
        tree.links.new(coord.outputs['Object'], tex.inputs['Vector'])
        ramp = tree.nodes.new('ShaderNodeMapRange')
        ramp.inputs['From Min'].default_value, ramp.inputs['From Max'].default_value = .3, .7
        ramp.inputs['To Min'].default_value, ramp.inputs['To Max'].default_value = max(.03, rough - grain), min(1, rough + grain)
        tree.links.new(tex.outputs[0], ramp.inputs['Value'])
        tree.links.new(ramp.outputs[0], bs.inputs['Roughness'])
        tone = tree.nodes.new('ShaderNodeMapRange')
        tone.inputs['From Min'].default_value, tone.inputs['From Max'].default_value = .25, .75
        tone.inputs['To Min'].default_value, tone.inputs['To Max'].default_value = .62, 1.25
        tree.links.new(tex.outputs[0], tone.inputs['Value'])
        mix = tree.nodes.new('ShaderNodeVectorMath')
        mix.operation = 'SCALE'
        mix.inputs[0].default_value = color
        tree.links.new(tone.outputs[0], mix.inputs['Scale'])
        tree.links.new(mix.outputs[0], bs.inputs['Base Color'])
    return m


def put(obj, material, bevel=0):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    room.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new('Edge', 'BEVEL')
        mod.width, mod.segments, mod.limit_method = bevel, 2, 'ANGLE'
    return obj


def box(center, size, material, bevel=.008, turn=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=(0, 0, turn))
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return put(obj, material, bevel)


def tube(a, b, radius, material, sides=24, bevel=0):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=(b - a).length, vertices=sides, location=(a + b) / 2)
    obj = bpy.context.object
    obj.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler()
    bpy.ops.object.shade_auto_smooth(angle=.7)
    return put(obj, material, bevel)


def tyre(center, material, rim, axis=(0, 0, 1), radius=.335, width=.27):
    # Lathed section: flat tread with grooves, shoulders and sidewall.
    h, hole = width / 2, radius * .72
    side = [(hole, .80 * h), (hole + .02, .92 * h), (radius * .88, h), (radius * .955, .94 * h), (radius * .985, .80 * h), (radius, .70 * h)]
    tread = []
    for g in (.42, 0, -.42):
        tread += [(radius, g * h + .012), (radius - .009, g * h + .009), (radius - .009, g * h - .009), (radius, g * h - .012)]
    ring = side + tread + [(q, -z) for q, z in reversed(side)]
    n, m = 64, len(ring)
    verts = [(q * math.cos(k * math.tau / n), q * math.sin(k * math.tau / n), z) for k in range(n) for q, z in ring]
    faces = [(k * m + a, (k + 1) % n * m + a, (k + 1) % n * m + a + 1, k * m + a + 1) for k in range(n) for a in range(m - 1)]
    data = bpy.data.meshes.new('Tyre')
    data.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new('Tyre', data)
    room.objects.link(obj)
    obj.location, obj.rotation_euler = center, Vector(axis).to_track_quat('Z', 'Y').to_euler()
    data.materials.append(material)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_auto_smooth(angle=.5)
    if rim:
        c, half = Vector(center), Vector(axis).normalized() * width * .34
        tube(c - half, c + half, hole + .004, rim, 48)
        tube(c - half * 1.25, c + half * 1.25, radius * .16, rim, 24)


def build():
    black = mat('black steel', (.018, .019, .021), .42, .6, grain=.12)
    wall = mat('wall', (.105, .110, .118), .78, grain=.12, scale=2.2)
    panel = mat('panel', (.030, .033, .038), .5, .2, grain=.12, scale=3)
    floor = mat('floor', (.070, .072, .076), .17, coat=.35, grain=.13, scale=.9)
    blue = mat('blue', (.010, .055, .32), .36, .1, .5, grain=.08)
    red = mat('red', (.52, .012, .016), .3, .1, .8, grain=.08)
    yellow = mat('yellow', (.80, .38, .012), .45, coat=.3, grain=.12)
    cream = mat('cream', (.80, .77, .69), .55, grain=.12)
    steel = mat('steel', (.55, .56, .58), .28, 1, grain=.12, scale=14)
    rubber = mat('rubber', (.014, .014, .015), .82, grain=.1)
    wood = mat('wood', (.27, .145, .062), .55, grain=.14, scale=5)
    lamp = mat('tube light', (1, .965, .91), glow=17)
    neon = mat('sign', (1, .045, .03), glow=3.2)
    amber = mat('evening', (1, .43, .13), glow=1.5)

    back, left, right, front, top = 5.4, CX - 9.5, CX + 8.2, -10.5, 4.3
    mid = (left + right) / 2
    box((mid, (back + front) / 2, -.05), (right - left, back - front, .1), floor, 0)
    box((mid, back + .1, top / 2), (right - left, .2, top), wall, 0)
    box((right + .1, (back + front) / 2, top / 2), (.2, back - front, top), wall, 0)
    box((left - .1, (back + front) / 2, top / 2), (.2, back - front, top), wall, 0)
    box((mid, front - .1, top / 2), (right - left, .2, top), panel, 0)
    box((mid, (back + front) / 2, top + .1), (right - left, back - front, .2), panel, 0)

    # Expansion joints and painted bay on the floor.
    for x in (CX - 4.6, CX + 4.4):
        box((x, (back + front) / 2, .0006), (.008, back - front, .0012), black, 0)
    box((mid, 2.9, .0006), (right - left, .008, .0012), black, 0)
    for y in (-1.75, 1.75):
        box((CX, y, .0009), (LENGTH + 1.7, .07, .0014), yellow, 0)
    for x in (-.85, LENGTH + .85):
        for s in (-1, 1):
            box((x, s * 1.42, .0009), (.07, .73, .0014), yellow, 0)

    # Lower cladding, blue band and cable tray along the back wall.
    box((mid, back - .03, .62), (right - left, .06, 1.24), panel)
    box((mid, back - .035, 1.31), (right - left, .07, .12), blue)
    for i in range(int((right - left) / 1.2) + 1):
        box((left + i * 1.2, back - .062, .62), (.012, .012, 1.22), black, 0)
    box((mid, back - .22, 3.86), (right - left, .26, .05), steel, .004)
    for y, r in ((back - .15, .024), (back - .23, .017), (back - .29, .012)):
        tube((left, y, 3.92), (right, y, 3.92), r, black, 12)

    # Steel trusses and linear lights: they draw the long reflections over the bodywork.
    for x in (CX - 5.4, CX - .9, CX + 3.6):
        box((x, (back + front) / 2, 4.05), (.10, back - front, .20), black)
    for y in (-4.4, -2.2, 0, 2.2, 4.1):
        box((CX - .4, y, 3.74), (9.6, .13, .05), black, .01)
        box((CX - .4, y, 3.708), (9.5, .075, .02), lamp, 0)
        for x in (CX - 4.6, CX - .4, CX + 3.8):
            tube((x, y, 3.76), (x, y, 4.2), .006, steel, 8)

    # Roller door on the right wall, open a hand's width to the evening.
    door, w = 2.35, 3.3
    box((right - .03, door, 1.72), (.05, w + .1, 3.3), black)
    for i in range(24):
        tube((right - .09, door - w / 2, .72 + i * .115), (right - .09, door + w / 2, .72 + i * .115), .054, cream, 16)
    box((right - .05, door, .34), (.03, w, .64), amber, 0)
    for s in (-1, 1):
        box((right - .10, door + s * (w / 2 + .06), 1.72), (.16, .12, 3.4), steel)
    box((right - .15, door, 3.48), (.34, w + .3, .36), black, .03)

    # Workbench, red drawers and a board of tools.
    bench = CX + .75
    box((bench, back - .42, .93), (3.1, .74, .06), wood, .006)
    for k in range(3):
        x = bench - 1.03 + k * 1.03
        box((x, back - .42, .47), (.98, .68, .84), red, .012)
        for d, (z, h) in enumerate(((.78, .13), (.62, .13), (.43, .19), (.19, .23))):
            box((x, back - .772, z), (.92, .02, h), red, .006)
            box((x, back - .792, z + h * .30), (.78, .018, .018), steel, .004)
    box((bench, back - .08, 1.79), (3.1, .04, .78), panel)
    for k in range(26):
        x = bench - 1.42 + k * .113
        ln = .16 + .15 * rng.random()
        tone = (steel, steel, steel, black, red, yellow)[rng.randrange(6)]
        z = 2.10 if k % 2 else 1.72
        tube((x, back - .115, z), (x, back - .115, z - ln), .010 + .008 * rng.random(), tone, 10)
        box((x, back - .118, z + .02), (.045, .018, .05), steel, .004)
    box((bench - 1.1, back - .42, 1.08), (.30, .24, .24), blue, .02)
    tube((bench + .55, back - .45, .96), (bench + .55, back - .45, 1.20), .055, yellow, 20, .006)
    tube((bench + .75, back - .38, .96), (bench + .75, back - .38, 1.16), .045, cream, 20, .006)
    tube((bench + .92, back - .50, .96), (bench + .92, back - .50, 1.13), .05, black, 20, .006)

    # Tyre rack and stacks.
    rack = CX + 4.35
    for z in (.42, 1.22, 2.02):
        for y in (back - .52, back - .22):
            tube((rack - 1.25, y, z), (rack + 1.25, y, z), .022, blue, 12)
        for k in range(8):
            tyre((rack - 1.10 + k * .315, back - .37, z + .33), rubber, steel if k % 3 else black, (1, 0, 0), .335, .275)
    for s in (-1, 1):
        for y in (back - .52, back - .22):
            box((rack + s * 1.28, y, 1.45), (.05, .05, 2.9), blue, .006)
    for k in range(4):
        tyre((CX + 6.0, 3.0, .14 + k * .262), rubber, None, (0, 0, 1), .345, .28)
    for k in range(3):
        tyre((CX - 3.0, 4.45, .14 + k * .262), rubber, black, (0, 0, 1), .345, .28)

    # Oil drums, extinguisher and a two-post lift.
    for x, y, m in ((CX - 2.28, 4.72, blue), (CX + 2.75, 4.62, yellow)):
        tube((x, y, 0), (x, y, .88), .285, m, 48, .012)
        for z in (.30, .59):
            bpy.ops.mesh.primitive_torus_add(location=(x, y, z), major_radius=.286, minor_radius=.011, major_segments=48)
            put(bpy.context.object, m)
    tube((CX - 1.45, back - .16, 1.52), (CX - 1.45, back - .16, 1.98), .075, red, 24, .02)
    for s in (-1, 1):
        x = CX + 6.1 + s * .0
        box((x, 1.0 + s * 1.85, 1.75), (.34, .30, 3.5), yellow, .02)
        box((x, 1.0 + s * 1.85, .03), (.75, .55, .06), black, .01)
    box((CX + 6.1, 1.0, 3.45), (.26, 4.0, .16), yellow, .02)

    # Painted name over the bench.
    font = HEAVY / 'fonts/SairaCondensed-Black.ttf'
    bpy.ops.object.text_add(location=(CX + .75, back - .10, 2.32), rotation=(math.pi / 2, 0, 0))
    text = bpy.context.object
    text.data.body = 'SPRINT'
    if font.exists():
        text.data.font = bpy.data.fonts.load(str(font))
    text.data.size, text.data.shear, text.data.extrude, text.data.align_x = 1.0, .22, .025, 'CENTER'
    put(text, neon)


def right_wall():
    return CX + 7.9


def lights():
    def area(name, at, aim, size, power, color):
        data = bpy.data.lights.new(name, 'AREA')
        data.shape, data.size, data.size_y, data.energy, data.color = 'RECTANGLE', size[0], size[1], power, color
        obj = bpy.data.objects.new(name, data)
        obj.location = at
        obj.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
        obj.visible_camera = False
        obj.visible_glossy = False
        room.objects.link(obj)
    area('Key', (CX - 5.5, -6.0, 3.5), (CX - .8, 0, .5), (3.6, 1.1), 520, (1, .95, .88))
    area('Evening', (right_wall(), 2.35, .5), (CX + 1, 0, .3), (3.0, .6), 190, (1, .50, .20))
    area('Rim', (CX + 5.4, 3.6, 3.3), (CX, 0, .6), (3.0, .8), 260, (.72, .84, 1))


def encode(x):
    """Linear light to 0..1 with room for highlights. web/js/garage.js undoes it."""
    x = np.maximum(x, 0)
    return (x / (x + .8)) ** (1 / 2.4)


def decode(e):
    q = np.minimum(e, .995) ** 2.4
    return .8 * q / (1 - q)


def save_webp(pixels, path, quality=84):
    """Write values as they are, with no colour management."""
    height, width = pixels.shape[:2]
    image = bpy.data.images.new(path.stem, width, height, alpha=False)
    image.colorspace_settings.name = 'Non-Color'
    full = np.ones((height, width, 4), np.float32)
    full[..., :3] = pixels
    image.pixels.foreach_set(full.ravel())
    image.file_format = 'WEBP'
    image.save(filepath=str(path), quality=quality)


def lut(path, n=32):
    """n slices of n x n: red across, green down, blue by slice."""
    axis = decode(np.linspace(0, 1, n)).astype(np.float32)
    full = np.ones((n, n * n, 4), np.float32)
    for b in range(n):
        full[:, b * n:(b + 1) * n, 0] = axis[None, :]
        full[:, b * n:(b + 1) * n, 1] = axis[::-1, None]
        full[:, b * n:(b + 1) * n, 2] = axis[b]
    image = bpy.data.images.new('lut', n * n, n, alpha=False, float_buffer=True)
    image.colorspace_settings.name = 'Linear Rec.709'
    image.pixels.foreach_set(full.ravel())
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    image.save_render(filepath=str(path), scene=scene)


def paint():
    return next(m for m in bpy.data.materials if m.name.endswith('| clear coat')).node_tree.nodes['Principled BSDF']


def car_paint():
    bs = paint()
    for key, value in (('Coat Weight', 1), ('Coat Roughness', .02), ('Coat IOR', 1.52), ('Roughness', .34)):
        bs.inputs[key].default_value = value


def setup(width, ratio, samples):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == 'METAL'
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'GPU', samples, True, .02
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, 'OPENIMAGEDENOISE', 'RGB_ALBEDO_NORMAL'
    c.max_bounces, c.glossy_bounces, c.diffuse_bounces, c.sample_clamp_indirect, c.blur_glossy = 8, 5, 4, 8, .4
    scene.render.resolution_x, scene.render.resolution_y = width, round(width * ratio)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = float(os.getenv('EXPOSURE', .35))


def main():
    for obj in list(scene.objects):
        if obj.name.startswith(('Softbox', 'Cyclorama')) or obj.type == 'LIGHT' and obj.name.startswith('Studio'):
            bpy.data.objects.remove(obj, do_unlink=True)
    os.environ.setdefault('LIGHTS', 'drl,tail,badge')
    switches()
    car_paint()
    build()
    lights()
    world = bpy.data.worlds.new('Workshop night')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.02, .025, .035, 1)
    scene.world = world
    camera = scene.camera
    camera.data.type, camera.data.sensor_width = 'PERSP', 36
    camera.data.clip_end = 200
    samples = int(os.getenv('SAMPLES', 96))
    for view in os.getenv('VIEWS', 'hero').split(','):
        if view == 'lut':
            setup(64, 1, 1)
            lut(OUT / 'lut.png')
            continue
        if view in ('hero', 'menu'):
            # The car sits a little left and high: figures go right, the list goes below.
            camera.location = (CX - 5.55, -6.15, 1.28)
            aim = Vector((CX + .32, 0, .74))
            camera.data.lens = 36 if view == 'hero' else float(os.getenv('LENS', 33))
            camera.data.dof.use_dof = True
            camera.data.dof.aperture_fstop, camera.data.dof.focus_distance = 3.2, 7.4
            setup(int(os.getenv('WIDTH', 1920)), 9 / 19.5 if view == 'hero' else .625, samples)
        else:
            # Profile with no background for lists and grids.
            for obj in room.objects:
                obj.visible_camera = False
            camera.location = (CX, -14, 1.0)
            aim = Vector((CX, 0, .66))
            camera.data.lens, camera.data.dof.use_dof = 88, False
            setup(640, .34, samples)
            scene.render.film_transparent = True
        camera.data.shift_x = camera.data.shift_y = 0
        camera.rotation_euler = (aim - camera.location).to_track_quat('-Z', 'Y').to_euler()
        if view == 'menu':
            scene.render.image_settings.file_format = 'OPEN_EXR'
            scene.render.image_settings.color_mode = 'RGB'
            socket = paint().inputs['Base Color']
            stock = tuple(socket.default_value)
            for name, value in (('k', 0), ('w', 1)):
                socket.default_value = (value, value, value, 1)
                scene.render.filepath = str(OUT / f'{NAME}-{name}.exr')
                bpy.ops.render.render(write_still=True)
                image = bpy.data.images.load(scene.render.filepath)
                width, height = image.size
                pixels = np.empty(width * height * 4, np.float32)
                image.pixels.foreach_get(pixels)
                save_webp(encode(pixels.reshape(height, width, 4)[..., :3]), OUT / f'{NAME}-{name}.webp')
                Path(scene.render.filepath).unlink()
            socket.default_value = stock
            continue
        scene.render.filepath = str(OUT / f'{NAME}-{view}.png')
        bpy.ops.render.render(write_still=True)


main()
