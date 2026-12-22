import json
from pathlib import Path

import osmium
from shapely.geometry import LineString, Point, Polygon, box, mapping

ROOT = Path(__file__).resolve().parents[1]
PBF_FILE = ROOT / "data/source/morocco-latest.osm.pbf"
CONFIG_FILE = ROOT / "config/world.json"
OUTPUT_DIR = ROOT / "data/processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
bounds = config["geographic_bounds"]
region = box(bounds["west"], bounds["south"], bounds["east"], bounds["north"])

FILES = {
    "roads": "roads.geojson",
    "buildings": "buildings.geojson",
    "water": "water.geojson",
    "green_spaces": "green_spaces.geojson",
    "pois": "pois.geojson",
}


class RegionExtractor(osmium.SimpleHandler):
    def __init__(self, clip_box):
        super().__init__()
        self.clip_box = clip_box
        self.features = {k: [] for k in FILES}

    def _add(self, category, geom, osm_type, osm_id, tags):
        if geom.is_empty or not geom.is_valid:
            return
        clipped = geom.intersection(self.clip_box)
        if clipped.is_empty:
            return
        props = {
            "osm_type": osm_type,
            "osm_id": osm_id,
            "tags": {k: v for k, v in tags},
        }
        self.features[category].append(
            {
                "type": "Feature",
                "geometry": mapping(clipped),
                "properties": props,
            }
        )

    def node(self, n):
        if not n.location.valid():
            return
        if not any(k in n.tags for k in ("amenity", "tourism", "historic", "shop")):
            return
        pt = Point(n.location.lon, n.location.lat)
        if self.clip_box.contains(pt):
            self._add("pois", pt, "node", n.id, n.tags)

    def way(self, w):
        tags = w.tags
        has_highway = "highway" in tags
        has_building = "building" in tags
        has_water = tags.get("natural") == "water" or "waterway" in tags
        has_green = (
            tags.get("leisure") in ("park", "garden")
            or tags.get("landuse") in ("grass", "forest", "recreation_ground")
            or tags.get("natural") == "wood"
        )
        if not (has_highway or has_building or has_water or has_green):
            return

        coords = []
        for nd in w.nodes:
            if nd.location.valid():
                coords.append((nd.location.lon, nd.location.lat))
        if len(coords) < 2:
            return

        is_closed = len(coords) >= 4 and coords[0] == coords[-1]

        if has_highway:
            self._add("roads", LineString(coords), "way", w.id, tags)

        if has_building and is_closed:
            self._add("buildings", Polygon(coords), "way", w.id, tags)

        if has_water:
            geom = Polygon(coords) if is_closed else LineString(coords)
            self._add("water", geom, "way", w.id, tags)

        if has_green and is_closed:
            self._add("green_spaces", Polygon(coords), "way", w.id, tags)


def main():
    print("=" * 55)
    print("RABAT-SALE 2026 - GEOGRAPHIC EXTRACTION")
    print("=" * 55)
    print(f"Reading: {PBF_FILE}")

    handler = RegionExtractor(region)
    handler.apply_file(str(PBF_FILE), locations=True)

    for category, filename in FILES.items():
        out_path = OUTPUT_DIR / filename
        fc = {
            "type": "FeatureCollection",
            "features": handler.features[category],
        }
        out_path.write_text(json.dumps(fc), encoding="utf-8")
        print(f"Wrote {out_path.name}: {len(handler.features[category]):,} features")


if __name__ == "__main__":
    main()
