# Changelog

## Gatekeeper Kit 0.3.3 — 2026-12-30
- Product renamed Local Agent Family Pack -> Gatekeeper Kit.
- New module json-contract-checker: salvage -> parse -> schema validate
  for small-model JSON output; never invents values, truncated FAILs.
  Live A/B (qwen3:8b): schema constraint keeps shape but silently fills
  wrong values; validator flags them. Leave null/OTHER escape values.
- Completion gate salvage: parse_report_text() strips code fence/prose,
  repairs disclosed in verdict, truncated still REJECTs.
- Tests 147 -> 167, 9 suites.

## 0.3.2 — 2026-12-29 (checklist gaps closed)
- Trust checker and needs_review now have dedicated tests.
- Checker output capped at 6000 chars with explicit flags_truncated /
  flags_omitted (flag_count stays the true total; never silent loss).
- Completion gate gains attempts.py: 3 consecutive REJECTs archive as
  failed with audit log, never false-accept.
- Tests 127 -> 147, 8 suites.

## 0.3.1 — 2026-12-29 (checklist-verified fixes)
- Unified checker output schema: claim/doc/slop checkers all emit
  flags[{kind, detail, ask, evidence, line}] + flag_count (legacy
  issues/findings keys kept for compatibility).
- Claim checker catches colloquial paraphrase tactics (Cantonese
  口語: 冇乜可能蝕 / 精神晒 / 名額就快冇 / 個個都話 / 介紹朋友有著數,
  plus English equivalents); paraphrase trap sample 2/9 -> 8/9 kinds.
- Tests 118 -> 127.

## 0.3.0 — 2026-12-29 (Family Pack: all skills deconstructed, one package)
- Doc Butler + Context Firewall + Completion Gate (anchor + result-path
  verification) + Claim Checker + Doc Checker + Slop Checker + Trust
  revoke-list checker, one package, one flow, one test command.
- Every module live-tested on Jarvis (qwen3:8b) through the gate.
- Integration reference includes the tool-result budget lesson.
