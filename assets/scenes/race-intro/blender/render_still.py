"""
render_still.py - Cuadros sueltos de la carrera con Cycles y el acabado fotografico

    blender -b CARRERA.blend --python-exit-code 1 --python render_still.py -- \
        SALIDA.png [--frames 1,225] [--width 1920] [--samples 128] [--crop x0,x1,y0,y1]

Con varios cuadros anade el numero al nombre. Escribe cuanto tardo cada uno. --crop
renderiza solo esa zona (de 0 a 1, desde abajo a la izquierda). No guarda el .blend.
"""

import argparse
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import race_realism

p = argparse.ArgumentParser()
p.add_argument("salida", type=Path)
p.add_argument("--frames", default="1")
p.add_argument("--width", type=int, default=1920)
p.add_argument("--samples", type=int, default=128)
p.add_argument("--crop")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])

inicio = time.time()
escena = bpy.data.scenes["Scene"]
cuadros = [int(c) for c in a.frames.split(",")]
escena.frame_set(cuadros[0])
race_realism.main()
render = escena.render
render.resolution_x, render.resolution_y = a.width, round(a.width * 9 / 16)
render.resolution_percentage = 100
render.image_settings.media_type = 'IMAGE'
render.image_settings.file_format = 'PNG'
render.image_settings.color_depth = '16'
escena.cycles.samples = a.samples
if a.crop:
    render.use_border = render.use_crop_to_border = True
    (render.border_min_x, render.border_max_x,
     render.border_min_y, render.border_max_y) = map(float, a.crop.split(","))
print(f"[TIEMPO] preparar: {time.time() - inicio:.1f} s", flush=True)
for cuadro in cuadros:
    escena.frame_set(cuadro)
    race_realism.camara(escena)
    salida = a.salida if len(cuadros) == 1 else a.salida.with_stem(f"{a.salida.stem}-{cuadro:04d}")
    render.filepath = str(salida.resolve())
    inicio = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[TIEMPO] cuadro {cuadro}: {time.time() - inicio:.1f} s", flush=True)
