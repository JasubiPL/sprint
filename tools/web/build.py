#!/usr/bin/env python3
"""
build.py - Construye los recursos del juego web desde los scripts del repo

    python3 tools/web/build.py [--blender RUTA] [--force] [--only f458]

Genera cada auto en Blender, lo reduce a tres niveles de detalle, hornea su
oclusion y lo deja en web/cars/. Tambien hornea las texturas en web/tex/.
Usa el ejecutable de Blender o, si no lo encuentra, el modulo bpy de pip.
Los intermedios y los GLB van a $SPRINT_HEAVY o _out/. Nada de esto sube al repo.
"""

import argparse
import base64
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAC = "/Applications/Blender.app/Contents/MacOS/Blender"
CARS = {
    "mustang": ("ford/mustang-dark-horse-sc-2026", "Dark-Horse-SC-2026.blend", "MUST_DH_2026"),
    "f458": ("ferrari/458-italia-2010", "Ferrari-458-Italia-2010.blend", "Ferri_458_Italia"),
    "f488": ("ferrari/488-gtb-2015", "Ferrari-488-GTB-2015.blend", "Ferri_488_GTB"),
    "c720": ("mclaren/720s-2017", "McLaren-720S-2017.blend", "Claren_720S"),
    "c750": ("mclaren/750s-2023", "McLaren-750S-2023.blend", "Claren_750S"),
    "u9": ("byd/yangwang-u9-2024", "Yangwang-U9-2024.blend", "VYD_Yangwang_U9"),
    "seal": ("byd/seal-2022", "Seal-2022.blend", "VYD_Seal"),
    "sf90": ("ferrari/sf90-xx-stradale-2023", "Ferrari-SF90-XX-2023.blend", "Ferri_SF90_XX"),
    "zl1": ("chevrolet/camaro-zl1-1le-2018", "Chevrolet-Camaro-ZL1-1LE-2018.blend", "Maro_ZL1_1LE"),
    "demon": ("dodge/challenger-srt-demon-170-2023", "Dodge-Challenger-SRT-Demon-170-2023.blend", "Chaleger_Demon_170"),
    "charger": ("dodge/charger-srt-hellcat-redeye-2023", "Dodge-Charger-SRT-Hellcat-Redeye-2023.blend", "Arger_Redeye"),
}
# Forma aerea de cada auto: archivo que genera su concepto en <carpeta>/concepts/flight
AIRCRAFT = {
    "mustang": "MUST-DH-2026-Aircraft.blend",
    "f458": "Ferri-458-Italia-Aircraft.blend",
    "f488": "Ferri-488-GTB-Aircraft.blend",
    "c720": "Claren-720S-Aircraft.blend",
    "c750": "Claren-750S-Aircraft.blend",
    "u9": "VYD-Yangwang-U9-Aircraft.blend",
    "seal": "VYD-Seal-Aircraft.blend",
    "sf90": "Ferri-SF90-XX-Aircraft.blend",
    "zl1": "Maro-ZL1-1LE-Aircraft.blend",
    "demon": "Chaleger-Demon-170-Aircraft.blend",
    "charger": "Arger-Redeye-Aircraft.blend",
}
# nivel: (sufijo, error maximo en mm, rayos de oclusion)
LEVELS = {"high": ("hi", 1.1, 128), "medium": ("md", 4.5, 96), "low": ("lo", 14, 64)}
# Las naves pesan una decima parte que los autos: se permiten mas detalle.
AIR_LEVELS = {"high": ("hi", .7, 128), "medium": ("md", 2.5, 96), "low": ("lo", 7, 64)}


def run(*cmd, env=None):
    print("$", *map(str, cmd), flush=True)
    subprocess.run([str(c) for c in cmd], cwd=ROOT, env=env, check=True)


def main():
    p = argparse.ArgumentParser(description="Construye los recursos del juego web")
    p.add_argument("--blender", default=os.getenv("BLENDER") or shutil.which("blender") or MAC)
    p.add_argument("--only", choices=CARS, help="construye un solo auto")
    p.add_argument("--force", action="store_true", help="rehace tambien los .blend")
    p.add_argument("--air", action="store_true", help="solo las formas aereas; usa el auto ya extraido")
    a = p.parse_args()
    has_blender = bool(shutil.which(a.blender) or Path(a.blender).exists())
    heavy = Path(os.getenv("SPRINT_HEAVY", ROOT / "_out")).resolve()
    raw, glb = heavy / "web/raw", heavy / "web/glb"
    cars, tex = ROOT / "web/cars", ROOT / "web/tex"
    for d in (raw, glb, cars, tex):
        d.mkdir(parents=True, exist_ok=True)
    # El Mustang solo guarda con SAVE y siempre hace una vista: que sea minima.
    env = {**os.environ, "SPRINT_HEAVY": str(heavy), "SAVE": "1", "VIEWS": "front",
           "WIDTH": "64", "SAMPLES": "1"}

    def blender(script, *args):
        if has_blender:
            run(a.blender, "-b", "--factory-startup", "--python-exit-code", "1",
                "--python", script, "--", *args, env=env)
        else:
            run(sys.executable, HERE / "bpy_run.py", script, "--", *args, env=env)

    def levels(key, title, table=LEVELS):
        run(sys.executable, HERE / "orient.py", raw / key)
        for level, (suffix, error, rays) in table.items():
            out = glb / f"{key}-{level}.glb"
            run("node", HERE / "simplify.mjs", raw / key, raw / f"{key}.{suffix}", error, 1)
            run(sys.executable, HERE / "pack.py", raw / f"{key}.{suffix}", raw / f"{key}.hi",
                out, title, rays)
            # En base64 dentro de un JSON: algunos alojamientos no sirven .glb.
            data = base64.b64encode(out.read_bytes()).decode()
            (cars / f"{key}-{level}.json").write_text('{"glb":"' + data + '"}')

    if not (HERE / "node_modules/meshoptimizer").exists():
        run("npm", "install", "--prefix", HERE)
    for key, (folder, name, title) in CARS.items():
        if a.only and key != a.only:
            continue
        blend = heavy / "assets/vehicles" / folder / name
        if not a.air and (a.force or not blend.exists()):
            blender(ROOT / "assets/vehicles" / folder / "blender/model.py")
        if not a.air:
            blender(HERE / "export_raw.py", blend, raw / key)
            levels(key, title)
        flight = folder + "/concepts/flight"
        blend = heavy / "assets/vehicles" / flight / AIRCRAFT[key]
        if a.force or not blend.exists():
            blender(ROOT / "assets/vehicles" / flight / "blender/model.py", "--blend", blend)
        blender(HERE / "export_raw.py", blend, raw / f"{key}-air", raw / f"{key}.json")
        levels(f"{key}-air", title + "_Aircraft", AIR_LEVELS)
    if a.air:
        return
    if a.force or not (tex / "leaves.png").exists():
        run(sys.executable, HERE / "bake_tex.py", tex)
    run(sys.executable, HERE / "fans.py")
    print("[LISTO] Abre el juego con: python3 -m http.server -d web 8000")


if __name__ == "__main__":
    main()
