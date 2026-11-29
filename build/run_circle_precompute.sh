#!/usr/bin/env bash
#
# run_circle_precompute.sh -- Build the CTA Circle Line draft planner's data
# (data/ in this repo) from Jeff Sriver's DRAFT 26-Aug-2026 files in build/jeff/.
#
#   1. GTFS for both phases + the CTA feed without the Purple Line
#   2. the station list (today's stations + the Circle's new ones)
#   3. the map lines for both phases
#   4. the r5r networks circle_south and circle_full
#   5. the matrix for each phase: legs at 8:00, then the 30-min median, then
#      each leg's frequency -- the same chain as the CrossTowner planner
#   6. "today" is the CrossTowner planner's today matrix, copied (same network)
#
# Steps 4-5 use BuildTheTunnel's shared scripts, inputs and networks: set BTT to
# its checkout (default ~/Sites/BuildTheTunnel). Those scripts need the
# PLANNER_STATIONS / PLANNER_NETS / LEGS_OUT / LEG_FREQ_RIDE_TOL overrides (from
# BuildTheTunnel's worktree-circle-line-planner branch).
#
# Usage:  bash build/run_circle_precompute.sh     (~4 hours of r5r)
#         LEGS_RESUME=1 bash build/run_circle_precompute.sh   (restart a killed run)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SITE="$(dirname "$HERE")"
export BTT="${BTT:-$HOME/Sites/BuildTheTunnel}"
grep -q PLANNER_STATIONS "$BTT/analysis/precompute_legs_8am.R" || {
  echo "$BTT's shared scripts lack the PLANNER_* overrides (merge worktree-circle-line-planner)"; exit 1; }

export JAVA_HOME="${JAVA_HOME:-/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home}"
export PLANNER_STATIONS="$SITE/data/stations.json"
export PLANNER_NETS="south=circle_south,full=circle_full"
export PLANNER_FREQ_NETS="south,full"
export LEGS_OUT="$SITE/data/matrix"

python3 "$HERE/build_circle_gtfs.py"
python3 "$HERE/build_circle_stations.py"
python3 "$HERE/build_circle_lines.py"

cd "$BTT"   # the shared scripts use paths relative to BuildTheTunnel's root
bash analysis/assemble_networks.sh

mkdir -p "$LEGS_OUT/today"
rsync -a planner/data/matrix/today/ "$LEGS_OUT/today/"
cat > "$LEGS_OUT/manifest.json" <<EOF
{ "networks": ["today", "south", "full"], "slices": "0800",
  "scenario_note": "south/full = today, minus the Purple Line, plus the Circle Line (Jeff Sriver's DRAFT 26-Aug-2026 schedule)" }
EOF

Rscript analysis/precompute_legs_8am.R south
Rscript analysis/precompute_legs_8am.R full
Rscript analysis/merge_median_into_legs.R
# Count only trips that make a leg within 5 min of its ride: from North/Clybourn
# the full loop reaches some stations both ways round.
LEG_FREQ_RIDE_TOL=5 python3 analysis/add_leg_frequency.py
echo "Circle Line planner data ready in $SITE/data/."
