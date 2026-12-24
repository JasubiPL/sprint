"""Claren 750S, based on the 2023 McLaren 750S. The body is shared with the 720S."""
import runpy
from pathlib import Path

VEHICLE = Path(__file__).resolve().parents[1]
runpy.run_path(str(VEHICLE.parent / 'shared/super_series.py'), {'VEHICLE': VEHICLE})
