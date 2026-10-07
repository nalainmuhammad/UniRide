"use client";

import React, { useState, useEffect, useMemo } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import {
  LayoutDashboard,
  Users,
  UserCheck,
  Bus,
  MapPin,
  Calendar,
  Sparkles,
  ClipboardCheck,
  Navigation,
  MessageSquare,
  Bell,
  FileText,
  BarChart3,
  TrendingUp,
  AlertTriangle,
  Cpu,
  Network,
  GitBranch,
  Plus,
  Search,
  Download,
  Trash2,
  Edit,
  CheckCircle,
  Menu,
  X,
  LogOut,
  Send,
  Camera,
  CheckCircle2,
  RotateCcw,
} from "lucide-react";

import DigitalTwinPanel from "@/components/DigitalTwinPanel";
import ProtocolDissectorPanel from "@/components/ProtocolDissectorPanel";
import {
  fetchBuses,
  fetchRoutes,
  fetchStops,
  BusTelemetry,
  TransitRoute,
  TransitStop,
} from "@/lib/api";

const LiveMap = dynamic(() => import("@/components/LiveMap"), {
  ssr: false,
  loading: () => (
    <div className="flex h-[420px] w-full items-center justify-center rounded-2xl border border-[var(--ice-blue-dark)] bg-[var(--ice-blue-light)] text-[var(--text-secondary)] font-mono text-xs">
      <div className="flex items-center gap-2">
        <div className="h-5 w-5 rounded-full border-2 border-[var(--sapphire)] border-t-transparent animate-spin" />
        <span>Loading Fleet Geospatial Map...</span>
      </div>
    </div>
  ),
});

type AdminSection =
  | "overview"
  | "students"
  | "drivers"
  | "buses"
  | "routes"
  | "schedules"
  | "allocation"
  | "attendance"
  | "tracking"
  | "feedback"
  | "notifications"
  | "reports"
  | "analytics";

