"""Switchable vehicle lighting driven by scene properties.

Every lamp reads custom properties on the scene (0 = off, 1 = on), so the .blend
can be operated from Scene > Custom Properties, keyframed, or preset with LIGHTS.
Drivers use simple expressions and work with Python auto-execution disabled.
"""
import math
import os

import bpy
from mathutils import Vector

FUNCTIONS = ('drl', 'low', 'high', 'tail', 'brake', 'turn_left', 'turn_right', 'reverse', 'badge')
DEFAULT = 'drl,low,tail,badge'


def switches(preset=None):
    """Create the scene switches. LIGHTS='all', 'off' or a list such as 'drl,brake'."""
    names = (preset or os.getenv('LIGHTS', DEFAULT)).replace(' ', '')
    active = FUNCTIONS if names == 'all' else () if names == 'off' else names.split(',')
    unknown = set(active) - set(FUNCTIONS)
    if unknown:
        raise ValueError(f'Unknown lights {sorted(unknown)}. Use {", ".join(FUNCTIONS)}')
    scene = bpy.context.scene
    for name in FUNCTIONS:
        key = 'light_' + name
        scene[key] = float(name in active)
        scene.id_properties_ui(key).update(min=0, max=1, soft_min=0, soft_max=1,
                                           description=f'{name} lamps')


def _drive(owner, powers):
    driver = owner.driver
    driver.type = 'SCRIPTED'
    terms = []
    for name, power in powers.items():
        var = driver.variables.new()
        var.name = name
        var.type = 'SINGLE_PROP'
        var.targets[0].id_type = 'SCENE'
        var.targets[0].id = bpy.context.scene
        var.targets[0].data_path = f'["light_{name}"]'
        terms.append(f'{name}*{power}')
    driver.expression = '+'.join(terms)


def lamp(mat, powers, color=None):
    """Make a material glow by function, e.g. {'tail': 1.6, 'brake': 9}."""
    sockets = mat.node_tree.nodes.get('Principled BSDF').inputs
    if color:
        sockets['Emission Color'].default_value = (*color, 1)
    _drive(sockets['Emission Strength'].driver_add('default_value'), powers)
    return mat


def beam(name, location, direction, powers, angle=50, color=(.86, .93, 1), radius=.09):
    """Spot light that illuminates the road when its functions are on."""
    data = bpy.data.lights.new(name, 'SPOT')
    data.spot_size = math.radians(angle)
    data.spot_blend = 1
    data.shadow_soft_size = radius
    data.color = color
    _drive(data.driver_add('energy'), powers)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.scale.y = .42          # flat beam: wide on the road, no hot patch at the bumper
    obj.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
    return obj
