"""Four exterior sides on real asphalt under a photographed sky.

Works with any car of the catalogue. Opens the .blend written by its model.py, keeps the geometry untouched and swaps the
studio for a CC0 HDRI, scanned asphalt and photographic materials.

blender -b <car.blend> --python-exit-code 1 -P tools/blender/render_sides.py
SCENE=dusk darkens the sky. LIGHTS switches lamps, e.g. drl,low,tail,brake or off.
WING moves the active wing of the cars that have one: rest, raised or brake.
Environment: SCENE, LIGHTS, WING, VIEWS, WIDTH, SAMPLES, NOISE, SUN (degrees), EXPOSURE, SPRINT_HEAVY
"""
import json
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender/shared'))
from vehicle_lights import switches
from active_wing import pose
HEAVY = Path(os.getenv('SPRINT_HEAVY', ROOT / '_out')).resolve()
ASSETS = HEAVY / 'polyhaven'
CAR = Path(bpy.data.filepath).resolve().parent.relative_to(HEAVY)
LENGTH = json.loads((ROOT / CAR / 'vehicle.json').read_text(encoding='utf-8'))['dimensions_m']['length']
OUT = HEAVY / CAR / 'sides'
OUT.mkdir(parents=True, exist_ok=True)

# name: camera position, look axis, lens, f-stop, focus distance
CENTER = LENGTH / 2
VIEWS = {
    'left':  ((CENTER, -14.0, .98), (0, 1), 85, 5.6, 13.1),
    'right': ((CENTER, 14.0, .98), (0, -1), 85, 5.6, 13.1),
    'front': ((CENTER - 11.82, 0, .98), (1, 0), 100, 9, 9.7),
    'rear':  ((CENTER + 11.82, 0, .98), (-1, 0), 100, 9, 9.7),
    'front34': ((CENTER - 9.02, -7.6, 1.15), (9.02, 7.6), 68, 8, 9.9),
    'rear34':  ((CENTER + 8.98, -7.6, 1.15), (-8.98, 7.6), 68, 8, 9.9),
    'badge_front': ((-3.4, -.55, .85), (3.4, .5), 100, 11, 3.4),
    'badge_rear':  ((LENGTH + 3.45, -.55, .98), (-3.5, .5), 100, 11, 3.45),
    'wing': ((LENGTH + 1.90, -2.15, 1.35), (-2.3, 2.0), 62, 11, 2.95),
    'headlamp': ((-1.30, -1.62, 1.12), (1.78, .92), 85, 16, 2.0),
}
FRAME_CENTER = .70
HEIGHTS = {'badge_front': .67, 'badge_rear': .86, 'headlamp': .24, 'wing': .50}
DUSK = os.getenv('SCENE', 'day') == 'dusk'

scene = bpy.context.scene


def clear_studio():
    for obj in list(scene.objects):
        if obj.name.startswith('Softbox') or obj.name.startswith('Cyclorama'):
            bpy.data.objects.remove(obj, do_unlink=True)


def nodes_of(name):
    mat = bpy.data.materials[name]
    tree = mat.node_tree
    return tree, tree.nodes.get('Principled BSDF')


def noise(tree, scale, detail=2.0):
    coord = tree.nodes.new('ShaderNodeTexCoord')
    tex = tree.nodes.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = scale
    tex.inputs['Detail'].default_value = detail
    tree.links.new(coord.outputs['Object'], tex.inputs['Vector'])
    return tex


def bump(tree, height, distance, strength=1.0):
    node = tree.nodes.new('ShaderNodeBump')
    node.inputs['Distance'].default_value = distance
    node.inputs['Strength'].default_value = strength
    tree.links.new(height, node.inputs['Height'])
    return node.outputs['Normal']


def car_materials():
    # Metallic flake under a sharp clear coat with faint orange peel.
    tree, bs = nodes_of(next(m.name for m in bpy.data.materials if m.name.endswith('| clear coat')))
    bs.inputs['Metallic'].default_value = .72
    bs.inputs['Roughness'].default_value = .34
    bs.inputs['Coat Weight'].default_value = 1
    bs.inputs['Coat Roughness'].default_value = .018
    bs.inputs['Coat IOR'].default_value = 1.52
    coord = tree.nodes.new('ShaderNodeTexCoord')
    flakes = tree.nodes.new('ShaderNodeTexVoronoi')
    flakes.inputs['Scale'].default_value = 1500
    tree.links.new(coord.outputs['Object'], flakes.inputs['Vector'])
    tree.links.new(bump(tree, flakes.outputs['Color'], .00006, .35), bs.inputs['Normal'])
    peel = noise(tree, 170)
    tree.links.new(bump(tree, peel.outputs[0], .00002, .5), bs.inputs['Coat Normal'])

    for name, rough, coat in (('Privacy glass | opaque', .02, .0), ('Piano black', .06, .6)):
        _, bs = nodes_of(name)
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Coat Weight'].default_value = coat
        bs.inputs['Coat Roughness'].default_value = .02
        bs.inputs['Metallic'].default_value = 0

    tree, bs = nodes_of('Soft compound')
    bs.inputs['Base Color'].default_value = (.016, .016, .0165, 1)
    grain = noise(tree, 420, 5)
    tree.links.new(bump(tree, grain.outputs[0], .0003, .5), bs.inputs['Normal'])
    ramp = tree.nodes.new('ShaderNodeMapRange')
    ramp.inputs['To Min'].default_value, ramp.inputs['To Max'].default_value = .62, .9
    tree.links.new(noise(tree, 9, 6).outputs[0], ramp.inputs['Value'])
    tree.links.new(ramp.outputs[0], bs.inputs['Roughness'])

    tree, bs = nodes_of('Graphite aero')
    bs.inputs['Metallic'].default_value = .05
    bs.inputs['Roughness'].default_value = .42
    tree.links.new(bump(tree, noise(tree, 900, 3).outputs[0], .00008, .4), bs.inputs['Normal'])


