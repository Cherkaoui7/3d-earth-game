import trimesh
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GLB = ROOT / "data/generated/terrain/rabat-sale_terrain.glb"

print("=" * 55)
print("RABAT-SALE 2026 | GLB INSPECTION")
print("=" * 55)

if not GLB.exists():
    raise FileNotFoundError(GLB)

scene = trimesh.load(GLB)

if isinstance(scene, trimesh.Scene):
    meshes = [
        geometry for geometry in scene.geometry.values()
        if isinstance(geometry, trimesh.Trimesh)
    ]
else:
    meshes = [scene]

if not meshes:
    raise RuntimeError("No valid mesh found in GLB.")

for index, mesh in enumerate(meshes):

    print(f"\nMESH {index + 1}")

    print("Vertices:", len(mesh.vertices))
    print("Triangles:", len(mesh.faces))

    print("Bounds:")
    print("  Minimum:", mesh.bounds[0])
    print("  Maximum:", mesh.bounds[1])

    print("Dimensions (meters):", mesh.extents)

    print("Watertight:", mesh.is_watertight)
    print("Winding consistent:", mesh.is_winding_consistent)
    print("Normals finite:", np.isfinite(mesh.vertex_normals).all())

    print("Center:", mesh.centroid)

    if not np.isfinite(mesh.vertices).all():
        raise ValueError("Invalid vertex coordinates.")

    if not np.isfinite(mesh.faces).all():
        raise ValueError("Invalid face indices.")

    if mesh.faces.max() >= len(mesh.vertices):
        raise ValueError("Face index exceeds vertex count.")

print("\nFILE INFORMATION")
print("GLB:", GLB.name)
print("Size MB:", round(GLB.stat().st_size / 1024 / 1024, 2))

print("\nGLB INSPECTION COMPLETED")
