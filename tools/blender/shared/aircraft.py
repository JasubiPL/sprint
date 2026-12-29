"""Shared tools for the aircraft forms: blended hulls, foils, canopies, nozzles, cut regions and studio.

Metres. Nose +X, left +Y, up +Z, belly close to Z = 0.64, the same frame as the Ferri SF90 XX aircraft.
A Hull is a polygon mesh that can be cut along projected outlines with exact edges. Views:
'top' and 'bottom' take (x, y); 'left' and 'right' take (x, z); 'front' and 'rear' take (y, z).
"""
import argparse
import json
import os
import sys
from math import cos, pi, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from loft import fair, natural, pchip
from vehicle_geometry import line, material, mesh

VIEWS = {  # ray direction, first and second axes of the drawing
    'top': ((0, 0, -1), (1, 0, 0), (0, 1, 0)), 'bottom': ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
    'left': ((0, -1, 0), (1, 0, 0), (0, 0, 1)), 'right': ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    'front': ((-1, 0, 0), (0, 1, 0), (0, 0, 1)), 'rear': ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
}
SIDES = (1, -1)
TAG = {1: 'L', -1: 'R'}
FLANK = {1: 'left', -1: 'right'}


# ---------------------------------------------------------------- numbers
def ease(a, b, x):
    t = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def table(rows):
    """Smooth functions from rows (key, value...). One function per column."""
    rows = sorted(rows)
    f = [pchip([(r[0], r[i]) for r in rows]) for i in range(1, len(rows[0]))]
    return f[0] if len(f) == 1 else f


def smax(a, b, k):
    """Maximum with a fillet of size k."""
    h = np.maximum(k-np.abs(a-b), 0)/k
    return np.maximum(a, b)+h*h*k*.25


def curve(points, step=.03, closed=False):
    """Smooth path through points, evenly spaced."""
    p = np.array(points, float)
    if closed:
        n = len(p)
        p = np.concatenate([p[-3:], p, p[:3]]) if n > 3 else np.concatenate([p]*3)
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)**.5)]
    lo, hi = (u[3], u[3+n]) if closed and n > 3 else (u[0], u[-1])
    g = natural(u, np.linspace(lo, hi, 600))@p
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=1))]
    k = np.linspace(0, s[-1], max(4, int(s[-1]/step)+1))
    out = np.stack([np.interp(k, s, g[:, i]) for i in range(p.shape[1])], 1)
    return out[:-1] if closed else out


def ellipse(cx, cy, rx, ry, turn=0, skew=0, n=48):
    a = np.linspace(0, 2*pi, n, endpoint=False)
    u, v = rx*np.cos(a), ry*np.sin(a)*(1-skew*np.cos(a))
    return np.stack([cx+u*cos(turn)-v*sin(turn), cy+u*sin(turn)+v*cos(turn)], 1)


def band(path, width):
    """Outline of a strip of constant width along an open 2D path."""
    p = np.array(path, float)
    d = np.gradient(p, axis=0) if len(p) > 2 else np.repeat([p[1]-p[0]], 2, 0)
    if len(p) > 2:                                       # mitred corners
        e = np.diff(p, axis=0)
        e /= np.linalg.norm(e, axis=1)[:, None]
        d = np.concatenate([e[:1], e[:-1]+e[1:], e[-1:]])
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    k = np.ones(len(p))
    if len(p) > 2:
        k[1:-1] = 1/np.clip((n[1:-1]*np.stack([-e[:-1, 1], e[:-1, 0]], 1)).sum(1), .35, 1)
    w = np.broadcast_to(np.asarray(width, float), (len(p),))*k
    return np.concatenate([p+n*w[:, None]/2, (p-n*w[:, None]/2)[::-1]])


def within(p, poly):
    """Points inside a closed 2D outline."""
    q = np.array(poly, float)
    x, y = p[:, 0][:, None], p[:, 1][:, None]
    a, b = q[None], np.roll(q, -1, 0)[None]
    cross = (a[..., 1] > y) != (b[..., 1] > y)
    with np.errstate(divide='ignore', invalid='ignore'):
        t = (b[..., 0]-a[..., 0])*(y-a[..., 1])/(b[..., 1]-a[..., 1])+a[..., 0]
    return ((cross & (x < t)).sum(1) % 2) == 1


