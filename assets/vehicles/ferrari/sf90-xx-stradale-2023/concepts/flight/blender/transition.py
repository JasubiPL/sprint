"""Run on the road blend, passing the aircraft blend and output folder after --."""
import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
from math import pi

aircraft, destination = sys.argv[sys.argv.index('--') + 1:]
scene = bpy.context.scene
road = [o for o in scene.objects if o.type in {'CURVE', 'MESH'} and not o.hide_render]
for obj in scene.objects:
    if obj.type == 'LIGHT':
        obj.hide_render = True
transform = Matrix.Translation((2.30, 0, .45)) @ Matrix.Rotation(pi, 4, 'Z')
poses = [(obj, transform @ obj.matrix_world) for obj in road]
for obj, pose in poses:
    obj.parent = None
    obj.matrix_world = pose

with bpy.data.libraries.load(aircraft) as (source, target):
    target.collections = [name for name in source.collections if name.startswith('01 |')]
jet = target.collections[0]
scene.collection.children.link(jet)
scene.frame_start, scene.frame_end = 1, 23
scene.render.fps = 25

def transition(material, incoming):
    tree = material.node_tree
    nodes = tree.nodes
    link = tree.links.new
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    original = output.inputs[0].links[0].from_socket

    def math_node(op, a, b=0):
        node = nodes.new('ShaderNodeMath')
        node.operation = op
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (float, int)):
                socket.default_value = value
            else:
                link(value, socket)
        return node.outputs[0]

    pos = nodes.new('ShaderNodeNewGeometry').outputs['Position']
    xyz = nodes.new('ShaderNodeSeparateXYZ')
    link(pos, xyz.inputs[0])
    x, y, z = xyz.outputs
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 16
    noise.inputs['Detail'].default_value = 3
    link(pos, noise.inputs[0])
    # Sweep from the nose to the tail, finishing at the outer wingtips.
    distance = math_node('MULTIPLY', x, -.096)
    lateral = math_node('MULTIPLY', math_node('ABSOLUTE', y), .082)
    field = math_node('ADD', distance, lateral)
    field = math_node('ADD', field, math_node('MULTIPLY', z, .045))
    field = math_node('ADD', field, math_node('MULTIPLY', noise.outputs[0], .19))
    progress = nodes.new('ShaderNodeValue').outputs[0]
    for frame, value in [(1, -.34), (11, .12), (23, .76)]:
        progress.default_value = value + (.024 if incoming else 0)
        progress.keyframe_insert('default_value', frame=frame)
    delta = math_node('SUBTRACT', field, progress)
    mask = math_node('GREATER_THAN' if incoming else 'LESS_THAN', delta, 0)
    edge = math_node('LESS_THAN', math_node('ABSOLUTE', delta), .009)
    glow = nodes.new('ShaderNodeEmission')
    glow.inputs[0].default_value = (1, .215, .025, 1)
    glow.inputs[1].default_value = 2.6
    mix = nodes.new('ShaderNodeMixShader')
    link(edge, mix.inputs[0])
    link(original, mix.inputs[1])
    link(glow.outputs[0], mix.inputs[2])
    reveal = nodes.new('ShaderNodeMixShader')
    link(mask, reveal.inputs[0])
    link(mix.outputs[0], reveal.inputs[1])
    link(nodes.new('ShaderNodeBsdfTransparent').outputs[0], reveal.inputs[2])
    link(reveal.outputs[0], output.inputs[0])

for incoming, objects in [(False, road), (True, jet.objects)]:
    materials = {slot.material for obj in objects for slot in obj.material_slots if slot.material}
    for mat in materials:
        transition(mat, incoming)

scene.world = bpy.data.worlds.new('Sky')
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.38,.435,.52,1)
for location, energy in [((4, -3, 7), 960), ((-4, 3, 6), 720)]:
    light = bpy.data.lights.new('Softbox', 'AREA')
    light.energy, light.size = energy, 5
    obj = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector((0,0,1))-obj.location).to_track_quat('-Z','Y').to_euler()
camera = bpy.data.objects.new('Transition', bpy.data.cameras.new('Transition'))
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (8, 9, 7)
camera.rotation_euler = (Vector((-.32,.15,1.1))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.lens = 57
scene.render.engine = 'CYCLES'
scene.cycles.samples = 5
scene.cycles.transparent_max_bounces = 64
scene.cycles.use_denoising = True
scene.render.use_persistent_data = True
scene.render.film_transparent = False
scene.render.resolution_x, scene.render.resolution_y = 576, 324
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(Path(destination).resolve() / 'frame-')
bpy.ops.render.render(animation=True)
