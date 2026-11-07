# Historical log (append-only)

> Each time a session closes, its summary is appended here.
> Do not edit previous entries. Only append.

Entry shape — the `retro:` line is the per-feature efficiency record
(inspect it to see where process friction accumulates):

    ## <date> — <feature>

    <3-5 line summary>

    retro: <n> dispatches · <s> stalls · <r> restarts
---

## 2026-10-06 — offer_mode (done)

- **What:** per-offer interview mode — stage question sets (`apply/sets/<empresa>.json` →
  `js/offer-sets.js` via `scripts/build-offer-sets.py`), gap probing in remote prompts,
  stage selector, STAR drill (client-owned pointer, 2 turns per story), offline builtin
  fallback, drawer UI (offer/stage/STAR/file loader), config persistence, 16 i18n keys (es+en).
- **Also:** harness-standard v0.4.1 installed (opencode); project contracts moved to
  `CONTRACTS.md` (AGENTS.md is installer-managed and points to it); real gates wired
  (`npm test` → `scripts/check.sh`); badge added to README.
- **Bugs found & fixed:** orb.js `this` loss killed the rAF loop 2,6s into agent mode
  (latent, real browser too) — CONTRACTS §6 #9; `Offers.setStage()` validated against
  its own not-yet-written state — §6 #10.
- **Verification:** check.sh green · Node harness 29/29 · e2e jsdom 19/19 (classic +
  full STAR session to verdict) · harness/init.sh green.
- **Sets shipped:** back_market (6 stages), yaba, preply, clarivate, extia.
- **Deviations:** hybrid-pragmatic flow agreed with the human — work executed in-session
  by one agent (spec → gate → batches → gate), no implementer subagents.
- retro: 0 dispatches · 0 stalls · 0 restarts (in-session hybrid flow)

---

## 2026-10-06 — harness upgraded v0.4.1 → v0.6.0 (maintenance)

- `--update --hybrid`: workflow now hybrid (formalized in harness-standard
  v0.6.0 — the in-session flow used for offer_mode, now with mandatory
  evidence logs in harness/logs/<feature>/ and archived traceability).
- Merge-back after update (edits live outside the workflow markers):
  CONTRACTS.md as mandatory step 1 + repo-map rows re-inserted into AGENTS.md;
  opencode.json build permission corrected (stack now detects node — npm test
  is the gate; no build step in this repo). Pre-update copies in
  harness/backup/2026-10-06T181552Z/ (gitignored — content in git history).
- Verified: harness/init.sh green · Node harness 29/29 · e2e 19/19.

---

## 2026-10-06 — harness v0.7.1: project block (maintenance)

- harness-standard v0.7.0/v0.7.1 add the `harness:project` block: entry-file
  additions survive --update and are not counted as customizations.
- Migrated: AGENTS.md restored to template shape (§1 + map pristine); the
  CONTRACTS.md mandate and project map rows moved INSIDE the project block;
  package.json gained a no-op `build` script so opencode.json matches the
  template render byte-for-byte.
- Result: two consecutive --update runs created zero backups; block content
  and hybrid workflow preserved.

---

## Sessió 2026-10-16 (tarda) — interviewer_breadth: done (2 batches, mateixa sessió hybrid)

**Context**: pila local de l'entrevista operativa (`~/ia/run-interview.sh` wrapper →
`scripts/run-interview.sh`; qwen36-35b-distill amb `--reasoning-budget 0`,
whisper :8081, piper :8082). `run-agent.sh` del repo actualitzat (model per defecte
qwen36 + `--jinja --reasoning-budget 0 -c 32768` + `AGENT_EXTRA_FLAGS`); README
de llançadors al dia. Tancament administratiu: `voicestudio_tts` → `done`
(estava `in_progress` antiquat; log en viu del 10-10 documentat, dir de logs buit — notat).

**Feature interviewer_breadth (R1–R8, 6 tasques, 2 batches)** — origen: transcript
real amb oferta yaba activa on l'entrevistador remot va encadenar 5 preguntes sobre
el mateix micro-fil (idempotència→dedup→hashing).
- R1–R3 drill budget posicional: torns 3/6/9 porten `THREAD_SWITCH` (es/en);
  STAR exempt (guard + dispatch estructural). `turnNumber(history)` sense estat.
- R4–R5 `syncPool()`: labels = stage actual (o empresa) → resta de stages → gaps,
  dedup; només prompt remot (pool literal builtin intacte). Sense oferta: idèntic.
- R6–R7 review ASR-aware: `reviewSystem(lang, sttEngine)` + `ASR_NOTE` quan
  stt ∈ {whisper, browser}; esquema i enum `cat` intactes; fallback builtin igual.
- R8 zero regressions: questions.js no tocat.
- Verificació: Gate 3 nou (`node tests/breadth_test.js`, 30 assercions de
  prompt/esquema amb stubs window/fetch) + pont de traçabilitat
  `tests/test_breadth.py` (el validador del harness resol identificadors Python;
  cada `test_r<n>` reexecuta el JS). `check-traceability.py` 8/8 PASS
  (specs/interviewer_breadth/review.md). Sonda en viu qwen36: amb instrucció 3/3
  canvis de tema vs 3/3 follow-ups sense.
- **Gates**: Spec Gate aprovat ("ok"), Completion Gate aprovat ("aprovat") — registre
  a specs/interviewer_breadth/review.md. Logs: logs/interviewer_breadth/batch-{1,2}.log.
- **Esmenes de disseny documentades** (impl_interviewer_breadth.md): instrucció
  bilingüe (com Q_SYSTEM, no només wrapper castellà); nota ASR via setting `stt`
  (límit: fallback editor manual la pateix innecessàriament — hedged, acceptat).
- **Lliçó de harness**: check-traceability.py (protocol v1.1) exigeix línia
  `feature: <nom>` als impl_*.md i identificadors de test Python — per a repos JS,
  pont py que reexecuta el gate JS. Candidat a millora upstream del tool.
