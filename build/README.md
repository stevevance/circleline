# CTA Circle Line trip planner (rough draft)

Jeff Sriver asked (email, 26 August 2026) to see his proposed CTA Circle Line in
the trip planner: a re-routed, extended Purple Line that runs Linden - express to
Belmont - the State Street subway - the Orange Line to Ashland/Archer - a new link
to the Pink Line at 18th - the Pink Line up Paulina to Lake Street ("South
Segment"), and later on in a new Ashland Avenue subway to a lower platform at
North/Clybourn ("North & South Segments"). The South Segment would be built
first, so he wants it tested on its own too.

The draft planner is this repo's root, published at https://circle.stevevance.net/
(GitHub Pages). Locally: `python3 -m http.server 8000` from the repo root, then open
http://localhost:8000/.

## Inputs

`jeff/` holds his three DRAFT 26-Aug-2026 files, unchanged. It's gitignored (not
for publication until Jeff OKs it), so copy them in from his email to rebuild:

| File | What's in it |
|------|--------------|
| `...Conceptual Schedule...xlsx` | Run times between stations for both phases and directions (dwell included, rounded to the minute); estimated transfer walks; reference operating speeds |
| `circle line full new infra...geojson` | The new track (the South link, the Ashland subway) and the new stations, including new Metra infill stations |
| `...Phasing & Service Concept Plan...pdf` | Drawings of the phases and service |

## Build

```
BTT=~/Sites/BuildTheTunnel bash build/run_circle_precompute.sh   # ~4 hours of r5r
```

The GTFS, map and station steps are self-contained. The routing reuses the
BuildTheTunnel repo (`$BTT`): its planner data, GTFS inputs, `assemble_networks.sh`,
and the r5r chain, which needs the `PLANNER_*`, `LEGS_OUT` and `LEG_FREQ_RIDE_TOL`
overrides from its `worktree-circle-line-planner` branch.

| Step | Script | Output |
|------|--------|--------|
| 1 | `build_circle_gtfs.py` | `circle-south-gtfs.zip`, `circle-full-gtfs.zip`, `cta-nopurple-gtfs.zip` in `$BTT/analysis/r5r_network_inputs/`; `build/circle_patterns.json` |
| 2 | `build_stations.py` | `data/stations.json`: today's stations + 7 new Circle stations + 18 new Western BRT stops |
| 3 | `build_circle_lines.py` | `CL_south`, `CL_full` in `data/lines.json` |
| 4 | the planner's chain (`precompute_legs_8am.R`, `merge_median_into_legs.R`, `add_leg_frequency.py`), pointed at the Circle networks by `PLANNER_*` / `LEGS_OUT` env vars | `data/matrix/{south,full}/0800/` |

`today` is the CrossTowner planner's today matrix, copied: it's the same network.

## Assumptions

- Service: 10 trains/hr peak (06:00-09:30, 15:00-19:00 assumed), 6 off-peak,
  04:00-25:00 daily, per the schedule's header. The planner uses 8 AM.
- The Circle replaces the Purple Line: all route P trips are dropped from the CTA
  feed (the Linden-Howard shuttle and the Purple Line Express via the Loop).
