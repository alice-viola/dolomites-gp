#!/bin/sh
# Brings the nightly copies and the ghosts to this Mac, in case the VM is lost: sh server/vm/fetch.sh root@<address of the VM> [folder]
set -e; [ -n "$1" ] || { sed -n 2p "$0"; exit 1; }; TO="${2:-$HOME/Documents/dolomitesgp-backup}"; mkdir -p "$TO"; rsync -rt "$1:/var/lib/game/backup" "$1:/var/lib/game/ghosts" "$TO/"; ls -1 "$TO/backup" | tail -1
