#!/bin/sh
# On the VM, as root, Debian 13. send.sh calls it; it can run again at any time. Page: /srv/game. Names, times, ghosts, certificate: /var/lib/game.
# Ports that must be open: TCP 22, 80, 443 and UDP 443. The name (and www.) must already point to this VM.
# With "private" as the name: a test without a name and without a real certificate, only for the address that private.sh lets in.
set -e; NAME="$1"; [ -n "$NAME" ] && [ "$(id -u)" = 0 ] || { sed -n 2,4p "$0"; exit 1; }
if nft list table inet private >/dev/null 2>&1; then [ "$NAME" = private ] || { echo "the page is still closed: first private.sh root@<address> open"; exit 1; }; else [ "$NAME" != private ] || { echo "the page is open to everybody: first private.sh root@<address>"; exit 1; }; fi
HERE=/srv/game/server/vm; DATA=/var/lib/game; export DEBIAN_FRONTEND=noninteractive
# building the server needs up to 1.7 GB: a small VM gets 2 GB of its disk as a reserve
if [ "$(awk '/MemTotal/ { print int($2 / 1024) }' /proc/meminfo)" -lt 3000 ] && ! [ -e /swapfile ]; then fallocate -l 2G /swapfile; chmod 600 /swapfile; mkswap /swapfile >/dev/null; swapon /swapfile; echo '/swapfile none swap sw 0 0' >> /etc/fstab; fi
echo "1/5 programs"; apt-get -q update; apt-get -qy install build-essential certbot curl nodejs rustup sqlite3 unattended-upgrades
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' > /etc/apt/apt.conf.d/20auto-upgrades
printf 'net.core.rmem_default=4194304\nnet.core.rmem_max=4194304\nnet.core.wmem_max=4194304\n' > /etc/sysctl.d/60-game.conf; sysctl -q -p /etc/sysctl.d/60-game.conf
id game >/dev/null 2>&1 || useradd --system --home-dir "$DATA" --shell /usr/sbin/nologin game
id build >/dev/null 2>&1 || useradd --system --create-home --home-dir /srv/build --shell /usr/sbin/nologin build
install -d -o game -g game -m 700 "$DATA" "$DATA/tls" "$DATA/backup"
echo "2/5 the server is built"; cd /srv/build; runuser -u build -- env HOME=/srv/build sh -ec 'rustup toolchain install stable --profile minimal --no-self-update >/dev/null; cd /srv/game/server; CARGO_TARGET_DIR=/srv/build/target cargo +stable build --release --locked'
install -m 755 /srv/build/target/release/trentinogp-server /usr/local/bin/game-server.new; mv /usr/local/bin/game-server.new /usr/local/bin/game-server
echo "3/5 it starts"; cp "$HERE/game.service" "$HERE/game-backup.service" "$HERE/game-backup.timer" /etc/systemd/system/; systemctl daemon-reload; systemctl enable -q game game-backup.timer; systemctl start game-backup.timer; systemctl restart game
for i in 1 2 3 4 5 6 7 8 9 10; do curl -fs -o /dev/null http://localhost/api/hello && break; sleep 1; done; curl -fs -o /dev/null http://localhost/api/hello || { journalctl -u game -n 20 --no-pager; exit 1; }
if [ "$NAME" = private ]; then echo "ready, only for you: https://$(hostname -I | cut -d' ' -f1) (the browser warns once: the certificate is our own)"; exit 0; fi
echo "4/5 certificate"; install -m 755 "$HERE/certificate.sh" /etc/letsencrypt/renewal-hooks/deploy/game
# certbot asks you to accept the terms of Let's Encrypt, once. It renews by itself; the server takes the new certificate while it runs.
[ -e "/etc/letsencrypt/live/$NAME/fullchain.pem" ] || certbot certonly --webroot -w "$DATA/acme" --cert-name "$NAME" -d "$NAME" -d "www.$NAME" --register-unsafely-without-email
RENEWED_LINEAGE="/etc/letsencrypt/live/$NAME" /etc/letsencrypt/renewal-hooks/deploy/game; systemctl restart game
echo "5/5 check"; for i in 1 2 3 4 5 6 7 8 9 10; do curl -fs "https://$NAME/api/hello" && break; sleep 1; done; echo; curl -fs -o /dev/null "https://$NAME/" && echo "ready: https://$NAME"
