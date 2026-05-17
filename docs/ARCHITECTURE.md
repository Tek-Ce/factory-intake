# Tractor Intake System — Refined Architecture

## Design principles

1. **Closed-circle operations.** Every trip has a defined start, a defined end, and a definite reconciled output. Nothing stays "in-flight" overnight.
2. **Single source of truth.** One authoritative database (PostgreSQL). Local device storage is a buffer, Excel is an export artifact. Neither is authoritative.
3. **Provisional → committed.** Chunks are provisional during a session. Once a session closes, a delivery row is written and is immutable except via an auditable void/correction flow.
4. **Boring infrastructure.** Postgres + FastAPI + SQLite on device + a Kotlin/Android client. No MongoDB, no ETL warehouse, no ML layer until there's data to calibrate against.
5. **Hard rules block; soft signals flag.** Fraud controls that must not be bypassed run at capture time. Probabilistic signals feed a review queue.
6. **Server time is truth.** Device clocks are advisory. Sequence numbers, not timestamps, determine chunk order within a session.

---

## System shape

```
┌───────────────────────────────────────────────────────────────────────────┐
│  FIELD (offline-tolerant)                                                 │
│                                                                           │
│   Clerk tablet (Android + SQLite)     Driver phone (GPS pings)            │
│         │                                    │                            │
│         └──────────── sync (when online) ────┘                            │
│                       │                                                   │
└───────────────────────┼───────────────────────────────────────────────────┘
                        │
                        ▼
┌───────────────────────────────────────────────────────────────────────────┐
│  SERVER (authoritative)                                                   │
│                                                                           │
│   FastAPI sync API  ──▶  PostgreSQL + PostGIS  ──▶  Excel export service  │
│                                │                                          │
│                                ├──▶  Fraud rules engine (sync, at write)  │
│                                └──▶  Review queue (async, soft signals)   │
│                                                                           │
│   Manager web dashboard (read-mostly)                                     │
└───────────────────────────────────────────────────────────────────────────┘
```

---

## Module map (closed-circle operations)

Each module has a defined input, a defined output, and a reconciliation checkpoint.

| Module | Input | Output | Close condition |
|--------|-------|--------|-----------------|
| **1. Registry** | Farmer/staff/route/point/tractor setup | Reference data | Admin approval |
| **2. Trip Lifecycle** | Trip dispatch | Trip record with assigned staff & tractor | Trip closure (clerk + driver confirm) |
| **3. Session Capture** | Farmer presents at point | Session with chunks | Clerk closes session |
| **4. Delivery Commit** | Closed session | Immutable delivery row | Auto on session close |
| **5. Sync** | Device events | Server records | Idempotent apply + ack |
| **6. Reconciliation** | Trip deliveries + weighbridge reading | Reconciled trip | Supervisor sign-off |
| **7. Export** | Reconciled trip | Excel audit artifact | File generated + stored |
| **8. Review Queue** | Soft signals from rules engine | Investigated / cleared flags | Manager disposition |

A trip is **not closed** until its reconciliation is signed off. A day is **not closed** until all trips are closed. This is the "closed circle."

---

## Data model (relational, PostgreSQL)

### Reference tables

```
farmers
  id (PK, server-assigned int)
  farmer_code (unique, human-readable)
  name, phone, national_id_hash
  factory_id (FK)
  home_gps (POINT)
  expected_yield_min, expected_yield_max (daily, kg)
  status (active/suspended/retired)
  created_at, updated_at

factories
  id, name, code, location (POINT)

routes
  id, factory_id (FK), name, status

picking_points
  id, route_id (FK), name
  gps (POINT), radius_m (default 100)
  sequence_no (order along route)
  status

staff
  id, staff_code, name, phone, role (clerk/driver/supervisor/manager)
  status

staff_assignments   -- replaces flat FK on staff
  id, staff_id (FK), trip_id (FK)
  role (clerk/driver/supervisor)
  assigned_at

tractors
  id, registration_no, capacity_kg, status
```

### Operational tables

```
trips
  id, trip_code, route_id (FK), tractor_id (FK)
  scheduled_date
  status (dispatched / in_progress / closed / reconciled / cancelled)
  opened_at, closed_at, reconciled_at
  opened_by, closed_by, reconciled_by (FK staff)
  weighbridge_kg (nullable, filled at factory gate)
  reconciliation_variance_kg (computed)
  reconciliation_notes

delivery_sessions
  id, session_uuid (device-generated, for idempotency)
  trip_id (FK), farmer_id (FK), point_id (FK)
  opened_by (FK staff), opened_at, opened_gps (POINT)
  closed_by (FK staff), closed_at, closed_gps (POINT)
  status (open / closed / cancelled / voided)
  cancel_reason, void_reason
  total_kg (computed on close)
  chunk_count (computed on close)
  UNIQUE (trip_id, farmer_id) WHERE status IN ('open','closed')

weight_chunks
  id, chunk_uuid (device-generated, for idempotency)
  session_id (FK), sequence_no (within session)
  weight_kg
  captured_at_device (advisory), captured_at_server (authoritative)
  captured_gps (POINT), gps_accuracy_m
  scale_source (manual / bluetooth_scale)
  status (valid / voided)
  void_reason
  UNIQUE (session_id, sequence_no)

deliveries       -- materialized on session closure, immutable
  id, delivery_code
  session_id (FK, unique), trip_id (FK), farmer_id (FK), point_id (FK)
  total_kg, chunk_count
  closed_at
  flags (JSONB array of soft-signal flags raised)
  status (committed / voided)

manager_overrides
  id, actor_id (FK staff, must be supervisor+), target_type, target_id
  reason, created_at, review_state
```

