#!/usr/bin/env python3
"""
build_western_brt_gtfs.py -- GTFS for an ASSUMED Western Avenue BRT, to compare
with the Circle Line. There's no official design: CTA and CDOT's 2025 Bus
Priority Corridor Study names Western from Howard to 79th; the rest is assumed.

  * stops: build/western_brt_stops.csv -- every mile (where Western crosses an
    arterial, from OpenStreetMap) and at each L and Metra station on Western; a
    mile stop within 400 m of a station is that station
  * service: every 10 minutes both ways, 04:00 to 25:00, every day
  * speed: 15 mph average including stops, on the distance between stops

Writes into $BTT/analysis/r5r_network_inputs/:

  western-brt-gtfs.zip          the BRT
  cta-nox49-gtfs.zip            today's CTA feed without the X49 Western Express,
                                which the BRT replaces (#49 and #49B keep running)
  cta-nopurple-nox49-gtfs.zip   the same, also without the Purple Line (for
                                Circle + BRT; build_circle_gtfs.py makes the
                                no-Purple feed)

Also writes build/western_brt_pattern.json (stops and minutes, for the station
list) and data/western_brt.json (the line, for the planner's map).

Usage:  python3 build/build_western_brt_gtfs.py
"""
import csv, io, json, math, os, zipfile
from pathlib import Path

from gtfs_util import drop_routes

HERE = Path(__file__).resolve().parent          # build/
BTT = Path(os.environ.get("BTT", Path.home() / "Sites/BuildTheTunnel"))
INPUTS = BTT / "analysis/r5r_network_inputs"
STOPS = HERE / "western_brt_stops.csv"

MPH = 15
HEADWAY = 10                     # minutes
START, END = 4 * 60, 25 * 60     # first and last departures from each end


def dist_mi(a, b):
    """Great-circle distance in miles between two (lat, lon) points."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(h))


def hms(sec):
    sec = int(round(sec))
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def slug(name):
    return "wbrt-" + "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-").replace("--", "-")


def main():
    stops = list(csv.DictReader(open(STOPS)))           # north to south
    for s in stops:
        s["lat"], s["lon"], s["id"] = float(s["lat"]), float(s["lon"]), slug(s["name"])
    # Seconds from the north end to each stop at MPH.
    off, t = [0.0], 0.0
    for a, b in zip(stops, stops[1:]):
        t += dist_mi((a["lat"], a["lon"]), (b["lat"], b["lon"])) / MPH * 3600
        off.append(t)
    total = off[-1]

    trips, times = [], []
    for direction, label in ((0, "SB"), (1, "NB")):
        seq = stops if direction == 0 else stops[::-1]
        offs = off if direction == 0 else [total - x for x in off[::-1]]
        for dep in range(START, END + 1, HEADWAY):
            tid = f"WBRT_{label}_{dep // 60:02d}{dep % 60:02d}"
            trips.append(["WBRT", "DAILY", tid, seq[-1]["name"], direction])
            for i, (s, o) in enumerate(zip(seq, offs), 1):
                times.append([tid, hms(dep * 60 + o), hms(dep * 60 + o), s["id"], i])
    files = {
        "agency.txt": [["agency_id", "agency_name", "agency_url", "agency_timezone"],
                       ["WBRT", "Western Avenue BRT (assumed)", "https://circle.stevevance.net", "America/Chicago"]],
        "routes.txt": [["route_id", "agency_id", "route_short_name", "route_long_name", "route_type", "route_color", "route_text_color"],
                       ["WBRT", "WBRT", "WBRT", "Western Avenue BRT (assumed)", 3, "D9480F", "FFFFFF"]],
        "calendar.txt": [["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"],
                         ["DAILY", 1, 1, 1, 1, 1, 1, 1, "20260101", "20261231"]],
        "stops.txt": [["stop_id", "stop_name", "stop_lat", "stop_lon"]]
                     + [[s["id"], s["name"], s["lat"], s["lon"]] for s in stops],
        "trips.txt": [["route_id", "service_id", "trip_id", "trip_headsign", "direction_id"]] + trips,
        "stop_times.txt": [["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"]] + times,
        "feed_info.txt": [["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version"],
                          ["Steven Vance (assumed service)", "https://circle.stevevance.net", "en", "20260101", "20261231", "western-brt-assumed"]],
    }
    with zipfile.ZipFile(INPUTS / "western-brt-gtfs.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for fn, rows in files.items():
            buf = io.StringIO()
            csv.writer(buf, lineterminator="\n").writerows(rows)
            z.writestr(fn, buf.getvalue())
    miles = sum(dist_mi((a["lat"], a["lon"]), (b["lat"], b["lon"])) for a, b in zip(stops, stops[1:]))
    print(f"wrote western-brt-gtfs.zip: {len(stops)} stops, {len(trips)} trips, "
          f"{miles:.1f} mi in {total / 60:.0f} min end to end")

    drop_routes(INPUTS / "cta-gtfs.zip", INPUTS / "cta-nox49-gtfs.zip", ["X49"], "X49")
    drop_routes(INPUTS / "cta-nopurple-gtfs.zip", INPUTS / "cta-nopurple-nox49-gtfs.zip", ["X49"], "X49")

    # The line for the planner's map and route drawing: [[lon, lat], ...] north to south.
    SITE = HERE.parent
    (SITE / "data/western_brt.json").write_text(json.dumps(
        {"line": [[round(s["lon"], 6), round(s["lat"], 6)] for s in stops]}, separators=(",", ":")))
    (HERE / "western_brt_pattern.json").write_text(json.dumps({"stations": [
        {"id": s["id"], "name": s["name"], "lat": s["lat"], "lon": s["lon"], "station": s["station"],
         "min": round(o / 60, 1)} for s, o in zip(stops, off)]}, indent=1))


if __name__ == "__main__":
    main()