- Each direction is one through pattern, as in the schedule: Linden to the end of
  the loop (Ashland/Lake, or North/Clybourn's lower platform), and back.
- Circle stops at existing stations use CTA's station coordinates; new stations
  use Jeff's GeoJSON points. A stop within 250 m of an existing station is that
  station in the planner.
- Transfers are R5's own walks between stops, not the walk times in Jeff's
  transfer sheet (they're close for most).

`grid/` holds a 1/5-mile hexagon grid over every municipality with a CTA rail station
(`build_grid.R`; Census TIGERweb boundaries), kept for the jobs and access analysis.
Live door-to-door routing is planned in `docs/plans/2026-11-28-circleline-live-routing-plan.md`.

## Western Avenue BRT (assumed, for comparison)

The page can also compare an **assumed** Western Avenue BRT, alone and with the
Circle Line (toggles under "Compare with today", both on by default). CTA and
CDOT's 2025 Bus Priority Corridor Study names Western from Howard to 79th but has
no design, so everything here is assumed:

| Item | Assumption |
|------|------------|
| Stops | Every mile, where Western crosses an arterial (from OpenStreetMap), and at each L and Metra station on Western; a mile stop within 400 m of a station is that station. 25 stops, `western_brt_stops.csv` |
| Service | Every 10 minutes both ways, 04:00-25:00, daily (the planner uses 8 AM) |
| Speed | 15 mph average including stops: 18.6 mi in about 74 min (today's #49 averages about 11 mph) |
| Other buses | The X49 Western Express is dropped; the #49 and #49B keep running |

```
BTT=~/Sites/BuildTheTunnel bash build/run_brt_precompute.sh   # ~7 hours of r5r
```

| Step | Script | Output |
|------|--------|--------|
| 1 | `build_western_brt_gtfs.py` | `western-brt-gtfs.zip`, `cta-nox49-gtfs.zip`, `cta-nopurple-nox49-gtfs.zip` in `$BTT/analysis/r5r_network_inputs/`; `western_brt_pattern.json`; `data/western_brt.json` (the map line) |
| 2 | `build_stations.py` | the station list, with the BRT stops |
| 3 | `run_on_droplet.sh` (or `run_brt_precompute.sh` locally) | the BRT networks' matrices in `data/matrix/` |

## Every combination, routed on a droplet

The page can toggle the Circle Line, the CrossTowner + Red Line Extension (the
tunnel planner's scenario, off by default) and the Western BRT. Each combination
is its own r5r network; `networks.json` lists the nine besides `today`, `south`
and `full` (keys like `brt`, `x`, `south_x_brt`, with their feeds).

They're routed on a temporary DigitalOcean droplet rather than this Mac (a 16 GB
Mac crashed running r5r):

```
BTT=~/Sites/BuildTheTunnel bash build/run_on_droplet.sh   # ~5 h on a c-32, ~$5-7
```

`run_on_droplet.sh` creates the droplet, uploads the inputs, builds the Docker
image in `docker/` (R + r5r 2.4.0 + JDK 21, the same r5r as the earlier
networks), runs four networks at a time (`docker/run_all.sh` ->
`docker/run_network.sh`: assemble, legs, median, frequency), copies the shards
into `data/matrix/`, and destroys the droplet, also on an error or Ctrl-C. Its
log is `build/droplet-run.log`. The SSH key (`~/.ssh/id_ed25519`) must be in the
agent; the script reloads it from the macOS Keychain if it can. If the Mac
crashes mid-run, delete the droplet by hand (`doctl compute droplet list`).

## Bus routes on the map

`python3 build/build_bus_shapes.py` writes `data/bus_shapes.json`, the street path of each CTA
bus route (from CTA's GTFS with `shapes.txt`, `$BTT/analysis/cta_live_gtfs/`), so the map traces
a bus leg along its route. It doesn't affect routing. Pace's feed has no shapes, so Pace legs
draw as a dashed straight line.

## Not modeled yet

- The new Metra infill stations in the GeoJSON (Ashland on BNSF/HC, Archer on
  RI/SWS, Ashland-Ogden on UP-W/MD-W/MD-N/NCS, a relocated Clybourn on UP-N/UP-NW),
  which need stops inserted into Metra trips. Until then Metra transfers are
  understated.
- The new Brown Line platform at North/Clybourn.
- Walking to new stations in the browser is a straight-line estimate (the walk
  tiles only know today's stations).
- Jobs-access analysis and the activity-center measures Jeff asked about (O'Hare,
  Midway, IMD, 1901, Fulton Market, Chinatown, Pilsen, North/Clybourn, West Town,
  Water Tower), and Circle + Tunnel together.
