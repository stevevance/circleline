"""gtfs_util.py -- small GTFS helpers shared by the Circle Line and Western BRT builders."""
import csv, zipfile


def drop_routes(src, dst, route_ids, label=None):
    """Copy a GTFS zip without the trips (and stop_times) of the given routes."""
    route_ids = set(route_ids)
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        trips = zin.read("trips.txt").decode("utf-8-sig").splitlines()
        hdr = next(csv.reader([trips[0]]))
        ri, ti = hdr.index("route_id"), hdr.index("trip_id")
        keep, drop = [trips[0]], set()
        for line in trips[1:]:
            row = next(csv.reader([line]))
            (drop.add(row[ti]) if row[ri] in route_ids else keep.append(line))
        zout.writestr("trips.txt", "\n".join(keep) + "\n")
        st = zin.read("stop_times.txt").decode("utf-8-sig").splitlines()
        sti = next(csv.reader([st[0]])).index("trip_id")
        out = [st[0]] + [l for l in st[1:] if next(csv.reader([l]))[sti] not in drop]
        zout.writestr("stop_times.txt", "\n".join(out) + "\n")
        for name in zin.namelist():
            if name not in ("trips.txt", "stop_times.txt"):
                zout.writestr(name, zin.read(name))
    print(f"wrote {dst.name}: dropped {len(drop)} {label or '/'.join(sorted(route_ids))} trips")
