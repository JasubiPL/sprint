"""Bodies lofted through measured feature lines. NumPy only. Metres.

X runs from nose to tail with the front axle at 0, Y is half width, Z is up.
Each feature line gives y(x) and z(x); every cross-section is a spline through the
lines, from the sill to the centre. Nose and tail are then swept in plan.
"""
import numpy as np


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def pchip(points):
    x, y = np.array(points, float).T
    d = np.diff(y)/np.diff(x)
    m = np.r_[d[0], [2*a*b/(a+b) if a*b > 0 else 0 for a, b in zip(d, d[1:])], d[-1]]

    def sample(v):
        v = np.clip(np.asarray(v, float), x[0], x[-1])
        i = np.clip(np.searchsorted(x, v, 'right')-1, 0, len(x)-2)
        h = x[i+1]-x[i]
        t = (v-x[i])/h
        return y[i]+(y[i+1]-y[i])*t*t*(3-2*t)+h*t*(1-t)*((1-t)*m[i]-t*m[i+1])
    return sample


def fair(points, reach=.09):
    """Interpolation smoothed lengthwise, so reflections run without kinks."""
    raw, a, b = pchip(points), points[0][0], points[-1][0]
    g = np.linspace(a, b, 1201)
    v = raw(g)
    if reach:
        s = np.minimum(reach, .35*np.minimum(g-a, b-g))+1e-4
        k = np.exp(-.5*((g[None]-g[:, None])/s[:, None])**2)
        v = k@v/k.sum(1)
    return lambda x: np.interp(x, g, v)


def natural(u, v):
    """Weights of the natural cubic spline with knots u at parameters v."""
    n, h = len(u), np.diff(u)
    a, b = np.eye(n), np.zeros((n, n))
    for i in range(1, n-1):
        a[i, i-1:i+2] = h[i-1], 2*(h[i-1]+h[i]), h[i]
        b[i, i-1:i+2] = 6/h[i-1], -6/h[i-1]-6/h[i], 6/h[i]
    m = np.linalg.solve(a, b)
    i = np.clip(np.searchsorted(u, v, 'right')-1, 0, n-2)
    p, q = (u[i+1]-v)/h[i], (v-u[i])/h[i]
    e = np.eye(n)
    return p[:, None]*e[i]+q[:, None]*e[i+1]+((p**3-p)*h[i]**2/6)[:, None]*m[i]+((q**3-q)*h[i]**2/6)[:, None]*m[i+1]


class Loft:
    """lines: list of (y points, z points, crease), from the sill (first) to the centre (last, y = 0)."""

    def __init__(self, lines, x0, x1, reach=.09, step=.008, soft=.006, centre_crease=False):
        self.x0, self.x1 = x0, x1
        self.lines = [(fair(y, reach), fair(z, reach)) for y, z, _ in lines]
        g = np.linspace(x0+.25*(x1-x0), x1-.25*(x1-x0), 40)
        pts = np.stack([np.stack([y(g), z(g)], 1) for y, z in self.lines])
        chord = np.linalg.norm(np.diff(pts, axis=0), axis=2).mean(1)
        u = np.r_[0, np.cumsum(np.maximum(chord, .012))]
        n = len(u)
        cuts = [0]+[i for i in range(1, n-1) if lines[i][2]]+([n-1] if centre_crease else [])
        v = np.linspace(0, u[-1], int(u[-1]/step)+1)
        full = np.r_[u, 2*u[-1]-u[-2::-1]]
        wy, wz = np.zeros((len(v), n)), np.zeros((len(v), n))
        for a, b in zip(cuts, cuts[1:]+([None] if not centre_crease else [])):
            if b is None:  # last run mirrors through the centre: horizontal tangent
                idx = list(range(a, 2*n-1-a))
                m = v >= u[a]
            else:
                idx = list(range(a, b+1))
                m = (v >= u[a]) & (v <= u[b])
            w = natural(full[idx], v[m])
            for c, i in enumerate(idx):
                j, s = (i, 1) if i < n else (2*n-2-i, -1)
                wy[m, j] = wy[m, j]*0+w[:, c] if s > 0 else wy[m, j]-w[:, c]
                wz[m, j] = w[:, c] if s > 0 else wz[m, j]+w[:, c]
        if soft:
            k = np.exp(-.5*((v[:, None]-v[None])/soft)**2)
            k[-1] = 0
            k[-1, -1] = 1
            k[0] = 0
            k[0, 0] = 1
            k /= k.sum(1)[:, None]
            wy, wz = k@wy, k@wz
        self.u, self.v, self.wy, self.wz = u, v, wy, wz

    def rows(self, xs):
        """Half sections (stations, points, 2) with (y, z)."""
        ys = np.stack([y(xs) for y, _ in self.lines], 1)
        zs = np.stack([z(xs) for _, z in self.lines], 1)
        out = np.stack([ys@self.wy.T, zs@self.wz.T], 2)
        out[:, -1, 0] = 0
        return out


