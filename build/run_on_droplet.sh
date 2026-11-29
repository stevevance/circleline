#!/usr/bin/env bash
#
# run_on_droplet.sh -- Route the proposal networks in build/networks.json (Circle
# Line x Western BRT x CrossTowner combinations) on a temporary DigitalOcean
# droplet instead of this Mac: create it, upload the inputs, build the Docker
# image (build/docker/), run PARALLEL networks at a time, copy the shards back
# into data/matrix/, and destroy the droplet -- on success, error or Ctrl-C.
#
# Run the GTFS and station steps first (build_circle_gtfs.py,
# build_western_brt_gtfs.py, build_stations.py). BTT: the BuildTheTunnel checkout
# with the PLANNER_* overrides.
#
# Usage:  BTT=... bash build/run_on_droplet.sh [key ...]   (default: every network)
#   SIZE=c-32 REGION=nyc3 PARALLEL=3   KEEP=1 keeps the droplet after a clean run
#
# The droplet bills while it exists ($1.00/hr for c-32). If this script is
# killed hard (the Mac crashes), delete it by hand: doctl compute droplet list
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SITE="$(dirname "$HERE")"
BTT="${BTT:-$HOME/Sites/BuildTheTunnel}"
SIZE="${SIZE:-c-32}"; REGION="${REGION:-nyc3}"; PARALLEL="${PARALLEL:-3}"   # 4 ran a c-32 out of memory once
KEY_FILE="${SSH_KEY_FILE:-$HOME/.ssh/id_ed25519}"
# The DigitalOcean SSH key with the same fingerprint as KEY_FILE (or SSH_KEY_ID).
KEY_ID="${SSH_KEY_ID:-$(doctl compute ssh-key list --format ID,FingerPrint --no-header |
  awk -v fp="$(ssh-keygen -lf "$KEY_FILE.pub" -E md5 | awk '{print $2}' | sed 's/^MD5://')" '$2 == fp {print $1}')}"
