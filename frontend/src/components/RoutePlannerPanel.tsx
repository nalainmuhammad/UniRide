"use client";
import { useEffect, useState } from "react";
import { api, autocompleteStopsDetailed, TransitStop } from "@/lib/api";

function formatStopOptionLabel(stop: TransitStop) {
  const label = (stop.name || "[Blank Stop]").replaceAll("\n", " / ");
  return stop.address ? `${label} (${stop.address})` : label;
}

export default function RoutePlannerPanel({ stops }: { stops: TransitStop[] }) {
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [scenario, setScenario] = useState<"normal" | "busy" | "closed_road">(
    "normal",
  );
  const [shift, setShift] = useState<"BOTH" | "MORNING" | "AFTERNOON">("BOTH");
  const [closedStopId, setClosedStopId] = useState("");
  const [stopQuery, setStopQuery] = useState("");
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [isFuzzy, setIsFuzzy] = useState(false);
  const [searchAlgo, setSearchAlgo] = useState("");
  const [lat, setLat] = useState("31.57993");
  const [lng, setLng] = useState("74.35610");
  const [nearest, setNearest] = useState<{
    nearestStops: {
      id: number;
      name: string;
      distanceKm: number;
    }[];
    kdtreeTimeMs?: number | null;
    linearScanTimeMs?: number | null;
    fallbackUsed?: boolean;
    status?: string;
    detail?: string;
  } | null>(null);
  const [result, setResult] = useState<{
    path: number[];
    found: boolean;
    totalDistanceKm: number | null;
    estimatedMinutes: number;
    nodesVisited?: number;
    executionTimeMs?: number;
    fallbackUsed: boolean;
    weightUnit?: string;
    astarAvailable?: boolean;
    astarUnavailableReason?: string | null;
    algorithmUsed?: string;
    scenario?: string;
    comparison?: {
      dijkstra: {
        nodesVisited: number;
        executionTimeMs: number;
        totalDistanceKm: number | null;
      };
      astar: {
        nodesVisited: number;
        executionTimeMs: number;
        totalDistanceKm: number | null;
      } | null;
      nodesSaved: number;
    };
  } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const trimmed = stopQuery.trim();
    if (!trimmed) {
      setSuggestions([]);
      setIsFuzzy(false);
      return;
    }
    const timer = setTimeout(() => {
      void autocompleteStopsDetailed(trimmed)
        .then((res) => {
          setSuggestions(res.suggestions);
          setIsFuzzy(res.isFuzzyMatch);
          setSearchAlgo(res.algorithmUsed || "Trie");
        })
        .catch(() => {
          setSuggestions([]);
        });
    }, 200);
    return () => clearTimeout(timer);
  }, [stopQuery]);

  async function plan() {
    setBusy(true);
    setError("");
    try {
      setResult(
        await api("/transit/routes/optimize/", {
          method: "POST",
          body: JSON.stringify({
            start_stop_id: Number(start),
            goal_stop_id: Number(end),
            scenario,
            shift,
            ...(scenario === "closed_road" && closedStopId
              ? { closed_stop_id: Number(closedStopId) }
              : {}),
          }),
        }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Route unavailable.");
    } finally {
      setBusy(false);
    }
  }

  async function findNearest(useGeo = false) {
    setError("");
    const queryCoords = async (targetLat: number, targetLng: number) => {
      const res = await api<{
        nearestStops: { id: number; name: string; distanceKm: number }[];
        kdtreeTimeMs?: number | null;
        linearScanTimeMs?: number | null;
        fallbackUsed?: boolean;
        status?: string;
        detail?: string;
      }>(
        `/transit/nearest-stops/?lat=${encodeURIComponent(targetLat)}&lng=${encodeURIComponent(targetLng)}&k=3`,
      );
      setNearest(res);
    };
    if (useGeo && navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          setLat(pos.coords.latitude.toFixed(6));
          setLng(pos.coords.longitude.toFixed(6));
          void queryCoords(pos.coords.latitude, pos.coords.longitude).catch(
            (e) => setError(e instanceof Error ? e.message : "Lookup failed."),
          );
        },
        (err) => setError(err.message),
      );
      return;
    }
    try {
      await queryCoords(Number(lat), Number(lng));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Nearest-stop lookup failed.");
    }
  }

  return (
    <section className="panel">
      <h2>Find a connection &amp; nearest stops</h2>
      <div className="form-grid">
        <label>
          Search stop (Trie &amp; BK-tree fuzzy search)
          <input
            value={stopQuery}
            onChange={(e) => setStopQuery(e.target.value)}
            placeholder="Type a stop name or typo…"
          />
        </label>
        <label>
          Direction
          <select
            value={shift}
            onChange={(e) =>
              setShift(e.target.value as "BOTH" | "MORNING" | "AFTERNOON")
            }
          >
            <option value="BOTH">Both shifts</option>
            <option value="MORNING">Morning (Towards UET)</option>
            <option value="AFTERNOON">Afternoon (From UET)</option>
          </select>
        </label>
        <label>
          Condition
          <select
            value={scenario}
            onChange={(e) =>
              setScenario(e.target.value as "normal" | "busy" | "closed_road")
            }
          >
            <option value="normal">Normal traffic</option>
            <option value="busy">Busy peak-hour traffic</option>
            <option value="closed_road">Closed road detour</option>
          </select>
        </label>
      </div>
      {suggestions.length > 0 && (
        <div className="notice">
          <span className="small">
            {isFuzzy
              ? `Did you mean (${searchAlgo} spelling correction)?`
              : `Suggestions (${searchAlgo}):`}{" "}
          </span>
          {suggestions.map((name) => {
            const match = stops.find((s) => s.name === name);
            return (
              <button
                key={name}
                type="button"
                className="text-button"
                onClick={() => {
                  if (match) {
                    if (!start) setStart(String(match.id));
                    else setEnd(String(match.id));
                  }
                  setStopQuery(name);
                }}
              >
                {name}
              </button>
            );
          })}
        </div>
      )}
      <div className="form-grid">
        <label>
          From
          <select value={start} onChange={(e) => setStart(e.target.value)}>
            <option value="">Choose a stop</option>
            {stops.map((s) => (
              <option key={s.id} value={s.id}>
                {formatStopOptionLabel(s)}
              </option>
            ))}
          </select>
        </label>
        <label>
          To
          <select value={end} onChange={(e) => setEnd(e.target.value)}>
            <option value="">Choose a stop</option>
            {stops.map((s) => (
              <option key={s.id} value={s.id}>
                {formatStopOptionLabel(s)}
              </option>
            ))}
          </select>
        </label>
        {scenario === "closed_road" && (
          <label>
            Closed stop / segment
            <select
              value={closedStopId}
              onChange={(e) => setClosedStopId(e.target.value)}
            >
              <option value="">Select closed stop</option>
              {stops.map((s) => (
                <option key={s.id} value={s.id}>
                  {formatStopOptionLabel(s)}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      <button
        className="primary"
        disabled={busy || !start || !end}
        onClick={plan}
      >
        {busy ? "Finding connection…" : "Find shortest connection"}
      </button>
      {error && <p className="notice error">{error}</p>}
      {result && (
        <div className="notice">
          {result.found ? (
            <>
              <strong>
                {result.totalDistanceKm != null
                  ? `${result.totalDistanceKm} km · Estimated `
                  : "Timetable interval sum: "}
                {result.estimatedMinutes} min
              </strong>
              <p>
                {result.path
                  .map(
                    (id) =>
                      stops.find((s) => s.id === id)?.name.replaceAll("\n", " / ") ||
                      id,
                  )
                  .join(" → ")}
              </p>
              {result.comparison && (
                <p className="small">
                  Dijkstra: {result.comparison.dijkstra.nodesVisited} nodes (
                  {result.comparison.dijkstra.executionTimeMs} ms) · A*:{" "}
                  {result.comparison.astar
                    ? `${result.comparison.astar.nodesVisited} nodes (${result.comparison.astar.executionTimeMs} ms)`
                    : "Unavailable (no approved stop coordinates)"}
                </p>
              )}
              {result.astarUnavailableReason && (
                <p className="small">{result.astarUnavailableReason}</p>
              )}
              <span className="small">
                {result.fallbackUsed
                  ? "Computed with the local fallback"
                  : "Computed by the C# graph engine"}
                . Based on verified UET Lahore route timetable sequence.
              </span>
            </>
          ) : (
            "No connection exists between these stops under the selected condition."
          )}
        </div>
      )}
      <div className="form-grid" style={{ marginTop: 16 }}>
        <label>
          Latitude (K-D tree nearest stop)
          <input value={lat} onChange={(e) => setLat(e.target.value)} />
        </label>
        <label>
          Longitude
          <input value={lng} onChange={(e) => setLng(e.target.value)} />
        </label>
      </div>
      <div className="toolbar">
        <button
          className="secondary"
          type="button"
          onClick={() => void findNearest(false)}
        >
          Find 3 nearest stops
        </button>
        <button
          className="text-button"
          type="button"
          onClick={() => void findNearest(true)}
        >
          Use my location
        </button>
      </div>
      {nearest && (
        <div className="notice">
          {nearest.status === "UNAVAILABLE_NO_COORDINATES" ? (
            <p className="small">{nearest.detail}</p>
          ) : (
            <>
              <strong>Nearest stops:</strong>{" "}
              {nearest.nearestStops
                .map((s) => `${s.name} (${s.distanceKm} km)`)
                .join(" · ")}
              <div className="small">
                {nearest.fallbackUsed
                  ? `Linear scan fallback: ${nearest.linearScanTimeMs ?? "—"} ms`
                  : `K-D tree: ${nearest.kdtreeTimeMs ?? "—"} ms vs linear scan: ${nearest.linearScanTimeMs ?? "—"} ms`}
              </div>
            </>
          )}
        </div>
      )}
    </section>
  );
}

