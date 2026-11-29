#!/usr/bin/env python3
"""
build_bus_shapes.py -- The street path of each CTA bus route, so the planner's
map draws a bus leg along its route instead of a straight line between the two
stations the leg is named by.

For each route, keeps the shape the most trips use, in one direction only (two
directions would stitch into a loop the map could slice the wrong way around),
simplified to about 10 m (Douglas-Peucker) with 5-decimal coordinates. Pace's
feed has no shapes, so Pace legs still draw straight (dashed; see app.js).

Reads $BTT/analysis/cta_live_gtfs/cta_google_transit.zip (CTA's feed with
shapes.txt; the routing feed has it stripped). Writes data/bus_shapes.json:
{"49": [[[lon, lat], ...], ...], ...} -- the same chains format as lines.json.

Usage:  python3 build/build_bus_shapes.py
"""
import csv, io, json, math, os, zipfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent          # build/
BTT = Path(os.environ.get("BTT", Path.home() / "Sites/BuildTheTunnel"))
FEED = BTT / "analysis/cta_live_gtfs/cta_google_transit.zip"
OUT = HERE.parent / "data/bus_shapes.json"
TOL_M = 10


def rows(z, name):
    return csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig"))


def simplify(pts, tol):
    """Douglas-Peucker on [lon, lat] points, tolerance in meters."""
    kx = 111320 * math.cos(math.radians(pts[0][1]))
    ky = 110540
    xy = [(p[0] * kx, p[1] * ky) for p in pts]
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = xy[a], xy[b]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        best, bi = 0, None
        for i in range(a + 1, b):
            px, py = xy[i]
            t = 0 if L2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
            d = math.hypot(px - ax - t * dx, py - ay - t * dy)
            if d > best:
                best, bi = d, i
        if bi is not None and best > tol:
            keep[bi] = True
            stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def main():
    with zipfile.ZipFile(FEED) as z:
        bus = {r["route_id"] for r in rows(z, "routes.txt") if r["route_type"] == "3"}
        use = defaultdict(Counter)                   # (route, direction) -> shape_id counts
        for r in rows(z, "trips.txt"):
            if r["route_id"] in bus and r.get("shape_id"):
                use[(r["route_id"], r.get("direction_id", ""))][r["shape_id"]] += 1
        wanted = {c.most_common(1)[0][0] for c in use.values()}
        pts = defaultdict(list)
        for r in rows(z, "shapes.txt"):
            if r["shape_id"] in wanted:
                pts[r["shape_id"]].append((int(r["shape_pt_sequence"]), float(r["shape_pt_lon"]), float(r["shape_pt_lat"])))
    out = {}
    for (route, _), c in sorted(use.items(), key=lambda kv: -kv[1].most_common(1)[0][1]):
        p = [[x, y] for _, x, y in sorted(pts[c.most_common(1)[0][0]])]
        if route not in out and len(p) > 1:
            out[route] = [[[round(x, 5), round(y, 5)] for x, y in simplify(p, TOL_M)]]
    OUT.write_text(json.dumps(out, separators=(",", ":")))
    n = sum(len(ch) for chains in out.values() for ch in chains)
    print(f"wrote {OUT.name}: {len(out)} routes, {n} points, {OUT.stat().st_size / 1e3:.0f} KB")


if __name__ == "__main__":
    main()
