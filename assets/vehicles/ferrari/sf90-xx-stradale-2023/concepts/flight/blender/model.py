"""Build the Ferri SF90 XX aircraft in metres. Nose +X, left +Y, up +Z."""

import argparse
import json
import os
import sys
from math import cos, exp, pi, sin, sqrt
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[7]
sys.path.insert(0, str(ROOT / 'tools/blender/shared'))
from kit import spline, weave
from loft import pchip
from vehicle_geometry import line, material, mesh, oval, surface

# Planform traced from the study, measured from the shared aircraft origin.
# Each row is half-span, leading edge and trailing edge.
PLAN = (
    (0.00, 3.30, -2.57), (.04, 3.27, -2.57), (.12, 3.06, -2.57),
    (.25, 2.61, -2.55), (.40, 2.07, -2.48), (.54, 1.56, -2.39),
    (.69, 1.19, -2.34), (.85, .83, -2.31), (1.10, .24, -2.35),
    (1.45, -.45, -2.44), (1.80, -1.01, -2.52), (2.12, -1.56, -2.60),
    (2.39, -1.94, -2.68), (2.45, -2.08, -2.70),
)

# Longitudinal centre section: x, upper surface, lower surface.
KEEL = (
    (-2.57, 1.06, .91), (-2.38, 1.22, .78), (-1.95, 1.36, .72),
    (-1.33, 1.42, .68), (-.65, 1.44, .645), (.08, 1.42, .64),
    (.70, 1.36, .69), (1.27, 1.27, .76), (1.80, 1.18, .80),
    (2.35, 1.09, .85), (2.90, .98, .89), (3.22, .94, .915), (3.30, .927, .921),
)

# Canopy stations: x, half-width, and height over the silver deck.
CANOPY = (
    (-.79, .008, .008), (-.72, .135, .047), (-.56, .279, .128),
    (-.27, .389, .234), (.12, .418, .322), (.49, .387, .332),
    (.85, .322, .273), (1.15, .247, .208), (1.43, .163, .125),
    (1.59, .107, .071), (1.68, .047, .032), (1.71, .007, .009),
)

LEAD = pchip([(y, lead) for y, lead, _ in PLAN])
TRAIL = pchip([(y, trail) for y, _, trail in PLAN])
DECK = pchip([(x, top) for x, top, _ in KEEL])
BELLY = pchip([(x, bottom) for x, _, bottom in KEEL])
GLASS_WIDTH = pchip([(x, width) for x, width, _ in CANOPY])
GLASS_RISE = pchip([(x, height) for x, _, height in CANOPY])


def ease(value):
    t = min(1.0, max(0.0, value))
    return t * t * (3 - 2 * t)


def chord(y, t):
    span = abs(y)
    return float(LEAD(span) * (1 - t) + TRAIL(span) * t)


def profile(y, t, x, upper):
    span = abs(y)
    # Hide the keel's thickness continuously inside the swept lifting surface.
    blend = (1 - ease(span / 1.40))
    wing_mid = .966 + .10 * (span / PLAN[-1][0]) ** 2 - .055 * t
    wing_depth = (.146 - .112 * span / PLAN[-1][0])
    section = .10 + .90 * (sin(pi * t) ** .65) * (1.2 - .4 * t)
    crown = float(DECK(x) if upper else BELLY(x))
    edge_fade = .23 + .77 * ease(min(t, 1 - t) / .14)
    center = (float(DECK(x)) + float(BELLY(x))) * .5
    crown = center + (crown - center) * edge_fade
    wing = wing_mid + (1 if upper else -1) * wing_depth * section
    skin = crown * blend + wing * (1 - blend)
    if upper and x < -1.12:
        # The twin housings grow out of this same surface as it reaches the nozzles.
        fairing = exp(-((span - .293) / .222) ** 2) * ease((-x - 1.12) / .86)
        target = 1.435 + .027 * ease((-x - 1.30) / .92)
        rise = target - skin
        skin += .5 * (rise + sqrt(rise * rise + .0025 ** 2)) * fairing
    return skin


