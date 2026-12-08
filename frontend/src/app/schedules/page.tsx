"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { BusFront, ArrowRight, Search } from "lucide-react";
import {
  all,
  autocompleteStopsDetailed,
  fetchRoutes,
  formatScheduleTime,
  Schedule,
  TransitRoute,
} from "@/lib/api";
import PublicHeader from "@/components/PublicHeader";
export default function Schedules() {
  const [trips, setTrips] = useState<Schedule[]>([]),
    [routesById, setRoutesById] = useState<Record<number, TransitRoute>>({}),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(true),
    [search, setSearch] = useState(""),
    [shift, setShift] = useState(""),
    [suggestions, setSuggestions] = useState<string[]>([]),
    [isFuzzy, setIsFuzzy] = useState(false);
  useEffect(() => {
    Promise.all([all<Schedule>("/transit/schedules/"), fetchRoutes()])
      .then(([schedData, routeData]) => {
        setTrips(schedData.filter((t) => t.is_active));
        setRoutesById(Object.fromEntries(routeData.map((r) => [r.id, r])));
      })
      .catch((e) => setError(e.message))
      .finally(() => setBusy(false));
  }, []);
  useEffect(() => {
    const q = search.trim();
    if (!q) {
      setSuggestions([]);
      setIsFuzzy(false);
      return;
    }
    const timer = setTimeout(() => {
      void autocompleteStopsDetailed(q)
        .then((res) => {
          setSuggestions(res.suggestions);
          setIsFuzzy(res.isFuzzyMatch);
        })
        .catch(() => setSuggestions([]));
    }, 200);
    return () => clearTimeout(timer);
  }, [search]);
  const shown = trips.filter((t) => {
    const r = routesById[t.route];
    const stopText = r?.route_stops?.map((rs) => rs.raw_stop_name || rs.stop.name).join(" ") || "";
    return (
      (!shift || t.shift_type === shift) &&
      [
        t.route_name,
        t.route_code,
        t.bus_details.bus_number,
        t.operating_days,
        r?.origin || "",
        r?.destination || "",
        stopText,
      ]
        .join(" ")
        .toLowerCase()
        .includes(search.toLowerCase())
    );
  });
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
            <option value="AFTERNOON">Afternoon</option>
          </select>
        </div>
        {suggestions.length > 0 && (
          <div className="notice" style={{ marginBottom: 16 }}>
            <span className="small">
              {isFuzzy ? "Did you mean stop: " : "Matching stops: "}
            </span>
            {suggestions.map((name) => (
              <button
                key={name}
                type="button"
                className="text-button"
                onClick={() => setSearch(name.split(" ")[0])}
              >
                {name}
              </button>
            ))}
          </div>
        )}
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
                    <strong>
                      {formatScheduleTime(t.departure_time_raw, t.departure_time)}
                    </strong>
                    <ArrowRight />
                    <strong>
                      {formatScheduleTime(
                        t.expected_arrival_time_raw,
                        t.expected_arrival_time,
                      )}
                    </strong>
                  </div>
                  {t.total_duration_raw && (
                    <p className="small">Published total: {t.total_duration_raw}</p>
                  )}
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