# ---------------------------------------------------------------- hull
class Hull:
    """Polygon mesh with named materials. Regions are sets of faces."""

    def __init__(self, name, verts, faces, mat, bevel=0, angle=14, segments=2, crisp=False, orient=True, skins=None):
        # skins: one material per face, kept through the bevel
        self.name, self.mats, self.crisp = name, [mat], crisp or bevel > 0
        self.bm = bmesh.new()
        vs = [self.bm.verts.new(tuple(map(float, p))) for p in verts]
        for k, f in enumerate(faces):
            f = list(dict.fromkeys(f))
            if len(f) > 2:
                try:
                    face = self.bm.faces.new([vs[i] for i in f])
                except ValueError:
                    continue
                if skins:
                    face.material_index = self.slot(skins[k])
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts[:], dist=2e-5)
        bmesh.ops.dissolve_degenerate(self.bm, edges=self.bm.edges[:], dist=1e-5)
        if orient:
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        self.bm.normal_update()
        if bevel:
            limit = angle*pi/180
            sharp = [e for e in self.bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > limit]
            bmesh.ops.bevel(self.bm, geom=sharp, offset=bevel, segments=segments, profile=.5, affect='EDGES', clamp_overlap=True, material=-1)
            self.bm.normal_update()
        self.shot()

    def shot(self):
        """Freeze the current skin: heights and visibility are read from it."""
        self.tree = BVHTree.FromBMesh(self.bm)
        return self

    def slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def hit(self, view, u, w):
        ray, a, b = (np.array(q, float) for q in VIEWS[view])
        p, n, _, _ = self.tree.ray_cast(Vector(a*u+b*w-ray*20), Vector(ray))
        if p is None:
            p, n, _, _ = self.tree.find_nearest(Vector(a*u+b*w-ray*(-1. if view in ('top', 'bottom') else 0)))
        return np.array(p), np.array(n)

    def on(self, view, path, lift=0):
        """Project a drawn path on the skin."""
        out = []
        for u, w in path:
            p, n = self.hit(view, u, w)
            out.append(p+n*lift)
        return np.array(out)

    def region(self, view, poly, facing=.05, where=None, among=None, hidden=False):
        """Cut the skin along a closed outline and return the faces inside."""
        ray, a, b = (np.array(q, float) for q in VIEWS[view])
        poly = np.array(poly, float)
        lo, hi = poly.min(0), poly.max(0)
        rv = Vector(ray)

        def box(f):
            q = [(v.co.dot(Vector(a)), v.co.dot(Vector(b))) for v in f.verts]
            us, ws = [t[0] for t in q], [t[1] for t in q]
            return min(us), min(ws), max(us), max(ws)

        pool = among if among is not None else self.bm.faces
        near = set()
        for f in pool:
            if not f.is_valid or f.normal.dot(rv) > -facing:
                continue
            if where and not where(f.calc_center_median()):
                continue
            q = box(f)
            if q[0] <= hi[0] and q[2] >= lo[0] and q[1] <= hi[1] and q[3] >= lo[1]:
                near.add(f)
        if not hidden:
            near = {f for f in near if self.seen(f, ray)}
        for p, q in zip(poly, np.roll(poly, -1, 0)):
            d = q-p
            if np.linalg.norm(d) < 1e-7:
                continue
            s0, s1 = np.minimum(p, q)-1e-6, np.maximum(p, q)+1e-6
            n2 = np.array((-d[1], d[0]))/np.linalg.norm(d)
            pick = []
            for f in near:
                t = box(f)
                if t[0] <= s1[0] and t[2] >= s0[0] and t[1] <= s1[1] and t[3] >= s0[1]:
                    e = [n2@(np.array((v.co.dot(Vector(a)), v.co.dot(Vector(b))))-p) for v in f.verts]
                    if min(e) < -1e-6 and max(e) > 1e-6:
                        pick.append(f)
            if not pick:
                continue
            geom = set(pick)
            for f in pick:
                geom.update(f.edges)
                geom.update(f.verts)
            r = bmesh.ops.bisect_plane(self.bm, geom=list(geom), dist=1e-6, plane_co=Vector(a*p[0]+b*p[1]),
                                       plane_no=Vector(a*n2[0]+b*n2[1]))
            near = {f for f in near if f.is_valid} | {g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)}
        near = [f for f in near if f.is_valid]
        if not near:
            raise ValueError(f'{self.name}: empty region in view {view} {lo} {hi}')
        c = np.array([f.calc_center_median() for f in near])
        inside = within(np.stack([c@a, c@b], 1), poly)
        out = [f for f, k in zip(near, inside) if k]
        for f in out:
            f.normal_update()
        if not out:
            raise ValueError(f'{self.name}: nothing inside the outline in view {view} {lo} {hi}')
        return out

    def seen(self, f, ray):
        c = f.calc_center_median()
        far = Vector(ray)
        hit = self.tree.ray_cast(c-far*20, far)[0]
        if hit is None or (hit-c).dot(far) > -.05:
            return True
        return any(((h := self.tree.ray_cast(v.co.lerp(c, .2)-far*20, far)[0]) is None or (h-v.co.lerp(c, .2)).dot(far) > -.05) for v in f.verts)

    def paint(self, faces, mat):
        k = self.slot(mat)
        for f in faces:
            f.material_index = k
        return faces

    def move(self, faces, wall, floor=None, depth=.01, along=None, scale=1., keep=False):
        """Sink a region (or raise it with a negative depth) and close it with walls. Returns the new faces."""
        ids = set(faces)
        k = self.slot(wall)
        verts = {v for f in faces for v in f.verts}
        push = {}
        for v in verts:
            n = sum((f.normal*f.calc_area() for f in v.link_faces if f in ids), Vector())
            push[v] = n.normalized() if along is None else Vector(along).normalized()
        c = sum((v.co for v in verts), Vector())/len(verts)
        new = {v: self.bm.verts.new(c+(v.co-c)*scale-push[v]*depth) for v in verts}
        rim = []
        for f in faces:
            for l in f.loops:
                if sum(g in ids for g in l.edge.link_faces) == 1:
                    rim.append((l.vert, l.link_loop_next.vert))
        made = []
        for f in faces:
            g = self.bm.faces.new([new[v] for v in f.verts])
            g.material_index, g.smooth = f.material_index, True
            made.append(g)
        walls = []
        for p, q in rim:
            g = self.bm.faces.new([p, q, new[q], new[p]])
            g.material_index = k
            walls.append(g)
        bmesh.ops.delete(self.bm, geom=faces, context='FACES')
        for g in made+walls:
            g.normal_update()
        if floor:
            self.paint(made, floor)
        self.walls = walls
        return made

    def dish(self, faces, wall, floor, lip, depth, down=(0, 0, 1)):
        """Sink a region with a depth that changes from point to point: depth(x, y, z) in metres."""
        made = self.move(faces, wall, floor, lip, down)
        d = Vector(down).normalized()
        for v in {v for f in made for v in f.verts}:
            v.co -= d*float(depth(*v.co))
        self.bm.normal_update()
        return made

    def seam(self, view, path, mat, width=.007, depth=.007, **k):
        """Panel gap with real depth along an open path."""
        try:
            faces = self.region(view, band(path, width), **k)
        except ValueError:
            return
        self.move(faces, mat, mat, depth)

    def done(self, sharp=38):
        data = bpy.data.meshes.new(self.name)
        for f in self.bm.faces:
            f.smooth = True
        self.bm.to_mesh(data)
        self.bm.free()
        for m in self.mats:
            data.materials.append(m)
        data.set_sharp_from_angle(angle=sharp*pi/180)
        obj = bpy.data.objects.new(self.name, data)
        bpy.context.collection.objects.link(obj)
        if self.crisp:
            w = obj.modifiers.new('Flat facets', 'WEIGHTED_NORMAL')
            w.keep_sharp, w.weight = True, 80
        return obj


def weld(rows, closed=True, caps=True):
    """Vertices and faces of a loft through rings with the same number of points."""
    r = np.array(rows, float)
    n, m, _ = r.shape
    faces = []
    for i in range(n-1):
        for j in range(m if closed else m-1):
            k = (j+1) % m
            faces.append((i*m+j, i*m+k, (i+1)*m+k, (i+1)*m+j))
    if caps:
        faces += [tuple(range(m-1, -1, -1)), tuple(range((n-1)*m, n*m))]
    return r.reshape(-1, 3), faces


