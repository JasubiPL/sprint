"""Ejecuta un script como lo haria `blender -b --python`, pero con el modulo bpy de pip. uso: bpy_run.py SCRIPT -- ARGS"""
import runpy
import sys

import bpy

script = sys.argv[1]
bpy.ops.wm.read_factory_settings(use_empty=False)
sys.argv = ["blender", *sys.argv[2:]]
runpy.run_path(script, run_name="__main__")
