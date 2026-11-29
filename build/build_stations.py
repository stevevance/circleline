#!/usr/bin/env python3
"""
build_stations.py -- The Circle Line draft planner's station list:
planner/data/stations.json plus the Circle Line's new stations and the assumed
Western Avenue BRT's stops, and the CrossTowner's and Red Line Extension's
new stations (from the tunnel planner).

A Circle stop within MERGE_M of an existing station is that station (it gets
on_circle and the phases that serve it); otherwise it's a new station with
exists_today false. A BRT stop at an L or Metra station is that station; any
other BRT stop within MERGE_M of a station is that station; the rest are new
stations (exists_today false, on_brt true). Run after build_circle_gtfs.py and
build_western_brt_gtfs.py (it reads build/circle_patterns.json and
build/western_brt_pattern.json).

Writes data/stations.json (the site).

Usage:  python3 build/build_stations.py
"""
import json, math, os
from pathlib import Path

HERE = Path(__file__).resolve().parent          # build/
SITE = HERE.parent                              # the site: data/ is served from here
# BuildTheTunnel checkout: its planner data, GTFS inputs and shared r5r scripts.
BTT = Path(os.environ.get("BTT", Path.home() / "Sites/BuildTheTunnel"))
MERGE_M = 250   # Ashland/Lake's subway platform is ~220 m north of today's station


def dist_m(a, b):
    return math.hypot((a["lat"] - b["lat"]) * 111000, (a["lon"] - b["lon"]) * 83000)


def main():
    # Stations that exist today; the CrossTowner's and the Red Line Extension's
    # new stations are added at the end (boardable only on networks with them),
    # so the Circle's and the BRT's stops merge only into stations that exist.
    planner = json.load(open(BTT / "planner/data/stations.json"))
    stations = [s for s in planner if s["exists_today"]]
    patterns = json.load(open(HERE / "circle_patterns.json"))
    for s in stations:
        s["on_circle"] = False
    added = []
    for phase in ("south", "full"):
        for c in patterns[phase]["stations"]:
            near = min(stations, key=lambda s: dist_m(s, c))
            if dist_m(near, c) <= MERGE_M:
                st = near
            else:
                st = {"id": c["id"], "name": c["name"].replace(" (elevated)", ""), "lat": round(c["lat"], 6), "lon": round(c["lon"], 6),
                      "on_metra": False, "on_cta_rail": False, "on_crosstowner": False, "on_rle": False,
                      "exists_today": False, "wheelchair": 1, "on_circle": False}
                stations.append(st)
                added.append(st["name"])
            st["on_circle"] = True
            st.setdefault("circle_phases", [])
            if phase not in st["circle_phases"]:
                st["circle_phases"].append(phase)
    # The assumed Western Avenue BRT.
    by_name = {st["name"]: st for st in stations}
    for st in stations:
        st["on_brt"] = False
    for b in json.load(open(HERE / "western_brt_pattern.json"))["stations"]:
        if b["station"]:
            st = by_name[b["station"]]
        else:
            near = min(stations, key=lambda s: dist_m(s, b))
            st = near if dist_m(near, b) <= MERGE_M else None
            if st is None:
                st = {"id": b["id"], "name": b["name"], "lat": round(b["lat"], 6), "lon": round(b["lon"], 6),
                      "on_metra": False, "on_cta_rail": False, "on_crosstowner": False, "on_rle": False,
                      "exists_today": False, "wheelchair": 1, "on_circle": False}
                stations.append(st)
                added.append(st["name"])
        st["on_brt"] = True
        # Where the bus stops, when that's off the station's own point (a Metra
        # station beside Western): the map draws the BRT stop there.
        if dist_m(st, b) > 30:
            st["brt_stop"] = [round(b["lat"], 6), round(b["lon"], 6)]
    # The CrossTowner (X1-X6) and Red Line Extension's new stations, as the
    # tunnel planner has them.
    for st in planner:
        if not st["exists_today"] and (st.get("on_crosstowner") or st.get("on_rle")):
            stations.append(dict(st, on_circle=False, on_brt=False))
    names = [st["name"] for st in stations]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        raise SystemExit(f"duplicate station names (legs are named by station): {sorted(dup)}")
    out = SITE / "data/stations.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(stations, separators=(",", ":")))
    print(f"{len(stations)} stations; new: {added}")


if __name__ == "__main__":
    main()