class ChordLoft(Loft):
    """Cross-sections splined by their own chord, so lines may run close together in one place and apart in another."""

    def __init__(self, lines, x0, x1, reach=.09, step=.0075):
        self.x0, self.x1 = x0, x1
        self.lines = [(fair(y, reach), fair(z, reach)) for y, z in lines]
        g = np.linspace(x0+.05, x1-.05, 60)
        p = np.stack([np.stack([y(g), z(g)], 1) for y, z in self.lines])
        chord = np.linalg.norm(np.diff(p, axis=0), axis=2)
        n = np.maximum(4, np.ceil(np.percentile(chord, 80, axis=1)/step)).astype(int)
        self.t = np.concatenate([i+np.arange(k)/k for i, k in enumerate(n)]+[[len(n)]])
        # Even out the spacing between rows across neighbouring lines.
        self.u, self.v = np.arange(len(self.lines), dtype=float), self.t

    def rows(self, xs):
        ys = np.stack([y(xs) for y, _ in self.lines], 1)
        zs = np.stack([z(xs) for _, z in self.lines], 1)
        n = ys.shape[1]
        i = np.minimum(self.t.astype(int), n-2)
        f = self.t-i
        out = np.empty((len(xs), len(self.t), 2))
        for k in range(len(xs)):
            p = np.stack([ys[k], zs[k]], 1)
            u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)**.75)]
            full = np.concatenate([p, p[-2::-1]*(-1, 1)])
            uu = np.r_[u, 2*u[-1]-u[-2::-1]]
            v = u[i]+(u[i+1]-u[i])*f
            out[k] = natural(uu, v)@full
        out[:, -1, 0] = 0
        return out


class Body:
    """Loft with wheel openings, plan sweep and closed ends."""

    def __init__(self, loft, sweep, arches, relief=None, lid=None, flank=None, hem=5):
        """relief(x, y, z) returns how much each point moves on the finished car, as (dy, dz) or (dx, dy, dz).
        flank = (|y|, z) places the wheel openings on the finished car when the sweep already moves the sides there.
        hem: rows over which the lower edge stretches next to an opening; more rows give finer quads."""
        self.loft, self.sweep, self.arches, self.relief = loft, sweep, arches, relief
        self.flank, self.hem = flank, hem
        # lid = (line, height): from that feature line to the centre, height(x, |y|) gives (z, weight) after the sweep.
        self.lid = lid
        self.top = smooth(loft.u[lid[0]]-.012, loft.u[lid[0]], loft.v) if lid else None

    def stations(self, step=.010):
        a, b = self.loft.x0, self.loft.x1
        xs = [np.linspace(a, b, int((b-a)/step)), a+.06*(1-np.cos(np.linspace(0, np.pi/2, 14))),
              b-.06*(1-np.cos(np.linspace(0, np.pi/2, 14)))]
        for x, _, r in self.arches:
            xs.append(self.raw(x+r*np.sin(np.linspace(-np.pi/2, np.pi/2, 121))))
        return np.unique(np.concatenate(xs).round(5))

    def along(self, x):
        """Where a station lands on the flank of the finished car."""
        x = np.asarray(x, float)
        return self.sweep(x, np.full_like(x, self.flank[0]), np.full_like(x, self.flank[1])) if self.flank else x

    def raw(self, x):
        if not self.flank:
            return x
        g = np.linspace(self.loft.x0, self.loft.x1, 6001)
        return np.interp(x, self.along(g), g)

    def under(self, x):
        low = -1.
        for cx, cz, r in self.arches:
            if abs(x-cx) < r:
                low = max(low, cz+np.sqrt(r*r-(x-cx)**2))
        return low

    def finish(self, g, keep=1.):
        """Plan sweep and relief, the same for the sides and the closing faces so their edges meet."""
        g[..., 0] = self.sweep(g[..., 0], g[..., 1], g[..., 2])
        if self.lid:
            z, w = self.lid[1](g[..., 0], np.abs(g[..., 1]))
            g[..., 2] += self.top*keep*w*(z-g[..., 2])
        if self.relief:
            move = self.relief(g[..., 0], g[..., 1], g[..., 2])
            for i, d in enumerate(move, 3-len(move)):
                g[..., i] += d
        return g

    def bent(self, xs):
        """Half sections with their rows bent around the wheel openings."""
        rows = self.loft.rows(xs)
        m = rows.shape[1]
        j = np.arange(m, dtype=float)
        for i, x in enumerate(self.along(xs)):
            # Rows bend towards the wheel opening before it starts, so no seam shows on the fender.
            cx, cz, r = min(self.arches, key=lambda a: abs(x-a[0])-a[2])
            gap = abs(x-cx)-r
            if gap > .16:
                continue
            crest = int(np.argmax(rows[i, :, 1] > min(rows[i, :, 1].max()-.004, cz+r+.10)))
            z = rows[i, :crest, 1]
            low = cz+np.sqrt(max(0., r*r-(x-cx)**2))
            above = np.flatnonzero(z > low)
            if not len(above) or above[0] == 0:
                continue
            k = above[0]
            v0 = k-1+(low-z[k-1])/(z[k]-z[k-1])
            blend = np.where(j < crest, 1-j/crest, 0)
            if gap >= 0:
                v0 *= smooth(.16, 0, gap)
                s = j+v0*np.clip(blend*(1-np.exp(-j/self.hem)), 0, None)
            else:
                s = j+v0*blend
            rows[i] = np.stack([np.interp(s, j, rows[i, :, c]) for c in (0, 1)], 1)
        return rows

    def half(self, xs):
        """Grid (stations, points, 3) for Y >= 0."""
        rows = self.bent(xs)
        g = np.empty((len(xs), rows.shape[1], 3))
        g[..., 0], g[..., 1:] = xs[:, None], rows
        return self.finish(g)

    def cap(self, x, rows=60):
        """Closing face at a station, from its lower edge to its outline."""
        edge = self.bent(np.array([x]))[0]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))]
        base = np.stack([edge[0, 0]*(1-s/s[-1]), np.full(len(s), edge[0, 1])], 1)
        u = np.linspace(0, 1, rows)[:, None, None]
        flat = base*(1-u)+edge*u
        g = np.empty((rows, len(s), 3))
        g[..., 0], g[..., 1:] = x, flat
        return self.finish(g, smooth(.90, 1, u[..., 0]))

    def mesh(self, step=.010):
        """Whole welded body: vertices, quads."""
        xs = self.stations(step)
        grids = [(self.half(xs), False), (self.cap(self.loft.x0), False), (self.cap(self.loft.x1), True)]
        verts, faces, base = [], [], 0
        for g, flip in grids:
            for side in (1, -1):
                n, m, _ = g.shape
                verts.append((g*(1, side, 1)).reshape(-1, 3))
                a = (np.arange((n-1)*m).reshape(n-1, m)[:, :-1]).ravel()+base
                f = np.stack([a, a+m, a+m+1, a+1], 1)
                faces.append(f[:, ::-1] if flip != (side < 0) else f)
                base += n*m
        verts, faces = np.concatenate(verts), np.concatenate(faces)
        _, first, back = np.unique((verts/2e-5).round().astype(np.int64), axis=0, return_index=True, return_inverse=True)
        faces = back.reshape(-1)[faces]
        good = (faces != np.roll(faces, 1, 1)).sum(1) >= 3
        good &= (faces[:, 0] != faces[:, 2]) & (faces[:, 1] != faces[:, 3])
        return verts[first], faces[good]


