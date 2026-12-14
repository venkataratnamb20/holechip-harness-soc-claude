#!/usr/bin/env sh
# Install the npu harness for Claude Code, Codex, Cursor and Antigravity.
# Usage: ./install.sh [--target all|claude|codex|cursor|antigravity] [--scope project|user]
#                     [--project-dir DIR] [--no-cli] [--dry-run]
# Run it from a clone of the repository; see scripts/install.py for details.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
python=$(command -v python3 || command -v python || true)
if [ -z "$python" ]; then
  echo "install.sh: Python 3.11 or newer is required (python3 not found)." >&2
  exit 1
fi
exec "$python" "$here/scripts/install.py" "$@"
