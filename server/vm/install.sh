#!/bin/sh
# Puts the version in /srv/deploy/in in place of the running one. Runs as root on the VM (/usr/local/sbin/game-install, see github.sh), started by receive.sh. It never runs anything of the new version as root.
# If the new one does not answer, the earlier one comes back. Names, times and ghosts in /var/lib/game stay as they are; a copy of them is made first.
set -eu; umask 022; IN=/srv/deploy/in NEW=/srv/game.new OLD=/srv/game.old GAME=/srv/game BIN=/usr/local/bin/game-server; say() { echo "$(date -u +%T) $*"; }
exec 9> /run/game-install.lock; flock -n 9 || { say 'another version is being installed'; exit 1; }
# read with the rights of the sender, so that no link in the package can bring a secret file onto the page
rm -rf "$NEW"; mkdir "$NEW"; runuser -u deploy -- tar -C "$IN" -cf - bin page | tar -C "$NEW" --no-same-owner --no-same-permissions -xf -
[ -z "$(find "$NEW" ! -type f ! -type d -print -quit)" ] || { say 'the package holds something else than files and folders'; exit 1; }; chmod -R a-s,u=rwX,go=rX "$NEW"
for f in bin/game-server page/index.html page/js/world/versions.js page/server/judge.mjs page/server/vm/run.sh; do [ -s "$NEW/$f" ] || { say "the package has no $f"; exit 1; }; done
for f in game.service game-backup.service game-backup.timer; do cmp -s "$NEW/page/server/vm/$f" "/etc/systemd/system/$f" || say "note: $f is different from the one in use; only send.sh brings that one"; done
# a restart ends running races: wait for them, half an hour at most
busy() { curl -fs -m 5 http://localhost/api/hello | sed -n 's/.*"busy":\([0-9]*\).*/\1/p'; }; i=0
while [ "$(busy || true)" -gt 0 ] 2> /dev/null; do [ $i -gt 0 ] || say 'a group is driving: waiting'; i=$((i + 1)); [ $i -le 90 ] || { say 'still driving after 30 minutes: start this job again later'; exit 1; }; sleep 20; done
healthy() { for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do sleep 1; curl -fs -m 5 -o /dev/null http://localhost/api/hello && curl -fsk -m 5 -o /dev/null https://localhost/ && curl -fsk -m 5 https://localhost/js/world/versions.js | cmp -s - "$GAME/js/world/versions.js" && return 0; done; return 1; }
systemctl start game-backup.service || { say 'the copy of names and times failed: nothing changed'; exit 1; }
install -m 755 "$NEW/bin/game-server" "$BIN.new"; cp -p "$BIN" "$BIN.old"; rm -rf "$OLD"; mv -T "$NEW/page" "$OLD"; rm -rf "$NEW"
mv --exchange -T "$OLD" "$GAME"; mv "$BIN.new" "$BIN"; systemctl restart game || true # from here on the earlier version is in $OLD
if healthy; then say 'the new version runs'; exit 0; fi
say 'the new version does not answer: the earlier one comes back'; journalctl -u game -n 15 --no-pager -o cat | cut -c1-300 || true
mv --exchange -T "$OLD" "$GAME"; cp -p "$BIN.old" "$BIN.new"; mv "$BIN.new" "$BIN"; systemctl restart game || true; if healthy; then say 'the earlier version runs again'; else say 'THE PAGE IS DOWN: also the earlier version does not answer'; fi; exit 1