def skin_height(x, y):
    lead, trail = chord(y, 0), chord(y, 1)
    t = min(1.0, max(0.0, (lead - x) / (lead - trail)))
    return profile(y, t, x, True)


def recalc(obj):
    data = bmesh.new()
    data.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(data, faces=data.faces)
    data.to_mesh(obj.data)
    data.free()
    obj.data.update()
    return obj


def loft(name, rings, mat, caps=True):
    obj = surface(name, rings, mat, wrap=True)
    if caps:
        ring_size = len(rings[0])
        vertices = [tuple(vertex.co) for vertex in obj.data.vertices]
        faces = [tuple(face.vertices) for face in obj.data.polygons]
        faces += [tuple(range(ring_size - 1, -1, -1)), tuple(range(len(vertices) - ring_size, len(vertices)))]
        old = obj.data
        obj.data = bpy.data.meshes.new(name)
        obj.data.from_pydata(vertices, [], faces)
        obj.data.materials.append(mat)
        for face in list(obj.data.polygons)[:-2]:
            face.use_smooth = True
        bpy.data.meshes.remove(old)
    return recalc(obj)


def shader(mat):
    return mat.node_tree.nodes.get('Principled BSDF').inputs


def brushed_silver():
    paint = material('Satin silver | fine brushed alloy', (.42, .46, .53), .30, .88, .18)
    nodes, links = paint.node_tree.nodes, paint.node_tree.links
    tex = nodes.new('ShaderNodeTexCoord')
    grain_axis = nodes.new('ShaderNodeVectorMath')
    grain_axis.operation = 'MULTIPLY'
    grain_axis.inputs[1].default_value = (2.2, 56, 41)
    grain = nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 23
    grain.inputs['Detail'].default_value = 2
    rough = nodes.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value = .267
    rough.inputs['To Max'].default_value = .343
    links.new(tex.outputs['Object'], grain_axis.inputs[0])
    links.new(grain_axis.outputs['Vector'], grain.inputs['Vector'])
    links.new(grain.outputs['Fac'], rough.inputs['Value'])
    links.new(rough.outputs['Result'], shader(paint)['Roughness'])
    return paint


def make_skin(silver, carbon):
    lip_steps = 13
    spans = np.unique(np.r_[np.linspace(-2.45, 2.45, 137), -.67, .67, 0])
    rings = []
    for y in spans:
        edge = .004 + .236 * ease((abs(y) - .67) / .83)
        steps = np.r_[np.linspace(0, edge, lip_steps, endpoint=False), np.linspace(edge, 1, 86)]
        skin = [(chord(y, t), y, profile(y, t, chord(y, t), True)) for t in steps]
        skin += [(chord(y, t), y, profile(y, t, chord(y, t), False)) for t in steps[::-1]]
        rings.append(skin)
    shell = loft('Continuous delta shell', rings, silver)
    shell.data.materials.append(carbon)
    size = len(steps)
    for row in range(len(spans) - 1):
        span = abs((spans[row] + spans[row + 1]) * .5)
        lip = lip_steps if span > .67 else 0
        for k in range(size * 2):
            underside_lip = size * 2 - 1 - k < lip and k >= size
            if span > 2.394 or k < lip or underside_lip or (span > 1.10 and size <= k < size + 6):
                shell.data.polygons[row * 2 * size + k].material_index = 1
    for cap_face in list(shell.data.polygons)[-2:]:
        cap_face.material_index = 1
    shell['source'] = 'concept.webp and blueprint.webp'
    return shell


