#!/usr/bin/env python3
"""
build_circle_gtfs.py -- Build GTFS feeds for Jeff Sriver's proposed CTA Circle
Line (a re-routed, extended Purple Line) from his DRAFT 26-Aug-2026 materials
in build/jeff/:

  * the conceptual schedule (xlsx): run times between stations, both phases,
    both directions (times include dwell, rounded to the minute)
  * the new-infrastructure GeoJSON: locations of the new stations

Writes into $BTT/analysis/r5r_network_inputs/:

  circle-south-gtfs.zip   South Segment: Linden - State St subway - Orange Line
                          - new link - Pink Line (Paulina) - Ashland/Lake
  circle-full-gtfs.zip    North & South Segments: on from Ashland/Lake in a new
                          Ashland subway to a lower platform at North/Clybourn
  cta-nopurple-gtfs.zip   today's CTA feed minus the Purple Line, which the
                          Circle Line replaces (Linden-Howard shuttle and the
                          Purple Line Express via the Loop)

Service (from the schedule's header): 10 trains/hr peak, 6 trains/hr off-peak,
04:00 to 25:00, every day. Peak = 06:00-09:30 and 15:00-19:00 (assumed).

Not modeled (they need edits to the Metra feed): the new Metra infill stations
in Jeff's GeoJSON (Ashland on the BNSF and Heritage Corridor, Archer on the
Rock Island/SouthWest Service, Ashland-Ogden on UP-W/MD-W/MD-N/NCS, a relocated
Clybourn on UP-N/UP-NW), and the new Brown Line platform at North/Clybourn.

Usage:  python3 build/build_circle_gtfs.py
"""
import csv, io, json, os, re, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent          # build/
SITE = HERE.parent                              # the site: data/ is served from here
# BuildTheTunnel checkout: its planner data, GTFS inputs and shared r5r scripts.
BTT = Path(os.environ.get("BTT", Path.home() / "Sites/BuildTheTunnel"))
JEFF = HERE / "jeff"
XLSX = JEFF / "CTA Circle Line (Purple Line extension) Conceptual Schedule - DRAFT 26-Aug-2026.xlsx"
GEOJSON = JEFF / "circle line full new infra - DRAFT 26-Aug-2026.geojson"
INPUTS = BTT / "analysis/r5r_network_inputs"
CTA = INPUTS / "cta-gtfs.zip"

PEAKS = [(6 * 60, 9 * 60 + 30), (15 * 60, 19 * 60)]
START, END = 4 * 60, 25 * 60
PEAK_HW, OFF_HW = 6, 10

# Schedule station name -> (stop_id, display name, lat, lon source).
# Existing stations take CTA parent-station coordinates (cta:<id>);
# new stations take Jeff's GeoJSON point (geo:<property name>).
STATIONS = {
    "Linden": "cta:41050", "Central": "cta:41250", "Noyes": "cta:40400",
    "Foster": "cta:40520", "Davis": "cta:40050", "Dempster": "cta:40690",
    "Main": "cta:40270", "South Blvd": "cta:40840", "Howard": "cta:40900",
    "Wilson": "cta:40540", "Belmont": "cta:41320", "Fullerton": "cta:41220",
    "North/Clybourn": "cta:40650", "Clark/Division": "cta:40630",
    "Chicago/State": "cta:41450", "Grand/State": "cta:40330",
    "Lake/State": "cta:41660", "Monroe/State": "cta:41090",
    "Jackson/State": "cta:40560", "Harrison": "cta:41490",
    "Roosevelt/State": "cta:41400",
    "18th/Clark": "geo:18th/Clark Station",
    "Halsted/Archer": "cta:41130", "Ashland/Archer": "cta:41060",
    "Blue Island/Cermak": "geo:Blue Island - Cermak Station",
    "18th/Paulina": "cta:40830",
    "Roosevelt - IMD": "geo:Roosevelt Station",
    "Polk - IMD": "cta:41030",
    "IMD - Congress": "geo:Congress - IMD Station",
    "Madison - United Ctr (elevated)": "geo:Madison (elevated) Station",
    "Madison - United Ctr (subway)": "geo:Madison (subway) Station",
    "Ashland/Lake (elevated)": "cta:40170",
    "Ashland/Lake (subway)": "geo:Lake - Kinzie Station",
    "Chicago/Ashland": "geo:Chicago Station",
    "Division/Milwaukee (new lower platform)": "geo:Division - Milwaukee Station",
    "North/Ashland": "geo:North - Ashland - Elston Station",
    # The lower platform sits under the Red Line's North/Clybourn station.
    "North/Clybourn (new lower platform)": "cta:40650",
}

M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def read_cells(path):
    """First sheet of an xlsx as {cell_ref: value} (stdlib only)."""
    z = zipfile.ZipFile(path)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(M + "si"):
            ss.append("".join(t.text or "" for t in si.iter(M + "t")))
    cells = {}
    for c in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(M + "c"):
        v = c.find(M + "v")
        if v is None:
            continue
        cells[c.get("r")] = ss[int(v.text)] if c.get("t") == "s" else v.text
    return cells


def pattern(cells, name_col, time_col, first_row, last_row):
    """[(station, minutes from first stop)] for one direction of one phase."""
    out = []
    for r in range(first_row, last_row + 1):
        name = cells.get(f"{name_col}{r}")
        t = cells.get(f"{time_col}{r}")
        if name and t is not None:
            out.append((name.strip(), round(float(t) * 1440)))
    return out


