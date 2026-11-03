"use client";
import { useState } from "react";
import { AnimatedTabs } from "./Motion";
import AnalysisSummary from "./AnalysisSummary";
import { api, Json, TransitRoute } from "@/lib/api";
import DigitalTwinPanel from "./DigitalTwinPanel";
import ProtocolDissectorPanel from "./ProtocolDissectorPanel";
export default function AnalyticsPanel({ routes }: { routes: TransitRoute[] }) {
  const [weather, setWeather] = useState("RAIN");
  const [rush, setRush] = useState(true);
  const [blocked, setBlocked] = useState(false);
  const [tab, setTab] = useState("forecast");
  const [route, setRoute] = useState(String(routes[0]?.id || ""));
  const [result, setResult] = useState<Record<string, Json> | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function run() {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const path =
        tab === "forecast"
          ? "/analytics/demand-forecast/?route_id=" + route
          : tab === "risk"
            ? "/analytics/student-risks/"
            : tab === "bottlenecks"
              ? "/analytics/bottlenecks/?route_id=" + route
              : tab === "sentiment"
                ? "/analytics/sentiment/"
                : "/analytics/causal/root-cause/";
      setResult(
        await api(
          path,
          tab === "causal"
            ? {
                method: "POST",
                body: JSON.stringify({
                  weather,
                  rush_hour: rush,
                  road_block: blocked,
                }),
              }
            : {},
        ),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Analysis failed.");
    } finally {
      setBusy(false);
    }
  }
  function render(value: Json, key: string): React.ReactNode {
    if (Array.isArray(value)) {
      if (!value.length) return <p className="small">No observations found.</p>;
      if (
        value.every(
          (v) => typeof v === "object" && v !== null && !Array.isArray(v),
        )
      ) {
        const rows = value as Record<string, Json>[];
        const keys = Object.keys(rows[0]);
        return (
          <div className="table-scroll" key={key}>
            <table>
              <thead>
                <tr>
                  {keys.map((k) => (
                    <th key={k}>{k.replaceAll("_", " ")}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((row, i) => (
                  <tr key={i}>
                    {keys.map((k) => (
                      <td key={k}>
                        {typeof row[k] === "object"
                          ? JSON.stringify(row[k])
                          : String(row[k] ?? "—")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      }
      return <p>{JSON.stringify(value)}</p>;
    }
    if (typeof value === "object" && value !== null)
      return (
        <div className="analytics-group">
          <h3>{key.replaceAll("_", " ")}</h3>
          {Object.entries(value).map(([k, v]) => (
            <div key={k} className="analysis-value">
              {render(v, k)}
            </div>
          ))}
        </div>
      );
    return (
      <div className="data-property">
        <span>{key.replaceAll("_", " ")}</span>
        <strong>{String(value ?? "—")}</strong>
      </div>
    );
  }
  return (
    <section className="panel">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">IDS + CN</span>
          <h2>Understand your campus</h2>
        </div>
        <span className="status-pill">Synthetic research dataset</span>
      </div>
      <AnimatedTabs
        label="Analysis type"
        panelId="analysis-panel"
        tabs={[
          ["forecast", "Demand forecast"],
          ["risk", "Usage trends"],
          ["bottlenecks", "Bottlenecks"],
          ["sentiment", "Feedback insights"],
          ["twin", "Digital twin"],
          ["causal", "Causal scenario"],
          ["network", "Network lab"],
        ]}
        value={tab}
        onChange={(id) => {
          setTab(id);
          setResult(null);
          setError("");
        }}
      />
      <div
        role="tabpanel"
        id="analysis-panel"
        aria-labelledby={`analysis-panel-${tab}`}
        tabIndex={0}
        className="section-body"
        key={tab}
      >
        {tab === "twin" ? (
          <DigitalTwinPanel />
        ) : tab === "network" ? (
          <ProtocolDissectorPanel />
        ) : (
          <>
            <p>
              {tab === "risk"
                ? "Find students whose transport usage is declining. These are service-usage estimates, not university dropout predictions."
                : tab === "causal"
                  ? "Explore a rain and rush-hour intervention using an explicit assumption-based causal model."
                  : "Run an analysis using the records stored in your UniRide database."}
            </p>
            <div className="toolbar">
              {["forecast", "bottlenecks"].includes(tab) && (
                <label>
                  Route
                  <select
                    value={route}
                    onChange={(e) => setRoute(e.target.value)}
                  >
                    {routes.map((r) => (
                      <option value={r.id} key={r.id}>
                        {r.code} · {r.name}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              {tab === "causal" && (
                <>
                  <label>
                    Weather
                    <select
                      value={weather}
                      onChange={(e) => setWeather(e.target.value)}
                    >
                      {["CLEAR", "RAIN", "STORM", "FOG"].map((w) => (
                        <option key={w}>{w}</option>
                      ))}
                    </select>
                  </label>
                  <label className="check-field">
                    <input
                      type="checkbox"
                      checked={rush}
                      onChange={(e) => setRush(e.target.checked)}
                    />
                    Rush hour
                  </label>
                  <label className="check-field">
                    <input
                      type="checkbox"
                      checked={blocked}
                      onChange={(e) => setBlocked(e.target.checked)}
                    />
                    Road blocked
                  </label>
                </>
              )}
              <button
                className="primary"
                disabled={
                  busy || (["forecast", "bottlenecks"].includes(tab) && !route)
                }
                onClick={run}
              >
                {busy ? "Analyzing records…" : "Run analysis"}
              </button>
            </div>
            {error && (
              <div className="notice error" role="alert">
                {error}
              </div>
            )}
            {result && (
              <div className="analysis-results">
                <AnalysisSummary kind={tab} result={result} />
                <details
                  className="analysis-details"
                  open={!["forecast", "bottlenecks"].includes(tab)}
                >
                  <summary>Method and supporting data</summary>
                  {Object.entries(result).map(([key, value]) => (
                    <div key={key}>{render(value, key)}</div>
                  ))}
                </details>
              </div>
            )}
          </>
        )}
      </div>
    </section>
  );
}