def cut_opening(shell, outline, name, mat, depth):
    tool = loft(name, [[(x, y, skin_height(x, y) + z) for x, y in outline]
                       for z in (-depth, .42)], mat)
    bpy.context.view_layer.objects.active = shell
    mod = shell.modifiers.new(name, 'BOOLEAN')
    mod.operation, mod.solver, mod.object = 'DIFFERENCE', 'EXACT', tool
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool, do_unlink=True)


def teardrop(length, half_width, center_x, center_y, skew=.21, angle=0, sections=96):
    for t in np.linspace(0, 2 * pi, sections, endpoint=False):
        u = .5 * length * cos(t)
        v = half_width * sin(t) * (1 - skew * cos(t))
        yield (center_x + u * cos(angle) - v * sin(angle),
               center_y + u * sin(angle) + v * cos(angle))


def build_intake(shell, side, orange, interior):
    label = 'L' if side > 0 else 'R'
    center = Vector((-.43, side * .635))
    outline = list(teardrop(1.19, .125, *center, .64, -side * .15))
    cut_opening(shell, outline, 'Intake recess ' + label, interior, .165)
    rings = []
    for scale, z in ((1.044, .003), (1.024, .010), (1.00, .014),
                     (.973, .006), (.954, -.008), (.950, -.020)):
        ring = [center + (Vector(point) - center) * scale for point in outline]
        rings.append([(x, y, skin_height(x, y) + z) for x, y in ring])
    loft('Anodized orange intake lip ' + label, rings, orange, caps=False)
    well = [(.952, -.018), (.90, -.088), (.80, -.145)]
    rings = []
    for scale, z in well:
        ring = [center + (Vector(point) - center) * scale for point in outline]
        rings.append([(x, y, skin_height(x, y) + z) for x, y in ring])
    loft('Recessed dark intake duct ' + label, rings, interior, caps=False)
    mesh('Intake well floor ' + label, rings[-1], [tuple(range(len(outline)))], interior, smooth=False)


def canopy_outline():
    stations = np.linspace(CANOPY[0][0], CANOPY[-1][0], 113)
    half = [(x, float(GLASS_WIDTH(x))) for x in stations]
    return half + [(x, -y) for x, y in reversed(half)]


def build_canopy(glass, rubber):
    boundary = canopy_outline()
    rings = []
    for x in np.linspace(CANOPY[0][0], CANOPY[-1][0], 132):
        width = float(GLASS_WIDTH(x))
        rise = float(GLASS_RISE(x))
        rings.append([(x, y, skin_height(x, y) + .013 + rise * sqrt(max(0.0, 1 - t * t)))
                      for t in np.linspace(-1, 1, 57) for y in (t * width,)])
    glazing = surface('Armored opaque cockpit canopy', rings, glass, reverse=True)
    solidify = glazing.modifiers.new('Armored laminate thickness', 'SOLIDIFY')
    solidify.thickness = .013
    line('Canopy perimeter seal', [(x, y, skin_height(x, y) + .010) for x, y in boundary],
         .012, rubber, closed=True)


def fin_points(stations, side):
    for z, lead, trail, y_center, width in stations:
        ring = []
        for a in np.linspace(0, 2 * pi, 72, endpoint=False):
            t = .5 * (1 - cos(a))
            profile_width = sin(a) * (1.17 - .47 * t) * width
            ring.append((lead + (trail - lead) * t, side * (y_center + profile_width), z))
        yield ring


def fin_light(name, side, face, stat, red, dark):
    coords = []
    for x in np.linspace(-1.45, -2.21, 21):
        z = 1.354 - .038 * (x + 1.45) / .76
        # Sample the actual foil at this height and chord position.
        values = [np.interp(z, [row[0] for row in stat], column) for column in zip(*stat)]
        _, lead, trail, center, width = values
        t = (x - lead) / (trail - lead)
        thick = 2 * sqrt(t * (1 - t)) * (1.17 - .47 * t) * width
        coords.append((x, side * (center + face * (thick + .0025)), z))
    line('Inset tail light housing ' + name, coords, .012, dark)
    line('Red tail light blade ' + name,
         [(x, y + side * face * .009, z) for x, y, z in coords[1:-1]], .004, red)


