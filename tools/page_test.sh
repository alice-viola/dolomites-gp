#!/bin/sh
# Does the page of a race open, drive and show its menus without an error? sh tools/page_test.sh <race> [picture.png]   GAME=http://localhost:8791/ (with serve.py running)
# On a computer without a graphics card: CHROME=google-chrome ANGLE=swiftshader NODRAW=1. GitHub runs it for each pull request.
cd "$(dirname "$0")/.." || exit 1; O=$(mktemp); trap 'rm -f "$O" "$O.2"' EXIT
node tools/shot.mjs "${GAME:-http://localhost:8791/}?track=$1&v=3" --size 640x360 --timeout "${LIMIT:-60}" --log --wait window.ready "eval:['home', 'attack', 'sectors', 'free', 'garage'].map(s => { game.menu.open(s); return game.menu.screen; }).join(' ')" "eval:(() => { game.auto = true; game.begin('free', 400); const a = game.car.s; for (let i = 0; i < 90; i++) game.frame(1 / 60); return game.car.s > a + 1 ? 'drives' : 'stands still'; })()" ${2:+"shot:$2"} > "$O" 2>&1; R=$?
# serve.py has no names and rankings: these answers are missing there
grep -v '404.*/api/' "$O" | grep -v '^saved\|^1$' | cut -c1-400 > "$O.2"; cat "$O.2"
if [ $R = 0 ] && grep -q '^home attack sectors free garage$' "$O.2" && grep -q '^drives$' "$O.2" && ! grep -qi 'error\|exception' "$O.2"; then echo "PASS the page of $1 opens, drives and shows its menus"; else echo "FAIL the page of $1 (shot.mjs ended with $R)"; exit 1; fi
