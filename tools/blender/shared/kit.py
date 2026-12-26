"""Blender tools shared by car generators: skins that are cut by projected outlines, trims and wheels.

Metres, front axle at X = 0, nose towards -X, left side at -Y. Outlines are given for one
side as (u, z) seen from a yaw angle: 0 front (|y|, z), 90 side (x, z), 180 rear (|y|, z).
'top' uses (x, |y|).
"""
import json
import os
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'tools/blender/shared'))
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from body_tools import clear_lens, group
from skin import crossings, nearest
from vehicle_geometry import bpy, line, material, mesh, rounded, surface
from vehicle_lights import beam, lamp, switches

SIDES = (-1, 1)
NAME = {-1: 'left', 1: 'right'}
seq = np.linspace


def outline(points, rounding=.2, step=.006, closed=True):
    """Rounded outline with short segments."""
    p = np.array(points, float)
    if rounding and closed:
        p = rounded(p, rounding, 7)
    out = []
    pairs = zip(p, np.roll(p, -1, 0)) if closed else zip(p, p[1:])
    for a, b in pairs:
        n = max(1, int(np.linalg.norm(b-a)/step))
        out += [a+(b-a)*t for t in seq(0, 1, n, endpoint=False)]
    if not closed:
        out.append(p[-1])
    return np.array(out)


def soften(points, reach=.008, step=.004):
    """Closed outline without straight facets; corners get a radius close to reach."""
    p = outline(points, 0, step)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[p, p[:1]], axis=0), axis=1))]
    d = np.abs(s[:-1, None]-s[None, :-1])
    w = np.exp(-.5*(np.minimum(d, s[-1]-d)/reach)**2)
    return w@p/w.sum(1)[:, None]


def twin(half):
    """Outline of a centred region seen from above, from its half with Y >= 0."""
    return np.concatenate([np.array(half, float), np.array(half, float)[::-1]*(1, -1)])


def weave(mat, size=.0042, low=.008, high=.030):
    """Woven carbon under lacquer."""
    tree = mat.node_tree
    bs = tree.nodes.get('Principled BSDF')
    coord, turn = tree.nodes.new('ShaderNodeTexCoord'), tree.nodes.new('ShaderNodeMapping')
    turn.inputs['Rotation'].default_value = (.62, .55, .78)
    check = tree.nodes.new('ShaderNodeTexChecker')
    check.inputs['Scale'].default_value = 1/size
    check.inputs['Color1'].default_value = (low, low*1.02, low*1.08, 1)
    check.inputs['Color2'].default_value = (high, high*1.02, high*1.08, 1)
    tree.links.new(coord.outputs['Object'], turn.inputs['Vector'])
    tree.links.new(turn.outputs['Vector'], check.inputs['Vector'])
    tree.links.new(check.outputs['Color'], bs.inputs['Base Color'])
    return mat


def spline(points, step=.01):
    """Smooth open path through points of any dimension."""
    from loft import natural
    p = np.array(points, float)
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return natural(u, seq(0, u[-1], max(8, int(u[-1]/step))))@p


def axes(view, s):
    """Ray direction and in-plane axes of a view, for one side of the car."""
    if view == 'top':
        return np.array((0, 0, -1.)), np.array((1., 0, 0)), np.array((0, s*1., 0))
    if isinstance(view, tuple):                       # (yaw, pitch): seen from above
        t, e = radians(view[0]), radians(view[1])
        ray = np.array((cos(t)*cos(e), -s*sin(t)*cos(e), -sin(e)))
        flat = np.array((sin(t), s*cos(t), 0))
        return ray, flat, np.array((cos(t)*sin(e), -s*sin(t)*sin(e), cos(e)))
    t = radians(view)
    ray = np.array((cos(t), -s*sin(t), 0))
    flat = np.array((sin(t), s*cos(t), 0)) if view <= 90 else np.array((-sin(t), -s*cos(t), 0))
    return ray, flat, np.array((0, 0, 1.))


def seen(points, view, s=1):
    """Coordinates of (X, |Y|, Z) points in a view."""
    _, a, b = axes(view, s)
    p = np.array(points, float)*(1, s, 1)
    return np.stack([p@a, p@b], 1)