[ -n "$KEY_ID" ] || { echo "No DigitalOcean SSH key matches $KEY_FILE.pub: doctl compute ssh-key import"; exit 1; }
NAME="circle-routing-$(date +%s)"
# Offer only the droplet's key: with many keys in the agent, ssh can run out of
# tries first, and repeated failures get this Mac's IP blocked on the droplet.
SSH=(ssh -i "$KEY_FILE" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=30)
LOG="$HERE/droplet-run.log"
KEYS=("$@")
[ ${#KEYS[@]} -gt 0 ] || KEYS=($(python3 -c "import json; print(' '.join(json.load(open('$HERE/networks.json'))['networks']))"))
FEEDS=$(python3 -c "
import json; n = json.load(open('$HERE/networks.json'))['networks']
print(' '.join(sorted({f for k in '${KEYS[*]}'.split() for f in n[k]['feeds']})))")
for f in chicago-streets.osm.pbf $FEEDS; do
  [ -f "$BTT/analysis/r5r_network_inputs/$f" ] || { echo "missing input $f"; exit 1; }
done
grep -q PLANNER_FREQ_FEEDS "$BTT/analysis/add_leg_frequency.py" || { echo "$BTT lacks the PLANNER_* overrides"; exit 1; }
# The key has a passphrase, so it must be in the agent (BatchMode can't prompt).
# After a restart the agent is empty; macOS can reload it from the Keychain.
FP=$(ssh-keygen -lf "$KEY_FILE.pub" -E md5 | awk '{print $2}')
ssh-add -l -E md5 2>/dev/null | grep -q "$FP" || ssh-add --apple-load-keychain >/dev/null 2>&1 || true
ssh-add -l -E md5 2>/dev/null | grep -q "$FP" || { echo "$KEY_FILE isn't in the ssh agent: run ssh-add --apple-use-keychain $KEY_FILE"; exit 1; }

STARTED=$(date +%s)
stamp() { while IFS= read -r line; do printf '[%s] %s\n' "$(date +%H:%M:%S)" "$line"; done; }
exec > >(stamp | tee -a "$LOG") 2>&1
elapsed() { local s=$(( $(date +%s) - STARTED )); printf '%dh%02dm' $((s / 3600)) $((s % 3600 / 60)); }
PRICE=$(doctl compute size list --output json | python3 -c "import json,sys; print(next(s['price_hourly'] for s in json.load(sys.stdin) if s['slug'] == '$SIZE'))")
cost() { python3 -c "print(f'\${($(date +%s) - $STARTED) / 3600 * $PRICE:.2f}')"; }
echo "Networks: ${KEYS[*]}"
echo "Creating $NAME ($SIZE, $REGION, \$$PRICE/hr)..."
IP=$(doctl compute droplet create "$NAME" --size "$SIZE" --region "$REGION" --image docker-20-04 \
  --ssh-keys "$KEY_ID" --wait --format PublicIPv4 --no-header)
echo "$NAME" > "$HERE/.droplet-name"
trap 'rc=$?; if [ "${KEEP:-0}" = 1 ] && [ $rc = 0 ]; then echo "Keeping $NAME ($IP) after $(elapsed), $(cost): doctl compute droplet delete -f $NAME"; else echo "Destroying $NAME after $(elapsed), $(cost)"; doctl compute droplet delete -f "$NAME" && rm -f "$HERE/.droplet-name"; fi' EXIT
trap 'exit 130' INT TERM HUP   # so a kill still runs the EXIT trap above and destroys the droplet
echo "Droplet up at $IP; waiting for it to finish booting..."
for i in $(seq 60); do   # up to 10 minutes, then give up (the trap destroys the droplet)
  "${SSH[@]}" root@"$IP" 'cloud-init status 2>/dev/null | grep -q "done\|error"' 2>/dev/null && break
  [ "$i" = 60 ] && { echo "The droplet never answered over SSH"; exit 1; }
  sleep 10
done

echo "Uploading inputs..."
STAGE=$(mktemp -d)
mkdir -p "$STAGE/work/analysis/r5r_network_inputs" "$STAGE/docker"
cp "$HERE/docker/Dockerfile" "$HERE/docker/run_network.sh" "$HERE/docker/run_all.sh" "$STAGE/docker/"
cp "$HERE/networks.json" "$STAGE/work/"
cp "$SITE/data/stations.json" "$STAGE/work/"
cp "$BTT"/analysis/{precompute_legs_8am.R,merge_median_into_legs.R,add_leg_frequency.py} "$STAGE/work/analysis/"
for f in chicago-streets.osm.pbf $FEEDS; do cp -L "$BTT/analysis/r5r_network_inputs/$f" "$STAGE/work/analysis/r5r_network_inputs/"; done
rsync -az -e "${SSH[*]}" "$STAGE"/ root@"$IP":/root/job/
rm -rf "$STAGE"

echo "Building the image..."
"${SSH[@]}" root@"$IP" "cd /root/job/docker && docker build -q -t circle-r5r . && docker run --rm circle-r5r Rscript -e 'cat(\"r5r\", as.character(packageVersion(\"r5r\")), \"\n\")'"

echo "Routing ${#KEYS[@]} networks, $PARALLEL at a time..."
"${SSH[@]}" root@"$IP" "mkdir -p /root/job/out && docker run -d --name routing -v /root/job/work:/work -v /root/job/out:/out circle-r5r run_all.sh $PARALLEL ${KEYS[*]}"

# Progress every 5 minutes until the container exits.
N=$(python3 -c "import json; print(len(json.load(open('$SITE/data/stations.json'))))")
while "${SSH[@]}" root@"$IP" 'docker ps -q -f name=routing | grep -q .' 2>/dev/null; do
  sleep 300
  echo "$(elapsed), $(cost): $("${SSH[@]}" root@"$IP" "cd /root/job/out; for k in ${KEYS[*]}; do printf '%s %s/$N  ' \$k \$(ls matrix/\$k/0800 2>/dev/null | wc -l); done" 2>/dev/null || echo '(no answer)')"
done
"${SSH[@]}" root@"$IP" 'docker logs --tail 5 routing; cat /root/job/out/failed 2>/dev/null' || true

echo "Copying results back..."
mkdir -p "$HERE/droplet-logs"
rsync -az -e "${SSH[*]}" root@"$IP":/root/job/out/matrix/ "$SITE/data/matrix/"
rsync -az -e "${SSH[*]}" --include='*.log' --include='failed' --exclude='*' root@"$IP":/root/job/out/ "$HERE/droplet-logs/"
if "${SSH[@]}" root@"$IP" 'test -s /root/job/out/failed'; then echo "Some networks failed: see build/droplet-logs/"; exit 1; fi
for k in "${KEYS[@]}"; do echo "$k: $(ls "$SITE/data/matrix/$k/0800" | wc -l) shards"; done
echo "Done in $(elapsed), $(cost)."
