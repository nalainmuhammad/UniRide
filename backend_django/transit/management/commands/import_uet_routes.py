"""Import verified UET Lahore routes from docs/UET_Lahore_Route_Schedule_Source.md (excluding Route-2A)."""
from django.core.management.base import BaseCommand
from transit.services.uet_catalog import clear_old_routes_and_synthetic_data, import_uet_catalog


class Command(BaseCommand):
    help = "Clear incorrect Islamabad/Rawalpindi route records and import the exact UET Lahore timetable."

    def add_arguments(self, parser):
        parser.add_argument("--source", default=None, help="Optional override path to UET markdown source.")

    def handle(self, *args, **options):
        removed = clear_old_routes_and_synthetic_data()
        routes, _ = import_uet_catalog(options.get("source"))
        self.stdout.write(
            self.style.SUCCESS(
                f"Cleared old routes={removed['old_routes']}, stops={removed['old_stops']}. "
                f"Imported {len(routes)} verified UET Lahore routes (Route-2A excluded)."
            )
        )

