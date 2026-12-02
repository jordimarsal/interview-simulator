#!/usr/bin/env bash
# =========================================================================
# VERBATIM · VoiceStudio launcher — natural/cloned voice (TTS) on :8083
#   Proxy:  POST /tts {"text","lang"} → audio  ·  GET /health → backend state
#   Perfil de l'entrevistador (EN): VOICESTUDIO_PROFILE  19ca31bb  "Corporate"
#
# Defaults (override with env vars):
#   VOICESTUDIO_APPIMAGE  el més nou a ~/Applications/VoiceStudio-*.AppImage
#   VOICESTUDIO_LAUNCHER  $HOME/.local/bin/voicestudio  (wrapper amb la caché HF)
#   VOICESTUDIO_HF_CACHE  /home/jordi/models/hf-cache
#   VOICESTUDIO_URL       http://127.0.0.1:3900   (backend de l'app)
#   VOICESTUDIO_PROFILE   19ca31bb
#   VOICESTUDIO_TTS_PORT  8083
#
# Idempotent: if the proxy is already up, it just follows the log.
# NOTE: obre la finestra Electron de l'app (el backend TTS viu dins).
# Model OmniVoice (~2.3 GB) + cache HF a VOICESTUDIO_HF_CACHE (baixa sol al primer ús).
# =========================================================================
set -euo pipefail
# shellcheck source=scripts/common.sh
. "$(dirname "$0")/common.sh"

SERVER="${VOICESTUDIO_SERVER:-$(cd "$(dirname "$0")/voicestudio" && pwd)/server.py}"
PORT="${VOICESTUDIO_TTS_PORT:-8083}"
PROXY_HEALTH="/health"
BACKEND_HEALTH="/.well-known/voicestudio-speech"
LOG="${VOICESTUDIO_LOG:-$VERBATIM_LOG_DIR/voicestudio.log}"
HF_CACHE="${VOICESTUDIO_HF_CACHE:-/home/jordi/models/hf-cache}"
WRAPPER="${VOICESTUDIO_LAUNCHER:-$HOME/.local/bin/voicestudio}"
PROFILE="${VOICESTUDIO_PROFILE:-19ca31bb}"
VS_URL="${VOICESTUDIO_URL:-http://127.0.0.1:3900}"

# AppImage: el més nou que coincideixi (o override explícit)
APPIMAGE="${VOICESTUDIO_APPIMAGE:-}"
if [ -z "$APPIMAGE" ]; then
  # glob + mtime compare (not `ls` parsing: filenames may carry spaces)
  for f in "$HOME"/Applications/VoiceStudio-*.AppImage; do
    [ -f "$f" ] || continue
    if [ -z "$APPIMAGE" ] || [ "$f" -nt "$APPIMAGE" ]; then
      APPIMAGE="$f"
    fi
  done
fi

if [ ! -f "$SERVER" ]; then
  verbat_err "proxy server not found: $SERVER"
  exit 1
fi
if [ -z "$APPIMAGE" ] && [ ! -x "$WRAPPER" ]; then
  verbat_err "VoiceStudio not found (AppImage or wrapper)."
  verbat_err "Install it from https://github.com/debpalash/VoiceStudio/releases"
  verbat_err "(AppImage → ~/Applications) or point VOICESTUDIO_APPIMAGE at it."
  exit 1
fi

mkdir -p "$VERBATIM_LOG_DIR" "$HF_CACHE"
verbat_already_running "$PORT" "$PROXY_HEALTH" "$LOG" "VoiceStudio proxy"

# 1) l'app (backend :3900) — només si no és en marxa
BACKEND_UP=0
curl -s -o /dev/null --max-time 3 "$VS_URL$BACKEND_HEALTH" 2>/dev/null && BACKEND_UP=1
if [ "$BACKEND_UP" -eq 0 ]; then
  if [ -x "$WRAPPER" ]; then
    verbat_info "Starting VoiceStudio app (wrapper, hf_cache=$HF_CACHE)..."
    nohup "$WRAPPER" >>"$LOG" 2>&1 &
  else
    verbat_info "Starting VoiceStudio app (AppImage)..."
    nohup "$APPIMAGE" >>"$LOG" 2>&1 &
  fi
  verbat_info "Waiting for the VoiceStudio backend (first start can take a minute)..."
  for _ in $(seq 1 40); do
    curl -s -o /dev/null --max-time 3 "$VS_URL$BACKEND_HEALTH" 2>/dev/null && BACKEND_UP=1 && break
    sleep 3
  done
fi
if [ "$BACKEND_UP" -eq 0 ]; then
  verbat_err "VoiceStudio backend did not come up at $VS_URL — see $LOG"
  exit 1
fi
verbat_info "VoiceStudio backend is up."

# 2) el proxy CORS :8083 (parla MCP amb el backend; el browser només el veu a ell)
verbat_info "Starting voicestudio-tts proxy (port $PORT, profile=$PROFILE)..."
exec env VOICESTUDIO_URL="$VS_URL" VOICESTUDIO_PROFILE="$PROFILE" \
  VOICESTUDIO_TTS_PORT="$PORT" python3 "$SERVER" >>"$LOG" 2>&1