def warp(old, new):
    """Thin-plate map between two drawings of the same outline."""
    old, new = np.array(old, float), np.array(new, float)
    ker = lambda a: (lambda d: np.where(d > 0, d*np.log(np.maximum(d, 1e-12)), 0))(((a[:, None]-old[None])**2).sum(2))
    n = len(old)
    one = lambda a: np.concatenate([np.ones((len(a), 1)), a], 1)
    m = np.block([[ker(old)+1e-5*np.eye(n), one(old)], [one(old).T, np.zeros((3, 3))]])
    c = np.linalg.solve(m, np.concatenate([new, np.zeros((3, 2))]))
    return lambda u, w: (np.concatenate([ker(np.array([[u, w]])), one(np.array([[u, w]]))], 1)@c)[0]


class Shell:
    """Mesh that can be divided along projected outlines, keeping exact edges."""

    tidy = False                       # spread the points of an outline when snapping them turns a face over

    def __init__(self, verts, faces):
        self.v, self.f = np.array(verts, float), np.array(faces)
        a, b, c, d = (self.v[self.f[:, i]] for i in range(4))
        n = np.cross(c-a, d-b)
        if (n*(a-self.v.mean(0))).sum() < 0:          # always face outwards
            self.f, n = self.f[:, ::-1], -n
        out = np.zeros_like(self.v)
        for i in range(4):
            np.add.at(out, self.f[:, i], n)
        self.n = out/np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]
        self.tree = BVHTree.FromPolygons([Vector(p) for p in self.v], self.f.tolist())

    def hit(self, view, s, u, w):
        ray, a, b = axes(view, s)
        point, _, face, _ = self.tree.ray_cast(Vector(a*u+b*w-ray*9), Vector(ray))
        if point is None:
            point, _, face, _ = self.tree.find_nearest(Vector(a*u+b*w-ray*(1.2 if view != 'top' else -.9)))
        q = self.f[face]
        weight = 1/(np.linalg.norm(self.v[q]-np.array(point), axis=1)+1e-6)
        n = (self.n[q]*weight[:, None]).sum(0)
        return np.array(point), n/np.linalg.norm(n)

    def at(self, view, s, u, w, d=0, along=0):
        """Point of the skin pushed d outwards; along mixes the normal (0) and the view axis (1)."""
        p, n = self.hit(view, s, u, w)
        if d:
            n = n*(1-along)-axes(view, s)[0]*along
            p = p+n/np.linalg.norm(n)*d
        return p

    def take(self, view, s, poly, where=lambda p: True, facing=.05):
        """Remove the region inside an outline and return it as a Patch."""
        ray, a, b = axes(view, s)
        c = self.v[self.f].mean(1)
        fn = self.n[self.f].mean(1)
        flat = np.stack([c@a, c@b], 1)
        ok = np.ones(len(c), bool) & where(c) & (fn@ray < -facing)
        inside = crossings(flat, poly) & ok
        for i in np.flatnonzero(inside):               # only what is seen from that side
            p = c[i]-ray*.004
            if self.tree.ray_cast(Vector(p), Vector(-ray), 3)[0] is not None:
                inside[i] = False
        if not inside.any():
            raise ValueError(f'Empty region in view {view}')
        both = np.intersect1d(self.f[inside], self.f[~inside])
        both = both[ok_vertex(self, both, ray, facing)]
        before = self.v.copy()
        q = np.stack([self.v[both]@a, self.v[both]@b], 1)
        for i, p, t in zip(both, q, nearest(q, poly)):
            if np.linalg.norm(p-t) < .022:
                hit, _, face, _ = self.tree.ray_cast(Vector(a*t[0]+b*t[1]-ray*9), Vector(ray))
                if hit is not None and np.linalg.norm(np.array(hit)-self.v[i]) < .05:
                    self.v[i] = hit
        if self.tidy:
            self.unfold(both, before, inside)
        patch = Patch(self, self.f[inside], ray)
        self.f = self.f[~inside]
        return patch

    def unfold(self, moved, before, inside):
        """Spread the snapped points along the outline where they turned a face over."""
        near = np.isin(self.f, moved).any(1)
        f = self.f[near]
        normal = lambda v: np.cross(v[f[:, 2]]-v[f[:, 0]], v[f[:, 3]]-v[f[:, 1]])
        old = normal(before)
        edges = [{tuple(sorted(e)) for q in g for e in zip(q, np.roll(q, -1))} for g in (f[inside[near]], f[~inside[near]])]
        link = {}
        for a, b in edges[0] & edges[1]:
            link.setdefault(a, []).append(b)
            link.setdefault(b, []).append(a)
        for _ in range(12):
            ids = np.intersect1d(f[(normal(self.v)*old).sum(1) < 0], moved)
            ids = [i for i in ids if len(link.get(i, ())) == 2]
            if not ids:
                break
            self.v[ids] = [self.v[link[i]].mean(0) for i in ids]

    def emit(self, name, mat):
        return emit(name, self.v, self.f, mat)


