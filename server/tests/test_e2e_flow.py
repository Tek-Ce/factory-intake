"""End-to-end test: full closed-circle flow."""
import asyncio
import uuid
from datetime import datetime, timezone, timedelta

import httpx

BASE = "http://localhost:8000/api/v1"


def make_jwt(staff_id: int, role: str, factory_id: int) -> str:
    from jose import jwt
    payload = {
        "sub": str(staff_id), "role": role, "factory_id": factory_id,
        "exp": datetime.now(timezone.utc) + timedelta(hours=8),
    }
    return jwt.encode(payload, "dev-secret-key-change-in-production", algorithm="HS256")


def seed_manager():
    import asyncpg
    from argon2 import PasswordHasher
    ph = PasswordHasher()

    async def _seed():
        conn = await asyncpg.connect("postgresql://intake:intake@localhost:5434/intake")
        fid = await conn.fetchval(
            "INSERT INTO factories (name, code, status, created_at, updated_at) "
            "VALUES ($1, $2, 'active', NOW(), NOW()) RETURNING id",
            "Kericho Tea Factory", "KTF-001"
        )
        mid = await conn.fetchval(
            "INSERT INTO staff (staff_code, name, phone, role, password_hash, factory_id, status, created_at, updated_at) "
            "VALUES ($1, $2, $3, $4, $5, $6, 'active', NOW(), NOW()) RETURNING id",
            "MGR-001", "John Manager", "0700000001", "manager", ph.hash("manager123"), fid
        )
        await conn.close()
        return fid, mid

    return asyncio.run(_seed())


