# Requirements: voicestudio_tts

The local-mode interviewer voice currently offers Piper (neural, monotone) and the
browser's SpeechSynthesis (variable quality). VoiceStudio (local OmniVoice backend)
provides natural designed/cloned voices — the interviewer voice is the core of a
VOICE interview simulator.

## R1
The system SHALL expose a CORS-enabled TTS proxy on :8083 (standard library only):
`GET /health` reports `{status, backend}` and `POST /tts {"text","lang"}` returns
audio bytes (`audio/ogg` or `audio/wav`) synthesized by the VoiceStudio backend
using the configured voice profile.

## R2
The launcher `scripts/run-voicestudio.sh` SHALL start the VoiceStudio app when its
backend (:3900) is not reachable, wait for it, and then serve the proxy in the
foreground; it SHALL be idempotent when the backend is already up, and SHALL point
the engine's Hugging Face cache at `/home/jordi/models/hf-cache`.

## R3
The settings drawer SHALL offer a third TTS engine option `Natural (VoiceStudio)`
with its endpoint field (default `http://localhost:8083/tts`); selecting it SHALL
hide the browser-voice dropdown and the Piper endpoint, and `speech.tts` SHALL
route to it. On failure it SHALL fall back to the browser voice with a visible
error (never a silent turn).

## R4
All new UI copy SHALL be bilingual (i18n keys, es+en); `file://` still works with
zero servers; the demo mode remains byte-identical.

## R5
The system SHALL NOT change Piper/browser providers' behavior, the scorer, or the
demo defaults; VoiceStudio is additive and optional.
