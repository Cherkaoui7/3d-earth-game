from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/projected"
OUTPUT = ROOT / "data/generated/previews"
OUTPUT.mkdir(parents=True, exist_ok=True)

print("Loading geographic data...")
buildings = gpd.read_file(DATA / "buildings.geojson")
roads = gpd.read_file(DATA / "roads.geojson")
water = gpd.read_file(DATA / "water.geojson")
green = gpd.read_file(DATA / "green_spaces.geojson")
pois = gpd.read_file(DATA / "pois.geojson")
print("All datasets loaded.")


def render_map(filename, title, bounds=None):
    fig, ax = plt.subplots(figsize=(16, 16), dpi=150)
    fig.patch.set_facecolor("#0f1419")
    ax.set_facecolor("#0f1419")

    if not green.empty:
        green.plot(ax=ax, color="#2d5a3c", alpha=0.65, linewidth=0, aspect="equal")
    if not water.empty:
        water.plot(ax=ax, color="#2b6cb0", alpha=0.85, linewidth=1.2, aspect="equal")
    if not buildings.empty:
        buildings.plot(ax=ax, color="#a0aec0", alpha=0.7, linewidth=0, aspect="equal")
    if not roads.empty:
        roads.plot(ax=ax, color="#e2e8f0", alpha=0.6, linewidth=0.45, aspect="equal")
    if not pois.empty:
        pois.plot(ax=ax, color="#f6ad55", markersize=2.5, alpha=0.7, aspect="equal")

    if bounds:
        minx, miny, maxx, maxy = bounds
        ax.set_xlim(minx, maxx)
        ax.set_ylim(miny, maxy)

    ax.set_title(title, color="white", fontsize=16, pad=14)
    ax.set_xlabel("Local Easting (m)", color="#cbd5e0")
    ax.set_ylabel("Local Northing (m)", color="#cbd5e0")
    ax.tick_params(colors="#a0aec0")
    ax.set_aspect("equal")
    ax.grid(True, color="#2d3748", linestyle="--", linewidth=0.4, alpha=0.5)

    out_path = OUTPUT / filename
    fig.savefig(out_path, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Saved {out_path}")


render_map(
    "rabat_sale_overview.png",
    "Rabat-Sale 2026 - Complete Projected Coverage (Local Meters)",
)

render_map(
    "rabat_sale_core.png",
    "Rabat-Sale 2026 - Bouregreg Core Area (+/- 4.5 km)",
    bounds=(-4500, -4500, 4500, 4500),
)