def build_fins(side, silver, carbon, orange, red, dark):
    label = 'L' if side > 0 else 'R'
    inner = (
        (1.27, -1.22, -2.47, .690, .048), (1.35, -1.24, -2.49, .708, .055),
        (1.60, -1.59, -2.61, .806, .043), (1.91, -1.99, -2.75, .953, .021),
        (2.085, -2.24, -2.83, 1.030, .006), (2.105, -2.33, -2.82, 1.039, .003),
    )
    saddle = ((1.12, -1.13, -2.36, .689, .069), (1.25, -1.15, -2.39, .690, .077),
              (1.31, -1.21, -2.46, .696, .066), (1.36, -1.28, -2.48, .713, .055))
    outer = (
        (1.018, -1.91, -2.73, 2.381, .065), (1.10, -2.01, -2.73, 2.425, .049),
        (1.29, -2.20, -2.86, 2.500, .025), (1.46, -2.41, -2.96, 2.556, .009),
        (1.53, -2.52, -3.01, 2.582, .003),
    )
    loft('Graphite tail saddle ' + label, list(fin_points(saddle, side)), dark)
    loft('Canted silver tail fin ' + label, list(fin_points(inner, side)), silver)
    loft('Carbon upswept winglet ' + label, list(fin_points(outer, side)), carbon)
    fin_light(label + ' outer', side, 1, inner, red, dark)
    fin_light(label + ' inner', side, -1, inner, red, dark)
    line('Copper orange wingtip index ' + label,
         [(-1.97, side * 2.456, 1.097), (-2.06, side * 2.473, 1.123),
          (-2.22, side * 2.481, 1.131)], .006, orange)


def engine_rings(profile, side):
    for x, radius_y, radius_z, z in profile:
        yield [(x, side * .293 + radius_y * cos(a), z + radius_z * sin(a))
               for a in np.linspace(0, 2 * pi, 96, endpoint=False)]


def build_engine(side, silver, titanium, interior):
    label = 'L' if side > 0 else 'R'
    collar = ((-2.28, .161, .139, 1.173), (-2.43, .219, .187, 1.221),
              (-2.52, .244, .218, 1.233),
              (-2.61, .253, .225, 1.234), (-2.63, .250, .222, 1.234))
    loft('Silver nozzle collar ' + label, list(engine_rings(collar, side)), silver, caps=False)
    nozzle = ((-2.57, .249, .220, 1.234), (-2.63, .250, .223, 1.234),
              (-2.72, .251, .225, 1.235), (-2.84, .236, .218, 1.235),
              (-2.87, .223, .205, 1.235), (-2.86, .205, .188, 1.235),
              (-2.80, .199, .182, 1.235), (-2.60, .181, .165, 1.235))
    loft('Rolled titanium jet nozzle ' + label, list(engine_rings(nozzle, side)),
         titanium, caps=False)
    oval('Recessed turbine face ' + label, (-2.606, side * .293, 1.235),
         (.035, .176, .163), interior)
    oval('Turbine centre ' + label, (-2.654, side * .293, 1.235), (.073, .051, .051), titanium)
    blades = []
    for a in np.linspace(0, 2 * pi, 18, endpoint=False):
        blades.extend([(-2.65, side * .293 + r * cos(a + twist), 1.235 + r * sin(a + twist))
                       for r, twist in ((.046, .08), (.152, .31), (.164, .20), (.058, -.05))])
    mesh('Turbine guide vanes ' + label, blades,
         [tuple(range(i, i + 4)) for i in range(0, len(blades), 4)], titanium, smooth=False)


