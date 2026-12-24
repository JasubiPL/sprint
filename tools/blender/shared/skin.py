"""Body skin queried by projection, and openings cut with an exact edge. Metres, front faces -X."""
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from body_tools import hypot
from vehicle_geometry import np, mesh

VIEWS = {'front': ((1, 0, 0), (1, 2)), 'back': ((-1, 0, 0), (1, 2)), 'top': ((0, 0, -1), (0, 1)),
         'left': ((0, 1, 0), (0, 2)), 'right': ((0, -1, 0), (0, 2))}


def full(half):
    """Mirror a half outline (|y|, z) that starts and ends at the centre."""
    return list(half) + [(-y, z) for y, z in half[::-1] if y > 1e-6]


class Skin:
    """Holds the uncut body. at(view, u, v, d) is the body point pushed d metres outwards."""

    def __init__(self, grids):
        verts, faces = [], []
        for grid in grids:
            grid = np.array(grid)
            n, m, _ = grid.shape
            base = len(verts)
            verts += [Vector(p) for p in grid.reshape(-1, 3)]
            a = np.arange((n-1)*m).reshape(n-1, m)[:, :-1].ravel() + base
            faces += np.stack([a, a+1, a+m+1, a+m], 1).tolist()
        self.tree = BVHTree.FromPolygons(verts, faces)

    def hit(self, view, u, v):
        ray, axes = VIEWS[view]
        origin = [-9*c for c in ray]
        origin[axes[0]], origin[axes[1]] = u, v
        point, normal, _, _ = self.tree.ray_cast(Vector(origin), Vector(ray))
        if point is None:
            flat = [0 if view != 'back' else 4.4, 0, .5]
            flat[axes[0]], flat[axes[1]] = u, v
            point, normal, _, _ = self.tree.find_nearest(Vector(flat))
        return point, normal

    def at(self, view, u, v, d=0, along=0):
        """along blends the push from the surface normal (0) to the view axis (1)."""
        point, normal = self.hit(view, u, v)
        if d == 0:
            return tuple(point)
        ray = Vector(VIEWS[view][0])
        e = .007
        a, b, c, f = (self.hit(view, *q)[0] for q in ((u-e, v), (u+e, v), (u, v-e), (u, v+e)))
        if max((a-b).length, (c-f).length) < .06:
            smooth = (b-a).cross(f-c)
            if smooth.length > 1e-9:
                normal = smooth.normalized()
        if normal.dot(ray) > 0:
            normal = -normal
        push = normal*(1-along) - ray*along
        return tuple(point + push.normalized()*d)


def crossings(points, poly):
    """Vectorised point-in-polygon test."""
    poly = np.array(poly, dtype=float)
    lo, hi = poly.min(0), poly.max(0)
    result = np.zeros(len(points), dtype=bool)
    near = np.flatnonzero(((points > lo) & (points < hi)).all(1))
    x, y = points[near].T
    odd = np.zeros(len(near), dtype=bool)
    for (x1, y1), (x2, y2) in zip(poly, np.roll(poly, -1, 0)):
        if y1 != y2:
            odd ^= ((y1 > y) != (y2 > y)) & (x < (x2-x1)*(y-y1)/(y2-y1)+x1)
    result[near] = odd
    return result


def nearest(points, poly):
    """Closest point of a closed outline for every point."""
    a = np.array(poly, dtype=float)
    ab = np.roll(a, -1, 0)-a
    size = np.maximum((ab**2).sum(1), 1e-18)
    out = []
    for p in points:
        t = np.clip(((p-a)*ab).sum(1)/size, 0, 1)
        q = a+ab*t[:, None]
        out.append(q[((q-p)**2).sum(1).argmin()])
    return out


def cut(name, grid, mat, skin, holes, flip=False):
    """Quad grid with openings. holes: (view, outline, condition on world points).

    Vertices on the border of an opening are moved onto its outline, so edges are clean.
    """
    grid = np.array(grid, dtype=float)
    n, m, _ = grid.shape
    verts = grid.reshape(-1, 3).copy()
    index = np.arange(n*m).reshape(n, m)
    cells = np.stack([index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]], -1).reshape(-1, 4)
    centre = verts[cells].mean(1)
    keep = np.ones(len(cells), dtype=bool)
    for view, poly, condition in holes:
        axes = list(VIEWS[view][1])
        gone = crossings(centre[:, axes], poly) & condition(centre)
        if not gone.any():
            continue
        both = np.intersect1d(cells[gone], cells[~gone & keep])
        flat = verts[both][:, axes]
        for i, p, q in zip(both, flat, nearest(flat, poly)):
            if hypot(*(p-q)) < .02:
                moved = np.array(skin.at(view, *q))
                if np.linalg.norm(moved-verts[i]) < .10:
                    verts[i] = moved
        keep &= ~gone
    faces = cells[keep]
    return mesh(name, verts.tolist(), (faces[:, ::-1] if flip else faces).tolist(), mat)


def honeycomb(name, poly, pitch, project, mat, web=.16, depth=.006):
    """Hexagonal grille inside an outline. project(u, v, d) pushes d metres outwards."""
    poly = np.array(poly, dtype=float)
    lo, hi = poly.min(0), poly.max(0)
    verts, faces = [], []
    r = pitch/np.sqrt(3)
    angles = np.linspace(0, 2*np.pi, 6, endpoint=False)+np.pi/6
    centres = np.array([(x+(j % 2)*pitch/2, y) for j, y in enumerate(np.arange(lo[1], hi[1]+r, 1.5*r))
                        for x in np.arange(lo[0], hi[0]+pitch, pitch)])
    for x, y in centres[crossings(centres, poly)]:
        base = len(verts)
        for k, d in ((1.02, 0), (1-web, 0), (1-web*1.3, -depth)):
            verts += [project(x+r*k*np.cos(a), y+r*k*np.sin(a), d) for a in angles]
        for ring in (0, 6):
            faces += [(base+ring+i, base+ring+(i+1) % 6, base+ring+6+(i+1) % 6, base+ring+6+i) for i in range(6)]
    return mesh(name, verts, faces, mat, False)
