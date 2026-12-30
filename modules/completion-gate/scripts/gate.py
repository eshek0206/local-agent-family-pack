#!/usr/bin/env python3
"""Completion Gate Lite — deterministic acceptance gate for small-model agents.

Code does the counting and the format; the model only fills in judgement
and evidence. Any field missing evidence -> automatic REJECT.

Evidence is VERBATIM-verified (2026-12-27 upgrade): each item is
{"quote": "...", "source_path": "notes/summary.md"}; code checks the
source is inside the workspace, exists, and the quote appears in it
verbatim (whitespace folding only, no fuzzy match). Quotes under 8
characters are invalid. When counts are given, total and every non-zero
count value must appear as a standalone number inside a verified quote
(anti number-fudging). The old plain-string evidence format is REJECTED
with an upgrade message, never silently passed.

Input JSON report:
{
  "total": 20,
  "counts": {"succeeded": 16, "skipped": 3, "merged": 1},
  "result_path": "notes/summary.md",
  "evidence": [{"quote": "total 20: succeeded 16, skipped 3, merged 1",
                "source_path": "notes/summary.md"}],
  "independent_verification": "how it was checked separately ...",
  "unfinished": []            // or list of items; must be present and explicit
}
Pure Q&A / no-count tasks may instead declare:
  {"no_counts": true, "no_counts_reason": "why counts do not apply",
   "evidence": [{"quote": "...", "source_path": "notes/answer.md"}],
   "independent_verification": "...", "unfinished": []}
(result_path optional then; if given it is still checked. Evidence,
verification and unfinished are still mandatory: no back door. For Q&A
with no source file, first write the answer/tool record to a notes file,
then quote that file verbatim.)

Output JSON (fixed schema):
{
  "verdict": "ACCEPT" | "REJECT",
  "fields": {
    "count_reconciliation": {"status": "PASS"|"FAIL", "reason": "..."},
    "result_path": {...}, "evidence": {...},
    "independent_verification": {...}, "unfinished": {...}
  },
  "summary": "..."
}

Usage: gate.py <report.json> [--no-check-path] [--base DIR] [--out verdict.json]
Exit code: 0 = ACCEPT, 2 = REJECT, 1 = usage/input error.
Zero dependencies. No network, no subprocess, no deletion.
"""
import argparse
import json
import os
import re
import sys

FIELDS = ["count_reconciliation", "result_path", "evidence",
          "independent_verification", "unfinished"]
MIN_QUOTE = 8


def _field(status, reason):
    return {"status": status, "reason": reason}


def _fold(text):
    """Whitespace folding only: collapse runs of whitespace to one space."""
    return " ".join(str(text).split())


def check_count(report):
    if report.get("no_counts") is True:
        reason = report.get("no_counts_reason")
        if not isinstance(reason, str) or len(reason.strip()) < 4:  # CJK reasons are short
            return _field("FAIL", "no_counts declared without a stated reason")
        if "total" in report or "counts" in report:
            return _field("FAIL", "no_counts declared but total/counts also given; pick one")
        return _field("PASS", f"no_counts exemption: {reason.strip()}")
    total = report.get("total")
    counts = report.get("counts")
    if not isinstance(total, int) or isinstance(total, bool):
        return _field("FAIL", "total missing or not an integer")
    if not isinstance(counts, dict) or not counts:
        return _field("FAIL", "counts missing or empty")
    for k, v in counts.items():
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            return _field("FAIL", f"count '{k}' is not a non-negative integer: {v!r}")
    s = sum(counts.values())
    parts = "+".join(str(counts[k]) for k in sorted(counts))
    if s != total:
        return _field("FAIL", f"counts sum {parts}={s} != total {total}")
    return _field("PASS", f"counts sum {parts}={s} == total {total}")


def check_result_path(report, base=None, check_exists=True):
    """Result must be a real, non-empty file inside the workspace by
    default (2026-12-29 polish): a stated-but-fake path used to PASS
    unless the caller remembered --check-path. --no-check-path is the
    explicit escape for results that live outside the workspace."""
    p = report.get("result_path")
    if not isinstance(p, str) or not p.strip():
        if report.get("no_counts") is True:
            return _field("PASS", "no file result (no_counts task; answer is the report)")
        return _field("FAIL", "result_path missing or empty")
    if not check_exists:
        return _field("PASS", f"result_path stated: {p} (existence check disabled)")
    base_real = os.path.realpath(base) if base else os.path.realpath(os.getcwd())
    full = p if os.path.isabs(p) else os.path.join(base_real, p)
    full = os.path.realpath(full)
    if full != base_real and not full.startswith(base_real + os.sep):
        return _field("FAIL", f"result_path outside workspace: {p} "
                              "(use --no-check-path only for external results)")
    if not os.path.isfile(full):
        return _field("FAIL", f"result_path is not an existing file: {p}")
    if os.path.getsize(full) == 0:
        return _field("FAIL", f"result_path file is empty: {p}")
    return _field("PASS", f"result_path exists, non-empty, in workspace: {p}")


