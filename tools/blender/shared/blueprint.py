"""Compare an aircraft with its blueprint, view by view, on the same pixels.

Each drawing is measured once in FRAMES: silhouette boxes in blueprint pixels and the length in metres that
gives the scale. `to_metres` turns pixels into metres and `sheet` lays the model renders exactly where the
blueprint has its own views, so both images can be flipped or blended.

    python tools/blender/shared/blueprint.py assets/vehicles/<marca>/<modelo> --views CARPETA --out CARPETA
"""
import argparse
from pathlib import Path

import numpy as np

VIEWS = ('top', 'side', 'front', 'rear')
NOSE = 3.10     # every aircraft has its nose tip at this X
KEEL = .64      # and its belly at this Z
# length in metres, nose direction in the plan and box (x, y, width, height) of each silhouette
FRAMES = {
    '458-italia-2010': (5.90, 'up', (124, 73, 523, 475), (816, 169, 665, 207), (37, 755, 699, 145), (805, 705, 692, 194)),
    '488-gtb-2015': (5.90, 'up', (131, 71, 507, 486), (820, 212, 653, 169), (51, 726, 667, 189), (813, 726, 677, 183)),
    '720s-2017': (5.90, 'down', (37, 49, 710, 590), (787, 194, 725, 271), (31, 723, 716, 229), (788, 723, 718, 229)),
    '750s-2023': (6.58, 'left', (44, 24, 677, 502), (784, 151, 882, 249), (26, 650, 781, 238), (865, 651, 780, 224)),
    'mustang-dark-horse-sc-2026': (6.00, 'up', (159, 31, 448, 558), (758, 222, 738, 164), (32, 720, 699, 198), (784, 719, 722, 189)),
    'camaro-zl1-1le-2018': (5.40, 'down', (35, 48, 699, 513), (790, 184, 724, 219), (34, 701, 700, 224), (802, 699, 699, 219)),
    'charger-srt-hellcat-redeye-2023': (5.90, 'up', (126, 45, 473, 569), (750, 236, 663, 175), (44, 773, 638, 190), (768, 773, 636, 190)),
    'challenger-srt-demon-170-2023': (5.86, 'up', (146, 37, 473, 525), (798, 215, 705, 182), (41, 711, 684, 209), (810, 712, 687, 209)),
    'seal-2022': (4.90, 'up', (48, 42, 743, 437), (879, 147, 750, 199), (44, 599, 753, 237), (879, 631, 752, 247)),
    'yangwang-u9-2024': (5.50, 'up', (25, 34, 719, 497), (795, 149, 720, 248), (21, 636, 726, 285), (791, 636, 725, 249)),
}

# dividing lines of the sheet: x of the upper row, x of the lower row, y
SPLITS = {
    '458-italia-2010': (765, 765, 600),
    '488-gtb-2015': (767, 767, 608),
    '720s-2017': (765, 765, 668),
    '750s-2023': (762, 835, 580),
    'mustang-dark-horse-sc-2026': (738, 750, 623),
    'camaro-zl1-1le-2018': (767, 767, 599),
    'charger-srt-hellcat-redeye-2023': (724, 724, 656),
    'challenger-srt-demon-170-2023': (760, 760, 617),
    'seal-2022': (837, 837, 514),
    'yangwang-u9-2024': (768, 768, 569),
}


def to_metres(model):
    """2 x 3 matrices from blueprint pixels to metres: plan (x, y), profile (x, z), front and rear (y, z)."""
    length, nose, *boxes = FRAMES[model]
    (x, y, w, h), side, front, rear = boxes
    s = length/(w if nose == 'left' else h)
    span = s*(h if nose == 'left' else w)
    out = {'top': {'up': ((0, -s, NOSE+s*y), (-s, 0, s*(x+w/2))),
                   'down': ((0, s, NOSE-s*(y+h)), (s, 0, -s*(x+w/2))),
                   'left': ((-s, 0, NOSE+s*x), (0, s, -s*(y+h/2)))}[nose]}
    x, y, w, h = side
    q = length/w
    out['side'] = ((-q, 0, NOSE+q*x), (0, -q, KEEL+q*(y+h)))
    for name, (x, y, w, h), k in (('front', front, 1), ('rear', rear, -1)):
        q = span/w
        out[name] = ((k*q, 0, -k*q*(x+w/2)), (0, -q, KEEL+q*(y+h)))
    return {k: np.array(v, float) for k, v in out.items()}, span


