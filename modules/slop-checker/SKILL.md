# Slop Checker

Before delivering an HTML page, run the checker. Code counts; you judge.
Run: `python3 scripts/slop_check.py page.html`
JSON findings with rule, note, count and evidence lines.
finding_count counts RULES hit, not individual hits; report both
numbers separately and never mix them in one total.

12 deterministic rules for AI-template look: purple-blue gradients,
gradient text, emoji icons, lorem placeholders, generic CTAs, missing
alt/lang/viewport, tiny touch targets, all-rounded cards, low-contrast
grey text, three-column feature grids.

Rank findings by user impact, fix the real ones, and say which you
kept on purpose. Never invent a finding the code did not raise.
Limits: pattern matching only; a PASS means no known template
markers, not that the design is good.
