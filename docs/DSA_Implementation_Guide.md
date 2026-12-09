# UniRide — Data Structures and Algorithms (DSA) Implementation & Evaluation Guide

This document explains the **actual Data Structures and Algorithms (DSA) implementation** in UniRide today, verified directly against the C# (.NET 10) service in [`dsa_service_csharp/`](file:///D:/UniRide_Project/dsa_service_csharp), the Django client bridge in [`dsa_client/client.py`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py), the transit graph/pass services in [`backend_django/transit/services/`](file:///D:/UniRide_Project/backend_django/transit/services), [`AlgorithmTests.cs`](file:///D:/UniRide_Project/dsa_service_csharp/UniRide.DSA.Tests/AlgorithmTests.cs), and [`RegressionTests.cs`](file:///D:/UniRide_Project/dsa_service_csharp/UniRide.DSA.Tests/RegressionTests.cs).

> **Scope Alignment:** UniRide implements four core C# DSA modules:
>
> - **DSA-A**: Weighted directed road/timetable graph with **Dijkstra** and **A\*** (`RouteGraph.cs`)
> - **DSA-B**: **2D K-D Tree** nearest-stop search compared against linear scan (`KDTree.cs`)
> - **DSA-C**: **Trie** prefix autocomplete + **BK-Tree** Levenshtein fuzzy spell correction (`Trie.cs`, `BKTree.cs`)
> - **DSA-D**: **Bloom Filter** QR pass pre-screening with theoretical & empirical false-positive calculation (`BloomFilter.cs`)
>
> Earlier draft structures (`AVLTree.cs`, `MaxHeap.cs`, `GeneticScheduler.cs`) were removed; seat reservations and waitlists run directly inside Django's transactional SQL service ([`reservations.py`](file:///D:/UniRide_Project/backend_django/transit/services/reservations.py)).

---

## 1. End-to-End Architecture & Runtime Status Summary

