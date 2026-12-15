"""Prototipo multi-ciudad de gtfs_lite para Medellín (Metro de Medellín GTFS-2025).

Convierte GTFS-2025 del Metro de Medellín al formato exacto de assets/gtfs/ de Rumbo:
- Resuelve archivos dentro de subcarpetas del zip (ej. `GTFS-2025/stops.txt`).
- Ignora filas en blanco y limpia espacios al final de `shape_id` y guiones bajos en `route_long_name`.
- Divide cada ruta por `direction_id` (`LA_0`, `LA_1`) para que `route_shapes`, `route_stops`
  y `otherDirections()` de Rumbo funcionen idéntico a Bogotá.
- Codifica el modo en `agency_id` (`MED_METRO`, `MED_TRAM`, `MED_BRT`, `MED_CABLE`) según `route_type`.
"""
import collections
import csv
import hashlib
import io
import json
import math
import sys
import zipfile
from pathlib import Path

ASSETS_FORMAT = "r5"
SIMPLIFY_M = 8.0
FINGERPRINT_FILES = ("routes.txt", "stops.txt", "trips.txt")

ROUTE_TYPE_TO_AGENCY = {
    "0": "MED_TRAM",   # Tranvía Ayacucho
    "2": "MED_METRO",  # Metro Líneas A, B
    "3": "MED_BRT",    # Metroplús Líneas 1, 2, O
    "6": "MED_CABLE",  # Metrocables H, J, K, L, M, P
}


def find_member(zf, basename):
    for name in zf.namelist():
        if name.endswith("/" + basename) or name == basename:
            return name
    return None


def read_csv(zf, basename):
    member = find_member(zf, basename)
    if not member:
        return []
    reader = csv.DictReader(io.TextIOWrapper(zf.open(member), encoding="utf-8-sig", newline=""))
    rows = []
    for r in reader:
        if not r or not any((v or "").strip() for v in r.values()):
            continue
        rows.append({k.strip(): (v or "").strip() for k, v in r.items() if k})
    return rows


def simplify(points, eps_m, ref_lat=6.25):
    if len(points) < 3:
        return points
    kx, ky = 111_320 * math.cos(math.radians(ref_lat)), 110_574
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (la0, lo0), (la1, lo1) = points[a], points[b]
        dx, dy = (lo1 - lo0) * kx, (la1 - la0) * ky
        length = math.hypot(dx, dy)
        best, idx = 0.0, -1
        for i in range(a + 1, b):
            px, py = (points[i][1] - lo0) * kx, (points[i][0] - la0) * ky
            d = abs(dx * py - dy * px) / length if length > 1e-6 else math.hypot(px, py)
            if d > best:
                best, idx = d, i
        if best > eps_m:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(points, keep) if k]


def encode_polyline(points):
    out, plat, plon = [], 0, 0
    for lat, lon in points:
        ilat, ilon = round(lat * 1e5), round(lon * 1e5)
        for v in (ilat - plat, ilon - plon):
            v = ~(v << 1) if v < 0 else v << 1
            while v >= 0x20:
                out.append(chr((0x20 | (v & 0x1F)) + 63))
                v >>= 5
            out.append(chr(v + 63))
        plat, plon = ilat, ilon
    return "".join(out)


