# Design: interviewer_breadth

## Approach

Three independent, small mechanisms, all prompt-side (no state machines, no new
modules):

1. **Drill budget by turn parity** — the app cannot classify a freeform LLM
   question as "follow-up vs new thread" deterministically, so enforcement is
   positional: turns 3, 6, 9… carry a "close the current thread, open a new
   one" instruction; turns 1–2 of each block keep today's probing behavior.
   Turn number is derived from `history` (count of `role === "agent"` entries
   + 1) — stateless, robust to re-record flows.
2. **Breadth by construction** — with an offer active (non-STAR), the labels
   that feed "TEMAS PERMITIDOS" stop being just the current stage + gaps and
   become: current stage label (or company) → every other stage's label → gap
   topics. The literal offer pool (builtin) is untouched: labels only affect
   the remote prompt (CONTRACTS §3 "Temas").
3. **ASR-aware review** — `reviewAnswer` gains an optional third parameter
   with the capture engine; when it is an ASR engine, the review system prompt
   gains a hedged note ("the text may be an automatic transcription; do not
   flag phonetically plausible mishearings as vocabulary errors").

## Files to create or modify

| File | Change |
|---|---|
| `js/agent.js` | `nextQuestionRemote()`: turn-number helper + R1/R2 instruction (Spanish wrapper text, consistent with the adjacent hardcoded "TEMAS PERMITIDOS" line; STAR check via `window.Offers.isStar()`); `reviewAnswer(question, answer, sttEngine)` + `reviewRemote(question, text, lang, sttEngine)`: optional ASR note in the system prompt (R6). |
| `js/offers.js` | `syncPool()`: broaden `labels` per R4 (current stage/company first, then other stages, then gaps; dedupe, preserve order). |
| `js/app.js` | `fireReview()`: pass the capture engine (`Config.get().stt`) as third arg to `reviewAnswer`. |
| `tests/breadth_test.js` | **New.** Pure-Node harness (eval module with window/document/localStorage/fetch stubs; fetch stub captures request bodies and returns canned OpenAI-shaped responses). Asserts R1–R7 at prompt/schema level. Exit code = pass/fail. |
| `scripts/check.sh` | New Gate 3: `node tests/breadth_test.js`. |

No i18n keys, no HTML, no CSS changes (all new text is LLM-prompt-internal —
existing precedent: Q_SYSTEM, EVAL_SYSTEM, TEMAS line).

## Public signatures

```js
// js/agent.js — third param optional, default "" (no note) => backwards compatible
Agent.reviewAnswer(question, answer, sttEngine) // sttEngine: "" | "whisper" | "browser"

// internal, unchanged signatures
nextQuestionRemote(history, lang)      // derives turn number from history
reviewRemote(question, text, lang, sttEngine)
Offers.syncPool()                      // unchanged signature, richer labels
Questions.topicLabels(lang)            // unchanged contract, broader list while offer active
```

## Exceptions and error cases

| Case | Behavior | Req |
|---|---|---|
| `window.Offers` absent (bare module harness) | treat as non-STAR → R1 instruction applies | R1, R3 |
| `history` empty/absent | turn number = 1 → no switch instruction | R1, R2 |
| `reviewAnswer` called without `sttEngine` (old callers, builtin path) | no ASR note (conservative: note only when explicitly ASR) | R6 |
| Offer set with a single stage | labels = [stage] + gaps; no "other stages" segment | R4 |
| Stage labels are `{es,en}` objects | localize each with `tx(label, lang)` like `syncPool` already does | R4 |
| Remote review chat fails | existing catch → `reviewBuiltin` fallback, unchanged | R7 |

## Contract amendment (explicit)

- `offer_mode` acceptance says "no offer active => behavior byte-identical to
  the current simulator". That clause scopes the OFFER feature: this feature
  intentionally changes classic-mode remote prompts (R1/R2/R6 apply with or
  without an offer). Approved behavior change; no offer-mode code path loses
  its identity (R3 keeps STAR intact, R4/R5 keep the offer/no-offer split).
- Review `cat` enum stays exactly `{gramatica, vocabulario, concepto}`
  (app.js `REVIEW_CATS` maps icons by token — R7).

## Discarded alternatives

1. **LLM-based thread classification** ("is Q(n) a follow-up of Q(n-1)?" — one
   extra call per turn): +latency +cost per turn, non-deterministic, and the
   verdict still needs a policy. Rejected for positional parity.
2. **Keyword/semantic tagging of asked questions into the 6 generic topics**,
   to rotate tags app-side: brittle bilingual matching, false positives, more
   state. Rejected.
3. **Regenerate-on-follow-up** (reject and re-ask when the model returns a
   question too similar to the previous one): wasteful multi-call loops with
   real latency in a spoken interview. Rejected.
4. **Stateful gap pointer in Offers (mirroring the STAR story pointer)**:
   would deterministically rotate gaps, but adds persisted state and STAR-like
   machinery to non-STAR sessions; the parity instruction achieves the switch
   with zero new state. Rejected for this iteration (candidate for a follow-up
   if live probes show the model ignoring the instruction).
