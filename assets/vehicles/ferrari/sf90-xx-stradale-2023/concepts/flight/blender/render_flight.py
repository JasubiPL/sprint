"""Render the editable SF90 aircraft against alpine plates in Blender 5.3."""

import argparse
import sys
from math import radians
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


SHOTS = {
    'front': ('01-frontal', (8.8, 6.7, 7.0), (-.06, .24, 1.12), 57, -10, -4, .035),
    'side': ('02-perfil', (1.35, 11.38, 3.65), (-.22, .02, 1.19), 49, -7, -5, -.035),
    'rear': ('03-trasera', (-9.1, 7.5, 5.35), (-.52, -.22, 1.10), 52, 12, -5, .035),
}


def make_sky(scene, environment):
    world = bpy.data.worlds.new('Alpine flight | daylight')
    scene.world = world
    tree = world.node_tree
    background = tree.nodes.get('Background')
    if environment:
        env = tree.nodes.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(str(environment.resolve()), check_existing=True)
        coords = tree.nodes.new('ShaderNodeTexCoord')
        rotate = tree.nodes.new('ShaderNodeMapping')
        rotate.inputs['Rotation'].default_value[2] = radians(68)
        tree.links.new(coords.outputs['Generated'], rotate.inputs['Vector'])
        tree.links.new(rotate.outputs['Vector'], env.inputs['Vector'])
        background.inputs['Strength'].default_value = .72
    else:
        env = tree.nodes.new('ShaderNodeTexSky')
        env.sky_type = 'MULTIPLE_SCATTERING'
        env.sun_elevation = radians(34)
        env.sun_rotation = radians(37)
        env.sun_disc = False
        background.inputs['Strength'].default_value = .23
    tree.links.new(env.outputs['Color'], background.inputs['Color'])


def make_light(collection):
    data = bpy.data.lights.new('Alpine sunlight', 'SUN')
    data.energy = 1.45
    data.color = (1.0, .945, .864)
    data.angle = radians(7.5)
    light = bpy.data.objects.new(data.name, data)
    collection.objects.link(light)
    light.rotation_euler = Vector((-.62, -.52, -.69)).to_track_quat('-Z', 'Y').to_euler()

    data = bpy.data.lights.new('Soft sky bounce', 'AREA')
    data.energy, data.size, data.color = 480, 8, (.82, .90, 1.0)
    fill = bpy.data.objects.new(data.name, data)
    collection.objects.link(fill)
    fill.location = (3.3, 6.0, 7.4)
    fill.rotation_euler = (Vector((0, 0, 1.0)) - fill.location).to_track_quat('-Z', 'Y').to_euler()


def setup_compositor(scene):
    tree = bpy.data.node_groups.new('Aircraft over alpine plate', 'CompositorNodeTree')
    scene.compositing_node_group = tree
    tree.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    plate = tree.nodes.new('CompositorNodeImage')
    fit = tree.nodes.new('CompositorNodeScale')
    fit.inputs['Type'].default_value = 'Render Size'
    fit.inputs['Frame Type'].default_value = 'Crop'
    fit.inputs['Interpolation'].default_value = 'Bicubic'
    layer = tree.nodes.new('CompositorNodeRLayers')
    over = tree.nodes.new('CompositorNodeAlphaOver')
    result = tree.nodes.new('NodeGroupOutput')
    tree.links.new(plate.outputs['Image'], fit.inputs['Image'])
    tree.links.new(fit.outputs['Image'], over.inputs['Background'])
    tree.links.new(layer.outputs['Image'], over.inputs['Foreground'])
    tree.links.new(over.outputs['Image'], result.inputs['Image'])
    return plate


def configure_device(cycles, device):
    if device == 'METAL':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = device
        prefs.refresh_devices()
        for item in prefs.devices:
            item.use = item.type == device
        if any(item.use for item in prefs.devices):
            cycles.device = 'GPU'
            return
    cycles.device = 'CPU'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plates', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--environment', type=Path)
    parser.add_argument('--width', type=int, default=4096)
    parser.add_argument('--samples', type=int, default=128)
    parser.add_argument('--device', choices=['CPU', 'METAL'], default='CPU')
    parser.add_argument('--views', nargs='+', choices=list(SHOTS), default=list(SHOTS))
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

    scene = bpy.context.scene
    root = bpy.data.objects['Ferri SF90 XX | aircraft root']
    bpy.data.collections['02 | Review studio'].hide_render = True
    flight = bpy.data.collections.new('03 | Air-to-air photography')
    scene.collection.children.link(flight)
    make_sky(scene, args.environment)
    make_light(flight)
    plate = setup_compositor(scene)
    data = bpy.data.cameras.new('Air-to-air photography')
    camera = bpy.data.objects.new(data.name, data)
    flight.objects.link(camera)
    scene.camera = camera

    scene.render.engine = 'CYCLES'
    scene.render.film_transparent = True
    scene.render.resolution_x = args.width
    scene.render.resolution_y = round(args.width * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '16'
    scene.render.use_persistent_data = True
    scene.cycles.samples = args.samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .020
    scene.cycles.adaptive_min_samples = min(16, args.samples)
    scene.cycles.use_denoising = True
    scene.cycles.sample_clamp_indirect = 9
    configure_device(scene.cycles, args.device)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .15

    args.output.mkdir(parents=True, exist_ok=True)
    for shot in args.views:
        file, location, target, lens, bank, pitch, roll = SHOTS[shot]
        root.rotation_euler = (radians(bank), radians(pitch), 0)
        camera.location = location
        pointing = (Vector(target) - camera.location).to_track_quat('-Z', 'Y')
        camera.rotation_euler = (pointing @ Quaternion((0, 0, 1), roll)).to_euler()
        camera.data.lens = lens
        plate.image = bpy.data.images.load(str((args.plates / (shot + '.webp')).resolve()), check_existing=True)
        scene.render.filepath = str((args.output / (file + '.png')).resolve())
        print(f'Rendering {shot} at {args.width} × {scene.render.resolution_y} on {scene.cycles.device}', flush=True)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
