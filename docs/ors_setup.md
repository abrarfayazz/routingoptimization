# ORS Setup

This repo assumes a locally hosted openrouteservice instance at `http://localhost:8080/ors`.

## Quick Start

1. Copy `.env.example` to `.env`.
2. Place your `.osm.pbf` extract in `ors-docker/files/`.
3. Start ORS:

```bash
docker compose up -d
```

4. Check health:

```bash
curl http://localhost:8080/ors/v2/health
```

Expected response:

```json
{"status":"ready"}
```

## Notes

- The first graph build can take a while depending on your OSM extract size.
- Generated graphs, logs, and downloaded elevation cache are intentionally ignored by Git.
- For advanced ORS tuning, use the official openrouteservice Docker documentation and adapt the generated `ors-docker/config/ors-config.yml`.

