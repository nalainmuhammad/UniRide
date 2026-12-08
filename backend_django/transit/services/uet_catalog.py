"""Database import and safe replacement helpers for verified UET Lahore routes."""
from pathlib import Path
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from core.models import StudentProfile, DriverProfile, User
from transit.models import (
    Attendance,
    Booking,
    Bus,
    DriverAttendance,
    Feedback,
    GpsTelemetryLog,
    Route,
    RouteStop,
    Schedule,
    ServiceDay,
    Stop,
    Waitlist,
)
from transit.services.uet_source import SourceRouteData, parse_uet_route_markdown


DEFAULT_SOURCE_PATH = Path(settings.BASE_DIR).parent / "docs" / "UET_Lahore_Route_Schedule_Source.md"


def make_stop_code(route_sort_order: int, shift_char: str, raw_name: str, existing_codes: set[str], blank_index: int = 0) -> str:
    """Create a deterministic unique internal code <= 40 chars without mutating Stop.name."""
    if raw_name == "UET":
        return "UET-CAMPUS"
    if raw_name == "":
        code = f"UET-R{route_sort_order:02d}-{shift_char}{blank_index:02d}-BLANK"
        existing_codes.add(code)
        return code
    base = f"UET-R{route_sort_order:02d}-S{len(existing_codes) + 1:03d}"
    while base in existing_codes:
        base = f"UET-R{route_sort_order:02d}-S{len(existing_codes) + 2:03d}"
    existing_codes.add(base)
    return base


@transaction.atomic
def clear_old_routes_and_synthetic_data() -> dict:
    """
    Remove all Islamabad/Rawalpindi/FAST routes, stops, schedules, and synthetic cohort data.
    Preserves non-synthetic User, StudentProfile, DriverProfile, and non-synthetic Feedback/Bus records.
    """
    removed = {
        "old_routes": Route.objects.count(),
        "old_stops": Stop.objects.count(),
        "old_route_stops": RouteStop.objects.count(),
        "old_schedules": Schedule.objects.count(),
        "old_gps_logs": GpsTelemetryLog.objects.count(),
        "old_synthetic_students": StudentProfile.objects.filter(is_synthetic=True).count(),
        "old_synthetic_attendance": Attendance.objects.filter(is_synthetic=True).count(),
    }

    # Unlink preserved profiles/feedback/incidents from old city stops/routes/buses before deletion
    StudentProfile.objects.filter(is_synthetic=False).update(
        assigned_route=None,
        assigned_bus=None,
        default_stop=None,
    )
    Feedback.objects.filter(student__student_profile__is_synthetic=False).update(route=None)
    DriverAttendance.objects.all().delete()
    Booking.objects.all().delete()
    Waitlist.objects.all().delete()
    Attendance.objects.all().delete()
    GpsTelemetryLog.objects.all().delete()
    Schedule.objects.all().delete()
    RouteStop.objects.all().delete()
    Route.objects.all().delete()
    Stop.objects.all().delete()
    ServiceDay.objects.all().delete()

    # Delete synthetic student & driver users while keeping non-synthetic interactive accounts intact
    StudentProfile.objects.filter(is_synthetic=True).delete()
    User.objects.filter(username__startswith="demo.").delete()
    DriverProfile.objects.filter(license_number__startswith="SYN-").delete()
    Bus.objects.filter(registration_plate__startswith="SYN-").delete()

    # Remove synthetic/old feedback tied only to synthetic users
    Feedback.objects.filter(student__username__startswith="demo.").delete()

    # Neutralize Islamabad GPS defaults & plates on any remaining legacy demo buses cleanly
    Bus.objects.all().update(current_latitude=None, current_longitude=None, current_speed=0.0, status="INACTIVE")
    for bus in Bus.objects.all():
        if bus.registration_plate.startswith("ICT-"):
            bus.registration_plate = bus.registration_plate.replace("ICT-", "LHR-DEMO-", 1)
            bus.save(update_fields=["registration_plate"])

    cache.clear()
    return removed


@transaction.atomic
def import_uet_catalog(source_path: str | Path | None = None) -> tuple[list[Route], list[SourceRouteData]]:
    """
    Import all 22 approved UET Lahore routes (excluding Route-2A) from docs/UET_Lahore_Route_Schedule_Source.md.
    Preserves exact spellings, blank labels, '0', Urdu/bilingual names, wrapped labels,
    repeated stop occurrences, timings, intervals, and totals. Keeps unapproved coordinates NULL.
    """
    path = Path(source_path or DEFAULT_SOURCE_PATH)
    parsed_routes = parse_uet_route_markdown(path)

    uet_hub_stop, _ = Stop.objects.get_or_create(
        code="UET-CAMPUS",
        defaults={
            "name": "UET",
            "latitude": None,
            "longitude": None,
            "address": "UET Lahore Main Campus",
            "is_blank_label": False,
            "is_active": True,
        },
    )

    created_routes: list[Route] = []
    existing_codes: set[str] = {"UET-CAMPUS"}

    for rdata in parsed_routes:
        if rdata.code == "Route-2A":
            continue
        origin = rdata.morning_stops[0].raw_name if rdata.morning_stops else ""
        destination = rdata.morning_stops[-1].raw_name if rdata.morning_stops else ""

        route_obj = Route.objects.create(
            code=rdata.code,
            name=rdata.code,
            route_number=rdata.code,
            sort_order=rdata.sort_order,
            origin=origin,
            destination=destination,
            morning_total_duration_raw=rdata.morning_total_raw,
            afternoon_total_duration_raw=rdata.afternoon_total_raw,
            total_distance_km=None,
            estimated_duration_min=None,
            polyline_coordinates=[],
            is_active=True,
        )

        # Within a single route, identical non-blank names reuse that route's Stop record so
        # intentional repeated visits stay linked in RouteStop without merging across distinct routes.
        route_local_stops: dict[str, Stop] = {"UET": uet_hub_stop}
        blank_counter = 0

        for shift_dir, rows in (("MORNING", rdata.morning_stops), ("AFTERNOON", rdata.afternoon_stops)):
            shift_char = "M" if shift_dir == "MORNING" else "A"
            for row in rows:
                if row.raw_name == "":
                    blank_counter += 1
                    stop_obj = Stop.objects.create(
                        code=make_stop_code(rdata.sort_order, shift_char, "", existing_codes, blank_counter),
                        name="",
                        latitude=None,
                        longitude=None,
                        address=f"UET Lahore {rdata.code} ({shift_dir.title()} #{row.sequence_order})",
                        is_blank_label=True,
                        is_active=True,
                    )
                else:
                    if row.raw_name not in route_local_stops:
                        stop_code = make_stop_code(rdata.sort_order, shift_char, row.raw_name, existing_codes)
                        route_local_stops[row.raw_name] = Stop.objects.create(
                            code=stop_code,
                            name=row.raw_name,
                            latitude=None,
                            longitude=None,
                            address=f"UET Lahore {rdata.code}",
                            is_blank_label=False,
                            is_active=True,
                        )
                    stop_obj = route_local_stops[row.raw_name]

                RouteStop.objects.create(
                    route=route_obj,
                    stop=stop_obj,
                    shift_direction=shift_dir,
                    sequence_order=row.sequence_order,
                    raw_stop_name=row.raw_name,
                    scheduled_time_raw=row.time_raw,
                    scheduled_time=row.parsed_time,
                    interval_raw=row.interval_raw,
                    interval_minutes=row.parsed_interval_minutes,
                    distance_from_start_km=None,
                    estimated_minutes_from_start=None,
                )

        created_routes.append(route_obj)

    return created_routes, parsed_routes

