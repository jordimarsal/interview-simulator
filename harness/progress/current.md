# Current session

> This file is cleared on session close and moved to `history.md`.
> Keep it updated in real time while you work — not at the end.

- **Feature in progress:** _none_
- **Started:** _—_
- **Agent:** _—_

## Plan

_Describe in 3-5 bullets what you will do before touching code._

## Log


- **Sessió 2026-10-11 (tarda): feature voicestudio_tts implementada i verificada**
  (gate humà = instrucció directa de l'usuari a sessió). Proxy CORS :8083
  (scripts/voicestudio/server.py, stdlib, client MCP mínim amb sessió en caché i
  re-handshake), launcher scripts/run-voicestudio.sh (app si cal + proxy foreground),
  UI: tercera opció "Natural — VoiceStudio" amb endpoint propi i hints i18n,
  fallback a veu de navegador. check.sh afegeix py_compile dels .py de scripts/.
  Verificat en viu: /health backend:true, /tts → WAV 219 KB. Peses: logs a
  harness/logs/voicestudio_tts/ (per al gate).

_Note each significant step: files created, decisions, blockers._

- ...

## Next step

_If the session is interrupted, this is what the next session should do first._
