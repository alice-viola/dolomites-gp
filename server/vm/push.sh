#!/bin/sh
# What GitHub does after the tests: sends the game and the finished server to the VM and installs them. sh server/vm/push.sh <name of the page> <finished server for Linux> <file with the private key>
set -euf; cd "$(dirname "$0")/../.."; [ $# = 3 ] || { sed -n 2p "$0"; exit 1; }; H="deploy@$1"; B="$2"; export RSYNC_RSH="ssh -i $3 -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=server/vm/known_hosts -o ServerAliveInterval=30 -o ConnectTimeout=20"
# the plain big files stay here, the packed ones go; the same list as in .gitignore
set -- $(sed -n 's/^\(\/assets\/.*\)/--exclude=\1/p' .gitignore)
rsync -rc --delete --exclude .DS_Store "$@" --exclude /server/target --exclude /server/data index.html js css assets vendor server "$H:page/"; # as a folder: the receiver on the VM does not replace a single file that is already there
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; cp "$B" "$T/game-server"; chmod 755 "$T/game-server"; rsync -rpc --delete "$T/" "$H:bin/"; echo 'sent'
$RSYNC_RSH "$H" install