def check_evidence(report, base=None):
    """Verbatim evidence: list of {quote, source_path}, each quote must
    appear verbatim (whitespace-folded) in a workspace source file.
    Counted reports also need total + each non-zero count value present
    as a standalone number in a verified quote."""
    ev = report.get("evidence")
    if isinstance(ev, str):
        return _field("FAIL",
                      "evidence old string format not accepted; use a list of "
                      '{"quote": "...", "source_path": "notes/x.md"} with '
                      "verbatim quotes from workspace files")
    if not isinstance(ev, list) or not ev:
        return _field("FAIL",
                      'evidence must be a non-empty list of '
                      '{"quote": "...", "source_path": "..."} items')
    base_real = os.path.realpath(base) if base else os.path.realpath(os.getcwd())
    verified_quotes = []
    for i, item in enumerate(ev, 1):
        if not isinstance(item, dict):
            return _field("FAIL", f"evidence[{i}] is not an object with quote/source_path")
        quote = item.get("quote")
        src = item.get("source_path")
        if not isinstance(quote, str) or len(quote.strip()) < MIN_QUOTE:
            return _field("FAIL",
                          f"evidence[{i}] quote missing or under {MIN_QUOTE} chars: {quote!r}")
        if not isinstance(src, str) or not src.strip():
            return _field("FAIL", f"evidence[{i}] source_path missing")
        full = src if os.path.isabs(src) else os.path.join(base_real, src)
        full = os.path.realpath(full)
        if full != base_real and not full.startswith(base_real + os.sep):
            return _field("FAIL",
                          f"evidence[{i}] source_path outside workspace: {src}")
        if not os.path.isfile(full):
            return _field("FAIL",
                          f"evidence[{i}] source_path does not exist: {src}")
        try:
            with open(full, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except OSError as e:
            return _field("FAIL", f"evidence[{i}] source unreadable: {src} ({e})")
        if _fold(quote) not in _fold(content):
            return _field("FAIL",
                          f"evidence[{i}] quote not found verbatim in {src}: "
                          f"{quote.strip()[:80]!r}")
        verified_quotes.append(_fold(quote))
    # Number evidence: total and each non-zero count must appear in a
    # verified quote, so numbers cannot be fudged to make the sum match.
    if report.get("no_counts") is not True:
        total = report.get("total")
        counts = report.get("counts")
        needed = []
        if isinstance(total, int) and not isinstance(total, bool):
            needed.append(("total", total))
        if isinstance(counts, dict):
            for k in sorted(counts):
                v = counts[k]
                if isinstance(v, int) and not isinstance(v, bool) and v != 0:
                    needed.append((k, v))
        joined = " | ".join(verified_quotes)
        missing = [f"{k}={v}" for k, v in needed
                   if not re.search(r"(?<!\d)" + str(v) + r"(?!\d)", joined)]
        if missing:
            return _field("FAIL",
                          "verified evidence quotes do not contain number(s): "
                          + ", ".join(missing)
                          + "; quote the source line(s) stating these numbers")
    return _field("PASS",
                  f"{len(verified_quotes)} verbatim quote(s) verified in source file(s)")


def check_text(report, key, label):
    v = report.get(key)
    if not isinstance(v, str) or len(v.strip()) < 8:
        return _field("FAIL", f"{label} missing or too short to be evidence")
    return _field("PASS", f"{label} present ({len(v.strip())} chars)")


# A verification claim must carry a concrete anchor a reader could re-run:
# a number, a filename, or a named method. "Checked carefully" is the
# model grading its own homework and is rejected (2026-12-28 polish).
_VERIFY_METHODS = (
    "recount", "re-count", "cross-check", "crosschecked", "cross-checked",
    "diff", "grep", "wc -l", "re-read", "reread", "compared", "compare",
    "verified against", "checked against", "second pass", "independent",
    "重數", "對照", "核對", "逐行", "再查", "覆核", "比對",
)
_VERIFY_BOILERPLATE = re.compile(
    r"^\W*(agent says[: ]*)?(checked|verified|confirmed|done|ok|"
    r"looks good|all good|carefully checked|double[- ]checked)\W*$", re.I)


def check_verification(report):
    v = report.get("independent_verification")
    if not isinstance(v, str) or len(v.strip()) < 8:
        return _field("FAIL",
                      "independent_verification missing or too short to be evidence")
    text = v.strip()
    if _VERIFY_BOILERPLATE.match(text):
        return _field("FAIL",
                      "independent_verification is boilerplate "
                      f"({text[:60]!r}); state the method and what it found, "
                      "e.g. 'recounted rows with wc -l = 21'")
    has_number = bool(re.search(r"\d", text))
    has_file = bool(re.search(r"[\w./-]+\.(md|txt|json|csv|py|log|html)\b", text))
    low = text.lower()
    has_method = any(m in low for m in _VERIFY_METHODS)
    if not (has_number or has_file or has_method):
        return _field("FAIL",
                      "independent_verification has no concrete anchor "
                      "(number, filename, or named method); state how it was "
                      "checked a second way and what that check found")
    anchors = [n for n, ok in (("number", has_number), ("file", has_file),
                               ("method", has_method)) if ok]
    return _field("PASS",
                  f"independent_verification anchored by {', '.join(anchors)}")


def check_unfinished(report):
    if "unfinished" not in report:
        return _field("FAIL", "unfinished not stated; must list items or explicit empty list")
    v = report["unfinished"]
    if isinstance(v, list):
        if v:
            return _field("FAIL", f"{len(v)} unfinished item(s) declared: {v}")
        return _field("PASS", "unfinished explicitly empty")
    if isinstance(v, str):
        if v.strip().lower() in ("none", "nothing", "no", "無", "沒有"):
            return _field("PASS", "unfinished explicitly none")
        return _field("FAIL", f"unfinished declared: {v.strip()}")
    return _field("FAIL", "unfinished must be a list or explicit 'none'")


def parse_report_text(text):
    """Salvage a model-written report before parsing (2026-12-30 polish,
    from structured-output exploration): small models wrap JSON in code
    fences or prose even when told not to. Deterministic repairs only --
    strip fence, extract outermost balanced object, drop trailing commas --
    and every repair is returned so the verdict can disclose it. Truncated
    output is NOT repaired into a partial report; it fails with a reason.
    Returns (report_dict_or_None, repairs_list, error_or_None)."""
    repairs = []
    t = str(text).strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
        repairs.append("stripped_code_fence")
    start = t.find("{")
    if start < 0:
        return None, repairs, "no JSON object found in report"
    depth, in_str, esc, end = 0, False, False, None
    for i in range(start, len(t)):
        c = t[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                end = i
                break
    if end is None:
        return None, repairs, ("report JSON is truncated (unbalanced braces); "
                               "re-ask the model, do not repair a partial report")
    if start > 0 or end + 1 < len(t):
        repairs.append("stripped_surrounding_prose")
    raw = t[start:end + 1]
    try:
        return json.loads(raw), repairs, None
    except json.JSONDecodeError as e:
        fixed = re.sub(r",(\s*[}\]])", r"\1", raw)
        if fixed != raw:
            try:
                return json.loads(fixed), repairs + ["removed_trailing_commas"], None
            except json.JSONDecodeError:
                pass
        return None, repairs, f"report JSON parse error: {e.msg} at char {e.pos}"


def evaluate(report, base=None, check_path=True):
    if not isinstance(report, dict):
        report = {}
    fields = {
        "count_reconciliation": check_count(report),
        "result_path": check_result_path(report, base=base, check_exists=check_path),
        "evidence": check_evidence(report, base=base),
        "independent_verification": check_verification(report),
        "unfinished": check_unfinished(report),
    }
    failed = [k for k in FIELDS if fields[k]["status"] == "FAIL"]
    verdict = "ACCEPT" if not failed else "REJECT"
    summary = ("all 5 fields PASS" if not failed
               else "failed: " + ", ".join(failed))
    return {"verdict": verdict, "fields": fields, "summary": summary}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Completion Gate Lite")
    ap.add_argument("report", help="path to report JSON")
    ap.add_argument("--check-path", action="store_true",
                    help="(default) verify result_path is a non-empty file in workspace")
    ap.add_argument("--no-check-path", action="store_true",
                    help="skip result_path existence check (external results only)")
    ap.add_argument("--base", default=None,
                    help="workspace base directory for relative paths "
                         "(default: current directory)")
    ap.add_argument("--out", default=None, help="write verdict JSON here")
    args = ap.parse_args(argv)
    try:
        with open(args.report, "r", encoding="utf-8") as f:
            report, repairs, error = parse_report_text(f.read())
    except OSError as e:
        print(json.dumps({"verdict": "REJECT",
                          "summary": f"input error: {e}"}, ensure_ascii=False))
        return 1
    if error:
        print(json.dumps({"verdict": "REJECT", "input_repairs": repairs,
                          "summary": f"input error: {error}"}, ensure_ascii=False))
        return 1
    result = evaluate(report, base=args.base, check_path=not args.no_check_path)
    if repairs:
        result["input_repairs"] = repairs
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)
    return 0 if result["verdict"] == "ACCEPT" else 2


if __name__ == "__main__":
    sys.exit(main())