class Skin:
    """Height field over a plan: leading and trailing edges as functions of |y|, top and bottom as functions of (x, |y|)."""

    def __init__(self, plan, mid, top, bottom, nose_r=.10, tail_r=.05, rows=170, cols=100, cut=.12):
        # cut: share of the thickness left at the trailing edge (0 sharp, 1 square)
        self.lead, self.trail = table(plan)
        self.span = max(r[0] for r in plan)
        self.mid, self.top, self.bottom = mid, top, bottom
        self.nose_r, self.tail_r, self.rows, self.cols, self.cut = nose_r, tail_r, rows, cols, cut

    def z(self, x, y, up):
        a, b = self.lead(y), self.trail(y)
        g = 1e-3
        k = 1/np.sqrt(1+((self.lead(y+g)-self.lead(np.maximum(y-g, 0)))/(2*g))**2)
        rn = np.minimum(self.nose_r, .45*(a-b)*k)+1e-6
        rt = np.minimum(self.tail_r(y) if callable(self.tail_r) else self.tail_r, .30*(a-b))+1e-6
        e = np.sqrt(np.clip(1-np.clip(1-(a-x)*k/rn, 0, 1)**2, 0, 1))*(self.cut+(1-self.cut)*np.sqrt(np.clip(1-np.clip(1-(x-b)/rt, 0, 1)**2, 0, 1)))
        m = self.mid(x, y)
        return m+((self.top if up else self.bottom)(x, y)-m)*e

    def waist(self, x):
        """Half width of the plan at a station ahead of the wing tips."""
        y = np.linspace(0, self.span, 500)
        return np.interp(-np.asarray(x, float), -self.lead(y), y)

    def hull(self, name, upper, lower, hem=.45):
        g = np.linspace(0, self.span, 1500)
        w = np.r_[0, np.cumsum(np.hypot(np.diff(g), np.diff(self.lead(g))*.55)+np.hypot(np.diff(g), np.diff(self.trail(g))*.3))]
        ys = np.interp(np.linspace(0, w[-1], self.rows), w, g)
        t = np.linspace(0, 1, self.cols)
        t = .5*t+.5*(.5-.5*np.cos(pi*t))
        t = np.unique(np.r_[t, .001, .003, .007, .012, .018, .993, .998])
        half = []
        for y in ys:
            a, b = float(self.lead(y)), float(self.trail(y))
            x = a+(b-a)*t
            yy = np.full_like(x, y)
            half.append((np.stack([x, yy, self.z(x, yy, True)], 1), np.stack([x, yy, self.z(x, yy, False)], 1)))
        rows = [np.concatenate([(u*(1, -1, 1)), (d*(1, -1, 1))[::-1]]) for u, d in half[:0:-1]]
        rows += [np.concatenate([u, d[::-1]]) for u, d in half]
        v, f = weld(rows)
        h = Hull(name, v, f, upper)
        low = h.slot(lower)
        for q in h.bm.faces:
            c = q.calc_center_median()
            if q.normal.z < 0 or c.x-float(self.trail(abs(c.y))) < .4*(self.tail_r(c.y) if callable(self.tail_r) else self.tail_r) and abs(c.y) > hem:
                q.material_index = low
        return h


def away(points, loop):
    """Distance from points to a closed polyline."""
    a = np.array(loop, float)
    b = np.roll(a, -1, 0)
    out = np.full(len(points), np.inf)
    for p, q in zip(a, b):
        d = q-p
        t = np.clip(((points-p)@d)/max(d@d, 1e-12), 0, 1)
        out = np.minimum(out, np.linalg.norm(points-p-t[:, None]*d, axis=1))
    return out


class Slab:
    """Solid drawn on the plan, with openings: outline and holes in (x, y), heights as functions of (x, y).

    outline: left half, from the nose to the tail on the centre line; holes: loops on the left side.
    top and bottom receive (x, y, d, h): distances to the outline and to the nearest hole.
    rim(x, y) is the height where both skins meet."""

    def __init__(self, outline, holes, rim, top, bottom, step=.045, edge=(.004, .012, .028, .055, .09)):
        half = np.array(outline, float)
        self.loop = np.concatenate([half, half[-2:0:-1]*(1, -1)]) if abs(half[-1, 1]) < 1e-6 else half
        self.holes = [np.array(h, float) for h in holes]+[np.array(h, float)[::-1]*(1, -1) for h in holes]
        self.rim, self.top, self.bottom, self.step, self.edge = rim, top, bottom, step, edge

    def hull(self, name, upper, lower):
        from mathutils.geometry import delaunay_2d_cdt
        loops = [self.loop]+self.holes
        lo, hi = self.loop.min(0), self.loop.max(0)
        gx, gy = np.arange(lo[0], hi[0], self.step), np.arange(0, hi[1], self.step*.9)
        gy = np.r_[-gy[:0:-1], gy]
        grid = np.array([(x+(self.step/2 if j % 2 else 0), y) for j, y in enumerate(gy) for x in gx])
        extra = []
        for l in loops:                                      # rows that follow every edge
            n = np.roll(l, -1, 0)-np.roll(l, 1, 0)
            n = np.stack([-n[:, 1], n[:, 0]], 1)/np.linalg.norm(n, axis=1)[:, None]
            for d in self.edge:
                for s in (1, -1):
                    p = l+n*d*s
                    extra.append(p[away(p, l) > d*.93])
        extra = np.concatenate(extra)
        near = np.min([away(grid, l) for l in loops], 0)
        pts = np.concatenate([grid[near > self.edge[-1]+self.step*.4], extra])
        ok = within(pts, self.loop)
        for h in self.holes:
            ok &= ~within(pts, h)
        ok &= np.min([away(pts, l) for l in loops], 0) > self.edge[0]*.8
        pts = pts[ok]
        ring, edges, k = [], [], 0
        for l in loops:
            ring += list(l)
            edges += [(k+i, k+(i+1) % len(l)) for i in range(len(l))]
            k += len(l)
        co, _, faces, *_ = delaunay_2d_cdt([Vector(p) for p in ring]+[Vector(p) for p in pts], edges, [], 0, 1e-6)
        co = np.array([tuple(c) for c in co])
        mid = np.array([co[list(f)].mean(0) for f in faces])
        ok = within(mid, self.loop)
        for h in self.holes:
            ok &= ~within(mid, h)
        faces = [f for f, q in zip(faces, ok) if q]
        x, y = co[:, 0], np.abs(co[:, 1])
        d = away(co, self.loop)
        h = np.min([away(co, q) for q in self.holes], 0) if self.holes else np.full(len(co), 9.)
        m = self.rim(x, y)
        border = np.minimum(d, h) < 1e-5
        up = np.where(border, m, np.maximum(self.top(x, y, d, h), m+1e-4))
        dn = np.where(border, m, np.minimum(self.bottom(x, y, d, h), m-1e-4))
        n = len(co)
        index = np.where(border, np.arange(n), np.arange(n)+n)
        v = np.concatenate([np.c_[co, up], np.c_[co, dn]])
        turn = lambda f: (co[f[1]][0]-co[f[0]][0])*(co[f[2]][1]-co[f[0]][1])-(co[f[1]][1]-co[f[0]][1])*(co[f[2]][0]-co[f[0]][0])
        faces = [list(f) if turn(f) > 0 else list(f)[::-1] for f in faces]
        F = [tuple(f) for f in faces]+[tuple(index[i] for i in f[::-1]) for f in faces]
        return Hull(name, v, F, upper, orient=False, skins=[upper]*len(faces)+[lower]*len(faces))

    def trim(self, hull, mat, width, where=lambda c: True):
        """Strip of constant width along the outline. Use one of the edge rows as width for a clean border."""
        faces = [f for f in hull.bm.faces if where(f.calc_center_median()) and (f.normal.z > 0 or width < .08)]
        c = np.array([tuple(f.calc_center_median())[:2] for f in faces])
        d = away(c, self.loop)
        hull.paint([f for f, q in zip(faces, d) if q < width], mat)


