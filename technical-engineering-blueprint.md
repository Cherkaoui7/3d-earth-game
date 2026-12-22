Rabat–Salé 2026 — Technical Engineering Blueprint
(Architecture defined) (Offline-first) (Windows desktop) (Single-player)

Project objective: Build a realistic, explorable 3D open-world simulation of Rabat and Salé, based on the latest available geographical data, with automatic map updates when internet is available and complete offline gameplay.

This is an independent game engine and geographical data pipeline, not a copy of Spawn's source code or assets.
1. Final project specifications
Property	Decision
Project name	Rabat–Salé 2026
Game type	Open-world exploration
Geography	Rabat and Salé
Map source	Latest available OpenStreetMap data
Terrain	Real elevation data
Graphics	Realistic 3D
Camera	First-person initially
Gameplay	Single-player
Multiplayer	None
Internet	Optional
Map updates	Automatic hybrid synchronization
Game platform	Windows desktop
Storage	Local files + SQLite
Rendering	Three.js
Core gameplay
The first playable release should support:
- Walking around real streets.
- Exploring neighborhoods.
- Crossing between Rabat and Salé.
- Visiting real landmarks.
- Seeing real buildings, roads and terrain.
- Driving vehicles in a later phase.
- Saving and restoring player position.
- Exploring without an internet connection.
2. Technology stack
I recommend a TypeScript-based game client, a Python geographical processing pipeline and a lightweight local desktop runtime.

Three.js + React Three Fiber

3D rendering, scenes, cameras, materials and lighting
TypeScript + React

Game logic, interface, player and world systems
Python

Map downloading, geospatial processing and asset generation
Tauri 2

Windows desktop packaging, local files and application lifecycle
SQLite

Game saves, map versions, settings and metadata
Blender

3D asset creation and optimization

Additional libraries:
Library	Responsibility
GeoPandas	Geographical data processing
Shapely	Geometry operations
PyProj	Coordinate transformations
Rasterio	Elevation raster processing
pyosmium	OpenStreetMap data parsing
Drizzle ORM or SQL	SQLite access
Rapier	Player and object physics
GLTF / GLB	3D asset format
KTX2	Compressed textures
Why not Rust + Axum? There is no multiplayer server or online API backend requirement. Python is more convenient for geospatial preprocessing, while Tauri provides the local desktop functionality. We can introduce native Rust modules later if profiling identifies a performance bottleneck.
3. System architecture
The architecture has two separate environments:
1. Development and update environment: downloads and processes geographical data.
2. Runtime environment: renders the already prepared world locally.
A. Development / map update pipeline
External geographical datasets

OpenStreetMap · Copernicus DEM · Licensed assets

Python map processor

Filter · Validate · Transform · Simplify

3D asset generator

Terrain meshes · Buildings · Roads · Vegetation

Versioned world packages

Local binary chunks and metadata
B. Local desktop runtime
Tauri desktop application

Game engine

Three.js / React

World loader

Local chunk files

Physics

Rapier

Persistence

SQLite

Playable offline world

The runtime must never need a network request to render terrain, buildings, textures or roads.
4. Geographical data engineering
This is the most important subsystem. The quality of the game depends heavily on the quality of its source data and conversion pipeline.
4.1 Define the world boundary
We will create one continuous geographical region containing both cities.

The geographic pipeline will:
1. Define a bounding polygon around Rabat and Salé.
2. Download the Morocco geographical dataset.
3. Clip data to the selected polygon.
4. Preserve relevant road and building relationships.
5. Transform coordinates into a local metric coordinate system.
6. Divide the result into world chunks.
7. Generate the 3D assets.
Coordinate system: EPSG:32629 (WGS84 / UTM zone 29N).

This is appropriate for Rabat and Salé and allows us to work in meters instead of latitude and longitude.

Set a local world origin near the Bouregreg area:
from pyproj import Transformertransformer = Transformer.from_crs(    "EPSG:4326",    "EPSG:32629",    always_xy=True)def geo_to_world(longitude, latitude):    x, y = transformer.transform(longitude, latitude)    return {        "x": x - WORLD_ORIGIN_X,        "z": y - WORLD_ORIGIN_Y    }

The origin constants will be computed from the chosen reference coordinate during project initialization.
4.2 Data sources
OpenStreetMap

(Primary source)

