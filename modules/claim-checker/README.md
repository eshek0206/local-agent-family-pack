# Claim Checker（宣傳講法拆解器）

Deterministic deconstruction of sales/marketing pitches for small
local models. Code extracts numbers and flags unsupported claims;
the model only ranks and explains. Extracted from critical-thinking
(Johna2an, MIT) Phase 1–2 method plus blindspot-check walk-away
conditions, rewritten as zero-dependency Python. No original code used.

## Run
`python3 scripts/claim_check.py examples/pitch-trap.txt`

## Checks
Absolute/guarantee wording, health claims without study citation,
percentages without denominator, income without cost/risk/timeframe,
referral/commission economics (computes commission share of price),
pressure tactics, testimonial-only evidence, comparison without
comparator. Each flag carries the exact question to ask; walk-away
conditions are generated from the flags. Negated absolutes
（唔保證 / not guaranteed) are treated as honesty, not claims.

## Limits
Reads structure, not truth. Keyword-based (EN + 繁中）; paraphrased
claims can slip through, and a clean result is not proof of honesty.
Verify facts and read the actual study/contract before deciding.

## Tests
`python3 tests/test_claim_check.py` — 15/15 (2026-12-29).
Jarvis qwen3:8b A/B in ab-result.json: bare model analysis was
reasonable but invented legal conclusions and gave no ask-list;
with checker JSON it covered every flag with questions and
walk-away conditions, no invented flags.
