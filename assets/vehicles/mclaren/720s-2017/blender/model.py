"""Claren 720S, based on the 2017 McLaren 720S. The body is shared with the 750S."""
import runpy
from pathlib import Path

VEHICLE = Path(__file__).resolve().parents[1]
runpy.run_path(str(VEHICLE.parent / 'shared/super_series.py'), {'VEHICLE': VEHICLE})
