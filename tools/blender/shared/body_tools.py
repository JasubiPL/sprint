"""Curves, openings and lamp helpers shared by car generators. Metres, front faces -X."""
from math import hypot

from vehicle_geometry import bpy, np, mesh, surface, line, rounded

seq = np.linspace


def ease(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def curve(points):
    """Monotone cubic interpolation, flat at extrema."""
    x, y = np.array(points, dtype=float).T
    d = np.diff(y) / np.diff(x)
    m = np.array([d[0]] + [2*a*b/(a+b) if a*b > 0 else 0 for a, b in zip(d, d[1:])] + [d[-1]])

    def sample(v):
        i = int(np.clip(np.searchsorted(x, v, 'right') - 1, 0, len(x) - 2))
        h = x[i+1] - x[i]
        t = min(1, max(0, (v - x[i]) / h))
        return (y[i] + (y[i+1]-y[i])*t*t*(3-2*t) + h*t*(1-t)*((1-t)*m[i] - t*m[i+1]))
    return sample


def fair(points, reach=.085):
    """Curvature-smooth version of curve(): paint reflections show every kink."""
    raw, a, b = curve(points), points[0][0], points[-1][0]
    g = np.linspace(a, b, 1201)
    v = np.array([raw(x) for x in g])
    sigma = np.minimum(reach, .35*np.minimum(g-a, b-g)) + 1e-4
    k = np.exp(-.5*((g[None, :]-g[:, None])/sigma[:, None])**2)
    v = k @ v / k.sum(1)
    return lambda x: float(np.interp(x, g, v))


def in_poly(p, poly):
    inside = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:]+poly[:1]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2-x1)*(p[1]-y1)/(y2-y1)+x1:
            inside = not inside
    return inside


def inside(poly):
    """Fast repeated test for one polygon: bounding box first, then vectorised crossings."""
    x1, y1 = np.array(poly, dtype=float).T
    x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
    keep = y1 != y2
    x1, y1, x2, y2 = x1[keep], y1[keep], x2[keep], y2[keep]
    slope = (x2-x1)/(y2-y1)
    left, right, low, high = x1.min(), x1.max(), y1.min(), y1.max()

    def test(x, y):
        if not (left < x < right and low < y < high):
            return False
        return bool(np.count_nonzero(((y1 > y) != (y2 > y)) & (x < slope*(y-y1)+x1)) % 2)
    return test


def dense(poly, rounding, step=.007):
    """Rounded outline with short segments that follow the bodywork."""
    p = rounded(poly, rounding)
    return [tuple(a+(b-a)*t) for a, b in zip(p, np.roll(p, -1, 0))
            for t in seq(0, 1, max(1, int(hypot(*(b-a))/step)), endpoint=False)]


def open_run(pts, bottom):
    """Keep the run of an outline above a height, for openings without a lower edge."""
    gap = max(i for i, q in enumerate(pts) if q[1] < bottom)+1
    return [q for q in pts[gap:]+pts[:gap] if q[1] >= bottom]


def pocket(name, pts, project, lip, depth, paint, wall, back, bead=.005, shrink=.97, bottom=None):
    """Recess behind an opening. project(y, z, d) pushes d metres outwards."""
    if bottom is not None:
        pts = open_run(pts, bottom)
    shut = bottom is None
    c = np.mean(pts, 0)
    line(name+' bead', [project(*p, 0) for p in pts], bead, paint, shut)
    ring = lambda k, d: [project(*(c+(np.array(p)-c)*k), -d) for p in pts]
    neck = 1-(1-shrink)*.4
    surface(name+' lip', [ring(1, 0), ring(neck, lip)], paint, shut)
    surface(name+' wall', [ring(neck, lip), ring(shrink, depth)], wall, shut)
    mesh(name+' back', ring(shrink, depth), [tuple(range(len(pts)))], back, False)


def cut_grid(name, grid, mat, removed, flip=False):
    """Quad grid without the cells where removed(i, j) is true."""
    grid = np.array(grid)
    n, m, _ = grid.shape
    faces = []
    for i in range(n-1):
        for j in range(m-1):
            if not removed(i, j):
                f = (i*m+j, i*m+j+1, (i+1)*m+j+1, (i+1)*m+j)
                faces.append(f[::-1] if flip else f)
    return mesh(name, grid.reshape(-1, 3).tolist(), faces, mat)


def lattice(name, pts, pitch, project, mat):
    """Fine mesh of open cells inside a polygon."""
    poly = [tuple(p) for p in pts]
    lo, hi, hit = np.array(poly).min(0), np.array(poly).max(0), inside(poly)
    verts, faces = [], []
    for j, z in enumerate(np.arange(lo[1], hi[1], pitch*.5)):
        for y in np.arange(lo[0]+(j % 2)*pitch*.5, hi[0], pitch):
            if not hit(y, z):
                continue
            v = len(verts)
            for k in (1, .74):
                for u, w in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    verts.append(project(y+pitch*.5*k*u, z+pitch*.5*k*w))
            faces += [tuple(v+t for t in (a, (a+1) % 4, (a+1) % 4+4, a+4)) for a in range(4)]
    mesh(name, verts, faces, mat, True)


def clear_lens(name='Lamp lens | clear', tint=(.95, .96, .97)):
    """Thin polycarbonate: straight transmission with a Fresnel reflection."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*tint, .15)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.remove(nodes['Principled BSDF'])
    clear, shine, mix, facing = (nodes.new('ShaderNode'+k) for k in
                                 ('BsdfTransparent', 'BsdfGlossy', 'MixShader', 'Fresnel'))
    clear.inputs['Color'].default_value = (*tint, 1)
    shine.inputs['Roughness'].default_value = .02
    facing.inputs['IOR'].default_value = 1.42
    links.new(facing.outputs[0], mix.inputs[0])
    links.new(clear.outputs[0], mix.inputs[1])
    links.new(shine.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes['Material Output'].inputs['Surface'])
    return m


def group(name, fn, *args):
    """Run a builder and collect its objects in a collection."""
    scene = bpy.context.scene
    known = set(scene.objects)
    fn(*args)
    coll = bpy.data.collections.new(name)
    scene.collection.children.link(coll)
    for obj in set(scene.objects)-known:
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        coll.objects.link(obj)
