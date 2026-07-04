# Destiny Manager — Architecture Overview

## Module Purpose

Destiny Manager integrates the Bungie.net API with the PVRD Framework to provide Destiny 2 item management, manifest browsing, armor generation, and OAuth authentication.

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Frontend (React/Vite)                           │
│                                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────────┐ │
│  │  Manifest    │  │   Armor      │  │   Armor      │  │   Auth     │ │
│  │  Browser     │  │  Inventory   │  │  Generator   │  │  Login     │ │
│  │              │  │              │  │              │  │            │ │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └─────┬──────┘ │
│         │                 │                  │                │         │
│  ┌──────┴─────────────────┴──────────────────┴────────────────┴───────┐ │
│  │                    fetch() → /api/destiny_manager/                 │ │
│  └──────────────────────────────┬─────────────────────────────────────┘ │
└─────────────────────────────────┼───────────────────────────────────────┘
                                  │
┌─────────────────────────────────┼───────────────────────────────────────┐
│                    Backend (Django / NinjaAPI)                          │
│                                  │                                      │
│         ┌────────────────────────┼────────────────────────┐             │
│         │           api_urls.py (Router Wiring)            │             │
│         └────────────────────────┼────────────────────────┘             │
│                                  │                                      │
│    ┌──────────┐   ┌─────────────┴──────────────┐   ┌──────────────┐    │
│    │ manifest │   │         api/                │   │   bungie/    │    │
│    │  _api.py │   │  armor_api.py               │   │  service.py  │    │
│    │          │   │  auth_api.py                │   │  (OAuth +   │    │
│    └────┬─────┘   │  bungie_api.py              │   │   API calls)│    │
│         │         └──────────────┬─────────────┘          │            │
│         │                        │                        │            │
│    ┌────┴─────┐          ┌───────┴────────┐      ┌───────┴────────┐   │
│    │ models.py│          │  armor/        │      │  auth/         │   │
│    │ (manifest│          │  service.py    │      │  service.py    │   │
│    │  table)  │          │  enums.py      │      │  (.env + OAuth)│   │
│    └─────────┘          └─────────────────┘      └────────────────┘   │
│                                                                      │
│    ┌──────────────────────────────────────────────────────────────┐  │
│    │              Celery Tasks (Background Jobs)                  │  │
│    │  manifest/tasks.py  — Manifest ingestion                     │  │
│    │  armor/tasks.py     — Armor generation & cleanup             │  │
│    │  bungie/tasks.py    — Account data fetching                  │  │
│    └──────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
                                  │
┌─────────────────────────────────┼───────────────────────────────────────┐
│                    External Services                                    │
│                                  │                                      │
│         ┌────────────────────────┼────────────────────────┐             │
│         │                                                               │
│    ┌────┴─────┐          ┌───────┴────────┐      ┌───────┴────────┐    │
│    │  Bungie  │          │   Manifest     │      │   .env         │    │
│    │   API    │          │   SQLite       │      │   (Credentials)│    │
│    │  (OAuth) │          │   (Local Cache)│      │               │    │
│    └─────────┘          └────────────────┘      └───────────────┘    │
└───────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow

### 1. Authentication Flow

```
User clicks "Login" → auth_api.py → get_oauth_auth_url()
    → Redirects to Bungie OAuth page
    → User authorizes → Bungie redirects back with code
    → oauth_callback() exchanges code for token
    → Token stored in Django session + encrypted in bungie_profile model
    → Profile stored in session for subsequent API calls
```

**Key files:**
- `server/auth/service.py` — `.env` credential loading, OAuth helpers
- `server/api/auth_api.py` — `/auth/` NinjaAPI router
- `server/armor/models.py` — `bungie_profile` model with `EncryptedTokenMixin`

### 2. Manifest Ingestion Flow

```
User clicks "Ingest Manifest" or Celery Beat triggers
    → manifest_api.py triggers ingest_manifest_task
    → manifest/service.py downloads manifest zip from Bungie
    → Extracts SQLite database to data/destiny_manifest/
    → Iterates all tables, upserts to manifest model
    → Progress logged via Celery task result
```

**Key files:**
- `server/manifest/service.py` — Download, extract, ingest logic
- `server/manifest/tasks.py` — Celery task wrapper
- `server/manifest/models.py` — `manifest` Django model

### 3. Armor Generation Flow

```
User visits /armor-generator
    → armor-generator.tsx calls GET /api/destiny_manager/armor/generate/
    → armor_api.py calls generate_armor_pieces() from service
    → Random armor pieces generated with archetype/tier rules
    → Response serialized to ArmorListOut schema
    → Frontend renders sortable DataGrid
```

**Key files:**
- `server/armor/service.py` — Generation logic and A* search
- `server/armor/enums.py` — ArmorArchetype, StatName, etc.
- `server/armor/tasks.py` — Celery task for background generation