def round_edge(d, r, p=2.):
    """0 at the edge, 1 from r inwards, with a round nose."""
    return (1-np.clip(1-np.asarray(d)/r, 0, 1)**p)**(1/p)


def dome(name, centre, size, mat, n=32):
    """Half ellipsoid with a flat base."""
    a = np.linspace(0, pi/2, 9)
    prof = [(size[2]*sin(q), max(cos(q), .002)) for q in a]
    c = np.array(centre, float)
    t = np.linspace(0, 2*pi, n, endpoint=False)
    rows = [np.stack([c[0]+size[0]*k*np.cos(t), c[1]+size[1]*k*np.sin(t), np.full(n, c[2]+h)], 1) for h, k in prof]
    v, f = weld(rows)
    return Hull(name, v, f, mat).done(40)


def foil(name, sections, mat, sharp=False, steps=26, points=30, bevel=.010, round_tip=True, power=.62, angle=16):
    """Wing or fin through sections (leading point, trailing point, thickness). sharp gives a faceted blade."""
    le = np.array([s[0] for s in sections], float)
    te = np.array([s[1] for s in sections], float)
    th = np.array([s[2] for s in sections], float)
    c = (le+te)/2
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    if not sharp:
        k = np.linspace(0, u[-1], steps*(len(sections)-1)+1)
        f = lambda q: np.stack([pchip(np.stack([u, q[:, i]], 1))(k) for i in range(3)], 1)
        le, te, th = f(le), f(te), pchip(np.stack([u, th], 1))(k)
    c = (le+te)/2
    d = np.gradient(c, axis=0) if len(c) > 2 else np.repeat([c[1]-c[0]], 2, 0)
    rings = []
    for i in range(len(le)):
        n = np.cross(te[i]-le[i], d[i])
        n /= np.linalg.norm(n)
        if sharp:
            prof = [(0, 0), (.16, .72), (.42, 1), (.74, .66), (1, .10), (1, -.10), (.74, -.66), (.42, -1), (.16, -.72)]
        else:
            a = np.linspace(0, pi, points)
            t = .5-.5*np.cos(a)
            h = np.sin(pi*t**power)**.72*(1-t*.35)
            h[-1] = .03
            prof = [(p, q) for p, q in zip(t, h)]+[(p, -q) for p, q in list(zip(t, h))[:0:-1]]
        rings.append([le[i]+(te[i]-le[i])*p+n*q*th[i]/2 for p, q in prof])
    if round_tip and not sharp:
        r = np.array(rings[-1])
        m, out = r.mean(0), d[-1]/np.linalg.norm(d[-1])
        for s, e in ((.93, .25), (.75, .42), (.45, .5)):
            rings.append(m+(r-m)*s+out*th[-1]*e)
    v, f = weld(rings)
    return Hull(name, v, f, mat, bevel if sharp else 0, angle)


def ring_shape(n=64, square=None, corner=.25):
    """Unit outline: circle, or rectangle with chamfered corners when square = (half width, half height)."""
    if square is None:
        a = np.linspace(0, 2*pi, n, endpoint=False)
        return np.stack([np.cos(a), np.sin(a)], 1)
    w, h = square
    c = corner*min(w, h)
    return np.array([(w, -h+c), (w, h-c), (w-c, h), (-w+c, h), (-w, h-c), (-w, -h+c), (-w+c, -h), (w-c, -h)])


def turned(name, centre, axis, profile, mat, shape=None, up=(0, 0, 1), closed_ends=False, crisp=False):
    """Piece lofted along an axis. profile: (distance, scale[, vertical scale]); shape: outline in the section."""
    o, x = np.array(centre, float), np.array(axis, float)
    x /= np.linalg.norm(x)
    y = np.cross(np.array(up, float), x)
    y /= np.linalg.norm(y)
    z = np.cross(x, y)
    s = ring_shape() if shape is None else shape
    rings = [o+x*d+np.outer(s[:, 0]*k[0], y)+np.outer(s[:, 1]*(k[1] if len(k) > 1 else k[0]), z) for d, *k in profile]
    v, f = weld(rings, True, closed_ends)
    h = Hull(name, v, f, mat, crisp=crisp or shape is not None, orient=True)
    return h.done(32)


def nozzle(name, centre, r, M, axis=(-1, 0, 0), length=.30, collar=None, glow=None, vanes=20, tilt=.94):
    """Round jet nozzle with collar, dark throat, turbine face and optional glow."""
    c = np.array(centre, float)
    ax = np.array(axis, float)/np.linalg.norm(axis)
    if collar:
        turned(name+' collar', c, ax, ((-length*.55, r*1.00), (-length*.12, r*1.13), (length*.16, r*1.16), (length*.30, r*1.15), (length*.34, r*1.09), (length*.34, r*.98)), collar)
    turned(name+' shell', c, ax, ((0, r*.99), (length*.33, r*1.03), (length*.42, r*1.035), (length*.44, r*1.012), (length*.50, r*1.012), (length*.52, r*1.03),
                                  (length*.90, r*tilt*1.02), (length, r*tilt*.985), (length*1.005, r*tilt*.94), (length*.96, r*tilt*.905),
                                  (length*.40, r*.86), (-length*.1, r*.80)), M['titanium'])
    turned(name+' heat ring', c, ax, ((length*.955, r*tilt*.907), (length*.80, r*tilt*.915), (length*.74, r*tilt*.90)), M['brass'])
    turned(name+' face', c, ax, ((length*.06, r*.84), (length*.02, r*.50), (length*.02, .001)), glow or M['duct'])
    turned(name+' cone', c, ax, ((0, r*.30), (length*.18, r*.26), (length*.42, r*.12), (length*.50, .002)), M['titanium'] if not glow else glow)
    y = np.cross((0, 0, 1.), ax)
    y /= np.linalg.norm(y)
    z = np.cross(ax, y)
    blades = []
    for a in np.linspace(0, 2*pi, vanes, endpoint=False):
        for k, t, d in ((.28, .06, .14), (.80, .26, .14), (.80, .15, .05), (.28, -.06, .05)):
            blades.append(c+ax*length*d+(y*cos(a+t)+z*sin(a+t))*r*k)
    mesh(name+' vanes', [tuple(p) for p in blades], [tuple(range(i, i+4)) for i in range(0, len(blades), 4)], M['titanium'], smooth=False)
    jet(c+ax*length, (r*tilt, r*tilt), ax)


