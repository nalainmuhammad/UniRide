import type { Json } from "@/lib/api";

const record = (value: Json | undefined): Record<string, Json> =>
  value && typeof value === "object" && !Array.isArray(value) ? value : {};
const rows = (value: Json | undefined): Record<string, Json>[] =>
  Array.isArray(value)
    ? (value.filter(
        (v) => v && typeof v === "object" && !Array.isArray(v),
      ) as Record<string, Json>[])
    : [];
const number = (value: Json | undefined) =>
  typeof value === "number" ? value : 0;

export default function AnalysisSummary({
  kind,
  result,
}: {
  kind: string;
  result: Record<string, Json>;
}) {
  if (kind === "forecast" && result.status === "TRAINED") {
    const stops = rows(result.stops_breakdown);
    const max = Math.max(1, ...stops.map((s) => number(s.predicted_boardings)));
    const metadata = record(result.model_metadata);
    return (
      <section className="analysis-summary">
        <div className="metric-grid">
          <div className="mini-stat">
            <span>Expected passengers</span>
            <strong>
              {number(result.total_predicted_passengers).toLocaleString()}
            </strong>
            <small>{String(result.target_date)} · morning trips</small>
          </div>
          <div className="mini-stat">
            <span>Suggested buses</span>
            <strong>{number(result.recommended_bus_count)}</strong>
            <small>Based on model capacity assumptions</small>
          </div>
          <div className="mini-stat">
            <span>Validation error</span>
            <strong>{number(metadata.mean_absolute_error).toFixed(2)}</strong>
            <small>Mean absolute error · passengers per stop</small>
          </div>
        </div>
        <h3>Where demand is expected</h3>
        <div
          className="horizontal-chart"
          aria-label="Predicted boarding counts by stop"
        >
          {stops.map((s) => (
            <div key={String(s.stop_id)}>
              <span>{String(s.stop_name)}</span>
              <div>
                <i
                  style={{
                    width: `${(number(s.predicted_boardings) / max) * 100}%`,
                  }}
                />
              </div>
              <strong>{number(s.predicted_boardings)}</strong>
            </div>
          ))}
        </div>
        <p className="research-note">
          {String(
            metadata.limitations ||
              "Estimates depend on the recorded data and model assumptions.",
          )}
        </p>
      </section>
    );
  }
  if (kind === "bottlenecks") {
    const clusters = rows(result.bottlenecks);
    const anomalies = rows(result.unusual_patterns);
    return (
      <section className="analysis-summary">
        {result.status === "PAUSED_AWAITING_COORDINATES" && (
          <div className="notice">
            GPS trajectory / DBSCAN analysis is paused until verified UET
            Lahore stop coordinates are approved. No fabricated GPS points were
            generated.
          </div>
        )}
        <div className="metric-grid">
          <div className="mini-stat">
            <span>Cleaned GPS points</span>
            <strong>{number(result.sample_count).toLocaleString()}</strong>
          </div>
          <div className="mini-stat">
            <span>Low-speed clusters</span>
            <strong>{clusters.length}</strong>
          </div>
          <div className="mini-stat">
            <span>Unusual patterns</span>
            <strong>{number(result.anomaly_count).toLocaleString()}</strong>
          </div>
          <div className="mini-stat">
            <span>Synthetic observations</span>
            <strong>{number(result.synthetic_samples).toLocaleString()}</strong>
          </div>
        </div>
        {clusters.map((c) => (
          <div className="cluster-row" key={String(c.cluster_id)}>
            <div>
              <h3>{String(c.location_name)}</h3>
              <p>
                {number(c.sample_count).toLocaleString()} observations ·{" "}
                {number(c.average_speed_kmh).toFixed(1)} km/h average
              </p>
            </div>
            <span className="status-pill delayed">
              {String(c.congestion_severity).toLowerCase()}
            </span>
          </div>
        ))}
        {!clusters.length && (
          <p>No clusters were identified in the available observations.</p>
        )}
        {anomalies.length > 0 && (
          <p className="small">
            Detected {number(result.anomaly_count)} unusual travel pattern
            events (speeding, statistical outliers, or harsh braking).
          </p>
        )}
        <p className="research-note">{String(result.method || "")}</p>
      </section>
    );
  }
  if (result.status && result.status !== "TRAINED")
    return (
      <div className="notice">
        {String(result.message || result.reason || result.status).replaceAll(
          "_",
          " ",
        )}
      </div>
    );
  return null;
}
