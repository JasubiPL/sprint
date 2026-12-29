"""Faceted aircraft: bodies written as named points and flat panels traced on the blueprint. Metres, nose +X, left +Y."""
from math import cos, pi, sin

import numpy as np

from aircraft import Hull, line, pipe, ring_shape, trace


def shell(name, points, faces, bevel=.012, angle=5, segments=2, mirror=True):
    """Closed body from the left half.

    points: 'A 3.1 0 .8' per line; faces: (material, 'A B C ...') with the corners in order.
    Points with y = 0 are shared by both halves."""
    left = {}
    for row in points.strip().splitlines():
        row = row.split('#')[0].split()
        if row:
            left[row[0]] = tuple(map(float, row[1:4]))
    verts, index = [], {}
    for k, p in left.items():
        index[k, 1] = len(verts)
        verts.append(p)
        if mirror and abs(p[1]) > 1e-9:
            index[k, -1] = len(verts)
            verts.append((p[0], -p[1], p[2]))
        else:
            index[k, -1] = index[k, 1]
    out, skins = [], []
    for mat, names in faces:
        names = names.split()
        for s in ((1, -1) if mirror else (1,)):
            loop = [index[n, s] for n in names]
            loop = list(dict.fromkeys(loop))
            if len(loop) > 2 and (s > 0 or set(loop) != set(index[n, 1] for n in names)):
                out.append(loop if s > 0 else loop[::-1])
                skins.append(mat)
    # A panel across the centre line is written once, up to y = 0: its mirror image completes it.
    return Hull(name, verts, out, faces[0][0], bevel, angle, segments, True, True, skins)


