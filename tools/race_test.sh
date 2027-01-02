#!/bin/sh
# All driving tests of one race, at the same time, without a browser: sh tools/race_test.sh lap|rovereto|garda|polsa|bondone|stua|patone|cei
# Every vehicle's autopilot reaches the finish, nobody gains time with a wall, the bikes ride as they should. It changes no file of the game. GitHub runs it for each pull request.
cd "$(dirname "$0")/.." || exit 1; R=${1:-lap}; D=assets/; [ "$R" = lap ] || D=assets/$R/; [ -e "${D}track.json" ] || { sed -n 2p "$0"; exit 1; }; export TRACK=$R
for f in "$D"*.gz; do [ -e "${f%.gz}" ] || { gunzip -k "$f"; touch "$f"; }; done # the touch: pack.sh would pack them again
L=$(mktemp -d); trap 'rm -rf "$L"' EXIT; t() { n=$1; shift; ( "$@" > "$L/$n" 2>&1 || echo "$n" >> "$L/failed" ) & }
t wall node tools/wall_test.mjs; t sim node tools/sim_test.mjs .93 nowrite; t bike node tools/bike_test.mjs .93 nowrite; t moto node tools/moto_test.mjs; for k in lm gt rally tremalzo pasubio zugna marmolada gp; do t "$k" env KIND=$k node tools/class_test.mjs .93 nowrite; done; wait
for n in wall sim bike moto lm gt rally tremalzo pasubio zugna marmolada gp; do echo "--- $n"; cut -c1-300 "$L/$n"; done; if [ -e "$L/failed" ]; then echo "FAILED on $R: $(tr '\n' ' ' < "$L/failed")"; exit 1; fi; echo "all driving tests of $R passed"
