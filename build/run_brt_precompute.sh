#!/usr/bin/env bash
#
# run_brt_precompute.sh -- Build the assumed Western Avenue BRT's data for the
# Circle Line planner: the BRT alone, and with each Circle Line phase.
#
#   1. GTFS: the BRT, and the CTA feeds without the X49 (build_western_brt_gtfs.py)
#   2. the station list, with the BRT's stops (build_stations.py)
#   3. the r5r networks brt, circle_south_brt, circle_full_brt -- assembled here,
#      not with BuildTheTunnel's assemble_networks.sh, which would rebuild every
#      network it knows
#   4. the matrix for each: legs at 8:00, the 30-min median, each leg's frequency
#
# Needs the Circle Line feeds first (run_circle_precompute.sh, or at least
# build_circle_gtfs.py). BTT: the BuildTheTunnel checkout with the PLANNER_*
# overrides (default ~/Sites/BuildTheTunnel).
#
# Usage:  bash build/run_brt_precompute.sh     (~7 hours of r5r)
#         LEGS_RESUME=1 bash build/run_brt_precompute.sh   (restart a killed run)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SITE="$(dirname "$HERE")"
export BTT="${BTT:-$HOME/Sites/BuildTheTunnel}"
grep -q PLANNER_FREQ_FEEDS "$BTT/analysis/add_leg_frequency.py" || {
  echo "$BTT's shared scripts lack the PLANNER_* overrides (merge worktree-circle-line-planner)"; exit 1; }

export JAVA_HOME="${JAVA_HOME:-/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home}"
export PLANNER_STATIONS="$SITE/data/stations.json"
export PLANNER_NETS="brt=brt,south_brt=circle_south_brt,full_brt=circle_full_brt"
export PLANNER_FREQ_NETS="brt,south_brt,full_brt"
export PLANNER_FREQ_FEEDS='{
  "brt":       ["metra-gtfs.zip", "cta-nox49-gtfs.zip", "pace-gtfs.zip", "western-brt-gtfs.zip"],
  "south_brt": ["metra-gtfs.zip", "cta-nopurple-nox49-gtfs.zip", "pace-gtfs.zip", "circle-south-gtfs.zip", "western-brt-gtfs.zip"],
  "full_brt":  ["metra-gtfs.zip", "cta-nopurple-nox49-gtfs.zip", "pace-gtfs.zip", "circle-full-gtfs.zip", "western-brt-gtfs.zip"]}'
export LEGS_OUT="$SITE/data/matrix"

python3 "$HERE/build_western_brt_gtfs.py"
python3 "$HERE/build_stations.py"

cd "$BTT"   # the shared scripts use paths relative to BuildTheTunnel's root
IN=analysis/r5r_network_inputs
assemble() {   # same as assemble() in analysis/assemble_networks.sh
  local name="$1"; shift
  local d="analysis/networks/$name"
  mkdir -p "$d"
  if [ -z "${LEGS_RESUME:-}" ] || [ ! -f "$d/network.dat" ]; then
    rm -f "$d"/*.mapdb "$d"/*.mapdb.p "$d"/network.dat "$d"/*.zip "$d"/*.pbf 2>/dev/null || true
    ln -sf "$PWD/$IN/chicago-streets.osm.pbf" "$d/chicago-streets.osm.pbf"
    for z in "$@"; do cp "$IN/$z" "$d/"; done
    echo "assembled $name: $*"
  fi
}
assemble brt              cta-nox49-gtfs.zip metra-gtfs.zip pace-gtfs.zip western-brt-gtfs.zip
assemble circle_south_brt cta-nopurple-nox49-gtfs.zip metra-gtfs.zip pace-gtfs.zip circle-south-gtfs.zip western-brt-gtfs.zip
assemble circle_full_brt  cta-nopurple-nox49-gtfs.zip metra-gtfs.zip pace-gtfs.zip circle-full-gtfs.zip western-brt-gtfs.zip

Rscript analysis/precompute_legs_8am.R brt
Rscript analysis/precompute_legs_8am.R south_brt
Rscript analysis/precompute_legs_8am.R full_brt
Rscript analysis/merge_median_into_legs.R
LEG_FREQ_RIDE_TOL=5 python3 analysis/add_leg_frequency.py
python3 - "$LEGS_OUT/manifest.json" <<'EOF'
import json, sys
p = sys.argv[1]; m = json.load(open(p))
m["networks"] = ["today", "south", "full", "brt", "south_brt", "full_brt"]
m["brt_note"] = "brt = today minus the X49 plus an assumed Western Ave BRT (Howard-79th, every 10 min, 15 mph); *_brt = with the Circle Line phase"
json.dump(m, open(p, "w"), indent=1)
EOF
echo "Western BRT data ready in $SITE/data/matrix/."
