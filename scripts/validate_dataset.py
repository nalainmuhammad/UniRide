"""Validate exported UET Lahore dataset hashes, relationships, dates, and attendance invariants."""
from pathlib import Path
import calendar as month_calendar
import csv
import hashlib
import json

root = Path(__file__).resolve().parent.parent / "data/synthetic"
manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
tables = {}
for name, expected in manifest["files"].items():
    path = root / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected["sha256"], f"Hash mismatch: {name}"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == expected["columns"]
        rows = list(reader)
    assert len(rows) == expected["rows"]
    tables[name] = rows

students = {r["user_id"]: r for r in tables["students.csv"]}
schedules = {r["id"]: r for r in tables["schedules.csv"]}
buses = {r["id"]: r for r in tables["buses.csv"]}
routes = {r["id"]: r for r in tables["routes.csv"]}
stops = {r["id"]: r for r in tables["stops.csv"]}
drivers = {r["user_id"] for r in tables["drivers.csv"]}
calendar_rows = {r["date"]: r for r in tables["service_calendar.csv"]}

route_codes = {r["code"] for r in routes.values()}
assert len(routes) == 22, f"Expected 22 UET routes, found {len(routes)}"
assert "Route-2A" not in route_codes, "Route-2A must be excluded!"
assert "Route-2" in route_codes, "Route-2 must be preserved!"
assert all(s["latitude"] == "" and s["longitude"] == "" for s in stops.values()) or manifest.get("gps_coordinates_approved")
assert len(tables["gps_telemetry.csv"]) == 0 or manifest.get("gps_coordinates_approved")

assert len(students) >= 3000
year, month = map(int, manifest["month"].split("-"))
assert len(calendar_rows) == month_calendar.monthrange(year, month)[1]
assert len({s["roll_number"] for s in students.values()}) == len(students)
assert all(s["user__email"].endswith("@example.test") and s["is_synthetic"] == "True" for s in students.values())

for s in students.values():
    assert s["assigned_route_id"] in routes and s["assigned_bus_id"] in buses and s["default_stop_id"] in stops
for t in schedules.values():
    assert t["bus_id"] in buses and t["route_id"] in routes and t["driver_id"] in drivers
    assert t["shift_type"] in ("MORNING", "AFTERNOON")

seen = set()
status_counts = {}
for r in tables["attendance.csv"]:
    key = (r["student_id"], r["schedule_id"], r["date"])
    assert key not in seen
    seen.add(key)
    assert r["student_id"] in students and r["schedule_id"] in schedules and r["stop_id"] in stops
    assert r["bus_id"] == schedules[r["schedule_id"]]["bus_id"]
    assert r["date"].startswith(manifest["month"]) and calendar_rows[r["date"]]["is_operating_day"] == "True"
    assert r["is_synthetic"] == "True"
    assert bool(r["boarded_at"]) == (r["status"] in ("PRESENT", "LATE"))
    status_counts[r["status"]] = status_counts.get(r["status"], 0) + 1

assert len(seen) == manifest["expected_attendance_rows"]
result = {
    "status": "PASS",
    "students": len(students),
    "attendance": len(seen),
    "calendar_days": len(calendar_rows),
    "operating_days": sum(v["is_operating_day"] == "True" for v in calendar_rows.values()),
    "routes": len(routes),
    "stops": len(stops),
    "route_stops": len(tables["route_stops.csv"]),
    "buses": len(buses),
    "drivers": len(drivers),
    "gps_telemetry_rows": len(tables["gps_telemetry.csv"]),
    "statuses": status_counts,
    "files_verified": len(tables),
}
print(json.dumps(result, indent=2))
(root / "validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
