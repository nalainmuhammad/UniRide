"""Explicitly authenticated exports, scoped to the caller's role and ownership."""
import csv
import io
from django.http import HttpResponse, StreamingHttpResponse
from django.db.models import Count, Q
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, ValidationError
from .views import AttendanceViewSet
from .models import Bus, DriverAttendance
from core.models import StudentProfile, DriverProfile


def safe_cell(value):
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def export_report(request):
    kind = request.query_params.get("kind", "attendance")
    output = request.query_params.get("format", "csv")
    if kind not in ("attendance", "driver_attendance") and not request.user.is_fleet_admin:
        raise PermissionDenied("Only administrators can export fleet and student directories.")
    if kind == "attendance":
        view = AttendanceViewSet()
        view.request = request
        queryset = view.get_queryset()
        fields = ["student__student_profile__roll_number", "student__first_name", "student__last_name", "bus__bus_number", "date", "schedule__shift_type", "status", "boarded_at", "verification_method"]
    elif kind == "driver_attendance":
        if request.user.is_student:
            raise PermissionDenied("Driver reports require a staff account.")
        queryset = DriverAttendance.objects.select_related("driver", "schedule__bus")
        if not request.user.is_fleet_admin:
            queryset = queryset.filter(driver=request.user)
        from datetime import date
        for key, lookup in [("from","date__gte"),("to","date__lte")]:
            if request.query_params.get(key):
                try:
                    queryset = queryset.filter(**{lookup:date.fromisoformat(request.query_params[key])})
                except ValueError:
                    raise ValidationError("Date filters must use YYYY-MM-DD.")
        fields = ["date", "driver__first_name", "driver__last_name", "schedule__bus__bus_number", "schedule__shift_type", "status", "check_in_time", "check_out_time", "verification_method"]
    elif kind == "students":
        queryset = StudentProfile.objects.select_related("user", "assigned_bus", "assigned_route")
        fields = ["roll_number", "user__first_name", "user__last_name", "department", "semester", "assigned_bus__bus_number", "assigned_route__name", "bus_pass_active"]
    elif kind == "drivers":
        queryset = DriverProfile.objects.select_related("user", "assigned_bus")
        fields = ["user__first_name", "user__last_name", "license_number", "experience_years", "assigned_bus__bus_number"]
    elif kind == "fleet":
        queryset = Bus.objects.all()
        fields = ["bus_number", "registration_plate", "capacity", "status", "current_occupancy"]
    else:
        raise ValidationError("Unknown report type.")
    rows = queryset.values_list(*fields).iterator(chunk_size=2000)
    headers = [f.replace("__", " / ").replace("_", " ").title() for f in fields]
    if output == "csv":
        class Echo:
            def write(self, value):
                return value
        writer = csv.writer(Echo())
        def stream():
            yield writer.writerow(headers)
            for row in rows:
                yield writer.writerow([safe_cell(v) for v in row])
        response = StreamingHttpResponse(stream(), content_type="text/csv; charset=utf-8")
    elif output == "xlsx":
        from openpyxl import Workbook
        book = Workbook(write_only=True)
        sheet = book.create_sheet("UniRide report")
        sheet.append(headers)
        for row in rows:
            sheet.append([safe_cell(value) for value in row])
        buffer = io.BytesIO()
        book.save(buffer)
        response = HttpResponse(buffer.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    elif output == "pdf":
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        buffer = io.BytesIO()
        styles = getSampleStyleSheet()
        story = [Paragraph(f"UniRide | {kind.title()} summary", styles["Title"]), Paragraph(f"Records in selection: {queryset.count():,}. Export CSV or Excel for complete row-level data.", styles["Normal"]), Spacer(1, 20)]
        if kind == "attendance":
            summary = queryset.order_by("date").values("date").annotate(present=Count("id", filter=Q(status="PRESENT")), late=Count("id", filter=Q(status="LATE")), absent=Count("id", filter=Q(status="ABSENT")))
            data = [["Date", "Present", "Late", "Absent"], *[[str(r["date"]), r["present"], r["late"], r["absent"]] for r in summary]]
        else:
            data = [headers, *[[safe_cell(v)[:38] for v in row] for row in list(queryset.values_list(*fields)[:100])]]
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12324a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#edf4f7")])]))
        story.append(table)
        SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=24, rightMargin=24).build(story)
        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    else:
        raise ValidationError("Choose csv, xlsx, or pdf.")
    response["Content-Disposition"] = f'attachment; filename="uniride-{kind}.{output}"'
    return response
