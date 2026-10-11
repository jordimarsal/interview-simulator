#!/usr/bin/env python3
"""VERBATIM · VoiceStudio TTS proxy
GET  /health                     →  {"status":"ok","server":"voicestudio-tts","backend":bool}
POST /tts  {"text","lang"}       →  audio/ogg | audio/wav   (CORS)
Standard library only. Talks the VoiceStudio backend MCP (mounted at /mcp) with a
cached session, and serves the synthesized audio to the browser so file:// pages
never hit cross-origin audio endpoints.

Environment:
    VOICESTUDIO_URL      VoiceStudio backend (default: http://127.0.0.1:3900)
    VOICESTUDIO_PROFILE  voice profile id for the interviewer
                         (default: 19ca31bb — "Corporate", design EN)
    VOICESTUDIO_TTS_PORT listen port (default: 8083)

Errors: backend down / render failure → 503 {"error": "..."}; the browser then
falls back to the speech-synthesis voice (never a silent turn).
"""
import base64
import json
import os
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

VS_URL = os.environ.get("VOICESTUDIO_URL", "http://127.0.0.1:3900").rstrip("/")
PROFILE = os.environ.get("VOICESTUDIO_PROFILE", "19ca31bb")
PORT = int(os.environ.get("VOICESTUDIO_TTS_PORT", "8083"))

_session = {"id": None}


def _mcp(payload, timeout=300):
    """One MCP Streamable-HTTP round trip. Returns (ok, data_or_error_text)."""
    hdrs = {"Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "X-OmniVoice-Client-Id": "verbatim"}
    if _session["id"]:
        hdrs["mcp-session-id"] = _session["id"]
    req = urllib.request.Request(VS_URL + "/mcp/", json.dumps(payload).encode(), hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        sid = r.headers.get("mcp-session-id")
        if sid:
            _session["id"] = sid
        raw = r.read().decode()
    result = None
    error = None
    for line in raw.splitlines():
        if line.startswith("data: "):
            try:
                d = json.loads(line[6:])
            except Exception:
                continue
            if d.get("id") == payload.get("id"):
                if d.get("error"):
                    error = str(d["error"].get("message", d["error"]))[:200]
                else:
                    result = d
    if result is None and error is None:
        # el servidor pot respondre application/json pla (sense framing SSE):
        # el MCP Streamable HTTP ho permet per a qualsevol petició
        try:
            d = json.loads(raw)
            if isinstance(d, dict) and d.get("id") == payload.get("id"):
                if d.get("error"):
                    error = str(d["error"].get("message", d["error"]))[:200]
                else:
                    result = d
        except Exception:
            pass
    if result is None:
        return False, error or "no response from VoiceStudio backend"
    content = (result.get("result") or {}).get("content") or []
    text = content[0].get("text", "") if content else ""
    try:
        return True, json.loads(text)
    except Exception:
        return False, text[:200]


def _ensure_session():
    """(Re)initialize the MCP session; returns True when /mcp answers."""
    _session["id"] = None
    ok, _ = _mcp({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                  "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                             "clientInfo": {"name": "verbatim", "version": "1.0"}}}, timeout=60)
    if not ok:
        return False
    _mcp({"jsonrpc": "2.0", "method": "notifications/initialized"})
    return True


def _backend_up():
    try:
        urllib.request.urlopen(VS_URL + "/.well-known/voicestudio-speech", timeout=3)
        return True
    except Exception:
        return False


def _synthesize(text):
    """WAV/Opus bytes via MCP generate_speech. Raises RuntimeError with the reason."""
    last = ""
    for attempt in (1, 2):  # one fresh-handshake retry (backend restarts on idle)
        if not _session["id"] and not _ensure_session():
            raise RuntimeError("VoiceStudio backend is not responding")
        ok, data = _mcp({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                         "params": {"name": "generate_speech",
                                    "arguments": {"text": text, "profile_id": PROFILE}}})
        if ok and "audio_url" in data:
            audio_url = VS_URL + data["audio_url"] if data["audio_url"].startswith("/") else data["audio_url"]
            with urllib.request.urlopen(audio_url, timeout=60) as r:
                ctype = r.headers.get("Content-Type", "audio/wav")
                return r.read(), ctype
        if ok and "wav_base64" in data:
            return base64.b64decode(data["wav_base64"]), "audio/wav"
        last = str(data)[:180]
        _session["id"] = None  # force a fresh handshake for the retry
    raise RuntimeError(last)


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, code, obj):
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(obj).encode())

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        if self.path == "/health":
            self._json(200, {"status": "ok", "server": "voicestudio-tts",
                             "backend": _backend_up()})
            return
        self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/tts":
            self._json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            self._json(400, {"error": "invalid JSON body"})
            return
        text = (body.get("text") or "").strip()
        if not text:
            self._json(400, {"error": "missing text"})
            return
        try:
            audio, ctype = _synthesize(text)
        except RuntimeError as e:
            self._json(503, {"error": str(e)})
            return
        except Exception as e:  # noqa: BLE001 - proxy edge: answer, never crash
            self._json(502, {"error": str(e)[:180]})
            return
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(audio)


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
