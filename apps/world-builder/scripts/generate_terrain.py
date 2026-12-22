import json
import numpy as np
import rasterio
import trimesh

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "data/processed/terrain/rabat-sale_dem_90m_utm29.tif"

OUTPUT_DIR = ROOT / "data/generated/terrain"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT = OUTPUT_DIR / "rabat-sale_terrain.glb"
METADATA = OUTPUT_DIR / "terrain_metadata.json"

# Same local origin used by the OSM pipeline.
ORIGIN_X = 700365.878
ORIGIN_Y = 3766496.989

VERTICAL_SCALE = 1.0

print("=" * 60)
print("RABAT-SALE 2026 | TERRAIN MESH GENERATION")
print("=" * 60)

if not SOURCE.exists():
    raise FileNotFoundError(SOURCE)

with rasterio.open(SOURCE) as src:

    elevation = src.read(1, masked=True)
    transform = src.transform

    if np.ma.getmaskarray(elevation).any():
        raise ValueError("DEM contains NoData pixels. Handle them before mesh generation.")

    rows, cols = elevation.shape

    print("Raster dimensions:", cols, "x", rows)
    print("CRS:", src.crs)
    print("Resolution:", src.res)

    # Pixel-center coordinates in EPSG:32629.
    col_indices = np.arange(cols)
    row_indices = np.arange(rows)

    eastings = transform.c + (col_indices + 0.5) * transform.a
    northings = transform.f + (row_indices + 0.5) * transform.e

    # Convert projected coordinates to the game's local coordinate frame.
    local_x = eastings - ORIGIN_X
    local_north = northings - ORIGIN_Y

    # Three.js uses Y as vertical and -Z as north.
    X, Z = np.meshgrid(local_x, -local_north)

    Y = elevation.filled(0).astype(np.float32) * VERTICAL_SCALE

    vertices = np.column_stack((
        X.ravel(),
        Y.ravel(),
        Z.ravel()
    )).astype(np.float32)

    # Two triangles per raster cell.
    grid = np.arange(rows * cols).reshape(rows, cols)

    top_left = grid[:-1, :-1].ravel()
    top_right = grid[:-1, 1:].ravel()
    bottom_left = grid[1:, :-1].ravel()
    bottom_right = grid[1:, 1:].ravel()

    faces = np.empty((top_left.size * 2, 3), dtype=np.uint32)

    # Counter-clockwise winding when viewed from above.
    faces[0::2] = np.column_stack((
        top_left, bottom_left, top_right
    ))

    faces[1::2] = np.column_stack((
        top_right, bottom_left, bottom_right
    ))

    print("Vertices:", len(vertices))
    print("Triangles:", len(faces))

    mesh = trimesh.Trimesh(
        vertices=vertices,
        faces=faces,
        process=False
    )

    mesh.remove_unreferenced_vertices()

    mesh.export(OUTPUT, file_type="glb")

    metadata = {
        "name": "Rabat-Sale Terrain",
        "source": "Copernicus DEM GLO-90",
        "source_crs": str(src.crs),
        "coordinate_frame": "LOCAL_METERS",
        "local_origin_utm": {
            "x": ORIGIN_X,
            "y": ORIGIN_Y
        },
        "vertical_scale": VERTICAL_SCALE,
        "resolution_meters": 90,
        "width_pixels": cols,
        "height_pixels": rows,
        "vertex_count": len(vertices),
        "triangle_count": len(faces),
        "elevation_min_m": float(Y.min()),
        "elevation_max_m": float(Y.max())
    }

    METADATA.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8"
    )

print("\nTERRAIN GENERATED")
print("GLB:", OUTPUT)
print("Size:", round(OUTPUT.stat().st_size / 1024 / 1024, 2), "MB")
print("Metadata:", METADATA)
