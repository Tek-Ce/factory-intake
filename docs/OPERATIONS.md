# System Operations Architecture

## Tractor Intake System — How It Works

This document describes the complete operational flow of the system from deployment to daily use.

---

## 1. System Setup Flow

```
DEPLOY
  |
  v
Server starts --> Auto-seeds Super Admin (from .env)
  |
  v
Super Admin logs in (phone: 0700000000 / password: admin123)
  |
  v
Creates ONE Factory (e.g. "Kericho Tea Factory")
  |                                    
  |--- All subsequent data belongs to this factory
  |--- Deleting the factory cascades to ALL child data
  v
Creates Staff accounts:
  |--- Manager    (runs factory operations)
  |--- Supervisor (oversees routes, reconciles)
  |--- Clerk      (captures deliveries in field)
  |--- Driver     (assigned to trips)
  v
Creates Routes (collection paths from the factory)
  |
  v
Creates Picking Points per route (GPS-fenced locations)
  |
  v
Registers Farmers (with expected yield ranges)
  |
  v
Registers Tractors (transport vehicles)
  |
  v
SYSTEM READY FOR OPERATIONS
```

---

## 2. Role Hierarchy

```
super_admin ──── Global. Creates/deletes factory. Manages all users.
    |            Not tied to any factory.
    v
  manager ────── Per-factory. Dispatches trips. Creates staff, routes,
    |            farmers, tractors. Can reconcile and export.
    v
 supervisor ──── Per-factory. Opens/closes trips. Reconciles.
    |            Reviews flags. Downloads exports.
    v
   clerk ─────── Per-factory. Opens sessions, captures weight chunks
    |            in the field. Cannot reconcile or review flags.
    v
  driver ─────── Per-factory. Assigned to trips for transport.
                 No direct system actions.
```

**Rule:** `super_admin` bypasses all role checks. Every other role must match explicitly.

---

## 3. The Closed Circle — Trip Lifecycle

This is the core of the system. Every trip follows this exact path:

```
                    DISPATCH
                       |
          Manager creates trip:
          - Assigns route + tractor
          - Assigns clerk, driver, supervisor
          - Status: DISPATCHED
                       |
                       v
                     OPEN
                       |
          Clerk/Supervisor opens trip:
          - Status: DISPATCHED --> IN_PROGRESS
          - opened_at stamped (server time)
                       |
                       v
              FIELD OPERATIONS
                       |
          For each farmer at each picking point:
          1. Open session (farmer + point + GPS)
          2. Add weight chunks (sequence-ordered)
          3. Close session --> Delivery materialized
          (see Section 4 for detail)
                       |
                       v
                     CLOSE
                       |
          Clerk/Supervisor closes trip:
          - Validates: NO open sessions remaining
          - Status: IN_PROGRESS --> CLOSED
          - closed_at stamped
                       |
                       v
                  WEIGHBRIDGE
                       |
          Supervisor enters factory weighbridge reading:
          - weighbridge_kg recorded on trip
                       |
                       v
                  RECONCILE
                       |
          Supervisor reconciles:
          - variance = weighbridge_kg - sum(all deliveries)
          - variance_pct = (variance / delivery_total) * 100
          - If |variance| > 2%: notes required + flag raised
          - Status: CLOSED --> RECONCILED
                       |
                       v
                    EXPORT
                       |
          Manager/Supervisor downloads Excel:
          - Trip Manifest (every chunk, every farmer)
          - Farmer Reconciliation (totals per farmer)
          - File hash (SHA-256) for audit integrity
                       |
                       v
                 CIRCLE CLOSED
```

**State machine (no skipping, no going back):**

```
dispatched --> in_progress --> closed --> reconciled
```

---

## 4. Session & Delivery Capture

Within an open trip, sessions capture the actual farmer deliveries:

