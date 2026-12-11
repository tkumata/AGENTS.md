#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$(git rev-parse --show-toplevel)"

"${SCRIPT_DIR}/format.sh"
"${SCRIPT_DIR}/build.sh"

if [ ! -f "build/compile_commands.json" ]; then
  echo "ERROR: build/compile_commands.json was not generated." >&2
  exit 1
fi
