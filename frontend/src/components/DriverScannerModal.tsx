"use client";
import jsQR from "jsqr";
import { useEffect, useRef, useState } from "react";
import { api, ApiError, Schedule } from "@/lib/api";
import { Dialog } from "./RecordManager";
interface PendingScan {
  id: string;
  qr_token: string;
  schedule_id: number;
  captured_at: string;
  error?: string;
}
async function db() {
  return new Promise<IDBDatabase>((resolve, reject) => {
    const open = indexedDB.open("uniride-offline", 1);
    open.onupgradeneeded = () =>
      open.result.createObjectStore("scans", { keyPath: "id" });
    open.onsuccess = () => resolve(open.result);
    open.onerror = () => reject(open.error);
  });
}
async function queued() {
  const store = await db();
  return new Promise<PendingScan[]>((resolve, reject) => {
    const req = store.transaction("scans").objectStore("scans").getAll();
    req.onsuccess = () => {
      resolve(req.result as PendingScan[]);
      store.close();
    };
    req.onerror = () => reject(req.error);
  });
}
async function change(scan: PendingScan, remove = false) {
  const store = await db();
  return new Promise<void>((resolve, reject) => {
    const tx = store.transaction("scans", "readwrite");
    if (remove) tx.objectStore("scans").delete(scan.id);
    else tx.objectStore("scans").put(scan);
    tx.oncomplete = () => {
      resolve();
      store.close();
    };
    tx.onerror = () => reject(tx.error);
  });
}
type Detector = {
  detect: (source: HTMLVideoElement) => Promise<{ rawValue: string }[]>;
};
type DetectorConstructor = new (options: { formats: string[] }) => Detector;
export default function DriverScannerModal({
  schedule,
  onClose,
  onSaved,
}: {
  schedule: Schedule;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [token, setToken] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [camera, setCamera] = useState(false);
  const [pending, setPending] = useState<PendingScan[]>([]);
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  function stop() {
    if (timer.current) clearInterval(timer.current);
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
    setCamera(false);
  }
  useEffect(() => {
    void queued()
      .then(setPending)
      .catch(() => setError("Offline storage is unavailable in this browser."));
    return () => {
      if (timer.current) clearInterval(timer.current);
      stream.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);
  async function submit(value = token) {
    if (!value.trim()) return;
    setBusy(true);
    setError("");
    setMessage("");
    stop();
    try {
      const result = await api<{ message: string }>(
        "/transit/attendance/check-in/",
        {
          method: "POST",
          body: JSON.stringify({
            qr_token: value.trim(),
            schedule_id: schedule.id,
          }),
        },
      );
      setMessage(result.message);
      setToken("");
      onSaved();
    } catch (e) {
      if (e instanceof ApiError && e.status === 0) {
        await change({
          id: crypto.randomUUID(),
          qr_token: value.trim(),
          schedule_id: schedule.id,
          captured_at: new Date().toISOString(),
        });
        setPending(await queued());
        setMessage(
          "Saved to the offline queue. Attendance is not yet recorded. Expired passes will need a fresh scan.",
        );
      } else setError(e instanceof Error ? e.message : "Verification failed.");
    } finally {
      setBusy(false);
    }
  }
  async function startCamera() {
    setError("");
    try {
      const ctor = (
        window as unknown as { BarcodeDetector?: DetectorConstructor }
      ).BarcodeDetector;
      const detector = ctor ? new ctor({ formats: ["qr_code"] }) : null;
      const canvas = document.createElement("canvas");
      const context = canvas.getContext("2d", { willReadFrequently: true });
      stream.current = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment" },
      });
      if (video.current) {
        video.current.srcObject = stream.current;
        await video.current.play();
      }
      setCamera(true);
      let decoding = false;
      timer.current = setInterval(async () => {
        if (!video.current || decoding) return;
        decoding = true;
        try {
          let value = "";
          if (detector) {
            value = (await detector.detect(video.current))[0]?.rawValue || "";
          } else if (context && video.current.videoWidth) {
            canvas.width = video.current.videoWidth;
            canvas.height = video.current.videoHeight;
            context.drawImage(video.current, 0, 0);
            const pixels = context.getImageData(
              0,
              0,
              canvas.width,
              canvas.height,
            );
            value =
              jsQR(pixels.data, pixels.width, pixels.height, {
                inversionAttempts: "attemptBoth",
              })?.data || "";
          }
          if (value) {
            setToken(value);
            stop();
            await submit(value);
          }
        } catch {
          setError("Could not decode the camera frame. Try the token input.");
        } finally {
          decoding = false;
        }
      }, 400);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Camera could not start.");
    }
  }
  async function sync() {
    setBusy(true);
    for (const scan of pending) {
      try {
        await api("/transit/passes/precheck/", {
          method: "POST",
          body: JSON.stringify({
            qr_token: scan.qr_token,
            schedule_id: scan.schedule_id,
          }),
        }).catch(() => null);
        await api("/transit/attendance/check-in/", {
          method: "POST",
          body: JSON.stringify({
            qr_token: scan.qr_token,
            schedule_id: scan.schedule_id,
            synced_from_offline: true,
          }),
        });
        await change(scan, true);
      } catch (e) {
        await change({
          ...scan,
          error: e instanceof Error ? e.message : "Sync failed.",
        });
      }
    }
    setPending(await queued());
    setBusy(false);
    onSaved();
  }
  return (
    <Dialog title="Boarding check-in" onClose={onClose}>
      <p>
        {schedule.bus_details.bus_number} • {schedule.route_name} •{" "}
        {schedule.shift_type.toLowerCase()}
      </p>
      <video
        className={camera ? "scanner-video" : "scanner-video hidden"}
        ref={video}
        muted
        playsInline
      />
      <div className="toolbar">
        <button className="secondary" onClick={camera ? stop : startCamera}>
          {camera ? "Stop camera" : "Open camera scanner"}
        </button>
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        <label>
          Student boarding token
          <textarea
            value={token}
            onChange={(e) => setToken(e.target.value)}
            required
            placeholder="Scan a QR code or paste the student's current token."
          />
        </label>
        <button className="primary" disabled={busy || !token.trim()}>
          {busy ? "Verifying…" : "Verify and record attendance"}
        </button>
      </form>
      {error && (
        <div className="notice error" role="alert">
          {error}
        </div>
      )}
      {message && (
        <div className="notice success" role="status">
          {message}
        </div>
      )}
      {pending.length > 0 && (
        <section className="offline-queue">
          <h3>Offline queue ({pending.length})</h3>
          <p className="small">
            These scans are pending server verification. The 30-second expiry
            remains enforced.
          </p>
          {pending.map((scan) => (
            <div key={scan.id}>
              <span>
                Trip {scan.schedule_id} •{" "}
                {new Date(scan.captured_at).toLocaleTimeString()}
              </span>
              {scan.error && <p className="small error-text">{scan.error}</p>}
              <button
                className="text-button"
                onClick={async () => {
                  await change(scan, true);
                  setPending(await queued());
                }}
              >
                Remove queued scan
              </button>
            </div>
          ))}
          <button className="secondary" onClick={sync} disabled={busy}>
            Retry pending scans
          </button>
        </section>
      )}
    </Dialog>
  );
}
