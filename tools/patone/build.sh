#!/bin/sh
# Builds assets/patone from the source data in raw/patone, in about a minute: sh tools/patone/build.sh (python3 with numpy, scipy, numba, pillow, imagecodecs; PY=.venv/bin/python for another one).
# Run it twice after a new download: ground.py reads the outlines of the houses, which city.py writes later. From the second time on the files stay the same.
# Once before it: get.py (downloads), route.py, merge.py, osm.py, line.py. After it: sectors.mjs, the autopilots, pack.sh.
set -e; cd "$(dirname "$0")/../.."; P=${PY:-python3}; L=data/patone/log; mkdir -p $L; r() { $P tools/patone/$1.py > $L/$1.log 2>&1 || { echo "$1 failed, see $L/$1.log"; return 1; }; }
all() { q=; for s in "$@"; do r $s & q="$q $!"; done; for k in $q; do wait $k; done; } # steps that do not need each other, at the same time
r profile; r ground; all valley raceline; all ground_tex marks city; all rural trees; r rows; r street; all cams acoustic holo; $P tools/stage/inside.py assets/patone/ data/patone/ | tail -1
