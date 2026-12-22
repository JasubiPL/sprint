# Entorno

El ejemplo se probó con Blender 5.3.1 como módulo de Python 3.13:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    ·    Mac y Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Ejemplo que funciona

```bash
# Prueba rápida: muestras, ancho y archivo de salida
python tools/blender/example/corner_still.py 10 640 _out/test.png

# Calidad final
python tools/blender/example/corner_still.py 128 1920 _out/final.png
python tools/review/camera_finish.py _out/final.png _out/final.jpg
```

Usa la GPU (OptiX, CUDA, Metal o HIP) si la encuentra; si no, la CPU. Solo se ha probado en CPU.

| Archivo | Qué trae |
| --- | --- |
| `car_base.py` | Forma por secciones, atlas de pintura y piezas básicas |
| `car_detail.py` | Autos completos: pintura, vidrio, faros, ruedas, cabina y piloto |
| `track_kit.py` | Línea central, cintas, valla, anuncios y árboles |
| `corner_still.py` | Escena, público, asfalto, humo, sol y cámara |

**Es código de exploración, denso y con medidas fijas.** Sirve como punto de partida y banco de técnicas; el primer vehículo real debe salir en módulos limpios.

`SPRINT_HEAVY` es la carpeta fuera del repo para lo pesado. Falta elegir la ruta.