def ok_vertex(shell, ids, ray, facing):
    return shell.n[ids]@ray < facing


def emit(name, verts, faces, mat, smooth=True):
    used, back = np.unique(faces, return_inverse=True)
    faces = back.reshape(faces.shape)
    clean = [tuple(dict.fromkeys(f)) for f in faces.tolist()]
    return mesh(name, np.asarray(verts)[used].tolist(), [f for f in clean if len(f) > 2], mat, smooth)


class Patch:
    """Region taken from a shell. It can be pushed in or out and closed with walls."""

    def __init__(self, shell, faces, ray):
        self.f, self.ray, self.v, self.n = faces, ray, shell.v.copy(), shell.n
        e = np.concatenate([faces[:, [i, (i+1) % 4]] for i in range(4)])
        e = e[e[:, 0] != e[:, 1]]
        key = np.sort(e, 1)
        _, first, count = np.unique(key, axis=0, return_index=True, return_counts=True)
        self.edge = e[first[count == 1]]

    def moved(self, d, along=0):
        n = self.n*(1-along)-self.ray*along
        return self.v+n/np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]*d

    def sink(self, depth):
        """Push inwards in Y by depth(x, z) and remember where the edge was."""
        self.base = self.v.copy()
        ids = np.unique(self.f)
        self.v[ids, 1] -= np.sign(self.v[ids, 1])*depth(self.v[ids, 0], self.v[ids, 2])
        return self

    def step(self, name, mat):
        """Walls between the old edge and the sunken one."""
        n, e = len(self.v), self.edge
        return emit(name, np.concatenate([self.base, self.v]), np.stack([e[:, 0], e[:, 1], e[:, 1]+n, e[:, 0]+n], 1), mat)

    def panel(self, name, mat, d=0, along=0):
        return emit(name, self.moved(d, along), self.f, mat)

    def wall(self, name, mat, d0, d1, along=0):
        a, b = self.moved(d0, along), self.moved(d1, along)
        n = len(a)
        e = self.edge
        faces = np.stack([e[:, 0], e[:, 1], e[:, 1]+n, e[:, 0]+n], 1)
        return emit(name, np.concatenate([a, b]), faces, mat)

    def inset(self, name, face, wall, depth=.004, along=0):
        """Panel set below the surrounding skin with a visible step."""
        self.wall(name+' step', wall, 0, -depth, along)
        self.panel(name, face, -depth, along)

    def recess(self, name, wall, back, depth, along=.6):
        self.wall(name+' wall', wall, 0, -depth, along)
        self.panel(name+' back', back, -depth, along)


def ribbon(name, path, across, mat, closed=False):
    """Loft a cross-section along points. across(t) returns the ring for each station."""
    return surface(name, [across(i, p) for i, p in enumerate(path)], mat, closed)