def slug(name):
    return "circle-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def headways():
    """Departure minutes from the first stop, 04:00 to 25:00."""
    t, out = START, []
    while t <= END:
        out.append(t)
        t += PEAK_HW if any(a <= t < b for a, b in PEAKS) else OFF_HW
    return out


def hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}:00"


def write_feed(path, label, patterns, coords):
    stops, trips, times = {}, [], []
    for direction, (dir_name, pat) in enumerate(patterns):
        headsign = pat[-1][0]
        for dep in headways():
            tid = f"CL_{dir_name}_{hhmm(dep).replace(':', '')[:4]}"
            trips.append(["CL", "DAILY", tid, headsign, direction, f"CL_{dir_name}"])
            for seq, (st, off) in enumerate(pat, 1):
                sid = slug(st)
                stops[sid] = (st, *coords[st])
                times.append([tid, hhmm(dep + off), hhmm(dep + off), sid, seq])
    files = {
        "agency.txt": [["agency_id", "agency_name", "agency_url", "agency_timezone"],
                       ["CIRCLE", "CTA Circle Line (proposed)", "https://tunnel.stevevance.net", "America/Chicago"]],
        "routes.txt": [["route_id", "agency_id", "route_short_name", "route_long_name", "route_type", "route_color", "route_text_color"],
                       ["CL", "CIRCLE", "CL", f"Circle Line ({label})", 1, "522398", "FFFFFF"]],
        "calendar.txt": [["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"],
                         ["DAILY", 1, 1, 1, 1, 1, 1, 1, "20260101", "20261231"]],
        "stops.txt": [["stop_id", "stop_name", "stop_lat", "stop_lon"]]
                     + [[k, v[0], v[1], v[2]] for k, v in sorted(stops.items())],
        "trips.txt": [["route_id", "service_id", "trip_id", "trip_headsign", "direction_id", "shape_id"]] + trips,
        "stop_times.txt": [["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"]] + times,
        "feed_info.txt": [["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version"],
                          ["Steven Vance (schedule: Jeff Sriver, DRAFT 26-Aug-2026)", "https://tunnel.stevevance.net", "en", "20260101", "20261231", "circle-draft-2026-08-26"]],
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, rows in files.items():
            buf = io.StringIO()
            csv.writer(buf, lineterminator="\n").writerows(rows)
            z.writestr(fn, buf.getvalue())
    print(f"wrote {path.name}: {len(stops)} stops, {len(trips)} trips")
    return stops


def drop_purple(src, dst):
    """Copy the CTA feed without route P's trips and stop_times."""
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        trips = zin.read("trips.txt").decode("utf-8-sig").splitlines()
        hdr = next(csv.reader([trips[0]]))
        ri, ti = hdr.index("route_id"), hdr.index("trip_id")
        keep, drop = [trips[0]], set()
        for line in trips[1:]:
            row = next(csv.reader([line]))
            (drop.add(row[ti]) if row[ri] == "P" else keep.append(line))
        zout.writestr("trips.txt", "\n".join(keep) + "\n")
        st = zin.read("stop_times.txt").decode("utf-8-sig").splitlines()
        sti = next(csv.reader([st[0]])).index("trip_id")
        out = [st[0]] + [l for l in st[1:] if l.split(",")[sti] not in drop]
        zout.writestr("stop_times.txt", "\n".join(out) + "\n")
        for name in zin.namelist():
            if name not in ("trips.txt", "stop_times.txt"):
                zout.writestr(name, zin.read(name))
    print(f"wrote {dst.name}: dropped {len(drop)} Purple Line trips")


def main():
    cells = read_cells(XLSX)
    # Southbound/clockwise rows 7-41, northbound/counterclockwise rows 50-84.
    south = [("SB", pattern(cells, "A", "B", 7, 41)), ("NB", pattern(cells, "A", "B", 50, 84))]
    full = [("SB", pattern(cells, "I", "J", 7, 41)), ("NB", pattern(cells, "I", "J", 50, 84))]

    cta = {}
    with zipfile.ZipFile(CTA) as z:
        for row in csv.DictReader(io.TextIOWrapper(z.open("stops.txt"), "utf-8-sig")):
            cta[row["stop_id"]] = (float(row["stop_lat"]), float(row["stop_lon"]))
    geo = {}
    for f in json.load(open(GEOJSON))["features"]:
        if f["geometry"]["type"] == "Point":
            lon, lat = f["geometry"]["coordinates"]
            geo[next(iter(f["properties"]))] = (lat, lon)
    coords = {}
    for name, src in STATIONS.items():
        kind, key = src.split(":", 1)
        coords[name] = cta[key] if kind == "cta" else geo[key]

    for pats in (south, full):
        for _, pat in pats:
            missing = [s for s, _ in pat if s not in coords]
            if missing:
                sys.exit(f"no location for {missing}")

    stops = {}
    stops["south"] = write_feed(INPUTS / "circle-south-gtfs.zip", "South Segment", south, coords)
    stops["full"] = write_feed(INPUTS / "circle-full-gtfs.zip", "North & South Segments", full, coords)
    drop_purple(CTA, INPUTS / "cta-nopurple-gtfs.zip")

    # Station sequences for the planner's map and notes.
    out = {ph: {"stations": [{"id": slug(s), "name": s, "lat": coords[s][0], "lon": coords[s][1], "min": m}
                             for s, m in pats[0][1]]}
           for ph, pats in (("south", south), ("full", full))}
    (HERE / "circle_patterns.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
