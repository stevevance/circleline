#!/usr/bin/env bash
# run_network.sh <key> -- route one proposal network inside the container:
# assemble it from /work/analysis/r5r_network_inputs, then legs at 8:00, the
# 30-min median, and leg frequencies, into /out/matrix/<key>/0800/.
# The network's r5r folder name and feeds come from /work/networks.json.
set -euo pipefail
KEY="$1"
cd /work
read -r NET FEEDS < <(python3 -c "import json,sys; n=json.load(open('networks.json'))['networks'][sys.argv[1]]; print(n['network'], ' '.join(n['feeds']))" "$KEY")
log() { echo "[$(date +%H:%M:%S)] [$KEY] $*"; }

D="analysis/networks/$NET"
if [ ! -f "$D/network.dat" ]; then
  mkdir -p "$D"
  ln -sf /work/analysis/r5r_network_inputs/chicago-streets.osm.pbf "$D/chicago-streets.osm.pbf"
  for f in $FEEDS; do cp "analysis/r5r_network_inputs/$f" "$D/"; done
  log "assembled $NET: $FEEDS"
fi

export PLANNER_STATIONS=/work/stations.json LEGS_OUT=/out/matrix LEGS_RESUME=1
export PLANNER_NETS="$KEY=$NET" PLANNER_FREQ_NETS="$KEY"
export PLANNER_FREQ_FEEDS="{\"$KEY\": [$(printf '"%s",' $FEEDS | sed 's/,$//')]}"
log "legs";      Rscript analysis/precompute_legs_8am.R "$KEY" 2>&1 | { grep -v "WARN\|expanded to match" || true; }
log "median";    Rscript analysis/merge_median_into_legs.R 2>&1 | { grep -v "WARN\|expanded to match" || true; }
log "frequency"; LEG_FREQ_RIDE_TOL=5 python3 analysis/add_leg_frequency.py
log "done: $(ls /out/matrix/$KEY/0800 | wc -l) shards"
