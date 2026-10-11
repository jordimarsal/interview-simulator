# Tasks: voicestudio_tts

- [x] T1: Proxy CORS :8083 (`scripts/voicestudio/server.py`): /health, /tts, client
      MCP mínim amb sessió en caché, propagació d'errors
      depends_on: (none)
      refs: R1
- [x] T2: `run-voicestudio.sh` (AppImage si cal + exec del proxy; idempotent)
      depends_on: T1
      refs: R2
- [x] T3: UI + JS: opció d'engine, endpoint, hint i18n, fallback a browser voice
      depends_on: T1
      refs: R3, R4
- [x] T4: Verificació (check.sh + init.sh + smoke amb backend viu) + docs (README
      serveis) + demanar Completion Gate
      depends_on: T3
      refs: R1, R2, R3, R4, R5