def pipe(name, centre, r, M, length=.30, axis=(-1, 0, 0), taper=.95, wall=.13, shell=None, glow=None, bands=(), rings=0, shape=None, squash=1., throat=None):
    """Plain exhaust: one smooth barrel with a rounded lip and a deep dark throat.
    bands: distances with a groove; rings: concentric rims inside a lit throat; shape: outline for polygonal exhausts."""
    c, ax = np.array(centre, float), np.array(axis, float)/np.linalg.norm(axis)
    k = lambda d: r*(1-(1-taper)*max(0, d)/length)
    body = [(-.16, r*.96), (0, r)]
    for b in sorted(bands):
        body += [(b-.007, k(b)), (b-.005, k(b)-.007), (b+.005, k(b)-.007), (b+.007, k(b))]
    tip = k(length)
    body += [(length-.022, k(length-.022)), (length-.006, tip*.992), (length, tip*.965), (length, tip*(1-wall)+.008), (length-.010, tip*(1-wall)),
             (length*.45, tip*(1-wall)*.95), (.02, tip*(1-wall)*.86)]
    fix = lambda rows: [(d, q, q*squash) for d, q in rows]
    turned(name+' barrel', c, ax, fix(body), shell or M['titanium'], shape=shape)
    turned(name+' throat', c, ax, fix(((length*.62, tip*(1-wall)*.985), (.03, tip*(1-wall)*.84), (.03, .001))), throat or M['duct'], shape=shape)
    if glow:
        turned(name+' core', c, ax, fix(((length*.40, tip*.50), (length*.44, tip*.44), (length*.44, .001))), glow, shape=shape)
        for i in range(rings):
            q = tip*(1-wall)*(.92-.40*i/max(rings, 1))
            turned(f'{name} rim {i+1}', c, ax, fix(((length*.50, q*.93), (length*.60, q), (length*.60, q*.955), (length*.50, q*.90))), glow if i % 2 == 0 else M['brass'], shape=shape)
    wide, tall = np.abs(np.array(shape)).max(0) if shape is not None else (1, 1)
    jet(c+ax*length, (tip*wide, tip*tall*squash), ax)


def trace(hull, name, view, outline, wire, mat, lift=.004, closed=True, step=.02):
    """Lamp or trim drawn on the skin along an outline seen in one view."""
    p = np.array(outline, float)
    q = np.roll(p, -1, 0) if closed else p[1:]
    path = np.concatenate([np.linspace(a, b, max(2, int(np.linalg.norm(b-a)/step)+1), endpoint=False) for a, b in zip(p, q)]+([] if closed else [p[-1:]]))
    line(name, [tuple(v) for v in hull.on(view, path, lift)], wire, mat, closed=closed)


def canopy(hull, stations, M, name='Armored canopy', lift=.012, seal=.011, power=2.,  facets=None, rows=110, flat=0):
    """Opaque glass over the deck. stations: (x, half width, height over the deck)."""
    width, rise = (fair([(r[0], r[i]) for r in sorted(stations)], 0 if facets else .13) for i in (1, 2))
    xs = np.linspace(min(s[0] for s in stations), max(s[0] for s in stations), rows)
    if facets:
        xs = np.array(sorted(s[0] for s in stations))
    ts = np.linspace(-1, 1, 49) if not facets else np.array(facets)
    ring, rim = [], [[], []]
    for x in xs:
        w, h = max(float(width(x)), .002), float(rise(x))
        row = []
        # the glass rests on both rims and ignores ridges of the deck hidden under it
        edge = (hull.hit('top', x, w)[0][2]+hull.hit('top', x, -w)[0][2])/2
        crown = max(hull.hit('top', x, 0)[0][2]-edge, 0)
        for t in ts:
            z = edge+crown*(1-t*t)
            if facets:
                k = np.interp(abs(t), (0, .42, .80, 1), (1, .97, .58, 0))
            else:
                k = max(0., 1-abs(t)**power)**(1/power)
            row.append((x, t*w, z+lift+h*k))
        ring.append(row)
        rim[0].append((x, -w, hull.hit('top', x, -w)[0][2]+.006))
        rim[1].append((x, w, hull.hit('top', x, w)[0][2]+.006))
    if not facets:                                       # clean reflections: no ripples taken from the deck
        ring = np.array(ring)
        offsets = np.arange(-16, 17)
        weights = np.exp(-.5*(offsets/4)**2)
        weights /= weights.sum()
        padded = np.pad(ring[..., 2], ((16, 16), (0, 0)), mode='edge')
        soft = np.stack([np.convolve(column, weights, mode='valid') for column in padded.T], axis=1)
        fade = np.clip(np.minimum(np.arange(len(xs)), np.arange(len(xs))[::-1])/14, 0, 1)[:, None]
        ring[..., 2] += (soft-ring[..., 2])*fade
    v, f = weld(ring, False, False)
    h = Hull(name, v, f, M['glass'], .010 if facets else 0, 10, orient=False)
    if sum(q.normal.z*q.calc_area() for q in h.bm.faces) < 0:
        bmesh.ops.reverse_faces(h.bm, faces=h.bm.faces[:])
        h.bm.normal_update()
    h.shot()
    if seal:
        line(name+' seal', rim[1]+rim[0][::-1], seal, M['rubber'], closed=True)
    return h


def glow_ring(name, centre, r, mat, axis=(-1, 0, 0), wire=.012, dark=None):
    c, x = np.array(centre, float), np.array(axis, float)/np.linalg.norm(axis)
    y = np.cross(x, (0, 0, 1.) if abs(x[2]) < .9 else (0, 1., 0))
    y /= np.linalg.norm(y)
    z = np.cross(x, y)
    pts = [tuple(c+(y*cos(a)+z*sin(a))*r) for a in np.linspace(0, 2*pi, 40, endpoint=False)]
    line(name, pts, wire, mat, closed=True)
    if dark:
        line(name+' seat', [tuple(np.array(p)-x*wire*.7) for p in pts], wire*1.9, dark, closed=True)