def mark_panels(seam):
    def trace(name, points, radius=.0028):
        xy = spline(points, step=.017)
        line(name, [(x, y, skin_height(x, y) + .002) for x, y in xy], radius, seam)

    def wing_trace(name, side, sections):
        trace(name, [(chord(y, t), side * y) for y, t in sections], .0035)

    trace('Nose centre seam', [(3.24, 0), (2.94, 0), (2.42, 0), (1.71, 0)])
    for side in (-1, 1):
        label = 'L' if side > 0 else 'R'
        trace('Nose chine join ' + label,
              [(2.89, .093 * side), (2.39, .216 * side), (1.85, .316 * side),
               (1.23, .439 * side), (.77, .598 * side)])
        trace('Wing root join ' + label,
              [(.69, .91 * side), (.23, .91 * side), (-.36, .95 * side),
               (-.99, 1.04 * side), (-1.88, 1.22 * side), (-2.31, 1.28 * side)])
        wing_trace('Outer panel joint ' + label, side,
                   [(1.95, .205), (1.89, .38), (1.82, .59), (1.79, .77), (1.79, .998)])
        wing_trace('Elevon hinge line ' + label, side,
                   [(1.79, .77), (1.97, .775), (2.16, .792), (2.39, .821)])


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def camera(name, location, target, orthographic=None):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    point_at(obj, target)
    data.lens = 54
    if orthographic is not None:
        data.type = 'ORTHO'
        data.ortho_scale = orthographic
    return obj


def light(name, location, target, power, size, color, size_y=None):
    data = bpy.data.lights.new(name, 'AREA')
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    point_at(obj, target)
    data.energy, data.size, data.color = power, size, color
    if size_y is not None:
        data.shape, data.size_y = 'RECTANGLE', size_y


def build_stage(scene):
    ground = material('Studio | cool neutral', (.16, .17, .185), .78)
    plane = mesh('Virtual studio floor', [(-200, -200, 0), (200, -200, 0),
                                          (200, 200, 0), (-200, 200, 0)],
                 [(0, 1, 2, 3)], ground, smooth=False)
    plane.hide_set(True)
    scene.world = bpy.data.worlds.new('Neutral studio world')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.35, .40, .48, 1)
    bg.inputs['Strength'].default_value = .34
    aim = (.08, 0, 1.0)
    light('Key | broad soft daylight', (2.9, -4.3, 8.5), aim, 1320, 7.2, (1, .967, .93), 4.5)
    light('Raking strip | fuselage', (-2.7, 4.7, 6.1), aim, 870, 5.7, (.86, .92, 1), 2.9)
    light('Rim | wings and tail', (-4.7, -.2, 5.1), aim, 1200, 4.9, (1, .94, .86), 2.8)
    light('Fill | lower front', (5.3, 3.4, 3.2), aim, 220, 4.8, (.90, .95, 1))
    cameras = {
        'hero': camera('01 Hero | forward three-quarter', (8.0, 7.4, 9.3), (-.05, .26, 1.06)),
        'rear34': camera('02 Rear three-quarter', (-8.8, 7.8, 5.45), (-.32, .10, 1.10)),
        'top': camera('03 Plan', (0, 0, 12), (0, 0, 1), 7.26),
        'side': camera('04 Profile', (0, 12, 1.23), (0, 0, 1.23), 7.08),
        'front': camera('05 Front', (12, 0, 1.24), (0, 0, 1.24), 6.09),
        'rear': camera('06 Rear', (-12, 0, 1.24), (0, 0, 1.24), 6.09),
    }
    hero = cameras['hero']
    hero.data.lens = 58
    hero.rotation_euler = (hero.rotation_euler.to_quaternion() @ Quaternion((0, 0, 1), .11)).to_euler()
    cameras['top'].rotation_euler = (0, 0, pi)
    scene.camera = cameras['hero']
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 7
    scene.cycles.transmission_bounces = 6
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -.22
    scene.render.image_settings.file_format = 'PNG'
    scene.render.resolution_percentage = 100
    return cameras, plane


