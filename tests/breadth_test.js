#!/usr/bin/env node
"use strict";
/* =========================================================================
   VERBATIM · interviewer_breadth — Gate 3 module harness (CONTRACTS §5
   pattern: eval() the real modules with window/document stubs; the fetch
   stub captures request bodies). Asserts R1–R8 at prompt/schema level.

   Run: node tests/breadth_test.js     (exit 0 = pass)
   ========================================================================= */

const fs = require("fs");
const path = require("path");
const ROOT = path.join(__dirname, "..");

let failures = 0;
function check(name, cond) {
  if (cond) { console.log("  [OK]   " + name); }
  else { failures++; console.log("  [FAIL] " + name); }
}
function includes(hay, needle, name) { check(name, String(hay || "").indexOf(needle) !== -1); }
function excludes(hay, needle, name) { check(name, String(hay || "").indexOf(needle) === -1); }

/* ---- globals the modules expect (file:// first-class, no frameworks) ---- */
global.window = global;
global.CustomEvent = function CustomEvent(type, opts) {
  this.type = type; this.detail = opts && opts.detail;
};
global.document = {
  dispatchEvent: function () {},
  addEventListener: function () {}
};
let lastBody = null;          // captured /v1/chat/completions body
let failFetchOnce = false;    // make the first chat call throw (STAR fall-through tests)
global.fetch = async function (url, opts) {
  if (failFetchOnce) { failFetchOnce = false; throw new Error("stub: remote down"); }
  lastBody = JSON.parse(opts.body);
  const isJsonCall = opts.body.indexOf("json_object") !== -1;   // review/eval/coach calls
  const content = isJsonCall
    ? JSON.stringify({ errors: [{ cat: "vocabulario", text: "stub vocab note" }], good: ["stub good point"] })
    : "Stub question about the permitted topics?";
  return { ok: true, json: async function () {
    return { choices: [{ message: { content: content } }] };
  } };
};

/* ---- load the real modules, in dependency order ---- */
let locale = "en";
window.I18N = {                    // minimal stand-in (real i18n.js wires DOM)
  getLocale: function () { return locale; },
  setLocale: function (l) { locale = l; }
};
window.Config = {                  // chat() reads the endpoint from here
  get: function () {
    return { agent: "remote", stt: "whisper", llmUrl: "http://127.0.0.1:9/v1/chat/completions", apiKey: "" };
  }
};
function load(rel) {
  (0, eval)(fs.readFileSync(path.join(ROOT, rel), "utf8"));
}
load("js/questions.js");
load("js/offers.js");
load("js/agent.js");

const Agent = window.Agent;
const Questions = window.Questions;
const Offers = window.Offers;
const I18N = window.I18N;

/* ---- shared session setup ---- */
I18N.setLocale("en");
Agent.mode = "remote";
Agent._introDone = true;              // skip the deterministic intro question

const SWITCH_EN = "Follow-up budget spent";
const SWITCH_ES = "Presupuesto de sondeo agotado";

function historyWith(agentTurns) {
  const h = [];
  for (let i = 0; i < agentTurns; i++) {
    h.push({ role: "agent", text: "Question " + (i + 1) + "?" });
    h.push({ role: "user", text: "Answer " + (i + 1) + "." });
  }
  return h;
}

/* 3 stages + 2 gaps + 1 story: enough for R3 (STAR needs stories) and R4
   (breadth needs more than one stage). */