def main():
    factory_id, manager_id = seed_manager()
    headers = {"Authorization": f"Bearer {make_jwt(manager_id, 'manager', factory_id)}"}
    print(f"=== 1. SEED: Factory={factory_id}, Manager={manager_id} ===")

    with httpx.Client(base_url=BASE, timeout=30) as c:
        print("\n=== 2. REGISTRY ===")
        r = c.post("/registry/routes", json={"factory_id": factory_id, "name": "Kericho North"}, headers=headers)
        assert r.status_code == 200, f"Route: {r.text}"
        route_id = r.json()["data"]["id"]

        r = c.post("/registry/picking-points", json={
            "route_id": route_id, "name": "Kapsisiywa", "latitude": -0.37, "longitude": 35.28,
            "radius_m": 100, "sequence_no": 1
        }, headers=headers)
        assert r.status_code == 200
        point_id = r.json()["data"]["id"]

        r = c.post("/registry/farmers", json={
            "farmer_code": "FRM-001", "name": "Jane Farmer", "phone": "0711111111",
            "factory_id": factory_id, "expected_yield_min": 10, "expected_yield_max": 200
        }, headers=headers)
        assert r.status_code == 200
        farmer_id = r.json()["data"]["id"]

        staff_ids = {}
        for code, name, phone, role, pw in [
            ("CLK-001", "Alice Clerk", "0722222222", "clerk", "clerk123"),
            ("DRV-001", "Bob Driver", "0733333333", "driver", "driver123"),
            ("SUP-001", "Carol Sup", "0744444444", "supervisor", "super123"),
        ]:
            r = c.post("/registry/staff", json={
                "staff_code": code, "name": name, "phone": phone,
                "role": role, "password": pw, "factory_id": factory_id
            }, headers=headers)
            assert r.status_code == 200, f"Staff {code}: {r.text}"
            staff_ids[role] = r.json()["data"]["id"]

        r = c.post("/registry/tractors", json={"registration_no": "KBZ-123T", "capacity_kg": 5000}, headers=headers)
        assert r.status_code == 200
        tractor_id = r.json()["data"]["id"]
        print(f"  Route={route_id} Point={point_id} Farmer={farmer_id} Tractor={tractor_id}")
        print(f"  Clerk={staff_ids['clerk']} Driver={staff_ids['driver']} Sup={staff_ids['supervisor']}")

        print("\n=== 3. AUTH ===")
        r = c.post("/auth/login", json={"phone": "0722222222", "password": "clerk123"})
        assert r.status_code == 200, f"Login: {r.text}"
        clerk_h = {"Authorization": f"Bearer {r.json()['access_token']}"}
        print("  Clerk logged in")

        print("\n=== 4. TRIP ===")
        r = c.post("/trips", json={
            "route_id": route_id, "tractor_id": tractor_id,
            "scheduled_date": datetime.now(timezone.utc).isoformat(),
            "clerk_id": staff_ids["clerk"], "driver_id": staff_ids["driver"],
            "supervisor_id": staff_ids["supervisor"]
        }, headers=headers)
        assert r.status_code == 200, f"Dispatch: {r.text}"
        trip_id = r.json()["data"]["id"]
        print(f"  Dispatched: {r.json()['data']['trip_code']}")

        r = c.post(f"/trips/{trip_id}/open", json={}, headers=clerk_h)
        assert r.status_code == 200, f"Open: {r.text}"
        print("  Opened")

        print("\n=== 5. SESSION ===")
        sid_uuid = str(uuid.uuid4())
        r = c.post("/sessions", json={
            "session_uuid": sid_uuid, "trip_id": trip_id, "farmer_id": farmer_id,
            "point_id": point_id, "gps_latitude": -0.37, "gps_longitude": 35.28, "gps_accuracy_m": 10
        }, headers=clerk_h)
        assert r.status_code == 200, f"Open session: {r.text}"
        session_id = r.json()["data"]["id"]
        print(f"  Opened session {session_id}")

        weights = [12.5, 15.3, 8.7, 22.1, 11.4]
        last_uuid = None
        for i, w in enumerate(weights):
            last_uuid = str(uuid.uuid4())
            r = c.post("/sessions/chunks", json={
                "chunk_uuid": last_uuid, "session_id": session_id, "sequence_no": i+1,
                "weight_kg": w, "scale_source": "manual",
                "gps_latitude": -0.37, "gps_longitude": 35.28, "gps_accuracy_m": 10
            }, headers=clerk_h)
            assert r.status_code == 200, f"Chunk {i+1}: {r.text}"
        total = sum(weights)
        print(f"  Added {len(weights)} chunks = {total} kg")

        # Idempotency
        r = c.post("/sessions/chunks", json={
            "chunk_uuid": last_uuid, "session_id": session_id, "sequence_no": 5,
            "weight_kg": 11.4, "scale_source": "manual"
        }, headers=clerk_h)
        assert r.status_code == 200, f"Idempotency: {r.text}"
        print("  Chunk idempotency passed")

        r = c.post("/sessions/close", json={
            "session_id": session_id, "gps_latitude": -0.37, "gps_longitude": 35.28
        }, headers=clerk_h)
        assert r.status_code == 200, f"Close session: {r.text}"
        assert float(r.json()["data"]["total_kg"]) == total
        print(f"  Session closed, total={r.json()['data']['total_kg']} kg")

        print("\n=== 6. TRIP CLOSE ===")
        r = c.post(f"/trips/{trip_id}/close", json={}, headers=clerk_h)
        assert r.status_code == 200, f"Close trip: {r.text}"
        print("  Trip closed")

        print("\n=== 7. RECONCILIATION ===")
        r = c.post("/auth/login", json={"phone": "0744444444", "password": "super123"})
        assert r.status_code == 200
        sup_h = {"Authorization": f"Bearer {r.json()['access_token']}"}

        r = c.post(f"/reconciliation/{trip_id}/weighbridge", json={"weighbridge_kg": 70.5}, headers=sup_h)
        assert r.status_code == 200, f"Weighbridge: {r.text}"
        print("  Weighbridge: 70.5 kg")

        r = c.post(f"/reconciliation/{trip_id}/reconcile", json={"notes": "Moisture loss"}, headers=sup_h)
        assert r.status_code == 200, f"Reconcile: {r.text}"
        print(f"  Reconciled, variance={r.json()['data']['reconciliation_variance_kg']} kg")

        print("\n=== 8. EXPORT ===")
        r = c.get(f"/exports/trip/{trip_id}/manifest", headers=sup_h)
        assert r.status_code == 200, f"Manifest: {r.status_code}"
        print(f"  Manifest: {len(r.content)} bytes, hash={r.headers['x-file-hash'][:16]}...")

        r = c.get(f"/exports/trip/{trip_id}/farmer-reconciliation", headers=sup_h)
        assert r.status_code == 200
        print(f"  Farmer recon: {len(r.content)} bytes")

        print("\n=== 9. SYNC ===")
        ev1, ev2 = str(uuid.uuid4()), str(uuid.uuid4())
        r = c.post("/sync/batch", json={
            "device_id": "TAB-001", "events": [
                {"event_uuid": ev1, "event_type": "session_open", "device_seq_no": 1, "payload": {}},
                {"event_uuid": ev2, "event_type": "chunk_add", "device_seq_no": 2, "payload": {}},
            ]
        }, headers=clerk_h)
        assert r.status_code == 200 and all(e["status"] == "applied" for e in r.json()["data"])
        print("  2 events applied")

        r = c.post("/sync/batch", json={
            "device_id": "TAB-001", "events": [
                {"event_uuid": ev1, "event_type": "session_open", "device_seq_no": 1, "payload": {}}
            ]
        }, headers=clerk_h)
        assert r.json()["data"][0]["status"] == "duplicate"
        print("  Sync idempotency passed")

        print("\n=== 10. FLAGS ===")
        r = c.get("/flags", headers=sup_h)
        assert r.status_code == 200
        flags = r.json()["data"]
        print(f"  {len(flags)} flags")
        if flags:
            r = c.patch(f"/flags/{flags[0]['id']}", json={"state": "cleared", "notes": "OK"}, headers=sup_h)
            assert r.status_code == 200
            print(f"  Flag {flags[0]['id']} cleared")

        print("\n=== 11. ACCESS CONTROL ===")
        r = c.post("/registry/factories", json={"name": "X", "code": "X"}, headers=clerk_h)
        assert r.status_code == 403
        print("  Clerk denied admin (403)")

        r = c.post(f"/trips/{trip_id}/open", json={}, headers=clerk_h)
        assert r.status_code == 400
        print("  Invalid state rejected (400)")

        print("\n" + "=" * 55)
        print(" ALL TESTS PASSED - CLOSED CIRCLE COMPLETE")
        print("=" * 55)


if __name__ == "__main__":
    main()