```
OPEN SESSION
  |
  Clerk at picking point scans/selects farmer
  System checks HARD RULES:
  - Is trip in_progress?              --> if no: BLOCKED (400)
  - Does farmer already have a        --> if yes: BLOCKED (400)
    closed session on this trip?         (no double-dipping)
  - Is GPS accuracy < 30m?            --> if no: BLOCKED (400)
  - Is GPS fix < 60s old?             --> if no: BLOCKED (400)
  |
  All rules pass --> Session created (status: OPEN)
  |
  v
ADD CHUNKS (one per weighing)
  |
  Each chunk = one weight reading:
  - weight_kg (3 decimal places)
  - sequence_no (device-assigned, monotonic)
  - GPS + accuracy
  - scale_source (manual / bluetooth)
  |
  System checks per chunk:
  - Is running total > farmer max yield?  --> BLOCKED (400)
  - Idempotent on chunk_uuid              --> duplicate returns existing
  |
  v
CLOSE SESSION
  |
  System computes:
  - total_kg = sum of all valid chunks (ordered by sequence_no)
  - chunk_count
  |
  System runs SOFT SIGNALS:
  - Uniform weights? (std dev < 0.5kg)    --> Flag: UNIFORM_WEIGHTS
  - Speed anomaly? (> 200 kg/min)         --> Flag: SPEED_ANOMALY
  - GPS drift? (left picking point)       --> Flag: GPS_DRIFT
  - First visit to this point?            --> Flag: NEW_POINT_FOR_FARMER
  |
  Flags written to flags table (state: OPEN)
  Session status: OPEN --> CLOSED
  |
  v
DELIVERY MATERIALIZED
  |
  In the same transaction:
  - Delivery row created (immutable snapshot)
  - delivery_code assigned
  - total_kg, chunk_count, flags stored
  - Status: COMMITTED
```

**One farmer = one session per trip. No exceptions.**

---

## 5. Hard Rules vs Soft Signals

The system separates blocking checks from advisory flags:

### Hard Rules (block immediately, return 400)

| Rule | When Checked | What Happens |
|------|-------------|--------------|
| TRIP_NOT_IN_PROGRESS | Session open, chunk add | Request rejected |
| DUPLICATE_FARMER_SESSION | Session open | Farmer can't deliver twice on same trip |
| GPS_ACCURACY_LOW | Session open | Device GPS too unreliable (> 30m) |
| GPS_FIX_STALE | Session open | GPS reading too old (> 60s) |
| EXCEEDS_MAX_YIELD | Chunk add | Running total exceeds farmer's max yield |

### Soft Signals (flag asynchronously, return 200)

| Signal | When Detected | What It Means |
|--------|--------------|---------------|
| UNIFORM_WEIGHTS | Session close | All chunks same weight — possible manipulation |
| SPEED_ANOMALY | Session close | Capturing too fast — unrealistic |
| GPS_DRIFT | Session close | Device moved outside picking point radius |
| NEW_POINT_FOR_FARMER | Session close | Farmer delivering at unfamiliar point |
| RECONCILIATION_VARIANCE | Reconciliation | Weighbridge vs deliveries differ > 2% |

**Hard rules protect data integrity. Soft signals detect fraud patterns for review.**

---

## 6. Reconciliation & Variance

```
TRIP CLOSED (all sessions closed, all deliveries committed)
     |
     v
WEIGHBRIDGE ENTRY
     |
     Supervisor enters factory scale reading (weighbridge_kg)
     |
     v
RECONCILE
     |
     System computes:
     |
     delivered_total = SUM(delivery.total_kg) for all committed deliveries on trip
     variance_kg    = weighbridge_kg - delivered_total
     variance_pct   = (variance_kg / delivered_total) * 100
     |
     |--- If |variance_pct| <= 2.0% --> Trip reconciled (clean)
     |
     |--- If |variance_pct| > 2.0%:
     |      - Reconciliation notes REQUIRED (explains the gap)
     |      - Flag raised: RECONCILIATION_VARIANCE (severity: soft)
     |      - Trip still reconciles, but flag goes to review queue
     |
     v
RECONCILED
     |
     Trip status = 'reconciled'
     Excel exports now available
```

