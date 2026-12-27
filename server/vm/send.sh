#!/bin/sh
# Puts the game on the VM, or brings a newer version there. On the Mac: sh server/vm/send.sh root@<address of the VM> <name of the page>
# The first time takes long (about 220 MB, and the VM builds the server). Later only what changed is sent. Running races end when the server starts again.
set -ef; cd "$(dirname "$0")/../.."; [ $# = 2 ] || { sed -n 2,3p server/vm/send.sh; exit 1; }
sh tools/pack.sh
# if the pages take the maps from Cloudflare, the new maps go there first
if grep -q "^export const FAR = 'h" js/world/cloud.js; then sh tools/cloudflare.sh; fi
ssh "$1" 'command -v rsync >/dev/null || { apt-get -q update && apt-get -qy install rsync; }; mkdir -p /srv/game'
# the plain big files stay here, the packed ones go; the same list as in .gitignore
set -- "$1" "$2" $(sed -n 's/^\(\/assets\/.*\)/--exclude=\1/p' .gitignore)
H="$1"; N="$2"; shift 2
rsync -rlt --delete --exclude .DS_Store "$@" --exclude /server/target --exclude /server/data index.html js css assets vendor server "$H:/srv/game/"
ssh -t "$H" "sh /srv/game/server/vm/setup.sh '$N'"
