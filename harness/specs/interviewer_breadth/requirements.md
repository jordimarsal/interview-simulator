# Requirements: interviewer_breadth

> Origin: live-session evidence (2026-10-16, user transcript with yaba offer active).
> The remote interviewer chained 5 questions on one micro-thread (idempotency →
> dedup → hashing → conflicts) because (a) the system prompt says "tied to the
> previous answer", (b) with an offer active the permitted-topics list collapses
> to one stage label + gaps, and (c) nothing caps consecutive follow-ups.

## R1
When the remote interviewer is about to ask a question whose turn number (interviewer turns already asked in the session, plus one) is a multiple of 3, the system shall include in the question prompt an explicit instruction to open a new thread on a topic not present in the previous two questions.

## R2
When the turn number is not a multiple of 3, the system shall keep the current prompt behavior (probe the candidate's previous answer).

## R3
While STAR mode is active, the system shall not include the R1 switch instruction (deep follow-ups per story are the STAR feature).

## R4
When an offer set is active and STAR mode is off, `topicLabels(lang)` shall return the active stage's label (or the company name when no stage is selected) followed by every other stage's label of the active set and then the set's gap topics.

## R5
When no offer set is active, `topicLabels(lang)` shall return only the generic topics currently checked by the user, unchanged from current behavior.

## R6
Where the candidate answer text was captured by a speech-to-text engine (`stt` engine `whisper` or `browser`), the remote review request shall include in its system prompt a note instructing the reviewer not to flag phonetically plausible transcription mishearings as vocabulary errors.

## R7
The review result shall keep the `{errors:[{cat,text}], good:[string...]}` schema with `cat ∈ {gramatica, vocabulario, concepto}` in both remote and builtin fallback paths.

## R8
The system shall not alter builtin-mode question selection, bank ordering, or the offer STAR story pointer mechanics.

## Verification notes
- R1–R7 are verifiable with a Node module harness (eval module with window/fetch stubs, capture request bodies) wired into `scripts/check.sh` as a new gate.
- R8 is verified by the existing e2e jsdom scene 1 (classic mode) staying green, plus the harness asserting builtin pick logic is untouched.
- LLM compliance with the R1 instruction (does the model actually switch topics?) is behavioral, verified by a live probe in T6, not by the gate.
