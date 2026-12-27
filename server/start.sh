#!/bin/sh
# The game with names, rankings and live groups on this computer, for all computers in the same network: sh server/start.sh
# Stops with ctrl C. Names, times and ghosts stay in DATA. Needs Rust (the first start builds the program) and Node (it checks the drives).
set -e; cd "$(dirname "$0")/.."; DATA="${DATA:-$HOME/Library/Application Support/TrentinoGP}"; export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/server/target}"
(cd server && { cargo build --release --offline 2>/dev/null || cargo build --release; }); mkdir -p "$DATA"; exec "$CARGO_TARGET_DIR/release/trentinogp-server" --game . --data "$DATA" --http "${HTTP:-8810}" --https "${HTTPS:-8811}"
