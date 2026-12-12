#!/bin/sh
# Run alongside the current demo on port 8787. Both screenshots must use the
# same Chromium installation, font rasterizer and viewport.
set -eu
work=$(mktemp -d)
DATA_DIR="$work/db" python -B "$1/server.py" 8789 >"$work/reference.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
curl --retry 8 --retry-connrefused -fsS http://127.0.0.1:8789/healthz
python tests/cards.py 8789 "$work/reference"
python tests/cards.py 8787 "$work/current" "$work/reference"
