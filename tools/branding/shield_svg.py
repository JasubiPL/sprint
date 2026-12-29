"""Write the JasubiP shield as an SVG for the web game.

python3 tools/branding/shield_svg.py
Reads assets/branding/jasubip-shield.json (height = 1, Y up) and writes web/icons/jasubip.svg.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
art = json.loads((ROOT/'assets/branding/jasubip-shield.json').read_text(encoding='utf-8'))
loops = [loop for part in ('frame', 'eagle') for shape in art[part] for loop in shape]
H = 200
xs, ys = [p[0] for l in loops for p in l], [-p[1] for l in loops for p in l]
x0, y0, w, h = min(xs)*H, min(ys)*H, (max(xs)-min(xs))*H, (max(ys)-min(ys))*H
path = ''.join('M'+'L'.join(f'{x*H-x0:.1f} {-y*H-y0:.1f}' for x, y in loop)+'Z' for loop in loops)
out = ROOT/'web/icons/jasubip.svg'
out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.1f} {h:.1f}"><path fill="#f6f3ec" fill-rule="evenodd" d="{path}"/></svg>\n', encoding='utf-8')
print(out.relative_to(ROOT), f'{w:.0f} x {h:.0f}', out.stat().st_size, 'bytes')
