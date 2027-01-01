#!/bin/sh
# Brings the packed maps to Cloudflare R2 (bucket dolomitesgp-maps, address maps.dolomitesgp.com). Only new versions are sent; old ones stay, because an open page may still ask for them.
# sh tools/cloudflare.sh            sends what is missing and looks at every file
# sh tools/cloudflare.sh first      once: makes the bucket and lets the pages read from it
# server/vm/send.sh calls it before a new version of the game goes out. It works with the sign-in of wrangler (npx wrangler login).
# GitHub calls it too, with a key for this one storage: R2_ACCOUNT, R2_KEY_ID, R2_KEY_SECRET. MOST=1 ONLYSEND=1 sends one map again, to try the key.
cd "$(dirname "$0")/.." || exit 1
B=dolomitesgp-maps; U=${MAPS:-https://maps.dolomitesgp.com}; W=${WRANGLER:-npx wrangler}; export B U W WRANGLER_SEND_METRICS=false
T=$(mktemp); trap 'rm -f "$T" "$T.out"' EXIT
if [ "$1" = first ]; then
  $W r2 bucket create $B || exit 1
  echo '{"rules":[{"allowed":{"origins":["*"],"methods":["GET","HEAD"]},"maxAgeSeconds":86400}]}' > "$T"; $W r2 bucket cors set $B --file "$T" --force || exit 1
fi
# Always with an Origin: Cloudflare keeps the answer, and one without it lacks the permission for the page
cat > "$T" <<'S'
f=$1 n=$2; ok() { curl -sI -m 30 --connect-timeout 6 --retry 3 --retry-all-errors -H 'Origin: https://dolomitesgp.com' "$U/$n" | tr -d '\r' | awk -v s="$(wc -c < "$f" | tr -d ' ')" 'tolower($1) == "content-length:" && $2 == s {l = 1} tolower($1) == "access-control-allow-origin:" {o = 1} /^HTTP.* 200/ {h = 1} END {exit !(h && l && o)}'; }
[ -z "$ONLYSEND" ] && ok && { echo "there $n"; exit 0; }
put() {
  if [ -n "$R2_KEY_ID" ]; then printf 'user = "%s:%s"\n' "$R2_KEY_ID" "$R2_KEY_SECRET" | curl -sS -K - --fail --retry 3 -m 300 --aws-sigv4 aws:amz:auto:s3 -H 'Content-Type: application/octet-stream' -H 'Cache-Control: public, max-age=31536000, immutable' -T "$f" "https://$R2_ACCOUNT.r2.cloudflarestorage.com/$B/$n" > /dev/null
  elif [ -n "$CI" ]; then echo "the key for the maps is missing: README, Publish a change" >&2; return 1
  else $W r2 object put "$B/$n" --file "$f" --content-type application/octet-stream --cache-control 'public, max-age=31536000, immutable' ${WHERE:---remote} > /dev/null 2>&1; fi; }
put || { echo "FAILED to send $n"; exit 0; }
[ -n "$ONLYSEND" ] || ok || { echo "FAILED to read $n"; exit 0; }; echo "sent $n"
S
node tools/maps.mjs --list | head -n ${MOST:-9999} > "$T.list"; N=$(wc -l < "$T.list" | tr -d ' '); xargs -P ${AT:-4} -n 2 sh "$T" < "$T.list" > "$T.out"; rm -f "$T.list"
grep FAILED "$T.out"; S=$(grep -c '^sent' "$T.out"); H=$(grep -c '^there' "$T.out"); echo "$N maps: $S sent, $H were there, $((N - S - H)) failed"; [ "$N" -gt 0 ] && [ $((S + H)) = "$N" ]
