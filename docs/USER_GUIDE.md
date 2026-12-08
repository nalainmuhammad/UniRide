# UniRide walkthrough

Open http://127.0.0.1:3000 after starting the local services. Use the generated
account names and password in `.local/demo-credentials.json`.

## Transport office

1. Open **Students** or **Drivers** to search, add or edit accounts. Student
   **Profile** opens route, bus, pickup stop, contact details and pass activation.
   A bus must serve the chosen route, and its assigned capacity cannot be exceeded.
2. Manage fleet, routes, stops, route-stop order and schedules. Set departure and
   arrival times and comma-separated operating days such as Mon,Tue,Wed,Thu,Fri.
   Conflicting bus/driver schedules are rejected.
3. **Attendance → Mark trip attendance** loads the assigned/confirmed passenger
   roster. Select statuses and save the batch. **Individual correction** supports
   a student account ID. The directory shows those IDs.
4. **Driver shifts → Mark driver attendance** supports present, late, absent and
   leave records per scheduled trip.
5. **Announcements** publishes messages to the selected role. **Incidents** lets
   the office resolve driver reports.
6. **Reports** exports the full selected rows as CSV or Excel. PDF contains a
   printable summary; directory PDFs show at most the first 100 records.
7. **Analytics & labs** runs Random Forest demand forecasts (for morning routes
   with historical attendance), Logistic Regression absence risk, DBSCAN
   bottleneck analysis (`PAUSED_AWAITING_COORDINATES` while UET stop coordinates
   remain unapproved), and VADER sentiment analysis.
8. **Route planning (`Plan a connection`)** computes Dijkstra timetable paths across
   verified UET `Route-1..22` morning/afternoon stops and tests Trie + BK-Tree
   bilingual stop autocomplete (`Qainchi قینچی`). K-D nearest-stop spatial
   matching reports `UNAVAILABLE_NO_COORDINATES` until stop coordinates are
   approved.

## Student

Sign in as the demo student or register a new student account. New accounts need a
transport-office route/bus assignment to use an assigned-route pass. Reservations
can also authorize a valid trip.

Open **Plan a journey**, choose a trip, then **Reserve seat**. A full trip places
you on its waitlist. Cancel from **My reservations**; the next eligible waitlisted
student is promoted. The return trip has its own seats.

Open **Boarding pass** immediately before boarding. Show the rolling QR code to
the assigned driver. A screenshot or printed pass expires in 30 seconds; refresh
the pass rather than reusing an old image. View your own attendance, announcements,
feedback and profile in the workspace.

## Driver

Open an assigned trip, start the shift and scan the student's QR code. Camera
access requires browser permission; a current boarding token can also be pasted.
Expired, duplicate, wrong-trip and unauthorized scans are rejected.

A network failure may retain a scan locally as pending. It is never counted as
attendance before server verification. Expired queued tokens need a fresh scan or
an administrator's manual correction; offline mode does not bypass expiry.

In **Location sharing**, choose the trip and start sharing. Location is transmitted
while the page stays open; stop sharing when finished. End the shift to complete
its reservations and reset occupancy. Report a breakdown or emergency from
**Report an incident**; this creates an internal transport-office notification.

## Demonstrate GPS without hardware

Run a bounded, explicitly labeled simulation in a separate PowerShell terminal:

```powershell
$env:ENABLE_SIMULATOR='True'
.\.venv\Scripts\python.exe backend_django/manage.py simulate_gps --schedule 1 --seconds 60
```

Replace 1 with an active trip ID from your schedule list. The route needs at least
two stops. The command writes SIMULATED GPS observations and stops automatically.
The historical dataset is labeled SYNTHETIC. Neither is presented as a physical
bus measurement.

