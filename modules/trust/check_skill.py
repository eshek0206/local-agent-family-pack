#!/usr/bin/env python3
"""Deterministic skill install gate: allowlist + revoke list + hash.
No network, no model. Revoke always wins; there is no override flag.
Usage: check_skill.py <skill_dir> <policy.json>
Policy: {"allow": {"owner/repo": "sha256-of-SKILL.md"}, "revoke": ["owner/repo"]}
Exit 0 = allow, 2 = deny.
"""
import hashlib, json, sys
from pathlib import Path

def main() -> int:
    skill_dir, policy_path = Path(sys.argv[1]), Path(sys.argv[2])
    meta = json.loads((skill_dir / "skill.json").read_text())
    policy = json.loads(policy_path.read_text())
    source = meta.get("source", "")
    if source in policy.get("revoke", []):
        print(f"DENY revoke-listed: {source}"); return 2
    expected = policy.get("allow", {}).get(source)
    if expected is None:
        print(f"DENY not allowlisted: {source or '(no source)'}"); return 2
    actual = hashlib.sha256((skill_dir / "SKILL.md").read_bytes()).hexdigest()
    if actual != expected:
        print(f"DENY hash mismatch: {source}"); return 2
    print(f"ALLOW {source} hash ok"); return 0

if __name__ == "__main__":
    raise SystemExit(main())
