# UniRide — campus transport, connected

A working semester-three continuation of the semester-two ASP.NET project.
Next.js provides the website, Django owns accounts and transport records, and a
private .NET 10 service runs the C# algorithms.

## Start locally on Windows

Prerequisites: Python 3.12, Node.js 22 or later, and .NET 10 SDK.
From this directory:

```powershell
.\scripts\setup.ps1
.\scripts\run-local.ps1
```

Open **http://127.0.0.1:3000**. The three generated demo account names and their
random password are in **.local/demo-credentials.json**. This file is ignored by
Git. Never publish it. Only these three accounts have usable demo passwords;
the other generated identities cannot sign in until an administrator sets one.

Use `scripts/stop-local.ps1` to stop processes started by the launcher. If you
already have development servers running, stop those before launching again.
Local SQLite is for one-process demonstrations. Deployment uses PostgreSQL.

## What works

- Separate student, driver and transport-office dashboards with real JWT login.
- Student and driver directories, profiles, fleet, routes, ordered stops and
  schedules, including validation and archival.
- Seat selection per trip and date, cancellation, waitlisting and promotion.
- Signed 30-second boarding passes; driver camera/token verification; replay,
  ownership, capacity and assignment checks.
- Individual and bulk student attendance; driver check-in/check-out, absence
  and leave marking; date-filtered history.
- Driver location sharing, authenticated WebSocket updates, polling fallback
  and explicitly labeled GPS simulation.
- Role-scoped announcements, mark-read actions, incident reporting/resolution
  and student feedback.
- CSV, XLSX and PDF summary exports for attendance, driver shifts and directories.
- C# graph routing (Dijkstra vs A* across normal, busy, and closed-road cases),
  K-D tree nearest stops (with linear-scan comparison), Trie prefix autocomplete
  with BK-tree fuzzy spelling correction, and Bloom-filter pass pre-screening.
- Random Forest demand forecasts with baseline comparison, logistic usage/no-show
  risk, GPS cleaning + DBSCAN bottlenecks and trajectory anomalies, VADER sentiment
  and keyword topic tagging.

## Dataset

`data/synthetic/` contains **3,000 synthetic students**, **132,000 attendance
records**, 30 calendar dates for **September 2026**, 22 operating weekdays,
60 synthetic buses (`SYN-LHR-0001..0060`), 60 drivers, **22 verified UET Lahore routes**
(`Route-1..Route-22`, excluding `Route-2A`), **229 stop rows**, **474 morning/afternoon
route-stop rows**, 120 schedules, and 900 synthetic feedback rows (`0` GPS telemetry
rows while UET stop coordinates remain `NULL` awaiting approval).
Attendance has present, late and explicit absent outcomes for morning and afternoon trips.

The generator is reproducible and refuses to overwrite a different existing
synthetic cohort. Repeating the same command exports without creating duplicates:

```powershell
.\.venv\Scripts\python.exe backend_django/manage.py seed_demo --students 3000 --month 2026-09
.\.venv\Scripts\python.exe scripts/validate_dataset.py
```

Large CSVs are generated locally and excluded from Git. The manifest and
validation report are included. See [dataset guide](data/README.md).

## Verification

```powershell
.\.venv\Scripts\python.exe backend_django/manage.py test core transit ids_analytics telemetry --noinput
dotnet test dsa_service_csharp/UniRide.DSA.Tests/UniRide.DSA.Tests.csproj
cd frontend
npm run typecheck
npm run build
```

With the servers running, `python scripts/smoke_api.py` tests the real API through
the frontend proxy. Use the virtual environment's Python executable. The mTLS
boundary can be checked with `scripts/verify_mtls.py` when using the local launcher.

## Documentation

- [Subject Documentation Index](docs/SUBJECT_DOCUMENTATION_INDEX.md)
- [Software Engineering Guide](docs/SE_Implementation_Guide.md)
- [Introduction to Data Science Guide](docs/IDS_Implementation_Guide.md)
- [Data Structures & Algorithms Guide](docs/DSA_Implementation_Guide.md)
- [Computer Networks Guide](docs/CN_Implementation_Guide.md)
- [Current Architecture](docs/ARCHITECTURE.md)
- [Requirement Traceability Matrix](docs/RTM_REPORT.md)
- [Codebase Refactoring Changelog](docs/CODEBASE_REFACTORING_CHANGELOG.md)
- [UET Lahore Route Schedule Source](docs/UET_Lahore_Route_Schedule_Source.md)
- [Source Inventory](docs/SOURCE_INVENTORY.md)
- [Deployment Instructions](docs/DEPLOYMENT.md)
- [User Walkthrough](docs/USER_GUIDE.md)
- [Original Semester-Three Proposal](docs/3rd_Sem_Project_Improvements.md)

Deployment files are prepared; **nothing has been published**. Read the deployment
guide before using real data. The synthetic models, schematic routes, inferred
travel times and scenario assumptions are demonstrations, not validated campus
operations or turn-by-turn navigation.

