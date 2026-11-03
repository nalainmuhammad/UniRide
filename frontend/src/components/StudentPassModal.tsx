"use client";
import { useEffect, useState } from "react";
import { api, Pass } from "@/lib/api";
import { Dialog } from "./RecordManager";
export default function StudentPassModal({
  scheduleId,
  onClose,
}: {
  scheduleId: number;
  onClose: () => void;
}) {
  const [pass, setPass] = useState<Pass | null>(null);
  const [error, setError] = useState("");
  const [remaining, setRemaining] = useState(0);
  useEffect(() => {
    let stopped = false;
    async function refresh() {
      try {
        const value = await api<Pass>(
          "/transit/pass/?schedule_id=" + scheduleId,
        );
        if (!stopped) {
          setPass(value);
          setError("");
        }
      } catch (e) {
        if (!stopped) {
          setPass(null);
          setError(e instanceof Error ? e.message : "Pass unavailable.");
        }
      }
    }
    void refresh();
    const timer = setInterval(refresh, 25000);
    return () => {
      stopped = true;
      clearInterval(timer);
    };
  }, [scheduleId]);
  useEffect(() => {
    const update = () =>
      setRemaining(
        pass
          ? Math.max(
              0,
              Math.ceil(
                (new Date(pass.expires_at).getTime() - Date.now()) / 1000,
              ),
            )
          : 0,
      );
    update();
    const timer = setInterval(update, 1000);
    return () => clearInterval(timer);
  }, [pass]);
  return (
    <Dialog title="Your boarding pass" onClose={onClose}>
      {error ? (
        <div className="notice error" role="alert">
          {error}
        </div>
      ) : !pass ? (
        <p>Generating a secure pass…</p>
      ) : (
        <div className="boarding-pass">
          <span className="eyebrow">UNIRIDE • STUDENT PASS</span>
          <h2>{pass.student_name}</h2>
          <p>
            {pass.roll_number} • Trip {pass.schedule_id}
          </p>
          {remaining > 0 ? (
            <img
              src={pass.qr_image}
              width={250}
              height={250}
              alt="Secure boarding QR code"
            />
          ) : (
            <div className="notice error">Pass expired. Refreshing…</div>
          )}
          <span className="status-pill">
            Refreshes automatically • {remaining}s
          </span>
          <details>
            <summary>Use a scanner without a camera</summary>
            <textarea readOnly value={pass.token} aria-label="Boarding token" />
            <p className="small">
              The driver can paste this token before it expires.
            </p>
          </details>
          <button className="secondary" onClick={() => window.print()}>
            Print pass
          </button>
          <p className="small">
            Printed copies expire at the same time as this QR. Show the live
            pass when boarding.
          </p>
        </div>
      )}
    </Dialog>
  );
}
