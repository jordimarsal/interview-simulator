"""interviewer_breadth — traceability bridge (protocol §5).

The executable gate is tests/breadth_test.js (Gate 3 in scripts/check.sh).
harness/tools/check-traceability.py resolves test identifiers from Python
files under tests/, so each function here re-runs the JS harness and asserts
the [OK] markers that belong to one requirement. Run standalone:

    python3 tests/test_breadth.py      # runs all, exit 0 = pass
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
JS = HERE / "breadth_test.js"

MARKERS = {
    "R1": ["turn 3 prompt carries the switch instruction",
           "turn 6 prompt carries the switch instruction"],
    "R2": ["turn 2 prompt has no switch instruction",
           "turn 1 (no history) has no switch instruction"],
    "R3": ["STAR turn-3 prompt has no switch instruction",
           "STAR prompt bypasses the topics line entirely"],
    "R4": ["no stage: all three stage labels present",
           "stage selected: current stage first",
           "stage selected: no duplicates"],
    "R5": ["R5: checked-topic-only list"],
    "R6": ["whisper answer: review prompt carries the ASR note",
           "browser answer: review prompt carries the ASR note",
           "no engine: no ASR note (conservative)"],
    "R7": ["R7 remote: cat within enum",
           "R7 builtin: cats within enum"],
    "R8": ["bank size unchanged (CONTRACTS: 26)",
           "STAR pointer API still present"],
}


def _run_js() -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", str(JS)], capture_output=True, text=True, timeout=120
    )


def _assert_markers(req: str) -> None:
    p = _run_js()
    assert p.returncode == 0, "breadth_test.js failed:\n%s\n%s" % (p.stdout, p.stderr)
    for marker in MARKERS[req]:
        assert ("[OK]   " + marker) in p.stdout, "missing OK marker: " + marker


def test_r1() -> None: _assert_markers("R1")
def test_r2() -> None: _assert_markers("R2")
def test_r3() -> None: _assert_markers("R3")
def test_r4() -> None: _assert_markers("R4")
def test_r5() -> None: _assert_markers("R5")
def test_r6() -> None: _assert_markers("R6")
def test_r7() -> None: _assert_markers("R7")
def test_r8() -> None: _assert_markers("R8")


if __name__ == "__main__":
    failed = 0
    for name in sorted(MARKERS):
        fn = globals()["test_" + name.lower()]
        try:
            fn()
            print("[OK]   " + name)
        except AssertionError as e:
            failed += 1
            print("[FAIL] " + name + " — " + str(e))
    sys.exit(1 if failed else 0)