def frames(path, up):
    """Tangent, side and up vectors along a path."""
    p = np.array(path, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    side = np.cross(np.broadcast_to(np.array(up, float), t.shape), t)
    side /= np.linalg.norm(side, axis=1)[:, None]
    return t, side, np.cross(t, side)


def bar(name, path, half, mat, up=(0, 0, 1), square=.6, taper=None):
    """Solid bar with a super-elliptic section; half = (side, up) half sizes."""
    p = np.array(path, float)
    _, side, top = frames(p, up)
    q = lambda v: np.sign(v)*np.abs(v)**square
    k = taper if taper is not None else np.ones(len(p))
    a = seq(0, 2*pi, 28, endpoint=False)
    rows = [[tuple(p[i]+side[i]*half[0]*k[i]*q(cos(v))+top[i]*half[1]*k[i]*q(sin(v))) for v in a] for i in range(len(p))]
    rows = [[tuple(p[0])]*28]+rows+[[tuple(p[-1])]*28]
    return surface(name, rows, mat, True)


def slab(name, poly, project, thickness, mat, bevel=.002):
    """Flat plate cut to an outline: project(u, v, t) with t across the thickness."""
    p = [tuple(q) for q in poly]
    n = len(p)
    verts = [tuple(project(*q, -thickness/2)) for q in p]+[tuple(project(*q, thickness/2)) for q in p]
    faces = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]+[(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    return mesh(name, verts, faces, mat, False, bevel)


def cabin_shell(grid):
    """Greenhouse for both sides from its half grid."""
    n = len(grid)
    whole = np.concatenate([grid*(1, -1, 1), grid[:, -2::-1]], 1)
    k = whole.shape[1]
    a = np.arange((n-1)*k).reshape(n-1, k)[:, :-1].ravel()
    return Shell(whole.reshape(-1, 3), np.stack([a, a+k, a+k+1, a+1], 1))


def wheel_wells(skin, axles, centre, radius, paint, dark, inner=.56, floor=.1):
    """Rolled fender edge, well and inner liner around each wheel."""
    liner = [(-radius-.008, floor), (radius+.008, floor)]+[((radius+.008)*cos(a), centre+(radius+.003)*sin(a)) for a in seq(0, pi, 30)]
    for x in axles:
        for s in SIDES:
            rim = [skin.at(90, s, x+radius*cos(a), centre+radius*sin(a)) for a in seq(-.30, pi+.30, 90)]
            rim = [p for p in rim if p[2] > max(.2, floor+.015)]
            surface('Return lip', [rim, [p-(0, s*.018, 0) for p in rim]], paint)
            surface('Wheel well', [[p-(0, s*.018, 0) for p in rim], [np.array((p[0], s*inner, p[2])) for p in rim]], dark)
            mesh('Inner liner', [(x+dx, s*(inner+.005), z) for dx, z in liner], [tuple(range(len(liner)))], dark, False)


def shrink(poly, d):
    """Outline moved inwards by d."""
    p = np.array(poly, float)
    area = np.sum(p[:, 0]*np.roll(p[:, 1], -1)-np.roll(p[:, 0], -1)*p[:, 1])
    t = np.roll(p, -1, 0)-np.roll(p, 1, 0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    return p+np.stack([-t[:, 1], t[:, 0]], 1)*d*np.sign(area)


def clip(poly, a, b):
    """Part of an outline to the left of the line from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    side = lambda q: (b[0]-a[0])*(q[1]-a[1])-(b[1]-a[1])*(q[0]-a[0])
    out = []
    for p, q in zip(poly, np.roll(poly, -1, 0)):
        u, v = side(p), side(q)
        if u >= 0:
            out.append(p)
        if u*v < 0:
            out.append(p+(q-p)*u/(u-v))
    return np.array(out)


class Wheel:
    """Tyre, barrel, brakes and flat-designed spokes. R is the loaded radius."""

    def __init__(self, x, y, s, R, width, rim, mats):
        self.x, self.y, self.s, self.R, self.w, self.rim, self.m = x, y, s, R, width/2, rim, mats

    def pos(self, a, r, t):
        return (self.x+r*cos(a), self.s*(self.y+t), max(.0005, self.R+r*sin(a)))

    def spin(self, name, profile, mat, steps=128):
        return surface(name, [[self.pos(a, r, t) for a in seq(0, 2*pi, steps, endpoint=False)] for r, t in profile],
                       mat, True, reverse=self.s > 0)

    def tyre(self, grooves=4):
        w, R, rim, m = self.w, self.R+.004, self.rim, self.m
        tread = [(rim+.004, -w+.012), (rim+.025, -w), (R-.02, -w+.004), (R-.006, -w+.018)]
        for v in seq(-w+.045, w-.045, grooves):
            tread += [(R, v-.0065), (R-.006, v-.005), (R-.006, v+.005), (R, v+.0065)]
        tread += [(R-.006, w-.034), (R-.010, w-.020), (R-.020, w-.009), (R-.034, w-.002), (rim+.026, w), (rim+.015, w-.003),
                  (rim+.004, w-.010)]
        self.spin('Tyre', tread, m['rubber'], 180)
        for r in (rim+.019, rim+.023, R-.032):
            self.spin('Sidewall rib', [(r, w-.002), (r+.001, w+.0008), (r+.002, w-.002)], m['rubber'])

    def barrel(self, lip):
        w, rim, m = self.w, self.rim, self.m
        self.spin('Rim lip', [(rim+.012, w-.012), (rim+.012, w-.006), (rim+.006, w-.002), (rim-.002, w-.004), (rim-.006, w-.016),
                              (rim-.010, w-.045)], lip)
        self.spin('Barrel', [(rim+.012, -w), (rim+.012, w-.012), (rim-.010, w-.045), (rim-.012, -w)], m['wheel'])

    def brake(self, rotor, caliper, behind=False, depth=.095):
        m, disc = self.m, self.w-depth
        self.spin('Disc', [(.07, disc-.028), (rotor, disc-.028), (rotor, disc), (.07, disc)], m['disc'])
        self.spin('Disc hat', [(.10, disc+.001), (.095, disc+.010), (.02, disc+.012)], m['trim'])
        for j in range(30):
            for k in range(3):
                a = (j+k*.33)*2*pi/30
                line('Drilling', [self.pos(a, rotor-.018-k*.022, t) for t in (disc-.001, disc+.0012)], .0032, m['dark'])
        rows = []
        for a in seq(-.55, .55, 22):
            a += pi if behind else 0
            rows.append([self.pos(a, r, t) for r, t in ((rotor-.062, disc+.008), (rotor-.058, disc+.036), (rotor+.006, disc+.040),
                                                        (rotor+.018, disc+.030), (rotor+.020, disc-.03))])
        surface('Caliper', rows, caliper)

    def flat(self, p, t):
        """Wheel plane: p = (right, up) seen from outside the car, t from the wheel centre plane."""
        return (self.x-self.s*p[0], self.s*(self.y+t), self.R+p[1])

    def spoke(self, name, path, half, face, mat, side, deep=.030, closed=False):
        """Spoke along a planar path. face(r) is the depth of its front; the front gets its own finish."""
        p = np.array(path, float)
        t = np.roll(p, -1, 0)-np.roll(p, 1, 0) if closed else np.gradient(p, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        n = np.stack([-t[:, 1], t[:, 0]], 1)
        h = np.broadcast_to(np.asarray(half, float), (len(p),))
        z = np.array([face(np.hypot(*q)) for q in p])
        ring = lambda i, prof: [self.flat(p[i]+n[i]*(h[i]*a+c), z[i]+d) for a, c, d in prof]
        idx = list(range(len(p)))+([0] if closed else [])
        flip = self.s > 0
        surface(name, [ring(i, [(-1, .0012, 0), (1, -.0012, 0)]) for i in idx], mat, reverse=flip)
        surface(name+' side', [ring(i, [(1, -.0012, 0), (1, 0, -.0014), (1, .0015, -deep)]) for i in idx], side, reverse=flip)
        surface(name+' side', [ring(i, [(-1, -.0015, -deep), (-1, 0, -.0014), (-1, .0012, 0)]) for i in idx], side, reverse=flip)

    def plate(self, name, poly, face, mat, deep=.012):
        """Flat filler between spokes."""
        n = len(poly)
        top = [self.flat(p, face(np.hypot(*p))) for p in poly]
        low = [self.flat(p, face(np.hypot(*p))-deep) for p in poly]
        order = list(range(n))
        return mesh(name, top+low, [tuple(order), tuple(i+n for i in order[::-1])] +
                    [(i, i+n, (i+1) % n+n, (i+1) % n) for i in order], mat, False)

    def hub(self, face, radius, cap, bolts, seat, ring, cap_r=.0305):
        self.spin('Hub', [(.001, face-.004), (radius*.6, face-.004), (radius, face-.006), (radius+.004, face-.016), (radius+.004, face-.07)], seat)
        self.spin('Cap', [(.001, face+.001), (cap_r-.0035, face), (cap_r, face-.004)], cap)
        self.spin('Cap ring', [(cap_r, face-.004), (cap_r+.001, face+.0008), (cap_r+.003, face+.0008), (cap_r+.004, face-.004)], ring)
        for j in range(bolts):
            a = pi/2+pi/bolts+2*pi*j/bolts
            c = np.array((cos(a), sin(a)))*.052
            loop = lambda r, t: [self.flat(c+r*np.array((cos(u), sin(u))), t) for u in seq(0, 2*pi, 24, endpoint=False)]
            surface('Bolt', [loop(.0095*cos(q), face-.016+.010*sin(q)) for q in seq(0, pi/2-.02, 7)], ring, True)


def finish(spec, vehicle, filename):
    """Camera, report and save."""
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    shift = -spec['estimated_m']['front_axle_from_nose']
    for obj in scene.objects:          # the catalogue puts the nose at X = 0
        if obj.parent is None:
            obj.location.x -= shift
    camera = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    bpy.context.view_layer.update()
    box = np.array([o.matrix_world @ Vector(c) for o in scene.objects if o.type == 'MESH' for c in o.bound_box])
    print('Overall', (box.max(0)-box.min(0)).round(3), 'from', box.min(0).round(3), 'to', box.max(0).round(3))
    out = Path(os.getenv('SPRINT_HEAVY', ROOT/'_out')).resolve()/vehicle.relative_to(ROOT)
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/filename), compress=True)


def start(vehicle):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return json.loads((vehicle/'vehicle.json').read_text(encoding='utf-8'))
