# Completion Gate Lite

A deterministic acceptance gate for small local-model agents.
"Done" is not what the model says — it is five fields passing a code check:
count reconciliation, result path, evidence, independent verification,
unfinished items. Any field missing evidence is an automatic REJECT.

Principle: code does the counting and the format; the model only fills in
judgement and evidence. Built for 8B-class models on small machines:
the skill checklist is ~200 tokens, the checker is zero-dependency Python.

## Usage

```bash
python3 scripts/gate.py examples/report-good.json --check-path
python3 scripts/gate.py examples/report-trap.json   # 15+3+1 != 20 -> REJECT
```

Exit code 0 = ACCEPT, 2 = REJECT, 1 = input error.
Output is fixed-schema JSON: verdict + per-field PASS/FAIL + reasons.

## Report format

```json
{
  "total": 20,
  "counts": {"succeeded": 16, "skipped": 3, "merged": 1},
  "result_path": "examples/summary.md",
  "evidence": [{"quote": "total 20: succeeded 16, skipped 3, merged 1",
                "source_path": "examples/summary.md"}],
  "independent_verification": "how it was checked a second way",
  "unfinished": []
}
```

## Tests

```bash
python3 tests/test_gate.py
```

## Safety

No network, no subprocess, no deletion. Writes only to `--out` if given.
Inspired by the completion-gate concept in muse-agent-operations-kit (MIT);
this is an independent lightweight rewrite, not the original package.

## Verbatim evidence (2026-12-27)

Evidence is a list of `{"quote", "source_path"}` items. Code verifies
each quote appears verbatim (whitespace folding only) in a workspace
source file, quotes are at least 8 characters, and total plus every
non-zero count value appears as a standalone number inside a verified
quote — so numbers cannot be fudged to make the sum match, and quotes
cannot be invented. The old plain-string evidence format is rejected.

## Limits

The gate verifies quotes exist in the named source and numbers match
the quotes; it cannot judge whether the source file itself is truthful
(quoting your own result file proves consistency, not truth — quote
input/source files where possible). `independent_verification` is
still the model's own statement, but since 2026-12-28 it must carry a
concrete anchor — a number, a filename, or a named method (recount,
diff, grep, 對照, 逐行, …). Boilerplate like "checked carefully" or
"agent says: checked" is rejected. The anchor makes the claim
re-runnable by a reader; it does not prove the check happened.

## No-count tasks

Pure Q&A may declare `{"no_counts": true, "no_counts_reason": "...", ...}`
instead of total/counts (result_path then optional). Verbatim evidence,
independent verification and unfinished stay mandatory, so the exemption
is not a back door; with no source file, write the answer/tool record to
a notes file first and quote that. In Jarvis (2026-12-27) the gate is wired into finish: code runs it
before accepting completion, REJECT returns per-field reasons, max 3
corrections, then the task fails instead of claiming success.

## Format repair layer (prototype, 2026-12-27, not yet installed in Jarvis)

`scripts/repair.py` repairs finish-JSON FORMAT only; `gate.py` verifies
CONTENT. Two layers, separate jobs. Small models waste steps on
almost-JSON (code fences, trailing commas, a missing closing brace,
single quotes, prose around the object); deterministic repair recovers
the object without another model round-trip.

Whitelisted fixes only: strip code fence, extract object from prose,
remove trailing commas, convert single-quoted strings, append missing
closers at the end. It never guesses content (unterminated strings,
mismatched closers, missing values, unquoted keys, two objects all
fail explicitly), and an invariant check refuses the result if any
number token or string content changed during repair — repair cannot
launder a trap report into a pass. Every change is listed in
`repairs` for audit.

```bash
python3 scripts/repair.py raw-finish.txt   # or stdin; exit 0 ok, 2 unrepairable
python3 tests/test_repair.py               # 23 cases
```

## Result path verification (2026-12-29 polish)

`result_path` is verified by default: it must be an existing, non-empty
file inside the workspace. A stated-but-fake path, an empty file, a
directory, or a path outside the workspace is REJECTED. Use
`--no-check-path` only when the result genuinely lives outside the
workspace. (`--check-path` remains accepted; it is now the default.)