Roads, building footprints, parks, waterways, land use and points of interest.

OpenStreetMap
Geofabrik

(Recommended download)

Daily Morocco PBF extracts and change files.

Download Morocco dataset
Copernicus DEM

Global elevation data at 30m and 90m resolutions.

Copernicus DEM documentation

One important detail: Copernicus GLO-30 is a digital surface model, not a clean bare-earth terrain model. It can contain buildings and vegetation in its elevation values. We must account for this when generating urban terrain. dataspace.copernicus.eu

OSM buildings also do not always include height information. We should distinguish measured or mapped heights from generated estimates. Never pretend estimated building heights are exact real-world measurements.
4.3 Data classification
The map processor should classify geographical objects into separate categories.
OSM tags	Generated object
highway=*	Roads and paths
building=*	Buildings
natural=water	Water
landuse=grass	Grass areas
leisure=park	Parks
natural=wood	Forests
natural=beach	Beaches
waterway=*	Rivers and waterways
amenity=*	Points of interest
We will preserve source IDs and relevant tags so objects can be updated later.
4.4 The chunk system
We should divide the world into square chunks.

Initial configuration:
Parameter	Value
Chunk size	512 × 512 meters
Detailed LOD	0–300 meters
Medium LOD	300–1,000 meters
Low LOD	1,000–2,500 meters
Initial loaded radius	3 × 3 chunks
Initial active chunks	9
World coordinate unit	1 unit = 1 meter
These are starting engineering values, not guaranteed optimal settings. We will benchmark and tune them on the actual machine.

Example chunk identification:
const CHUNK_SIZE = 512;

function getChunkId(x: number, z: number) {
  const chunkX = Math.floor(x / CHUNK_SIZE);
  const chunkZ = Math.floor(z / CHUNK_SIZE);

  return `${chunkX}_${chunkZ}`;
}

A chunk should contain:
chunk_12_08/
├── terrain.glb
├── buildings_lod0.glb
├── buildings_lod1.glb
├── roads.glb
├── vegetation.glb
├── collision.bin
└── metadata.json

We will avoid creating one mesh per building. Buildings sharing materials should be batched or instanced where possible.
5. The 3D world generation engine
This engine converts geographical data into playable 3D geometry.

Terrain generator

Creates ground elevation, hills, coastline and terrain meshes.
Building generator

Converts building polygons into 3D structures with roofs and materials.
Road generator

Converts road centerlines into road meshes, sidewalks and intersections.
Vegetation generator

Places trees, bushes, grass and other vegetation using land-use information.
Building generation logic
OSM building polygon
       |
       v
Validate geometry
       |
       v
Calculate footprint
       |
       v
Determine building height
       |
       v
Generate walls and roof
       |
       v
Apply material
       |
       v
Export optimized GLB

Height selection priority:
1. Actual height tag.
2. building:levels multiplied by an estimated floor height.
3. Building-type-based procedural estimate.
4. Generic fallback.
All estimated heights should be marked as estimated in metadata.
Landmark treatment
Some important places deserve handcrafted assets rather than generic building extrusion:
- Hassan Tower.
- Kasbah of the Udayas.
- Chellah.
- Bab Lamrissa.
- Bouregreg Marina.
The geographical positions come from map data; detailed models can be created separately in Blender.
6. Hybrid map update system
This is a core requirement, not an optional feature.

OpenStreetMap has minutely, hourly and daily replication changes. Geofabrik also provides regional downloads and change files. wiki.openstreetmap.orgdownload.geofabrik.degeofabrik.de

For our first implementation, I recommend daily full-extract replacement because it is simpler and safer for a relatively small game region. Incremental updates can be introduced after the initial pipeline is stable.

Map synchronization workflow
1. Check internet availability
   Only the updater checks connectivity.
2. Check map version
   Compare the available dataset timestamp with the installed dataset.
3. Download changes
   Download the latest available source data.
4. Build new world version
   Process affected geographical objects and regenerate assets.
5. Validate the new package
   Check chunk files, geometry, references and checksums.
6. Atomic installation
   Switch to the new version only after successful validation.
7. Offline gameplay
   Use the newly installed world without network connectivity.
Version management
Never overwrite the currently working world during an update.
worlds/
│
├── version_001/
│   ├── manifest.json
│   └── chunks/
│
├── version_002/
│   ├── manifest.json
│   └── chunks/
│
└── current.json

