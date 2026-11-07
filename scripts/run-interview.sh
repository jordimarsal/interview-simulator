#!/usr/bin/env bash
# =========================================================================
# VERBATIM · Interview stack launcher — brings up the three local servers
# the app expects (js/config.js DEFAULTS) with ONE command:
#
#   llama.cpp  :8080  /v1/chat/completions   (via run-agent.sh)
#   whisper.cpp :8081  /inference            (via run-whisper.sh, CPU)
#   piper      :8082  /tts                  (via run-piper.sh, CPU)
#
# Delegates to the sibling launchers, so every path/binary/model override
# (VERBATIM_AI_DIR, LLAMA_SERVER_BIN, AGENT_MODEL, ...) applies here too.
# Idempotent: services already answering on their port are left alone.
#
# Language: nothing to configure server-side — the app sends "language" per
# request to whisper and "lang":"en"|"es" to piper (en -> lessac-medium).
#
# Usage:
#   scripts/run-interview.sh           # start whatever is missing, wait for health
#   scripts/run-interview.sh --status  # check only
#   scripts/run-interview.sh --stop    # stop the three (only these ports)
# =========================================================================
set -euo pipefail
# shellcheck source=scripts/common.sh
. "$(dirname "$0")/common.sh"

AGENT_PORT="${AGENT_PORT:-8080}"
WHISPER_PORT="${WHISPER_PORT:-8081}"
PIPER_PORT="${PIPER_PORT:-8082}"
LLM_LOAD_TIMEOUT="${LLM_LOAD_TIMEOUT:-300}"   # a 19 GB GGUF from cold NVMe needs slack
SCRIPTS_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_URL="file://$(cd "$SCRIPTS_DIR/.." && pwd)/index.html"

http_ok()  { curl -sf -o /dev/null --max-time 2 "$1" 2>/dev/null; }  # got 2xx
http_any() { curl -s  -o /dev/null --max-time 2 "$1" 2>/dev/null; }  # any HTTP answer

llm_url="http://127.0.0.1:$AGENT_PORT"
whisper_url="http://127.0.0.1:$WHISPER_PORT/inference"
piper_url="http://127.0.0.1:$PIPER_PORT/"

# wait_http <url> <label> <timeout_s> [loose]
#   strict (default): needs a 2xx answer (llama /health returns 503 while
#   the model is still loading).
#   loose: any HTTP answer counts (whisper binds only after model load, so
#   if the port talks at all, the model is ready).
wait_http() {
  local url="$1" label="$2" timeout="$3" mode="${4:-strict}" i=0
  until { [ "$mode" = strict ] && http_ok "$url"; } || { [ "$mode" != strict ] && http_any "$url"; }; do
    sleep 1; i=$((i + 1))
    if [ "$i" -ge "$timeout" ]; then
      verbat_err "$label not answering at $url after ${timeout}s — check the log in $VERBATIM_LOG_DIR/"
      return 1
    fi
  done
  verbat_info "$label ready at $url"
}

do_status() {
  local ok=1
  if http_ok "$llm_url/health"; then verbat_info "llama    :$AGENT_PORT  UP  (/v1/chat/completions)"; else verbat_info "llama    :$AGENT_PORT  down"; ok=0; fi
  if http_any "$whisper_url";   then verbat_info "whisper  :$WHISPER_PORT  UP  (/inference)";             else verbat_info "whisper  :$WHISPER_PORT  down"; ok=0; fi
  if http_ok "$piper_url";      then verbat_info "piper    :$PIPER_PORT  UP  (/tts)";                     else verbat_info "piper    :$PIPER_PORT  down"; ok=0; fi
  [ "$ok" = 1 ] && verbat_info "all set -> open the app: $APP_URL"
  return 0
}

do_stop() {
  verbat_info "stopping the interview stack..."
  pkill -f "llama-server .*--port $AGENT_PORT"       2>/dev/null || true
  pkill -f "whisper-server .*--port $WHISPER_PORT"   2>/dev/null || true
  pkill -f "piper/server.py"                          2>/dev/null || true
  sleep 1
  do_status
}

if [ "${1:-}" = "--stop" ];   then do_stop; exit 0; fi
if [ "${1:-}" = "--status" ]; then do_status; exit 0; fi

verbat_info "bringing up the interview stack..."

# 1) piper (instant) 2) whisper (CPU, loads in a blink) 3) llama (GPU, slow)
if http_ok "$piper_url"; then
  verbat_info "piper already running on :$PIPER_PORT"
else
  ( bash "$SCRIPTS_DIR/run-piper.sh" >/dev/null 2>&1 & )
  verbat_info "starting piper on :$PIPER_PORT"
fi

if http_any "$whisper_url"; then
  verbat_info "whisper already running on :$WHISPER_PORT"
else
  ( bash "$SCRIPTS_DIR/run-whisper.sh" >/dev/null 2>&1 & )
  verbat_info "starting whisper on :$WHISPER_PORT"
fi

if http_ok "$llm_url/health"; then
  verbat_info "llama already running on :$AGENT_PORT"
else
  ( bash "$SCRIPTS_DIR/run-agent.sh" >/dev/null 2>&1 & )
  verbat_info "loading the LLM on :$AGENT_PORT (up to ${LLM_LOAD_TIMEOUT}s on first load)"
fi

fail=0
wait_http "$piper_url"      "piper"   30                  || fail=1
wait_http "$whisper_url"    "whisper" 60   loose          || fail=1
wait_http "$llm_url/health" "llama"   "$LLM_LOAD_TIMEOUT" || fail=1

if [ "$fail" = 0 ]; then
  verbat_info "stack complete."
  verbat_info "app      : $APP_URL"
  verbat_info "settings : STT = whisper · Agent = local · TTS = piper (persisted in the browser)"
  verbat_info "stop all : scripts/run-interview.sh --stop"
else
  verbat_err "some service failed to start — check the logs in $VERBATIM_LOG_DIR/"
  exit 1
fi
