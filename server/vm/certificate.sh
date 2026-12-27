#!/bin/sh
# certbot calls this after each renewal: the server may not read certbot's own folder. The key goes first, because the server watches the certificate.
set -e; T=/var/lib/game/tls
install -o game -g game -m 600 "$RENEWED_LINEAGE/privkey.pem" "$T/site.key.new"; install -o game -g game -m 644 "$RENEWED_LINEAGE/fullchain.pem" "$T/site.crt.new"
mv "$T/site.key.new" "$T/site.key.pem"; mv "$T/site.crt.new" "$T/site.crt.pem"