The updater builds version_003 separately, validates it, then changes current.json.

If generation fails, the game continues using the previous version.
Update scheduler
interface WorldUpdateConfig {
  enabled: boolean;
  checkIntervalHours: number;
  automaticDownload: boolean;
  automaticInstall: boolean;
}

const updateConfig: WorldUpdateConfig = {
  enabled: true,
  checkIntervalHours: 24,
  automaticDownload: true,
  automaticInstall: true
};

The application should check on startup and periodically while online, but should never block gameplay waiting for an update.

For a later incremental implementation, we can consume OSM replication diffs and maintain the last successfully processed sequence number. Do not apply regional changes without handling deleted objects, relations and dependencies correctly.
7. Desktop game engine
The game client is responsible for displaying and interacting with the generated world.
7.1 Rendering architecture
The rendering engine will have these systems:
System	Responsibility
Scene manager	Manage the 3D world
Camera manager	First-person camera
Player controller	Movement and input
Physics engine	Collision and gravity
Chunk manager	Load and unload chunks
Asset manager	Load local GLB files
Lighting system	Sun, shadows and ambient lighting
Environment manager	Sky, fog and weather
Save manager	Persist player state
7.2 Player controls
Initial keyboard configuration:
Input	Action
W	Move forward
S	Move backward
A	Move left
D	Move right
Mouse	Look around
Space	Jump
Shift	Sprint
E	Interact
Escape	Pause menu
Movement and collisions should use physics rather than directly changing camera coordinates.
7.3 Chunk streaming
The player controller sends the current world position to the chunk manager.
Player position
      |
      v
Calculate current chunk
      |
      v
Find nearby chunks
      |
      v
Check local chunk cache
      |
      +---- Exists ---> Load locally
      |
      +---- Missing --> Show loading/error state
      |
      v
Apply LOD
      |
      v
Render world

Important optimizations:
- Frustum culling.
- Distance-based LOD.
- Instanced vegetation.
- Batched building meshes.
- Compressed GLB assets.
- Texture compression with KTX2.
- Simplified collision geometry.
- Asynchronous asset loading.
- Dispose of unused GPU resources.
Three.js supports GLTF loading and compression-related extensions, which makes it a good fit for this asset pipeline. threejs.org
7.4 Performance target
Your previously mentioned GTX 1650 laptop GPU with 4 GB VRAM and 16 GB RAM should be treated as an important optimization target.
Metric	Initial target
Resolution	1920 × 1080
FPS	45–60
VRAM budget	3–3.5 GB maximum target
RAM budget	6–8 GB target
Loaded chunks	9 initially
Shadow quality	Medium
Anti-aliasing	Configurable
These are engineering targets, not guaranteed benchmark results. Realistic graphics across two cities will require careful asset density, LOD and texture management.
8. Local database and storage
The game needs local storage, but we should not put every 3D mesh into SQLite.

Use files for large assets and SQLite for structured metadata.
Storage architecture
RabatSale/
│
├── worlds/
│   ├── version_001/
│   └── version_002/
│
├── assets/
│   ├── models/
│   ├── textures/
│   ├── audio/
│   └── shaders/
│
├── database/
│   └── game.db
│
├── saves/
│   ├── autosave.json
│   └── manual_01.json
│
├── cache/
│
└── logs/

SQLite schema
CREATE TABLE world_versions (
    id INTEGER PRIMARY KEY,
    version TEXT NOT NULL,
    source_timestamp TEXT,
    installed_at TEXT,
    status TEXT NOT NULL
);

CREATE TABLE chunks (
    id TEXT PRIMARY KEY,
    world_version TEXT NOT NULL,
    file_path TEXT NOT NULL,
    checksum TEXT NOT NULL
);

