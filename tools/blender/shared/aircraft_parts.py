"""Exterior geometry shared by Sprint's aircraft, in metres (+X nose, +Y left)."""

from math import cos, pi, sin

import numpy as np

from aircraft import (Hull, JETS, curve, foil, glow_ring, line, ring_shape,
                      table, turned, weld)


def fuselage(name, stations, materials, angular=False):
    """Loft x, half width, crown, shoulder and keel from the longitudinal drawing."""
    stations = sorted(stations)
    if angular:
        xs = [row[0] for row in stations]
    else:
        xs = np.linspace(stations[0][0], stations[-1][0], 90)
    dims = table(stations)
    rows = []
    for x in xs:
        width, crown, shoulder, keel = (fn(x) for fn in dims)
        upper = crown-shoulder
        lower = shoulder-keel
        half = [(0, crown), (.27, crown-.035*upper), (.64, crown-.28*upper),
                (.88, shoulder+.26*upper), (1, shoulder), (.89, shoulder-.55*lower),
                (.57, keel+.12*lower), (0, keel)]
        rows.append([(x, width*y, z) for y, z in half]
                    + [(x, -width*y, z) for y, z in half[-2:0:-1]])

    vertices, faces = weld(rows)
    hull = Hull(name, vertices, faces, materials['paint'], crisp=angular)
    # The centre panel and underbody follow the loft strips, including the mirrored side.
    for face in hull.bm.faces:
        mid = face.calc_center_median()
        width, _, shoulder, _ = (fn(mid.x) for fn in dims)
        if mid.z < shoulder-.005:
            face.material_index = hull.slot(materials['carbon'])
        elif abs(mid.y) < width*.26:
            face.material_index = hull.slot(materials['graphite'])
    return hull


def wing(name, side, stations, material, angular=False):
    """Spanwise sections: half-span, leading/trailing X, centre Z and thickness."""
    sections = [((lead, side*y, z), (trail, side*y, z), thickness)
                for y, lead, trail, z, thickness in stations]
    return foil(name, sections, material, sharp=angular, steps=12, bevel=.012)


def fin(name, side, stations, material, angular=False):
    """Fin stations: half-width, leading/trailing X, height and thickness."""
    sections = [((lead, side*y, z), (trail, side*y, z), thickness)
                for y, lead, trail, z, thickness in stations]
    return foil(name, sections, material, sharp=angular, steps=12, bevel=.009)


def surface_line(part, name, view, path, material, radius=.012, lift=.005, closed=False):
    points = np.asarray(path)
    endpoints = np.r_[points[1:], points[:1]] if closed else points[1:]
    samples = [np.linspace(a, b, max(2, int(np.linalg.norm(b-a)/.024)+1), endpoint=False)
               for a, b in zip(points, endpoints)]
    if not closed:
        samples.append(points[-1:])
    line(name, part.on(view, np.concatenate(samples), lift), radius, material, closed=closed)


def grille(hull, name, view, outline, bars, materials):
    """Bury slats in a pocket traced on the visible surface."""
    paths = [hull.on(view, segment, -.026) for segment in bars]
    hull.move(hull.region(view, outline), materials['dark'], materials['duct'], .070)
    for index, points in enumerate(paths, 1):
        line(f'{name} vane {index}', points, .011, materials['graphite'])


def box_jet(name, centre, half_size, materials, glow=None, length=.31, corner=.34):
    """Rounded polygon exhaust with a hollow collar, liner and recessed core."""
    w, h = half_size
    outline = ring_shape(square=(w, h), corner=corner)
    axis = (-1, 0, 0)
    turned(f'{name} collar', centre, axis,
           ((-.10, .89), (0, 1.06), (length-.025, 1.06), (length, 1),
            (length, .85), (length-.025, .81), (-.02, .75)), materials['titanium'], shape=outline)
    turned(f'{name} throat', centre, axis,
           ((length-.036, .805), (.01, .74), (.01, .005)), materials['duct'], shape=outline)
    if glow:
        turned(f'{name} recessed emitter', centre, axis,
               ((.05, .45), (.047, .40), (.047, .001)), glow, shape=outline)
    JETS.append(dict(at=[round(centre[0]-length, 3), centre[1], centre[2]],
                     axis=list(axis), r=round(min(w, h)*.85, 3)))