# ---------------------------------------------------------------- materials
JETS = []       # outlets and rotors that the game animates, filled by nozzle, pipe and fan
FANS = []


def jet(at, half, axis=(-1, 0, 0)):
    """Registers an outlet: centre of the opening and half its width and height."""
    JETS.append(dict(at=[round(float(q), 3) for q in at], axis=[round(float(q), 3) for q in axis], half=[round(float(q), 3) for q in half]))


def flatten(k, base=.64):
    """Shrinks the whole aircraft in height from its belly, with its outlets and rotors."""
    for o in bpy.context.scene.objects:
        o.scale.z = k
        o.location.z = base*(1-k)
    for q in JETS+FANS:
        q['at'][2] = round(base+(q['at'][2]-base)*k, 3)
    for q in JETS:
        q['half'][1] = round(q['half'][1]*k, 3)


def shader(mat):
    return mat.node_tree.nodes.get('Principled BSDF').inputs


def flake(mat, size=900, amount=.05):
    """Fine metallic grain in the roughness and a slow panel ripple."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    c = nodes.new('ShaderNodeTexCoord')
    g = nodes.new('ShaderNodeTexNoise')
    g.inputs['Scale'].default_value = size
    r = nodes.new('ShaderNodeMapRange')
    base = shader(mat)['Roughness'].default_value
    r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = base-amount, base+amount
    links.new(c.outputs['Object'], g.inputs['Vector'])
    links.new(g.outputs['Fac'], r.inputs['Value'])
    links.new(r.outputs['Result'], shader(mat)['Roughness'])
    w = nodes.new('ShaderNodeTexNoise')
    w.inputs['Scale'].default_value = 2.1
    b = nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .05, .02
    links.new(c.outputs['Object'], w.inputs['Vector'])
    links.new(w.outputs['Fac'], b.inputs['Height'])
    links.new(b.outputs['Normal'], shader(mat)['Normal'])
    return mat


def fade(name, rgb, dark, start, end, axis=0, metal=.7, rough=.32):
    """Paint that sinks into shadow between two stations: the ramp of a scoop."""
    mat = material(name, rgb, rough, metal, .3)
    n, l = mat.node_tree.nodes, mat.node_tree.links
    co, sep, m, mix = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeMapRange'), n.new('ShaderNodeMixRGB')
    m.inputs['From Min'].default_value, m.inputs['From Max'].default_value = start, end
    mix.inputs['Color1'].default_value, mix.inputs['Color2'].default_value = (*rgb, 1), (*dark, 1)
    l.new(co.outputs['Object'], sep.inputs[0])
    l.new(sep.outputs[axis], m.inputs['Value'])
    l.new(m.outputs[0], mix.inputs['Fac'])
    l.new(mix.outputs[0], shader(mat)['Base Color'])
    return mat


def palette(name, rgb, metal=.72, rough=.30, coat=.9):
    from kit import weave
    M = dict(
        paint=flake(material(name, rgb, rough, metal, coat)),
        carbon=weave(material('Graphite carbon | sealed weave', (.012, .014, .017), .42, .07, .25), size=.0055, low=.008, high=.016),
        graphite=flake(material('Graphite | satin panel', (.030, .033, .040), .40, .55, .22), amount=.04),
        dark=material('Shadow gap | black composite', (.010, .011, .013), .55, .2),
        seam=material('Panel seal | smoked black', (.012, .013, .016), .55, .2),
        duct=material('Aero duct | black interior', (.004, .005, .006), .62, .1),
        rubber=material('Canopy seal', (.008, .010, .013), .45),
        titanium=material('Exhaust | dark titanium', (.27, .245, .215), .26, .95),
        steel=material('Machined steel', (.46, .47, .49), .24, .95),
        brass=material('Heat ring | tempered brass', (.60, .37, .15), .27, .92),
        glass=material('Canopy | opaque armored glass', (.012, .017, .026), .07, .25, .6),
        white=material('LED lamp | white', (.95, .97, 1), .3, emission=7),
        red=material('Red | tail light', (1, .012, .006), .3, emission=1.7),
    )
    shader(M['glass'])['Coat Roughness'].default_value = .085
    shader(M['glass'])['Roughness'].default_value = .12
    shader(M['paint'])['Coat Roughness'].default_value = .06
    return M


def lamp(name, rgb, power):
    return material(name, rgb, .3, emission=power)


# ---------------------------------------------------------------- scene
def look(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z', 'Y').to_euler()


def camera(name, at, target, lens=60, ortho=None):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = at
    look(obj, target)
    data.lens = lens
    if ortho:
        data.type, data.ortho_scale = 'ORTHO', ortho
    return obj


def softbox(name, at, target, power, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape, data.size, data.size_y = 'RECTANGLE', *size
    data.energy, data.color = power, color
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = at
    look(obj, target)
    return obj


def bounds(objects):
    bpy.context.view_layer.update()
    p = np.concatenate([np.array([o.matrix_world@v.co for v in o.data.vertices]) for o in objects if o.type == 'MESH' and len(o.data.vertices)])
    return p.min(0), p.max(0)


def frame_high_camera(obj, mid, reach):
    direction = np.array((.80, -.62, 1.05))
    obj.location = tuple(mid+direction/np.linalg.norm(direction)*reach*1.62*1.32)
    look(obj, mid-np.array((0, 0, .10)))


def studio(scene, objects):
    lo, hi = bounds(objects)
    mid, size = (lo+hi)/2, hi-lo
    reach = float(np.linalg.norm(size[:2]))
    z0 = float(lo[2])-.38
    ground = material('Studio | graphite sweep', (.060, .064, .072), .42)
    floor = mesh('Studio floor', [(-90, -90, z0), (90, -90, z0), (90, 90, z0), (-90, 90, z0)], [(0, 1, 2, 3)], ground, smooth=False)
    scene.world = bpy.data.worlds.new('Studio world')
    scene.world.use_nodes = True
    nodes, links = scene.world.node_tree.nodes, scene.world.node_tree.links
    bg = nodes.get('Background')
    co, sep, ramp = nodes.new('ShaderNodeTexCoord'), nodes.new('ShaderNodeSeparateXYZ'), nodes.new('ShaderNodeValToRGB')
    links.new(co.outputs['Generated'], sep.inputs[0])
    links.new(sep.outputs['Z'], ramp.inputs[0])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (.055, .06, .07, 1), (.30, .34, .41, 1)
    ramp.color_ramp.elements[0].position = .06
    links.new(ramp.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = .8
    aim = tuple(mid)
    lit = bpy.data.collections.new('Lit only | aircraft')
    for o in objects:
        lit.objects.link(o)
    softbox('Key | overhead bank', (2.6, -2.2, 9.0), aim, 930, (7.0, 4.2), (1, .98, .95))
    for args in (('Edge | overhead line', (0, 2.2, 5.2), aim, 140, (8.5, 1.1), (1, 1, 1)),
                 ('Strip | left flank', (1.0, 7.5, 2.9), aim, 420, (9, 1.65), (.90, .95, 1)),
                 ('Strip | right flank', (0, -8.0, 2.6), aim, 350, (9, 1.5), (1, .95, .88)),
                 ('Rim | tail', (-8, 1.0, 3.4), aim, 520, (6, 1.0), (.92, .96, 1)),
                 ('Fill | nose', (9.0, 2.5, 2.2), aim, 240, (4.0, .9))):
        softbox(*args).light_linking.receiver_collection = lit
    K = reach/9*1.62
    f = lambda d, k: tuple(mid+np.array(d)/np.linalg.norm(d)*9*k)
    low = tuple(mid-np.array((0, 0, .10)))
    cams = dict(
        hero=camera('01 Hero | front three-quarter', f((1, .80, .50), K), low, 62),
        rear34=camera('02 Rear three-quarter', f((-1, .80, .46), K*1.075), low, 62),
        high=camera('03 High three-quarter', f((.80, -.62, 1.05), K), low, 62),
        tail=camera('08 Detail | tail', tuple(mid+np.array((-size[0]*.5-2.3, 2.1, 1.55))), (float(lo[0])+size[0]*.17, .1, float(mid[2])), 58),
        nose=camera('09 Detail | nose', tuple(mid+np.array((size[0]*.5+1.9, 2.3, 1.35))), (float(hi[0])-size[0]*.24, .1, float(mid[2])), 58),
        top=camera('04 Plan', (mid[0], mid[1], 14), mid, ortho=1), side=camera('05 Profile', (mid[0], 14, mid[2]), mid, ortho=1),
        front=camera('06 Front', (14, mid[1], mid[2]), mid, ortho=1), rear=camera('07 Rear', (-14, mid[1], mid[2]), mid, ortho=1),
    )
    frame_high_camera(cams['high'], mid, reach)
    cams['top'].rotation_euler = (0, 0, pi)
    cams['top'].data.ortho_scale = max(size[0], size[1]*1.56)*1.10
    cams['side'].data.ortho_scale = max(size[0], size[2]*1.56)*1.10
    cams['front'].data.ortho_scale = cams['rear'].data.ortho_scale = max(size[1], size[2]*1.56)*1.10
    scene.camera = cams['hero']
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    c.samples, c.use_denoising, c.max_bounces, c.glossy_bounces, c.use_adaptive_sampling = 32, True, 6, 5, True
    c.sample_clamp_indirect = 6
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .35
    scene.render.image_settings.file_format = 'PNG'
    return cams, floor


def sheet_views(scene, floor, model, folder, width, profile=None):
    """Orthographic views framed like the panels of the blueprint, on a transparent background."""
    from blueprint import FRAMES, panels, to_metres
    M, _ = to_metres(model)
    boxes = FRAMES[model][2:]
    size = (max(b[0]+b[2] for b in boxes)+40, max(b[1]+b[3] for b in boxes)+40)
    size = SHEET.get(model, size)
    r = scene.render
    keep = scene.world, scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure
    r.film_transparent, floor.hide_render = True, True
    lights = [o for o in scene.objects if o.type == 'LIGHT']
    for o in lights:
        o.hide_render = True
    # Drawing light: tied to the viewer. Faces towards it read mid tone, upper slopes catch a bright band
    # and the edges that turn away go dark, as in the blueprints.
    world = bpy.data.worlds.new('Drawing light')
    world.use_nodes = True
    n, l = world.node_tree.nodes, world.node_tree.links
    co, ramp = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeValToRGB')
    dots = [n.new('ShaderNodeVectorMath') for _ in range(2)]
    for d in dots:
        d.operation = 'DOT_PRODUCT'
        l.new(co.outputs['Generated'], d.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0, (.03, .03, .035, 1)
    e[1].position, e[1].color = 1, (.34, .34, .355, 1)
    for at, k in ((.42, .07), (.60, .22), (.70, 1.5), (.80, 1.5), (.89, .42)):
        e.new(at).color = (k, k, k*1.02, 1)
    half, tint, mul = n.new('ShaderNodeMapRange'), n.new('ShaderNodeMapRange'), n.new('ShaderNodeMath')
    half.inputs['From Min'].default_value = -1
    tint.inputs['From Min'].default_value, tint.inputs['To Min'].default_value, tint.inputs['To Max'].default_value = -.5, .25, 1.15
    mul.operation = 'MULTIPLY'
    l.new(dots[0].outputs['Value'], half.inputs['Value'])
    l.new(half.outputs[0], ramp.inputs[0])
    l.new(dots[1].outputs['Value'], tint.inputs['Value'])
    l.new(tint.outputs[0], mul.inputs[0])
    mul.inputs[1].default_value = 2.0
    l.new(mul.outputs[0], n['Background'].inputs['Strength'])
    # light from the sky for the decks seen edge-on in profile, front and rear
    sky, sep, add = n.new('ShaderNodeMapRange'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeMixRGB')
    l.new(co.outputs['Generated'], sep.inputs[0])
    l.new(sep.outputs['Z'], sky.inputs['Value'])
    sky.inputs['From Min'].default_value = .15
    add.blend_type = 'ADD'
    add.inputs['Color2'].default_value = (.50, .50, .51, 1)
    l.new(sky.outputs[0], add.inputs['Fac'])
    l.new(ramp.outputs[0], add.inputs['Color1'])
    l.new(add.outputs[0], n['Background'].inputs['Color'])
    scene.world = world
    scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = 'Standard', 'None', -.05
    out = {'top': (0, 0, -1), 'side': (0, -1, 0), 'front': (-1, 0, 0), 'rear': (1, 0, 0)}
    axes = {'top': (0, 1), 'side': (0, 2), 'front': (1, 2), 'rear': (1, 2)}
    for v, (x0, y0, x1, y1) in panels(size, model).items():
        A = M[v]
        c2 = A@np.array(((x0+x1)/2, (y0+y1)/2, 1))
        right3, up3, at = np.zeros(3), np.zeros(3), np.zeros(3)
        i, j = axes[v]
        right3[i], right3[j] = A[0, 0], A[1, 0]
        up3[i], up3[j] = -A[0, 1], -A[1, 1]
        at[i], at[j] = c2
        q = np.linalg.norm(right3)
        ray = np.array(out[v], float)
        cam = camera('Sheet | '+v, tuple(at-ray*20), tuple(at), ortho=q*max(x1-x0, y1-y0))
        R = np.stack([right3/q, up3/np.linalg.norm(up3), -ray], 1)
        turn = (profile or {}).get(v)
        if turn:
            R, at = tilt(v, turn, c2, at)
            cam.location = tuple(at+R[:, 2]*20)
            cam.data.ortho_scale *= turn.get('zoom', 1)
        from mathutils import Matrix
        cam.rotation_euler = Matrix(R.tolist()).to_euler()
        dots[0].inputs[1].default_value = tuple(R[:, 2])
        sky.inputs['To Max'].default_value = 0 if v == 'top' else 1
        dots[1].inputs[1].default_value = tuple(R[:, 1]*.9-R[:, 0]*.3)
        scene.camera = cam
        k = width/size[0]*1.0
        r.resolution_x, r.resolution_y = round((x1-x0)*k), round((y1-y0)*k)
        r.image_settings.color_mode = 'RGBA'
        r.filepath = str((folder/f'sheet_{v}.png').resolve())
        bpy.ops.render.render(write_still=True)
    for o in lights:
        o.hide_render = False
    scene.world, scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = keep
    r.film_transparent, floor.hide_render = False, False
    r.image_settings.color_mode = 'RGB'


SHEET = {'720s-2017': (1536, 1024), '458-italia-2010': (1536, 1024), '488-gtb-2015': (1536, 1024), '750s-2023': (1672, 941),
         'mustang-dark-horse-sc-2026': (1536, 1024), 'camaro-zl1-1le-2018': (1536, 1024), 'charger-srt-hellcat-redeye-2023': (1448, 1086),
         'challenger-srt-demon-170-2023': (1536, 1024), 'seal-2022': (1672, 941), 'yangwang-u9-2024': (1536, 1024)}


def tilt(view, turn, centre, at):
    """Camera of a drawing made at an angle. pitch: seen from above; yaw: profile seen from ahead, in degrees.
    pin: a model point and the place it has in the drawing, in that view's metres."""
    a, b = turn.get('yaw', 0)*pi/180, turn.get('pitch', 0)*pi/180
    flat = {'side': (sin(a), cos(a)), 'front': (cos(a), sin(a)), 'rear': (-cos(a), sin(a))}[view]
    back = np.array((flat[0]*cos(b), flat[1]*cos(b), sin(b)))
    right = np.cross((0, 0, 1), back)
    right /= np.linalg.norm(right)
    up = np.cross(back, right)
    if 'pin' in turn:
        point, place = turn['pin']
        z = turn.get('zoom', 1)
        sign = {'side': -1, 'front': 1, 'rear': -1}[view]
        at = np.array(point, float)-right*(place[0]-centre[0])*sign*z-up*(place[1]-centre[1])*z
    return np.stack([right, up, back], 1), np.array(at, float)