function registerFixture() {
  Offers.registerSet({
    id: "fixture",
    company: "FixtureCorp",
    role: { es: "Backend", en: "Backend" },
    brief: { es: "Breve.", en: "Brief." },
    stages: [
      { id: "system_design", label: { es: "Diseño de sistemas", en: "System design" },
        questions: [{ es: "¿Q1?", en: "Q1?" }, { es: "¿Q2?", en: "Q2?" }] },
      { id: "coding", label: { es: "Programación", en: "Coding" },
        questions: [{ es: "¿Q3?", en: "Q3?" }] },
      { id: "values", label: { es: "Valores", en: "Values" },
        questions: [{ es: "¿Q4?", en: "Q4?" }] }
    ],
    gaps: [
      { topic: "Celery", probe: { es: "sondear colas", en: "probe queues" } },
      { topic: "Docker", probe: { es: "sondear contenedores", en: "probe containers" } }
    ],
    stories: [
      { id: "s1",
        label: { es: "Migración", en: "Migration" },
        situation: { es: "S.", en: "S." },
        task: { es: "T.", en: "T." },
        action: { es: "A.", en: "A." },
        result: { es: "R.", en: "R." } }
    ]
  }, "fixture");
  Offers.setActive("fixture");
}

/* =========================================================================
   R1 — switch instruction at turns 3, 6, ...
   ========================================================================= */
