#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/pico_env.sh"

if [ ! -f "${BUILD_DIR}/build.ninja" ]; then
  "${SCRIPT_DIR}/configure.sh"
fi

cmake --build "${BUILD_DIR}"
