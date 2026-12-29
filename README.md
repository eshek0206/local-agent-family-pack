# Local Agent Family Pack（本地 Agent 技能家族包）

One package that makes a small local model trustworthy.
**Code does correctness, the model does judgement, the human decides.**
Verified on Mac mini-class hardware with qwen3:8b (8B). Zero
dependencies, no network in the checkers, documents stay on your machine.

Version 0.3.2. Tests: 147 across 8 suites (`python3 tests/run_all.py`).
Checker output is capped at 6000 chars with explicit `flags_truncated`
/ `flags_omitted` (`flag_count` stays the true total). Completion gate
includes `attempts.py`: 3 consecutive REJECTs archive as failed with an
audit log, never false-accept.

## The flow

1. **Context Firewall** (`modules/context-firewall`) — index a folder,
   retrieve only the relevant windows, answer with verbatim evidence
   verified by code. ~90% less data sent to the model.
2. **Doc Butler** (`modules/doc-butler`) — document Q&A, field
   extraction and classification (txt/md/csv/json/pdf/docx), verbatim
   evidence, `needs_review` instead of guessing.
3. **Checkers** (deterministic, JSON out; model only ranks/explains):
   - `modules/claim-checker` — deconstruct sales pitches: unsupported
     claims, missing denominators, commission share of price, pressure
     tactics, questions to ask, walk-away conditions.
   - `modules/doc-checker` — delivery check: placeholders, gaps,
     markdown residue, missing lang/title/alt, source numbers missing
     from the output.
   - `modules/slop-checker` — 12 AI-template-look rules for HTML.
4. **Completion Gate** (`modules/completion-gate`) — before any task
   is reported done: counts reconciled by code, result file must
   exist non-empty in workspace, evidence quotes verified verbatim,
   verification claim must carry a concrete anchor, unfinished items
   stated. REJECT gives per-field reasons; max 3 corrections, then
   the task fails instead of claiming success. Format repair layer
   fixes mechanical JSON slips only — numbers and quotes never change.
5. **Trust** (`modules/trust`) — deterministic skill revoke-list
   checker: revoked beats allowlist, unknown denied, hash mismatch
   denied.

## Design rules (why it works on 8B)

- Core skills ≤ 5, each SKILL.md ≈ 300 tokens or less. Checking logic
  lives in code, never in the prompt.
- Every checker: text/file in, JSON flags out (kind/detail/ask).
  The model must not invent or drop a flag.
- Tool-result budgets must fit checker JSON (≥ 6000 chars) or flags
  get truncated and silently dropped — verified the hard way
  2026-12-29; see `integration/README.md`.
- Money, health and contract decisions always stay with the human.

## Verified numbers (simulated trap sets, known failure modes)

- Doc Butler: 20 trap documents, 77/77 fields, 0 unmarked fabrications.
- Completion Gate: 20-case trap set 20/20 verdicts, 0 false ACCEPTs;
  gate tests 38/38, repair tests 23/23.
- Claim Checker 15/15, Doc Checker 14/14, Slop Checker 16/16;
  clean samples produce 0 false flags.
- Context Firewall: 7/7 answers, verbatim evidence 6/7, ~1/10 the data.
- On-device (Jarvis, qwen3:8b): every module live-tested end-to-end
  through the completion gate, 2026-12-27 to 2026-12-29.

## Run all tests

`python3 tests/run_all.py`

## Limits

Checkers read structure, not truth: a clean result is not proof of
honesty or quality. Keyword/pattern based (EN + 繁中）; paraphrases
can slip through. Scanned PDFs have no OCR. The gate cannot judge
whether a source file itself is truthful. Simulated trap sets cover
known failure modes, not a real-world guarantee.

## 繁體中文簡介

俾小裝置小模型用戶嘅信任家族包：Firewall 揀料、文件管家做嘢、
三個檢查器查漏、完成閘門驗收、信任檢查守門。程式做正確、
模型做判斷、人做最後決定。全部本地行、零依賴、文件唔出機。
