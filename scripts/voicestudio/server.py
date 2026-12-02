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


def _headers():
    """Request headers, carrying the cached MCP session when there is one."""
    hdrs = {"Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "X-OmniVoice-Client-Id": "verbatim"}
    if _session["id"]:
        hdrs["mcp-session-id"] = _session["id"]
    return hdrs


def _mcp_post(payload, timeout):
    """POST /mcp and return the raw body (caching the session id on the way)."""
    req = urllib.request.Request(VS_URL + "/mcp/", json.dumps(payload).encode(), _headers())
    with urllib.request.urlopen(req, timeout=timeout) as r:
        sid = r.headers.get("mcp-session-id")
        if sid:
            _session["id"] = sid
        return r.read().decode()


def _answer(message, payload_id):
    """(result, error) for one decoded JSON-RPC message; (None, None) when it is
    not the answer to payload_id."""
    if message.get("id") != payload_id:
        return None, None
    if message.get("error"):
        return None, str(message["error"].get("message", message["error"]))[:200]
    return message, None


def _sse_answer(raw, payload_id):
    """(result, error) from the SSE framing (the backend may send several)."""
    result = error = None
    for line in raw.splitlines():
        if line.startswith("data: "):
            try:
                message = json.loads(line[6:])
            except Exception:
                continue
            found, err = _answer(message, payload_id)
            if found is not None:
                result = found
            if err is not None:
                error = err
    return result, error


def _plain_answer(raw, payload_id):
    """(result, error) when the backend answers application/json: el MCP
    Streamable HTTP ho permet per a qualsevol petició (sense framing SSE)."""
    try:
        message = json.loads(raw)
    except Exception:
        return None, None
    if not isinstance(message, dict):
        return None, None
    return _answer(message, payload_id)


def _content(result):
    """(ok, data_or_text) from an MCP result envelope."""
    content = (result.get("result") or {}).get("content") or []
    text = content[0].get("text", "") if content else ""
    try:
        return True, json.loads(text)
    except Exception:
        return False, text[:200]


def _mcp(payload, timeout=300):
    """One MCP Streamable-HTTP round trip. Returns (ok, data_or_error_text)."""
    raw = _mcp_post(payload, timeout)
    result, error = _sse_answer(raw, payload.get("id"))
    if result is None and error is None:
        result, error = _plain_answer(raw, payload.get("id"))
    if result is None:
        return False, error or "no response from VoiceStudio backend"
    return _content(result)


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
    for _ in (1, 2):  # one fresh-handshake retry (backend restarts on idle)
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
        except Exception as e:  # proxy edge: answer, never crash
            self._json(502, {"error": str(e)[:180]})
            return
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(audio)


if __name__ == "__main__":
    # Local, loopback-bound dev server spoken to by a file:// frontend: TLS is
    # not applicable (a self-signed cert would break the browser fetch).
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()  # NOSONAR — loopback-only dev server