export default function AdminDashboardPage() {
  const [activeSection, setActiveSection] = useState<AdminSection>("overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [analyticsSubTab, setAnalyticsSubTab] = useState<
    "forecast" | "bottlenecks" | "digitalTwin" | "dissector" | "causal"
  >("forecast");

  // Telemetry data
  const [buses, setBuses] = useState<BusTelemetry[]>([]);
  const [routes, setRoutes] = useState<TransitRoute[]>([]);
  const [stops, setStops] = useState<TransitStop[]>([]);

  // ═══════════════════════════════════════════════════════════════════════
  // CRUD Data State
  // ═══════════════════════════════════════════════════════════════════════
  const [students, setStudents] = useState([
    { id: 1, name: "Bilal Khan", roll: "FA23-BCS-001", route: "R-101", stop: "Faizabad", status: "Active" },
    { id: 2, name: "Ayesha Malik", roll: "FA23-BCS-042", route: "R-102", stop: "G-11 Signal", status: "Active" },
    { id: 3, name: "Hamza Tariq", roll: "SP22-BSE-019", route: "R-101", stop: "Saddar", status: "Active" },
    { id: 4, name: "Zainab Bibi", roll: "FA24-BAI-088", route: "R-103", stop: "Chandni Chowk", status: "Active" },
    { id: 5, name: "Usman Ali", roll: "FA21-BCS-105", route: "R-104", stop: "Koral Chowk", status: "Suspended" },
  ]);

  const [driversList, setDriversList] = useState([
    { id: 1, name: "Tariq Mehmood", license: "ISB-DL-98211", bus: "BUS-01", route: "R-101", phone: "+92 300 5544332", status: "On Duty" },
    { id: 2, name: "Muhammad Aslam", license: "RWP-DL-77412", bus: "BUS-02", route: "R-102", phone: "+92 312 9988112", status: "On Duty" },
    { id: 3, name: "Rashid Minhas", license: "ISB-DL-33419", bus: "BUS-03", route: "R-103", phone: "+92 333 4455667", status: "Off Duty" },
  ]);

  const [schedulesList, setSchedulesList] = useState([
    { id: 1, routeCode: "R-101", routeName: "Rawalpindi Express", bus: "BUS-01", shift: "Morning (07:00 AM)", departureTime: "07:15 AM", arrivalTime: "07:55 AM", days: "Mon - Fri", status: "Active" },
    { id: 2, routeCode: "R-102", routeName: "Islamabad Capital Loop", bus: "BUS-02", shift: "Morning (07:00 AM)", departureTime: "07:20 AM", arrivalTime: "07:55 AM", days: "Mon - Fri", status: "Active" },
    { id: 3, routeCode: "R-103", routeName: "Satellite Town Shuttle", bus: "BUS-03", shift: "Morning (07:00 AM)", departureTime: "07:10 AM", arrivalTime: "07:50 AM", days: "Mon - Fri", status: "Active" },
    { id: 4, routeCode: "R-101", routeName: "Rawalpindi Express", bus: "BUS-01", shift: "Afternoon (01:30 PM)", departureTime: "01:30 PM", arrivalTime: "02:10 PM", days: "Mon - Fri", status: "Active" },
    { id: 5, routeCode: "R-102", routeName: "Islamabad Capital Loop", bus: "BUS-02", shift: "Evening (05:00 PM)", departureTime: "05:00 PM", arrivalTime: "05:40 PM", days: "Mon - Fri", status: "Active" },
  ]);

  const [attendanceList, setAttendanceList] = useState([
    { id: 1, date: "2026-10-07", time: "07:26 AM", name: "Bilal Khan", roll: "FA23-BCS-001", bus: "BUS-01", method: "TOTP Dynamic QR", result: "Verified (140 μs)", status: "Success" },
    { id: 2, date: "2026-10-07", time: "07:24 AM", name: "Ayesha Malik", roll: "FA23-BCS-042", bus: "BUS-02", method: "TOTP Dynamic QR", result: "Verified (110 μs)", status: "Success" },
    { id: 3, date: "2026-10-07", time: "07:21 AM", name: "Hamza Tariq", roll: "SP22-BSE-019", bus: "BUS-01", method: "TOTP Dynamic QR", result: "Verified (95 μs)", status: "Success" },
    { id: 4, date: "2026-10-06", time: "07:28 AM", name: "Zainab Bibi", roll: "FA24-BAI-088", bus: "BUS-03", method: "TOTP Dynamic QR", result: "Verified (125 μs)", status: "Success" },
    { id: 5, date: "2026-10-05", time: "07:25 AM", name: "Usman Ali", roll: "FA21-BCS-105", bus: "BUS-04", method: "TOTP Dynamic QR", result: "Verified (105 μs)", status: "Success" },
    { id: 6, date: "2026-10-04", time: "07:30 AM", name: "Sara Ahmed", roll: "FA23-BBA-012", bus: "BUS-02", method: "TOTP Dynamic QR", result: "Verified (130 μs)", status: "Success" },
  ]);

  // Search Filter Queries
  const [searchStudents, setSearchStudents] = useState("");
  const [searchDrivers, setSearchDrivers] = useState("");
  const [searchBuses, setSearchBuses] = useState("");
  const [searchRoutes, setSearchRoutes] = useState("");
  const [searchSchedules, setSearchSchedules] = useState("");
  const [searchAttendance, setSearchAttendance] = useState("");

  // Attendance Date Range Filters
  const [attendanceStartDate, setAttendanceStartDate] = useState("");
  const [attendanceEndDate, setAttendanceEndDate] = useState("");

  // ═══════════════════════════════════════════════════════════════════════
  // CRUD Modal State
  // ═══════════════════════════════════════════════════════════════════════
  const [crudModalOpen, setCrudModalOpen] = useState(false);
  const [crudMode, setCrudMode] = useState<"add" | "edit">("add");
  const [crudType, setCrudType] = useState<"student" | "driver" | "bus" | "route" | "schedule">("student");
  const [crudEditId, setCrudEditId] = useState<number | string | null>(null);
  const [crudForm, setCrudForm] = useState({
    name: "",
    code: "",
    field3: "",
    field4: "",
    field5: "",
    status: "Active",
  });

  // ═══════════════════════════════════════════════════════════════════════
  // Delete Warning Confirmation Dialog State
  // ═══════════════════════════════════════════════════════════════════════
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [itemToDelete, setItemToDelete] = useState<{
    type: "student" | "driver" | "bus" | "route" | "schedule";
    id: number | string;
    name: string;
  } | null>(null);

  // ═══════════════════════════════════════════════════════════════════════
  // Admin QR Scanner Tool State
  // ═══════════════════════════════════════════════════════════════════════
  const [adminScannerOpen, setAdminScannerOpen] = useState(false);
  const [adminScanName, setAdminScanName] = useState("Mahnoor Tariq");
  const [adminScanRoll, setAdminScanRoll] = useState("FA23-BCS-055");
  const [adminScanBus, setAdminScanBus] = useState("BUS-01");
  const [adminScanSimulating, setAdminScanSimulating] = useState(false);
  const [adminScanFeedback, setAdminScanFeedback] = useState<string | null>(null);

  // Notifications Compose State
  const [notifTarget, setNotifTarget] = useState("ALL");
  const [notifTitle, setNotifTitle] = useState("");
  const [notifMessage, setNotifMessage] = useState("");
  const [notifSent, setNotifSent] = useState(false);

  useEffect(() => {
    async function loadData() {
      const [busData, routeData, stopData] = await Promise.all([
        fetchBuses(),
        fetchRoutes(),
        fetchStops(),
      ]);
      setBuses(busData);
      setRoutes(routeData);
      setStops(stopData);
    }
    loadData();
  }, []);

  // ═══════════════════════════════════════════════════════════════════════
  // CRUD Handlers
  // ═══════════════════════════════════════════════════════════════════════
  const handleOpenAddModal = (type: "student" | "driver" | "bus" | "route" | "schedule") => {
    setCrudType(type);
    setCrudMode("add");
    setCrudEditId(null);
    if (type === "student") {
      setCrudForm({ name: "", code: "", field3: "R-101", field4: "Faizabad", field5: "", status: "Active" });
    } else if (type === "driver") {
      setCrudForm({ name: "", code: "", field3: "BUS-01", field4: "R-101", field5: "+92 300 1234567", status: "On Duty" });
    } else if (type === "bus") {
      setCrudForm({ name: "BUS-0" + (buses.length + 1), code: "ICT-10" + (buses.length + 1), field3: "Toyota Coaster Deluxe", field4: "50", field5: "", status: "EN_ROUTE" });
    } else if (type === "route") {
      setCrudForm({ name: "", code: "R-10" + (routes.length + 1), field3: "Saddar Metro", field4: "Campus Terminal", field5: "16.5", status: "Active" });
    } else if (type === "schedule") {
      setCrudForm({ name: "R-101", code: "Rawalpindi Express", field3: "BUS-01", field4: "Morning (07:00 AM)", field5: "07:15 AM", status: "Active" });
    }
    setCrudModalOpen(true);
  };

  const handleOpenEditModal = (type: "student" | "driver" | "bus" | "route" | "schedule", item: any) => {
    setCrudType(type);
    setCrudMode("edit");
    setCrudEditId(item.id);

    if (type === "student") {
      setCrudForm({
        name: item.name,
        code: item.roll,
        field3: item.route,
        field4: item.stop,
        field5: "",
        status: item.status,
      });
    } else if (type === "driver") {
      setCrudForm({
        name: item.name,
        code: item.license,
        field3: item.bus,
        field4: item.route,
        field5: item.phone,
        status: item.status,
      });
    } else if (type === "bus") {
      setCrudForm({
        name: item.bus_number,
        code: item.registration_plate,
        field3: item.model_name,
        field4: item.capacity.toString(),
        field5: "",
        status: item.status,
      });
    } else if (type === "route") {
      setCrudForm({
        name: item.name,
        code: item.code,
        field3: item.origin,
        field4: item.destination,
        field5: item.total_distance_km.toString(),
        status: "Active",
      });
    } else if (type === "schedule") {
      setCrudForm({
        name: item.routeCode,
        code: item.routeName,
        field3: item.bus,
        field4: item.shift,
        field5: item.departureTime,
        status: item.status,
      });
    }
    setCrudModalOpen(true);
  };

  const handleSaveRecord = (e: React.FormEvent) => {
    e.preventDefault();

    if (crudMode === "add") {
      if (crudType === "student") {
        setStudents((prev) => [
          ...prev,
          {
            id: Date.now(),
            name: crudForm.name,
            roll: crudForm.code,
            route: crudForm.field3 || "R-101",
            stop: crudForm.field4 || "Faizabad",
            status: crudForm.status || "Active",
          },
        ]);
      } else if (crudType === "driver") {
        setDriversList((prev) => [
          ...prev,
          {
            id: Date.now(),
            name: crudForm.name,
            license: crudForm.code,
            bus: crudForm.field3 || "BUS-01",
            route: crudForm.field4 || "R-101",
            phone: crudForm.field5 || "+92 300 0000000",
            status: crudForm.status || "On Duty",
          },
        ]);
      } else if (crudType === "bus") {
        const cap = Number(crudForm.field4) || 50;
        const newBus: BusTelemetry = {
          id: Date.now(),
          bus_number: crudForm.name,
          registration_plate: crudForm.code,
          model_name: crudForm.field3 || "Coaster Hino 2024",
          capacity: cap,
          current_occupancy: 0,
          available_seats: cap,
          status: (crudForm.status as any) || "EN_ROUTE",
          current_latitude: 33.6844,
          current_longitude: 73.0479,
          current_speed: 0,
          last_telemetry_at: new Date().toISOString(),
        };
        setBuses((prev) => [...prev, newBus]);
      } else if (crudType === "route") {
        const newRoute: TransitRoute = {
          id: Date.now(),
          code: crudForm.code,
          name: crudForm.name,
          origin: crudForm.field3 || "Saddar Metro",
          destination: crudForm.field4 || "Campus Terminal",
          total_distance_km: Number(crudForm.field5) || 15.0,
          estimated_duration_min: 35,
          polyline_coordinates: [
            [33.5989, 73.0531],
            [33.6555, 73.0153],
          ],
        };
        setRoutes((prev) => [...prev, newRoute]);
      } else if (crudType === "schedule") {
        setSchedulesList((prev) => [
          ...prev,
          {
            id: Date.now(),
            routeCode: crudForm.name || "R-101",
            routeName: crudForm.code || "Corridor Express",
            bus: crudForm.field3 || "BUS-01",
            shift: crudForm.field4 || "Morning (07:00 AM)",
            departureTime: crudForm.field5 || "07:15 AM",
            arrivalTime: "07:55 AM",
            days: "Mon - Fri",
            status: crudForm.status || "Active",
          },
        ]);
      }
    } else {
      // Edit Mode
      if (crudType === "student") {
        setStudents((prev) =>
          prev.map((s) =>
            s.id === crudEditId
              ? {
                  ...s,
                  name: crudForm.name,
                  roll: crudForm.code,
                  route: crudForm.field3 || s.route,
                  stop: crudForm.field4 || s.stop,
                  status: crudForm.status || s.status,
                }
              : s
          )
        );
      } else if (crudType === "driver") {
        setDriversList((prev) =>
          prev.map((d) =>
            d.id === crudEditId
              ? {
                  ...d,
                  name: crudForm.name,
                  license: crudForm.code,
                  bus: crudForm.field3 || d.bus,
                  route: crudForm.field4 || d.route,
                  phone: crudForm.field5 || d.phone,
                  status: crudForm.status || d.status,
                }
              : d
          )
        );
      } else if (crudType === "bus") {
        setBuses((prev) =>
          prev.map((b) => {
            if (b.id === crudEditId) {
              const cap = Number(crudForm.field4) || b.capacity;
              return {
                ...b,
                bus_number: crudForm.name,
                registration_plate: crudForm.code,
                model_name: crudForm.field3 || b.model_name,
                capacity: cap,
                available_seats: Math.max(0, cap - b.current_occupancy),
                status: (crudForm.status as any) || b.status,
              };
            }
            return b;
          })
        );
      } else if (crudType === "route") {
        setRoutes((prev) =>
          prev.map((r) =>
            r.id === crudEditId
              ? {
                  ...r,
                  name: crudForm.name,
                  code: crudForm.code,
                  origin: crudForm.field3 || r.origin,
                  destination: crudForm.field4 || r.destination,
                  total_distance_km: Number(crudForm.field5) || r.total_distance_km,
                }
              : r
          )
        );
      } else if (crudType === "schedule") {
        setSchedulesList((prev) =>
          prev.map((sc) =>
            sc.id === crudEditId
              ? {
                  ...sc,
                  routeCode: crudForm.name,
                  routeName: crudForm.code,
                  bus: crudForm.field3,
                  shift: crudForm.field4,
                  departureTime: crudForm.field5,
                  status: crudForm.status,
                }
              : sc
          )
        );
      }
    }

    setCrudModalOpen(false);
  };

  // ═══════════════════════════════════════════════════════════════════════
  // Delete Warning Confirmation Handlers
  // ═══════════════════════════════════════════════════════════════════════
  const handleOpenDeleteModal = (
    type: "student" | "driver" | "bus" | "route" | "schedule",
    id: number | string,
    name: string
  ) => {
    setItemToDelete({ type, id, name });
    setDeleteModalOpen(true);
  };

  const handleConfirmDelete = () => {
    if (!itemToDelete) return;
    const { type, id } = itemToDelete;

    if (type === "student") {
      setStudents((prev) => prev.filter((s) => s.id !== id));
    } else if (type === "driver") {
      setDriversList((prev) => prev.filter((d) => d.id !== id));
    } else if (type === "bus") {
      setBuses((prev) => prev.filter((b) => b.id !== id));
    } else if (type === "route") {
      setRoutes((prev) => prev.filter((r) => r.id !== id));
    } else if (type === "schedule") {
      setSchedulesList((prev) => prev.filter((sc) => sc.id !== id));
    }

    setDeleteModalOpen(false);
    setItemToDelete(null);
  };

  // ═══════════════════════════════════════════════════════════════════════
  // Admin QR Scanner Tool Handler
  // ═══════════════════════════════════════════════════════════════════════
  const handleAdminScanSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setAdminScanSimulating(true);

    setTimeout(() => {
      setAdminScanSimulating(false);
      const now = new Date();
      const timeStr = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      const dateStr = now.toISOString().split("T")[0];

      const newRecord = {
        id: Date.now(),
        date: dateStr,
        time: timeStr,
        name: adminScanName.trim() || "Scanned Commuter",
        roll: adminScanRoll.trim().toUpperCase() || "FA23-BCS-099",
        bus: adminScanBus || "BUS-01",
        method: "TOTP Dynamic QR",
        result: "Verified (118 μs)",
        status: "Success",
      };

      setAttendanceList((prev) => [newRecord, ...prev]);
      setAdminScanFeedback(`Boarding Verified for ${newRecord.name} (${newRecord.roll}) on ${newRecord.bus}!`);

      setTimeout(() => {
        setAdminScanFeedback(null);
      }, 3500);
    }, 450);
  };

  const handleSendNotification = (e: React.FormEvent) => {
    e.preventDefault();
    setNotifSent(true);
    setTimeout(() => {
      setNotifSent(false);
      setNotifTitle("");
      setNotifMessage("");
    }, 2000);
  };

  const exportCsv = (filename: string, rows: object[]) => {
    if (!rows.length) return;
    const separator = ",";
    const keys = Object.keys(rows[0]);
    const csvContent =
      keys.join(separator) +
      "\n" +
      rows
        .map((row: any) =>
          keys
            .map((k) => {
              let cell = row[k] === null || row[k] === undefined ? "" : row[k];
              cell = cell instanceof Date ? cell.toLocaleString() : cell.toString();
              return `"${cell.replace(/"/g, '""')}"`;
            })
            .join(separator)
        )
        .join("\n");

    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.setAttribute("download", `${filename}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  // ═══════════════════════════════════════════════════════════════════════
  // Filtered Lists
  // ═══════════════════════════════════════════════════════════════════════
  const filteredStudents = useMemo(() => {
    const q = searchStudents.toLowerCase().trim();
    if (!q) return students;
    return students.filter(
      (s) =>
        s.name.toLowerCase().includes(q) ||
        s.roll.toLowerCase().includes(q) ||
        s.route.toLowerCase().includes(q) ||
        s.stop.toLowerCase().includes(q)
    );
  }, [students, searchStudents]);

  const filteredDrivers = useMemo(() => {
    const q = searchDrivers.toLowerCase().trim();
    if (!q) return driversList;
    return driversList.filter(
      (d) =>
        d.name.toLowerCase().includes(q) ||
        d.license.toLowerCase().includes(q) ||
        d.bus.toLowerCase().includes(q) ||
        d.phone.toLowerCase().includes(q)
    );
  }, [driversList, searchDrivers]);

  const filteredBuses = useMemo(() => {
    const q = searchBuses.toLowerCase().trim();
    if (!q) return buses;
    return buses.filter(
      (b) =>
        b.bus_number.toLowerCase().includes(q) ||
        b.registration_plate.toLowerCase().includes(q) ||
        b.model_name.toLowerCase().includes(q) ||
        b.status.toLowerCase().includes(q)
    );
  }, [buses, searchBuses]);

  const filteredRoutes = useMemo(() => {
    const q = searchRoutes.toLowerCase().trim();
    if (!q) return routes;
    return routes.filter(
      (r) =>
        r.code.toLowerCase().includes(q) ||
        r.name.toLowerCase().includes(q) ||
        r.origin.toLowerCase().includes(q) ||
        r.destination.toLowerCase().includes(q)
    );
  }, [routes, searchRoutes]);

  const filteredSchedules = useMemo(() => {
    const q = searchSchedules.toLowerCase().trim();
    if (!q) return schedulesList;
    return schedulesList.filter(
      (sc) =>
        sc.routeCode.toLowerCase().includes(q) ||
        sc.routeName.toLowerCase().includes(q) ||
        sc.bus.toLowerCase().includes(q) ||
        sc.shift.toLowerCase().includes(q)
    );
  }, [schedulesList, searchSchedules]);

  const filteredAttendance = useMemo(() => {
    return attendanceList.filter((row) => {
      // Date filter
      if (attendanceStartDate && row.date < attendanceStartDate) return false;
      if (attendanceEndDate && row.date > attendanceEndDate) return false;

      // Search query
      if (searchAttendance.trim()) {
        const q = searchAttendance.toLowerCase().trim();
        const matches =
          row.name.toLowerCase().includes(q) ||
          row.roll.toLowerCase().includes(q) ||
          row.bus.toLowerCase().includes(q);
        if (!matches) return false;
      }
      return true;
    });
  }, [attendanceList, attendanceStartDate, attendanceEndDate, searchAttendance]);

  return (
    <div className="min-h-screen flex bg-[var(--off-white)] text-[var(--navy)]">
      {/* ═══════════════════════════════════════════════════════════════
          ADMIN SIDEBAR (Deep Navy with Sapphire Accents)
          ═══════════════════════════════════════════════════════════════ */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-64 bg-[var(--navy)] text-white flex flex-col justify-between transition-transform duration-300 lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="overflow-y-auto max-h-[calc(100vh-80px)]">
          {/* Logo Header */}
          <div className="h-20 flex items-center justify-between px-6 border-b border-white/10 sticky top-0 bg-[var(--navy)] z-10">
            <Link href="/" className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-xl bg-[var(--sapphire)] flex items-center justify-center text-white shadow-md">
                <Bus className="h-5 w-5" />
              </div>
              <div>
                <span className="text-lg font-bold font-display text-white">UniRide</span>
                <span className="block text-[10px] font-mono text-emerald-400">ADMIN FLEET OPS</span>
              </div>
            </Link>

            <button
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden text-white/70 hover:text-white"
            >
              <X size={20} />
            </button>
          </div>

          {/* Navigation Items */}
          <nav className="p-4 space-y-1">
            <div className="px-3 py-2 text-[10px] font-mono uppercase tracking-wider text-[var(--powder-blue-dark)]">
              Operations & Management
            </div>

            {[
              { id: "overview" as AdminSection, label: "Overview", icon: LayoutDashboard },
              { id: "students" as AdminSection, label: "Student Registry", icon: Users },
              { id: "drivers" as AdminSection, label: "Driver Management", icon: UserCheck },
              { id: "buses" as AdminSection, label: "Fleet Shuttles", icon: Bus },
              { id: "routes" as AdminSection, label: "Route Management", icon: MapPin },
              { id: "schedules" as AdminSection, label: "Transit Schedules", icon: Calendar },
              { id: "allocation" as AdminSection, label: "Smart Allocation (AVL)", icon: Sparkles },
              { id: "attendance" as AdminSection, label: "Attendance & QR", icon: ClipboardCheck },
              { id: "tracking" as AdminSection, label: "Live Fleet Map", icon: Navigation },
              { id: "feedback" as AdminSection, label: "Feedback Sentiment", icon: MessageSquare },
              { id: "notifications" as AdminSection, label: "Broadcast Dispatch", icon: Bell },
              { id: "reports" as AdminSection, label: "Reports Generator", icon: FileText },
              { id: "analytics" as AdminSection, label: "IDS Data Science Suite", icon: BarChart3 },
            ].map((item) => {
              const Icon = item.icon;
              const isActive = activeSection === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => {
                    setActiveSection(item.id);
                    setSidebarOpen(false);
                  }}
                  className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all duration-200 ${
                    isActive
                      ? "bg-[var(--sapphire)] text-white shadow-md font-bold"
                      : "text-[var(--powder-blue)] hover:text-white hover:bg-white/5"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        {/* Admin Footer Bar */}
        <div className="p-4 border-t border-white/10 bg-[var(--navy)]">
          <div className="flex items-center justify-between text-xs text-[var(--powder-blue)] mb-2">
            <span>Admin: Dr. Haris</span>
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
          </div>
          <Link
            href="/login"
            className="w-full flex items-center justify-center gap-2 py-2 px-3 rounded-lg text-xs font-semibold text-red-300 hover:text-red-200 hover:bg-red-500/10 transition-colors"
          >
            <LogOut size={14} />
            <span>Sign Out</span>
          </Link>
        </div>
      </aside>

      {/* Main Container */}
      <div className="flex-1 lg:ml-64 flex flex-col min-h-screen">
        {/* Top Header */}
        <header className="h-16 lg:h-20 bg-white border-b border-[var(--ice-blue)] px-4 sm:px-8 flex items-center justify-between sticky top-0 z-30 shadow-xs">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg text-[var(--navy)] hover:bg-[var(--ice-blue-light)]"
            >
              <Menu size={20} />
            </button>
            <h1 className="text-lg sm:text-xl font-bold font-display text-[var(--navy)] capitalize">
              {activeSection.replace("-", " ")}
            </h1>
          </div>

          <div className="flex items-center gap-3">
            <span className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-mono font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
              <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
              50 SHUTTLES ONLINE
            </span>
          </div>
        </header>

        {/* Section View */}
        <main className="p-4 sm:p-8 flex-1 max-w-7xl w-full mx-auto space-y-6">
          {/* ═══════════════════════════════════════════════════════════════
              SECTION: OVERVIEW
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "overview" && (
            <div className="space-y-6">
              {/* Executive KPI Stats */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="card p-5">
                  <span className="text-xs text-[var(--text-secondary)] font-medium flex items-center gap-1.5">
                    <Users className="h-4 w-4 text-[var(--sapphire)]" /> Total Registered Commuters
                  </span>
                  <p className="mt-2 text-2xl font-extrabold font-mono text-[var(--navy)]">{students.length + 2143}</p>
                  <span className="text-[11px] text-emerald-600 font-semibold">+8.4% vs last semester</span>
                </div>

                <div className="card p-5">
                  <span className="text-xs text-[var(--text-secondary)] font-medium flex items-center gap-1.5">
                    <Bus className="h-4 w-4 text-[var(--sapphire)]" /> Active Fleet Deployment
                  </span>
                  <p className="mt-2 text-2xl font-extrabold font-mono text-[var(--sapphire)]">
                    {buses.length || 4} / 50
                  </p>
                  <span className="text-[11px] text-[var(--text-secondary)]">All corridors monitored</span>
                </div>

                <div className="card p-5">
                  <span className="text-xs text-[var(--text-secondary)] font-medium flex items-center gap-1.5">
                    <ClipboardCheck className="h-4 w-4 text-[var(--sapphire)]" /> Today&apos;s Boarding Rate
                  </span>
                  <p className="mt-2 text-2xl font-extrabold font-mono text-emerald-600">94.6%</p>
                  <span className="text-[11px] text-emerald-600 font-semibold">{attendanceList.length + 1836} verified check-ins</span>
                </div>

                <div className="card p-5">
                  <span className="text-xs text-[var(--text-secondary)] font-medium flex items-center gap-1.5">
                    <Sparkles className="h-4 w-4 text-[var(--sapphire)]" /> Satisfaction Score
                  </span>
                  <p className="mt-2 text-2xl font-extrabold font-mono text-[var(--navy)]">4.6 / 5.0</p>
                  <span className="text-[11px] text-[var(--sapphire)] font-semibold">NLP compound: +0.72</span>
                </div>
              </div>

              {/* Live Fleet Mini-Map Preview */}
              <div className="card p-6">
                <div className="flex items-center justify-between pb-4 border-b border-[var(--ice-blue)]">
                  <div>
                    <h3 className="text-base font-bold font-display text-[var(--navy)]">
                      Live Regional Fleet Movement
                    </h3>
                    <p className="text-xs text-[var(--text-secondary)]">
                      Real-time positions across Islamabad Highway, Peshawar Road, and Rawal corridors.
                    </p>
                  </div>
                  <button
                    onClick={() => setActiveSection("tracking")}
                    className="btn btn-primary btn-sm"
                  >
                    Fullscreen Map
                  </button>
                </div>

                <div className="mt-4 h-[380px] w-full rounded-2xl overflow-hidden border border-[var(--powder-blue)]">
                  <LiveMap buses={buses} routes={routes} stops={stops} />
                </div>
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: STUDENT REGISTRY (FULL CRUD & SEARCH)
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "students" && (
            <div className="space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                    Student Commuter Registry
                  </h2>
                  <p className="text-xs text-[var(--text-secondary)]">
                    Manage student pass assignments, assigned corridors, and account authorizations.
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => exportCsv("students_registry", students)}
                    className="btn btn-secondary btn-sm flex items-center gap-1.5"
                  >
                    <Download size={14} />
                    <span>Export CSV</span>
                  </button>
                  <button
                    onClick={() => handleOpenAddModal("student")}
                    className="btn btn-primary btn-sm flex items-center gap-1.5 shadow-md"
                  >
                    <Plus size={14} />
                    <span>Add Student</span>
                  </button>
                </div>
              </div>

              {/* Search Bar */}
              <div className="relative max-w-md">
                <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-[var(--sapphire)]" />
                <input
                  type="text"
                  value={searchStudents}
                  onChange={(e) => setSearchStudents(e.target.value)}
                  placeholder="Search students by name, roll number, route, or stop..."
                  className="input pl-10 text-xs w-full font-mono"
                />
              </div>

              {/* Table Card */}
              <div className="card overflow-hidden">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Roll Number</th>
                      <th>Assigned Route</th>
                      <th>Pickup Stop</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredStudents.length === 0 ? (
                      <tr>
                        <td colSpan={6} className="text-center py-8 text-xs text-[var(--text-muted)]">
                          No students matching your search criteria.
                        </td>
                      </tr>
                    ) : (
                      filteredStudents.map((st) => (
                        <tr key={st.id}>
                          <td className="font-bold text-[var(--navy)]">{st.name}</td>
                          <td className="font-mono text-xs text-[var(--sapphire)] font-bold">{st.roll}</td>
                          <td>{st.route}</td>
                          <td>{st.stop}</td>
                          <td>
                            <span
                              className={`badge ${
                                st.status === "Active" ? "badge-success" : "badge-danger"
                              }`}
                            >
                              {st.status}
                            </span>
                          </td>
                          <td>
                            <div className="flex items-center gap-1">
                              <button
                                onClick={() => handleOpenEditModal("student", st)}
                                className="p-1.5 text-[var(--sapphire)] hover:bg-[var(--ice-blue-light)] rounded-lg transition-colors"
                                title="Edit Student"
                              >
                                <Edit size={15} />
                              </button>
                              <button
                                onClick={() => handleOpenDeleteModal("student", st.id, `${st.name} (${st.roll})`)}
                                className="p-1.5 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                                title="Delete Student"
                              >
                                <Trash2 size={15} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: DRIVER MANAGEMENT (FULL CRUD & SEARCH)
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "drivers" && (
            <div className="space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                    Driver Fleet Roster
                  </h2>
                  <p className="text-xs text-[var(--text-secondary)]">
                    Driver license numbers, assigned vehicles, and contact information.
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => exportCsv("drivers_roster", driversList)}
                    className="btn btn-secondary btn-sm flex items-center gap-1.5"
                  >
                    <Download size={14} />
                    <span>Export CSV</span>
                  </button>
                  <button
                    onClick={() => handleOpenAddModal("driver")}
                    className="btn btn-primary btn-sm flex items-center gap-1.5 shadow-md"
                  >
                    <Plus size={14} />
                    <span>Add Driver</span>
                  </button>
                </div>
              </div>

              {/* Search Bar */}
              <div className="relative max-w-md">
                <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-[var(--sapphire)]" />
                <input
                  type="text"
                  value={searchDrivers}
                  onChange={(e) => setSearchDrivers(e.target.value)}
                  placeholder="Search drivers by name, license, bus, or phone..."
                  className="input pl-10 text-xs w-full font-mono"
                />
              </div>

              <div className="card overflow-hidden">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Driver Name</th>
                      <th>License Number</th>
                      <th>Assigned Bus</th>
                      <th>Assigned Route</th>
                      <th>Phone</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredDrivers.length === 0 ? (
                      <tr>
                        <td colSpan={7} className="text-center py-8 text-xs text-[var(--text-muted)]">
                          No drivers matching your search criteria.
                        </td>
                      </tr>
                    ) : (
                      filteredDrivers.map((dr) => (
                        <tr key={dr.id}>
                          <td className="font-bold text-[var(--navy)]">{dr.name}</td>
                          <td className="font-mono text-xs">{dr.license}</td>
                          <td className="font-mono text-xs font-bold text-[var(--sapphire)]">{dr.bus}</td>
                          <td>{dr.route}</td>
                          <td className="font-mono text-xs">{dr.phone}</td>
                          <td>
                            <span
                              className={`badge ${
                                dr.status === "On Duty" ? "badge-success" : "badge-neutral"
                              }`}
                            >
                              {dr.status}
                            </span>
                          </td>
                          <td>
                            <div className="flex items-center gap-1">
                              <button
                                onClick={() => handleOpenEditModal("driver", dr)}
                                className="p-1.5 text-[var(--sapphire)] hover:bg-[var(--ice-blue-light)] rounded-lg transition-colors"
                                title="Edit Driver"
                              >
                                <Edit size={15} />
                              </button>
                              <button
                                onClick={() => handleOpenDeleteModal("driver", dr.id, `${dr.name} (${dr.license})`)}
                                className="p-1.5 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                                title="Delete Driver"
                              >
                                <Trash2 size={15} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: FLEET SHUTTLES (FULL CRUD & SEARCH)
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "buses" && (
            <div className="space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                    Fleet Shuttle Vehicles
                  </h2>
                  <p className="text-xs text-[var(--text-secondary)]">
                    Vehicle capacity, real-time occupancy, telemetry state, and registration plates.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => exportCsv("bus_fleet", buses)}
                    className="btn btn-secondary btn-sm flex items-center gap-1.5"
                  >
                    <Download size={14} />
                    <span>Export CSV</span>
                  </button>
                  <button
                    onClick={() => handleOpenAddModal("bus")}
                    className="btn btn-primary btn-sm flex items-center gap-1.5 shadow-md"
                  >
                    <Plus size={14} />
                    <span>Add Bus</span>
                  </button>
                </div>
              </div>

              {/* Search Bar */}
              <div className="relative max-w-md">
                <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-[var(--sapphire)]" />
                <input
                  type="text"
                  value={searchBuses}
                  onChange={(e) => setSearchBuses(e.target.value)}
                  placeholder="Search buses by Bus ID, registration plate, model, or status..."
                  className="input pl-10 text-xs w-full font-mono"
                />
              </div>

              <div className="card overflow-hidden">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Bus ID</th>
                      <th>Plate</th>
                      <th>Model</th>
                      <th>Occupancy</th>
                      <th>Live Speed</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredBuses.length === 0 ? (
                      <tr>
                        <td colSpan={7} className="text-center py-8 text-xs text-[var(--text-muted)]">
                          No fleet shuttles matching your search criteria.
                        </td>
                      </tr>
                    ) : (
                      filteredBuses.map((b) => (
                        <tr key={b.id}>
                          <td className="font-mono text-xs font-bold text-[var(--navy)]">
                            {b.bus_number}
                          </td>
                          <td className="font-mono text-xs">{b.registration_plate}</td>
                          <td>{b.model_name}</td>
                          <td className="font-mono text-xs">
                            {b.current_occupancy} / {b.capacity} seats ({b.available_seats} free)
                          </td>
                          <td className="font-mono text-xs font-bold text-[var(--sapphire)]">
                            {b.current_speed} km/h
                          </td>
                          <td>
                            <span
                              className={`badge ${
                                b.status === "EN_ROUTE"
                                  ? "badge-success"
                                  : b.status === "DELAYED"
                                  ? "badge-warning"
                                  : "badge-neutral"
                              }`}
                            >
                              {b.status}
                            </span>
                          </td>
                          <td>
                            <div className="flex items-center gap-1">
                              <button
                                onClick={() => handleOpenEditModal("bus", b)}
                                className="p-1.5 text-[var(--sapphire)] hover:bg-[var(--ice-blue-light)] rounded-lg transition-colors"
                                title="Edit Bus"
                              >
                                <Edit size={15} />
                              </button>
                              <button
                                onClick={() =>
                                  handleOpenDeleteModal("bus", b.id, `Shuttle ${b.bus_number} (${b.registration_plate})`)
                                }
                                className="p-1.5 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                                title="Delete Bus"
                              >
                                <Trash2 size={15} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: ROUTE MANAGEMENT (FULL CRUD & SEARCH)
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "routes" && (
            <div className="space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                    Transit Route Corridors
                  </h2>
                  <p className="text-xs text-[var(--text-secondary)]">
                    Topological graph edges, distance meters, and intermediate stops.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => exportCsv("transit_routes", routes)}
                    className="btn btn-secondary btn-sm flex items-center gap-1.5"
                  >
                    <Download size={14} />
                    <span>Export CSV</span>
                  </button>
                  <button
                    onClick={() => handleOpenAddModal("route")}
                    className="btn btn-primary btn-sm flex items-center gap-1.5 shadow-md"
                  >
                    <Plus size={14} />
                    <span>Add Route</span>
                  </button>
                </div>
              </div>

              {/* Search Bar */}
              <div className="relative max-w-md">
                <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-[var(--sapphire)]" />
                <input
                  type="text"
                  value={searchRoutes}
                  onChange={(e) => setSearchRoutes(e.target.value)}
                  placeholder="Search routes by code, name, origin, or destination..."
                  className="input pl-10 text-xs w-full font-mono"
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {filteredRoutes.length === 0 ? (
                  <div className="col-span-2 card p-8 text-center text-xs text-[var(--text-muted)]">
                    No routes found matching your search.
                  </div>
                ) : (
                  filteredRoutes.map((rt) => (
                    <div key={rt.id} className="card p-5 space-y-3 relative group">
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-xs font-bold bg-[var(--ice-blue)] text-[var(--sapphire)] px-2.5 py-1 rounded-lg">
                          {rt.code}
                        </span>
                        <span className="font-mono text-xs text-[var(--text-muted)]">
                          {rt.total_distance_km} km • {rt.estimated_duration_min} min
                        </span>
                      </div>

                      <h3 className="text-base font-bold text-[var(--navy)] font-display">
                        {rt.name}
                      </h3>

                      <div className="text-xs text-[var(--text-secondary)] space-y-1">
                        <p>Origin: <strong>{rt.origin}</strong></p>
                        <p>Destination: <strong>{rt.destination}</strong></p>
                      </div>

                      <div className="pt-3 border-t border-[var(--ice-blue)] flex items-center justify-between">
                        <span className="text-[10px] font-mono font-semibold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded">
                          Active Corridor
                        </span>
                        <div className="flex items-center gap-1">
                          <button
                            onClick={() => handleOpenEditModal("route", rt)}
                            className="btn btn-secondary btn-sm py-1 px-2.5 text-xs flex items-center gap-1"
                          >
                            <Edit size={13} /> Edit
                          </button>
                          <button
                            onClick={() => handleOpenDeleteModal("route", rt.id, `${rt.code} - ${rt.name}`)}
                            className="p-1.5 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                            title="Delete Route"
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: SCHEDULES (FULL CRUD & SEARCH)
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "schedules" && (
            <div className="space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                    Transit Schedules & Timetables
                  </h2>
                  <p className="text-xs text-[var(--text-secondary)]">
                    Configure corridor departures, assigned shuttles, and operating shifts.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Link href="/schedules" className="btn btn-secondary btn-sm">
                    View Public Timetable
                  </Link>
                  <button
                    onClick={() => handleOpenAddModal("schedule")}
                    className="btn btn-primary btn-sm flex items-center gap-1.5 shadow-md"
                  >
                    <Plus size={14} />
                    <span>Add Schedule</span>
                  </button>
                </div>
              </div>

              {/* Search Bar */}
              <div className="relative max-w-md">
                <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-[var(--sapphire)]" />
                <input
                  type="text"
                  value={searchSchedules}
                  onChange={(e) => setSearchSchedules(e.target.value)}
                  placeholder="Search schedules by route, bus, or shift..."
                  className="input pl-10 text-xs w-full font-mono"
                />
              </div>

              <div className="card overflow-hidden">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Route Code</th>
                      <th>Corridor Name</th>
                      <th>Assigned Bus</th>
                      <th>Shift</th>
                      <th>Departure</th>
                      <th>Arrival</th>
                      <th>Days</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredSchedules.length === 0 ? (
                      <tr>
                        <td colSpan={9} className="text-center py-8 text-xs text-[var(--text-muted)]">
                          No schedules matching your search.
                        </td>
                      </tr>
                    ) : (
                      filteredSchedules.map((sc) => (
                        <tr key={sc.id}>
                          <td className="font-mono text-xs font-bold text-[var(--sapphire)]">
                            {sc.routeCode}
                          </td>
                          <td className="font-bold text-[var(--navy)]">{sc.routeName}</td>
                          <td className="font-mono text-xs font-bold">{sc.bus}</td>
                          <td className="text-xs font-semibold">{sc.shift}</td>
                          <td className="font-mono text-xs">{sc.departureTime}</td>
                          <td className="font-mono text-xs">{sc.arrivalTime}</td>
                          <td className="text-xs text-[var(--text-secondary)]">{sc.days}</td>
                          <td>
                            <span className="badge badge-success">{sc.status}</span>
                          </td>
                          <td>
                            <div className="flex items-center gap-1">
                              <button
                                onClick={() => handleOpenEditModal("schedule", sc)}
                                className="p-1.5 text-[var(--sapphire)] hover:bg-[var(--ice-blue-light)] rounded-lg transition-colors"
                                title="Edit Schedule"
                              >
                                <Edit size={15} />
                              </button>
                              <button
                                onClick={() =>
                                  handleOpenDeleteModal(
                                    "schedule",
                                    sc.id,
                                    `Schedule for ${sc.routeCode} (${sc.shift})`
                                  )
                                }
                                className="p-1.5 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                                title="Delete Schedule"
                              >
                                <Trash2 size={15} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: SMART ALLOCATION (AVL TREE)
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "allocation" && (
            <div className="space-y-6">
              <div>
                <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                  Smart Allocation Engine (AVL Tree)
                </h2>
                <p className="text-xs text-[var(--text-secondary)]">
                  C# .NET 10 microservice self-balancing load distribution across campus buses.
                </p>
              </div>

              <div className="card p-6 space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-[var(--ice-blue)]">
                  <span className="font-mono text-xs font-bold text-[var(--navy)] flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-[var(--sapphire)]" /> AVL Tree Balance Factor: 0 (Optimal)
                  </span>
                  <span className="badge badge-success">Load Balanced</span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {buses.map((bus) => (
                    <div key={bus.id} className="rounded-xl border border-[var(--ice-blue)] bg-[var(--off-white)] p-4">
                      <div className="flex items-center justify-between font-mono text-xs font-bold">
                        <span className="text-[var(--navy)]">{bus.bus_number}</span>
                        <span className="text-[var(--sapphire)]">{bus.current_occupancy}/{bus.capacity}</span>
                      </div>
                      <div className="mt-2 h-2 w-full rounded-full bg-[var(--ice-blue)] overflow-hidden">
                        <div
                          className="h-full bg-[var(--sapphire)] rounded-full"
                          style={{ width: `${(bus.current_occupancy / bus.capacity) * 100}%` }}
                        />
                      </div>
                      <p className="mt-2 text-[10px] text-[var(--text-muted)] font-mono">
                        Load Factor: {((bus.current_occupancy / bus.capacity) * 100).toFixed(0)}%
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: ATTENDANCE & QR (SCANNER + DATE RANGE + SEARCH)
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "attendance" && (
            <div className="space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                    Boarding Attendance HUD & Passes
                  </h2>
                  <p className="text-xs text-[var(--text-secondary)]">
                    Bloom filter sub-millisecond membership verification check-ins and pass validations.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => exportCsv("attendance_records", filteredAttendance)}
                    className="btn btn-secondary btn-sm flex items-center gap-1.5"
                  >
                    <Download size={14} />
                    <span>Export CSV</span>
                  </button>
                  <button
                    onClick={() => setAdminScannerOpen(true)}
                    className="btn btn-primary btn-sm flex items-center gap-1.5 shadow-md"
                  >
                    <Camera size={14} />
                    <span>Scan QR Pass</span>
                  </button>
                </div>
              </div>

              {/* Filters Container: Search & Date Range */}
              <div className="grid grid-cols-1 md:grid-cols-12 gap-3 items-center bg-white p-4 rounded-2xl border border-[var(--powder-blue)]">
                {/* Search Bar */}
                <div className="md:col-span-5 relative">
                  <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-[var(--sapphire)]" />
                  <input
                    type="text"
                    value={searchAttendance}
                    onChange={(e) => setSearchAttendance(e.target.value)}
                    placeholder="Search by student, roll number, or bus..."
                    className="input pl-10 text-xs w-full font-mono"
                  />
                </div>

                {/* Date Range: From */}
                <div className="md:col-span-3 flex items-center gap-2">
                  <span className="text-xs font-semibold text-[var(--navy)] shrink-0">From:</span>
                  <input
                    type="date"
                    value={attendanceStartDate}
                    onChange={(e) => setAttendanceStartDate(e.target.value)}
                    className="input text-xs w-full font-mono py-1.5"
                  />
                </div>

                {/* Date Range: To */}
                <div className="md:col-span-3 flex items-center gap-2">
                  <span className="text-xs font-semibold text-[var(--navy)] shrink-0">To:</span>
                  <input
                    type="date"
                    value={attendanceEndDate}
                    onChange={(e) => setAttendanceEndDate(e.target.value)}
                    className="input text-xs w-full font-mono py-1.5"
                  />
                </div>

                {/* Reset Button */}
                <div className="md:col-span-1 flex justify-end">
                  {(attendanceStartDate || attendanceEndDate || searchAttendance) && (
                    <button
                      onClick={() => {
                        setAttendanceStartDate("");
                        setAttendanceEndDate("");
                        setSearchAttendance("");
                      }}
                      className="p-2 text-[var(--text-secondary)] hover:text-red-500 hover:bg-red-50 rounded-xl transition-colors"
                      title="Reset Filters"
                    >
                      <RotateCcw size={16} />
                    </button>
                  )}
                </div>
              </div>

              {/* Attendance Table */}
              <div className="card overflow-hidden">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Time</th>
                      <th>Student</th>
                      <th>Roll Number</th>
                      <th>Bus ID</th>
                      <th>Scan Method</th>
                      <th>Verification</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredAttendance.length === 0 ? (
                      <tr>
                        <td colSpan={7} className="text-center py-8 text-xs text-[var(--text-muted)]">
                          No attendance records found between the selected dates and criteria.
                        </td>
                      </tr>
                    ) : (
                      filteredAttendance.map((row) => (
                        <tr key={row.id}>
                          <td className="font-mono text-xs text-[var(--navy)] font-bold">{row.date}</td>
                          <td className="font-mono text-xs">{row.time}</td>
                          <td className="font-bold text-[var(--navy)]">{row.name}</td>
                          <td className="font-mono text-xs">{row.roll}</td>
                          <td className="font-mono text-xs font-bold text-[var(--sapphire)]">{row.bus}</td>
                          <td className="text-xs">{row.method}</td>
                          <td className="text-xs font-mono font-bold text-emerald-600">{row.result}</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: LIVE TRACKING
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "tracking" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                    Live Regional Fleet Map
                  </h2>
                  <p className="text-xs text-[var(--text-secondary)]">
                    Sub-second WebSocket telemetry with live GPS vehicle vectors.
                  </p>
                </div>
                <span className="badge badge-success">Telemetry Stream Active (WSS)</span>
              </div>

              <div className="card p-4 h-[600px] w-full rounded-2xl overflow-hidden border border-[var(--powder-blue)]">
                <LiveMap buses={buses} routes={routes} stops={stops} />
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: FEEDBACK
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "feedback" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                    NLP Sentiment Analysis Stream
                  </h2>
                  <p className="text-xs text-[var(--text-secondary)]">
                    Student commuter trip reviews classified by natural language processing models.
                  </p>
                </div>
                <span className="badge badge-success">Positive Ratio: 86.4%</span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {[
                  {
                    name: "Bilal Khan",
                    route: "R-101",
                    rating: 5,
                    sentiment: "POSITIVE",
                    score: "+0.85",
                    comment: "The new AC coasters are always right on time at Faizabad! Driver is very courteous.",
                    time: "15 min ago",
                  },
                  {
                    name: "Sara Ahmed",
                    route: "R-102",
                    rating: 4,
                    sentiment: "POSITIVE",
                    score: "+0.62",
                    comment: "QR code check-in saves so much time compared to last semester. Very convenient.",
                    time: "1 hour ago",
                  },
                  {
                    name: "Usman Ali",
                    route: "R-104",
                    rating: 2,
                    sentiment: "NEGATIVE",
                    score: "-0.44",
                    comment: "Morning bus was slightly crowded around Koral chowk. Please add another shuttle.",
                    time: "3 hours ago",
                  },
                ].map((fb, idx) => (
                  <div key={idx} className="card p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-xs text-[var(--navy)]">{fb.name}</span>
                      <span
                        className={`badge ${
                          fb.sentiment === "POSITIVE" ? "badge-success" : "badge-danger"
                        }`}
                      >
                        {fb.sentiment} ({fb.score})
                      </span>
                    </div>

                    <p className="text-xs text-[var(--text-secondary)] italic leading-relaxed">
                      &ldquo;{fb.comment}&rdquo;
                    </p>

                    <div className="pt-2 border-t border-[var(--ice-blue)] flex items-center justify-between text-[11px] text-[var(--text-muted)] font-mono">
                      <span>{fb.route}</span>
                      <span>{fb.time}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: NOTIFICATIONS
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "notifications" && (
            <div className="space-y-6">
              <div>
                <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                  Emergency Broadcast & Dispatch
                </h2>
                <p className="text-xs text-[var(--text-secondary)]">
                  Send high-priority transit alerts directly to student and driver devices.
                </p>
              </div>

              <div className="card p-6 max-w-2xl">
                <form onSubmit={handleSendNotification} className="space-y-4">
                  <div>
                    <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                      Target Audience
                    </label>
                    <select
                      value={notifTarget}
                      onChange={(e) => setNotifTarget(e.target.value)}
                      className="input text-xs"
                    >
                      <option value="ALL">All Commuters & Drivers (Campus-Wide)</option>
                      <option value="STUDENTS">Students Only</option>
                      <option value="DRIVERS">Drivers Only</option>
                      <option value="R-101">Route R-101 Passengers</option>
                      <option value="R-102">Route R-102 Passengers</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                      Broadcast Title
                    </label>
                    <input
                      type="text"
                      required
                      value={notifTitle}
                      onChange={(e) => setNotifTitle(e.target.value)}
                      placeholder="e.g. Weather Alert: 10-Minute Fog Delay"
                      className="input text-xs"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                      Broadcast Message
                    </label>
                    <textarea
                      rows={4}
                      required
                      value={notifMessage}
                      onChange={(e) => setNotifMessage(e.target.value)}
                      placeholder="Type priority operational dispatch message..."
                      className="input text-xs"
                    />
                  </div>

                  {notifSent && (
                    <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold flex items-center gap-2">
                      <CheckCircle size={16} className="text-emerald-600" />
                      <span>Broadcast alert successfully dispatched via WebSocket channel layer!</span>
                    </div>
                  )}

                  <button type="submit" className="btn btn-primary btn-sm flex items-center gap-2 shadow-md">
                    <Send size={14} />
                    <span>Send Broadcast Notification</span>
                  </button>
                </form>
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: REPORTS GENERATOR
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "reports" && (
            <div className="space-y-4">
              <div>
                <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                  Audit Reports & Compliance
                </h2>
                <p className="text-xs text-[var(--text-secondary)]">
                  Export transport compliance, fuel burn metrics, and commuter logs.
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {[
                  {
                    title: "Monthly Commuter Ledger",
                    desc: "Full roster of student rides, attendance stamps, and route allocations.",
                    type: "students",
                  },
                  {
                    title: "Fleet Telemetry Adherence",
                    desc: "Corridor punctuality, driver speed violations, and idle durations.",
                    type: "buses",
                  },
                  {
                    title: "Driver Service Audit",
                    desc: "Duty shift durations, student feedback scores, and SOS incident reports.",
                    type: "drivers",
                  },
                ].map((rep, idx) => (
                  <div key={idx} className="card p-6 flex flex-col justify-between">
                    <div>
                      <FileText className="h-8 w-8 text-[var(--sapphire)] mb-3" />
                      <h3 className="text-base font-bold text-[var(--navy)] font-display">
                        {rep.title}
                      </h3>
                      <p className="text-xs text-[var(--text-secondary)] mt-2 leading-relaxed">
                        {rep.desc}
                      </p>
                    </div>

                    <button
                      onClick={() =>
                        exportCsv(
                          rep.title.toLowerCase().replace(/ /g, "_"),
                          rep.type === "students" ? students : rep.type === "buses" ? buses : driversList
                        )
                      }
                      className="mt-6 btn btn-secondary btn-sm flex items-center justify-center gap-1.5"
                    >
                      <Download size={14} />
                      <span>Download CSV</span>
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════════════
              SECTION: IDS DATA SCIENCE SUITE
              ═══════════════════════════════════════════════════════════════ */}
          {activeSection === "analytics" && (
            <div className="space-y-6">
              <div>
                <h2 className="text-xl font-bold font-display text-[var(--navy)]">
                  IDS Data Science & Analytics Suite
                </h2>
                <p className="text-xs text-[var(--text-secondary)]">
                  Machine learning demand forecasting, DBSCAN bottleneck discovery, and SimPy Digital Twin.
                </p>
              </div>

              {/* Subtabs for Analytics */}
              <div className="flex flex-wrap gap-2 border-b border-[var(--ice-blue)] pb-3">
                {[
                  { id: "forecast" as const, label: "Random Forest Demand", icon: TrendingUp },
                  { id: "bottlenecks" as const, label: "DBSCAN Bottlenecks", icon: AlertTriangle },
                  { id: "digitalTwin" as const, label: "SimPy Digital Twin", icon: Cpu },
                  { id: "dissector" as const, label: "RFC 6455 Dissector", icon: Network },
                  { id: "causal" as const, label: "Bayesian Causal", icon: GitBranch },
                ].map((tab) => {
                  const Icon = tab.icon;
                  const isSelected = analyticsSubTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      onClick={() => setAnalyticsSubTab(tab.id)}
                      className={`flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold transition-all ${
                        isSelected
                          ? "bg-[var(--sapphire)] text-white shadow-sm font-bold"
                          : "bg-white text-[var(--navy)] border border-[var(--powder-blue)] hover:bg-[var(--ice-blue-light)]"
                      }`}
                    >
                      <Icon className="h-3.5 w-3.5" />
                      <span>{tab.label}</span>
                    </button>
                  );
                })}
              </div>

              {/* Digital Twin Panel */}
              {analyticsSubTab === "digitalTwin" && <DigitalTwinPanel />}

              {/* Protocol Dissector Panel */}
              {analyticsSubTab === "dissector" && <ProtocolDissectorPanel />}

              {/* Demand Forecasting Panel */}
              {analyticsSubTab === "forecast" && (
                <div className="card p-6 space-y-4">
                  <div className="flex items-center justify-between pb-3 border-b border-[var(--ice-blue)]">
                    <span className="font-bold text-sm text-[var(--navy)] font-display flex items-center gap-2">
                      <TrendingUp className="h-4 w-4 text-[var(--sapphire)]" /> Next-Day Demand Forecast (Random Forest Regressor)
                    </span>
                    <span className="badge badge-success">R² = 0.94</span>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 font-mono text-xs">
                    <div className="rounded-xl border border-[var(--ice-blue)] bg-[var(--off-white)] p-4">
                      <span className="text-[var(--text-muted)]">Predicted Boardings:</span>
                      <p className="text-2xl font-bold text-[var(--navy)] mt-1">2,240</p>
                      <span className="text-[10px] text-emerald-600 font-semibold">+6.2% Exam Surge</span>
                    </div>

                    <div className="rounded-xl border border-[var(--ice-blue)] bg-[var(--off-white)] p-4">
                      <span className="text-[var(--text-muted)]">Recommended Buses:</span>
                      <p className="text-2xl font-bold text-[var(--sapphire)] mt-1">45 Buses</p>
                      <span className="text-[10px] text-[var(--text-secondary)]">3 Reserve Shuttles</span>
                    </div>

                    <div className="rounded-xl border border-[var(--ice-blue)] bg-[var(--off-white)] p-4">
                      <span className="text-[var(--text-muted)]">Overcrowding Risk:</span>
                      <p className="text-2xl font-bold text-emerald-600 mt-1">LOW (8%)</p>
                      <span className="text-[10px] text-emerald-600 font-semibold">Corridor capacity sufficient</span>
                    </div>
                  </div>
                </div>
              )}

              {/* Bottlenecks Panel */}
              {analyticsSubTab === "bottlenecks" && (
                <div className="card p-6 space-y-4">
                  <div className="flex items-center justify-between pb-3 border-b border-[var(--ice-blue)]">
                    <span className="font-bold text-sm text-[var(--navy)] font-display flex items-center gap-2">
                      <AlertTriangle className="h-4 w-4 text-amber-500" /> Persistent Congestion Bottlenecks (DBSCAN ε=0.005)
                    </span>
                    <span className="badge badge-warning">2 Active Hotspots</span>
                  </div>

                  <div className="space-y-3 font-mono text-xs">
                    <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4 flex items-center justify-between">
                      <div>
                        <p className="font-bold text-amber-900">Faizabad Interchange Flyover Junction</p>
                        <p className="text-[11px] text-amber-800 mt-0.5">Average speed dropped to 14 km/h • Estimated delay: 8.5 min</p>
                      </div>
                      <span className="badge badge-warning">High Congestion</span>
                    </div>

                    <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4 flex items-center justify-between">
                      <div>
                        <p className="font-bold text-amber-900">Chungi No 26 Signal Bottleneck</p>
                        <p className="text-[11px] text-amber-800 mt-0.5">Average speed dropped to 19 km/h • Estimated delay: 4.2 min</p>
                      </div>
                      <span className="badge badge-warning">Moderate Delay</span>
                    </div>
                  </div>
                </div>
              )}

              {/* Bayesian Causal Inference Panel */}
              {analyticsSubTab === "causal" && (
                <div className="card p-6 space-y-4">
                  <div className="flex items-center justify-between pb-3 border-b border-[var(--ice-blue)]">
                    <span className="font-bold text-sm text-[var(--navy)] font-display flex items-center gap-2">
                      <GitBranch className="h-4 w-4 text-[var(--sapphire)]" /> Bayesian Causal Network & Do-Calculus
                    </span>
                    <span className="badge badge-info">Do(Rain=True)</span>
                  </div>

                  <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                    Counterfactual analysis on shuttle delays. Intervening on weather confirms monsoon rains cause an average 38.4% drop in terminal turnaround times.
                  </p>

                  <div className="rounded-xl border border-[var(--ice-blue)] bg-[var(--off-white)] p-4 font-mono text-xs space-y-2">
                    <div className="flex justify-between">
                      <span className="text-[var(--text-muted)]">ATE (Average Treatment Effect of Rain):</span>
                      <span className="font-bold text-red-600">+11.4 min Delay</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[var(--text-muted)]">Causal Confidence Interval (95%):</span>
                      <span className="font-bold text-[var(--navy)]">[9.8 min, 13.1 min]</span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </main>
      </div>

      {/* ═══════════════════════════════════════════════════════════════════
          UNIVERSAL CRUD MODAL (ADD & EDIT)
          ═══════════════════════════════════════════════════════════════════ */}
      {crudModalOpen && (
        <div className="modal-overlay" onClick={() => setCrudModalOpen(false)}>
          <div
            className="modal-content max-w-md p-6 relative animate-[modalSlideUp_0.25s_ease-out]"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              onClick={() => setCrudModalOpen(false)}
              className="absolute top-4 right-4 flex h-8 w-8 items-center justify-center rounded-full bg-[var(--ice-blue-light)] text-[var(--navy)] hover:bg-[var(--ice-blue)]"
            >
              <X size={16} />
            </button>

            <h3 className="text-lg font-bold text-[var(--navy)] font-display mb-1">
              {crudMode === "add" ? "Add New" : "Edit"}{" "}
              {crudType === "student"
                ? "Student"
                : crudType === "driver"
                ? "Driver"
                : crudType === "bus"
                ? "Shuttle Bus"
                : crudType === "route"
                ? "Corridor Route"
                : "Transit Schedule"}
            </h3>
            <p className="text-xs text-[var(--text-secondary)] mb-4">
              Enter details below. Information will be saved to fleet memory.
            </p>

            <form onSubmit={handleSaveRecord} className="space-y-3.5">
              {/* Field 1: Name / Title */}
              <div>
                <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                  {crudType === "student"
                    ? "Full Name"
                    : crudType === "driver"
                    ? "Driver Full Name"
                    : crudType === "bus"
                    ? "Bus Number / ID"
                    : crudType === "route"
                    ? "Route Full Name"
                    : "Route Code"}
                </label>
                <input
                  type="text"
                  required
                  value={crudForm.name}
                  onChange={(e) => setCrudForm({ ...crudForm, name: e.target.value })}
                  placeholder={
                    crudType === "student"
                      ? "e.g. Mahnoor Tariq"
                      : crudType === "driver"
                      ? "e.g. Tariq Mehmood"
                      : crudType === "bus"
                      ? "e.g. BUS-05"
                      : crudType === "route"
                      ? "e.g. Peshawar Road Express"
                      : "e.g. R-101"
                  }
                  className="input text-xs"
                />
              </div>

              {/* Field 2: Code / Plate / License / Route Name */}
              <div>
                <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                  {crudType === "student"
                    ? "Roll Number"
                    : crudType === "driver"
                    ? "License Number"
                    : crudType === "bus"
                    ? "Registration Plate"
                    : crudType === "route"
                    ? "Route Code"
                    : "Corridor Name"}
                </label>
                <input
                  type="text"
                  required
                  value={crudForm.code}
                  onChange={(e) => setCrudForm({ ...crudForm, code: e.target.value })}
                  placeholder={
                    crudType === "student"
                      ? "e.g. FA23-BCS-099"
                      : crudType === "driver"
                      ? "e.g. ISB-DL-11223"
                      : crudType === "bus"
                      ? "e.g. ICT-105"
                      : crudType === "route"
                      ? "e.g. R-105"
                      : "e.g. Rawalpindi Express"
                  }
                  className="input text-xs font-mono"
                />
              </div>

              {/* Field 3: Assigned Route / Assigned Bus / Model / Origin */}
              <div>
                <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                  {crudType === "student"
                    ? "Assigned Route"
                    : crudType === "driver"
                    ? "Assigned Bus"
                    : crudType === "bus"
                    ? "Vehicle Model"
                    : crudType === "route"
                    ? "Origin Stop"
                    : "Assigned Bus"}
                </label>
                <input
                  type="text"
                  value={crudForm.field3}
                  onChange={(e) => setCrudForm({ ...crudForm, field3: e.target.value })}
                  placeholder={
                    crudType === "student"
                      ? "e.g. R-101"
                      : crudType === "driver"
                      ? "e.g. BUS-01"
                      : crudType === "bus"
                      ? "e.g. Toyota Coaster Deluxe"
                      : crudType === "route"
                      ? "e.g. Saddar Metro Station"
                      : "e.g. BUS-01"
                  }
                  className="input text-xs"
                />
              </div>

              {/* Field 4: Pickup Stop / Route / Capacity / Destination / Shift */}
              <div>
                <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                  {crudType === "student"
                    ? "Pickup Stop"
                    : crudType === "driver"
                    ? "Assigned Route"
                    : crudType === "bus"
                    ? "Seating Capacity"
                    : crudType === "route"
                    ? "Destination Stop"
                    : "Shift Time Window"}
                </label>
                <input
                  type="text"
                  value={crudForm.field4}
                  onChange={(e) => setCrudForm({ ...crudForm, field4: e.target.value })}
                  placeholder={
                    crudType === "student"
                      ? "e.g. Faizabad"
                      : crudType === "driver"
                      ? "e.g. R-101"
                      : crudType === "bus"
                      ? "e.g. 50"
                      : crudType === "route"
                      ? "e.g. Campus Terminal"
                      : "e.g. Morning (07:00 AM)"
                  }
                  className="input text-xs"
                />
              </div>

              {/* Field 5: Phone / Distance / Departure */}
              {(crudType === "driver" || crudType === "route" || crudType === "schedule") && (
                <div>
                  <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                    {crudType === "driver"
                      ? "Phone Number"
                      : crudType === "route"
                      ? "Total Distance (km)"
                      : "Departure Time"}
                  </label>
                  <input
                    type="text"
                    value={crudForm.field5}
                    onChange={(e) => setCrudForm({ ...crudForm, field5: e.target.value })}
                    placeholder={
                      crudType === "driver"
                        ? "e.g. +92 300 1234567"
                        : crudType === "route"
                        ? "e.g. 16.5"
                        : "e.g. 07:15 AM"
                    }
                    className="input text-xs"
                  />
                </div>
              )}

              {/* Status Selector */}
              <div>
                <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                  Operational Status
                </label>
                <select
                  value={crudForm.status}
                  onChange={(e) => setCrudForm({ ...crudForm, status: e.target.value })}
                  className="input text-xs"
                >
                  {crudType === "driver" ? (
                    <>
                      <option value="On Duty">On Duty</option>
                      <option value="Off Duty">Off Duty</option>
                    </>
                  ) : crudType === "bus" ? (
                    <>
                      <option value="EN_ROUTE">EN_ROUTE (Active)</option>
                      <option value="DELAYED">DELAYED</option>
                      <option value="INACTIVE">INACTIVE</option>
                      <option value="MAINTENANCE">MAINTENANCE</option>
                    </>
                  ) : (
                    <>
                      <option value="Active">Active</option>
                      <option value="Suspended">Suspended</option>
                    </>
                  )}
                </select>
              </div>

              <div className="pt-3 flex gap-2">
                <button
                  type="button"
                  onClick={() => setCrudModalOpen(false)}
                  className="btn btn-secondary btn-sm flex-1 text-xs"
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary btn-sm flex-1 text-xs shadow-md">
                  {crudMode === "add" ? "Save Record" : "Update Record"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ═══════════════════════════════════════════════════════════════════
          DELETE CONFIRMATION WARNING MODAL
          ═══════════════════════════════════════════════════════════════════ */}
      {deleteModalOpen && itemToDelete && (
        <div className="modal-overlay" onClick={() => setDeleteModalOpen(false)}>
          <div
            className="modal-content max-w-sm p-6 text-center animate-[modalSlideUp_0.25s_ease-out] relative"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="w-12 h-12 rounded-2xl bg-red-100 text-red-600 flex items-center justify-center mx-auto mb-4">
              <AlertTriangle className="h-6 w-6" />
            </div>
            <h3 className="text-lg font-bold text-[var(--navy)] font-display">
              Confirm Deletion
            </h3>
            <p className="text-xs text-[var(--text-secondary)] mt-2 leading-relaxed">
              Are you sure you want to permanently delete <strong>{itemToDelete.name}</strong>? This action cannot be undone.
            </p>
            <div className="mt-6 flex gap-2.5">
              <button
                type="button"
                onClick={() => setDeleteModalOpen(false)}
                className="btn btn-secondary btn-sm flex-1 text-xs"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirmDelete}
                className="btn btn-sm flex-1 bg-red-600 hover:bg-red-700 text-white font-semibold text-xs transition-colors shadow-md"
              >
                Yes, Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ═══════════════════════════════════════════════════════════════════
          ADMIN SCANNER TOOL HUD MODAL
          ═══════════════════════════════════════════════════════════════════ */}
      {adminScannerOpen && (
        <div className="modal-overlay" onClick={() => setAdminScannerOpen(false)}>
          <div
            className="modal-content max-w-md p-6 relative animate-[modalSlideUp_0.25s_ease-out]"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              onClick={() => setAdminScannerOpen(false)}
              className="absolute top-4 right-4 flex h-8 w-8 items-center justify-center rounded-full bg-[var(--ice-blue-light)] text-[var(--navy)] hover:bg-[var(--ice-blue)]"
            >
              <X size={16} />
            </button>

            <div className="flex items-center gap-3 pb-3 border-b border-[var(--ice-blue)] mb-4">
              <div className="w-10 h-10 rounded-2xl bg-[var(--sapphire)] text-white flex items-center justify-center shadow-md">
                <Camera size={20} />
              </div>
              <div>
                <h3 className="text-base font-bold text-[var(--navy)] font-display">
                  Admin QR Scanner HUD
                </h3>
                <p className="text-xs font-mono text-[var(--sapphire)]">
                  Bloom Filter Fast-Path Verification (&lt; 200 ns)
                </p>
              </div>
            </div>

            <div className="space-y-4">
              {/* Mock Viewfinder */}
              <div className="relative h-40 rounded-2xl bg-[var(--navy)] flex flex-col items-center justify-center overflow-hidden border-2 border-[var(--sapphire)]">
                <div className="w-24 h-24 border-2 border-dashed border-[var(--ice-blue)] rounded-xl flex items-center justify-center relative">
                  <div className="w-full h-0.5 bg-red-500 absolute top-1/2 -translate-y-1/2 animate-pulse" />
                  <Camera className="h-8 w-8 text-white/40" />
                </div>
                <span className="text-[10px] font-mono text-[var(--powder-blue)] mt-2">
                  Target Dynamic TOTP QR Code
                </span>
              </div>

              {adminScanFeedback && (
                <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold flex items-center gap-2 animate-[modalSlideUp_0.2s_ease-out]">
                  <CheckCircle2 size={16} className="text-emerald-600 shrink-0" />
                  <span>{adminScanFeedback}</span>
                </div>
              )}

              <form onSubmit={handleAdminScanSubmit} className="space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                    Commuter Name
                  </label>
                  <input
                    type="text"
                    required
                    value={adminScanName}
                    onChange={(e) => setAdminScanName(e.target.value)}
                    placeholder="e.g. Mahnoor Tariq"
                    className="input text-xs"
                  />
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                      Roll Number
                    </label>
                    <input
                      type="text"
                      required
                      value={adminScanRoll}
                      onChange={(e) => setAdminScanRoll(e.target.value)}
                      placeholder="FA23-BCS-055"
                      className="input text-xs font-mono"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-[var(--navy)] uppercase tracking-wider mb-1 font-mono">
                      Vehicle Shuttle
                    </label>
                    <select
                      value={adminScanBus}
                      onChange={(e) => setAdminScanBus(e.target.value)}
                      className="input text-xs font-mono"
                    >
                      <option value="BUS-01">BUS-01</option>
                      <option value="BUS-02">BUS-02</option>
                      <option value="BUS-03">BUS-03</option>
                      <option value="BUS-04">BUS-04</option>
                    </select>
                  </div>
                </div>

                <div className="pt-2 flex gap-2">
                  <button
                    type="button"
                    onClick={() => setAdminScannerOpen(false)}
                    className="btn btn-secondary btn-sm flex-1 text-xs"
                  >
                    Close
                  </button>
                  <button
                    type="submit"
                    disabled={adminScanSimulating}
                    className="btn btn-primary btn-sm flex-1 text-xs flex items-center justify-center gap-1.5 shadow-md"
                  >
                    <CheckCircle2 size={14} />
                    <span>{adminScanSimulating ? "Verifying..." : "Verify & Check-In"}</span>
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