def make_collection(name, objects):
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    for obj in objects:
        for previous in list(obj.users_collection):
            previous.objects.unlink(obj)
        collection.objects.link(obj)
    return collection


def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    silver = brushed_silver()
    carbon = weave(material('Graphite carbon | sealed weave', (.012, .014, .017), .43, .07, .13),
                   size=.0038, low=.006, high=.022)
    orange = material('Orange | anodized intake trim', (.70, .079, .003), .29, .39, .36)
    red = material('Red | recessed tail light', (.74, .006, .014), .23, .12, .35, emission=2)
    interior = material('Aero duct | black interior', (.004, .005, .007), .70, .08)
    seam = material('Panel seal | smoked grey', (.055, .065, .083), .47, .30)
    rubber = material('Canopy seal', (.008, .011, .014), .45)
    titanium = material('Exhaust | dark titanium', (.122, .110, .105), .31, .87)
    glass = material('Canopy | opaque armored glass', (.021, .033, .054), .16, .33, .23)
    shader(glass)['Specular IOR Level'].default_value = .24

    shell = make_skin(silver, carbon)
    build_canopy(glass, rubber)
    for side in (-1, 1):
        build_intake(shell, side, orange, interior)
        build_fins(side, silver, carbon, orange, red, rubber)
        build_engine(side, silver, titanium, interior)
    mark_panels(seam)
    model = make_collection('01 | Ferri SF90 XX Aircraft', list(scene.objects))
    root = bpy.data.objects.new('Ferri SF90 XX | aircraft root', None)
    model.objects.link(root)
    root.empty_display_size = .22
    # Where the game draws the flames and the wing tip trails.
    root['jets'] = json.dumps([dict(at=[-2.63, s*.293, 1.234], axis=[-1, 0, 0], half=[.19, .19]) for s in (1, -1)])
    root['tips'] = json.dumps([[-2.18, s*2.5, 1.17] for s in (1, -1)])
    for obj in list(model.objects):
        if obj != root:
            obj.parent = root
    anchor = bpy.data.objects.new('Pilot anchor | align to road model', None)
    model.objects.link(anchor)
    anchor.parent = root
    anchor.location = (.12, 0, 1.31)
    anchor.empty_display_size = .105

    cameras, floor = build_stage(scene)
    make_collection('02 | Review studio', [obj for obj in scene.objects if obj not in list(model.objects)])
    bpy.context.view_layer.objects.active = shell
    bpy.ops.object.select_all(action='DESELECT')
    shell.select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
                area.spaces.active.shading.color_type = 'MATERIAL'
                area.spaces.active.overlay.show_overlays = False
    return scene, cameras, floor


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--blend', type=Path)
    cli.add_argument('--renders', type=Path)
    cli.add_argument('--views', nargs='+', default=['hero'], choices=['hero', 'rear34', 'top', 'side', 'front', 'rear'])
    cli.add_argument('--size', type=int, default=1000)
    cli.add_argument('--samples', type=int, default=24)
    args = cli.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.blend is None:
        heavy = os.environ.get('SPRINT_HEAVY')
        if not heavy:
            cli.error('set SPRINT_HEAVY or provide --blend')
        args.blend = Path(heavy) / 'assets/vehicles/ferrari/sf90-xx-stradale-2023/flight/Ferri-SF90-XX-Aircraft.blend'

    scene, cameras, floor = build_scene()
    scene.cycles.samples = args.samples
    scene.render.resolution_x, scene.render.resolution_y = args.size, round(args.size * .64)
    args.blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()), compress=True)
    if args.renders:
        args.renders.mkdir(parents=True, exist_ok=True)
        for view in args.views:
            scene.camera = cameras[view]
            floor.hide_render = view in {'top', 'side', 'front', 'rear'}
            scene.render.resolution_y = round(args.size * (.82 if view == 'top' else .64))
            scene.render.filepath = str((args.renders / (view + '.png')).resolve())
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
