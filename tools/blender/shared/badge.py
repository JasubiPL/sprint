"""Backlit JasubiP shield, projected on any body surface."""
import json
from pathlib import Path

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from vehicle_geometry import mesh, panel, line

DATA = Path(__file__).resolve().parents[3] / 'assets/branding/jasubip-shield.json'


def shield(name, project, center, height, mirror, plate, light, rim, relief=.004):
    """project(y, z, d) returns a body point pushed d metres outwards.

    mirror is -1 when the reader's right is -Y (nose) and 1 when it is +Y (tail).
    """
    art = json.loads(DATA.read_text(encoding='utf-8'))
    place = lambda u, v, d: project(center[0]+mirror*u*height, center[1]+v*height, d)
    outline = [(u*1.075, v*1.065) for u, v in art['plate']]
    border = panel(name+' plate', outline, lambda u, v: place(u, v, .004), plate, None, .002, .10, 13)
    line(name+' rim', border, .0022, rim, True)
    for part in ('frame', 'eagle'):
        verts, faces = [], []
        for shape in art[part]:
            flat = [p for loop in shape for p in loop]
            base = len(verts)
            verts += [place(u, v, .005+relief) for u, v in flat]
            faces += [tuple(base+i for i in tri) for tri in
                      tessellate_polygon([[Vector((u, v, 0)) for u, v in loop] for loop in shape])]
            # Side walls give the letters-free artwork a real edge.
            start = 0
            for loop in shape:
                n, back = len(loop), len(verts)
                verts += [place(u, v, .003) for u, v in loop]
                faces += [(base+start+i, base+start+(i+1) % n, back+(i+1) % n, back+i) for i in range(n)]
                start += n
        mesh(f'{name} {part}', verts, faces, light, False)
