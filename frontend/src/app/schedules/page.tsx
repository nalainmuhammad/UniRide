"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { BusFront, ArrowRight, Search } from "lucide-react";
import { all, Schedule } from "@/lib/api";
import PublicHeader from "@/components/PublicHeader";
export default function Schedules() {
  const [trips, setTrips] = useState<Schedule[]>([]),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(true),
    [search, setSearch] = useState(""),
    [shift, setShift] = useState("");
  useEffect(() => {
    all<Schedule>("/transit/schedules/")
      .then((data) => setTrips(data.filter((t) => t.is_active)))
      .catch((e) => setError(e.message))
      .finally(() => setBusy(false));
  }, []);
  const shown = trips.filter(
    (t) =>
      (!shift || t.shift_type === shift) &&
      [t.route_name, t.route_code, t.bus_details.bus_number, t.operating_days]
        .join(" ")
        .toLowerCase()
        .includes(search.toLowerCase()),
  );
  return (
    <>
      <PublicHeader />
      <main className="schedule-page">
        <span className="eyebrow">YOUR EVERYDAY CONNECTION</span>
        <h1>A ride that fits your day.</h1>
        <p>
          Explore campus routes and their operating days. Sign in to reserve a
          seat.
        </p>
        <div className="schedule-filters">
          <div className="search-box">
            <Search size={18} />
            <input
              aria-label="Search schedules"
              placeholder="Search a route, bus, or day…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            aria-label="Filter by shift"
            value={shift}
            onChange={(e) => setShift(e.target.value)}
          >
            <option value="">All shifts</option>
            <option value="MORNING">Morning</option>
            <option value="EVENING">Evening</option>
          </select>
        </div>
        {error && (
          <div className="notice error" role="alert">
            {error}
          </div>
        )}
        {busy ? (
          <p className="empty-state">Loading schedules…</p>
        ) : (
          <>
            <p className="small">{shown.length} scheduled trips</p>
            <div className="schedule-grid">
              {shown.map((t) => (
                <article className="panel" key={t.id}>
                  <div className="panel-heading">
                    <span className="route-badge">{t.route_code}</span>
                    <span className="status-pill">
                      {t.shift_type.toLowerCase()}
                    </span>
                  </div>
                  <h2>{t.route_name}</h2>
                  <div className="schedule-time">
                    <strong>{t.departure_time.slice(0, 5)}</strong>
                    <ArrowRight />
                    <strong>{t.expected_arrival_time.slice(0, 5)}</strong>
                  </div>
                  <p>{t.operating_days}</p>
                  <p className="small">
                    {t.bus_details.bus_number} · {t.bus_details.capacity} seats
                    · Trip #{t.id}
                  </p>
                  <Link href="/login" className="text-button">
                    Plan this journey
                    <ArrowRight size={16} />
                  </Link>
                </article>
              ))}
            </div>
            {!shown.length && (
              <p className="empty-state">No schedules match your search.</p>
            )}
          </>
        )}
      </main>
    </>
  );
}
