#!/usr/bin/env bash
# run_all.sh <parallel> <key> [key ...] -- route each network with run_network.sh,
# <parallel> at a time; each network's log goes to /out/<key>.log, and a failed
# network is listed in /out/failed.
P="$1"; shift
printf '%s\n' "$@" | xargs -P "$P" -I{} bash -c 'run_network.sh {} > /out/{}.log 2>&1 || echo {} >> /out/failed'
echo "all done; failed: $(cat /out/failed 2>/dev/null | tr '\n' ' ')"
