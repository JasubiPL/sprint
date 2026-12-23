"""
build_race.py - Aplica en orden todos los scripts de la carrera a una copia

    blender -b ENTRADA.blend --python-exit-code 1 --python build_race.py -- SALIDA.blend

ENTRADA es la escena base que genera compose_scene.py. Cada
script anota su registro junto a ENTRADA. Si alguno falla no se guarda nada.
"""

import runpy
import sys
from pathlib import Path

import bpy

ETAPAS = (
    ("race_choreography.py", "coreografia_registro.txt"),
    ("wheel_spin.py", "giro_llantas_registro.txt"),
    ("f1_track_realism.py", "pista_realista_registro.txt"),
    ("mclaren_air_brake.py", "aerofreno_registro.txt"),
    ("camera_fixes.py", None),
    ("race_lighting.py", None),
)
FALLOS = ("[ERROR]", "[NO SE PUDO]", "[RESTAURADO]", "ERROR", "NO SE PUDO")

salida = Path(sys.argv[-1]).resolve()
entrada = Path(bpy.data.filepath)
if salida.suffix != ".blend" or salida.exists():
    raise SystemExit(f"SALIDA debe ser un .blend que no exista: {salida}")

bpy.context.window.scene = bpy.data.scenes["Scene"]
for script, registro in ETAPAS:
    runpy.run_path(str(Path(__file__).resolve().parent / script), run_name="__main__")
    if registro:
        ultimo = (entrada.parent / registro).read_text(encoding="utf-8").split("=====")[-1]
        malas = [linea for linea in ultimo.splitlines() if linea.startswith(FALLOS)]
        if malas:
            raise RuntimeError(f"{script}: {malas[:3]}")
    print("ETAPA", script, "correcta", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(salida), copy=True)
print("GUARDADO", salida)
