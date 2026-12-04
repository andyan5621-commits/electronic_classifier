#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
docker compose up -d --wait --no-build >&2
case "${1:-resume}" in
  resume) exec docker compose exec dev sh /workspace/container/continue.sh ;;
  shell) exec docker compose exec dev bash ;;
  import)
    test "$#" -eq 2 && test -f "$2" || { echo "Provide one local file path." >&2; exit 2; }
    docker compose exec -T dev mkdir -p /workspace/inbox
    exec docker compose cp "$2" dev:/workspace/inbox/
    ;;
  *) echo "Choose resume, shell, or import." >&2; exit 2 ;;
esac
