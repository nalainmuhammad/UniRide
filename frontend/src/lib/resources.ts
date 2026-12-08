import type { Field, ResourceConfig } from "@/components/RecordManager";
import type { BusTelemetry, TransitRoute, TransitStop, Row } from "./api";
const choices = (values: string[]) =>
  values.map((value) => ({
    value,
    label: value.replaceAll("_", " ").toLowerCase(),
  }));
const text = (name: string, label: string, required = true): Field => ({
  name,
  label,
  required,
});
const number = (name: string, label: string, defaultValue?: number): Field => ({
  name,
  label,
  type: "number",
  default: defaultValue,
});
const active: Field = {
  name: "is_active",
  label: "Active",
  type: "checkbox",
  default: true,
};
export function resources(
  buses: BusTelemetry[],
  routes: TransitRoute[],
  stops: TransitStop[],
  drivers: Row[],
): Record<string, ResourceConfig> {
  const bus: Field = {
    name: "bus",
    label: "Bus",
    type: "select",
    options: buses.map((b) => ({ value: String(b.id), label: b.bus_number })),
  };
  const route: Field = {
    name: "route",
    label: "Route",
    type: "select",
    options: routes.map((r) => ({
      value: String(r.id),
      label: r.code + " · " + r.name,
    })),
  };
  const person: Field = {
    name: "driver",
    label: "Driver",
    type: "select",
    options: drivers.map((d) => ({
      value: String(d.id),
      label: String(d.first_name) + " " + String(d.last_name),
    })),
  };
  const userFields: Field[] = [
    text("username", "Username"),
    text("first_name", "First name"),
    text("last_name", "Last name"),
    { name: "email", label: "Email", type: "email" },
    { name: "phone", label: "Phone", required: false },
    {
      name: "password",
      label: "Password (leave blank to keep existing)",
      type: "password",
    },
    active,
  ];
  const userColumns = [
    { key: "first_name", label: "First name" },
    { key: "last_name", label: "Last name" },
    { key: "username", label: "Username" },
    { key: "email", label: "Email" },
    { key: "is_active", label: "Active" },
  ];
  return {
    students: {
      title: "Students",
      path: "/auth/users/?role=STUDENT",
      columns: [
        { key: "id", label: "ID" },
        ...userColumns.slice(0, 2),
        { key: "student_profile.roll_number", label: "Roll number" },
        { key: "student_profile.department", label: "Department" },
        { key: "student_profile.bus_number", label: "Bus" },
        userColumns[4],
      ],
      fields: [...userFields, text("roll_number", "Roll number")],
      defaults: { role: "STUDENT" },
      archive: true,
      profile: true,
    },
    drivers: {
      title: "Drivers",
      path: "/auth/users/?role=DRIVER",
      columns: [
        { key: "id", label: "ID" },
        ...userColumns.slice(0, 2),
        { key: "driver_profile.license_number", label: "License" },
        { key: "driver_profile.bus_number", label: "Assigned bus" },
        userColumns[4],
      ],
      fields: userFields,
      defaults: { role: "DRIVER" },
      archive: true,
      profile: true,
    },
    buses: {
      title: "Fleet",
      path: "/transit/buses/",
      columns: [
        { key: "bus_number", label: "Bus" },
        { key: "registration_plate", label: "Registration" },
        { key: "capacity", label: "Seats" },
        { key: "current_occupancy", label: "Aboard" },
        { key: "status", label: "Status" },
        { key: "is_active", label: "Active" },
      ],
      fields: [
        text("bus_number", "Bus number"),
        text("registration_plate", "Registration plate"),
        number("capacity", "Capacity", 50),
        text("model_name", "Vehicle model"),
        {
          name: "status",
          label: "Status",
          type: "select",
          options: choices(["INACTIVE", "EN_ROUTE", "DELAYED", "MAINTENANCE"]),
          default: "INACTIVE",
        },
        active,
      ],
      archive: true,
    },
    routes: {
      title: "Routes",
      path: "/transit/routes/",
      columns: [
        { key: "code", label: "Code" },
        { key: "name", label: "Route" },
        { key: "origin", label: "Origin" },
        { key: "destination", label: "Destination" },
        { key: "morning_total_duration_raw", label: "Morning total" },
        { key: "afternoon_total_duration_raw", label: "Afternoon total" },
      ],
      fields: [
        text("code", "Route code"),
        text("name", "Route name"),
        text("origin", "Origin"),
        text("destination", "Destination"),
        { name: "morning_total_duration_raw", label: "Morning total (raw)", required: false },
        { name: "afternoon_total_duration_raw", label: "Afternoon total (raw)", required: false },
        active,
      ],
      archive: true,
    },
    stops: {
      title: "Stops",
      path: "/transit/stops/",
      columns: [
        { key: "code", label: "Code" },
        { key: "name", label: "Stop" },
        { key: "latitude", label: "Latitude" },
        { key: "longitude", label: "Longitude" },
        { key: "address", label: "Address" },
      ],
      fields: [
        text("code", "Stop code"),
        { name: "name", label: "Stop name", required: false },
        { name: "latitude", label: "Latitude", type: "number", required: false },
        { name: "longitude", label: "Longitude", type: "number", required: false },
        text("address", "Address", false),
        active,
      ],
      archive: true,
    },
    "route-stops": {
      title: "Route stops",
      path: "/transit/route-stops/",
      columns: [
        { key: "route", label: "Route ID" },
        { key: "shift_direction", label: "Shift" },
        { key: "sequence_order", label: "Order" },
        { key: "raw_stop_name", label: "Stop" },
        { key: "scheduled_time_raw", label: "Time" },
        { key: "interval_raw", label: "Interval" },
      ],
      fields: [
        route,
        {
          name: "shift_direction",
          label: "Shift direction",
          type: "select",
          options: choices(["MORNING", "AFTERNOON"]),
        },
        {
          name: "stop_id",
          label: "Stop",
          type: "select",
          options: stops.map((s) => ({
            value: String(s.id),
            label: s.name || s.code,
          })),
        },
        number("sequence_order", "Sequence order"),
        { name: "raw_stop_name", label: "Source stop text", required: false },
        { name: "scheduled_time_raw", label: "Source time", required: false },
        { name: "interval_raw", label: "Source interval", required: false },
      ],
    },
    schedules: {
      title: "Schedules",
      path: "/transit/schedules/",
      columns: [
        { key: "route_name", label: "Route" },
        { key: "bus_details.bus_number", label: "Bus" },
        { key: "driver_name", label: "Driver" },
        { key: "shift_type", label: "Shift" },
        { key: "departure_time", label: "Departure" },
        { key: "operating_days", label: "Days" },
      ],
      fields: [
        bus,
        route,
        person,
        {
          name: "shift_type",
          label: "Shift",
          type: "select",
          options: choices(["MORNING", "AFTERNOON", "EVENING", "SPECIAL"]),
        },
        { name: "departure_time", label: "Departure", type: "time" },
        { name: "expected_arrival_time", label: "Arrival", type: "time" },
        {
          name: "operating_days",
          label: "Operating days",
          default: "Mon,Tue,Wed,Thu,Fri",
        },
        active,
      ],
      archive: true,
    },
    attendance: {
      title: "Attendance",
      path: "/transit/attendance/",
      columns: [
        { key: "date", label: "Date" },
        { key: "student_roll", label: "Roll number" },
        { key: "student_name", label: "Student" },
        { key: "bus_number", label: "Bus" },
        { key: "shift_type", label: "Shift" },
        { key: "status", label: "Status" },
        { key: "verification_method", label: "Method" },
      ],
    },
    "driver-attendance": {
      title: "Driver attendance",
      path: "/transit/driver-attendance/",
      columns: [
        { key: "date", label: "Date" },
        { key: "driver_name", label: "Driver" },
        { key: "schedule", label: "Trip ID" },
        { key: "status", label: "Status" },
        { key: "verification_method", label: "Method" },
        { key: "check_in_time", label: "Check in" },
        { key: "check_out_time", label: "Check out" },
      ],
    },
    bookings: {
      title: "Reservations",
      path: "/transit/bookings/",
      columns: [
        { key: "booking_date", label: "Travel date" },
        { key: "bus_number", label: "Bus" },
        { key: "shift_type", label: "Shift" },
        { key: "seat_number", label: "Seat" },
        { key: "status", label: "Status" },
      ],
    },
    waitlist: {
      title: "Waitlist",
      path: "/transit/waitlist/",
      columns: [
        { key: "booking_date", label: "Date" },
        { key: "schedule", label: "Trip ID" },
        { key: "bus", label: "Bus ID" },
        { key: "priority_score", label: "Priority" },
        { key: "created_at", label: "Requested" },
      ],
    },
    feedback: {
      title: "Feedback",
      path: "/transit/feedbacks/",
      columns: [
        { key: "student_name", label: "Student" },
        { key: "rating", label: "Rating" },
        { key: "category", label: "Category" },
        { key: "comment", label: "Comment" },
        { key: "sentiment_label", label: "Sentiment" },
      ],
    },
    notifications: {
      title: "Announcements",
      path: "/auth/notifications/",
      columns: [
        { key: "title", label: "Title" },
        { key: "message", label: "Message" },
        { key: "target_role", label: "Audience" },
        { key: "created_at", label: "Published" },
        { key: "is_read", label: "Read" },
      ],
    },
    incidents: {
      title: "Incidents",
      path: "/auth/incidents/",
      columns: [
        { key: "driver_name", label: "Reported by" },
        { key: "alert_type", label: "Type" },
        { key: "severity", label: "Severity" },
        { key: "description", label: "Description" },
        { key: "is_resolved", label: "Resolved" },
      ],
    },
  };
}
export function profileFields(
  role: string,
  buses: BusTelemetry[],
  routes: TransitRoute[],
  stops: TransitStop[],
): Field[] {
  const bus: Field = {
    name: "assigned_bus",
    label: "Assigned bus",
    type: "select",
    required: false,
    options: buses.map((b) => ({ value: String(b.id), label: b.bus_number })),
  };
  if (role === "DRIVER")
    return [
      text("license_number", "License number"),
      number("experience_years", "Experience in years"),
      bus,
    ];
  return [
    text("roll_number", "Roll number"),
    text("department", "Department", false),
    number("semester", "Semester"),
    text("address", "Address", false),
    text("emergency_contact", "Emergency contact", false),
    bus,
    {
      name: "assigned_route",
      label: "Assigned route",
      type: "select",
      required: false,
      options: routes.map((r) => ({ value: String(r.id), label: r.name })),
    },
    {
      name: "default_stop",
      label: "Pickup stop",
      type: "select",
      required: false,
      options: stops.map((s) => ({ value: String(s.id), label: s.name })),
    },
    {
      name: "bus_pass_active",
      label: "Transport pass active",
      type: "checkbox",
    },
  ];
}
