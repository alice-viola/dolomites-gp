#!/bin/sh
# What game.service starts. Before the first real certificate is there, the server uses its own.
T=/var/lib/game/tls; set -- --game /srv/game --data /var/lib/game --http "${HTTP:-80}" --https "${HTTPS:-443}"
[ -s "$T/site.crt.pem" ] && set -- "$@" --cert "$T/site.crt.pem" --key "$T/site.key.pem"
exec "${SERVER:-/usr/local/bin/game-server}" "$@"
