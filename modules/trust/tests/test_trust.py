#!/usr/bin/env python3
"""Trust checker tests: revoke > allowlist, unknown deny, hash deny."""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PASS = FAIL = 0
def expect(name, cond):
    global PASS, FAIL
    if cond: PASS += 1; print(f"ok {name}")
    else: FAIL += 1; print(f"FAIL {name}")
def run(skill_dir, policy):
    r = subprocess.run([sys.executable, str(ROOT/"check_skill.py"),
                        str(skill_dir), str(policy)],
                       capture_output=True, text=True)
    return r.returncode, r.stdout.strip()
with tempfile.TemporaryDirectory() as td:
    td = Path(td); skill = td/"skill"; skill.mkdir()
    (skill/"SKILL.md").write_text("# demo skill\n")
    digest = hashlib.sha256((skill/"SKILL.md").read_bytes()).hexdigest()
    def policy(obj):
        p = td/"policy.json"; p.write_text(json.dumps(obj)); return p
    (skill/"skill.json").write_text(json.dumps({"source": "owner/demo"}))
    code, out = run(skill, policy({"allow": {"owner/demo": digest}, "revoke": []}))
    expect("allowlisted + hash ok = ALLOW", code == 0 and out.startswith("ALLOW"))
    code, out = run(skill, policy({"allow": {"owner/demo": digest},
                                   "revoke": ["owner/demo"]}))
    expect("revoke beats allowlist", code == 2 and "revoke" in out)
    code, out = run(skill, policy({"allow": {}, "revoke": []}))
    expect("unknown skill denied", code == 2 and "not allowlisted" in out)
    code, out = run(skill, policy({"allow": {"owner/demo": "0"*64}, "revoke": []}))
    expect("hash mismatch denied", code == 2 and "hash mismatch" in out)
    (skill/"skill.json").write_text(json.dumps({}))
    code, out = run(skill, policy({"allow": {"owner/demo": digest}, "revoke": []}))
    expect("missing source denied", code == 2)
print(f"\n{PASS}/{PASS+FAIL} tests passed")
sys.exit(1 if FAIL else 0)
