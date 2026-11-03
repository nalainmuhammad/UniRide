"""Validate exported dataset hashes, relationships, dates and attendance invariants."""
from pathlib import Path
from datetime import date
import csv, hashlib, json, calendar as month_calendar
root=Path(__file__).resolve().parent.parent/"data/synthetic"
manifest=json.loads((root/"manifest.json").read_text())
tables={}
for name, expected in manifest["files"].items():
    path=root/name
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected["sha256"],f"Hash mismatch: {name}"
    with path.open(encoding="utf-8-sig",newline="") as stream:
        reader=csv.DictReader(stream)
        assert reader.fieldnames==expected["columns"]
        rows=list(reader)
    assert len(rows)==expected["rows"]
    tables[name]=rows
students={r["user_id"]:r for r in tables["students.csv"]}
schedules={r["id"]:r for r in tables["schedules.csv"]}
buses={r["id"]:r for r in tables["buses.csv"]}
routes={r["id"]:r for r in tables["routes.csv"]}
stops={r["id"]:r for r in tables["stops.csv"]}
drivers={r["user_id"] for r in tables["drivers.csv"]}
calendar={r["date"]:r for r in tables["service_calendar.csv"]}
assert len(students)>=3000
year, month = map(int, manifest["month"].split("-"))
assert len(calendar)==month_calendar.monthrange(year, month)[1]
assert len({s["roll_number"] for s in students.values()})==len(students)
assert all(s["user__email"].endswith("@example.test") and s["is_synthetic"]=="True" for s in students.values())
for s in students.values():
    assert s["assigned_route_id"] in routes and s["assigned_bus_id"] in buses and s["default_stop_id"] in stops
for t in schedules.values():
    assert t["bus_id"] in buses and t["route_id"] in routes and t["driver_id"] in drivers
seen=set()
status_counts={}
for r in tables["attendance.csv"]:
    key=(r["student_id"],r["schedule_id"],r["date"])
    assert key not in seen
    seen.add(key)
    assert r["student_id"] in students and r["schedule_id"] in schedules and r["stop_id"] in stops
    assert r["bus_id"]==schedules[r["schedule_id"]]["bus_id"]
    assert r["date"].startswith(manifest["month"]) and calendar[r["date"]]["is_operating_day"]=="True"
    assert r["is_synthetic"]=="True"
    assert bool(r["boarded_at"])==(r["status"] in ("PRESENT","LATE"))
    status_counts[r["status"]]=status_counts.get(r["status"],0)+1
assert len(seen)==manifest["expected_attendance_rows"]
result={"status":"PASS","students":len(students),"attendance":len(seen),"calendar_days":len(calendar),
    "operating_days":sum(v["is_operating_day"]=="True" for v in calendar.values()),
    "routes":len(routes),"buses":len(buses),"drivers":len(drivers),"statuses":status_counts,"files_verified":len(tables)}
print(json.dumps(result,indent=2))
(root/"validation.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")

