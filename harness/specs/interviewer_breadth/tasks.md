# Tasks: interviewer_breadth

- [x] T1: Drill budget in `js/agent.js` — `turnNumber(history)` helper + R1/R2 prompt instruction in `nextQuestionRemote` (switch at turn % 3 === 0, STAR-exempt)
      depends_on: (none)
      refs: R1, R2, R3
      evidence: logs/interviewer_breadth/batch-1.log

- [x] T2: Broader offer labels in `js/offers.js` — `syncPool()` builds [current stage/company, *other stage labels*, *gaps*], deduped, localized
      depends_on: (none)
      refs: R4
      evidence: logs/interviewer_breadth/batch-1.log

- [x] T3: `tests/breadth_test.js` (part 1) — harness skeleton + assertions for R1 (switch text present at turn 3, absent at turns 1–2), R3 (STAR stub → absent), R4 (labels breadth with a 3-stage fake set); wire `node tests/breadth_test.js` into `scripts/check.sh` as Gate 3
      depends_on: T1, T2
      refs: R1, R2, R3, R4
      evidence: logs/interviewer_breadth/batch-1.log (16/16 assertions + all gates green)

- [x] T4: ASR-aware review — `reviewAnswer(question, answer, sttEngine)` param, note in `reviewRemote` system prompt, `fireReview` passes `Config.get().stt`
      depends_on: T1
      refs: R6
      evidence: logs/interviewer_breadth/batch-2.log

- [x] T5: `tests/breadth_test.js` (part 2) — R5 (no-offer labels = checked topics only), R6 (note present for whisper/browser, absent without engine), R7 (schema + cat enum + builtin fallback), R8 (builtin pick untouched)
      depends_on: T3, T4
      refs: R5, R6, R7, R8
      evidence: logs/interviewer_breadth/batch-2.log (30/30 assertions)

- [x] T6: Batch gates + live probe — `harness/init.sh` green with logs saved; real-server probe (turn 3 question shows a thread switch with qwen36 served by scripts/run-agent.sh); `check-traceability.py` output saved as `review.md` evidence
      depends_on: T5
      refs: R1, R2, R3, R4, R5, R6, R7, R8
      evidence: logs/interviewer_breadth/batch-2.log · specs/interviewer_breadth/review.md (8/8 PASS) · sonda en viu al log del batch

## Batches
- Batch 1: T1–T3 (questioner breadth) — lands with green gates on its own.
- Batch 2: T4–T6 (review + verification) — idem.
