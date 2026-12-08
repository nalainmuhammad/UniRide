"""Explicit, bounded GPS demonstration. Never runs automatically at server startup."""
import time
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from transit.models import Schedule, Bus
from telemetry.services import publish_position

class Command(BaseCommand):
    help="Stream labeled simulated GPS along one scheduled route."
    def add_arguments(self,parser):
        parser.add_argument("--schedule",type=int,required=True)
        parser.add_argument("--seconds",type=int,default=60)
        parser.add_argument("--interval",type=float,default=2)
    def handle(self,*args,**options):
        if not settings.ENABLE_SIMULATOR:
            raise CommandError("Set ENABLE_SIMULATOR=True explicitly for this demonstration.")
        if not 1<=options["seconds"]<=3600 or not 1<=options["interval"]<=60:
            raise CommandError("Use 1–3600 seconds and a 1–60 second interval.")
        trip=Schedule.objects.select_related("driver","bus").filter(pk=options["schedule"],is_active=True).first()
        if not trip:
            raise CommandError("Choose an existing active schedule ID.")
        points=[r.stop for r in trip.route.route_stops.select_related("stop").order_by("shift_direction","sequence_order") if r.stop.latitude is not None and r.stop.longitude is not None]
        if len(points)<2:
            raise CommandError("Route needs at least two stops with approved GPS coordinates.")
        start=time.monotonic()
        try:
            while time.monotonic()-start<options["seconds"]:
                progress=(time.monotonic()-start)/10
                index=int(progress)%(len(points)-1)
                fraction=progress%1
                a,b=points[index:index+2]
                publish_position(trip.driver,trip.bus_id,a.latitude+(b.latitude-a.latitude)*fraction,
                    a.longitude+(b.longitude-a.longitude)*fraction,25,trip.id,source="SIMULATED")
                time.sleep(options["interval"])
        finally:
            Bus.objects.filter(pk=trip.bus_id).update(current_speed=0,status="INACTIVE")
        self.stdout.write("Simulation finished. GPS observations remain explicitly labeled SIMULATED.")

