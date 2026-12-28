# Parametric CAD Suite — Lean DIY QDD 12-DOF Quadruped

CadQuery (OpenCASCADE B-Rep) parametric CAD suite generating all 13 ready-to-3D-print mechanical parts as watertight `.stl` meshes and editable `.step` solids.

## Directory Layout
- `src/params.py` — Single source of truth for all robot kinematics, 9:1 planetary gear math, bearing seats, fastener/insert tolerances, and filament density manifest.
- `src/gears.py` — Exact analytic involute spur & internal ring gear generator (`m = 0.7 mm`, `α = 20°`, profile-shifted, `0.18 mm` print backlash).
- `src/build_qdd.py` — 9:1 planetary QDD actuator (5 parts: sun, planet, ring housing, carrier, motor backplate).
- `src/build_leg.py` — 3-DOF leg linkage & foot (5 parts: Ab/Ad bracket, pitch yoke, 210 mm thigh, 210 mm shin, TPU foot pad).
- `src/build_chassis.py` — Twin Ø16 mm CF tube chassis clamp, central battery/electronics tray, and desk-clampable Phase 1 single-leg test stand (3 parts).
- `src/build_all.py` — Exports all 13 parts to `stl/*.stl` and `step/*.step`.
- `verify_meshes.py` — Verifies watertightness, 2-manifold topology, winding, single-body integrity, bounding boxes, and Phase 1 vs. Full Robot filament mass.
- `PRINT_SETTINGS.md` — Complete slicing table, heat-set insert schedule, bearing press-fit tips, and QDD assembly order.

## Regenerating Parts & Verifying Meshes

```powershell
# Rebuild all 13 STL + STEP files (uses cad/.venv with CadQuery 2.8)
.\cad\.venv\Scripts\python.exe .\cad\src\build_all.py

# Rebuild a single part after editing cad/src/params.py
.\cad\.venv\Scripts\python.exe .\cad\src\build_all.py --only qdd_ring_housing

# Verify all 13 STL meshes (works in system Python + NumPy OR cad/.venv with trimesh)
python .\cad\verify_meshes.py
```
