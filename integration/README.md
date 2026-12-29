# Integration reference (Jarvis-proven pattern)

Adapt to your framework; this is the pattern live-tested on Jarvis
(Mac mini, qwen3:8b) 2026-12-27 to 2026-12-29, not plug-and-play
for every framework.

## Narrow tools

Expose each checker as ONE fixed-script tool: workspace files only,
suffix allowlist, no arbitrary paths or commands. The model passes a
file path; code runs the checker and returns parsed JSON.

## Tool-result budget (hard lesson, 2026-12-29)

Checker JSON is ~3,000 chars. A 1,500-char tool-result limit silently
truncated it and the model reported 6 of 9 flags — while the
completion gate still ACCEPTED, because it only checks the model's
self-reported counts. Give checker tools a ≥ 6,000-char result
budget, return parsed JSON only (no duplicate raw stdout), and keep
an explicit truncation marker so a cut-off result is never mistaken
for a complete one.

## Finish gate wiring

Run the completion gate in code on every finish report before
accepting it: fail-closed (missing report or broken gate = REJECT),
per-field reasons fed back for correction, max 3 corrections, then
fail the task. Append every verdict (attempts included) to an audit
log (JSON Lines). Run the repair layer on the finish JSON before
parsing; log repairs in the verdict.

## Prompt budget

One line per tool in the system prompt, anchored examples only
(e.g. verification: "recounted rows in notes/summary.md with
wc -l = 21" — boilerplate examples teach boilerplate).
