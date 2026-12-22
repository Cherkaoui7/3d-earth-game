import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "source"
CONFIG_FILE = ROOT / "config" / "world.json"

DATA_DIR.mkdir(parents=True, exist_ok=True)
config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))

url = config["sources"]["osm"]["url"]
output = DATA_DIR / "morocco-latest.osm.pbf"
metadata_file = DATA_DIR / "osm-metadata.json"

print("=" * 55)
print("RABAT-SALE 2026 - OSM DATA DOWNLOADER")
print("=" * 55)

if output.exists():
    print(f"Existing file found: {output}")
    print("Delete it manually if you want to download again.")
    raise SystemExit(0)

print("\nDownloading:", url)
request = urllib.request.Request(
    url, headers={"User-Agent": "RabatSale2026-WorldBuilder/0.1"}
)

sha256 = hashlib.sha256()
total_bytes = 0
chunk_size = 1024 * 1024  # 1 MB

with urllib.request.urlopen(request, timeout=120) as response, output.open("wb") as f:
    content_length = response.headers.get("Content-Length")
    expected_mb = int(content_length) / (1024 * 1024) if content_length else None

    while True:
        chunk = response.read(chunk_size)
        if not chunk:
            break
        f.write(chunk)
        sha256.update(chunk)
        total_bytes += len(chunk)

        downloaded_mb = total_bytes / (1024 * 1024)
        if expected_mb:
            pct = (downloaded_mb / expected_mb) * 100
            print(f"\rDownloaded: {downloaded_mb:.1f} / {expected_mb:.1f} MB ({pct:.1f}%)", end="", flush=True)
        else:
            print(f"\rDownloaded: {downloaded_mb:.1f} MB", end="", flush=True)

print("\nDownload complete.")

metadata = {
    "source": config["sources"]["osm"]["name"],
    "url": url,
    "file": output.name,
    "downloaded_at": datetime.now(timezone.utc).isoformat(),
    "size_bytes": total_bytes,
    "size_mb": round(total_bytes / (1024 * 1024), 2),
    "sha256": sha256.hexdigest(),
}

metadata_file.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
print(f"Saved metadata to: {metadata_file}")
