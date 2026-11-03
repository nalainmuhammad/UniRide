"use client";
import { useEffect, useState } from "react";
import { api, Schedule, today } from "@/lib/api";
import { Dialog } from "./RecordManager";
interface Student {
  id: number;
  name: string;
  roll_number: string;
  status: string;
}
export default function BulkAttendanceModal({
  schedules,
  drivers = false,
  onClose,
  onSaved,
}: {
  schedules: Schedule[];
  drivers?: boolean;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [trip, setTrip] = useState(String(schedules[0]?.id || "")),
    [date, setDate] = useState(today()),
    [students, setStudents] = useState<Student[]>([]),
    [changes, setChanges] = useState<Record<string, string>>({}),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  useEffect(() => {
    setChanges({});
    if (drivers || !trip) return;
    const abort = new AbortController();
    setBusy(true);
    api<{ students: Student[] }>(
      "/transit/attendance/roster/?schedule_id=" + trip + "&date=" + date,
      { signal: abort.signal },
    )
      .then((r) => setStudents(r.students))
      .catch((e) => {
        if (!abort.signal.aborted) setError(e.message);
      })
      .finally(() => {
        if (!abort.signal.aborted) setBusy(false);
      });
    return () => abort.abort();
  }, [trip, date, drivers]);
  const rows = drivers
    ? schedules.map((s) => ({
        id: s.id,
        name: s.driver_name,
        roll_number: s.bus_details.bus_number + " · " + s.shift_type,
        status: "",
      }))
    : students;
  async function submit() {
    setBusy(true);
    setError("");
    try {
      const records = Object.entries(changes)
        .filter(([, status]) => status)
        .map(([id, status]) =>
          drivers
            ? { schedule_id: Number(id), status }
            : { student_id: Number(id), status },
        );
      await api(
        drivers
          ? "/transit/driver-attendance/bulk/"
          : "/transit/attendance/bulk/",
        {
          method: "POST",
          body: JSON.stringify({
            date,
            ...(!drivers ? { schedule_id: Number(trip) } : {}),
            records,
          }),
        },
      );
      onSaved();
      onClose();
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Attendance could not be saved.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog
      title={drivers ? "Mark driver attendance" : "Mark trip attendance"}
      onClose={onClose}
    >
      <p className="small">
        Select changes and save them together. Every manual change records your
        administrator account. Blank selections are left unchanged.
      </p>
      <div className="form-grid">
        <label>
          Service date
          <input
            type="date"
            max={today()}
            value={date}
            onChange={(e) => setDate(e.target.value)}
          />
        </label>
        {!drivers && (
          <label>
            Trip
            <select value={trip} onChange={(e) => setTrip(e.target.value)}>
              {schedules.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.bus_details.bus_number} · {s.shift_type} · {s.route_code}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      {error && (
        <div className="notice error" role="alert">
          {error}
        </div>
      )}
      <div className="toolbar">
        <button
          className="secondary"
          onClick={() =>
            setChanges(Object.fromEntries(rows.map((r) => [r.id, "PRESENT"])))
          }
        >
          Select all present
        </button>
        <button className="text-button" onClick={() => setChanges({})}>
          Clear selection
        </button>
      </div>
      <div className="table-scroll" style={{ maxHeight: 370 }}>
        <table>
          <thead>
            <tr>
              <th>{drivers ? "Driver / trip" : "Student"}</th>
              <th>Recorded</th>
              <th>New status</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <td>
                  <strong>{row.name}</strong>
                  <br />
                  {row.roll_number}
                </td>
                <td>{row.status || "—"}</td>
                <td>
                  <select
                    aria-label={
                      "Attendance for " + row.name + " " + row.roll_number
                    }
                    value={changes[row.id] || ""}
                    onChange={(e) =>
                      setChanges({ ...changes, [row.id]: e.target.value })
                    }
                  >
                    <option value="">Unchanged</option>
                    {[
                      "PRESENT",
                      "LATE",
                      "ABSENT",
                      drivers ? "LEAVE" : "CANCELLED",
                    ].map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!rows.length && (
          <p className="empty-state">
            No assigned students or confirmed reservations for this trip.
          </p>
        )}
      </div>
      <button
        className="primary"
        disabled={busy || !Object.values(changes).some(Boolean)}
        onClick={submit}
      >
        {busy
          ? "Saving…"
          : "Save " +
            Object.values(changes).filter(Boolean).length +
            " changes"}
      </button>
    </Dialog>
  );
}
