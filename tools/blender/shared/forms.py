"""Shapes shared by the cars traced on photographs: pressed edges, sunken regions, soft paths and brick grilles. Metres."""
import numpy as np
from mathutils import Vector

from kit import SIDES, Shell, axes, mesh, outline, seen, seq, soften, spline
from loft import smooth


def flow(half, corners=()):
    """Half outline from above with smooth runs between the given corner points, mirrored."""
    cuts = [0, *corners, len(half)-1]
    runs = [spline(half[a:b+1], .006) if b-a > 1 else np.array(half[a:b+1], float) for a, b in zip(cuts, cuts[1:])]
    p = np.concatenate([runs[0]]+[r[1:] for r in runs[1:]])
    return np.concatenate([p, p[-2:0:-1]*(1, -1)])


def look(points, view, reach=.010, step=.004):
    return soften(seen(points, view), reach, step)


def press(skin, edges):
    """Raise creases: two flat faces that meet in a sharp edge along each path. Crossing edges do not add up."""
    total = np.zeros(len(skin.v))
    for path, height, reach in edges:
        for s in SIDES:
            p = spline(np.array(path, float)*(1, s, 1), .006)
            p = np.array([np.array(skin.tree.find_nearest(Vector(q))[0]) for q in p])
            near = np.flatnonzero(((skin.v > p.min(0)-reach) & (skin.v < p.max(0)+reach)).all(1))
            near = near[skin.v[near][:, 1]*s > (-1e-6 if s > 0 else 1e-6)]
            a, d = p[:-1], np.diff(p, axis=0)
            w = skin.v[near][:, None]-a[None]
            k = np.clip((w*d).sum(2)/np.maximum((d*d).sum(1), 1e-12), 0, 1)
            gap = np.linalg.norm(w-k[..., None]*d, axis=2)
            best = gap.argmin(1)
            along = (best+k[np.arange(len(near)), best])/len(a)
            gap = gap.min(1)
            ends = np.ones(len(near))
            for e, q in ((along, p[0]), (1-along, p[-1])):
                if abs(q[1]) > .01:                    # fade out except at the centre line
                    ends *= smooth(0, .12, e)*.999+.001
            u = np.clip(1-gap/reach, 0, 1)
            total[near] = np.maximum(total[near], height*np.where(u > .4, u-.2, u*u/.8)/.8*ends)
    return Shell(skin.v+skin.n*total[:, None], skin.f)


def between(a, b, count=40):
    """Same number of stations along two open curves."""
    out = []
    for q in (np.array(a, float), np.array(b, float)):
        u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        out.append(np.stack([np.interp(seq(0, u[-1], count), u, q[:, i]) for i in range(q.shape[1])], 1))
    return zip(*out)


def soft_path(points, reach=5):
    """Open path with rounded corners and clean ends."""
    p = outline(points, 0, .003, False)
    w = np.exp(-.5*((np.arange(len(p))[:, None]-np.arange(len(p))[None])/reach)**2)
    edge = np.minimum(np.arange(len(p)), np.arange(len(p))[::-1])/(2.5*reach)
    k = np.clip(edge, 0, 1)[:, None]
    return p*(1-k)+(w@p/w.sum(1)[:, None])*k


def sink(patch, depth):
    """Move a region straight into the body by depth(points), before it is recessed."""
    ids = np.unique(patch.f)
    patch.v[ids] += np.asarray(patch.ray)*np.broadcast_to(depth(patch.v[ids]), (len(ids),))[:, None]
    return patch


def carve(patch, poly, view, s, name, face, wall, depth):
    """Sink a region that already has holes in it. Only its outer border gets a wall."""
    _, a, b = axes(view, s)
    m = patch.v[patch.edge].mean(1)
    q = np.stack([m@a, m@b], 1)
    gap = np.array([np.linalg.norm(poly-p, axis=1).min() for p in q])
    patch.edge = patch.edge[gap < .010]
    patch.base = patch.v.copy()
    sink(patch, depth)
    patch.step(name+' edge', wall)
    return patch.panel(name, face)


def bricks(name, poly, x, mat, pitch=.021, cell=.046, bar=.0032, deep=.012, wave=False):
    """Grille of staggered rectangular cells inside an outline (y, z). x(y, z) is its front face.

    With wave, the rows zigzag and touch each other, which leaves stretched hexagons."""
    p = np.asarray(poly, float)
    q = np.roll(p, -1, 0)
    verts, faces = [], []

    def cut(axis, at):
        o = 1-axis
        hit = (p[:, axis] <= at) != (q[:, axis] <= at)
        k = (at-p[hit, axis])/(q[hit, axis]-p[hit, axis])
        r = np.sort(p[hit, o]+(q[hit, o]-p[hit, o])*k)
        return (r[0], r[-1]) if len(r) > 1 else None

    def beam(points, half):
        base = len(verts)
        for y, z in points:
            f = x(y, z)
            dy, dz = half
            verts.extend([(f+.0012, y-dy, z-dz), (f, y-dy*.6, z-dz*.6), (f, y+dy*.6, z+dz*.6), (f+.0012, y+dy, z+dz), (f+deep, y+dy, z+dz), (f+deep, y-dy, z-dz)])
        for i in range(len(points)-1):
            for j in range(6):
                a, b = base+6*i+j, base+6*i+(j+1) % 6
                faces.append((a, b, b+6, a+6))
    lo, hi = p[:, 1].min(), p[:, 1].max()
    rows = int((hi-lo)/pitch)
    z0 = (lo+hi)/2-rows*pitch/2
    for i in range(rows+1):
        z = z0+i*pitch
        if wave:
            ys = seq(p[:, 0].min(), p[:, 0].max(), int(np.ptp(p[:, 0])/(cell/16)))
            swing = np.clip(np.abs((ys/cell+.5*(i % 2)) % 1-.5)*4-1, -.55, .55)/.55
            zs = z+swing*(pitch-bar)/2
            run = []
            for y, h in [*zip(ys, zs), (None, 0)]:
                span = cut(0, y) if y is not None else None
                if span and span[0] < h < span[1]:
                    run.append((y, h))
                elif run:
                    if len(run) > 1:
                        beam(run, (0, bar/2))
                    run = []
            continue
        r = cut(1, z)
        if r:
            beam([(y, z) for y in seq(r[0], r[1], max(3, int((r[1]-r[0])/.03)))], (0, bar/2))
        for k in range(-60, 61):
            y = (k+.5*(i % 2))*cell
            c = cut(1, z+pitch/2)
            if c and c[0] < y < c[1]:
                v = cut(0, y)
                a, b = max(z, v[0]), min(z+pitch, v[1])
                if b-a > .003:
                    beam([(y, a), (y, b)], (bar*.4, 0))
    return mesh(name, verts, faces, mat, False)
