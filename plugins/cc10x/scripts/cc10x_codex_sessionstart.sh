#!/bin/sh
# Preflight and context must be sequential: Codex runs sibling hooks concurrently.
plugin_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd) || exit 1
preflight=$(sh "$plugin_root/scripts/cc10x_preflight.sh")
if [ -n "$preflight" ]; then
    printf '%s\n' "$preflight"
    exit 0
fi
exec python3 "$plugin_root/scripts/cc10x_codex.py" hook SessionStart
