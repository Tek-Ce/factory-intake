# CLAUDE.md — Tractor Intake System

> **Project codename:** `intake`
> **What it is:** A closed-circle tractor intake system for tea factory field operations. Captures farmer deliveries at geo-fenced picking points, reconciles against factory weighbridge, exports Excel audit artifacts.
> **Not in scope:** Farmer-facing app, payments, ML fraud detection, weighbridge hardware integration.

---

## Read before writing any code

1. **`docs/ARCHITECTURE.md`** — the authoritative design. Schema, flows, module boundaries.
2. **This file (`CLAUDE.md`)** — conventions, non-negotiables, build order.

If anything in your generated code contradicts the architecture doc, the architecture doc wins. If the architecture doc is ambiguous, ask — do not guess.

---

## Non-negotiables

These are the rules the system is built around. Violating any of them is a bug regardless of what was asked for.

1. **Server time is authoritative.** Every record has `captured_at_server` (server-stamped) and optionally `captured_at_device` (advisory). Ordering, expiry, and "when did this happen" questions use server time.
2. **Device-generated UUIDs are for idempotency, not identity.** The server assigns the primary key. The device UUID is unique-indexed so duplicate submissions collapse to the same row.
3. **Chunks are ordered by `sequence_no`, not timestamp.** Device clocks drift; sequence numbers don't.
4. **Nothing is hard-deleted.** Cancel, void, or mark inactive. Every mutation writes to `audit_log`.
5. **Every write is idempotent.** The sync endpoint must be safe to retry. Test this explicitly.
6. **Every query scopes to the actor.** Clerks see their trip. Supervisors see their routes. Managers see their factory. No cross-factory leaks.
7. **Hard rules block at capture. Soft signals flag asynchronously.** Never mix them. A hard-rule violation returns a 4xx with an override mechanism. A soft signal writes to the `flags` table and returns success.
8. **Excel is an export, never an import.** Generate server-side, hash the file, store the hash. Users never re-upload edited Excel.
9. **Reconciliation variance is a first-class field.** Every trip has `weighbridge_kg` and `reconciliation_variance_kg`. Trips do not close without reconciliation.
10. **Keep it boring.** PostgreSQL, FastAPI, SQLAlchemy, Alembic, SQLite on device. No MongoDB, no Redis, no Kafka, no Celery unless a specific measured requirement forces it.

---

## Stack

### Server
- Python 3.11+
- FastAPI (async)
- SQLAlchemy 2.0 async + Alembic
- PostgreSQL 15+ with PostGIS extension (for geo-fencing queries)
- Pydantic v2 for all schemas
- `openpyxl` for Excel generation
- `pytest` + `pytest-asyncio` + `httpx` for tests
- `python-jose` for JWT
- `argon2-cffi` for password hashing (staff login)

### Device (later phase, not v1 server scope)
- Android (Kotlin), SQLite via Room
- Sync engine writes to server REST API

### Dashboard (later phase)
- React 18 + Vite + Tailwind
- Recharts for trip/reconciliation summaries
- Read-mostly; all writes go through server API

---

## Project structure

```
intake/
├── .env.example
├── CLAUDE.md
├── docs/
│   └── ARCHITECTURE.md
├── server/
│   ├── pyproject.toml
│   ├── alembic/
│   ├── alembic.ini
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── deps.py                    # FastAPI dependencies (get_db, get_current_staff, require_role)
│   │   ├── audit.py                   # audit_log writer, used by all services
│   │   ├── models/                    # SQLAlchemy models, one file per aggregate
│   │   │   ├── __init__.py
│   │   │   ├── reference.py           # farmers, factories, routes, picking_points, staff, tractors
│   │   │   ├── trip.py                # trips, staff_assignments
│   │   │   ├── session.py             # delivery_sessions, weight_chunks
│   │   │   ├── delivery.py            # deliveries, manager_overrides
│   │   │   ├── sync.py                # sync_events
│   │   │   ├── audit.py               # audit_log
│   │   │   └── flags.py               # flags
│   │   ├── schemas/                   # Pydantic, mirror model structure
│   │   ├── services/                  # business logic, one file per module
│   │   │   ├── registry_service.py
│   │   │   ├── trip_service.py
│   │   │   ├── session_service.py
│   │   │   ├── sync_service.py
│   │   │   ├── reconciliation_service.py
│   │   │   ├── export_service.py
│   │   │   ├── rules_engine.py        # hard rules + soft signals, pure functions
│   │   │   └── flags_service.py
│   │   └── api/v1/
│   │       ├── __init__.py
│   │       └── routes/
│   │           ├── auth.py
│   │           ├── registry.py        # CRUD for reference data (admin)
│   │           ├── trips.py
│   │           ├── sessions.py
│   │           ├── sync.py            # device sync endpoint
│   │           ├── reconciliation.py
│   │           ├── exports.py
│   │           └── flags.py
│   └── tests/
│       ├── conftest.py
│       ├── test_sync_idempotency.py   # critical — see non-negotiable #5
│       ├── test_rules_engine.py
│       ├── test_session_lifecycle.py
│       ├── test_reconciliation.py
│       └── test_export_generation.py
└── README.md
```