def place(points, sweep, x0, x1):
    """Turn a line given as (X, y, z) on the finished car into y(x) and z(x) before the sweep.

    'nose' and 'tail' mark the ends."""
    ys, zs = [], []
    for X, y, z in points:
        if X == 'nose' or X == 'tail':
            x = x0 if X == 'nose' else x1
        else:
            a, b = x0, x1
            for _ in range(50):
                x = (a+b)/2
                a, b = (x, b) if sweep(np.array(x), np.array(y), np.array(z)) < X else (a, x)
        if ys and x <= ys[-1][0]+.004:
            raise ValueError(f'Line point {(X, y, z)} folds under the sweep: {x:.3f} after {ys[-1][0]:.3f}')
        ys.append((x, y))
        zs.append((x, z))
    return ys, zs


def eased(shell_mesh, whole, *ends):
    """Round the edges where the sides meet the nose and tail faces.

    ends: (station, reach, passes[, scale(vertices)]) for each face to round."""
    v, f = shell_mesh
    pairs = np.sort(np.concatenate([f[:, [i, (i+1) % 4]] for i in range(4)]), 1)
    pairs, count = np.unique(pairs[pairs[:, 0] != pairs[:, 1]], axis=0, return_counts=True)
    free = np.ones(len(v), bool)
    free[pairs[count == 1]] = False
    degree = np.bincount(pairs.ravel(), minlength=len(v))[:, None]

    def weight(x, reach):
        rim = whole.half(np.array([x]))[0]
        near = np.flatnonzero(np.abs(v[:, 0]-rim[:, 0].mean()) < .6)
        q = v[near]*(1, 0, 1)+np.abs(v[near])*(0, 1, 0)
        d = np.sqrt(((q[:, None]-rim[None, ::3])**2).sum(2)).min(1)
        w = np.zeros(len(v))
        w[near] = smooth(reach, reach*.3, d)
        return w*free
    weights = [(weight(x, reach)*(scale[0](v) if scale else 1), times) for x, reach, times, *scale in ends]
    for w, times in weights:
        for _ in range(times):
            mean = np.zeros_like(v)
            np.add.at(mean, pairs[:, 0], v[pairs[:, 1]])
            np.add.at(mean, pairs[:, 1], v[pairs[:, 0]])
            v = v+(mean/degree-v)*(.6*w)[:, None]
    return v, f
