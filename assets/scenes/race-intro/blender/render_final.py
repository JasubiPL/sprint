"""
render_final.py - Render final de la intro (EEVEE, 1920x1080, H.264)

    blender -b CARRERA.blend --python-exit-code 1 --python render_final.py -- CARPETA SALIDA.mp4 [INICIO FIN]

Guarda un PNG por cuadro en CARPETA y los une en un MP4. Si se interrumpe, al
repetir el comando continua donde iba: solo rehace los cuadros que falten. Con
INICIO y FIN renderiza ese tramo y no monta el video. No guarda el .blend.
"""

import sys
from pathlib import Path

import bpy

argumentos = sys.argv[sys.argv.index("--") + 1:]
carpeta, video = (Path(p).resolve() for p in argumentos[:2])
carpeta.mkdir(parents=True, exist_ok=True)
escena = bpy.data.scenes["Scene"]
bpy.context.window.scene = escena
inicio, fin = escena.frame_start, escena.frame_end
tramo = [int(v) for v in argumentos[2:4]] or [inicio, fin]

for archivo in carpeta.glob("*.png"):
    if archivo.stat().st_size == 0:      # cuadro a medias de un corte anterior
        archivo.unlink()
render = escena.render
render.resolution_x, render.resolution_y, render.resolution_percentage = 1920, 1080, 100
render.use_persistent_data = True
render.use_overwrite, render.use_placeholder = False, False
render.image_settings.media_type = 'IMAGE'
render.image_settings.file_format = 'PNG'
render.filepath = f"{carpeta}/"
escena.frame_start, escena.frame_end = tramo
bpy.ops.render.render(animation=True)

if tramo == [inicio, fin]:
    cuadros = [carpeta / f"{f:04d}.png" for f in range(inicio, fin + 1)]
    faltan = [c.name for c in cuadros if not c.exists()]
    if faltan:
        raise SystemExit(f"faltan {len(faltan)} cuadros: {faltan[:5]}")
    montaje = bpy.data.scenes.new("Montaje")
    bpy.context.window.scene = montaje
    tira = montaje.sequence_editor_create().strips.new_image(
        "Carrera", str(cuadros[0]), channel=1, frame_start=1)
    for cuadro in cuadros[1:]:
        tira.elements.append(cuadro.name)
    tira.frame_final_duration = len(cuadros)
    montaje.frame_start, montaje.frame_end = 1, len(cuadros)
    montaje.view_settings.view_transform = 'Standard'    # el color ya va en los PNG
    salida = montaje.render
    salida.resolution_x, salida.resolution_y, salida.resolution_percentage = 1920, 1080, 100
    salida.fps = render.fps
    salida.image_settings.media_type = 'VIDEO'
    salida.image_settings.file_format = 'FFMPEG'
    salida.ffmpeg.format, salida.ffmpeg.codec = 'MPEG4', 'H264'
    salida.ffmpeg.constant_rate_factor = 'HIGH'
    salida.ffmpeg.gopsize = 12
    salida.ffmpeg.audio_codec = 'NONE'
    salida.filepath = str(video)
    bpy.ops.render.render(animation=True)
    print("LISTO", video)