---

## Key Design Patterns

### 1. Credential Management (`server/auth/service.py`)

Credentials are stored in `modules/destiny_manager/.env` (gitignored) and loaded via:
- `_get_credential()` — Reads from `.env` with file change caching
- `get_bungie_credentials()` — Returns raw credentials
- `get_bungie_credentials_masked()` — Returns masked values for safe display
- `save_bungie_credentials()` — Persists to `.env` with validation

### 2. Encrypted Token Storage (`server/armor/models.py`)

The `EncryptedTokenMixin` provides Fernet-based encryption (AES-128 CBC+HMAC) for OAuth refresh tokens stored in the `bungie_profile` model. Derived from Django's `SECRET_KEY`.

### 3. Thin Celery Task Wrappers

All Celery tasks are thin wrappers — business logic lives in `service.py` files. Tasks handle retry logic and error propagation only.

---

## API Endpoints Reference

| Prefix | Router | Purpose |
|--------|--------|---------|
| `/api/destiny_manager/manifest/` | `manifest_router` | Manifest browsing and ingestion |
| `/api/destiny_manager/armor/` | `armor_router` | Armor generation and inventory |
| `/api/destiny_manager/auth/` | `auth_router` | OAuth authentication |
| `/api/destiny_manager/bungie/` | `bungie_router` | Raw Bungie API proxy |

### Manifest Endpoints
- `GET /manifest/tables/` — List all manifest table names
- `GET /manifest/data/` — Cursor-paginated manifest rows with filtering
- `GET /manifest/item/` — Single manifest item with stats/sockets
- `POST /manifest/ingest/` — Queue manifest ingestion task

### Armor Endpoints
- `GET /armor/generate/` — Generate random armor pieces
- `GET /armor/viewer/` — Lookup armor item from manifest
- `POST /armor/sync/` — Sync user's inventory from Bungie
- `GET /armor/inventory/` — List synced armor pieces
- `GET /armor/classes/` — List class definitions
- `GET /armor/slots/` — List slot definitions
- `GET /armor/stat-defs/` — List stat definitions

### Auth Endpoints
- `GET /auth/status/` — Check authentication status
- `GET /auth/login-url/` — Get OAuth authorization URL
- `GET /auth/callback/` — Handle OAuth callback
- `POST /auth/logout/` — Clear session token
- `GET /auth/credentials/` — Get masked credentials
- `POST /auth/credentials/` — Save credentials
- `POST /auth/credentials/clear/` — Clear credentials

### Bungie API Endpoints
- `GET /bungie/components/` — List DestinyComponentType enums
- `POST /bungie/call/` — Proxy arbitrary Bungie API call

---

## Database Models

| Model | Table | Purpose |
|-------|-------|---------|
| `manifest` | `destiny_manager_manifest` | Bungie manifest records |
| `bungie_profile` | `destiny_manager_bungie_profile` | OAuth tokens and identity |
| `bungie_api_log` | `destiny_manager_bungie_api_log` | API call audit trail |
| `inventory_item` | `destiny_manager_inventory_item` | Raw inventory snapshots |
| `item_instance` | `destiny_manager_item_instance` | Normalized instance data |
| `armor_piece` | `destiny_manager_armor_piece` | Manifest-enriched armor |

---

## Frontend Routes

| Route | Component | Description |
|-------|-----------|-------------|
| `/destiny_manager` | `home.tsx` | Module landing page |
| `/destiny_manager/manifest` | `manifest-browser.tsx` | Manifest browser |
| `/destiny_manager/armor-viewer` | `armor-viewer.tsx` | Single armor item viewer |
| `/destiny_manager/armor-inventory` | `armor-inventory.tsx` | Synced inventory grid |
| `/destiny_manager/armor-detail/:piece_id` | `armor-detail.tsx` | Armor piece detail |
| `/destiny_manager/armor-generator` | `armor-generator.tsx` | Random armor generator |
| `/destiny_manager/api-handler` | `api-handler.tsx` | Bungie API call builder |
| `/destiny_manager/login` | `login.tsx` | OAuth login page |
| `/destiny_manager/oauth-credentials` | `oauth-credentials.tsx` | Credential management |

---

## Shared Types (`shared/types.ts`)

| Type | Purpose |
|------|---------|
| `ManifestRow` | Manifest record shape |
| `ArmorPiece` | Generated armor piece shape |
| `BungieApiResponse` | Bungie API response envelope |
| `BungieComponentDefinition` | Component type definition |
| `AuthStatus` | Authentication status response |
| `ArmorInventoryItem` | Synced inventory item shape |
| `ClassDefinition` | Destiny class (Titan/Hunter/Watcher) |
| `SlotDefinition` | Armor slot definition |
| `StatDefinition` | Stat hash-to-name mapping |
| `SyncInventoryResponse` | Inventory sync result |
