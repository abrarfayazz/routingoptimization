# School Routing Optimization

Public-safe common repository for GIS-based school restructuring, nearest-facility matching, and mid-day-meal delivery routing using Python and a locally hosted openrouteservice instance.

## What This Repo Covers

- School access analysis for habitations and school tiers
- Nearest-facility assignment with Haversine prefiltering plus ORS road distance
- Central-kitchen delivery route planning with clustering and route summaries
- Docker-based local ORS setup for reproducible routing workflows

## Why This Repo Exists

The original project files were split across many task folders and mixed code with raw spreadsheets, generated maps, and sensitive operational data. This repo keeps only the reusable logic and replaces all original data with safe samples.

## Repository Layout

```text
school-routing-optimization/
├── data/
│   └── samples/
├── docs/
├── ors-docker/
├── src/
│   └── school_routing/
├── tests/
├── docker-compose.yml
└── pyproject.toml
```

## Install

```bash
cd "/Users/abrarfayaz/Documents/New project/school-routing-optimization"
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## ORS Setup

This project expects ORS at `http://localhost:8080/ors`.

```bash
cp .env.example .env
docker compose up -d
curl http://localhost:8080/ors/v2/health
```

More detail: [docs/ors_setup.md](/Users/abrarfayaz/Documents/New project/school-routing-optimization/docs/ors_setup.md)

## CLI Workflows

### 1. Multi-tier school access

```bash
school-routing school-access \
  --habitations data/samples/school_access_habitations.csv \
  --schools data/samples/school_access_schools.csv \
  --output outputs/school_access.csv
```

### 2. Nearest-facility assignment

```bash
school-routing nearest-facility \
  --origins data/samples/facility_assignment_origins.csv \
  --destinations data/samples/facility_assignment_destinations.csv \
  --output outputs/facility_assignment.csv \
  --radius-meters 1000,3000,5000
```

### 3. Central-kitchen routing

```bash
school-routing kitchen-routes \
  --stops data/samples/kitchen_stops.csv \
  --output-dir outputs/kitchen_routes
```

This generates:

- `route_summary.csv`
- `route_summary.json`
- `route_map.html`

## Original Work

- `school-access` captures the habitation-to-school and tiered access logic.
- `nearest-facility` captures the AWC, FPS, airport-nearby, and similar nearest-node tasks.
- `kitchen-routes` captures the central-kitchen clustering and route balancing work in MDM (Mid-day-meal) Distribution

## Public-Safety Rules

- No original raw spreadsheets are included.
- No Aadhaar, child-level, or personally identifying data is included.
- No generated ORS graphs, logs, or heavy local GIS outputs are tracked.

See [docs/publication_notes.md](/Users/abrarfayaz/Documents/New project/school-routing-optimization/docs/publication_notes.md).