CREATE TABLE player_saves (
    id INTEGER PRIMARY KEY,
    save_name TEXT NOT NULL,
    player_x REAL NOT NULL,
    player_y REAL NOT NULL,
    player_z REAL NOT NULL,
    rotation REAL NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE game_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

Important storage rule
Player saves must be independent of geographical map versions.

If a new building or road is added to the map, the player's saved position should remain valid. If a road or building disappears, the game should handle that gracefully.
9. Desktop application architecture
Tauri 2 is responsible for the Windows desktop integration.

Its Rust backend will handle:
- Application data directories.
- Local world file access.
- Update downloads.
- Checksums and validation.
- Installation and rollback.
- Launching the map-processing executable.
- Application lifecycle.
The frontend communicates with native commands through Tauri's IPC.

For file access, use scoped permissions and explicit command boundaries rather than giving the frontend unrestricted filesystem access. v2.tauri.apptauri.app
Update security
The update manager should:
1. Accept only configured data-source URLs.
2. Verify TLS certificates.
3. Verify downloaded file checksums.
4. Validate archive paths to prevent path traversal.
5. Use temporary directories.
6. Keep the previous valid world package.
7. Never execute downloaded scripts.
10. Complete project folder structure
This is the proposed production-oriented monorepo.
rabat-sale-2026/
│
├── apps/
│   ├── desktop/
│   │   ├── src/
│   │   │   ├── game/
│   │   │   │   ├── engine/
│   │   │   │   ├── scene/
│   │   │   │   ├── player/
│   │   │   │   ├── physics/
│   │   │   │   ├── camera/
│   │   │   │   ├── world/
│   │   │   │   ├── chunks/
│   │   │   │   ├── buildings/
│   │   │   │   ├── roads/
│   │   │   │   ├── environment/
│   │   │   │   └── assets/
│   │   │   │
│   │   │   ├── ui/
│   │   │   │   ├── main-menu/
│   │   │   │   ├── pause-menu/
│   │   │   │   ├── settings/
│   │   │   │   └── map-updater/
│   │   │   │
│   │   │   ├── storage/
│   │   │   └── app.tsx
│   │   │
│   │   └── src-tauri/
│   │       ├── src/
│   │       ├── capabilities/
│   │       └── tauri.conf.json
│   │
│   └── world-builder/
│       ├── src/
│       │   ├── download/
│       │   ├── extraction/
│       │   ├── filtering/
│       │   ├── coordinates/
│       │   ├── terrain/
│       │   ├── buildings/
│       │   ├── roads/
│       │   ├── vegetation/
│       │   ├── chunking/
│       │   ├── export/
│       │   └── validation/
│       └── tests/
│
├── packages/
│   ├── shared-types/
│   ├── world-format/
│   └── game-config/
│
├── data/
│   ├── source/
│   ├── processed/
│   └── generated/
│
├── assets/
│   ├── models/
│   ├── materials/
│   ├── textures/
│   └── sounds/
│
├── scripts/
│   ├── build-world/
│   ├── update-world/
│   └── package-game/
│
├── docs/
│   ├── architecture.md
│   ├── world-format.md
│   ├── geographical-data.md
│   └── performance.md
│
└── README.md

The world-builder is a separate executable/process. It should not run heavy geographical processing on the game rendering thread.
11. Development roadmap
I would divide the work into nine engineering milestones.
1. Milestone 1 — Desktop foundation
   (Start here)
   - Create React + TypeScript + Three.js project.
   - Integrate Tauri.
   - Create a 3D scene.
   - Implement mouse and keyboard controls.
   - Package a basic Windows application.
   Deliverable: a running 3D desktop game.
2. Milestone 2 — Geographic data acquisition
   - Download Morocco PBF.
   - Define Rabat–Salé boundary.
   - Extract roads, buildings and land use.
   - Validate coordinate transformations.
   Deliverable: accurate local geographical dataset.
3. Milestone 3 — Terrain generation
   - Process elevation data.
   - Generate terrain meshes.
   - Implement coastline and river geometry.
   - Generate terrain collision.
   Deliverable: explorable terrain.
4. Milestone 4 — City generation
   - Generate building footprints.
   - Extrude building geometry.
   - Generate roads and sidewalks.
   - Add parks and vegetation.
   Deliverable: recognizable Rabat and Salé.
5. Milestone 5 — World streaming
   - Implement chunk indexing.
   - Implement loading and unloading.
   - Implement LOD.
   - Optimize memory and GPU usage.
   Deliverable: continuous city exploration.
6. Milestone 6 — Gameplay
   - Player physics.
   - Interaction system.
   - Camera and controls.
   - Save/load system.
   Deliverable: functional single-player game.
7. Milestone 7 — Map synchronization
   - Automatic source checking.
   - Map versioning.
   - Download and regeneration.
   - Atomic installation and rollback.
   Deliverable: hybrid online/offline map updates.
8. Milestone 8 — Visual quality
   - Lighting and shadows.
   - Materials.
   - Landmark models.
   - Weather and day/night.
   Deliverable: realistic visual experience.
9. Milestone 9 — Production release
   - Offline testing.
   - Performance profiling.
   - Data integrity checks.
   - Windows installer.
   - Final attribution and licenses.
   Deliverable: installable Rabat–Salé game.
A reasonable solo-development estimate is around 4–8 months for a basic playable version, with realistic visual quality and optimization potentially requiring considerably longer.
12. Definition of done and testing
The project should not be considered complete just because a 3D city renders.

We need measurable acceptance criteria.
Test	Expected result
Launch without internet	Game opens
Load Rabat	Local world renders
Walk into Salé	Continuous world
Cross Bouregreg	Terrain and bridge remain connected
Load a new chunk	No major freezing
Save game	Position persisted
Restart game	Position restored
Update map online	New version installed
Update interrupted	Previous version preserved
Disconnect after update	Game still works
Missing asset	Graceful fallback
Important geographical limitations
There are three different types of realism:
1. Geographical realism: real road layouts, building positions, terrain and landmarks.
2. Visual realism: realistic materials, windows, roofs, trees, lighting and shadows.
3. Temporal realism: how closely the generated world reflects the actual city at a particular date.
OpenStreetMap is community-maintained, not a guaranteed real-time survey. Some new buildings and roads may be missing. Satellite imagery also has its own acquisition dates.

Therefore, the game should display its geographical data version and source timestamp. We should describe it as the latest available map snapshot, not a guaranteed exact live copy of Rabat and Salé.
13. First implementation sprint
I recommend starting with these tasks, in this exact order:
Task	Deliverable
01	Initialize monorepo
02	Configure React, TypeScript and Vite
03	Integrate Three.js
04	Integrate Tauri 2
05	Create initial 3D scene
06	Add first-person controller
07	Add a basic terrain mesh
08	Test Windows packaging
Do not start downloading the entire Morocco dataset or generating thousands of buildings before the basic game client works.
14. Initial development environment
Recommended commands:
# Create project
mkdir rabat-sale-2026
cd rabat-sale-2026

# Create React + TypeScript application
npm create vite@latest apps/desktop -- --template react-ts

cd apps/desktop

# Install dependencies
npm install

# 3D engine
npm install three @react-three/fiber @react-three/drei

# Physics
npm install @dimforge/rapier3d-compat

# Tauri
npm install @tauri-apps/api

# Initialize Tauri
npm install -D @tauri-apps/cli

npx tauri init

Python environment for the world builder:
cd ../..

mkdir apps/world-builder
cd apps/world-builder

py -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install geopandas shapely pyproj rasterio osmium

We will add the SQLite layer, world-format specification and updater once the first milestone is working.
15. Final engineering decisions
Rabat–Salé 2026
Project architecture summary

2 cities

Rabat + Salé

Single-player

No multiplayer

Offline-first

Local gameplay

Hybrid updates

Latest available map data
Core stack
- Frontend: React + TypeScript
- Rendering: Three.js
- Desktop: Tauri 2
- World builder: Python
- Physics: Rapier
- Storage: SQLite + local GLB files
- Geographic data: OpenStreetMap + Copernicus DEM
- Modeling: Blender
  Non-negotiable requirements
- No multiplayer.
- No cloud dependency.
- No mandatory login.
- No online dependency for gameplay.
- Map updates must never corrupt existing worlds.
- All game assets must be available locally.
My recommendation: Start with Milestone 1
The first objective is not to build a huge city immediately. It is to create a stable desktop game engine capable of rendering and exploring a 3D environment. Then we connect the real geographical data pipeline.

One final architectural choice: keep the game engine independent of the map source. That way, if we later improve the geographical data, change terrain sources or add more accurate 3D building models, we won't need to rewrite the player controller or rendering engine.

Useful technical references:
- Three.js documentation
- Tauri 2 documentation
- OpenStreetMap replication updates
- Morocco geographical data
- Rapier physics engine
This is the architecture I would use for the project. Build the desktop foundation first, validate it on your GTX 1650, and then start generating the actual Rabat–Salé world.