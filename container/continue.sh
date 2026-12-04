#!/bin/sh
set -eu
cd /workspace
if ! codex login status >/dev/null 2>&1; then
  codex login --device-auth
fi
if [ -s /workspace/.benchsort-session ]; then
  set -- "$(cat /workspace/.benchsort-session)"
fi
exec codex resume -C /workspace -s danger-full-access -a never "$@"