**Example:**
- Deliveries total: 2,450 kg (sum from field sessions)
- Weighbridge: 2,500 kg
- Variance: +50 kg (+2.04%) --> Notes required, flag raised

---

## 7. Flag Review Queue

Flags flow through a simple state machine:

```
OPEN -----> INVESTIGATING -----> CLEARED  (false alarm)
  |              |
  |              +--------------> UPHELD   (confirmed issue)
  |
  +----------------------------> CLEARED  (dismissed directly)
```

- **Supervisors** see flags for their routes
- **Managers** see all flags for their factory
- **Disposition** is recorded: who cleared/upheld, when, notes
- Every state change is auditable

---

## 8. Data Cascade on Factory Delete

When super_admin deletes a factory, everything attached is deactivated:

```
FACTORY (status: inactive)
  |
  +-- Routes (all --> inactive)
  |     |
  |     +-- Picking Points (all --> inactive)
  |
  +-- Farmers (all --> inactive)
  |
  +-- Staff (all except super_admin --> inactive)
  |
  +-- Tractors (all --> inactive)
```

**Trips and deliveries are NOT deleted** — they remain as historical records. Only the reference data is deactivated, preventing new operations.

---

## 9. Idempotency & Sync Safety

Every write endpoint is safe to retry:

| Entity | Idempotency Key | Behavior on Duplicate |
|--------|----------------|----------------------|
| Session | session_uuid | Returns existing session |
| Chunk | chunk_uuid | Returns existing chunk |
| Sync Event | device_id + event_uuid | Returns "duplicate" status |

The device can lose connectivity and retry the same batch — the server will never create duplicate records.

---

## 10. Excel Exports

Two export types, both server-generated with SHA-256 hash:

### Trip Manifest
Every weight chunk captured on the trip:
| Trip Code | Farmer Code | Farmer Name | Seq # | Weight (kg) | Scale Source | Captured At |

### Farmer Reconciliation
Summary per farmer:
| Trip Code | Farmer Code | Farmer Name | Total (kg) | Chunks | Closed At |

**Excel is output only.** Files are generated from the database on demand. The hash ensures the export hasn't been tampered with.

---

## 11. API Endpoint Map

### Auth
| Method | Path | Role | Action |
|--------|------|------|--------|
| POST | /auth/login | any | Login with phone + password |

### Registry (Reference Data)
| Method | Path | Role | Action |
|--------|------|------|--------|
| POST | /registry/factories | super_admin, manager | Create factory |
| GET | /registry/factories | super_admin, manager | List factories |
| DELETE | /registry/factories/:id | super_admin | Cascade-deactivate factory |
| POST | /registry/routes | manager | Create route |
| GET | /registry/routes | manager, supervisor | List routes |
| POST | /registry/picking-points | manager | Create picking point |
| GET | /registry/picking-points | manager, supervisor, clerk | List points by route |
| POST | /registry/farmers | manager | Register farmer |
| GET | /registry/farmers | manager, supervisor, clerk | List farmers |
| POST | /registry/staff | super_admin, manager | Create staff account |
| GET | /registry/staff | manager, supervisor | List staff |
| POST | /registry/tractors | manager | Register tractor |
| GET | /registry/tractors | manager, supervisor | List tractors |

### Trip Operations
| Method | Path | Role | Action |
|--------|------|------|--------|
| POST | /trips | manager | Dispatch trip |
| POST | /trips/:id/open | clerk, supervisor, manager | Open trip |
| POST | /trips/:id/close | clerk, supervisor, manager | Close trip |
| GET | /trips | authenticated | List trips |
| GET | /trips/:id | authenticated | Get trip detail |

### Session & Delivery
| Method | Path | Role | Action |
|--------|------|------|--------|
| POST | /sessions | clerk, supervisor, manager | Open session |
| POST | /sessions/chunks | clerk, supervisor, manager | Add weight chunk |
| POST | /sessions/close | clerk, supervisor, manager | Close session |
| GET | /sessions?trip_id=X | authenticated | List sessions |
| GET | /sessions/:id/chunks | authenticated | List chunks |

