"""Trace the shield of the JasubiP logo, without its lettering, into polygons.

uv run --with opencv-python-headless --with numpy python tools/branding/trace_shield.py <jasubip-horizontal.png>
Output units: shield height = 1, origin at its centre, Y up.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

SCALE, STROKE = 3, 3          # supersampling and extra pixels per side for the thin eagle lines
alpha = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED)[..., 3]
columns = np.flatnonzero(alpha.max(axis=0))
gaps = np.flatnonzero(np.diff(columns) > 20)
shield = alpha[:, columns[0]:columns[gaps[0]]+1]      # first block before the lettering
shield = cv2.copyMakeBorder(shield, 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=0)
big = cv2.resize(shield, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_CUBIC)
big = (cv2.GaussianBlur(big, (0, 0), SCALE*.9) > 127).astype(np.uint8)

count, labels, stats, _ = cv2.connectedComponentsWithStats(big)
frame = np.zeros_like(big)
for i in range(1, count):
    if stats[i, cv2.CC_STAT_HEIGHT] > big.shape[0]*.18 and stats[i, cv2.CC_STAT_AREA] > big.size*.012:
        frame[labels == i] = 1
eagle = cv2.dilate(big & ~frame & 1, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*STROKE*SCALE+1,)*2))
rows, cols = np.nonzero(frame)
top, bottom, left, right = rows.min(), rows.max(), cols.min(), cols.max()
height = bottom-top


def trace(mask, eps):
    found, tree = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    shapes = {}
    for i, (c, link) in enumerate(zip(found, tree[0])):
        if cv2.contourArea(c) < 60:
            continue
        p = cv2.approxPolyDP(c, eps, True)[:, 0].astype(float)
        loop = [[round((x-(left+right)/2)/height, 5), round(((top+bottom)/2-y)/height, 5)] for x, y in p]
        # Each shape is [outline, hole, hole, ...].
        shapes.setdefault(i if link[3] < 0 else link[3], []).insert(0 if link[3] < 0 else 99, loop)
    return list(shapes.values())


hull = cv2.approxPolyDP(cv2.convexHull(np.vstack([c for c in cv2.findContours(frame, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]])), 5, True)[:, 0]
data = {'name': 'JasubiP shield', 'owner': 'JasubiP', 'frame': trace(frame, 2.0), 'eagle': trace(eagle, 1.6),
        'plate': [[round((x-(left+right)/2)/height, 5), round(((top+bottom)/2-y)/height, 5)] for x, y in hull.astype(float)]}
out = Path(__file__).resolve().parents[2] / 'assets/branding/jasubip-shield.json'
out.write_text(json.dumps(data, separators=(',', ':'))+'\n', encoding='utf-8')
print('frame', len(data['frame']), 'eagle', len(data['eagle']), 'plate', len(data['plate']),
      'points', sum(len(l) for s in data['frame']+data['eagle'] for l in s), 'aspect', round((right-left)/height, 3))
