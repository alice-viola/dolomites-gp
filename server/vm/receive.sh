#!/bin/sh
# The only thing the key of GitHub can start on the VM (/usr/local/bin/game-receive, see github.sh): put files into /srv/deploy/in, and install what lies there. It cannot read anything, and it gets no shell.
case "${SSH_ORIGINAL_COMMAND:-}" in
  'rsync --server '*) exec rrsync -wo /srv/deploy/in ;;
  install) exec sudo -n /usr/local/sbin/game-install ;;
  *) echo 'this key can only send a new version and install it'; exit 1 ;;
esac
