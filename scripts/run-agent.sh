#!/usr/bin/env bash
# =========================================================================
# VERBATIM · Agent (interviewer) launcher — llama.cpp serving an
# OpenAI-compatible endpoint at http://localhost:<PORT>/v1/chat/completions
#
# Defaults (override with env vars):
#   LLAMA_SERVER_BIN  $VERBATIM_AI_DIR/llama.cpp/build/bin/llama-server
#   AGENT_MODEL       $VERBATIM_AI_DIR/models/qwen36-35b-distill-mxfp4_moe.gguf
#   AGENT_PORT        8080
#   AGENT_CTX         32768   (the app sends the CV profile + offer dossier in
#                             the prompt: 4k default is too tight)
#   AGENT_EXTRA_FLAGS extra llama-server flags, word-split (machine-specific
#                     tuning, e.g. "--spec-type draft-mtp" for GGUFs with
#                     native MTP blocks)
#
# Runs on GPU when llama.cpp was built with CUDA (setup.sh does this
# automatically when an NVIDIA GPU is present), CPU otherwise.
# Idempotent: if the server is already up, it just follows the log.
# Flags worth knowing about:
#   --jinja               GGUF chat template — needed for response_format
#                         json_object (the app's eval/review/coach calls).
#   --reasoning-budget 0  thinking models emit reasoning before the answer
#                         and the app asks for SHORT completions (120-500
#                         max_tokens) — with thinking on, questions arrive
#                         empty (finish_reason "length"). No-op for models
#                         without think tags. If you ever enable thinking,
#                         raise the app's max_tokens ~4-5x first.
# =========================================================================
set -euo pipefail
# shellcheck source=scripts/common.sh
. "$(dirname "$0")/common.sh"

BIN="${LLAMA_SERVER_BIN:-$VERBATIM_AI_DIR/llama.cpp/build/bin/llama-server}"
MODEL="${AGENT_MODEL:-$VERBATIM_AI_DIR/models/qwen36-35b-distill-mxfp4_moe.gguf}"
PORT="${AGENT_PORT:-8080}"
CTX="${AGENT_CTX:-32768}"
LOG="${AGENT_LOG:-$VERBATIM_LOG_DIR/agent.log}"

if [ ! -f "$MODEL" ]; then
  verbat_err "Model not found: $MODEL"
  verbat_err "Expected at AGENT_MODEL=$MODEL"
  verbat_setup_hint
  exit 1
fi
if [ ! -x "$BIN" ]; then
  verbat_err "llama-server not found at: $BIN"
  verbat_err "Expected at LLAMA_SERVER_BIN=$BIN"
  verbat_setup_hint
  exit 1
fi

mkdir -p "$VERBATIM_LOG_DIR"
verbat_already_running "$PORT" "/health" "$LOG" "Agent"

verbat_info "Starting llama-server (model=$(basename "$MODEL"), port $PORT, $([ -e /proc/driver/nvidia ] && echo GPU || echo CPU))..."
# AGENT_EXTRA_FLAGS is intentionally word-split: it carries multiple flags.
# shellcheck disable=SC2086
exec "$BIN" -m "$MODEL" \
  --host 127.0.0.1 --port "$PORT" \
  -ngl 99 \
  --jinja \
  --reasoning-budget 0 \
  -c "$CTX" \
  $AGENT_EXTRA_FLAGS \
  >"$LOG" 2>&1
