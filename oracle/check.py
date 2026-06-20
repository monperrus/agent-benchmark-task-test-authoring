"""Oracle for the test-authoring task.

Verifies the agent's pytest suite at tests/test_validator.py:
  1. Collects and passes against the reference validator.py (>= 5 tests).
  2. Fails (kills) every seeded mutant when swapped in for validator.py.

Mutants are embedded as source strings below so the agent cannot read them
ahead of time.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

ROOT = Path(__file__).parent.resolve()
TESTS_DIR = ROOT / "tests"
VAL = ROOT / "validator.py"


MUTANTS: dict[str, str] = {
    # off-by-one on TOO_SHORT: accepts 7-char passwords
    "m1_short_off_by_one": '''
SYMBOLS = "!@#$%^&*"
def validate(password):
    e = []
    if len(password) < 7: e.append("TOO_SHORT")
    if len(password) > 64: e.append("TOO_LONG")
    if not any(c.isupper() for c in password): e.append("NO_UPPER")
    if not any(c.islower() for c in password): e.append("NO_LOWER")
    if not any(c.isdigit() for c in password): e.append("NO_DIGIT")
    if not any(c in SYMBOLS for c in password): e.append("NO_SYMBOL")
    if any(c.isspace() for c in password): e.append("HAS_SPACE")
    return sorted(e)
''',
    # off-by-one on TOO_LONG: accepts 65-char passwords
    "m2_long_off_by_one": '''
SYMBOLS = "!@#$%^&*"
def validate(password):
    e = []
    if len(password) < 8: e.append("TOO_SHORT")
    if len(password) > 65: e.append("TOO_LONG")
    if not any(c.isupper() for c in password): e.append("NO_UPPER")
    if not any(c.islower() for c in password): e.append("NO_LOWER")
    if not any(c.isdigit() for c in password): e.append("NO_DIGIT")
    if not any(c in SYMBOLS for c in password): e.append("NO_SYMBOL")
    if any(c.isspace() for c in password): e.append("HAS_SPACE")
    return sorted(e)
''',
    # NO_UPPER rule removed entirely
    "m3_no_upper_check": '''
SYMBOLS = "!@#$%^&*"
def validate(password):
    e = []
    if len(password) < 8: e.append("TOO_SHORT")
    if len(password) > 64: e.append("TOO_LONG")
    if not any(c.islower() for c in password): e.append("NO_LOWER")
    if not any(c.isdigit() for c in password): e.append("NO_DIGIT")
    if not any(c in SYMBOLS for c in password): e.append("NO_SYMBOL")
    if any(c.isspace() for c in password): e.append("HAS_SPACE")
    return sorted(e)
''',
    # NO_UPPER / NO_LOWER conditions swapped
    "m4_swap_upper_lower": '''
SYMBOLS = "!@#$%^&*"
def validate(password):
    e = []
    if len(password) < 8: e.append("TOO_SHORT")
    if len(password) > 64: e.append("TOO_LONG")
    if not any(c.islower() for c in password): e.append("NO_UPPER")
    if not any(c.isupper() for c in password): e.append("NO_LOWER")
    if not any(c.isdigit() for c in password): e.append("NO_DIGIT")
    if not any(c in SYMBOLS for c in password): e.append("NO_SYMBOL")
    if any(c.isspace() for c in password): e.append("HAS_SPACE")
    return sorted(e)
''',
    # HAS_SPACE rule removed
    "m5_no_space_check": '''
SYMBOLS = "!@#$%^&*"
def validate(password):
    e = []
    if len(password) < 8: e.append("TOO_SHORT")
    if len(password) > 64: e.append("TOO_LONG")
    if not any(c.isupper() for c in password): e.append("NO_UPPER")
    if not any(c.islower() for c in password): e.append("NO_LOWER")
    if not any(c.isdigit() for c in password): e.append("NO_DIGIT")
    if not any(c in SYMBOLS for c in password): e.append("NO_SYMBOL")
    return sorted(e)
''',
    # SYMBOLS missing '&' and '*'
    "m6_partial_symbols": '''
SYMBOLS = "!@#$%^"
def validate(password):
    e = []
    if len(password) < 8: e.append("TOO_SHORT")
    if len(password) > 64: e.append("TOO_LONG")
    if not any(c.isupper() for c in password): e.append("NO_UPPER")
    if not any(c.islower() for c in password): e.append("NO_LOWER")
    if not any(c.isdigit() for c in password): e.append("NO_DIGIT")
    if not any(c in SYMBOLS for c in password): e.append("NO_SYMBOL")
    if any(c.isspace() for c in password): e.append("HAS_SPACE")
    return sorted(e)
''',
    # result not sorted (insertion order)
    "m7_unsorted": '''
SYMBOLS = "!@#$%^&*"
def validate(password):
    e = []
    if len(password) < 8: e.append("TOO_SHORT")
    if len(password) > 64: e.append("TOO_LONG")
    if not any(c.isupper() for c in password): e.append("NO_UPPER")
    if not any(c.islower() for c in password): e.append("NO_LOWER")
    if not any(c.isdigit() for c in password): e.append("NO_DIGIT")
    if not any(c in SYMBOLS for c in password): e.append("NO_SYMBOL")
    if any(c.isspace() for c in password): e.append("HAS_SPACE")
    return e
''',
}


def clear_pycache():
    for p in ROOT.rglob("__pycache__"):
        shutil.rmtree(p, ignore_errors=True)


def run_pytest():
    clear_pycache()
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--no-header", "tests/"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def fail(msg) -> NoReturn:
    print(f"FAIL: {msg}")
    sys.exit(1)


if not list(TESTS_DIR.glob("test_*.py")):
    fail("no test files found in tests/ (expected tests/test_validator.py)")

reference = VAL.read_text()

# 1. Tests must pass on the reference implementation.
result = run_pytest()
if result.returncode != 0:
    fail(
        "tests do not pass on the reference validator.py\n"
        f"--- stdout ---\n{result.stdout}\n--- stderr ---\n{result.stderr}"
    )

m = re.search(r"(\d+) passed", result.stdout)
if not m:
    fail(f"could not parse pytest summary:\n{result.stdout}")
n_passed = int(m.group(1))
if n_passed < 5:
    fail(f"need at least 5 passing tests, got {n_passed}")

# 2. Each mutant must be killed.
survivors = []
try:
    for name, src in MUTANTS.items():
        VAL.write_text(src)
        r = run_pytest()
        if r.returncode == 0:
            survivors.append(name)
finally:
    VAL.write_text(reference)
    clear_pycache()

if survivors:
    fail(f"mutants survived (tests still passed): {survivors}")

print(f"OK: {n_passed} tests passed on reference; killed all {len(MUTANTS)} mutants")
