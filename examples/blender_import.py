"""Load a local Arbo Arch GLB at its original scale into a new background scene."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

if not bpy.app.background:
    raise RuntimeError("Run Blender in background mode with a fresh scene.")
src, dest = (Path(f).expanduser().resolve() for f in sys.argv[sys.argv.index("--") + 1:])
if not src.is_file() or src.suffix.lower() != ".glb" or dest.suffix.lower() != ".blend" or dest.exists():
    raise ValueError("Supply an existing .glb and an unused .blend output path.")
if bpy.data.filepath:
    raise ValueError("Start without a .blend file.")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = "METRIC"
if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(src)):
    raise ValueError("Import failed.")
points = []
for obj in bpy.context.scene.objects:
    if obj.type == "MESH":
        obj["arbo_model_id"] = src.stem
        obj["arbo_usage"] = "Design reference. Confirm actual product dimensions."
        points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
if not points:
    raise ValueError("No geometry.")
print("Arbo Arch XYZ (cm):", [round((max(p[i] for p in points) - min(p[i] for p in points)) * 100, 2)
                              for i in range(3)])
if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(dest)):
    raise RuntimeError("Save failed.")