def tunnel_wing(name, side, perimeter, throat, section, materials, angular=False):
    """Closed annular wing with an open, lined flow path through its upper and lower skins.

    The two drawings are closed X/Y contours traced in matching order.
    The spanwise section controls camber and thickness from front and rear views.
    """
    def outlines():
        if angular:
            return np.asarray(perimeter), np.asarray(throat)
        return curve(perimeter, step=.04, closed=True), curve(throat, step=.04, closed=True)

    def sample_from(points, angles, centre):
        rays = np.stack((np.cos(angles), np.sin(angles)), axis=1)
        starts = points-centre
        edges = np.roll(points, -1, axis=0)-points
        cross = rays[:, None, 0]*edges[:, 1]-rays[:, None, 1]*edges[:, 0]
        with np.errstate(divide='ignore', invalid='ignore'):
            step = (starts[:, 0]*rays[:, None, 1]-starts[:, 1]*rays[:, None, 0])/cross
            distance = (starts[:, 0]*edges[:, 1]-starts[:, 1]*edges[:, 0])/cross
        valid = (step >= -1e-7) & (step <= 1+1e-7) & (distance > 0)
        distances = np.min(np.where(valid, distance, np.inf), axis=1)
        if not np.isfinite(distances).all():
            raise ValueError(f'{name}: tunnel outline does not surround the aperture')
        return centre+distances[:, None]*rays

    outer, inner = outlines()
    centre = inner.mean(axis=0)
    angles = np.linspace(-pi, pi, 100, endpoint=False)
    if angular:
        for points in (outer, inner):
            angles = np.unique(np.r_[angles, np.arctan2(points[:, 1]-centre[1], points[:, 0]-centre[0])])
    outer, inner = [sample_from(loop, angles, centre) for loop in (outer, inner)]
    upper = ((0, .08), (.045, .40), (.16, .75), (.43, 1), (.72, .73), (.93, .50), (1, .24))
    lower = tuple((t, -h*.78) for t, h in reversed(upper))
    z, depth = table(section)
    rings = []
    for blend, height in upper+lower:
        x, y = (outer*(1-blend)+inner*blend).T
        # Tilt the throat towards the nose so front and rear cameras see through it.
        # The shift drops out towards the tip, keeping the planned dihedral there.
        taper = np.exp(-((y-centre[1])/1.01)**4)
        ramp = -.285*(x-centre[0])*taper*(.63+.37*blend)
        rings.append(np.stack((x, side*y, z(y)+ramp+height*depth(y)), axis=1))
    rings = np.asarray(rings)
    count = rings.shape[1]
    vertices, faces = weld(rings, caps=False)
    last = (len(rings)-1)*count
    faces.extend((last+i, last+(i+1)%count, (i+1)%count, i) for i in range(count))
    shell = Hull(name, vertices, faces, materials['paint'])
    liner, underside = shell.slot(materials['graphite']), shell.slot(materials['carbon'])
    for index, face in enumerate(shell.bm.faces):
        strip = index//count
        if strip >= len(upper):
            face.material_index = underside
        if len(upper)-2 <= strip <= len(upper)+1:
            face.material_index = liner
    return shell


def lift_fan(name, x, y, z, materials):
    """Chamfered nacelle with a vertical open shroud, hub and nine swept blades."""
    outline = ring_shape(square=(.79, .62), corner=.72)
    a = np.linspace(0, 2*pi, 64, endpoint=False)
    # Rays from the fan axis intersect the eight outer panels without shifting the rotor.
    outer = []
    for angle in a:
        ray = np.array((cos(angle), sin(angle)))
        cut = []
        for p, q in zip(outline, np.roll(outline, -1, axis=0)):
            cross = ray[0]*(q-p)[1]-ray[1]*(q-p)[0]
            if abs(cross) > 1e-8:
                rate = (p[0]*ray[1]-p[1]*ray[0])/cross
                if 0 <= rate <= 1:
                    cut.append(float((p+rate*(q-p))@ray))
        outer.append(ray*max(cut))
    outer = np.array(outer)
    inner = ring_shape()
    stations = ((outer*.82, -.40), (outer, -.27), (outer, .35), (outer*.84, .53),
                (inner*.49, .53), (inner*.462, .49), (inner*.438, .37),
                (inner*.435, -.27), (inner*.47, -.39))
    rows = [np.c_[ring+[x, y], np.full(len(ring), z+height)] for ring, height in stations]
    vertices, faces = weld(rows+[rows[0]], caps=False)
    shroud = Hull(f'{name} shroud', vertices, faces, materials['paint'], crisp=True)
    inset = shroud.slot(materials['duct'])
    for index, face in enumerate(shroud.bm.faces):
        if index//len(inner) >= 4:
            face.material_index = inset
    shroud.done(34)

    centre = (x, y, z+.29)
    turned(f'{name} hub', centre, (0, 0, 1), ((-.24, .10), (.05, .13), (.17, .076), (.19, .002)),
           materials['titanium'], up=(0, 1, 0), closed_ends=True)
    for blade in range(9):
        angle = 2*pi*blade/9
        sections = []
        for r, sweep, width, height in ((.1, 0, .10, 0), (.25, -.17, .13, .02), (.42, -.38, .062, .06)):
            u = angle+sweep
            mx, my = x+r*cos(u), y+r*sin(u)
            dx, dy = -.5*width*sin(u), .5*width*cos(u)
            sections.append(((mx+dx, my+dy, z+.31+height), (mx-dx, my-dy, z+.25+height), .020))
        foil(f'{name} blade {blade+1}', sections, materials['titanium'], steps=6).done()
    glow_ring(f'{name} bearing indicator', (x, y, z+.07), .128, materials['titanium'],
              axis=(0, 0, 1), wire=.006)