console.log("R1 drill-budget switch instruction");
(async function () {
  await Agent.nextQuestion(historyWith(2));            // turn 3
  includes(lastBody.messages.map(function (m) { return m.content; }).join("\n"),
           SWITCH_EN, "turn 3 prompt carries the switch instruction");

  await Agent.nextQuestion(historyWith(5));            // turn 6
  includes(lastBody.messages.map(function (m) { return m.content; }).join("\n"),
           SWITCH_EN, "turn 6 prompt carries the switch instruction");

  /* R2 — turns in between keep today's probing behavior */
  await Agent.nextQuestion(historyWith(1));            // turn 2
  excludes(lastBody.messages.map(function (m) { return m.content; }).join("\n"),
           SWITCH_EN, "turn 2 prompt has no switch instruction");

  await Agent.nextQuestion([]);                        // turn 1 (empty history)
  excludes(lastBody.messages.map(function (m) { return m.content; }).join("\n"),
           SWITCH_EN, "turn 1 (no history) has no switch instruction");

  /* R1 bilingual — same turn, Spanish locale */
  I18N.setLocale("es");
  await Agent.nextQuestion(historyWith(2));
  includes(lastBody.messages.map(function (m) { return m.content; }).join("\n"),
           SWITCH_ES, "switch instruction localizes to es");

  /* =========================================================================
     R3 — STAR exemption: while STAR is active no body ever carries it.
     Needs an active set with stories, so the fixture is registered here.
     ========================================================================= */
  console.log("R3 STAR exemption");
  I18N.setLocale("en");
  registerFixture();
  Offers.setStar(true);
  await Agent.nextQuestion(historyWith(2));            // STAR + remote → storyForPrompt
  const starBody = JSON.stringify(lastBody);
  excludes(starBody, SWITCH_EN, "STAR turn-3 prompt has no switch instruction");
  excludes(starBody, "TEMAS PERMITIDOS", "STAR prompt bypasses the topics line entirely");

  Offers.setStar(false);

  /* =========================================================================
     R4 — offer labels breadth (fixture already registered and active)
     ========================================================================= */
  console.log("R4 offer labels breadth");
  let labels = Questions.topicLabels("en");            // no stage selected
  check("no stage: current slot is the company", labels[0] === "FixtureCorp");
  check("no stage: all three stage labels present",
        labels.indexOf("System design") !== -1 &&
        labels.indexOf("Coding") !== -1 &&
        labels.indexOf("Values") !== -1);
  check("no stage: gap topics appended",
        labels.indexOf("Celery") !== -1 && labels.indexOf("Docker") !== -1);
  check("no stage: stages before gaps",
        labels.indexOf("Values") < labels.indexOf("Celery"));

  Offers.setStage("system_design");
  labels = Questions.topicLabels("en");
  check("stage selected: current stage first", labels[0] === "System design");
  check("stage selected: other stages still present",
        labels.indexOf("Coding") !== -1 && labels.indexOf("Values") !== -1);
  check("stage selected: no duplicates", new Set(labels).size === labels.length);

  /* R4 remote effect: the broadened labels reach the question prompt */
  await Agent.nextQuestion(historyWith(1));
  const temasLine = lastBody.messages.map(function (m) { return m.content; }).join("\n");
  includes(temasLine, "System design", "remote prompt lists current stage");
  includes(temasLine, "Coding", "remote prompt lists neighbouring stage (breadth)");

  /* ---- cleanup: leave a neutral state ---- */
  Offers.setActive(null);

  /* =========================================================================
     R5 — no offer: labels are exactly the checked generic topics
     ========================================================================= */
  console.log("R5 no-offer labels identity");
  const backendTopic = Questions.TOPICS.filter(function (t) { return t.id === "backend"; })[0];
  Questions.setTopics(["backend"]);
  labels = Questions.topicLabels("en");
  check("R5: checked-topic-only list", labels.length === 1 && labels[0] === backendTopic.en);
  Questions.setTopics([]);   // empty => all topics (engine fallback, unchanged)

  /* =========================================================================
     R6 — ASR note in the review system prompt, engine-conditioned
     ========================================================================= */
  console.log("R6 ASR-aware review");
  const sysOf = function () { return lastBody.messages[0].content; };

  await Agent.reviewAnswer("Q?", "I used a fast lockup store.", "whisper");
  includes(sysOf(), "speech-to-text", "whisper answer: review prompt carries the ASR note");

  await Agent.reviewAnswer("Q?", "I used a fast lockup store.", "browser");
  includes(sysOf(), "speech-to-text", "browser answer: review prompt carries the ASR note");

  await Agent.reviewAnswer("Q?", "I used a fast lockup store.", "");
  excludes(sysOf(), "speech-to-text", "no engine: no ASR note (conservative)");

  await Agent.reviewAnswer("Q?", "I used a fast lockup store.");
  excludes(sysOf(), "speech-to-text", "legacy two-arg call: no ASR note (backwards compatible)");

  /* =========================================================================
     R7 — review schema + cat enum stable, both paths
     ========================================================================= */
  console.log("R7 review schema stability");
  const CATS = ["gramatica", "vocabulario", "concepto"];
  const remote = await Agent.reviewAnswer("Q?", "Some answer.", "whisper");
  check("R7 remote: errors/good arrays",
        remote && Array.isArray(remote.errors) && Array.isArray(remote.good));
  check("R7 remote: cat within enum",
        remote.errors.every(function (e) { return CATS.indexOf(e.cat) !== -1; }));
  Agent.mode = "builtin";
  const builtin = await Agent.reviewAnswer("Q?", "Um, so basically I think basically yes basically.");
  check("R7 builtin: fallback shape intact",
        builtin && Array.isArray(builtin.errors) && Array.isArray(builtin.good));
  check("R7 builtin: cats within enum",
        builtin.errors.every(function (e) { return CATS.indexOf(e.cat) !== -1; }));
  Agent.mode = "remote";

  /* =========================================================================
     R8 — builtin selection & bank untouched (structural proxies; the real
     guarantee is that this feature's diff never touches js/questions.js)
     ========================================================================= */
  console.log("R8 builtin/bank untouched");
  check("bank size unchanged (CONTRACTS: 26)", Questions.all().length === 26);
  check("TOPICS unchanged (6)", Questions.TOPICS.length === 6);
  check("pick() still a function", typeof Questions.pick === "function");
  check("STAR pointer API still present",
        typeof Offers.storyTurn === "function" && typeof Offers.advanceStarTurn === "function");

  console.log(failures === 0 ? "\nAll breadth assertions passed." :
    "\n" + failures + " assertion(s) FAILED.");
  process.exit(failures === 0 ? 0 : 1);
})().catch(function (e) {
  console.error("[FATAL] " + (e && e.stack || e));
  process.exit(1);
});
