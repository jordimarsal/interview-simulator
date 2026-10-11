# Design: voicestudio_tts

## Fitxers nous

| Fitxer | Contingut |
|---|---|
| `scripts/voicestudio/server.py` | Proxy CORS :8083 (stdlib). `GET /health`, `POST /tts {text,lang}`. Client MCP mínim (initialize → initialized → tools/call `generate_speech`) amb sessió en caché; accepta `wav_base64` (resources) o `audio_url` (files) i respon bytes. El 400/422/503 del backend es propaga com a 503 amb el missatge. |
| `scripts/run-voicestudio.sh` | Arranca l'AppImage si :3900 no respon (nohup + espera 120 s) i després `exec` el proxy en primer pla. Idempotent amb `verbat_already_running`. |

## Fitxers modificats

| Fitxer | Canvi |
|---|---|
| `js/config.js` | `DEFAULTS.vsUrl = "http://localhost:8083/tts"`; comentari d'engines. |
| `interview.html` | `<option value="voicestudio">` al select; input `cfg-vs` (classe `vs-only`). |
| `js/app.js` | `syncTtsEngineUi`: oculta `.browser-voice-only` amb piper **o** voicestudio, i `.vs-only` només amb voicestudio; el save inclou `vsUrl`. |
| `js/speech.js` | `vsTts` (mirall de `piperTts`: blob → play, fallback browser + `err_tts_voicestudio`); dispatch al `tts()`. |
| `js/i18n.js` | `s_tts_vs_hint`, `err_tts_voicestudio` (es+en). |
| `scripts/check.sh` | `python3 -m py_compile` per als nous `.py` de scripts/ (gate barat). |

## Configuració (env del proxy)

```
VOICESTUDIO_URL     http://127.0.0.1:3900
VOICESTUDIO_PROFILE 19ca31bb   (Corporate, design EN)
VOICESTUDIO_TTS_PORT 8083
```

El perfil viu a la config del servei (no a la UI): canviar de veu = canviar
d'entorn, com Piper amb les veus onnx.

## Decisions

1. **Proxy CORS en comptes de cridar VoiceStudio des del navegador**: el backend de
   VoiceStudio no garanteix CORS al `/audio/*`, i el projecte és `file://` — un
   proxy mateix-origen-que-Piper manté el patró existent i aïlla el protocol MCP.
2. **El proxy no arrenca l'AppImage**: ho fa el launcher (separació servei/GUI); el
   proxy reporta `backend:false` i 503 si l'app és tancada.
3. **Fallback a browser voice en error** (mai torn silenciós), mateix contracte que
   Piper.

## Alternativa descartada

Cridar l'API REST nua del backend (`POST /generate`): el schema no està documentat
(422 amb `text`, espera un altre cos) i canvia entre versions; el MCP és el contracte
públic i estable.
