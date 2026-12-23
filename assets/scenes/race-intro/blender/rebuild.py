#!/usr/bin/env python3
"""
rebuild.py - Reconstruye la carrera completa desde los scripts del repo

    python3 assets/scenes/race-intro/blender/rebuild.py [--blender RUTA] [--out CARPETA]

Genera los cinco autos, la pista, la escena base y la carrera animada. No hace
falta ningun .blend previo ni descargar nada. Los archivos van a CARPETA, que por
defecto es $SPRINT_HEAVY o _out/. Lo que ya exista se reutiliza; --force lo rehace.
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[3]
AUTOS = (     # en el orden que espera compose_scene.py
    ("ford/mustang-dark-horse-sc-2026", "Dark-Horse-SC-2026.blend"),
    ("ferrari/458-italia-2010", "Ferrari-458-Italia-2010.blend"),
    ("ferrari/488-gtb-2015", "Ferrari-488-GTB-2015.blend"),
    ("mclaren/720s-2017", "McLaren-720S-2017.blend"),
    ("mclaren/750s-2023", "McLaren-750S-2023.blend"),
)
MAC = "/Applications/Blender.app/Contents/MacOS/Blender"


def main():
    p = argparse.ArgumentParser(description="Reconstruye la intro de carrera")
    p.add_argument("--blender", default=os.getenv("BLENDER") or shutil.which("blender") or MAC)
    p.add_argument("--out", type=Path, default=Path(os.getenv("SPRINT_HEAVY", RAIZ / "_out")))
    p.add_argument("--force", action="store_true", help="rehace tambien los autos y la pista")
    a = p.parse_args()
    if not (shutil.which(a.blender) or Path(a.blender).exists()):
        sys.exit(f"No encuentro Blender en {a.blender}; indica la ruta con --blender")
    out = a.out.resolve()
    carpeta = out / "assets/scenes/race-intro"
    carpeta.mkdir(parents=True, exist_ok=True)
    # El Mustang solo guarda con SAVE y siempre hace una vista: que sea minima.
    entorno = {**os.environ, "SPRINT_HEAVY": str(out), "SAVE": "1", "VIEWS": "front",
               "WIDTH": "64", "SAMPLES": "1"}

    def blender(titulo, destino, *orden, reutilizar=False):
        if reutilizar and destino.exists() and not a.force:
            print(f"[YA ESTA] {titulo}: {destino}", flush=True)
            return
        destino.unlink(missing_ok=True)
        inicio = time.time()
        registro = carpeta / f"{destino.stem}.log"
        with open(registro, "w", encoding="utf-8") as salida:
            codigo = subprocess.run([a.blender, "-b", *map(str, orden)], cwd=RAIZ, env=entorno,
                                    stdout=salida, stderr=subprocess.STDOUT).returncode
        if codigo or not destino.exists():
            sys.exit(f"[ERROR] {titulo}: mira {registro}")
        print(f"[HECHO] {titulo} ({time.time() - inicio:.0f} s)", flush=True)

    estricto = ("--python-exit-code", "1", "--python")
    autos = []
    for ruta, archivo in AUTOS:
        autos.append(out / "assets/vehicles" / ruta / archivo)
        blender(ruta, autos[-1], "--factory-startup", *estricto,
                RAIZ / "assets/vehicles" / ruta / "blender/model.py", reutilizar=True)
    pista, base, carrera = (carpeta / n for n in ("Pista_F1.blend", "base.blend", "race.blend"))
    blender("pista", pista, "--factory-startup", *estricto, AQUI / "f1_track.py", "--", pista,
            reutilizar=True)
    blender("escena base", base, "--factory-startup", *estricto, AQUI / "compose_scene.py",
            "--", *autos, pista, base)
    blender("carrera", carrera, base, *estricto, AQUI / "build_race.py", "--", carrera)
    print(f"[LISTO] {carrera}")


if __name__ == "__main__":
    main()
