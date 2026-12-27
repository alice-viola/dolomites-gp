#!/bin/sh
# The page only for you, or for everybody. On the Mac: sh server/vm/private.sh root@<address of the VM> [open]
# Without "open" only the internet address this computer has now gets in. Run it again when that address changes (another network, a phone's hotspot). Login (TCP 22) is not touched.
set -e; [ $# -ge 1 ] || { sed -n 2,3p "$0"; exit 1; }
if [ "$2" = open ]; then ssh "$1" 'rm -f /etc/nftables.d/private.nft; ! nft list table inet private >/dev/null 2>&1 || nft delete table inet private; echo "open for everybody"'; exit; fi
ssh "$1" 'sh -s' <<'V'
set -e; ME="${SSH_CLIENT%% *}"; case "$ME" in *[!0-9.]*|"") echo "not an IPv4 address: $ME"; exit 1;; esac
command -v nft >/dev/null || { apt-get -qq update; DEBIAN_FRONTEND=noninteractive apt-get -qqy install nftables >/dev/null; }
mkdir -p /etc/nftables.d; grep -q nftables.d /etc/nftables.conf || echo 'include "/etc/nftables.d/*.nft"' >> /etc/nftables.conf
# made complete first, then swapped in one step: there is no moment without the rule
cat > /etc/nftables.d/private.nft <<N
table inet private
delete table inet private
table inet private {
  chain web {
    type filter hook input priority 0; policy accept;
    iif lo accept
    ip saddr $ME accept
    tcp dport { 80, 443 } drop
    udp dport 443 drop
  }
}
N
nft -f /etc/nftables.d/private.nft; systemctl enable -q nftables; echo "only $ME gets in"
V
