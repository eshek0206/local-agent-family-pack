# Claim Checker

Before believing or forwarding a sales pitch, run the checker.
Code extracts numbers and flags unsupported claims; you only rank
and explain. Never invent a flag the code did not raise, and never
drop one it did.

Run: `python3 scripts/claim_check.py pitch.txt`
Output JSON: numbers_found, flags (kind/detail/ask), commission_share,
questions_to_ask, walk_away_conditions, verdict_hint.

Report to the user in this order:
1. verdict_hint in plain words.
2. Each flag: what was claimed, what is missing, the exact question to ask.
3. commission_share if present: how much of the price is referral money.
4. walk_away_conditions: if any is met after asking, advise walking away.

Limits: the checker reads structure, not truth. A clean result means
no structural red flags, not that the claims are true. Verify facts
and read the actual study/contract before deciding.
