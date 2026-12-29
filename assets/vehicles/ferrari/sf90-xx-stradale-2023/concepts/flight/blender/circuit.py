"""Tracking shot in vehicle coordinates. +X follows the main straight."""
import json
import subprocess
import sys
from math import cos, sin, radians, pi
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path('tools/blender/shared').resolve()))
from vehicle_geometry import material, mesh, block, line


def smooth(t):
    t = max(0, min(1, t))
    return t*t*(3-2*t)


def track(assets):
    script = """import {Track} from './web/js/track.js';
    const t = new Track();
    console.log(JSON.stringify(Array.from({length:495}, (_,i)=>t.at(i*2))));"""
    points = json.loads(subprocess.check_output(['node','--input-type=module','-e',script]))
    def at(i, offset, z):
        p = points[i]
        return (-p['x']-offset*p['ty'], p['y']-offset*p['tx'], z)

    asphalt = material('Track', (.09,.09,.09), .72)
    tree = asphalt.node_tree
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(assets/'asphalt_track_diff_4k.jpg'))
    coords = tree.nodes.new('ShaderNodeTexCoord')
    scale = tree.nodes.new('ShaderNodeVectorMath')
    scale.operation = 'SCALE'
    scale.inputs['Scale'].default_value = .22
    tree.links.new(coords.outputs['Object'], scale.inputs[0])
    tree.links.new(scale.outputs[0], tex.inputs[0])
    tree.links.new(tex.outputs[0], tree.nodes['Principled BSDF'].inputs['Base Color'])
    white = material('Ivory', (.86,.86,.82))
    red = material('Apex', (.67,.023,.012))
    slate = material('Barrier', (.019,.039,.074))
    grass = material('Grass', (.103,.155,.045), .9)
    turf = grass.node_tree
    noise = turf.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = .65
    turf.links.new(turf.nodes.new('ShaderNodeTexCoord').outputs['Object'], noise.inputs[0])
    ramp = turf.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (.019,.043,.009,1)
    ramp.color_ramp.elements[1].color = (.21,.27,.072,1)
    turf.links.new(noise.outputs[0], ramp.inputs[0])
    turf.links.new(ramp.outputs[0], turf.nodes['Principled BSDF'].inputs[0])
    block('Infield',(0,0,-.17),(1300,1300,.24),grass,0)
    def strip(name,a,b,mat,alternate=None,interval=1):
        verts = [at(i,*point) for i in range(len(points)) for point in (a,b)]
        faces = [(i,i+2,i+3,i+1) for i in range(0,len(verts)-2,2)]
        obj = mesh(name,verts,faces,mat,False)
        if alternate:
            obj.data.materials.append(alternate)
            for poly in obj.data.polygons:
                poly.material_index = (poly.index//interval)%2
    strip('Sprint asphalt',(-8,0),(8,0),asphalt)
    for side in (-1,1):
        strip('Edge',(side*7.74,.006),(side*7.92,.006),white)
        strip('Kerb',(side*8,0),(side*9.2,.065),red,white)
        strip('Wall',(side*12,0),(side*12,1.05),slate,white,5)
        strip('Rail',(side*11.92,1.06),(side*12.13,1.06),red)
        for i in range(0,152,2):
            block('Fence post',at(i,side*12,1.78),(.065,.065,1.55),slate,0)
        for z in (1.46,1.98,2.48):
            line('Fence cable',[at(i,side*12,z) for i in range(155)],.016,slate)
        for x in range(-100,45,12):
            y = side*3.5
            block('Grid',(x,y,.006),(.12,2.8,.01),white,0)
            for d in (-1.4,1.4):
                block('Grid',(x-.6,y+d,.006),(1.2,.12,.01),white,0)
    for i in range(32):
        for j in range(2):
            block('Finish',(45+.5*j,-7.75+.5*i,.007),(.5,.5,.01),white if (i+j)%2 else slate,0)
    for y in (-11,11):
        block('Timing tower',(45,y,4),(.8,.8,8),slate)
    block('Gantry',(45,0,7.6),(.66,23,1.65),slate)
    for sign in (-1,1):
        bpy.ops.object.text_add(location=(45+sign*.35,0,7.61),rotation=(pi/2,0,sign*pi/2))
        font = bpy.context.object.data
        font.body = 'S P R I N T'
        font.align_x = font.align_y = 'CENTER'
        font.size = 1.42
        font.shear = .24
        font.materials.append(white)


def shoot(scene, road, jet, camera, options):
    assets = Path(options[0]).resolve()
    for obj in scene.objects:
        if obj.type == 'LIGHT':
            obj.hide_render = True
    world = scene.world.node_tree
    env = world.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(str(assets/'driving_school_8k.hdr'))
    world.links.new(env.outputs[0],world.nodes['Background'].inputs[0])
    before = set(scene.objects)
    track(assets)
    bpy.ops.object.empty_add()
    circuit = bpy.context.object
    for obj in set(scene.objects)-before-{circuit}:
        obj.parent = circuit
    wheels = []
    for name, x, radius in [('Front',1.06,.336),('Rear',-1.59,.342)]:
        bpy.ops.object.empty_add(location=(x,0,radius+.45))
        axle = bpy.context.object
        wheels.append((axle,radius))
        for obj in road:
            if obj.users_collection[0].name in (name+' left', name+' right') and not obj.name.startswith('Caliper'):
                pose = obj.matrix_world.copy()
                obj.parent = axle
                obj.matrix_world = pose
    root = jet.objects['Ferri SF90 XX | aircraft root']
    scene.frame_start,scene.frame_end = -49,75
    for frame in range(-50,77):
        t = (frame+49)/25
        distance = 33*t + 1.6*t*t
        elapsed = max(0,t-2.25)
        height = 2.55*elapsed**2
        circuit.location = (63-distance,0,.45-height)
        circuit.keyframe_insert('location',frame=frame)
        for axle,radius in wheels:
            axle.rotation_euler.y = distance/radius
            axle.keyframe_insert('rotation_euler',frame=frame)
        root.rotation_euler = (radians(-12*smooth((t-2.9)/1.85)), -radians(10*smooth(elapsed/1.55)),0)
        root.keyframe_insert('rotation_euler',frame=frame)
        sweep = smooth((t-.15)/4.35)
        angle = radians(39+124*sweep)
        radius = 8.8+5.8*sweep+4*smooth((t-3.85)/1.15)
        camera.location = (radius*cos(angle),radius*sin(angle),2.05+3.8*smooth(t/3.6)-7.7*smooth((t-3.2)/1.8))
        aim = Vector((-.35,.12,1.08))
        camera.rotation_euler = (aim-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.keyframe_insert('location',frame=frame)
        camera.keyframe_insert('rotation_euler',frame=frame)
    camera.data.lens = 49
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .22
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.samples = 24
    scene.cycles.adaptive_threshold = .035
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.resolution_x,scene.render.resolution_y = 1920,1080
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = dev.type == 'METAL'
    if any(dev.use for dev in prefs.devices):
        scene.cycles.device = 'GPU'
    output = Path(scene.render.filepath).parent
    preview = len(options)>1
    if preview:
        scene.render.resolution_percentage = 33
        scene.cycles.samples = 5
    frames = map(int,options[1:]) if preview else range(-49,76)
    for frame in frames:
        path = output/f'{frame+50:04}.png'
        if path.exists():
            continue
        scene.frame_set(frame)
        if frame in (-49, 4, 20):
            for obj in road:
                obj.hide_render = frame >= 20
            jet.hide_render = frame < 4
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