### Sync & audit

```
sync_events       -- device-originated, idempotent replay
  id, device_id, event_uuid (unique), event_type
  payload (JSONB), device_seq_no
  received_at_server, applied_at_server
  state (received / applied / rejected / duplicate)
  rejection_reason

audit_log         -- every mutation, append-only
  id, actor_id, actor_type (staff/system/sync)
  entity_type, entity_id
  action, before_state, after_state
  created_at
```

### Review queue

```
flags
  id, entity_type, entity_id
  rule_code, severity (hard/soft)
  message, detected_at
  state (open / investigating / cleared / upheld)
  disposition_by (FK staff), disposition_at, disposition_notes
```

---

## Key flows

### Trip lifecycle

1. **Dispatch** (server, manager): create trip, assign route, tractor, clerk, driver, supervisor. Status `dispatched`.
2. **Open trip** (clerk, on tablet): clerk confirms staff present, captures GPS. Status `in_progress`.
3. **Session capture loop** (see next flow).
4. **Close trip** (clerk): no sessions may be open. Status `closed`.
5. **Weighbridge reading** (factory gate, entered by supervisor): `weighbridge_kg` set.
6. **Reconciliation** (supervisor): reviews variance (sum of deliveries vs weighbridge). If within tolerance (configurable, default ±2%), signs off. If not, notes required. Status `reconciled`.

Reconciled trips are closed-circle complete.

### Session capture

1. **Open session:** clerk selects farmer → device checks GPS against `picking_points.gps ± radius_m`. If fix accuracy worse than threshold (e.g. 30m), prompt retry before allowing open. Assign `session_uuid` locally.
2. **Add chunk:** clerk enters weight (or receives from Bluetooth scale). Device stamps `sequence_no` (monotonic within session), `chunk_uuid`, local GPS. Saved to SQLite immediately.
3. **Hard rules at chunk:** if session running total would exceed `farmer.expected_yield_max`, require supervisor override code to continue. If GPS drift > radius, mark chunk with warning flag but don't block (clerk must resolve at session close).
4. **Close session:** device aggregates chunks, writes closing GPS, marks status `closed`. Enqueues for sync.
5. **Server apply:** on sync, server validates, idempotently creates session + chunks + delivery row in one transaction. Runs soft-signal rules, writes any flags.

### Sync protocol

- Device maintains an append-only `outbox` of events with `device_seq_no`.
- Sync endpoint accepts batches, processes in order, returns per-event status.
- Server dedupes on `event_uuid`. Duplicate = success (idempotent).
- Server-assigned IDs returned to device; device stores server-side primary key alongside its UUID.
- On server rejection (e.g. farmer doesn't exist, trip already closed), event moved to `dead_letter` state on device; supervisor resolves.
- Device never deletes local data until server acks and a retention window passes. Local SQLite is a 30-day rolling buffer.

### Fraud controls

**Hard rules (block at capture, require override with reason logged):**
- Session total > farmer's registered max daily yield
- GPS fix older than 60s or accuracy > 30m
- Farmer already has closed session on this trip
- Trip not in `in_progress` status

**Soft signals (flag for review queue, don't block):**
- Chunk weights unusually uniform (possible fabrication) — std dev < threshold
- Session duration vs total weight outside expected range
- GPS drift within session > radius_m
- Farmer delivering at picking point they've never used before (after baseline period of 30 days)
- Reconciliation variance > 2% on closing trip

Soft signals are *computed after the fact* and written to the `flags` table. They never block operations.

### Excel export

- Server-side generation only. Clerk devices cannot produce the authoritative Excel.
- Three templates:
  1. **Trip manifest** — one row per chunk, full audit trail.
  2. **Farmer reconciliation** — one row per farmer per trip, with chunk count and total.
  3. **Monthly summary** — aggregated per farmer / route / tractor.
- Generated on reconciliation close, stored with hash for tamper detection.
- Regenerable on demand (always recomputed from DB; never edited).

---

## What's explicitly out of scope for v1

- ML-based fraud detection (needs 3+ months of data first)
- Weighbridge hardware integration (manual entry for now)
- Farmer mobile app
- Payment/pricing calculation (handoff point to existing systems)
- Multi-factory cross-cutting reports