Each service file exports a class with async methods. Routes are thin — they parse input, call a service method, return a response. **Business logic never lives in route handlers.**

---

## Conventions

### Database
- All money/weight: `Numeric(12, 3)` — three decimals for kilos.
- All GPS: PostGIS `geography(POINT, 4326)`. Use `ST_DWithin` for radius checks.
- All IDs: `BigInteger` primary key, server-assigned.
- All device-originated records also carry a `*_uuid` (text, unique index) for idempotency.
- Every table: `created_at`, `updated_at` (server-stamped).
- Soft delete: `status` column, never a `deleted` boolean. Status values are per-entity enums.
- Indexes required: every FK, plus `(trip_id, farmer_id)` partial on open sessions, `(device_id, event_uuid)` on sync_events.

### API
- Base path: `/api/v1`
- Response envelope:
  ```json
  {"status": "success", "data": {...}}
  {"status": "error", "code": "RULE_VIOLATION", "message": "...", "details": {...}}
  ```
- Error codes are stable enum strings, not HTTP statuses. The device client branches on `code`.
- All POST endpoints that mutate state accept an `idempotency_key` header. Duplicate keys within 24h return the original response.
- Pagination: cursor-based (`?after=<id>&limit=50`), never offset.
- Timestamps in responses: ISO 8601 UTC with `Z` suffix.

### Services
- Pure where possible. `rules_engine` is entirely pure functions — input state, output list of rule results. Easy to test, easy to reason about.
- Services receive an `AsyncSession` as first argument. They do not create their own.
- Services return domain objects (Pydantic models), not ORM objects. Routes never see ORM objects directly.
- Every mutation goes through a service method that calls `audit.record(...)` before returning.

### Testing
- Every service method has a unit test.
- Every route has at least a happy-path integration test.
- **Sync idempotency has a dedicated test suite.** Submit same event 10x concurrently, assert exactly one row written.
- **Rules engine has a table-driven test suite** — parametrize inputs, assert exact flag output.
- Use a real Postgres test DB (dockerized), not SQLite. PostGIS functions won't work otherwise.

### Logging
- Structured JSON logs (`structlog`).
- Every request gets a `request_id`. Every sync batch gets a `batch_id`. Include in all log lines for that request.
- Log hard-rule violations at INFO, soft-signal detection at DEBUG, audit writes at INFO, sync rejections at WARNING.

---

## Build phases

Each phase is independently shippable and testable. Do not start phase N+1 until phase N passes its validation.

### Phase 0 — Scaffold
- Project structure per layout above
- `pyproject.toml`, `alembic.ini`, `.env.example`, `docker-compose.yml` with Postgres+PostGIS
- Empty `main.py` with `GET /api/v1/health` returning `{"status":"ok"}`
- Initial empty Alembic migration applies cleanly
- **Validation:** `docker compose up` + `uvicorn` + curl `/health` returns 200

### Phase 1 — Registry + Auth
- Models: factories, routes, picking_points, farmers, staff, tractors, staff_assignments
- Staff auth: phone + password (argon2), JWT with `staff_id` and `role` claims
- `require_role(...)` dependency
- CRUD routes for reference data (admin-only)
- `audit_log` table and `audit.record()` helper used by every mutation
- **Validation:** admin can create factory → route → picking point → farmers → staff. All writes appear in audit_log. Non-admin cannot access admin routes.

### Phase 2 — Rules engine (pure)
- `rules_engine.py` with:
  - `check_hard_rules(context) -> list[RuleResult]`
  - `compute_soft_signals(context) -> list[SignalResult]`
