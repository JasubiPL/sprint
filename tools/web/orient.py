"""Voltea las piezas que miran hacia adentro. uso: orient.py base_cruda

Blender dibuja las dos caras de cada pieza y el juego solo la de afuera. En las piezas en espejo un lado
queda al reves: se ve en Blender y falta en el juego. Desde cada pieza se lanzan rayos por ambas caras;
la correcta es la que alcanza el cielo.
"""
import json
import sys

import numpy as np
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh

base = sys.argv[1]
meta = json.load(open(base + ".json"))
data = np.fromfile(base + ".bin", "<f4")
rng = np.random.default_rng(7)
parts = []
for prim in meta["prims"]:
    start, n = prim["off"] // 4, prim["n"]
    P = data[start:start + n * 3].reshape(-1, 3, 3)
    N = data[start + n * 3:start + n * 6].reshape(-1, 3, 3)
    at = 0
    for name, tris in prim["parts"]:
        parts.append((name, prim["mat"], P[at:at + tris], N[at:at + tris]))
        at += tris
scene = rs.EmbreeScene()
# Los cristales transparentes no tapan lo que cubren.
TriangleMesh(scene, np.concatenate([p for _, m, p, _ in parts if not meta["mats"].get(m, {}).get("lens")]))

FACES, RAYS = 160, 12
flipped = []
for name, mat, P, N in parts:
    face = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(face, axis=1)
    if area.sum() < 1e-9:
        continue
    pick = rng.choice(len(P), FACES, p=area / area.sum())
    # El sentido visible lo da la normal guardada; el orden de vertices debe coincidir con ella.
    n = N[pick].mean(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    w = rng.dirichlet((1, 1, 1), FACES)
    o = (P[pick] * w[..., None]).sum(1)
    d = rng.normal(size=(FACES, RAYS, 3))
    d /= np.linalg.norm(d, axis=2, keepdims=True)
    d = d + n[:, None] * 1.02
    d /= np.linalg.norm(d, axis=2, keepdims=True)
    score = []
    for side in (1, -1):
        e = d if side > 0 else d - 2 * (d * n[:, None]).sum(2, keepdims=True) * n[:, None]
        hit = scene.run((np.repeat(o + n * side * 4e-4, RAYS, 0)).astype("f4"), e.reshape(-1, 3).astype("f4"))
        score.append(((hit < 0) & (e.reshape(-1, 3)[:, 1] > -.05)).mean())
    if score[1] > .03 and score[1] > 3 * score[0]:
        P[:] = P[:, ::-1].copy()
        N[:] = -N[:, ::-1]
        flipped.append(name)
data.tofile(base + ".bin")
print("[LISTO] piezas volteadas:", len(flipped), "de", len(parts), sorted(set(flipped)))
