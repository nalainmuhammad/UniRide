# Synthetic UET Lahore campus transport dataset

All generated identities are fictional. Emails use `example.test`, telephone
numbers use a deliberately invalid `+000` prefix, and license/RFID/plate identifiers
(`SYN-LHR-*`) are clearly synthetic. No real student data was imported.

All **routes, stop names, sequences, timings, intervals, and totals** come verbatim from
[`docs/UET_Lahore_Route_Schedule_Source.md`](../docs/UET_Lahore_Route_Schedule_Source.md)
covering **Route-1 through Route-22 (excluding Route-2A)**.

## Scope

- September 2026: 30 calendar dates, 22 operating weekdays.
- **22 verified UET Lahore routes (`Route-1..Route-22`, excluding `Route-2A`)**, **229 stop rows**, **474 morning + afternoon route-stop rows** (including intentional repeated stops and blank/unusual source entries preserved literally).
- 3,000 students, 60 synthetic 50-seat demonstration buses (`SYN-LHR-0001..0060`), 60 drivers.
- 120 scheduled trips: **Morning (`MORNING`)** and **Afternoon (`AFTERNOON`)** shifts for each bus anchored to source route boundary times.
- 132,000 attendance rows = `3,000 × 22 × 2`.
- 79,714 present, 17,916 late, and 34,370 absent outcomes.
- 2,640 driver shift records and 900 synthetic feedback records.
- **0 synthetic GPS telemetry rows**: stop coordinates remain `NULL` and synthetic GPS pings are paused until [`docs/UET_Lahore_Stop_Coordinates_Review.md`](../docs/UET_Lahore_Stop_Coordinates_Review.md) is approved.

## Files and relationships

| File | Key / purpose |
|---|---|
| `students.csv` | `user_id`, roll number, synthetic identity/contact, assigned UET route, bus, pickup stop |
| `attendance.csv` | `student_id + schedule_id + date`; status, boarded timestamp, weather, exams, delay |
| `service_calendar.csv` | `date`; operating-day, weather and exam flags |
| `routes.csv` | `id`, `Route-1..Route-22` codes, origins/destinations, verbatim morning/afternoon total durations |
| `stops.csv` | `id`, `code`, exact verbatim stop names (coordinates nullable/blank until approved) |
| `route_stops.csv` | `route_id + shift_direction + sequence_order`; repeated stops, verbatim times & intervals |
| `buses.csv` | `id`, bus number, `SYN-LHR-*` plate, capacity, status |
| `drivers.csv` | `user_id`, synthetic driver license, assigned bus |
| `schedules.csv` | `id`, route/bus/driver, `MORNING`/`AFTERNOON` shift, source clock boundaries |
| `driver_attendance.csv` | `driver_id + schedule_id + date`; shift check-in/out |
| `gps_telemetry.csv` | Header-only (`0` rows until stop coordinates are approved) |
| `feedback.csv` | student/bus/route, stars, comment, VADER sentiment score & label |
| `manifest.json` | row counts, column names, seed, month, SHA-256 hashes |
| `validation.json` | integrity-check results (`status: PASS`) |

## Reproduce and validate

```powershell
python backend_django/manage.py migrate --noinput
python backend_django/manage.py seed_demo --students 3000 --month 2026-09
python scripts/validate_dataset.py
```

These patterns remain synthetic demonstration attendance records rather than real operational UET logs.