def prism(name, base, top, mat, bevel=.010):
    """Solid between two outlines with the same number of 3D points."""
    a, b = np.array(base, float), np.array(top, float)
    n = len(a)
    faces = [tuple(range(n))[::-1], tuple(range(n, 2*n))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
    return Hull(name, np.concatenate([a, b]), faces, mat, bevel, 5, 2, True)


def blade(name, outline, thick, mat, inset=.35, bevel=.006, core=None):
    """Faceted plate: a closed 3D outline with sharp edges and a raised core on both sides.
    outline: corners in order; inset: how far the raised core sits from the edge (0 to 1)."""
    p = np.array(outline, float)
    c = p.mean(0)
    n = np.zeros(3)
    for i in range(len(p)):
        n += np.cross(p[i]-c, p[(i+1) % len(p)]-c)
    n /= np.linalg.norm(n)
    t = np.broadcast_to(np.asarray(thick, float), (len(p),))[:, None]
    q = c+(p-c)*(1-inset) if core is None else np.array(core, float)
    k = len(p)
    v = np.concatenate([p, q+n*t/2, q-n*t/2])
    faces = [tuple(range(k, 2*k)), tuple(range(2*k, 3*k))[::-1]]
    for i in range(k):
        j = (i+1) % k
        faces += [(i, j, k+j, k+i), (j, i, 2*k+i, 2*k+j)]
    return Hull(name, v, faces, mat, bevel, 3, 2, True)


def wing(name, stations, mat, under=None, bevel=.008, profile=((0, 0), (.10, .55), (.38, 1), (.70, .72), (1, .12))):
    """Faceted wing through (leading point, trailing point, thickness above, thickness below)."""
    v, m = [], None
    for le, te, up, dn in stations:
        le, te = np.array(le, float), np.array(te, float)
        ring = [le+(te-le)*t+(0, 0, h*up) for t, h in profile]+[le+(te-le)*t-(0, 0, h*dn) for t, h in profile[:0:-1]]
        m = len(ring)
        v += ring
    faces, skins, half = [], [], len(profile)-1
    for i in range(len(stations)-1):
        for j in range(m):
            k = (j+1) % m
            faces.append((i*m+j, i*m+k, (i+1)*m+k, (i+1)*m+j))
            skins.append(mat if j < half else under or mat)
    faces += [tuple(range(m)), tuple(range((len(stations)-1)*m, len(stations)*m))[::-1]]
    return Hull(name, v, faces, mat, bevel, 3, 2, True, True, skins+[mat, mat])


def lit_frame(hull, name, view, outline, wire, mat, M, floor=None, depth=.0, lift=.003):
    """Recess (or paint) an outline and draw its lit border."""
    outline = np.array(outline, float)
    trace_path = outline
    if depth:
        path = hull.on(view, _dense(trace_path), lift)
        hull.move(hull.region(view, outline), M['dark'], floor or M['duct'], depth)
        if wire:
            line(name, [tuple(p) for p in path], wire, mat, closed=True)
    else:
        if floor:
            hull.paint(hull.region(view, outline), floor)
        if wire:
            trace(hull, name, view, outline, wire, mat, lift)


def _dense(p, step=.02, closed=True):
    q = np.roll(p, -1, 0) if closed else p[1:]
    return np.concatenate([np.linspace(a, b, max(2, int(np.linalg.norm(b-a)/step)+1), endpoint=False) for a, b in zip(p, q)])


def louvres(hull, name, view, outline, bars, M, depth=.06, wire=.012, mat=None):
    """Opening with slats: bars are the ends of each slat in the same view."""
    outline = np.array(outline, float)
    paths = [hull.on(view, np.linspace(a, b, 7), -.022) for a, b in bars]
    hull.move(hull.region(view, outline), M['dark'], M['duct'], depth)
    for i, p in enumerate(paths, 1):
        line(f'{name} slat {i}', [tuple(q) for q in p], wire, mat or M['graphite'])


def exhaust(name, centre, half, M, length=.16, corner=.45, rim=None, glow=None, shell_mat=None):
    """Chamfered rectangular outlet facing the tail with a lit border."""
    s = ring_shape(square=half, corner=corner)
    pipe(name, centre, 1., M, length=length, taper=.97, wall=.16, shell=shell_mat or M['dark'], shape=s, throat=M['duct'], glow=glow)
    if rim:
        x = centre[0]-length-.002
        line(name+' border', [(x, centre[1]+p[0]*.90, centre[2]+p[1]*.88) for p in s], .0085, rim, closed=True)


def honeycomb(name, place, outline, mat, size=.045, wire=.0035):
    """Hexagonal mesh inside an outline drawn in the rear or front view. place(y, z) returns the 3D point."""
    from aircraft import within
    o = np.array(outline, float)
    lo, hi = o.min(0), o.max(0)
    a = np.arange(6)*pi/3
    row = 0
    z = lo[1]
    while z < hi[1]:
        y = lo[0]+(size*.75 if row % 2 else 0)
        while y < hi[0]:
            p = np.stack([y+size*.5*np.cos(a), z+size*.5*np.sin(a)], 1)
            if within(p, o).all():
                line(f'{name} {row} {y:.2f}', [place(*q) for q in p], wire, mat, closed=True)
            y += size*1.5
        z += size*.4330
        row += 1


def rod(name, a, b, profile, mat):
    """Turned bar between two points. profile: (share of the length, radius)."""
    from aircraft import turned
    a, b = np.array(a, float), np.array(b, float)
    d = b-a
    k = np.linalg.norm(d)
    up = (0, 0, 1) if abs(d[2]) < .9*k else (1, 0, 0)
    return turned(name, a, d, [(t*k, r) for t, r in profile], mat, ring_shape(28), up=up, closed_ends=True)


def fan(name, centre, r, M, blades=9, hub=.26, twist=.42):
    """Rotor facing up: swept blades around a domed hub."""
    from aircraft import FANS, dome, foil, turned
    x, y, z = centre
    FANS.append(dict(name=name, at=[x, y, z], r=r))
    turned(name+' hub', (x, y, z-.10), (0, 0, 1), ((0, r*hub), (.09, r*hub), (.11, r*hub*.96)), M['titanium'], up=(0, 1, 0), closed_ends=True)
    dome(name+' spinner', (x, y, z), (r*hub*.95, r*hub*.95, r*.22), M['steel'])
    for i in range(blades):
        a = 2*pi*i/blades
        rows = []
        for q, lead, chord, rise in ((hub*.9, 0, .30, .055), (.55, .10, .46, .05), (.97, .26, .56, .035)):
            u = a+lead
            c = np.array((x+r*q*cos(u), y+r*q*sin(u), z-.045))
            t = np.array((-sin(u), cos(u), 0))
            w = chord*r*.5
            rows.append((c+t*w+(0, 0, rise), c-t*w-(0, 0, rise), .014))
        foil(f'{name} blade {i+1}', rows, M['titanium'], steps=5, round_tip=False).done()
