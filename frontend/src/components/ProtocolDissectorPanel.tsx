"use client";
import { useEffect, useState } from "react";
import { api, Json, socket } from "@/lib/api";
export default function ProtocolDissectorPanel() {
  const [hex, setHex] = useState("");
  const [result, setResult] = useState<Record<string, Json> | null>(null);
  const [error, setError] = useState("");
  const [rtt, setRtt] = useState<number[]>([]);
  const [state, setState] = useState("Connecting…");
  useEffect(() => {
    let ws: WebSocket;
    try {
      ws = socket("/ws/telemetry/route/all/");
    } catch {
      setState("WebSocket unavailable");
      return;
    }
    ws.onopen = () => setState("Connected");
    ws.onclose = () => setState("Disconnected");
    ws.onerror = () => setState("Connection unavailable");
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data) as {
        type: string;
        client_timestamp?: number;
      };
      if (data.type === "pong" && data.client_timestamp)
        setRtt((prev) => [
          ...prev.slice(-19),
          performance.now() - data.client_timestamp!,
        ]);
    };
    const timer = setInterval(() => {
      if (ws.readyState === WebSocket.OPEN)
        ws.send(
          JSON.stringify({ type: "ping", client_timestamp: performance.now() }),
        );
    }, 2000);
    return () => {
      clearInterval(timer);
      ws.close();
    };
  }, []);
  async function dissect() {
    setError("");
    try {
      setResult(
        await api("/telemetry/dissect/", {
          method: "POST",
          body: JSON.stringify({ hex_bytes: hex || undefined }),
        }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Dissection failed.");
    }
  }
  const avg = rtt.length ? rtt.reduce((a, b) => a + b, 0) / rtt.length : null;
  const jitter =
    rtt.length > 1
      ? rtt
          .slice(1)
          .reduce((sum, value, i) => sum + Math.abs(value - rtt[i]), 0) /
        (rtt.length - 1)
      : null;
  return (
    <section>
      <h2>Network laboratory</h2>
      <p>
        Measure this browser’s WebSocket round trip, then inspect an RFC 6455
        frame.
      </p>
      <div className="metric-grid">
        <div className="mini-stat">
          <span>Connection</span>
          <strong>{state}</strong>
        </div>
        <div className="mini-stat">
          <span>Average round trip</span>
          <strong>{avg === null ? "—" : avg.toFixed(1) + " ms"}</strong>
        </div>
        <div className="mini-stat">
          <span>Observed jitter</span>
          <strong>{jitter === null ? "—" : jitter.toFixed(1) + " ms"}</strong>
        </div>
      </div>
      <label>
        Frame bytes (hex)
        <textarea
          value={hex}
          onChange={(e) => setHex(e.target.value)}
          placeholder="Leave empty to generate a labeled example frame."
        />
      </label>
      <button className="primary" onClick={dissect}>
        Inspect frame
      </button>
      {error && <div className="notice error">{error}</div>}
      {result && (
        <>
          <p className="small">
            {hex
              ? "User-provided frame"
              : "Generated example frame; this is not a raw capture of your connection."}
          </p>
          <div className="data-properties">
            {Object.entries(result).map(([key, value]) => (
              <div key={key}>
                <span>{key.replaceAll("_", " ")}</span>
                <code>
                  {typeof value === "object"
                    ? JSON.stringify(value)
                    : String(value)}
                </code>
              </div>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
