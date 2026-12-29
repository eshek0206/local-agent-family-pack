# Completion Gate Lite

Before reporting any task complete, fill this report and run the gate.
Code counts and verifies; you only supply judgement and evidence.
Any field failing = automatic REJECT. Never claim done without ACCEPT.

Report JSON (all 5 fields required):
1. count_reconciliation: "total" + "counts" per outcome. Counts must sum to total.
2. result_path: where the result file is (must exist, non-empty, in workspace).
3. evidence: LIST of verbatim quotes, code checks each quote really
   appears in its source file:
   "evidence": [{"quote": "total 20: succeeded 16, skipped 3, merged 1",
                 "source_path": "notes/summary.md"}]
   Quote >= 8 chars, copy exactly from the file (read it first).
   Total and every count number must appear inside a verified quote.
   Plain-string evidence is rejected.
4. independent_verification: how you checked it a second, separate way,
   with a concrete anchor (number, filename, or named method), e.g.
   "recounted rows in notes/summary.md with wc -l = 21".
   Boilerplate like "checked carefully" is rejected.
5. unfinished: list every unfinished/failed item, or [] if truly none.

Run: `python3 scripts/gate.py report.json --check-path`
Exit 0 = ACCEPT, report done. Exit 2 = REJECT: fix the failed fields
from the source file, re-run. Never adjust a number to make the sum
match, never invent a quote. Do not argue with the gate; do not edit it.

Pure Q&A (nothing counted): {"no_counts": true, "no_counts_reason": "...",
"evidence": [{"quote": "...", "source_path": "notes/answer.md"}],
"independent_verification": "...", "unfinished": []}. No source file?
Write the answer/tool record to a notes file first, then quote it.
In Jarvis, finish is gated by code with this same check.

Format note: a code repair layer (scripts/repair.py, prototype) fixes
mechanical JSON slips (fences, trailing commas, missing final brace)
before the gate checks content. It never changes numbers or quotes.
Still write clean JSON; repair is a safety net, not a licence.