- No DB access inside rules engine — callers prepare context and pass it in
- Exhaustive table-driven tests covering every rule
- **Validation:** every rule in architecture doc §Fraud controls has a test case. 100% branch coverage on rules_engine.py.

### Phase 3 — Trip lifecycle
- Trip model, staff_assignments, trip state machine
- Routes: dispatch, open, close (reconciliation in Phase 6)
- State transitions validated; cannot open a closed trip, cannot close with open sessions
- **Validation:** full trip lifecycle through state diagram. Invalid transitions return 4xx with stable error codes.

### Phase 4 — Session & delivery capture
- `delivery_sessions`, `weight_chunks`, `deliveries`, `manager_overrides`
- Session lifecycle: open → add chunks → close → delivery row materialized in same transaction
- Hard rules invoked at session open and at each chunk add
- Soft signals computed at session close, written to `flags`
- **Validation:** open session, add 5 chunks, close → deliveries row created, matches sum, chunks immutable. Attempt duplicate chunk via idempotency key → second call returns same result, no duplicate row.

### Phase 5 — Sync endpoint
- `POST /api/v1/sync/batch` accepts array of events with `event_uuid` and `device_seq_no`
- Idempotent apply per event. Dedup on `event_uuid`.
- Returns per-event status array
- Concurrent submission test: 10 parallel requests with same batch, exactly one set of DB rows
- **Validation:** the idempotency test suite passes. Race conditions do not produce duplicates. Rejected events return clear error codes.

### Phase 6 — Reconciliation
- `weighbridge_kg` entry, variance computation
- Trip state `closed` → `reconciled` transition (supervisor role)
- Variance > tolerance requires notes
- Soft signal raised if variance > 2%
- **Validation:** close trip without weighbridge reading → cannot reconcile. Enter reading with variance in tolerance → reconciles clean. Out-of-tolerance without notes → 4xx.

### Phase 7 — Excel export
- `export_service.py` with three templates (trip manifest, farmer reconciliation, monthly summary)
- Server-side only, file hash stored
- Regenerable from DB; never cached as the source of truth
- **Validation:** generate export for reconciled trip → hash stable across regenerations when no data changes. Edit a chunk (via void) → new export has different hash.

### Phase 8 — Flags review queue
- Routes to list open flags, transition to investigating / cleared / upheld
- Scoped by role (clerks see none, supervisors see their routes, managers see factory)
- **Validation:** soft signals from phase 4 appear in queue. Manager can clear; audit log records disposition.

---

## What to build first (the critical path)

If you have to cut scope, build in this order:

1. Registry + auth (nothing works without it)
2. Rules engine (pure, testable, informs everything else)
3. Trip + session + delivery (the core value)
4. Sync (the core risk — get idempotency right early)
5. Reconciliation (closes the circle)
6. Excel export (the operational deliverable)
7. Flags queue (operational improvement, not MVP-critical)

Everything after step 6 is enhancement. Steps 1–6 = closed-circle v1.

---

## When you (Claude Code) are unsure

- **Ambiguous requirement?** Re-read `docs/ARCHITECTURE.md`. If still unclear, stop and ask. Do not infer business rules.
- **Tempted to add a library?** Check if the stdlib or an already-included dep does it. Justify additions in a comment.
- **Tempted to add a cache / queue / new service?** Don't. Follow non-negotiable #10. If you believe it's necessary, write the case in a comment and ask.
- **Tempted to denormalize for performance?** Don't. Measure first. Postgres indexes cover 99% of what you'll need at this scale.
- **Tempted to put business logic in a route?** Don't. Service layer.
- **Tempted to skip a test because "it's obvious"?** Especially don't. Sync idempotency and the rules engine are where bugs hide.

---

## Definition of done (per phase)

A phase is done when:
1. All models, schemas, services, routes for the phase exist and are wired.
2. Alembic migration for any new tables is generated, applied cleanly, and reverses cleanly.
3. Unit tests for every service method pass.
4. Integration tests for every route pass.
5. The phase's validation scenario (above) runs green end-to-end.
6. No linter warnings (`ruff check`), no type errors (`mypy app`).
7. `CHANGELOG.md` updated with phase summary and any deviations from this document.

If any of these fail, the phase is not done. No "I'll come back to it."
