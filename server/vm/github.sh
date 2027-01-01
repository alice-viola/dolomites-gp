#!/bin/sh
# Lets GitHub bring new versions to the VM. Once, on the Mac, after send.sh: sh server/vm/github.sh root@<address of the VM> <file with the public key>. Again after a change of receive.sh or install.sh.
# The key belongs to the user "deploy": it can only send a version and install it (receive.sh). The private half goes into GitHub as the secret DEPLOY_KEY of the environment "production".
set -e; [ $# = 2 ] && [ -s "$2" ] || { sed -n 2p "$0"; exit 1; }; K=$(cat "$2"); case "$K" in 'ssh-ed25519 '*) ;; *) echo 'this is not a public ed25519 key'; exit 1 ;; esac; cd "$(dirname "$0")"
scp -q receive.sh install.sh "$1:/root/"; ssh "$1" "K='$(echo "$K" | cut -d' ' -f1,2)' sh -s" <<'R'
set -e; id deploy > /dev/null 2>&1 || useradd --system --home-dir /srv/deploy --shell /bin/sh deploy
install -d -o root -g root -m 755 /srv/deploy /srv/deploy/.ssh; install -d -o deploy -g deploy -m 700 /srv/deploy/in /srv/deploy/in/bin /srv/deploy/in/page
install -m 755 /root/receive.sh /usr/local/bin/game-receive; install -m 755 /root/install.sh /usr/local/sbin/game-install; rm /root/receive.sh /root/install.sh
echo "restrict,command=\"/usr/local/bin/game-receive\" $K github" > /srv/deploy/.ssh/authorized_keys; chmod 644 /srv/deploy/.ssh/authorized_keys
echo 'deploy ALL=(root) NOPASSWD: /usr/local/sbin/game-install ""' > /etc/sudoers.d/game.new; chmod 440 /etc/sudoers.d/game.new; visudo -cqf /etc/sudoers.d/game.new; mv /etc/sudoers.d/game.new /etc/sudoers.d/game
echo 'GitHub can bring new versions now'
R