def asphalt():
    bpy.ops.mesh.primitive_plane_add(size=240, location=(CENTER, 0, 0))
    plane = bpy.context.object
    plane.name = 'Scanned asphalt'
    mat = bpy.data.materials.new('Scanned asphalt | CC0')
    mat.use_nodes = True
    plane.data.materials.append(mat)
    tree = mat.node_tree
    new, link = tree.nodes.new, tree.links.new
    bs = tree.nodes.get('Principled BSDF')
    coord = new('ShaderNodeTexCoord')

    def scan(kind, data, angle, scale, offset):
        mapping = new('ShaderNodeMapping')
        mapping.inputs['Rotation'].default_value[2] = angle
        mapping.inputs['Scale'].default_value = (scale, scale, scale)
        mapping.inputs['Location'].default_value = (offset, offset * .37, 0)
        link(coord.outputs['Object'], mapping.inputs['Vector'])
        tex = new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(ASSETS / f'asphalt_track_{kind}_4k.jpg'), check_existing=True)
        tex.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        link(mapping.outputs[0], tex.inputs['Vector'])
        return tex.outputs['Color']

    # Two rotated copies blended by low-frequency noise hide the 2 m tile.
    patch = noise(tree, .55, 3)
    mask = new('ShaderNodeMapRange')
    mask.inputs['From Min'].default_value, mask.inputs['From Max'].default_value = .42, .58
    link(patch.outputs[0], mask.inputs['Value'])

    def blend(kind, data):
        mix = new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        link(mask.outputs[0], mix.inputs[0])
        link(scan(kind, data, 0, .5, 0), mix.inputs[6])
        link(scan(kind, data, 1.13, .47, .31), mix.inputs[7])
        return mix.outputs[2]

    # Broad stains and a tint that matches the photographed lot.
    stain = noise(tree, .23, 7)
    tone = new('ShaderNodeMapRange')
    tone.inputs['From Min'].default_value, tone.inputs['From Max'].default_value = .3, .7
    tone.inputs['To Min'].default_value, tone.inputs['To Max'].default_value = 2.1, 3.3
    link(stain.outputs[0], tone.inputs['Value'])
    tint = new('ShaderNodeMix')
    tint.data_type, tint.blend_type = 'RGBA', 'MULTIPLY'
    tint.inputs[0].default_value = 1
    link(blend('diff', False), tint.inputs[6])
    link(tone.outputs[0], tint.inputs[7])
    grey = new('ShaderNodeHueSaturation')
    grey.inputs['Saturation'].default_value = .62
    link(tint.outputs[2], grey.inputs['Color'])
    link(grey.outputs[0], bs.inputs['Base Color'])
    link(blend('rough', True), bs.inputs['Roughness'])
    link(bump(tree, blend('disp', True), .02, 1), bs.inputs['Normal'])

    # Dissolve into the lot of the HDRI before the horizon.
    dist = new('ShaderNodeVectorMath')
    dist.operation = 'LENGTH'
    link(coord.outputs['Object'], dist.inputs[0])
    fade = new('ShaderNodeMapRange')
    fade.interpolation_type = 'SMOOTHSTEP'
    fade.inputs['From Min'].default_value, fade.inputs['From Max'].default_value = 18, 75
    link(dist.outputs['Value'], fade.inputs['Value'])
    clear = new('ShaderNodeBsdfTransparent')
    mix = new('ShaderNodeMixShader')
    link(fade.outputs[0], mix.inputs[0])
    link(bs.outputs[0], mix.inputs[1])
    link(clear.outputs[0], mix.inputs[2])
    link(mix.outputs[0], tree.nodes.get('Material Output').inputs['Surface'])


