# Skill revoke-list checker (included with Pro)

Skill marketplaces can be poisoned overnight — in December 2026 a major
agent framework cut off its skill hubs after its index listed over a
thousand malicious skills. Installing a skill should pass a
deterministic gate, not a model's opinion of whether it "looks safe".

Rules (code decides, no model involved):
1. Source on the revoke list -> hard deny, no override (revoke beats allowlist).
2. Source not on your allowlist -> deny.
3. SKILL.md SHA-256 differs from your allowlist record -> deny (tampered).

Usage: python3 trust/check_skill.py <skill_dir> <policy.json>
skill_dir contains skill.json ({"source": "owner/repo"}) and SKILL.md.
See policy.example.json for the policy format.

Tested 2026-12-25: clean skill ALLOW; revoke-listed skill DENY;
skill with one added curl line DENY (hash mismatch).

Limits: no live revoke-list feed yet (you maintain policy.json);
only SKILL.md is hashed, not every file in the package. Both are on
the expansion roadmap.