def panels(size, model):
    """Rectangles of the four views."""
    width, height = size
    x1, x2, y = SPLITS[model]
    return {'top': (0, 0, x1, y), 'side': (x1, 0, width, y), 'front': (0, y, x2, height), 'rear': (x2, y, width, height)}


def silhouette(image):
    """Pixels that differ from the light paper, without the thin guide lines."""
    import cv2
    colour = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(float)
    lab = colour
    flat = lab.reshape(-1, 3)
    d0 = lab-np.median(flat[flat[:, 0] > 195], 0)
    d = np.abs(d0)
    m = ((d[..., 0] > 26) | (d[..., 1] > 9) | (d[..., 2] > 12)).astype('u1')
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), 'u1'))
    n, lab, stat, _ = cv2.connectedComponentsWithStats(m)
    big = sorted((i for i in range(1, n) if stat[i, 2] < image.shape[1]*.6), key=lambda i: -stat[i, 4])[:4]
    solid = np.isin(lab, big)
    # Light paint inside an outline looks like paper: only gaps with the exact paper colour are real holes.
    n, gaps, stat, _ = cv2.connectedComponentsWithStats((~solid).astype('u1'), connectivity=4)
    outside = {gaps[0, 0], gaps[-1, -1], gaps[0, -1], gaps[-1, 0]}
    for i in range(1, n):
        if i in outside or stat[i, 4] > image.shape[0]*image.shape[1]*.2:
            continue
        ring = cv2.dilate((gaps == i).astype('u1'), np.ones((15, 15), 'u1')) > 0
        paper = np.median(d0[ring & ~solid], 0) if (ring & ~solid).any() else (0, 0, 0)
        if stat[i, 4] < 30 or np.linalg.norm(paper) > 5.5:
            solid |= gaps == i
    return solid


def main():
    import cv2
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('vehicle', type=Path)
    cli.add_argument('--views', type=Path, required=True, help='folder with sheet_top.png, sheet_side.png...')
    cli.add_argument('--out', type=Path, required=True)
    a = cli.parse_args()
    model = a.vehicle.name
    paper = cv2.imread(str(a.vehicle/'concepts/flight/blueprint.webp'))
    h, w = paper.shape[:2]
    k = 2
    big = cv2.resize(paper, (w*k, h*k), interpolation=cv2.INTER_CUBIC)
    sheet = np.full_like(big, (214, 213, 212))
    mask = np.zeros((h*k, w*k), bool)
    for v, (x0, y0, x1, y1) in panels((w, h), model).items():
        r = cv2.imread(str(a.views/f'sheet_{v}.png'), cv2.IMREAD_UNCHANGED)
        if r is None:
            continue
        r = cv2.resize(r, ((x1-x0)*k, (y1-y0)*k), interpolation=cv2.INTER_AREA).astype(float)
        al = r[..., 3:]/255
        box = (slice(y0*k, y1*k), slice(x0*k, x1*k))
        sheet[box] = np.clip(r[..., :3]*al+sheet[box]*(1-al), 0, 255)     # renders are stored premultiplied off
        mask[box] = al[..., 0] > .5
        cv2.rectangle(sheet, (x0*k+6, y0*k+6), (x1*k-6, y1*k-6), (120, 120, 120), 2)
    draw = silhouette(paper)
    small = cv2.resize(mask.astype('u1'), (w, h), interpolation=cv2.INTER_AREA) > 0
    score = {}
    for v, (x0, y0, x1, y1) in panels((w, h), model).items():
        p, q = draw[y0:y1, x0:x1], small[y0:y1, x0:x1]
        score[v] = round(float(100*(p & q).sum()/max((p | q).sum(), 1)), 1)
    # overlay: blueprint only in red, model only in blue, shared area in grey
    over = np.full((h, w, 3), 245, 'u1')
    over[draw & small] = (190, 190, 190)
    over[draw & ~small] = (60, 60, 235)
    over[small & ~draw] = (235, 130, 40)
    a.out.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(a.out/'sheet.png'), sheet)
    cv2.imwrite(str(a.out/'overlay.png'), over)
    cv2.imwrite(str(a.out/'pair.png'), np.vstack([big, sheet]) if w > h*1.6 else np.hstack([big, sheet]))
    print(model, 'overlap %', score)


if __name__ == '__main__':
    main()