def collect(name, objects):
    group = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(group)
    for o in objects:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        group.objects.link(o)
    return group


def run(title, folder, filename, build, pilot, tips=(), profile=None):
    """Command line shared by every aircraft generator. profile: cameras of the drawings made at an angle, see tilt."""
    cli = argparse.ArgumentParser(description=title)
    cli.add_argument('--blend', type=Path)
    cli.add_argument('--renders', type=Path)
    cli.add_argument('--views', nargs='+', default=['hero'])
    cli.add_argument('--size', type=int, default=1000)
    cli.add_argument('--samples', type=int, default=32)
    cli.add_argument('--outline', type=Path, help='saves the model triangles as .npy to compare silhouettes with the blueprint')
    a = cli.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:] if not sys.argv[0].endswith('blender') else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    JETS.clear()
    FANS.clear()
    build()
    parts = list(scene.objects)
    model = collect(f'01 | {title} Aircraft', parts)
    root = bpy.data.objects.new(f'{title} | aircraft root', None)
    model.objects.link(root)
    root.empty_display_size = .22
    for o in parts:
        o.parent = root
    root['jets'], root['fans'] = json.dumps(JETS), json.dumps(FANS)
    root['tips'] = json.dumps([list(map(float, t)) for t in tips])
    anchor = bpy.data.objects.new('Pilot anchor | align to road model', None)
    model.objects.link(anchor)
    anchor.parent, anchor.location, anchor.empty_display_size = root, pilot, .105
    before = set(scene.objects)
    cams, floor = studio(scene, parts)
    collect('02 | Review studio', [o for o in scene.objects if o not in before])
    lo, hi = bounds(parts)
    print(f'{title}: {len(parts)} parts, {sum(len(o.data.polygons) for o in parts if o.type == "MESH")} faces, size {np.round(hi-lo, 2)}, jets {len(JETS)}')
    scene.cycles.samples = a.samples
    blend = a.blend or (Path(os.environ['SPRINT_HEAVY'])/'assets/vehicles'/folder/'concepts/flight'/filename if os.environ.get('SPRINT_HEAVY') else None)
    if blend:
        blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(blend.resolve()), compress=True)
    if a.outline:
        dg = bpy.context.evaluated_depsgraph_get()
        tri = []
        for o in parts:
            e = o.evaluated_get(dg)
            m = e.to_mesh()
            m.calc_loop_triangles()
            co = np.array([e.matrix_world@v.co for v in m.vertices])
            if len(m.loop_triangles):
                tri.append(co[np.array([t.vertices[:] for t in m.loop_triangles])])
            e.to_mesh_clear()
        np.save(a.outline, np.concatenate(tri).astype('f4'))
    if a.renders:
        a.renders.mkdir(parents=True, exist_ok=True)
        flat = {'top': .82, 'side': .5, 'front': .5, 'rear': .5}
        if 'sheet' in a.views:
            sheet_views(scene, floor, Path(folder).name, a.renders, a.size, profile)
        for m in bpy.data.materials:                      # coloured lamps keep their hue under the studio lights
            if m.name != 'Studio | graphite sweep' and m.node_tree and shader(m)['Emission Strength'].default_value > 0:
                rgb = shader(m)['Emission Color'].default_value[:3]
                if max(rgb)-min(rgb) > .5:
                    shader(m)['Emission Strength'].default_value *= .42
        for v in a.views:
            if v == 'sheet':
                continue
            scene.camera = cams[v]
            floor.hide_render = v in flat
            scene.render.resolution_x, scene.render.resolution_y = a.size, round(a.size*flat.get(v, .5625))
            scene.render.filepath = str((a.renders/(v+'.png')).resolve())
            bpy.ops.render.render(write_still=True)
