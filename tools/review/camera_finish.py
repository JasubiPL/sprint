"""Acabado de cámara muy sutil para renders finales. Nunca lo uses en renders de control.

python tools/review/camera_finish.py <render.png> <salida.jpg|png|webp> [semilla]
"""
import sys

import cv2
import numpy as np

if len(sys.argv) < 3:
    sys.exit(__doc__)
img = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED)
if img is None or img.ndim != 3:
    sys.exit(f'No se pudo leer {sys.argv[1]}')
img = img[:, :, :3].astype(np.float32) / np.iinfo(img.dtype).max
h, w = img.shape[:2]
k = max(h, w) / 1920


def scaled(ch, s):
    m = np.float32([[s, 0, (1 - s) * w / 2], [0, s, (1 - s) * h / 2]])
    return cv2.warpAffine(ch, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


img = cv2.merge([scaled(img[:, :, 0], .99945), img[:, :, 1], scaled(img[:, :, 2], 1.00055)])  # aberración
img = cv2.GaussianBlur(img, (0, 0), .55 * k)                                                  # lente
hot = cv2.resize(np.maximum(img - .82, 0), (w // 4, h // 4), interpolation=cv2.INTER_AREA)
glow = (cv2.GaussianBlur(hot, (0, 0), 5 * k) + cv2.GaussianBlur(hot, (0, 0), 22 * k)) * .5
img += cv2.resize(glow, (w, h)) * .55                                                         # resplandor
y, x = np.mgrid[0:h, 0:w].astype(np.float32)
r2 = ((x - w / 2) ** 2 + (y - h / 2) ** 2) / ((w / 2) ** 2 + (h / 2) ** 2)
img *= (1 - .16 * r2 ** 1.3)[..., None]                                                       # viñeta
rng = np.random.default_rng(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
n = cv2.GaussianBlur(rng.normal(size=(h, w, 3)).astype(np.float32), (0, 0), .6 * k) * 1.7 * k
n = n.mean(2, keepdims=True) * 1.4 + n * .45
lum = np.clip(img.mean(2, keepdims=True), 0, 1)
img += n * (.0045 + .006 * (1 - lum) * np.sqrt(lum + .02))                                    # grano
out = (np.clip(img, 0, 1) * 255 + rng.random((h, w, 1), np.float32)).clip(0, 255).astype(np.uint8)
if not cv2.imwrite(sys.argv[2], out):
    sys.exit(f'No se pudo guardar {sys.argv[2]}')
print(sys.argv[2])
