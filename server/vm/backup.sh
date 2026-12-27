#!/bin/sh
# Every night: a clean copy of names, times and friends, also while people play. The last 14 stay. fetch.sh brings them to the Mac.
set -e; D="${DATA:-/var/lib/game}"; F="$D/backup/$(date -u +%F).db"
sqlite3 "$D/trentinogp.db" ".backup '$F.new'"; [ "$(sqlite3 "$F.new" 'pragma integrity_check')" = ok ]; gzip -c "$F.new" > "$F.gz.new"; mv "$F.gz.new" "$F.gz"; rm -f "$F.new" "$F.new-wal" "$F.new-shm"
ls -1 "$D/backup/"*.db.gz | sort -r | tail -n +15 | while read -r x; do rm "$x"; done
