#!/usr/bin/env bash
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${1:-$(cd "$SCRIPT_DIR/.." && pwd)}"
LOG_DIR="$REPO_ROOT/.agent-hooks/state/logs"
LATEST_LOG="$LOG_DIR/size.log"
mkdir -p "$LOG_DIR" || exit 1
RUN_LOG="$(mktemp "${LOG_DIR%/*}/.size-log.XXXXXX")" || exit 1
trap 'mv -f "$RUN_LOG" "$LATEST_LOG" || exit 1' EXIT

EXPORT_SCRIPT="${IDF_PATH:-$HOME/.espressif/v6.0/esp-idf}/export.sh"
SIZE_LIMIT_BYTES=$((6 * 1024 * 1024))

json_string() {
  python3 -c 'import json, sys; print(json.dumps(sys.stdin.read()))'
}

summarize_log() {
  local log_file="$1"
  local summary

  summary="$(
    grep -Ei "(error:|ERROR|FAILED:|CMake Error|ninja failed|undefined reference|No such file or directory|currently active in the environment|configured with|Run 'idf.py fullclean')" "$log_file" \
      | tail -n 80
  )"

  if [ -z "$summary" ]; then
    summary="$(tail -n 80 "$log_file")"
  fi

  printf '%s\n' "$summary"
}

emit_failure_json() {
  local reason="$1"
  local message
  local json_message

  message="$(
    printf 'ESP-IDF size check failed.\n'
    printf 'Reason: %s\n' "$reason"
    printf 'Limit: %s bytes\n' "$SIZE_LIMIT_BYTES"
    printf 'Log: %s\n\n' "$LATEST_LOG"
    printf 'Error summary:\n'
    summarize_log "$RUN_LOG"
    printf '\nFix the ESP-IDF size issue above, then rerun the check until it stays at or below 6 MB.\n'
  )"
  json_message="$(printf '%s' "$message" | json_string)"

  if [ "${AGENT_KIND:-}" = codex ]; then
    printf '{"decision":"block","reason":%s}\n' "$json_message"
    return
  fi

  printf '{"continue":false,"stopReason":%s,"systemMessage":%s,"hookSpecificOutput":{"hookEventName":"Stop","decision":"block","reason":%s}}\n' \
    "$json_message" "$json_message" "$json_message"
}

report_failure() {
  local exit_code="$1"
  local reason="$2"

  {
    printf '\nESP-IDF size check failed.\n'
    printf 'Reason: %s\n' "$reason"
    printf 'Exit code: %s\n' "$exit_code"
    printf 'Limit: %s bytes\n' "$SIZE_LIMIT_BYTES"
    printf 'Log: %s\n\n' "$LATEST_LOG"
    printf 'Error summary:\n'
    summarize_log "$RUN_LOG"
    printf '\nInstruction for the agent:\n'
    printf 'Fix the ESP-IDF size issue above, then rerun the check until it stays at or below 6 MB.\n'
  } >&2
  emit_failure_json "$reason"
}

extract_total_image_size() {
  awk '
    /^Total image size:/ {
      for (i = 1; i <= NF; i++) {
        if ($i ~ /^[0-9]+$/) {
          print $i
          exit
        }
      }
    }
  ' "$RUN_LOG"
}

if [ ! -f "$EXPORT_SCRIPT" ]; then
  {
    printf 'ESP-IDF export script not found: %s\n' "$EXPORT_SCRIPT"
  } >> "$RUN_LOG"
  report_failure 1 "ESP-IDF environment resolution failed"
  exit 1
fi

(
  cd "$REPO_ROOT" || exit 1
  # shellcheck source=~/.espressif/v6.0/esp-idf/export.sh
  source "$EXPORT_SCRIPT"
  idf.py size
) >> "$RUN_LOG" 2>&1

SIZE_EXIT=$?

if [ "$SIZE_EXIT" -ne 0 ]; then
  report_failure 2 "idf.py size failed"
  exit 2
fi

TOTAL_IMAGE_SIZE="$(extract_total_image_size)"

if [ -z "$TOTAL_IMAGE_SIZE" ]; then
  report_failure 3 "Total image size was not reported by idf.py size"
  exit 3
fi

if [ "$TOTAL_IMAGE_SIZE" -le "$SIZE_LIMIT_BYTES" ]; then
  message="$(printf 'ESP-IDF size check succeeded. Total image size: %s bytes (limit: %s bytes). Log: %s' \
    "$TOTAL_IMAGE_SIZE" "$SIZE_LIMIT_BYTES" "$LATEST_LOG" | json_string)"
  printf '{"continue":true,"systemMessage":%s}\n' "$message"
  exit 0
fi

{
  printf 'Total image size exceeded the limit.\n'
  printf 'Total image size: %s bytes\n' "$TOTAL_IMAGE_SIZE"
  printf 'Limit: %s bytes\n' "$SIZE_LIMIT_BYTES"
} >> "$RUN_LOG"
report_failure 4 "Total image size exceeded 6 MB"
exit 4