### Reconciliation
| Method | Path | Role | Action |
|--------|------|------|--------|
| POST | /reconciliation/:id/weighbridge | supervisor, manager | Set weighbridge reading |
| POST | /reconciliation/:id/reconcile | supervisor, manager | Reconcile trip |

### Exports
| Method | Path | Role | Action |
|--------|------|------|--------|
| GET | /exports/trip/:id/manifest | supervisor, manager | Download trip manifest XLSX |
| GET | /exports/trip/:id/farmer-reconciliation | supervisor, manager | Download farmer recon XLSX |

### Flags
| Method | Path | Role | Action |
|--------|------|------|--------|
| GET | /flags | supervisor, manager | List flags |
| PATCH | /flags/:id | supervisor, manager | Update flag state |

### Device Sync
| Method | Path | Role | Action |
|--------|------|------|--------|
| POST | /sync/batch | authenticated | Submit batch of device events |

---

## 12. A Typical Day

```
06:00  Manager logs in
       Dispatches 3 trips for today's routes
       Assigns clerk + driver + supervisor to each

07:00  Clerks arrive at routes, open their trips
       Status: dispatched --> in_progress

07:30  Clerk at Picking Point "Kapsisiywa":
       - Opens session for Farmer Jane (GPS checked)
       - Weighs 3 batches: 45.2 kg, 38.7 kg, 41.0 kg
       - Closes session --> Delivery: 124.9 kg
       - Moves to next farmer

12:00  All farmers served. Clerk closes trip.
       System validates: all sessions closed --> OK
       Status: in_progress --> closed

13:00  Tractor arrives at factory.
       Supervisor weighs on factory scale: 2,487 kg
       Enters weighbridge reading into system.

13:15  Supervisor hits "Reconcile":
       - Field deliveries total: 2,450 kg
       - Weighbridge: 2,487 kg
       - Variance: +37 kg (+1.51%) --> CLEAN (< 2%)
       - Status: closed --> reconciled

13:30  Manager downloads Excel reports:
       - Trip manifest (every chunk from every farmer)
       - Farmer reconciliation (totals per farmer)

14:00  Manager reviews Flags queue:
       - UNIFORM_WEIGHTS on Trip #2 Session #47 --> Investigates
       - NEW_POINT_FOR_FARMER on Trip #3 --> Clears (farmer moved)

       CIRCLE CLOSED. Every kg accounted for.
```

---

## 13. Database Tables

| Table | Purpose | Key Fields |
|-------|---------|------------|
| factories | The tea factory | name, code, location, status |
| routes | Collection paths | factory_id, name |
| picking_points | GPS-fenced stops | route_id, gps, radius_m |
| farmers | Tea growers | farmer_code, factory_id, yield min/max |
| staff | System users | phone, role, factory_id, password_hash |
| tractors | Transport | registration_no, capacity_kg |
| staff_assignments | Staff-to-trip links | staff_id, trip_id, role |
| trips | The core record | trip_code, route_id, status, weighbridge_kg, variance |
| delivery_sessions | Field capture sessions | trip_id, farmer_id, point_id, total_kg |
| weight_chunks | Individual weighings | session_id, sequence_no, weight_kg |
| deliveries | Materialized totals | session_id (1:1), total_kg, flags |
| sync_events | Device event log | device_id, event_uuid, payload |
| flags | Fraud signals | rule_code, severity, state |
| audit_log | Mutation history | entity_type, action, before/after |

---

## 14. Tech Stack

| Layer | Technology |
|-------|-----------|
| Database | PostgreSQL 15+ with PostGIS |
| Backend | Python 3.11+, FastAPI (async), SQLAlchemy 2.0, Alembic |
| Auth | JWT (HS256), argon2 password hashing |
| Exports | openpyxl (XLSX) + SHA-256 integrity hash |
| Frontend | React 18, Vite, Tailwind CSS, Recharts, Axios |
| GPS | PostGIS geography(POINT, 4326), ST_DWithin |
