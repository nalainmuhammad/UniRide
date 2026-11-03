"use client";
import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  BusFront,
  LayoutDashboard,
  Users,
  MapPin,
  CalendarDays,
  Ticket,
  ClipboardCheck,
  Radio,
  Bell,
  MessageSquare,
  BarChart3,
  LogOut,
  Menu,
  ArrowUpRight,
  Download,
  ShieldCheck,
  ArrowRight,
  RefreshCw,
  UserCircle,
  AlertTriangle,
  Route as RouteIcon,
} from "lucide-react";
import {
  api,
  all,
  fetchBuses,
  fetchRoutes,
  fetchStops,
  logout,
  session,
  socket,
  downloadReport,
  today,
  User,
  Role,
  Row,
  Json,
  Summary,
  Schedule,
  BusTelemetry,
  TransitRoute,
  TransitStop,
} from "@/lib/api";
import { resources, profileFields } from "@/lib/resources";
import RecordManager, {
  Dialog,
  MutationForm,
  Field,
  at,
  display,
} from "./RecordManager";
import StudentPassModal from "./StudentPassModal";
import SeatReservationModal from "./SeatReservationModal";
import DriverScannerModal from "./DriverScannerModal";
import FeedbackModal from "./FeedbackModal";
import BulkAttendanceModal from "./BulkAttendanceModal";
import AnalyticsPanel from "./AnalyticsPanel";
import { MotionNavigation } from "./Motion";
const LiveMap = dynamic(() => import("./LiveMap"), {
  ssr: false,
  loading: () => (
    <div className="map-canvas empty-state">Loading campus map…</div>
  ),
});
const adminNav = [
  ["overview", "Overview", LayoutDashboard],
  ["students", "Students", Users],
  ["drivers", "Drivers", UserCircle],
  ["buses", "Fleet", BusFront],
  ["routes", "Routes", RouteIcon],
  ["stops", "Stops", MapPin],
  ["route-stops", "Route stops", MapPin],
  ["schedules", "Schedules", CalendarDays],
  ["allocation", "Smart allocation", Ticket],
  ["attendance", "Attendance", ClipboardCheck],
  ["driver-attendance", "Driver shifts", ClipboardCheck],
  ["tracking", "Live map", Radio],
  ["analytics", "Analytics & labs", BarChart3],
  ["feedback", "Feedback", MessageSquare],
  ["notifications", "Announcements", Bell],
  ["incidents", "Incidents", AlertTriangle],
  ["reports", "Reports", Download],
] as const;
const studentNav = [
  ["overview", "My campus", LayoutDashboard],
  ["journeys", "Plan a journey", CalendarDays],
  ["bookings", "My reservations", Ticket],
  ["waitlist", "Waitlist", Ticket],
  ["tracking", "Live map", MapPin],
  ["attendance", "My attendance", ClipboardCheck],
  ["notifications", "Announcements", Bell],
  ["feedback", "My feedback", MessageSquare],
  ["profile", "My profile", UserCircle],
] as const;
const driverNav = [
  ["overview", "My shift", LayoutDashboard],
  ["journeys", "Trips & boarding", BusFront],
  ["tracking", "Location sharing", Radio],
  ["attendance", "Passenger log", ClipboardCheck],
  ["driver-attendance", "My shift history", CalendarDays],
  ["notifications", "Announcements", Bell],
  ["incidents", "Report an incident", AlertTriangle],
  ["profile", "My profile", UserCircle],
] as const;
export default function Workspace({ role }: { role: Role }) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [section, setCurrentSection] = useState("overview");
  function setSection(value: string) {
    setCurrentSection(value);
    if (window.location.hash !== `#${value}`)
      window.history.pushState(null, "", `#${value}`);
  }
  useEffect(() => {
    const allowed =
      role === "ADMIN" ? adminNav : role === "DRIVER" ? driverNav : studentNav;
    const restore = () => {
      const value = window.location.hash.slice(1);
      setCurrentSection(
        allowed.some(([id]) => id === value) ? value : "overview",
      );
    };
    restore();
    window.addEventListener("popstate", restore);
    window.addEventListener("hashchange", restore);
    return () => {
      window.removeEventListener("popstate", restore);
      window.removeEventListener("hashchange", restore);
    };
  }, [role]);
  const [mobile, setMobile] = useState(false);
  useEffect(() => {
    const dismiss = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMobile(false);
    };
    window.addEventListener("keydown", dismiss);
    return () => window.removeEventListener("keydown", dismiss);
  }, []);
  const [buses, setBuses] = useState<BusTelemetry[]>([]);
  const [routes, setRoutes] = useState<TransitRoute[]>([]);
  const [stops, setStops] = useState<TransitStop[]>([]);
  const [drivers, setDrivers] = useState<Row[]>([]);
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);
  const [passTrip, setPassTrip] = useState<number | null>(null);
  const [reservation, setReservation] = useState<Schedule | null>(null);
  const [scanner, setScanner] = useState<Schedule | null>(null);
  const [feedback, setFeedback] = useState(false);
  const [profile, setProfile] = useState<Row | null>(null);
  const [compose, setCompose] = useState(false);
  const [manual, setManual] = useState(false);
  const [bulk, setBulk] = useState<"students" | "drivers" | null>(null);
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [selectedTrip, setSelectedTrip] = useState("");
  const [gps, setGps] = useState<number | null>(null);
  const [connection, setConnection] = useState("Connecting");
  const [operationResult, setOperationResult] = useState<Record<
    string,
    Json
  > | null>(null);
  const [selectedRoute, setSelectedRoute] = useState("");
  const [reportKind, setReportKind] = useState("attendance");
  const [working, setWorking] = useState(false);
  const refresh = useCallback(() => setRevision((v) => v + 1), []);
  useEffect(() => {
    let active = true;
    if (!session()) {
      router.replace("/login");
      return;
    }
    async function load() {
      setError("");
      try {
        const current = await api<User>("/auth/profile/");
        if (current.role !== role) {
          router.replace("/dashboard/" + current.role.toLowerCase());
          return;
        }
        const [fleet, routeList, stopList, tripList, overview] =
          await Promise.all([
            fetchBuses(),
            fetchRoutes(),
            fetchStops(),
            all<Schedule>(
              "/transit/schedules/" + (role === "DRIVER" ? "?mine=true" : ""),
            ),
            api<Summary>("/analytics/dashboard-summary/"),
          ]);
        if (!active) return;
        setUser(current);
        setBuses(fleet);
        setRoutes(routeList);
        setStops(stopList);
        setSchedules(tripList.filter((s) => s.is_active));
        setSummary(overview);
        setSelectedTrip((value) => value || String(tripList[0]?.id || ""));
        setSelectedRoute((value) => value || String(routeList[0]?.id || ""));
        if (role === "ADMIN") {
          const staff = await all<Row>("/auth/users/?role=DRIVER");
          if (active) setDrivers(staff);
        }
      } catch (e) {
        if (active)
          setError(
            e instanceof Error ? e.message : "Could not load your workspace.",
          );
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [role, router, revision]);
  useEffect(() => {
    if (!user) return;
    let ws: WebSocket;
    try {
      ws = socket("/ws/telemetry/route/all/");
    } catch {
      setConnection("Polling");
      return;
    }
    ws.onopen = () => setConnection("Live connection");
    ws.onclose = () => setConnection("Polling fallback");
    ws.onerror = () => setConnection("Polling fallback");
    ws.onmessage = (e) => {
      try {
        const point = JSON.parse(e.data) as {
          type: string;
          bus_id: number;
          latitude: number;
          longitude: number;
          speed: number;
          timestamp: string;
          source: string;
        };
        if (point.type === "bus_location")
          setBuses((list) =>
            list.map((bus) =>
              bus.id === point.bus_id
                ? {
                    ...bus,
                    current_latitude: point.latitude,
                    current_longitude: point.longitude,
                    current_speed: point.speed,
                    telemetry_source: point.source,
                    last_telemetry_at: point.timestamp,
                  }
                : bus,
            ),
          );
      } catch {
        setConnection("Invalid telemetry received");
      }
    };
    const timer = setInterval(() => {
      void fetchBuses()
        .then(setBuses)
        .catch(() => setConnection("Offline"));
    }, 15000);
    return () => {
      clearInterval(timer);
      ws.close();
    };
  }, [user?.id]);
  useEffect(() => {
    if (!user) return;
    let ws: WebSocket;
    try {
      ws = socket("/ws/notifications/");
    } catch {
      return;
    }
    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data) as { title: string; message: string };
        setNotice(data.title + ": " + data.message);
      } catch {
        setNotice("A new announcement is available.");
      }
    };
    return () => ws.close();
  }, [user?.id]);
  useEffect(
    () => () => {
      if (gps !== null) navigator.geolocation.clearWatch(gps);
    },
    [gps],
  );
  const configs = useMemo(
    () => resources(buses, routes, stops, drivers),
    [buses, routes, stops, drivers],
  );
  const nav =
    role === "ADMIN" ? adminNav : role === "DRIVER" ? driverNav : studentNav;
  const heading = nav.find((n) => n[0] === section)?.[1] || "Your workspace";
  async function action(
    path: string,
    body: Record<string, Json> = {},
    message = "Changes saved.",
  ) {
    setWorking(true);
    setError("");
    try {
      await api(path, { method: "POST", body: JSON.stringify(body) });
      setNotice(message);
      refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Action failed.");
    } finally {
      setWorking(false);
    }
  }
  async function signout() {
    try {
      await logout();
    } catch {
      /* The local session is cleared even if the network is unavailable. */
    }
    router.replace("/login");
  }
  async function report(format: string) {
    setWorking(true);
    setError("");
    try {
      await downloadReport(reportKind, format, from, to);
      setNotice("Report downloaded.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Export failed.");
    } finally {
      setWorking(false);
    }
  }
  function shareLocation() {
    if (gps !== null) {
      navigator.geolocation.clearWatch(gps);
      setGps(null);
      setNotice("Location sharing stopped.");
      return;
    }
    const trip = schedules.find((s) => String(s.id) === selectedTrip);
    if (!trip) {
      setError("Select a scheduled trip first.");
      return;
    }
    let lastSent = 0;
    const watch = navigator.geolocation.watchPosition(
      (position) => {
        if (Date.now() - lastSent < 2000) return;
        lastSent = Date.now();
        void api("/transit/buses/" + trip.bus + "/update_telemetry/", {
          method: "POST",
          body: JSON.stringify({
            schedule_id: trip.id,
            latitude: position.coords.latitude,
            longitude: position.coords.longitude,
            speed: (position.coords.speed || 0) * 3.6,
          }),
        }).catch((e) => setError(e.message));
      },
      (e) => setError(e.message),
      { enableHighAccuracy: true, maximumAge: 2000 },
    );
    setGps(watch);
    setNotice("Location sharing is active while this page remains open.");
  }
  async function operation(kind: string) {
    setWorking(true);
    setError("");
    try {
      const result = await api<Record<string, Json>>(
        "/transit/" +
          (kind === "balance" ? "allocations/balance/" : "schedules/evolve/"),
        {
          method: "POST",
          body: JSON.stringify({ route_id: Number(selectedRoute) }),
        },
      );
      setOperationResult(result);
      refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Operation failed.");
    } finally {
      setWorking(false);
    }
  }
  if (loading && !user)
    return (
      <main className="loading-page">
        <BusFront size={36} />
        <h2>Opening your campus…</h2>
        <p>Connecting to your UniRide account.</p>
      </main>
    );
  if (!user)
    return (
      <main className="loading-page">
        <h2>Workspace unavailable</h2>
        <p role="alert">{error || "Please sign in again."}</p>
        <button className="primary" onClick={() => router.replace("/login")}>
          Go to sign in
        </button>
        <button className="secondary" onClick={refresh}>
          Retry
        </button>
      </main>
    );
  const fieldsProfile = profileFields(
    String(profile?.role || ""),
    buses,
    routes,
    stops,
  );
  const profileData = profile
    ? (at(
        profile,
        String(profile.role) === "STUDENT"
          ? "student_profile"
          : "driver_profile",
      ) as Row | undefined)
    : undefined;
  const ownTrips =
    role === "STUDENT"
      ? schedules.filter(
          (s) => s.route === user.student_profile?.assigned_route,
        )
      : schedules;
  const showJourney =
    section === "journeys" || (section === "overview" && role !== "ADMIN");
  const attendanceQuery =
    (from ? "&from=" + from : "") + (to ? "&to=" + to : "");
  return (
    <div className="workspace">
      <a className="skip-link" href="#workspace-main">
        Skip to workspace
      </a>
      <aside className={"sidebar " + (mobile ? "open" : "")}>
        <Link href="/" className="brand">
          <BusFront />
          UniRide<span>campus, connected.</span>
        </Link>
        <div className="workspace-label">
          {role === "ADMIN"
            ? "TRANSPORT OFFICE"
            : role === "DRIVER"
              ? "DRIVER WORKSPACE"
              : "STUDENT WORKSPACE"}
        </div>
        <MotionNavigation value={section} label="Workspace navigation">
          {nav.map(([id, label, Icon]) => (
            <Fragment key={id}>
              {role === "ADMIN" &&
                ["students", "attendance", "analytics"].includes(id) && (
                  <span className="nav-group-label">
                    {id === "students"
                      ? "MANAGE"
                      : id === "attendance"
                        ? "OPERATIONS"
                        : "INSIGHTS & SUPPORT"}
                  </span>
                )}
              <button
                key={id}
                className={section === id ? "active" : ""}
                aria-current={section === id ? "page" : undefined}
                onClick={() => {
                  setSection(id);
                  setMobile(false);
                  setError("");
                }}
              >
                <Icon size={18} />
                {label}
                {id === "incidents" &&
                  Boolean(summary?.counts.open_incidents) && (
                    <span className="nav-count">
                      {summary?.counts.open_incidents}
                    </span>
                  )}
              </button>
            </Fragment>
          ))}
        </MotionNavigation>
        <div className="sidebar-footer">
          <div className="avatar">{user.first_name.charAt(0) || "U"}</div>
          <div>
            <strong>
              {user.first_name} {user.last_name}
            </strong>
            <small>{role.toLowerCase()}</small>
          </div>
          <button aria-label="Sign out" onClick={signout}>
            <LogOut size={17} />
          </button>
        </div>
      </aside>
      {mobile && (
        <button
          className="sidebar-shade"
          aria-label="Close menu"
          onClick={() => setMobile(false)}
        />
      )}
      <div className="workspace-main">
        <header className="workspace-top">
          <div className="breadcrumb">
            <button
              className="icon-button mobile-toggle"
              onClick={() => setMobile(!mobile)}
              aria-label="Open navigation"
            >
              <Menu />
            </button>
            <span>Workspace</span>
            <span>/</span>
            <strong>{heading}</strong>
          </div>
          <div className="top-status">
            <span
              className={
                "connection-dot " + (connection === "Offline" ? "offline" : "")
              }
            />
            {connection}
            <button
              className="icon-button"
              aria-label="View announcements"
              onClick={() => setSection("notifications")}
            >
              <Bell size={18} />
            </button>
          </div>
        </header>
        <main className="workspace-content" id="workspace-main">
          <div
            className={
              "page-heading " + (section === "overview" ? "welcome" : "")
            }
          >
            <div>
              <span className="eyebrow">
                {new Intl.DateTimeFormat("en", {
                  timeZone: "Asia/Karachi",
                  weekday: "long",
                  month: "long",
                  day: "numeric",
                }).format(new Date())}
              </span>
              <h1>
                {section === "overview"
                  ? "Good to see you, " + user.first_name + "."
                  : heading}
              </h1>
              <p>
                {section === "overview"
                  ? "Here’s what’s happening across your campus today."
                  : "Everything you need to keep your campus moving."}
              </p>
            </div>
            <div className="toolbar">
              {role === "STUDENT" && (
                <button className="secondary" onClick={() => setFeedback(true)}>
                  <MessageSquare size={16} />
                  Share feedback
                </button>
              )}
              <button
                className="icon-button"
                aria-label="Refresh workspace"
                onClick={refresh}
              >
                <RefreshCw size={18} />
              </button>
            </div>
          </div>
          {error && (
            <div className="notice error" role="alert">
              {error}
              <button onClick={() => setError("")}>Dismiss</button>
            </div>
          )}
          {notice && (
            <div className="notice success" role="status">
              {notice}
              <button onClick={() => setNotice("")}>Dismiss</button>
            </div>
          )}
          {section === "overview" && summary && (
            <>
              <div className="stats-row">
                {(role === "ADMIN"
                  ? [
                      ["students", "Active students", Users],
                      ["buses", "Fleet vehicles", BusFront],
                      ["today_boardings", "Boardings today", Ticket],
                      ["attendance_rate", "Attendance rate", BarChart3],
                    ]
                  : role === "STUDENT"
                    ? [
                        ["active_bookings", "Active reservations", Ticket],
                        ["boardings", "Recorded journeys", BusFront],
                        ["attendance_rate", "Attendance rate", BarChart3],
                      ]
                    : [
                        ["today_boardings", "Passengers today", Ticket],
                        ["boardings", "Recorded boardings", ClipboardCheck],
                        ["attendance_rate", "Attendance rate", BarChart3],
                      ]
                ).map(([key, label, Icon]) => {
                  const MetricIcon = Icon as typeof BusFront;
                  return (
                    <article className="stat-card" key={String(key)}>
                      <div>
                        <span>{String(label)}</span>
                        <MetricIcon size={19} />
                      </div>
                      <strong>
                        {(summary.counts[String(key)] || 0).toLocaleString()}
                        {key === "attendance_rate" ? "%" : ""}
                      </strong>
                      <small>
                        {key === "today_boardings"
                          ? "Live records for today"
                          : key === "attendance_rate"
                            ? "Across recorded service trips"
                            : "Current records"}
                      </small>
                    </article>
                  );
                })}
              </div>
              <div className="overview-grid">
                <section className="panel attendance-chart">
                  <div className="panel-heading">
                    <div>
                      <span className="eyebrow">RIDERSHIP</span>
                      <h2>Ridership overview</h2>
                    </div>
                    <button
                      className="text-button"
                      onClick={() => setSection("attendance")}
                    >
                      View attendance
                      <ArrowUpRight size={16} />
                    </button>
                  </div>
                  <p className="small">
                    {summary.attendance.first_date || "No records yet"} —{" "}
                    {summary.attendance.last_date || "—"} · Boarded passengers
                    per day
                  </p>
                  <div
                    className="bar-chart"
                    role="img"
                    aria-label="Daily boarding counts"
                  >
                    {summary.daily.map((day) => (
                      <div
                        key={day.date}
                        className="bar-column"
                        title={
                          day.date +
                          ": " +
                          day.boarded +
                          " boarded, " +
                          day.absent +
                          " absent"
                        }
                      >
                        <span className="chart-value">
                          {day.boarded.toLocaleString()}
                        </span>
                        <div
                          style={{
                            height: Math.max(
                              3,
                              (day.boarded /
                                Math.max(
                                  1,
                                  ...summary.daily.map((d) => d.boarded),
                                )) *
                                130,
                            ),
                          }}
                        />
                        <small>{day.date.slice(-2)}</small>
                      </div>
                    ))}
                  </div>
                  {!summary.daily.length && (
                    <p className="empty-state">
                      Your first journey will appear here after boarding.
                    </p>
                  )}
                </section>
                <section className="journey-note">
                  <span className="eyebrow">CAMPUS, CONNECTED.</span>
                  <RouteIcon size={45} />
                  <h2>
                    Your next stop.
                    <br />A little closer.
                  </h2>
                  <p>
                    {role === "ADMIN"
                      ? "Manage routes, keep an eye on the fleet, and turn transport records into better decisions."
                      : "Check your schedule, keep your pass ready, and enjoy the ride."}
                  </p>
                  <button
                    onClick={() =>
                      setSection(role === "ADMIN" ? "tracking" : "journeys")
                    }
                  >
                    Explore your {role === "ADMIN" ? "fleet" : "journeys"}
                    <ArrowRight size={18} />
                  </button>
                </section>
              </div>
              {summary.dataset.synthetic_attendance > 0 && (
                <div className="dataset-note">
                  <ShieldCheck size={18} />
                  <span>
                    <strong>Demonstration data</strong> ·{" "}
                    {summary.dataset.synthetic_students.toLocaleString()}{" "}
                    synthetic students and{" "}
                    {summary.dataset.synthetic_attendance.toLocaleString()}{" "}
                    attendance records. New actions are saved separately as live
                    records.
                  </span>
                </div>
              )}
            </>
          )}
          {showJourney && (
            <section className="panel">
              <div className="panel-heading">
                <div>
                  <span className="eyebrow">
                    {role === "DRIVER"
                      ? "YOUR ASSIGNED TRIPS"
                      : "YOUR CAMPUS CONNECTION"}
                  </span>
                  <h2>
                    {role === "DRIVER"
                      ? "Ready for your next shift?"
                      : "Find your next ride."}
                  </h2>
                </div>
                <span className="count-pill">
                  {ownTrips.length} assigned trips
                </span>
              </div>
              {!ownTrips.length && (
                <div className="notice">
                  You have no route assignment yet. The transport office can
                  assign one from your profile.
                </div>
              )}
              <div className="journey-list">
                {(section === "overview"
                  ? ownTrips.slice(0, 4)
                  : role === "STUDENT"
                    ? schedules
                    : ownTrips
                ).map((trip) => (
                  <article className="journey-card" key={trip.id}>
                    <div className="route-badge">{trip.route_code}</div>
                    <div>
                      <h3>{trip.route_name}</h3>
                      <p>
                        {trip.bus_details.bus_number} ·{" "}
                        {trip.shift_type.toLowerCase()} · {trip.operating_days}
                      </p>
                      <span className="small">
                        Trip #{trip.id} · {trip.driver_name}
                      </span>
                    </div>
                    <div className="trip-time">
                      <strong>{trip.departure_time.slice(0, 5)}</strong>
                      <span>→ {trip.expected_arrival_time.slice(0, 5)}</span>
                    </div>
                    <div className="trip-actions">
                      {role === "STUDENT" ? (
                        <>
                          <button
                            className="secondary"
                            onClick={() => setPassTrip(trip.id)}
                          >
                            Boarding pass
                          </button>
                          <button
                            className="primary"
                            onClick={() => setReservation(trip)}
                          >
                            Reserve seat
                          </button>
                        </>
                      ) : (
                        <>
                          <button
                            className="secondary"
                            disabled={working}
                            onClick={() =>
                              action(
                                "/transit/driver-shift/",
                                { schedule_id: trip.id, action: "check_in" },
                                "Shift checked in.",
                              )
                            }
                          >
                            Start shift
                          </button>
                          <button
                            className="primary"
                            onClick={() => setScanner(trip)}
                          >
                            Scan passengers
                          </button>
                          <button
                            className="text-button"
                            disabled={working}
                            onClick={() =>
                              action(
                                "/transit/driver-shift/",
                                { schedule_id: trip.id, action: "check_out" },
                                "Shift ended.",
                              )
                            }
                          >
                            End shift
                          </button>
                        </>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            </section>
          )}
          {section === "tracking" && (
            <>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">FLEET POSITIONS</span>
                    <h2>See the journey unfold.</h2>
                  </div>
                  <span className="status-pill">{buses.length} vehicles</span>
                </div>
                <p className="small">
                  Gray markers show positions older than 30 seconds. Route lines
                  are schematic; they are not turn-by-turn road navigation.
                </p>
                {role === "DRIVER" && (
                  <div className="toolbar">
                    <label>
                      Share location for
                      <select
                        value={selectedTrip}
                        onChange={(e) => setSelectedTrip(e.target.value)}
                        disabled={gps !== null}
                      >
                        {schedules.map((s) => (
                          <option key={s.id} value={s.id}>
                            {s.bus_details.bus_number} · {s.shift_type} ·{" "}
                            {s.route_code}
                          </option>
                        ))}
                      </select>
                    </label>
                    <button className="primary" onClick={shareLocation}>
                      {gps === null ? "Start location sharing" : "Stop sharing"}
                    </button>
                  </div>
                )}
                <LiveMap buses={buses} routes={routes} stops={stops} />
              </section>
              <RoutePlanner stops={stops} />
            </>
          )}
          {section === "analytics" && <AnalyticsPanel routes={routes} />}
          {section === "allocation" && (
            <section className="panel">
              <span className="eyebrow">DSA WORKSPACE</span>
              <h2>Turn capacity into a plan.</h2>
              <p>
                Balance unassigned students on a route using the AVL allocator,
                or explore a genetic stop-order candidate.
              </p>
              <label>
                Route
                <select
                  value={selectedRoute}
                  onChange={(e) => setSelectedRoute(e.target.value)}
                >
                  {routes.map((route) => (
                    <option value={route.id} key={route.id}>
                      {route.code} · {route.name}
                    </option>
                  ))}
                </select>
              </label>
              <div className="toolbar">
                <button
                  className="primary"
                  disabled={working}
                  onClick={() => operation("balance")}
                >
                  Allocate unassigned students
                </button>
                <button
                  className="secondary"
                  disabled={working}
                  onClick={() => operation("evolve")}
                >
                  Optimize stop order
                </button>
              </div>
              {operationResult && (
                <div className="data-properties">
                  {Object.entries(operationResult).map(([key, value]) => (
                    <div key={key}>
                      <span>{key.replaceAll("_", " ")}</span>
                      <code>{display(value)}</code>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}
          {section === "reports" && (
            <section className="panel">
              <span className="eyebrow">EXPORT CENTER</span>
              <h2>Take your records with you.</h2>
              <p>
                CSV and Excel include the full selection. PDF provides a
                printable summary.
              </p>
              <div className="form-grid">
                <label>
                  Report
                  <select
                    value={reportKind}
                    onChange={(e) => setReportKind(e.target.value)}
                  >
                    {[
                      "attendance",
                      "driver_attendance",
                      "students",
                      "drivers",
                      "fleet",
                    ].map((k) => (
                      <option key={k}>{k}</option>
                    ))}
                  </select>
                </label>
                <label>
                  From
                  <input
                    type="date"
                    value={from}
                    onChange={(e) => setFrom(e.target.value)}
                  />
                </label>
                <label>
                  To
                  <input
                    type="date"
                    value={to}
                    onChange={(e) => setTo(e.target.value)}
                  />
                </label>
              </div>
              <div className="toolbar">
                {["csv", "xlsx", "pdf"].map((format) => (
                  <button
                    className="primary"
                    disabled={working}
                    key={format}
                    onClick={() => report(format)}
                  >
                    <Download size={16} />
                    {format.toUpperCase()}
                  </button>
                ))}
              </div>
            </section>
          )}
          {section === "profile" && (
            <section className="panel">
              <span className="eyebrow">YOUR DETAILS</span>
              <h2>Make yourself at home.</h2>
              <MutationForm
                path="/auth/profile/"
                method="PATCH"
                row={user as unknown as Row}
                fields={[
                  { name: "first_name", label: "First name" },
                  { name: "last_name", label: "Last name" },
                  { name: "email", label: "Email", type: "email" },
                  { name: "phone", label: "Phone", required: false },
                  ...(role === "STUDENT"
                    ? [
                        {
                          name: "student_profile.address",
                          label: "Address",
                          required: false,
                        },
                        {
                          name: "student_profile.emergency_contact",
                          label: "Emergency contact",
                          required: false,
                        },
                      ]
                    : []),
                ]}
                onSaved={() => {
                  setNotice("Profile updated.");
                  refresh();
                }}
              />
              {user.student_profile && (
                <div className="data-properties">
                  {Object.entries(user.student_profile)
                    .filter(([key]) =>
                      [
                        "roll_number",
                        "department",
                        "semester",
                        "route_name",
                        "bus_number",
                        "bus_pass_active",
                      ].includes(key),
                    )
                    .map(([key, value]) => (
                      <div key={key}>
                        <span>{key.replaceAll("_", " ")}</span>
                        <strong>{String(value)}</strong>
                      </div>
                    ))}
                </div>
              )}
            </section>
          )}
          {configs[section] && (
            <>
              {section === "driver-attendance" && role === "ADMIN" && (
                <div className="toolbar section-action">
                  <button
                    className="primary"
                    onClick={() => setBulk("drivers")}
                  >
                    Mark driver attendance
                  </button>
                  <button
                    className="secondary"
                    onClick={() =>
                      void downloadReport("driver_attendance", "xlsx").catch(
                        (e) => setError(e.message),
                      )
                    }
                  >
                    Export shifts
                  </button>
                </div>
              )}
              {section === "attendance" && (
                <div className="filter-bar">
                  <label>
                    From
                    <input
                      type="date"
                      value={from}
                      onChange={(e) => setFrom(e.target.value)}
                    />
                  </label>
                  <label>
                    To
                    <input
                      type="date"
                      value={to}
                      onChange={(e) => setTo(e.target.value)}
                    />
                  </label>
                  <button
                    className="secondary"
                    disabled={working}
                    onClick={() => {
                      setReportKind("attendance");
                      void downloadReport("attendance", "csv", from, to).catch(
                        (e) => setError(e.message),
                      );
                    }}
                  >
                    <Download size={16} />
                    Export CSV
                  </button>
                  {role === "ADMIN" && (
                    <>
                      <button
                        className="primary"
                        onClick={() => setBulk("students")}
                      >
                        Mark trip attendance
                      </button>
                      <button
                        className="secondary"
                        onClick={() => setManual(true)}
                      >
                        Individual correction
                      </button>
                    </>
                  )}
                </div>
              )}
              {section === "notifications" && (
                <button
                  className="secondary section-action"
                  onClick={() =>
                    action(
                      "/auth/notifications/read-all/",
                      {},
                      "Announcements marked as read.",
                    )
                  }
                >
                  Mark all read
                </button>
              )}
              {section === "notifications" && role === "ADMIN" && (
                <button
                  className="primary section-action"
                  onClick={() => setCompose(true)}
                >
                  Publish announcement
                </button>
              )}
              {section === "incidents" && role === "DRIVER" && (
                <section className="panel">
                  <h2>Request transport assistance</h2>
                  <MutationForm
                    path="/auth/incidents/"
                    fields={[
                      {
                        name: "bus",
                        label: "Assigned bus",
                        type: "select",
                        options: schedules
                          .map((s) => ({
                            value: String(s.bus),
                            label: s.bus_details.bus_number,
                          }))
                          .filter(
                            (s, i, a) =>
                              a.findIndex((v) => v.value === s.value) === i,
                          ),
                      },
                      {
                        name: "alert_type",
                        label: "Incident type",
                        type: "select",
                        options: [
                          "BREAKDOWN",
                          "ACCIDENT",
                          "MEDICAL",
                          "SECURITY",
                          "OTHER",
                        ].map((value) => ({ value, label: value })),
                      },
                      {
                        name: "severity",
                        label: "Severity",
                        type: "select",
                        options: ["LOW", "MEDIUM", "CRITICAL"].map((value) => ({
                          value,
                          label: value,
                        })),
                      },
                      {
                        name: "description",
                        label: "What happened?",
                        type: "textarea",
                      },
                    ]}
                    onSaved={() => {
                      setNotice("Incident sent to the transport office.");
                      refresh();
                    }}
                  />
                </section>
              )}
              <RecordManager
                key={section + "-" + revision}
                config={
                  role === "ADMIN"
                    ? configs[section]
                    : { ...configs[section], fields: undefined, archive: false }
                }
                extraQuery={section === "attendance" ? attendanceQuery : ""}
                onChange={refresh}
                onProfile={configs[section].profile ? setProfile : undefined}
                actions={(row, reload) => (
                  <>
                    {section === "bookings" && row.status === "CONFIRMED" && (
                      <button
                        className="text-button"
                        disabled={working}
                        onClick={() =>
                          action(
                            "/transit/bookings/" + row.id + "/cancel/",
                            {},
                            "Reservation cancelled; waitlist processed.",
                          )
                        }
                      >
                        Cancel
                      </button>
                    )}
                    {section === "waitlist" && (
                      <button
                        className="text-button"
                        disabled={working}
                        onClick={() =>
                          action(
                            "/transit/waitlist/" + row.id + "/leave/",
                            {},
                            "Removed from waitlist.",
                          )
                        }
                      >
                        Leave
                      </button>
                    )}
                    {section === "notifications" && !row.is_read && (
                      <button
                        className="text-button"
                        onClick={async () => {
                          try {
                            await api(
                              "/auth/notifications/" + row.id + "/read/",
                              { method: "POST" },
                            );
                            reload();
                          } catch (e) {
                            setError(
                              e instanceof Error
                                ? e.message
                                : "Could not mark read.",
                            );
                          }
                        }}
                      >
                        Mark read
                      </button>
                    )}
                    {section === "incidents" &&
                      role === "ADMIN" &&
                      !row.is_resolved && (
                        <button
                          className="text-button"
                          onClick={async () => {
                            try {
                              await api(
                                "/auth/incidents/" + row.id + "/resolve/",
                                { method: "PATCH", body: "{}" },
                              );
                              reload();
                            } catch (e) {
                              setError(
                                e instanceof Error
                                  ? e.message
                                  : "Could not resolve incident.",
                              );
                            }
                          }}
                        >
                          Resolve
                        </button>
                      )}
                  </>
                )}
              />
            </>
          )}
          <footer className="workspace-footer">
            <span>UniRide · Campus transport, thoughtfully connected.</span>
            <Link href="/">
              Back to campus home <ArrowUpRight size={13} />
            </Link>
          </footer>
        </main>
      </div>
      {bulk && (
        <BulkAttendanceModal
          schedules={schedules}
          drivers={bulk === "drivers"}
          onClose={() => setBulk(null)}
          onSaved={refresh}
        />
      )}
      {passTrip !== null && (
        <StudentPassModal
          scheduleId={passTrip}
          onClose={() => setPassTrip(null)}
        />
      )}
      {reservation && (
        <SeatReservationModal
          schedule={reservation}
          onClose={() => setReservation(null)}
          onSaved={refresh}
        />
      )}
      {scanner && (
        <DriverScannerModal
          schedule={scanner}
          onClose={() => setScanner(null)}
          onSaved={refresh}
        />
      )}
      {feedback && (
        <FeedbackModal
          onClose={() => setFeedback(false)}
          onSaved={() => {
            setNotice("Thank you. Your feedback was saved.");
            refresh();
          }}
        />
      )}
      {profile && (
        <Dialog title="Transport profile" onClose={() => setProfile(null)}>
          <MutationForm
            fields={fieldsProfile}
            row={profileData}
            path={"/auth/users/" + profile.id + "/profile/"}
            method="PATCH"
            onSaved={() => {
              setProfile(null);
              refresh();
            }}
          />
        </Dialog>
      )}
      {compose && (
        <Dialog title="Publish announcement" onClose={() => setCompose(false)}>
          <MutationForm
            path="/auth/notifications/"
            fields={[
              { name: "title", label: "Title" },
              { name: "message", label: "Message", type: "textarea" },
              {
                name: "target_role",
                label: "Audience",
                type: "select",
                options: ["ALL", "STUDENT", "DRIVER", "ADMIN"].map((value) => ({
                  value,
                  label: value,
                })),
              },
              {
                name: "is_emergency_broadcast",
                label: "Emergency announcement",
                type: "checkbox",
                default: false,
              },
            ]}
            onSaved={() => {
              setCompose(false);
              setNotice("Announcement published.");
              refresh();
            }}
          />
        </Dialog>
      )}
      {manual && (
        <Dialog
          title="Record manual attendance"
          onClose={() => setManual(false)}
        >
          <p className="small">
            Use the student account ID from the student directory. Manual
            changes are marked with your administrator account.
          </p>
          <MutationForm
            path="/transit/attendance/manual/"
            fields={[
              {
                name: "student_id",
                label: "Student account ID",
                type: "number",
              },
              {
                name: "schedule_id",
                label: "Scheduled trip",
                type: "select",
                options: schedules.map((s) => ({
                  value: String(s.id),
                  label: s.bus_details.bus_number + " · " + s.shift_type,
                })),
              },
              {
                name: "date",
                label: "Service date",
                type: "date",
                default: today(),
              },
              {
                name: "status",
                label: "Attendance status",
                type: "select",
                options: ["PRESENT", "LATE", "ABSENT", "CANCELLED"].map(
                  (value) => ({ value, label: value }),
                ),
              },
            ]}
            onSaved={() => {
              setManual(false);
              refresh();
            }}
          />
        </Dialog>
      )}
    </div>
  );
}
function RoutePlanner({ stops }: { stops: TransitStop[] }) {
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [result, setResult] = useState<{
    path: number[];
    found: boolean;
    totalDistanceKm: number;
    estimatedMinutes: number;
    fallbackUsed: boolean;
  } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function plan() {
    setBusy(true);
    setError("");
    try {
      setResult(
        await api("/transit/routes/optimize/", {
          method: "POST",
          body: JSON.stringify({
            start_stop_id: Number(start),
            goal_stop_id: Number(end),
          }),
        }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Route unavailable.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="panel">
      <h2>Find a connection</h2>
      <div className="form-grid">
        <label>
          From
          <select value={start} onChange={(e) => setStart(e.target.value)}>
            <option value="">Choose a stop</option>
            {stops.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          To
          <select value={end} onChange={(e) => setEnd(e.target.value)}>
            <option value="">Choose a stop</option>
            {stops.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>
      </div>
      <button
        className="primary"
        disabled={busy || !start || !end}
        onClick={plan}
      >
        {busy ? "Finding connection…" : "Find shortest connection"}
      </button>
      {error && <p className="notice error">{error}</p>}
      {result && (
        <div className="notice">
          {result.found ? (
            <>
              <strong>
                {result.totalDistanceKm} km · Estimated{" "}
                {result.estimatedMinutes} min
              </strong>
              <p>
                {result.path
                  .map((id) => stops.find((s) => s.id === id)?.name || id)
                  .join(" → ")}
              </p>
              <span className="small">
                {result.fallbackUsed
                  ? "Computed with the local fallback"
                  : "Computed by the C# graph engine"}
                . Schematic network distances; check your scheduled trip.
              </span>
            </>
          ) : (
            "No connection exists between these stops."
          )}
        </div>
      )}
    </section>
  );
}
