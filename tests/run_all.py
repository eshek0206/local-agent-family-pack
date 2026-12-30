#!/usr/bin/env python3
"""Run every module test suite; exit non-zero if any suite fails."""
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
SUITES = [
    "modules/doc-butler/tests/test_pipeline.py",
    "modules/completion-gate/tests/test_gate.py",
    "modules/completion-gate/tests/test_repair.py",
    "modules/claim-checker/tests/test_claim_check.py",
    "modules/doc-checker/tests/test_doc_check.py",
    "modules/slop-checker/tests/test_slop_check.py",
    "modules/completion-gate/tests/test_attempts.py",
    "modules/trust/tests/test_trust.py",
    "modules/json-contract-checker/tests/test_json_contract.py",
]

failed = []
for suite in SUITES:
    print(f"\n=== {suite} ===")
    proc = subprocess.run([sys.executable, os.path.join(ROOT, suite)],
                          capture_output=True, text=True)
    print(proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else proc.stderr[-500:])
    if proc.returncode != 0:
        failed.append(suite)
        print(proc.stdout[-2000:], proc.stderr[-1000:])

print(f"\n{len(SUITES) - len(failed)}/{len(SUITES)} suites passed")
sys.exit(1 if failed else 0)
