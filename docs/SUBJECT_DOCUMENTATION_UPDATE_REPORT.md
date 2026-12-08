# UniRide — Subject Documentation Update & Cleanup Report

**Date:** 2026-12-08  
**Documentation Index:** [SUBJECT_DOCUMENTATION_INDEX.md](file:///D:/UniRide_Project/docs/SUBJECT_DOCUMENTATION_INDEX.md)

---

## Subject Completion Summary

| Subject | Documentation Updated | Source Code Verified | Status |
|---|---|---|---|
| **DSA** | Yes ([DSA_Implementation_Guide.md](file:///D:/UniRide_Project/docs/DSA_Implementation_Guide.md)) | Yes | **Complete** |
| **IDS** | Yes ([IDS_Implementation_Guide.md](file:///D:/UniRide_Project/docs/IDS_Implementation_Guide.md)) | Yes | **Complete** |
| **CN** | Yes ([CN_Implementation_Guide.md](file:///D:/UniRide_Project/docs/CN_Implementation_Guide.md)) | Yes | **Complete** |
| **SE** | Yes ([SE_Implementation_Guide.md](file:///D:/UniRide_Project/docs/SE_Implementation_Guide.md)) | Yes | **Complete** |

---

## 1. Documentation Files Inspected

Every documentation file across `README.md`, `data/README.md`, and `docs/` present at initial inventory (`26` Markdown files active in the repository alongside pre-existing `git status` deletions `CODEBASE_AUDIT_REPORT.md` and `UET_Final_Independent_Audit_Report.md`, plus `CODEBASE_REFACTORING_REPORT.md`, `UET_Route_Data_Replacement_Report.md`, and `SOURCE_INVENTORY.md` modified/deleted in the working tree) was inspected directly:
- **Subject Guides:** `docs/DSA_Implementation_Guide.md`, `docs/IDS_Implementation_Guide.md`, `docs/CN_Implementation_Guide.md`, `docs/SE_Implementation_Guide.md`.
- **Architecture & Operations Docs:** `README.md`, `data/README.md`, `docs/ARCHITECTURE.md`, `docs/DESIGN.md`, `docs/DEPLOYMENT.md`, `docs/USER_GUIDE.md`.
- **Authoritative Data & Audit Evidence:** `docs/UET_Lahore_Route_Schedule_Source.md`, `docs/UET_Lahore_Stop_Coordinates_Review.md`, `docs/RTM_REPORT.md`, `docs/CODEBASE_REFACTORING_CHANGELOG.md`.
- **Proposal & Baseline Specifications:** `docs/3rd_Sem_Project_Improvements.md`, `docs/PRD.md`, `docs/SRS.md`, `docs/SDD.md`.
- **Obsolete / Superseded Files Audited for Removal:** `docs/MEMORY.md`, `docs/TASKS.md`, `docs/IMPLEMENTATION_AUDIT.md`, `docs/RULES.md`, `docs/redesign_plan.md`.

---

## 2. Subject-Wise Files Updated

1. **[DSA_Implementation_Guide.md](file:///D:/UniRide_Project/docs/DSA_Implementation_Guide.md)**
   - Updated frontend integration paths from inline `Workspace.tsx` (`RoutePlanner`) to [`RoutePlannerPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/RoutePlannerPanel.tsx).
   - Synchronized exact line numbers and methods across `RouteGraph.cs` (`245` lines, nullable `TravelMinutes`, `UsesTimeIntervals`, `AllNodesHaveCoordinates`), `KDTree.cs` (`248` lines), `Trie.cs` (`205` lines), `BKTree.cs` (`109` lines), `BloomFilter.cs` (`151` lines), and `Program.cs` (`282` lines).
   - Explicitly documented current runtime algorithm status on UET Lahore data (`RouteGraph` running morning/afternoon timetable Dijkstra, A\* conditionally disabled with `astarAvailable=False` until coordinates are approved, `KDTree` cleanly returning `UNAVAILABLE_NO_COORDINATES` while `2,000`-stop xUnit tests pass, `Trie` + `BKTree` bilingual preservation, and `BloomFilter` pre-screening vs transactional DB authority).
   - Updated verified test totals from older `8 xUnit / 77 Django` numbers to current **`10` xUnit (`AlgorithmTests`: 7, `RegressionTests`: 3) and `83` Django tests**, plus removed broken `.docx` proposal link.

2. **[IDS_Implementation_Guide.md](file:///D:/UniRide_Project/docs/IDS_Implementation_Guide.md)**
   - Reflected current [`sentiment_engine.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/sentiment_engine.py) precompiled regex patterns (`_TOPIC_PATTERNS`), `_detect_topics`, and stored `sentiment_score` reuse during fleet summaries.
   - Clarified exact scope constraints: Random Forest demand forecasting trains strictly on **`MORNING`** trips (`MAE 1.449` vs rolling `baseline_mae 1.82`, `R² 0.854`, `Route-1: 118` / `3` buses, `Route-2: 114`); Logistic Regression estimates **morning boarding absence** (`ROC AUC 0.628`, `Brier 0.197`) rather than seat-reservation no-shows (`0` bookings seeded) or dropout; DBSCAN/trajectory cleaning (`TrajectoryAnalyzer`) passes unit tests while returning `PAUSED_AWAITING_COORDINATES` live (`0` GPS rows); and VADER summarizes `902` persisted reviews (`350` flagged).

3. **[CN_Implementation_Guide.md](file:///D:/UniRide_Project/docs/CN_Implementation_Guide.md)**
   - Updated URL layout (`/api/v1/analytics/` canonical; redundant `/api/v1/ids/` removed), ASGI runtime (pure `uvicorn`; unused `daphne` removed), WebSocket subprotocol token handling (`frontend/src/lib/api.ts`), and `deploy/nginx.conf` (`161` lines).
   - Clearly separated checks that are **Implemented & Verified Live** (`CN-A` JWT/RBAC/429 throttling, `CN-B` `Cache-Control` origin tests + `:5050` mTLS `verify_mtls.py`, `CN-POLL` live fleet polling) from **Configured / Runtime Unverified Locally** (Nginx/Docker Compose — neither installed locally) and **Not Yet Executed** (Wireshark `.pcapng` loopback capture).

4. **[SE_Implementation_Guide.md](file:///D:/UniRide_Project/docs/SE_Implementation_Guide.md)**
   - Reflected recent structural improvements: [`RoutePlannerPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/RoutePlannerPanel.tsx), shared `formatScheduleTime` ([`api.ts`](file:///D:/UniRide_Project/frontend/src/lib/api.ts)), shared `filter_date_range` ([`transit/views.py`](file:///D:/UniRide_Project/backend_django/transit/views.py) & [`reports.py`](file:///D:/UniRide_Project/backend_django/transit/reports.py)), batched `mark_all_notifications_read` ([`core/views.py`](file:///D:/UniRide_Project/backend_django/core/views.py)), pruned dependencies (`daphne`, `clsx`, `tailwind-merge`), and cleaned CSS (`globals.css`, `experience.css`).
   - Updated test metrics to verified **`83` Django tests, `10` C# xUnit tests, `16/16` RTM links, Next.js `tsc --noEmit` & `13/13` routes built**.

5. **Supporting Reference Docs Synchronized**
   - Updated [ARCHITECTURE.md](file:///D:/UniRide_Project/docs/ARCHITECTURE.md) (replaced outdated Oct 26 mentions of Caddy gateway, SimPy digital twin, LDA, and frame laboratory with actual Nginx reverse proxy, UET `Route-1..22` timetable routing, `RoutePlannerPanel.tsx`, `UNAVAILABLE_NO_COORDINATES` / `PAUSED_AWAITING_COORDINATES`, and VADER precompiled topic matching).
   - Updated [README.md](file:///D:/UniRide_Project/README.md) (`22` UET Lahore routes replacing stale `"12 routes"`, updated documentation index links), [DESIGN.md](file:///D:/UniRide_Project/docs/DESIGN.md), [DEPLOYMENT.md](file:///D:/UniRide_Project/docs/DEPLOYMENT.md), [USER_GUIDE.md](file:///D:/UniRide_Project/docs/USER_GUIDE.md), [CODEBASE_REFACTORING_CHANGELOG.md](file:///D:/UniRide_Project/docs/CODEBASE_REFACTORING_CHANGELOG.md), and top cross-reference notes on [PRD.md](file:///D:/UniRide_Project/docs/PRD.md), [SRS.md](file:///D:/UniRide_Project/docs/SRS.md), [SDD.md](file:///D:/UniRide_Project/docs/SDD.md), and [3rd_Sem_Project_Improvements.md](file:///D:/UniRide_Project/docs/3rd_Sem_Project_Improvements.md) to eliminate broken links.

---

## 3. New Documentation Files Created

1. **[SUBJECT_DOCUMENTATION_INDEX.md](file:///D:/UniRide_Project/docs/SUBJECT_DOCUMENTATION_INDEX.md):** Unified index mapping all four academic subjects (`DSA`, `IDS`, `CN`, `SE`), canonical guides, supporting records, and exact source directories.
2. **[SUBJECT_DOCUMENTATION_UPDATE_REPORT.md](file:///D:/UniRide_Project/docs/SUBJECT_DOCUMENTATION_UPDATE_REPORT.md):** This audit and verification report.

*(Note: [`docs/SOURCE_INVENTORY.md`](file:///D:/UniRide_Project/docs/SOURCE_INVENTORY.md) was also regenerated via [`scripts/audit_sources.py`](file:///D:/UniRide_Project/scripts/audit_sources.py) after external removal from the working tree so this protected audit index remains present and current.)*

---

## 4. Files Consolidated

- Preserved the existing canonical filenames [`docs/DSA_Implementation_Guide.md`](file:///D:/UniRide_Project/docs/DSA_Implementation_Guide.md), [`docs/IDS_Implementation_Guide.md`](file:///D:/UniRide_Project/docs/IDS_Implementation_Guide.md), [`docs/CN_Implementation_Guide.md`](file:///D:/UniRide_Project/docs/CN_Implementation_Guide.md), and [`docs/SE_Implementation_Guide.md`](file:///D:/UniRide_Project/docs/SE_Implementation_Guide.md) rather than relocating them into a new subfolder, because those exact paths were already referenced by `README.md` and `SOURCE_INVENTORY.md`. Consolidated navigation into [SUBJECT_DOCUMENTATION_INDEX.md](file:///D:/UniRide_Project/docs/SUBJECT_DOCUMENTATION_INDEX.md).
- Consolidated active architectural state into [`docs/ARCHITECTURE.md`](file:///D:/UniRide_Project/docs/ARCHITECTURE.md) and [`docs/SE_Implementation_Guide.md`](file:///D:/UniRide_Project/docs/SE_Implementation_Guide.md), superseding standalone Oct 2026 checklists and audit notes.

---

## 5. Files Removed & Reasons

### Removed by This Documentation Cleanup Pass
| Removed File | Classification | Reason |
|---|---|---|
| `docs/MEMORY.md` | Obsolete | Old Oct 27 AI session handoff note citing missing `VERIFICATION.md`. |
| `docs/TASKS.md` | Obsolete | Old Oct 27 AI sprint checklist citing missing `VERIFICATION.md`. |
| `docs/IMPLEMENTATION_AUDIT.md` | Obsolete / Superseded | Oct 27 audit describing removed modules (`AVL`, `Genetic`, `LDA`, `SimPy`, `Caddy`, `frame laboratory`) and incorrectly claiming BK-Tree was unimplemented. |
| `docs/RULES.md` | Obsolete | Early Oct 4 AI rulebook referencing unimplemented/removed constructs (`pybreaker`, `AVLTree`, `Span<T>`, `Pydantic`). |

*(Pre-existing working-tree deletions present when this task ran — `docs/redesign_plan.md`, `docs/CODEBASE_AUDIT_REPORT.md`, `docs/CODEBASE_REFACTORING_REPORT.md`, `docs/UET_Final_Independent_Audit_Report.md`, `docs/UET_Route_Data_Replacement_Report.md` — were left deleted rather than re-created, and all cross-links referencing them were updated cleanly.)*

---

## 6. Important Documents Preserved

- [UET_Lahore_Route_Schedule_Source.md](file:///D:/UniRide_Project/docs/UET_Lahore_Route_Schedule_Source.md) — **unchanged verbatim** (`Route-1..Route-22`, excluding `Route-2A`, `Route-2` preserved).
- [UET_Lahore_Stop_Coordinates_Review.md](file:///D:/UniRide_Project/docs/UET_Lahore_Stop_Coordinates_Review.md) — preserved (`NULL` DB coordinate safeguard).
- [RTM_REPORT.md](file:///D:/UniRide_Project/docs/RTM_REPORT.md) & [SOURCE_INVENTORY.md](file:///D:/UniRide_Project/docs/SOURCE_INVENTORY.md) — preserved & synchronized.
- [data/README.md](file:///D:/UniRide_Project/data/README.md) — preserved intact.
- [CODEBASE_REFACTORING_CHANGELOG.md](file:///D:/UniRide_Project/docs/CODEBASE_REFACTORING_CHANGELOG.md) — preserved & link-checked.
- [3rd_Sem_Project_Improvements.md](file:///D:/UniRide_Project/docs/3rd_Sem_Project_Improvements.md), [PRD.md](file:///D:/UniRide_Project/docs/PRD.md), [SRS.md](file:///D:/UniRide_Project/docs/SRS.md), and [SDD.md](file:///D:/UniRide_Project/docs/SDD.md) — original specs preserved (header link note updated).

---

## 7. Actual Implementation Changes Reflected in Documentation

- Extracted [`RoutePlannerPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/RoutePlannerPanel.tsx) (`formatStopOptionLabel`) and shared `formatScheduleTime` ([`api.ts`](file:///D:/UniRide_Project/frontend/src/lib/api.ts)), slimming [`Workspace.tsx`](file:///D:/UniRide_Project/frontend/src/components/Workspace.tsx) to `1,373` lines.
- Removed dead CSS classes (`globals.css`, `experience.css`) and unused packages (`clsx`, `tailwind-merge`, `daphne`, transitive-only pins in `requirements.txt`).
- Removed duplicate `/api/v1/ids/` route mount and unused imports across Python/scripts.
- Batched notification read-all writes in [`core/views.py`](file:///D:/UniRide_Project/backend_django/core/views.py) (`test_mark_all_notifications_read` added in [`core/tests.py`](file:///D:/UniRide_Project/backend_django/core/tests.py)), deduplicated date filtering via `filter_date_range`, and optimized [`sentiment_engine.py`](file:///D:/UniRide_Project/backend_django/ids_analytics/sentiment_engine.py) with `_TOPIC_PATTERNS` and cached score reuse.
- UET Lahore transport data boundaries (`22` active routes, `Route-2A` absent, `229` stops, `474` `RouteStop` rows, `120` schedules, `0` GPS rows, morning/afternoon directed graph intervals, `astarAvailable=False`, `UNAVAILABLE_NO_COORDINATES`).

---

## 8. Unresolved Documentation & Code Gaps Identified (No Code Modified)

Per Phase 7 rules, application source code was **not** modified during this documentation task; the following observed items are documented honestly:

1. **Stale Comments / Docstrings in [`backend_django/transit/models.py#L172-L243`](file:///D:/UniRide_Project/backend_django/transit/models.py#L172-L243):**
   - `Attendance` still mentions `"Counting Bloom Filter"` (actual implementation in `BloomFilter.cs` is a standard bit-array Bloom Filter).
   - `Booking` and `Waitlist` docstrings still mention `"managed via C# AVL Tree seat allocator"` and `"Managed via C# Max-Heap priority queue"` even though `AVLTree.cs` and `MaxHeap.cs` were removed and seat allocation/waitlist promotion now operate strictly through PostgreSQL/SQLite transactions (`Schedule.objects.select_for_update()` + `Waitlist.objects...order_by("-priority_score", "created_at", "id")`) in [`reservations.py`](file:///D:/UniRide_Project/backend_django/transit/services/reservations.py).
2. **Missing Historical Proposal `.docx` Target:** Previous subject guides referenced `docs/UniRide_Combined_Project_Proposal_Updated.docx`, which is absent from the repository; subject guides now reference current repo docs cleanly.
3. **Preserved Historical `SRS.md` & `SDD.md` Bodies:** While header banners clearly redirect readers to the current implementation guides, full IEEE diagram bodies in `SRS.md`/`SDD.md` retain original proposal-era entities (`AVL`, `SimPy`, `Caddy` alternatives) as historical project artifacts.
4. **Locally Unexecuted Infra / Protocol Checks:** Docker Compose + Nginx runtime (`deploy/nginx.conf`) and Wireshark `.pcapng` packet capture could not be executed locally on this Windows host.

---

## 9. Verification Performed

Executed directly after finishing documentation edits and cleanup:
1. **Regenerated Source Inventory (`scripts/audit_sources.py`):** Verified `171` project files indexed cleanly and `83` Python source files parsed via AST with `0` syntax errors (`docs/SOURCE_INVENTORY.md` restored).
2. **Markdown Link & Code-Path Integrity Audit:** Checked `21` remaining `.md` files covering `297` local relative and `file:///` links — **`0` broken links** — and verified cited source paths/classes exist.
3. **Protected Data & Code Isolation Audit (`git diff` & `validate_dataset.py`):** Confirmed `0` modifications to `docs/UET_Lahore_Route_Schedule_Source.md`, `db.sqlite3`, synthetic CSV files, or application code (`.py`, `.cs`, `.ts`, `.tsx`, `.css`, `.json`).
4. **Repository Health Checks:** Re-verified `manage.py check` (`0` issues), `scripts/validate_dataset.py` (`PASS`), `dotnet test dsa_service_csharp/UniRide.DSA.Tests/UniRide.DSA.Tests.csproj --configuration Release --no-restore` (`10/10` passed in `210 ms`), and `npm run typecheck` (`tsc --noEmit` — `0` errors).

---

## 10. Final Git Change Summary

- **Updated Documentation Files:** `README.md`, `docs/DSA_Implementation_Guide.md`, `docs/IDS_Implementation_Guide.md`, `docs/CN_Implementation_Guide.md`, `docs/SE_Implementation_Guide.md`, `docs/ARCHITECTURE.md`, `docs/DESIGN.md`, `docs/DEPLOYMENT.md`, `docs/USER_GUIDE.md`, `docs/CODEBASE_REFACTORING_CHANGELOG.md`, and header cross-link notes in `docs/PRD.md`, `docs/SRS.md`, `docs/SDD.md`, `docs/3rd_Sem_Project_Improvements.md`.
- **New / Restored Files:** `docs/SUBJECT_DOCUMENTATION_INDEX.md`, `docs/SUBJECT_DOCUMENTATION_UPDATE_REPORT.md`, and restored `docs/SOURCE_INVENTORY.md`.
- **Removed by This Pass:** `docs/MEMORY.md`, `docs/TASKS.md`, `docs/IMPLEMENTATION_AUDIT.md`, `docs/RULES.md`.
- **Zero Application Code / DB / Official UET Route Source Mutations.**
