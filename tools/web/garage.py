#!/usr/bin/env python3
"""
garage.py - Renderiza el taller del menu con cada auto

    python3 tools/web/garage.py [--blender RUTA] [--only f458]

Deja en web/garage/ dos imagenes por auto, con pintura negra (-k) y blanca (-w), su perfil para la lista
(-side) y la tabla de color comun (lut.png). El juego mezcla las dos primeras para obtener cualquier color.
Necesita los .blend que crea build.py. Tarda cerca de un minuto y medio por auto.
"""

import argparse
import os
import shutil
import subprocess
from pathlib import Path

from PIL import Image

from build import CARS, MAC, ROOT

OUT = ROOT / "web/garage"


def main():
    p = argparse.ArgumentParser(description="Renderiza el taller del menu")
    p.add_argument("--blender", default=os.getenv("BLENDER") or shutil.which("blender") or MAC)
    p.add_argument("--only", choices=CARS, help="renderiza un solo auto")
    a = p.parse_args()
    heavy = Path(os.getenv("SPRINT_HEAVY", ROOT / "_out")).resolve()
    raw = heavy / "web/garage"
    raw.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for key, (folder, name, _) in CARS.items():
        if a.only and key != a.only:
            continue
        views = "menu,side" if (OUT / "lut.png").exists() else "lut,menu,side"
        env = {**os.environ, "SPRINT_HEAVY": str(heavy), "OUT": str(raw), "NAME": key, "VIEWS": views,
               "WIDTH": "1440", "SAMPLES": os.getenv("SAMPLES", "44")}
        subprocess.run([a.blender, "-b", str(heavy / "assets/vehicles" / folder / name), "--python-exit-code", "1",
                        "-P", str(ROOT / "tools/blender/garage.py")], cwd=ROOT, env=env, check=True)
        for f in ([raw / "lut.png"] if "lut" in views else []) + [raw / f"{key}-k.webp", raw / f"{key}-w.webp"]:
            shutil.copy(f, OUT / f.name)
        side = Image.open(raw / f"{key}-side.png")
        side = side.crop(side.getchannel("A").point(lambda v: 255 * (v > 20)).getbbox())
        side.resize((360, round(360 * side.height / side.width)), Image.LANCZOS).save(OUT / f"{key}-side.webp", quality=84, method=6)
        print("[LISTO]", key, flush=True)


if __name__ == "__main__":
    main()
