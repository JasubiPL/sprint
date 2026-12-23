"""
preview_720p.py - Vista previa rapida de movimiento y camaras (Workbench, 1280x720)

    blender -b CARRERA.blend --python-exit-code 1 --python preview_720p.py -- CARPETA SALIDA.mp4

Renderiza una imagen por cuadro en CARPETA y las une en un MP4 H.264. No muestra
luces, reflejos ni desenfoque, y no guarda el .blend. Unos 2 min en una Apple M1.
"""

import sys
from pathlib import Path

import bpy

carpeta, video = (Path(p).resolve() for p in sys.argv[-2:])
escena = bpy.data.scenes["Scene"]
bpy.context.window.scene = escena
inicio, fin = escena.frame_start, escena.frame_end

render = escena.render
render.engine = 'BLENDER_WORKBENCH'
render.resolution_x, render.resolution_y, render.resolution_percentage = 1280, 720, 100
render.use_motion_blur = False
render.use_persistent_data = True      # diez veces mas rapido que cuadro a cuadro
sombreado = escena.display.shading
sombreado.light, sombreado.color_type = 'STUDIO', 'MATERIAL'
sombreado.show_shadows = sombreado.show_cavity = False
sombreado.background_type = 'VIEWPORT'
sombreado.background_color = (0.45, 0.6, 0.78)
escena.display.render_aa = '8'
escena.view_settings.view_transform, escena.view_settings.look = 'Standard', 'None'
escena.view_settings.exposure = 0.9
render.use_stamp = True                # numero de cuadro abajo a la izquierda
for propiedad in render.bl_rna.properties:
    if propiedad.identifier.startswith("use_stamp_"):
        setattr(render, propiedad.identifier, propiedad.identifier == "use_stamp_frame")
render.stamp_font_size = 18
render.image_settings.media_type = 'IMAGE'
render.image_settings.file_format = 'JPEG'
render.image_settings.quality = 92
render.filepath = f"{carpeta}/"
bpy.ops.render.render(animation=True)

# Montaje en una escena vacia para no recargar los autos.
montaje = bpy.data.scenes.new("Vista previa")
bpy.context.window.scene = montaje
cuadros = [carpeta / f"{f:04d}.jpg" for f in range(inicio, fin + 1)]
tira = montaje.sequence_editor_create().strips.new_image(
    "Vista previa", str(cuadros[0]), channel=1, frame_start=1)
for cuadro in cuadros[1:]:
    tira.elements.append(cuadro.name)
tira.frame_final_duration = len(cuadros)
montaje.frame_start, montaje.frame_end = 1, len(cuadros)
montaje.view_settings.view_transform = 'Standard'
salida = montaje.render
salida.resolution_x, salida.resolution_y, salida.resolution_percentage = 1280, 720, 100
salida.fps = render.fps
salida.image_settings.media_type = 'VIDEO'
salida.image_settings.file_format = 'FFMPEG'
salida.ffmpeg.format, salida.ffmpeg.codec = 'MPEG4', 'H264'
salida.ffmpeg.constant_rate_factor = 'MEDIUM'
salida.ffmpeg.gopsize = 24
salida.ffmpeg.audio_codec = 'NONE'
salida.filepath = str(video)
bpy.ops.render.render(animation=True)
print("LISTO", video)
