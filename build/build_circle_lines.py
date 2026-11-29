#!/usr/bin/env python3
"""
build_circle_lines.py -- Map geometry for the Circle Line draft planner: adds
"CL_south" and "CL_full" to data/lines.json (a copy of the
planner's), traced along the existing L lines it runs on and Jeff Sriver's new
infrastructure (the Ashland/Archer-18th link and the Ashland subway).

Run after build_circle_gtfs.py (reads build/circle_patterns.json).

Usage:  python3 build/build_circle_lines.py
"""
import json, os
from pathlib import Path

HERE = Path(__file__).resolve().parent          # build/
SITE = HERE.parent                              # the site: data/ is served from here
# BuildTheTunnel checkout: its planner data, GTFS inputs and shared r5r scripts.
BTT = Path(os.environ.get("BTT", Path.home() / "Sites/BuildTheTunnel"))
GEOJSON = HERE / "jeff/circle line full new infra - DRAFT 26-Aug-2026.geojson"

# The track a stretch runs on: the code of the first station here at or after
# the stretch's end (in line order). "SOUTH"/"NORTH" are Jeff's new lines.
TRACK = {"Howard": "P", "Roosevelt/State": "Red", "Ashland/Archer": "Org",
         "18th/Paulina": "SOUTH", "IMD - Congress": "Pink",
         "Ashland/Lake (elevated)": "Pink",
         "North/Clybourn (new lower platform)": "NORTH"}


def d2(p, q):
    return ((p[0] - q[0]) * 83) ** 2 + ((p[1] - q[1]) * 111) ** 2


def clip(parts, a, b):
    """The run of vertices along whichever part best joins a to b ([lon,lat])."""
    best = None
    for part in parts:
        ia = min(range(len(part)), key=lambda i: d2(part[i], a))
        ib = min(range(len(part)), key=lambda i: d2(part[i], b))
        cost = d2(part[ia], a) + d2(part[ib], b)
        if best is None or cost < best[0]:
            best = (cost, part, ia, ib)
    _, part, ia, ib = best
    seg = part[ia:ib + 1] if ia <= ib else part[ib:ia + 1][::-1]
    return [a] + seg + [b]


def main():
    lines = json.load(open(BTT / "planner/data/lines.json"))
    new = [f["geometry"]["coordinates"] for f in json.load(open(GEOJSON))["features"]
           if f["geometry"]["type"] == "LineString"]
    lines["SOUTH"] = [new[0]]
    lines["NORTH"] = [new[1]]
    pats = json.load(open(HERE / "circle_patterns.json"))
    for phase in ("south", "full"):
        st = pats[phase]["stations"]
        path = []
        for i in range(1, len(st)):
            s0, s1 = st[i - 1], st[i]
            code = next(TRACK[s["name"]] for s in st[i:] if s["name"] in TRACK)
            seg = clip(lines[code], [s0["lon"], s0["lat"]], [s1["lon"], s1["lat"]])
            path.extend(seg if not path else seg[1:])
        lines["CL_" + phase] = [[[round(x, 5), round(y, 5)] for x, y in path]]
        print(phase, len(path), "vertices")
    del lines["SOUTH"], lines["NORTH"]
    (SITE / "data/lines.json").write_text(json.dumps(lines, separators=(",", ":")))


if __name__ == "__main__":
    main()
