# Synthetic campus transport dataset

All generated identities are fictional. Emails use example.test, telephone
numbers use a deliberately invalid +000 prefix, and license/RFID identifiers are
clearly synthetic. No real student data was imported.

## Scope

- September 2026: 30 calendar dates, 22 operating weekdays.
- 3,000 students, 60 buses with 50 seats, 60 drivers, 12 routes, 49 stops.
- 120 scheduled trips: morning and evening for each bus.
- 132,000 attendance rows = 3,000 × 22 × 2.
- 82,987 present, 15,817 late and 33,196 absent outcomes.
- 2,640 driver shift records, 31,680 GPS observations and 900 feedback records.

The local database also contains earlier sample records. Dataset exports select
only the generated cohort and its associated infrastructure.

## Files and relationships

| File | Key / purpose |
|---|---|
| students.csv | user_id; roll number, name, email, phone, synthetic RFID, department, semester, route/bus/stop, address and emergency contact |
| attendance.csv | student_id + schedule_id + date; status, actual synthetic boarding timestamp, weather, exams and delay |
| service_calendar.csv | date; operating-day, weather and exam flags |
| routes.csv | id; route names, endpoints, schematic length and duration |
| stops.csv | id; synthetic coordinates and stop names |
| route_stops.csv | route_id + sequence_order; ordered route links |
| buses.csv | id; bus number, synthetic registration, capacity and status |
| drivers.csv | user_id; name, synthetic license, experience, assigned bus |
| schedules.csv | id; route_id, bus_id, driver_id, shift, times and weekdays |
| driver_attendance.csv | driver_id + schedule_id + date; historical shift times |
| gps_telemetry.csv | timestamped bus/route positions and speed; source SYNTHETIC |
| feedback.csv | student/bus/route; stars, text, VADER-derived sentiment and timestamp |
| manifest.json | row counts, column names, seed, month and SHA-256 hashes |
| validation.json | integrity-check results |

A missing weekend attendance row means no scheduled service, not student absence.
An ABSENT operating-day row has no boarded_at timestamp. Driver check-in timestamps
are historical and independent of the CSV generation date.

## Reproduce and validate

Run the seed command in the root README, then `scripts/validate_dataset.py`.
Generation uses random seed 42; SQL identifiers can differ in an already populated
database. Hashes describe the particular exported files. Repeated generation with
the same existing cohort exports without duplication. Feedback scores reflect the
current NLP pipeline; rerun `manage.py rescore_feedback` after a model change.

The validation checks hashes, counts, unique roll numbers, attendance uniqueness,
foreign keys, service dates, absent/present timestamps and synthetic markers.

## Analytical use

Attendance includes varied baseline usage, weekday/weather/exam effects, late
arrival, explicit absence and a subset with declining transport usage. Use
chronological splits and lag features; do not randomly split the same student's
future and past trips. Report the baseline alongside model metrics.

These patterns were generated, not measured. One month cannot establish yearly
seasonality or identify real causal effects. Repeated sample feedback limits NLP
topic diversity. Do not use this dataset to make decisions about real students.

