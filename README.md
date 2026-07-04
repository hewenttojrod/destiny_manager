# destiny_manager

PVRD Framework module for Destiny 2 item management via the Bungie API.

## Features

- **Manifest Browser** — browse and search the full Bungie Destiny 2 manifest database
- **Armor Viewer** — inspect individual armor piece stats and metadata
- **Armor Generator** — run the A* armor-set optimization algorithm
- **API Handler** — build and fire arbitrary Bungie API calls
- **OAuth Login** — authenticate with Bungie via OAuth 2.0

## Documentation

| Document | Purpose |
|----------|--------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Architecture overview, data flows, API endpoints, models, and routes |

## Structure

```
server/
  manifest/   — Manifest model, ingestion service, Celery tasks
  armor/      — Armor service and A* algorithm
  bungie/     — Bungie API client
  auth/       — OAuth flow helpers
  api/        — django-ninja routers
client/
  manifest/   — ManifestBrowser component
  armor/      — ArmorViewer, ArmorGenerator components
  bungie/     — API handler page
  auth/       — Login/callback pages
shared/
  types.ts    — Shared TypeScript types (ManifestRow, ArmorPiece, …)
```
