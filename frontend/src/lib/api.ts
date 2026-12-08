/** Authenticated API client. Failed writes always surface as errors. */
export const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "/api/v1").replace(
  /\/$/,
  "",
);
export type Role = "STUDENT" | "DRIVER" | "ADMIN";
export type Json =
  | string
  | number
  | boolean
  | null
  | Json[]
  | { [key: string]: Json };
export interface Row {
  id: number;
  [key: string]: Json;
}
export interface Page<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: Role;
  phone: string;
  student_profile?: {
    roll_number: string;
    assigned_route: number | null;
    assigned_bus: number | null;
    default_stop: number | null;
    bus_pass_active: boolean;
    department: string;
    semester: number;
    address: string;
    emergency_contact: string;
    route_name: string;
    bus_number: string;
  };
  driver_profile?: { assigned_bus: number | null; license_number: string };
}
export interface BusTelemetry {
  is_active: boolean;
  telemetry_source?: string | null;
  id: number;
  bus_number: string;
  registration_plate: string;
  capacity: number;
  current_occupancy: number;
  available_seats: number;
  model_name: string;
  status: "INACTIVE" | "EN_ROUTE" | "DELAYED" | "MAINTENANCE";
  current_latitude: number | null;
  current_longitude: number | null;
  current_speed: number;
  last_telemetry_at: string;
}
export interface TransitStop {
  id: number;
  name: string;
  code: string;
  latitude: number | null;
  longitude: number | null;
  address: string;
  is_blank_label?: boolean;
  is_active: boolean;
}
export interface TransitRoute {
  is_active: boolean;
  id: number;
  name: string;
  code: string;
  route_number?: string;
  sort_order?: number;
  origin: string;
  destination: string;
  morning_total_duration_raw?: string;
  afternoon_total_duration_raw?: string;
  total_distance_km: number | null;
  estimated_duration_min: number | null;
  polyline_coordinates: [number, number][];
  route_stops?: {
    id: number;
    shift_direction?: string;
    sequence_order: number;
    raw_stop_name?: string;
    scheduled_time_raw?: string;
    scheduled_time?: string | null;
    interval_raw?: string;
    interval_minutes?: number | null;
    distance_from_start_km: number | null;
    estimated_minutes_from_start: number | null;
    stop: TransitStop;
  }[];
}
export interface Schedule {
  id: number;
  bus: number;
  route: number;
  driver: number;
  route_name: string;
  route_code: string;
  driver_name: string;
  bus_details: BusTelemetry;
  shift_type: string;
  departure_time: string | null;
  expected_arrival_time: string | null;
  departure_time_raw?: string;
  expected_arrival_time_raw?: string;
  total_duration_raw?: string;
  operating_days: string;
  is_active: boolean;
}
export interface Summary {
  counts: Record<string, number>;
  attendance: {
    total: number;
    boarded: number;
    absent: number;
    late: number;
    first_date: string | null;
    last_date: string | null;
  };
  daily: { date: string; boarded: number; absent: number }[];
  dataset: {
    synthetic_students: number;
    synthetic_attendance: number;
    calendar_days: number;
    label: string;
  };
  recent_feedback: {
    rating: number;
    comment: string;
    sentiment_label: string;
  }[];
}
export interface Pass {
  token: string;
  expires_at: string;
  qr_image: string;
  student_name: string;
  roll_number: string;
  schedule_id: number;
}
export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}
const tokenKey = "uniride.session";
interface Session {
  access: string;
  refresh: string;
  user: User;
}
export function session(): Session | null {
  if (typeof window === "undefined") return null;
  try {
    return JSON.parse(
      sessionStorage.getItem(tokenKey) || "null",
    ) as Session | null;
  } catch {
    return null;
  }
}
export function saveSession(value: Session) {
  sessionStorage.setItem(tokenKey, JSON.stringify(value));
}
let refreshing: Promise<boolean> | null = null;
async function refreshSession() {
  const current = session();
  if (!current) return false;
  try {
    const response = await fetch(API_BASE + "/auth/refresh/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh: current.refresh }),
    });
    if (!response.ok) return false;
    const data = (await response.json()) as {
      access: string;
      refresh?: string;
    };
    saveSession({
      ...current,
      access: data.access,
      refresh: data.refresh || current.refresh,
    });
    return true;
  } catch {
    return false;
  }
}
export async function api<T>(
  path: string,
  options: RequestInit = {},
  retry = true,
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body) headers.set("Content-Type", "application/json");
  const access = session()?.access;
  if (access) headers.set("Authorization", "Bearer " + access);
  let response: Response;
  try {
    response = await fetch(API_BASE + path, {
      ...options,
      headers,
      cache: "no-store",
      signal: options.signal || AbortSignal.timeout(60000),
    });
  } catch {
    throw new ApiError(
      "Cannot reach UniRide. Check your connection and try again.",
      0,
    );
  }
  if (
    response.status === 401 &&
    retry &&
    session() &&
    !path.startsWith("/auth/login/")
  ) {
    if (!refreshing)
      refreshing = refreshSession().finally(() => {
        refreshing = null;
      });
    if (await refreshing) return api<T>(path, options, false);
    sessionStorage.removeItem(tokenKey);
  }
  if (!response.ok) {
    const error = (await response.json().catch(() => ({}))) as {
      detail?: string;
      title?: string;
    };
    throw new ApiError(
      error.detail || error.title || "The request could not be completed.",
      response.status,
    );
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
export async function all<T>(path: string): Promise<T[]> {
  const result: T[] = [];
  let page = 1;
  for (;;) {
    const data = await api<Page<T>>(
      path + (path.includes("?") ? "&" : "?") + "page_size=200&page=" + page,
    );
    result.push(...data.results);
    if (!data.next) return result;
    page++;
  }
}
export async function login(username: string, password: string) {
  const value = await api<Session>("/auth/login/", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
  saveSession(value);
  return value.user;
}
export async function logout() {
  try {
    await api("/auth/logout/", {
      method: "POST",
      body: JSON.stringify({ refresh: session()?.refresh }),
    });
  } finally {
    sessionStorage.removeItem(tokenKey);
  }
}
export const fetchBuses = () => all<BusTelemetry>("/transit/buses/");
export const fetchStops = () => all<TransitStop>("/transit/stops/");
export const fetchRoutes = () => all<TransitRoute>("/transit/routes/");
export async function autocompleteStopsDetailed(query: string) {
  return api<{
    suggestions: string[];
    isFuzzyMatch: boolean;
    algorithmUsed?: string;
    fallbackUsed?: boolean;
  }>("/transit/autocomplete-stops/?q=" + encodeURIComponent(query));
}
export function formatScheduleTime(
  raw?: string | null,
  isoTime?: string | null,
) {
  return raw || (isoTime ? isoTime.slice(0, 5) : "—");
}
export function today() {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Karachi",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date());
}
export function socket(path: string) {
  const base =
    process.env.NEXT_PUBLIC_WS_URL ||
    (typeof window !== "undefined"
      ? window.location.origin.replace(/^http/, "ws")
      : "");
  return new WebSocket(base.replace(/\/$/, "") + path, [
    "uniride",
    "token." + (session()?.access || ""),
  ]);
}
export async function downloadReport(
  kind: string,
  format: string,
  from = "",
  to = "",
) {
  const params = new URLSearchParams({ kind, format, from, to });
  // Use the normal refresh flow before a binary response bypasses JSON handling.
  await api<User>("/auth/profile/");
  const response = await fetch(
    API_BASE + "/transit/reports/export/?" + params,
    { headers: { Authorization: "Bearer " + session()?.access } },
  );
  if (!response.ok) {
    const error = (await response.json()) as { detail?: string };
    throw new ApiError(
      error.detail || "Report download failed.",
      response.status,
    );
  }
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = "uniride-" + kind + "." + format;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
