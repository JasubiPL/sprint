"""Active rear wing driven by one scene property.

Scene > Custom Properties > wing: 0 = at rest, 1 = raised, 2 = air brake. Values in
between are valid, so it can be keyframed. WING presets it: rest, raised, brake or a number.
"""
import os

import bpy
from mathutils import Matrix, Vector

STATES = {'rest': 0, 'raised': 1, 'brake': 2}


def pose(preset=None):
    """Create or change the control."""
    value = preset if preset is not None else os.getenv('WING', 'rest')
    value = float(STATES.get(value, value))
    if not 0 <= value <= 2:
        raise ValueError('WING goes from 0 to 2, or use ' + ', '.join(STATES))
    scene = bpy.context.scene
    scene['wing'] = value
    scene.id_properties_ui('wing').update(min=0, max=2, soft_min=0, soft_max=2,
                                          description='Rear wing: 0 at rest, 1 raised, 2 air brake')
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    bpy.context.view_layer.update()


def joint(name, at, lift=(0, 0), tilt=(0, 0), parent=None):
    """Empty that moves with the control. lift (m) and tilt (rad) are given for raised and brake."""
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = .04
    bpy.context.collection.objects.link(obj)
    obj['rest'] = tuple(at)
    obj.location = Vector(at)-Vector(parent['rest'] if parent else (0, 0, 0))
    obj.parent = parent
    for path, axis, base, (raised, brake) in (('location', 2, obj.location.z, lift), ('rotation_euler', 1, 0, (-tilt[0], -tilt[1]))):
        if not raised and not brake:
            continue
        driver = obj.driver_add(path, axis).driver
        driver.type = 'SCRIPTED'
        var = driver.variables.new()
        var.name, var.type = 'w', 'SINGLE_PROP'
        var.targets[0].id_type, var.targets[0].id = 'SCENE', bpy.context.scene
        var.targets[0].data_path = '["wing"]'
        driver.expression = f'{base:.5f}+min(w,1)*{raised:.5f}+max(w-1,0)*{brake-raised:.5f}'
    return obj


def attach(parent, objects):
    """Hang world-space geometry, modelled at rest, from a joint."""
    for obj in objects:
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix.Translation(parent['rest']).inverted()
