"use client";
import { useEffect, useState } from "react";
import { api, formatScheduleTime, Schedule, today } from "@/lib/api";
import { Dialog } from "./RecordManager";
export default function SeatReservationModal({
  schedule,
  onClose,
  onSaved,
}: {
  schedule: Schedule;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [day, setDay] = useState(today());
  const [seats, setSeats] = useState<{
    capacity: number;
    booked_seats: number[];
    available: number;
  } | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  useEffect(() => {
    setSeats(null);
    setSelected(null);
    setError("");
    api<{ capacity: number; booked_seats: number[]; available: number }>(
      "/transit/schedules/" + schedule.id + "/seats/?date=" + day,
    )
      .then(setSeats)
      .catch((e) => setError(e.message));
  }, [schedule.id, day]);
  async function reserve() {
    setBusy(true);
    setError("");
    try {
      const result = await api<{ message: string }>("/transit/seats/reserve/", {
        method: "POST",
        body: JSON.stringify({
          schedule_id: schedule.id,
          booking_date: day,
          preferred_seat: selected,
        }),
      });
      setSuccess(result.message);
      onSaved();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Reservation failed.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog title="Choose your seat" onClose={onClose}>
      <p>
        {schedule.route_name} • {schedule.shift_type.toLowerCase()} •{" "}
        {formatScheduleTime(
          schedule.departure_time_raw,
          schedule.departure_time,
        )}
      </p>
      <label>
        Travel date
        <input
          type="date"
          value={day}
          min={today()}
          onChange={(e) => setDay(e.target.value)}
        />
      </label>
      {error && (
        <div className="notice error" role="alert">
          {error}
        </div>
      )}
      {success ? (
        <div className="notice success" role="status">
          {success}
        </div>
      ) : (
        <>
          {seats ? (
            <>
              <p className="small">
                {seats.available} available of {seats.capacity} seats
              </p>
              <div className="seat-grid">
                {Array.from(
                  { length: seats.capacity },
                  (_, index) => index + 1,
                ).map((seat) => (
                  <button
                    key={seat}
                    disabled={seats.booked_seats.includes(seat)}
                    aria-pressed={selected === seat}
                    className={selected === seat ? "selected" : ""}
                    onClick={() => setSelected(seat)}
                  >
                    {seat}
                  </button>
                ))}
              </div>
              <button
                className="primary full"
                disabled={busy}
                onClick={reserve}
              >
                {busy
                  ? "Saving…"
                  : seats.available === 0
                    ? "Join trip waitlist"
                    : selected
                      ? "Reserve seat " + selected
                      : "Assign an available seat"}
              </button>
            </>
          ) : (
            <p>Checking seats…</p>
          )}
        </>
      )}
    </Dialog>
  );
}
