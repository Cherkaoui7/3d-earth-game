import rasterio
from rasterio.warp import transform_bounds
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

DEM_PATH = ROOT / "data/source/rabat-sale_dem_90m.tif"

print("=" * 60)
print("RABAT-SALE 2026 | DEM VALIDATION")
print("=" * 60)

if not DEM_PATH.exists():
    raise FileNotFoundError(f"DEM not found: {DEM_PATH}")

with rasterio.open(DEM_PATH) as dem:

    print("\n[1] FILE INFORMATION")
    print("File:", DEM_PATH.name)
    print("Driver:", dem.driver)
    print("Bands:", dem.count)
    print("Dimensions:", dem.width, "x", dem.height)
    print("Data type:", dem.dtypes)
    print("CRS:", dem.crs)
    print("NoData:", dem.nodata)

    print("\n[2] PIXEL RESOLUTION")
    print("X resolution:", dem.res[0])
    print("Y resolution:", dem.res[1])

    print("\n[3] GEOGRAPHIC COVERAGE")

    if dem.crs is None:
        raise ValueError("DEM has no CRS. Cannot verify geographic coverage.")

    geographic_bounds = transform_bounds(
        dem.crs,
        "EPSG:4326",
        *dem.bounds,
        densify_pts=21
    )

    west, south, east, north = geographic_bounds

    print(f"West:  {west:.6f}")
    print(f"South: {south:.6f}")
    print(f"East:  {east:.6f}")
    print(f"North: {north:.6f}")

    print("\n[4] RABAT-SALE COVERAGE CHECK")

    target = (-7.001, 33.871, -6.679, 34.159)

    covered = (
        west <= target[0]
        and south <= target[1]
        and east >= target[2]
        and north >= target[3]
    )

    print("Target bounds:", target)
    print("Full area covered:", "YES" if covered else "NO")

    print("\n[5] ELEVATION STATISTICS")

    data = dem.read(1, masked=True)
    valid = data.compressed()

    if valid.size == 0:
        raise ValueError("DEM contains no valid elevation pixels.")

    print("Valid pixels:", valid.size)
    print("Minimum:", f"{np.min(valid):.2f} m")
    print("Maximum:", f"{np.max(valid):.2f} m")
    print("Mean:", f"{np.mean(valid):.2f} m")
    print("Standard deviation:", f"{np.std(valid):.2f} m")
    print("Missing pixels:", data.size - valid.size)

    print("\n[6] VALIDATION RESULT")

    if covered and valid.size > 0:
        print("DEM VALIDATION: PASSED")
    else:
        print("DEM VALIDATION: REQUIRES ATTENTION")

print("\nValidation completed.")
