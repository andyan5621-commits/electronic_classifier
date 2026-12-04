#!/bin/sh
# Runs inside the dev container. Extract the committed snapshot only into a fresh volume.
set -eu
cd "${1:-/workspace}"
if [ -n "$(ls -A .)" ]; then
  echo 'The workspace volume already contains files. Seed requires a fresh volume.' >&2
  exit 1
fi
tar xf -
test -f package.json
