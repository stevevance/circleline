#!/usr/bin/env python3
"""
build_circle_stations.py -- The Circle Line draft planner's station list:
planner/data/stations.json plus the Circle Line's new stations.

A Circle stop within MERGE_M of an existing station is that station (it gets
on_circle and the phases that serve it); otherwise it's a new station with
exists_today false. Run after build_circle_gtfs.py (it reads
build/circle_patterns.json).

Writes data/stations.json (the site).

Usage:  python3 build/build_circle_stations.py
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
    # Only stations that exist today: the Circle networks don't include the
    # CrossTowner or the Red Line Extension, so their new stations can't be reached.
    stations = [s for s in json.load(open(BTT / "planner/data/stations.json")) if s["exists_today"]]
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
    out = SITE / "data/stations.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(stations, separators=(",", ":")))
    print(f"{len(stations)} stations; new: {added}")


if __name__ == "__main__":
    main()