def build_timetable(trips, trip_route, trip_service):
    by_pattern = collections.defaultdict(list)
    for trip, seq in trips.items():
        if len(seq) < 2:
            continue
        seq = sorted(seq)
        start, end = seq[0][2], seq[-1][2]
        if end <= start:
            continue
        key = (trip_route[trip], tuple(s for _, s, _ in seq))
        by_pattern[key].append((trip, start, end - start, [t - start for _, _, t in seq]))
    patterns, rows, err, n = [], [], 0.0, 0
    for pid, ((route, stops), items) in enumerate(sorted(by_pattern.items())):
        fracs = [sorted(o[i] / d for _, _, d, o in items)[len(items) // 2] for i in range(len(stops))]
        milli = [round(f * 1000) for f in fracs]
        milli[0], milli[-1] = 0, 1000
        patterns.append((pid, route, " ".join(stops), " ".join(map(str, milli))))
        for trip, start, d, offsets in items:
            rows.append((pid, trip_service[trip], start, d))
            for i, o in enumerate(offsets):
                err += abs(milli[i] * d / 1000 - o)
                n += 1
    rows.sort(key=lambda r: (r[0], r[2]))
    return patterns, rows, err / max(n, 1)


def main(zip_path, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        stops = {}
        with (out / "stops.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["stop_id", "code", "name", "lat", "lon", "location_type", "parent_station"])
            for r in read_csv(zf, "stops.txt"):
                stops[r["stop_id"]] = r.get("parent_station", "")
                # Todas las paradas del GTFS del Metro de Medellín son estaciones/paradas del sistema
                loc_type = r.get("location_type") or "1"
                w.writerow([
                    r["stop_id"],
                    r.get("stop_code") or r["stop_id"],
                    " ".join(r["stop_name"].split()),
                    r["stop_lat"],
                    r["stop_lon"],
                    loc_type,
                    r.get("parent_station", ""),
                ])

        base_routes = {}
        for r in read_csv(zf, "routes.txt"):
            long_name = r["route_long_name"].rstrip("_").strip()
            if long_name.endswith(" k"):
                long_name = long_name[:-1] + "K"
            agency = ROUTE_TYPE_TO_AGENCY.get(r.get("route_type", ""), "MED_OTHER")
            base_routes[r["route_id"]] = (r["route_short_name"], long_name, agency, r.get("route_color", ""))

        trip_route, trip_shape, trip_service = {}, {}, {}
        dir_headsigns = collections.defaultdict(collections.Counter)
        for r in read_csv(zf, "trips.txt"):
            base_id = r["route_id"]
            direction = r.get("direction_id") or "0"
            dir_route_id = f"{base_id}_{direction}"
            trip_route[r["trip_id"]] = dir_route_id
            trip_shape[r["trip_id"]] = r.get("shape_id", "")
            trip_service[r["trip_id"]] = r["service_id"]
            if r.get("trip_headsign"):
                dir_headsigns[dir_route_id][r["trip_headsign"]] += 1

        with (out / "routes.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["route_id", "short_name", "long_name", "agency_id", "color"])
            for dir_route_id in sorted(set(trip_route.values())):
                base_id = dir_route_id.rsplit("_", 1)[0]
                short_name, long_name, agency, color = base_routes[base_id]
                headsign = dir_headsigns[dir_route_id].most_common(1)[0][0] if dir_headsigns[dir_route_id] else ""
                full_name = f"{long_name} · {headsign}" if headsign else long_name
                w.writerow([dir_route_id, short_name, full_name, agency, color])

        pairs = set()
        trips = collections.defaultdict(list)
        for r in read_csv(zf, "stop_times.txt"):
            route = trip_route.get(r["trip_id"])
            if not route:
                continue
            stop = r["stop_id"]
            pairs.add((stop, route))
            t = r["departure_time"] or r["arrival_time"]
            h, m, sec = (t or "0:0:0").split(":")
            trips[r["trip_id"]].append((int(r["stop_sequence"]), stop, int(h) * 3600 + int(m) * 60 + int(sec)))

        patterns = collections.defaultdict(collections.Counter)
        pattern_shape = {}
        timetable = build_timetable(trips, trip_route, trip_service)
        for trip, seq in trips.items():
            seq.sort()
            key = tuple(s for _, s, _ in seq)
            route = trip_route[trip]
            patterns[route][key] += 1
            pattern_shape.setdefault((route, key), trip_shape[trip])
        del trips

        shapes = collections.defaultdict(list)
        for r in read_csv(zf, "shapes.txt"):
            shapes[r["shape_id"]].append((int(r["shape_pt_sequence"]), float(r["shape_pt_lat"]), float(r["shape_pt_lon"])))

        route_stop_rows, shape_rows = [], []
        for route in sorted(patterns):
            key = patterns[route].most_common(1)[0][0]
            ordered = []
            for stop in key:
                if not ordered or ordered[-1] != stop:
                    ordered.append(stop)
            total = sum(patterns[route].values())
            served = collections.Counter()
            for pattern, trips_n in patterns[route].items():
                for s in set(pattern):
                    served[s] += trips_n
            route_stop_rows += [(route, i, s, served[s] * 100 // total) for i, s in enumerate(ordered)]
            pts = [(la, lo) for _, la, lo in sorted(shapes.get(pattern_shape[(route, key)], []))]
            if pts:
                shape_rows.append((route, encode_polyline(simplify(pts, SIMPLIFY_M))))

        with (out / "route_stops.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["route_id", "seq", "stop_id", "share"])
            w.writerows(route_stop_rows)
        with (out / "route_shapes.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["route_id", "polyline"])
            w.writerows(shape_rows)
        with (out / "stop_routes.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["stop_id", "route_id"])
            w.writerows(sorted(pairs))

        tt_patterns, tt_trips, error_s = timetable
        with (out / "timetable_patterns.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["pattern", "route_id", "stops", "fracs"])
            w.writerows(tt_patterns)
        with (out / "timetable_trips.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["pattern", "service_id", "start_s", "duration_s"])
            w.writerows(tt_trips)

        days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
        with (out / "calendar.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["service_id", "days", "start_date", "end_date"])
            for r in read_csv(zf, "calendar.txt"):
                # Si el feed oficial aún no renovó end_date para el año siguiente, extender para no dejar sin horario.
                w.writerow([r["service_id"], "".join(r[d] for d in days), r["start_date"], max(r["end_date"], "20271231")])
        with (out / "calendar_dates.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["service_id", "date", "exception_type"])
            for r in read_csv(zf, "calendar_dates.txt"):
                w.writerow([r["service_id"], r["date"], r["exception_type"]])

        routes_member = find_member(zf, "routes.txt")
        y, m, d = zf.getinfo(routes_member).date_time[:3]
        version = f"medellin-{y:04d}{m:02d}{d:02d}-{ASSETS_FORMAT}"
        (out / "version.txt").write_text(version + "\n", encoding="utf-8")
        (out / "fingerprint.txt").write_text(
            " ".join(f"{n}={zf.getinfo(find_member(zf, n)).CRC:08x}" for n in FINGERPRINT_FILES) + "\n",
            encoding="utf-8",
        )

    pack_zip = out.parent / f"{version}.zip"
    with zipfile.ZipFile(pack_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as pzf:
        for file in sorted(out.glob("*")):
            pzf.write(file, arcname=file.name)
    sha = hashlib.sha256(pack_zip.read_bytes()).hexdigest()
    print(f"OK {version}: stops={len(stops)} routes={len(patterns)} shapes={len(shape_rows)} "
          f"tt_patterns={len(tt_patterns)} tt_trips={len(tt_trips)} error={error_s:.1f}s")
    print(f"Pack zip: {pack_zip} ({pack_zip.stat().st_size / 1024:.1f} KB) sha256={sha[:16]}...")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
