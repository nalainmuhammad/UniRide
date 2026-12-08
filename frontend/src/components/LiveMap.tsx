"use client";
import { useEffect, useRef } from "react";
import type * as Leaflet from "leaflet";
import type { BusTelemetry, TransitRoute, TransitStop } from "@/lib/api";

const UET_LAHORE_COORDS: [number, number] = [31.57993, 74.3561];

interface Props {
  buses: BusTelemetry[];
  routes: TransitRoute[];
  stops: TransitStop[];
  selectedBusId?: number | null;
  onSelectBus?: (bus: BusTelemetry) => void;
  onSelectStop?: (stop: TransitStop) => void;
}

export default function LiveMap({
  buses,
  routes,
  stops,
  selectedBusId,
  onSelectBus,
  onSelectStop,
}: Props) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<Leaflet.Map | null>(null);
  const layer = useRef<Leaflet.LayerGroup | null>(null);
  const mappedStops = stops.filter(
    (s) => typeof s.latitude === "number" && typeof s.longitude === "number",
  );
  const unmappedCount = stops.length - mappedStops.length;

  useEffect(() => {
    let disposed = false;
    void import("leaflet").then((L) => {
      if (disposed || !container.current) return;
      if (!map.current) {
        map.current = L.map(container.current).setView(UET_LAHORE_COORDS, 12);
        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
          attribution: "&copy; OpenStreetMap contributors",
          maxZoom: 19,
        }).addTo(map.current);
      }
      layer.current?.remove();
      layer.current = L.layerGroup().addTo(map.current);
      const popup = (title: string, detail: string) => {
        const element = document.createElement("div");
        const strong = document.createElement("strong");
        strong.textContent = title;
        const p = document.createElement("p");
        p.textContent = detail;
        element.append(strong, p);
        return element;
      };

      // Always anchor verified UET Lahore Main Campus marker cleanly
      L.circleMarker(UET_LAHORE_COORDS, {
        radius: 8,
        color: "#000926",
        fillColor: "#0F52BA",
        fillOpacity: 1,
        weight: 2,
      })
        .bindPopup(
          popup(
            "UET Lahore Main Campus",
            "Verified campus center (31.57993° N, 74.35610° E)",
          ),
        )
        .addTo(layer.current);

      routes.forEach((route, index) => {
        const stopCoords =
          route.route_stops
            ?.filter(
              (r) =>
                typeof r.stop.latitude === "number" &&
                typeof r.stop.longitude === "number",
            )
            .map((r) => [r.stop.latitude!, r.stop.longitude!] as [number, number]) ||
          [];
        const coordinates = route.polyline_coordinates?.length
          ? route.polyline_coordinates
          : stopCoords;
        if (coordinates.length >= 2) {
          const detail =
            typeof route.total_distance_km === "number"
              ? `Schematic route • ${route.total_distance_km} km`
              : `UET Lahore timetable • ${route.origin || "Origin"} → ${route.destination || "UET"}`;
          L.polyline(coordinates, {
            color: ["#0F52BA", "#5589b8", "#000926"][index % 3],
            weight: 3,
            opacity: 0.65,
          })
            .bindPopup(popup(route.name, detail))
            .addTo(layer.current!);
        }
      });

      mappedStops.forEach((stop) => {
        L.circleMarker([stop.latitude!, stop.longitude!], {
          radius: 4,
          color: "#0F52BA",
          fillColor: "#fff",
          fillOpacity: 1,
          weight: 2,
        })
          .bindPopup(popup(stop.name || "[Blank stop]", stop.address))
          .on("click", () => onSelectStop?.(stop))
          .addTo(layer.current!);
      });

      const mappedBuses = buses.filter(
        (bus) =>
          typeof bus.current_latitude === "number" &&
          typeof bus.current_longitude === "number",
      );
      mappedBuses.forEach((bus) => {
        const stale =
          Date.now() - new Date(bus.last_telemetry_at).getTime() > 30000;
        const marker = L.circleMarker(
          [bus.current_latitude!, bus.current_longitude!],
          {
            radius: bus.id === selectedBusId ? 12 : 8,
            color: "#fff",
            weight: 2,
            fillColor: stale ? "#7b8b8f" : "#153f68",
            fillOpacity: 1,
          },
        );
        marker
          .bindPopup(
            popup(
              bus.bus_number,
              (bus.telemetry_source === "SIMULATED"
                ? "SIMULATED position • "
                : bus.telemetry_source === "SYNTHETIC"
                  ? "SYNTHETIC history • "
                  : stale
                    ? "Last known position • "
                    : "Live position • ") +
                bus.current_occupancy +
                "/" +
                bus.capacity +
                " aboard • " +
                new Date(bus.last_telemetry_at).toLocaleTimeString(),
            ),
          )
          .on("click", () => onSelectBus?.(bus))
          .addTo(layer.current!);
      });

      const selected = mappedBuses.find((b) => b.id === selectedBusId);
      if (selected) {
        map.current.panTo([
          selected.current_latitude!,
          selected.current_longitude!,
        ]);
      }
      map.current.invalidateSize();
    });
    return () => {
      disposed = true;
    };
  }, [buses, routes, stops, mappedStops, selectedBusId, onSelectBus, onSelectStop]);

  useEffect(
    () => () => {
      map.current?.remove();
      map.current = null;
    },
    [],
  );

  return (
    <div>
      {unmappedCount > 0 && (
        <p className="small" style={{ marginBottom: 8 }}>
          Centered on UET Lahore Main Campus. {unmappedCount} stops currently
          have unverified/null coordinates pending approval and are omitted from
          map plotting.
        </p>
      )}
      <div
        ref={container}
        className="map-canvas"
        aria-label="UET Lahore campus routes and last known bus positions"
      />
    </div>
  );
}
