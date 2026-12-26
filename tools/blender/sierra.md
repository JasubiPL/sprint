# Sierra Alta en Cycles

El visor web exporta la carretera, los postes, los espectadores, las señales y el terreno a GLB. Abre `web/sierra.html` desde el servidor con los modelos locales disponibles y pulsa Exportar GLB. Conserva el archivo fuera del repositorio. Las coordenadas de las diez cámaras en `sierra_views.json` usan metros en Blender con Z vertical. Cada fila contiene posición, objetivo y focal en milímetros.

## Reproducir el lote

Desde la raíz con Python 3.13, bpy 5.3.1 y NumPy, ejecuta lo siguiente. Sustituye las rutas de ejemplo por las de tu carpeta de trabajo.

```sh
python tools/blender/sierra_assets.py _out/polyhaven
python tools/blender/sierra_render.py _out/Sierra-Alta.glb _out/polyhaven _out/pruebas 960 18 1,5,6,9
python tools/blender/sierra_render.py _out/Sierra-Alta.glb _out/polyhaven _out/final 1920 256
python tools/review/camera_finish.py _out/final/01-Meta.png _out/final/01-Meta.jpg 1
```

El último paso usa OpenCV y una semilla igual al número de toma. Conserva los PNG de 16 bits. El archivo temporal `sierra-base.glb` se escribe en la carpeta de materiales. Usa una carpeta distinta para cada ejecución simultánea.

Con NVIDIA se elige OptiX. La variable `CYCLES_BACKEND` permite cambiar el backend de Cycles. `CROP=0.28,0.72,0.0,0.34` recorta la zona inferior central para revisar el firme. Quita esa variable antes del lote final.

## Materiales y límites

Recursos CC0 de Poly Haven usados en las tomas

- [Driving School](https://polyhaven.com/a/driving_school), HDRI de 8K.
- [Asphalt Track](https://polyhaven.com/a/asphalt_track), color, rugosidad y relieve de 4K.
- [Rock Face 03](https://polyhaven.com/a/rock_face_03) y [Forest Ground 04](https://polyhaven.com/a/forest_ground_04), mapas de 2K.

La escena de fotografía conserva el eje, desnivel de la carretera y posiciones del público. Sustituye los planos de los árboles por tres coníferas procedurales con ramas, añade hierba y desgaste, y reduce al 64 % la escala vertical de la malla de cumbres lejanas para dejar entrar más cielo. El material de distancia simula la pérdida de contraste en el aire. Estos cambios solo afectan a los renders. El público mantiene las poses del GLB.

## Iteraciones

1. Meta a 800 px, 12 muestras. El pórtico quedó a contraluz, las cumbres ocuparon todo el cielo y faltaba separación entre planos.
2. Diez pruebas a 704 px. Se giró el HDRI a −10°, se bajó la silueta lejana y se añadió perspectiva atmosférica. El firme se veía uniforme y los márgenes, desnudos.
3. Pruebas a 960 px y recorte de meta a 1920 px con 40 muestras. Se añadieron hierbas, diferencias de tono y rodadas suaves. Las marcas dejaron de proyectar sombras sobre el pavimento.
4. Lote en AgX Medium High Contrast con exposición +0,35, muestreo adaptativo hasta 256, umbral 0,012, 12 rebotes máximos y Open Image Denoise con color, albedo y normales. El encuadre final de la recta se cerró a 36 mm para excluir una copa de árbol del HDRI por encima de la montaña. Queda pendiente la valoración visual del usuario.
