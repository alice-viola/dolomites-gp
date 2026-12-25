#!/bin/sh
# Packs the big data files (assets/*.bin, *.bc1) for the public page. Run it after a tool has rebuilt one of them, before you commit: only the .gz files go to GitHub.
cd "$(dirname "$0")/../assets" || exit 1
for f in *.bin *.bc1; do [ -e "$f" ] || continue; [ "$f.gz" -nt "$f" ] || { gzip -9 -n -c "$f" > "$f.gz.new" && touch "$f.gz.new" && mv "$f.gz.new" "$f.gz" && echo "packed $f"; }; done