Compute-intensive DSA structures execute statelessly per request inside the isolated **ASP.NET Core Minimal API** ([`Program.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs), 282 lines), called asynchronously by [`DSAClient`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py#L43-L236) over mutual TLS + `X-Internal-Api-Key`. If the C# service is offline or times out (`2.0s`), `CircuitBreaker` trips and Django executes deterministic Python fallbacks (`fallbackUsed: true`).

```mermaid
flowchart LR
    UI["Next.js Frontend<br/>RoutePlannerPanel.tsx, schedules/page.tsx,<br/>DriverScannerModal.tsx"] -->|HTTP REST / JSON| DJ["Django Views<br/>transit/views.py"]
    DJ -->|ORM Snapshot| SV["Transit Services<br/>graph.py, boarding.py"]
    SV -->|async_to_sync + 2.0s Timeout| CB["DSAClient + CircuitBreaker<br/>dsa_client/client.py"]
    CB -->|HTTPS mTLS :5050 + X-Internal-Api-Key| CS["ASP.NET Core Minimal API<br/>Program.cs"]
    CB -.->|"Circuit OPEN / Service Unavailable<br/>(fallbackUsed: true)"| FB["Python Local Fallbacks<br/>Dijkstra/A*, Linear Scan, difflib, set"]
    CS --> RG["RouteGraph (DSA-A)"]
    CS --> KD["KDTree (DSA-B)"]
    CS --> TB["Trie + BKTree (DSA-C)"]
    CS --> BF["BloomFilter (DSA-D)"]
```

### Algorithm Status Matrix on the Current UET Lahore Dataset (`22` Routes, `229` Stops)

| Module          | Algorithm / Structure                                           | Current Live Status                                              | Limitation / Dependency                                                                                                                                                                                                                                                                                                                                                                                                                        |
| --------------- | --------------------------------------------------------------- | ---------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **DSA-A** | `RouteGraph.FindShortestPathDijkstra`                         | **Operational** (`dijkstra-fallback` mode)               | Uses verbatim timetable `interval_minutes` across active `MORNING` / `AFTERNOON` shifts (`4` boundary segments on `Route-18` with missing source intervals are skipped cleanly).                                                                                                                                                                                                                                                     |
| **DSA-A** | `RouteGraph.FindOptimalPathAStar`                             | **Conditionally Disabled** (`astarAvailable: false`)     | Requires verified coordinates (`latitude`/`longitude`) on all nodes and `km` edge weights (`AllNodesHaveCoordinates && !UsesTimeIntervals`). Because all `229` UET stop rows currently retain `NULL` coordinates awaiting review, A\* cleanly falls back to Dijkstra at runtime while remaining active in xUnit tests on coordinate-bearing test graphs.                                                                           |
| **DSA-B** | `KDTree` (`FindKNearest`, `FindNearest`, `RangeSearch`) | **Unavailable on UET DB** (`UNAVAILABLE_NO_COORDINATES`) | Backend excludes stops where coordinates are `NULL` (`latitude__isnull=False`). Until stop coordinates in [`UET_Lahore_Stop_Coordinates_Review.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Stop_Coordinates_Review.md) are approved, `/api/v1/transit/nearest-stops/` returns `stopCount: 0` without fabricating locations. Spatial logic is verified in xUnit (`2,000`-point synthetic benchmark + poles/dateline regression). |
| **DSA-C** | `Trie` + `BKTree`                                           | **Operational**                                            | Runs live across active non-blank UET stop names, preserving bilingual Urdu/English strings and literal spacing (e.g., `"Qanchi"` → `"Qainchi قینچی"`).                                                                                                                                                                                                                                                                              |
| **DSA-D** | `BloomFilter`                                                 | **Operational**                                            | Pre-screens SHA-256 hashes of cached boarding tokens (`precheck_pass` in [`boarding.py`](file:///D:/UniRide_Project/backend_django/transit/services/boarding.py)); database transaction checks still decide admission.                                                                                                                                                                                                                      |

---

## 2. DSA-A: Weighted Route Graph — Dijkstra & A\*

### 2.1 Purpose & Files

- **Purpose in UniRide:** Finds the shortest path across UET Lahore bus stops under `normal`, `busy` (peak congestion multiplier), and `closed_road` detour scenarios while comparing Dijkstra vs. A\* work (`NodesVisited` and runtime ms).
- **Primary File:** [`dsa_service_csharp/Algorithms/RouteGraph.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/RouteGraph.cs) (`WeightedEdge`, `RouteGraph`, `PathResult` — 245 lines).
- **Connected Layers:**
  - Snapshot builder: [`graph_snapshot`](file:///D:/UniRide_Project/backend_django/transit/services/graph.py#L13-L112) (`backend_django/transit/services/graph.py`)
  - Minimal API endpoints: `/api/dsa/route/optimize` and `/api/dsa/route/compare` ([`Program.cs:83-190`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs#L83-L190))
  - Python bridge + fallback: [`DSAClient._python_shortest_path`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py#L72-L147) and [`optimize_route`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py#L149-L186)
  - Django view: [`optimize_route_graph`](file:///D:/UniRide_Project/backend_django/transit/views.py#L363-L392) (`POST /api/v1/transit/optimize-route/` and `/api/v1/transit/routes/optimize/`)
  - Frontend UI: [`RoutePlannerPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/RoutePlannerPanel.tsx)

### 2.2 Internal Structures & Method Inventory (`RouteGraph.cs`, 245 lines)

| Symbol                                  | Kind                       | Signature / Fields                                                                                                    | Responsibility                                                                                                                                                      |
| --------------------------------------- | -------------------------- | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `WeightedEdge` (L8–17)               | `readonly record struct` | `(int TargetNode, double DistanceKm, double CongestionFactor, bool IsClosed = false, double? TravelMinutes = null)` | Immutable directed edge; `BaseWeight => TravelMinutes ?? DistanceKm`, `EffectiveCost => BaseWeight * CongestionFactor`.                                         |
| `RouteGraph` (L25–230)               | `class`                  | `NodeCount`, `EdgeCount`, `AllNodesHaveCoordinates`, `UsesTimeIntervals`                                      | Adjacency list `Dictionary<int, List<WeightedEdge>>` + nullable coordinate table `Dictionary<int, (double Lat, double Lng)?>`.                                  |
| `AddNode` (L35–40)                   | `public void`            | `(int nodeId, double? lat, double? lng)`                                                                            | Registers stop node (allowing `null` coords when unapproved) and initializes adjacency list.                                                                      |
| `AddEdge` (L42–54)                   | `public void`            | `(fromNode, toNode, distanceKm, congestionFactor=1.0, isClosed=false, travelMinutes=null)`                          | Appends directed edge to `fromNode`.                                                                                                                              |
| `UpdateCongestion` (L59–71)          | `public void`            | `(fromNode, toNode, newCongestionFactor, isClosed=false)`                                                           | Updates traffic multiplier or closure flag on matching edge (preserves `TravelMinutes`).                                                                          |
| `FindShortestPathDijkstra` (L77–120) | `public PathResult`      | `(int startNode, int goalNode)`                                                                                     | Unguided exact shortest path over `EffectiveCost`.                                                                                                                |
| `FindOptimalPathAStar` (L126–173)    | `public PathResult`      | `(int startNode, int goalNode)`                                                                                     | Admissible Haversine-guided search when coordinates exist; delegates straight to `FindShortestPathDijkstra` if `!AllNodesHaveCoordinates \|\| UsesTimeIntervals`. |
| `HaversineDistance` (L178–195)       | `private double`         | `(int nodeA, int nodeB)`                                                                                            | Great-circle distance (`R = 6371.0 km`), returns `0.0` if coordinates are `null`.                                                                             |
| `BuildResult` (L199–229)             | `private PathResult`     | `(cameFrom, costs, start, goal, nodesVisited)`                                                                      | Backtracks path; returns `TotalDistanceKm = 0.0` in time-interval mode and converts `km` cost at `30 km/h` only in coordinate mode.                           |
| `PathResult` (L235–245)              | `record`                 | `(List<int> Path, double TotalDistanceKm, double EstimatedMinutes, int NodesVisited = 0)`                           | Result record with `Found`, 3-out `Deconstruct`, and `NoPath(nodesVisited)`.                                                                                  |

### 2.3 How Morning/Afternoon Segments & Timetable Intervals Work

1. **Morning vs. Afternoon Graph Construction (`transit/services/graph.py`):**
   - Queries active routes excluding `Route-2A` (`Route.objects.filter(is_active=True).exclude(code="Route-2A")`).
   - Supports `shift` values `"BOTH"`, `"MORNING"`, or `"AFTERNOON"`, iterating ordered `RouteStop` rows (`sequence_order`) within each `shift_direction` so inbound (`→ UET`) and outbound (`UET →`) directions stay directed rather than collapsing into undifferentiated links.
   - **Edge Weights:** When verified coordinates and `distance_from_start_km` exist on both consecutive stops, edges carry `DistanceKm` (`WeightUnit = "km"`). Currently, stops have `latitude = None`, so edges use `second.interval_minutes` (`WeightUnit = "minutes"`).
   - **Skipped Boundary Edges:** If neither coordinates nor `interval_minutes` exist on a segment (`4` unpopulated cells on `Route-18`), `graph_snapshot` skips the edge and records it in `skipped_edges` rather than inventing weights.
   - **Traffic & Closure Scenarios:** `scenario="busy"` multiplies alternating hops by `1.8` and `1.4`; `scenario="closed_road"` sets `isClosed=True` on edges touching `closed_stop_id`.
2. **Dijkstra vs. A\* Execution (`Program.cs:88-149`, `RouteGraph.cs:126-144`):**
   - When `UsesTimeIntervals` is `true` or `AllNodesHaveCoordinates` is `false`, `Program.cs` sets `astarAvailable = false`, executes `FindShortestPathDijkstra`, sets `TotalDistanceKm = null`, and reports `algorithmUsed = "dijkstra-fallback"` alongside a clear explanation (`astarUnavailableReason`).
   - When verified coordinates are supplied (`RegressionTests.cs`, `AlgorithmTests.cs`), A\* computes an admissible scaling factor `scale = min(1.0, edge.EffectiveCost / straightLineKm)` across all open edges so `h(n) = scale * HaversineDistance(n, goal)` never overestimates schematic or time-weighted edge costs.

### 2.4 Practical UniRide Examples (Verified on UET Data & xUnit Tests)

- **Live UET Timetable Routing (`Route-1` Morning, `Ring Road → UET`, mTLS HTTPS `:5050`):**
  - `normal`: `found = True`, `algorithmUsed = "dijkstra-fallback"`, `astarAvailable = false`, `weightUnit = "minutes"`, `estimatedMinutes = 50`, `path` traverses all `14` stops cleanly (`nodesVisited = 14`, `fallbackUsed = false`). *(Note: `0:32` in the source sheet header reflects a published summary cell discrepancy investigated against individual consecutive intervals totaling 50 minutes; source strings remain unmodified.)*
  - `Route-2` Afternoon (`UET → Shad Bagh`): `found = True`, `estimatedMinutes = 18`, returning `['UET', 'Singh Pura', 'Mughal Pura Chowk', 'Laal Pul', 'Mughal Pura', 'Shad Bagh']`.
  - `Route-3` Morning (`Bilal Store → Sadar Chowk`): traverses intentional repeated stop `Defence Mor` cleanly (`42.0` min).
- **xUnit Coordinate Graph (`AlgorithmTests.RouteGraph_ComparesDijkstraAndAStar_AcrossNormalBusyAndClosedRoad`):**
  - On the 5-node UET coordinate fixture, A\* settles only `{1, 2, 3}` (`3` nodes) vs. Dijkstra settling `{1, 4, 2, 5, 3}` (`5` nodes) in `normal` traffic, reroutes to `[1, 4, 3]` when `1 → 2` congestion rises to `4.0x`, and routes via `[1, 2, 3]` when `1 → 4` is closed.

### 2.5 Time & Space Complexity

- **Variables:** $V = \text{NodeCount}$, $E = \text{EdgeCount}$.
- **Dijkstra (`FindShortestPathDijkstra`):** $O((V + E) \log V)$ using .NET `PriorityQueue<int, double>` with lazy deletion (`settled.Add(current)` skips stale duplicates).
- **A\* (`FindOptimalPathAStar`):** Worst case $O((V + E) \log V)$; pre-pass computes admissible `scale` in $O(V + E)$; visits fewer nodes than Dijkstra on Euclidean/geodesic networks.
- **Path Reconstruction (`BuildResult`):** `path.Insert(0, current)` costs $O(L^2)$ for path length $L \le V$ (small for corridor stop counts).
- **Space Complexity:** $O(V + E)$ for adjacency lists, distances, parent map, settled set, and priority queue (bounded per request at $\le 10{,}000$ nodes / $\le 50{,}000$ edges in `Program.cs:56`).

---

## 3. DSA-B: 2D K-D Tree Nearest-Stop Matching

### 3.1 Purpose & Files

- **Purpose in UniRide:** Finds the $k$ nearest active bus stops to a student's latitude/longitude and benchmarks KD-Tree latency against a brute-force linear scan.
- **Primary File:** [`dsa_service_csharp/Algorithms/KDTree.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/KDTree.cs) (`SpatialPoint`, `KDNode`, `KDTree` — 248 lines).
- **Connected Layers:** `/api/dsa/stops/nearest` ([`Program.cs:192-215`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs#L192-L215)), [`DSAClient.find_nearest_stop`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py#L188-L204), [`nearest_stops_kdtree`](file:///D:/UniRide_Project/backend_django/transit/views.py#L326-L348) (`GET /api/v1/transit/nearest-stops/` & `/api/v1/transit/stops/nearest/`), and [`RoutePlannerPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/RoutePlannerPanel.tsx).

### 3.2 How It Works (`KDTree.cs`)

1. **Balanced Median Build (`BuildTree`, L58–75):** Alternates split axis `depth % 2` (`0` = latitude, `1` = longitude), sorts points along that axis, and splits around the median (`points.Count / 2`).
2. **Branch-and-Bound Queries (`FindNearest`, `FindKNearest`, `RangeSearch`):**
   - `FindKNearest` maintains at most `k` best stops inside a `SortedList<double, SpatialPoint>` keyed by `dist + point.Id * 1e-10` to break ties cleanly.
   - Always searches the child branch containing the query first, tightening the pruning bound (`worstBest`).
   - **Global Spherical Correctness (`L153, L185, L201`):** Prunes sibling subtrees on **latitude** using spherical arc lower bound `Math.Abs(diff) * (6371.0 * Math.PI / 180.0)`, and sets longitude `axisDist = 0.0` so neither branch is ever falsely pruned near high latitudes or the $\pm 180^\circ$ antimeridian (explicitly verified in `RegressionTests.SpatialSearchHandlesPolesAndDateLine`).
3. **Linear Baseline (`FindKNearestLinear`, L211–228):** Scans all stops using `HaversineKm`, sorts by distance ascending, and takes `k`.

### 3.3 Complexity & Current Limitations

- **Build:** $O(n \log^2 n)$ time (re-sorts `points` per level); $O(n)$ space.
- **Query (`FindKNearest`):** $O(\log n)$ best case on well-separated latitude bands; degrades toward $O(n \log k)$ worst case because longitude splits (`depth` odd) intentionally do not prune globally. Linear scan is always $\Theta(n \log n)$.
- **Current Runtime Status:** **Unavailable (`status: "UNAVAILABLE_NO_COORDINATES"`)** on the UET database because `nearest_stops_kdtree` filters strictly to stops with approved non-null coordinates (`Stop.objects.filter(is_active=True, latitude__isnull=False, longitude__isnull=False)`), which returns `0` stops until [`UET_Lahore_Stop_Coordinates_Review.md`](file:///D:/UniRide_Project/docs/UET_Lahore_Stop_Coordinates_Review.md) is approved. The C# implementation itself passes `KDTree_MatchesLinearScan_OnLargerDataset` (`N = 2,000` stops, `k = 5`) and `SpatialSearchHandlesPolesAndDateLine`.

---

## 4. DSA-C: Trie Prefix Search & BK-Tree Fuzzy Spell Correction

### 4.1 Purpose & Files

- **Purpose in UniRide:** Provides live stop-name autocomplete in both public schedules ([`schedules/page.tsx`](file:///D:/UniRide_Project/frontend/src/app/schedules/page.tsx)) and dashboard route planning ([`RoutePlannerPanel.tsx`](file:///D:/UniRide_Project/frontend/src/components/RoutePlannerPanel.tsx)), tolerating spelling typos while returning exact unmodified Urdu/English stop labels.
- **Primary Files:** [`dsa_service_csharp/Algorithms/Trie.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/Trie.cs) (205 lines) and [`dsa_service_csharp/Algorithms/BKTree.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/BKTree.cs) (109 lines).
- **Connected Layers:** `/api/dsa/stops/autocomplete` ([`Program.cs:217-259`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs#L217-L259)), [`DSAClient.autocomplete_stop`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py#L206-L223) (Python `startswith` + `difflib.get_close_matches` fallback), and [`autocomplete_stops_trie`](file:///D:/UniRide_Project/backend_django/transit/views.py#L351-L360) (`GET /api/v1/transit/autocomplete-stops/` & `/api/v1/transit/stops/autocomplete/`).

### 4.2 Working Procedure

1. **Dual Index Population (`Program.cs:222-233`):** Inserts every non-empty active DB stop name into both `Trie` and `BKTree`. For bilingual/multiline strings (e.g., `"Qainchi قینچی"`), also calls `bkTree.InsertKey(asciiPart, word)` so ASCII typing/typos match within edit distance `<= 2` while returning the exact verbatim stop string (`Word`).
2. **Prefix Lookup (`Trie.SearchPrefix`, L62–78):** Lowercases the query, traverses `Children: Dictionary<char, TrieNode>` down the prefix (`FindNode`), runs a bounded DFS (`CollectWords`, capped at `maxResults * 3`), and returns matches sorted by `Frequency` then `Word.Length`. If prefix results already satisfy `>= 3` or `MaxResults`, returns `algorithmUsed = "Trie"`, `isFuzzyMatch = false`.
3. **Fuzzy Fallback (`BKTree.Search`, L73–107 & `Trie.LevenshteinDistance`, L170–199):**
   - Uses a **2-row rolling-array DP** (`prev`, `curr` sized `min(|a|, |b|) + 1`) for exact Levenshtein distance.
   - `BKTree.Search` runs an iterative stack DFS exploiting the triangle inequality (`|d(u, q) - d(u, child)| <= maxDistance`), visiting only child edges inside `[dist - 2, dist + 2]`. Merges with prefix matches and returns `algorithmUsed = "Trie + BK-Tree"`, `isFuzzyMatch = true`.

### 4.3 Complexity & Example

- **Practical UET Example:** Typing `"Qain"` hits `Trie` → `["Qainchi قینچی"]` (`algorithmUsed: "Trie"`, `isFuzzyMatch: false`). Typing typo `"Qanchi"` (`edit distance = 1` from ASCII key `"Qainchi"`) or `"Qainche"` triggers `BKTree` → `["Qainchi قینچی"]` (`algorithmUsed: "Trie + BK-Tree"`, `isFuzzyMatch: true`). Exact whitespace (`"Mughal Pura  Chowk"`) is preserved untouched.
- **Complexity:** Trie `Insert`/`FindNode`: $\Theta(L)$ where $L$ is prefix length; `SearchPrefix`: $O(L + R \log R)$ for bounded collected matches $R \le 3 \cdot \text{MaxResults}$. Levenshtein DP: $\Theta(|a| \cdot |b|)$ time, $\Theta(\min(|a|, |b|))$ space. BK-Tree query: sublinear average case via metric range pruning, $O(N \cdot W^2)$ worst case.

---

## 5. DSA-D: Bloom Filter Boarding-Pass Pre-Screening

### 5.1 Purpose & Files

- **Purpose in UniRide:** Compact probabilistic bit-array pre-check for SHA-256 hashes of recently issued 30-second QR boarding pass tokens prior to database check-in, measuring empirical false-positive rates with zero false negatives.
- **Primary File:** [`dsa_service_csharp/Algorithms/BloomFilter.cs`](file:///D:/UniRide_Project/dsa_service_csharp/Algorithms/BloomFilter.cs) (151 lines).
- **Connected Layers:** `/api/dsa/passes/verify` ([`Program.cs:261-279`](file:///D:/UniRide_Project/dsa_service_csharp/Program.cs#L261-L279)), [`boarding.py`](file:///D:/UniRide_Project/backend_django/transit/services/boarding.py#L51-L140), [`DSAClient.verify_bloom_pass`](file:///D:/UniRide_Project/backend_django/dsa_client/client.py#L225-L235), [`pass_precheck`](file:///D:/UniRide_Project/backend_django/transit/views.py#L225-L236), and [`DriverScannerModal.tsx`](file:///D:/UniRide_Project/frontend/src/components/DriverScannerModal.tsx).

### 5.2 Working Procedure & Security Boundary

1. **Optimal Sizing (`BloomFilter` ctor, L33–40):** Computes $m = \lceil -(n \ln p) / (\ln 2)^2 \rceil$ bits and $k = \text{round}((m / n) \ln 2)$ hash positions (`byte[]` bit array).
2. **Double Hashing (`GetHashes`, `FNV1aHash`, `DJB2Hash`, `Avalanche`, L108–150):** Generates $k$ bit indices $h_i(x) = h_1(x) + i \cdot h_2(x)$ where `FNV1aHash` and golden-ratio salted `DJB2Hash` both pass through Murmur3's 32-bit `Avalanche` finalizer to avoid correlated false-positive spikes across sequential strings.
3. **Zero Trust Guarantee (`boarding.py:51-140`):**
   - `issue_pass` stores only SHA-256 hashes (`token_hash`) in Django cache (`uniride:active_passes:{schedule_id}:{date}`, 90s TTL).
   - `precheck_pass` probes `/api/dsa/passes/verify` (`mightBeValid`, `definitelyNotPresent`, `requiresExactVerification: true`).
   - Regardless of Bloom result, `check_in` **always** validates the signed token (`signing.loads(..., max_age=30)`), trip/date ownership, active route/booking eligibility, duplicate attendance (`IntegrityError` / `409 Conflict`), and row-locked bus capacity (`select_for_update`).

- **Complexity:** `Add` / `MightContain`: $\Theta(k \cdot |s|)$ time ($\Theta(1)$ relative to $n$, exits early on first zero bit during negative lookup); $\Theta(m) \approx 9.59$ bits (~1.2 bytes) per token at $p = 0.01$. Note `Program.cs` rebuilds the `BloomFilter` per snapshot request from `ActiveTokens`.

---

## 6. Verification Summary

- **C# Test Suite (`UniRide.DSA.Tests`):** `dotnet test dsa_service_csharp/UniRide.DSA.Tests/UniRide.DSA.Tests.csproj --configuration Release --no-restore` → **10 passed, 0 failed, 0 skipped** (`AlgorithmTests.cs`: 7 tests covering Dijkstra/A\*, congestion/closure, time-interval missing-coords fallback, `2,000`-stop KDTree vs linear scan, Trie/BKTree typos + Urdu/English verbatim strings, and BloomFilter `2,000` inserts / `10,000` probes FPR `< 2.5%`; `RegressionTests.cs`: 3 tests covering admissible scaling, km vs congestion time, and pole/dateline spatial correctness).
- **Django Integration & Fallbacks:** `manage.py test core transit ids_analytics telemetry --noinput` → **83 passed**, verifying `/transit/optimize-route/`, `/transit/nearest-stops/`, `/transit/autocomplete-stops/`, `/transit/passes/precheck/`, and `CircuitBreaker` Python fallbacks.
- **Live mTLS C# Integration:** Verified over `https://127.0.0.1:5050` with client certificate + `X-Internal-Api-Key`: `Route-1` (`50` min, `14` stops, `dijkstra-fallback`, `fallbackUsed: false`), `"Qanchi"` → `"Qainchi قینچی"`, and Bloom precheck (`fallbackUsed: false`).
