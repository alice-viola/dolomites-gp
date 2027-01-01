#!/bin/sh
# Packs the big data files (*.bin, *.bc1 of the lap, of the road from Rovereto, of the lake road and of the climbs to Polsa, Monte Bondone, Pra da Stua, Patone and the Lago di Cei) for the public page, four at a time. Run it after a tool has rebuilt one of them, before you commit: only the .gz files go to GitHub.
cd "$(dirname "$0")/../assets" || exit 1
for f in *.bin *.bc1 rovereto/*.bin rovereto/*.bc1 garda/*.bin garda/*.bc1 polsa/*.bin polsa/*.bc1 bondone/*.bin bondone/*.bc1 stua/*.bin stua/*.bc1 patone/*.bin patone/*.bc1 cei/*.bin cei/*.bc1; do [ -e "$f" ] && ! [ "$f.gz" -nt "$f" ] && echo "$f"; done | xargs -P 4 -I {} sh -c 'gzip -9 -n -c "$1" > "$1.gz.new" && touch "$1.gz.new" && mv "$1.gz.new" "$1.gz" && echo "packed $1"' _ {}
# the versions of all data files, for the storage in the browser and the names on Cloudflare
node ../tools/maps.mjs
