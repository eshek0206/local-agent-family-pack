#!/usr/bin/env python3
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
from attempts import record_attempt
PASS = FAIL = 0
def expect(name, cond):
    global PASS, FAIL
    if cond: PASS += 1; print(f"ok {name}")
    else: FAIL += 1; print(f"FAIL {name}")
with tempfile.TemporaryDirectory() as td:
    state = Path(td) / "attempts.json"
    r1 = record_attempt(state, {"verdict": "REJECT", "summary": "counts"}, "t1")
    expect("1st REJECT retries", r1 == {"action": "retry", "rejects": 1, "max_rejects": 3})
    r2 = record_attempt(state, {"verdict": "REJECT"}, "t1")
    expect("2nd REJECT retries", r2["action"] == "retry" and r2["rejects"] == 2)
    r3 = record_attempt(state, {"verdict": "REJECT"}, "t1")
    expect("3rd REJECT archives failed, never accepts",
           r3["action"] == "archive_failed" and r3["rejects"] == 3)
    audit = Path(str(state) + ".audit.jsonl").read_text().strip().splitlines()
    expect("audit log 3 lines", len(audit) == 3
           and json.loads(audit[-1])["action"] == "archive_failed")
    ra = record_attempt(state, {"verdict": "ACCEPT"}, "t2")
    expect("ACCEPT resets", ra["action"] == "accept" and ra["rejects"] == 0)
    record_attempt(state, {"verdict": "REJECT"}, "t2")
    ra2 = record_attempt(state, {"verdict": "ACCEPT"}, "t2")
    expect("ACCEPT after REJECT resets count", ra2["rejects"] == 0)
print(f"\n{PASS}/{PASS+FAIL} tests passed")
sys.exit(1 if FAIL else 0)
