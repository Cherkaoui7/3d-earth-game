import math
import rasterio
import numpy as np

from pathlib import Path
from rasterio.warp import (
    calculate_default_transform,
    transform_bounds,
    reproject,
    Resampling
)
from rasterio.transform import from_origin
from rasterio.crs import CRS

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "data/source/rabat-sale_dem_90m.tif"

OUTPUT_DIR = ROOT / "data/processed/terrain"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT = OUTPUT_DIR / "rabat-sale_dem_90m_utm29.tif"

TARGET_CRS = CRS.from_epsg(32629)
RESOLUTION = 90.0
NODATA = -9999.0

TARGET_BOUNDS = (-7.001, 33.871, -6.679, 34.159)

print("=" * 60)
print("RABAT-SALE 2026 | DEM REPROJECTION")
print("=" * 60)

if not SOURCE.exists():
    raise FileNotFoundError(SOURCE)

with rasterio.open(SOURCE) as src:

    print("Source CRS:", src.crs)
    print("Source dimensions:", src.width, "x", src.height)

    projected_bounds = transform_bounds(
        "EPSG:4326",
        TARGET_CRS,
        *TARGET_BOUNDS,
        densify_pts=21
    )

    west, south, east, north = projected_bounds

    width = math.ceil((east - west) / RESOLUTION)
    height = math.ceil((north - south) / RESOLUTION)

    transform = from_origin(
        west,
        north,
        RESOLUTION,
        RESOLUTION
    )

    print("\nTarget CRS:", TARGET_CRS)
    print("Resolution:", RESOLUTION, "meters")
    print("Output dimensions:", width, "x", height)

    destination = np.full(
        (height, width),
        NODATA,
        dtype=np.float32
    )

    reproject(
        source=rasterio.band(src, 1),
        destination=destination,
        src_transform=src.transform,
        src_crs=src.crs,
        src_nodata=src.nodata,
        dst_transform=transform,
        dst_crs=TARGET_CRS,
        dst_nodata=NODATA,
        resampling=Resampling.bilinear
    )

    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": 1,
        "dtype": "float32",
        "crs": TARGET_CRS,
        "transform": transform,
        "nodata": NODATA,
        "compress": "deflate",
        "predictor": 3
    }

    with rasterio.open(OUTPUT, "w", **profile) as dst:
        dst.write(destination, 1)

valid = destination[destination != NODATA]

if valid.size == 0:
    raise RuntimeError("Reprojection produced no valid elevation pixels.")

print("\nELEVATION STATISTICS")
print("Minimum:", round(float(valid.min()), 2), "m")
print("Maximum:", round(float(valid.max()), 2), "m")
print("Mean:", round(float(valid.mean()), 2), "m")
print("Valid pixels:", valid.size)
print("Missing pixels:", destination.size - valid.size)

print("\nOUTPUT")
print(OUTPUT)
print("Size:", round(OUTPUT.stat().st_size / 1024 / 1024, 2), "MB")

print("\nREPROJECTION COMPLETED")
