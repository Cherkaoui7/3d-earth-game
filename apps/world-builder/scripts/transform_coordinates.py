import json
import math
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import mapping, shape
from shapely.ops import transform
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[1]
INPUT_DIR = ROOT / "data" / "processed"
OUTPUT_DIR = INPUT_DIR / "projected"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SOURCE_CRS = "EPSG:4326"
TARGET_CRS = "EPSG:32629"

# Fixed local origin near the Bouregreg area.
ORIGIN_LON = -6.83
ORIGIN_LAT = 34.02

transformer = Transformer.from_crs(
    SOURCE_CRS,
    TARGET_CRS,
    always_xy=True,
)

origin_x, origin_y = transformer.transform(
    ORIGIN_LON,
    ORIGIN_LAT,
)


def _to_local_meters(x, y, z=None):
    tx, ty = transformer.transform(x, y)
    lx = tx - origin_x
    ly = ty - origin_y
    if z is not None:
        return lx, ly, z
    return lx, ly


def transform_geometry(geometry):
    projected = transform(_to_local_meters, geometry)
    if not projected.is_valid:
        projected = make_valid(projected)
    if projected.is_empty:
        return None
    return projected


def main():
    print("=" * 55)
    print("RABAT-SALE 2026 - COORDINATE TRANSFORMATION")
    print("=" * 55)
    print(f"Origin (WGS84): lon={ORIGIN_LON}, lat={ORIGIN_LAT}")
    print(f"Origin (UTM 29N): x={origin_x:.2f}, y={origin_y:.2f}\n")

    categories = [
        "roads.geojson",
        "buildings.geojson",
        "water.geojson",
        "green_spaces.geojson",
        "pois.geojson",
    ]

    min_x = math.inf
    min_y = math.inf
    max_x = -math.inf
    max_y = -math.inf
    counts = {}

    for filename in categories:
        in_path = INPUT_DIR / filename
        out_path = OUTPUT_DIR / filename
        data = json.loads(in_path.read_text(encoding="utf-8"))

        projected_features = []
        for feat in data.get("features", []):
            geom = shape(feat["geometry"])
            proj_geom = transform_geometry(geom)
            if proj_geom is None:
                continue

            bx0, by0, bx1, by1 = proj_geom.bounds
            min_x = min(min_x, bx0)
            min_y = min(min_y, by0)
            max_x = max(max_x, bx1)
            max_y = max(max_y, by1)

            projected_features.append(
                {
                    "type": "Feature",
                    "geometry": mapping(proj_geom),
                    "properties": feat.get("properties", {}),
                }
            )

        out_fc = {
            "type": "FeatureCollection",
            "coordinate_system": TARGET_CRS,
            "local_origin": {
                "lon": ORIGIN_LON,
                "lat": ORIGIN_LAT,
                "utm_x": round(origin_x, 3),
                "utm_y": round(origin_y, 3),
            },
            "features": projected_features,
        }
        out_path.write_text(json.dumps(out_fc), encoding="utf-8")
        counts[filename.replace(".geojson", "")] = len(projected_features)
        print(f"Transformed {filename}: {len(projected_features):,} features")

    world_metadata = {
        "coordinate_system": TARGET_CRS,
        "units": "meters",
        "local_origin": {
            "lon": ORIGIN_LON,
            "lat": ORIGIN_LAT,
            "utm_x": round(origin_x, 3),
            "utm_y": round(origin_y, 3),
        },
        "bounds_meters": {
            "min_x": round(min_x, 2),
            "min_y": round(min_y, 2),
            "max_x": round(max_x, 2),
            "max_y": round(max_y, 2),
            "width_m": round(max_x - min_x, 2),
            "height_m": round(max_y - min_y, 2),
        },
        "feature_counts": counts,
    }

    meta_path = OUTPUT_DIR / "world_metadata.json"
    meta_path.write_text(json.dumps(world_metadata, indent=2), encoding="utf-8")
    print(f"\nSaved {meta_path.name}")


if __name__ == "__main__":
    main()
