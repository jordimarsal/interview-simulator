# Implementation progress: interviewer_breadth

feature: interviewer_breadth

## Traceability

| Requirement | Test(s)                     | Implementation file(s)         | Status |
|-------------|-----------------------------|--------------------------------|--------|
| R1          | test_requirement_markers    | js/agent.js (THREAD_SWITCH, turnNumber, nextQuestionRemote) | done |
| R2          | test_requirement_markers    | js/agent.js (same guard)       | done   |
| R3          | test_requirement_markers    | js/agent.js (isStar guard) + structural dispatch | done |
| R4          | test_requirement_markers    | js/offers.js (syncPool)        | done   |
| R5          | test_requirement_markers    | tests/breadth_test.js (R5; setTopics path untouched) | done |
| R6          | test_requirement_markers    | js/agent.js (reviewSystem/ASR_NOTE), js/app.js (fireReview)  | done |
| R7          | test_requirement_markers    | js/agent.js (reviewRemote, reviewBuiltin) | done |
| R8          | test_requirement_markers    | js/questions.js untouched (proxies in breadth_test/test_breadth) | done |

`test_requirement_markers` is parametrized per requirement (`[R1]`…`[R8]` over
`MARKERS` in `tests/test_breadth.py`); the old `test_r1`…`test_r8` one-liners
became cases of that single test.

## Batch 1 (T1–T3) — 2026-10-16

- `js/agent.js`: `THREAD_SWITCH` {es,en} + `turnNumber(history)`; `let prompt` +
  append when `turn % 3 === 0` and not STAR. Design amendment, documented:
  the instruction is bilingual (like Q_SYSTEM) instead of Spanish-wrapper-only —
  the session runs in English and a behavioral instruction must not fight the
  output language (the adjacent hardcoded Spanish "TEMAS PERMITIDOS" line stays
  as-is; changing it is out of scope).
- `js/offers.js`: `syncPool()` labels = [current stage (or company)] → other
  stages → gaps, deduped, localized via tx().
- `tests/breadth_test.js`: module harness per CONTRACTS §5 (eval + stubs;
  fetch captures bodies; Config/I18N/CustomEvent stubs). 16 assertions, R1–R4.
  Fixture lessons: STAR needs stories (setStar no-ops without them) and the
  fixture must be active before the R3 section — both encoded in the test.
- `scripts/check.sh`: Gate 3 = `node tests/breadth_test.js`.
- Gates: harness/init.sh green → logs/interviewer_breadth/batch-1.log.

## Batch 2 (T4–T6) — pending
