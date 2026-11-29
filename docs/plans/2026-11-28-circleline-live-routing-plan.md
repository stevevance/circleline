# Circle Line planner: live r5r routing (local prototype first)

Saved for later, 2026-11-28. Not started.

## Context

The draft Circle Line planner (this repo, circle.stevevance.net) reuses the main planner's precomputed
station-to-station design. Every trip has to start and end at a rail station, so it can't
credit a bus that drops you at the door. Example: for Midway → Rush, Apple Maps finds
Orange → X9 in 39 min, but our planner gives 61 min. The Circle Line network is just
today's CTA, Metra and Pace plus Jeff Sriver's Circle schedule, so it can be routed live,
door to door.

The plan is to run r5r as a routing service, probably on a DigitalOcean droplet
eventually, **prototyped locally first**. The prototype measures memory and speed so the
droplet can be sized with real numbers. There is no cost and no outside change until a
droplet is approved.

We considered a precomputed grid of 1/5-mile hexagons first (`build/grid/`:
8,372 hexes over the eight municipalities with CTA rail stations, about 8,038 after
dropping hexes more than 300 m from a walkable street). It was shelved for three reasons:
- R5's detailed paths are capped at 5,000 destinations per call.
- A 30-minute window with lines would take about 29 h per network.
- The output would be about 0.6 GB of shards.

The grid stays for the jobs and access analysis.

## Approach

### 1. Routing API: `build/api/` (new)

**`api.R`, an R `plumber` API:**
- On startup, loads the r5r networks `today`, `circle_south` and `circle_full` with
  `build_network()`, keeping all three in memory.
- `GET /route?olat&olon&dlat&dlon&phase=south|full&dep=HH:MM`:
  - Runs `r5r::detailed_itineraries()` on `today` and on the chosen phase.
  - Settings: `mode = c("TRANSIT","WALK")`, `walk_speed = 4.43`, `max_walk_time = 20`,
    `max_trip_duration = 180`, the 2026-07-07 service date at `dep` (default 08:00),
    `time_window = 30`, and `shortest_path = FALSE`. The API keeps the fastest
    itinerary and one alternative.
  - Returns JSON for each network: the total time and the legs (mode, route, from and to
    stop names, coordinates, ride/wait/walk minutes, and the leg geometry).
- `GET /health` reports whether the networks are loaded and the JVM memory in use.

**Other files:**
- `run_api.sh`: sets `JAVA_HOME` (Homebrew JDK 21), `-Xmx`, and the port (8891, bound to
  127.0.0.1).
- **Install:** `plumber` is the only new R package.

### 2. Optional trimmed networks: `build/api/trim_networks.sh` (new)

- **Clip the street map:** `osmium extract` cuts the OSM PBF to the eight CTA-rail
  municipalities (`build/grid/cta_rail_municipalities.geojson`) plus a 3 km
  buffer.
- **Assemble networks:** reuse `assemble()` from `analysis/assemble_networks.sh` into new
  folders, `analysis/networks/circle_*_trim` (gitignored).
- **Purpose:** see whether a 4–8 GB droplet would be enough.

### 3. Measure

For each setup (full six-county networks vs. trimmed), record:

| Measure | How |
|---|---|
| Startup time | Time from launch until `/health` reports all networks loaded |
| Memory with 3 networks loaded | Resident memory (RSS) and JVM heap |
| Seconds per `/route` | About 20 sample trips |
| Correctness | Does Midway terminal → Rush find Orange → X9 or Orange → Blue in about 40–47 min? |

The results go in `build/api/SIZING.md` with a droplet recommendation. The
first guess is 2–3 GB per network, which works out to:

| Option | Droplet RAM | Approx. price |
|---|---|---|
| Full networks | 16 GB | ~$96/mo |
| Trimmed networks | 4–8 GB | ~$24–48/mo |

### 4. Draft page uses the API (`app.js`, `config.js`)

- **Endpoint:** `CFG.routeApi`. When it's missing, the page falls back to the station
  matrix.
- **Requests:** on Plan, the page geocodes as now and calls `/route` once for each search
  or phase switch.
- **Cards:** it renders the legs in the existing card format and draws each leg's geometry
  on the map.
- **Departure time:** the time-of-day dropdown can offer more times, since any departure
  works now.

### 5. Later, needs approval

- **Droplet:** create one sized from `SIZING.md`, with R, r5r, JDK 21, plumber and Caddy
  for HTTPS.
- **Address:** a subdomain or a new small Cloudflare Worker in front. The live planner's
  Worker isn't touched.
- **Jobs and access analysis:** runs as a batch job with `r5r::accessibility()` per hex.
  Pattern: `analysis/r5r_jobs_access.R`.

## Blast radius (prototype)

| Area | Effect |
|---|---|
| Main planner, live site, Worker, D1 | None |
| `analysis/networks/today` | r5r builds a `network.dat` there on first load: about 1 GB, about 15 min, gitignored |
| This Mac | 12 GB JVM while the API runs. No film renders alongside it (16 GB Mac). |

## Verification

1. `curl /health` reports 3 networks loaded.
2. `curl /route` sample trips:
   - Howard → Polk should be close to the station matrix.
   - Midway → Rush should find Orange → X9 or Orange → Blue.
   - South Segment answers should never use a full-loop-only station.
3. The browser shows example trips in both phases, the phase switch, the permalink and
   the map legs, with no console errors.
4. `SIZING.md` has measured numbers and a droplet recommendation.
