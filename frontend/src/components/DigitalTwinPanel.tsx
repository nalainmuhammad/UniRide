"use client";
import { useState } from "react";
import { api, Json } from "@/lib/api";
import { Fields, formPayload, Field } from "./RecordManager";
const fields: Field[] = [
  { name: "num_buses", label: "Available buses", type: "number", default: 12 },
  {
    name: "arrival_rate",
    label: "Passenger arrivals / hour",
    type: "number",
    default: 450,
  },
  {
    name: "traffic_factor",
    label: "Travel time multiplier",
    type: "number",
    default: 1,
  },
  { name: "rain", label: "Rain disruption", type: "checkbox", default: false },
];
export default function DigitalTwinPanel() {
  const [result, setResult] = useState<{
    kpis: Record<string, number>;
    assumptions: string;
    scenario_recommendation: string;
  } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function run(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      setResult(
        await api("/analytics/digital-twin/simulate/", {
          method: "POST",
          body: JSON.stringify(formPayload(e.currentTarget, fields)),
        }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Simulation failed.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <section>
      <h2>Digital twin</h2>
      <p>
        Explore a three-hour transport scenario. Simulation results are separate
        from live operations.
      </p>
      <form className="form-grid" onSubmit={run}>
        <Fields fields={fields} />
        <button className="primary full" disabled={busy}>
          {busy ? "Simulating…" : "Run scenario"}
        </button>
      </form>
      {error && <div className="notice error">{error}</div>}
      {result && (
        <>
          <div className="metric-grid">
            {Object.entries(result.kpis).map(([key, value]) => (
              <article className="mini-stat" key={key}>
                <span>{key.replaceAll("_", " ")}</span>
                <strong>{value.toLocaleString()}</strong>
              </article>
            ))}
          </div>
          <p>{result.scenario_recommendation}</p>
          <p className="small">{result.assumptions}</p>
        </>
      )}
    </section>
  );
}
