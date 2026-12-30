# JSON Contract Checker

Validate small-model JSON output against a schema before code consumes it.
Salvage (strip fence/prose, disclosed) -> parse -> per-field validate ->
PASS / REVIEW / FAIL. Never invent values; semantic violations are
reported for a bounded re-prompt, not auto-fixed. Truncated JSON FAILs.
Schema design rule: always leave null / OTHER escape values, or the
model will silently fill wrong values to satisfy the shape.