def sky():
    image = bpy.data.images.load(str(ASSETS / 'driving_school_8k.hdr'))
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    luma = pixels.reshape(height, width, 4)[..., :3].sum(axis=2)
    row, col = np.unravel_index(luma.argmax(), luma.shape)
    sun = (.5 - (col + .5) / width) * 2 * math.pi
    print(f'Sun azimuth {math.degrees(sun):.1f}, elevation {((row + .5) / height - .5) * 180:.1f}')
    world = bpy.data.worlds.new('Driving school | CC0')
    world.use_nodes = True
    scene.world = world
    tree = world.node_tree
    tex = tree.nodes.new('ShaderNodeTexEnvironment')
    tex.image = image
    mapping = tree.nodes.new('ShaderNodeMapping')
    coord = tree.nodes.new('ShaderNodeTexCoord')
    tree.links.new(coord.outputs['Generated'], mapping.inputs['Vector'])
    tree.links.new(mapping.outputs[0], tex.inputs['Vector'])
    background = tree.nodes['Background']
    tree.links.new(tex.outputs[0], background.inputs['Color'])
    if DUSK:
        # Clip the sun and tint the sky so the lamps carry the exposure.
        soft = tree.nodes.new('ShaderNodeMix')
        soft.data_type, soft.blend_type = 'RGBA', 'DARKEN'
        soft.inputs[0].default_value = 1
        soft.inputs[7].default_value = (1.6, 1.6, 1.6, 1)
        tint = tree.nodes.new('ShaderNodeMix')
        tint.data_type, tint.blend_type = 'RGBA', 'MULTIPLY'
        tint.inputs[0].default_value = 1
        tint.inputs[7].default_value = (.42, .62, 1, 1)
        tree.links.new(tex.outputs[0], soft.inputs[6])
        tree.links.new(soft.outputs[2], tint.inputs[6])
        tree.links.new(tint.outputs[2], background.inputs['Color'])
        background.inputs['Strength'].default_value = .62
    world.cycles.sampling_method = 'MANUAL'
    world.cycles.sample_map_resolution = 4096
    return mapping, sun


def setup_render():
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == 'METAL'
    cycles = scene.cycles
    scene.render.engine = 'CYCLES'
    cycles.device = 'GPU'
    cycles.samples = int(os.getenv('SAMPLES', 256))
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = float(os.getenv('NOISE', .012))
    cycles.use_denoising = True
    cycles.denoiser = 'OPENIMAGEDENOISE'
    cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    cycles.denoising_prefilter = 'ACCURATE'
    cycles.max_bounces = 12
    cycles.glossy_bounces = 8
    cycles.transparent_max_bounces = 16
    cycles.sample_clamp_indirect = 10
    cycles.blur_glossy = .3
    width = int(os.getenv('WIDTH', 1920))
    scene.render.resolution_x, scene.render.resolution_y = width, round(width * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_depth = '16'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = float(os.getenv('EXPOSURE', .35))


def lens_glow():
    # Camera glare around lit lamps, applied before tone mapping.
    tree = bpy.data.node_groups.new('Lens glow', 'CompositorNodeTree')
    tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    layers = tree.nodes.new('CompositorNodeRLayers')
    glare = tree.nodes.new('CompositorNodeGlare')
    glare.inputs['Type'].default_value = 'Bloom'
    glare.inputs['Threshold'].default_value = 3
    glare.inputs['Strength'].default_value = .22
    glare.inputs['Size'].default_value = .45
    output = tree.nodes.new('NodeGroupOutput')
    tree.links.new(layers.outputs['Image'], glare.inputs['Image'])
    tree.links.new(glare.outputs['Image'], output.inputs[0])
    scene.compositing_node_group = tree


def main():
    clear_studio()
    if os.getenv('LIGHTS'):
        switches()
    if 'wing' in scene and os.getenv('WING'):
        pose()
    lens_glow()
    car_materials()
    asphalt()
    mapping, sun = sky()
    setup_render()
    camera = scene.camera
    camera.data.type = 'PERSP'
    camera.data.sensor_width = 36
    # The car turns on the spot: camera, sun and backdrop keep their relation.
    offset = math.radians(float(os.getenv('SUN', 130)))
    for name in os.getenv('VIEWS', 'left,front,right,rear').split(','):
        position, axis, lens, stop, focus = VIEWS[name]
        camera.location = position
        camera.rotation_euler = Vector((*axis, 0)).to_track_quat('-Z', 'Y').to_euler()
        camera.data.lens = lens
        reach = math.hypot(position[0] - CENTER, position[1])
        # Lens shift frames the car without converging verticals.
        camera.data.shift_y = (HEIGHTS.get(name, FRAME_CENTER) - position[2]) / (reach * 36 / lens)
        camera.data.dof.use_dof = True
        camera.data.dof.aperture_fstop = stop
        camera.data.dof.focus_distance = focus
        view = math.atan2(axis[1], axis[0])
        mapping.inputs['Rotation'].default_value[2] = sun - (view + offset)
        scene.render.filepath = str(OUT / f"{name}{os.getenv('SUFFIX', '')}.png")
        bpy.ops.render.render(write_still=True)


main()
