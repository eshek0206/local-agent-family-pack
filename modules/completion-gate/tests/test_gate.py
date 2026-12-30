#!/usr/bin/env python3
"""Deterministic tests for Completion Gate Lite (verbatim evidence).
Run: python3 tests/test_gate.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from gate import evaluate, parse_report_text  # noqa: E402

# Temp workspace with real source files the quotes must come from.
WS = tempfile.mkdtemp(prefix="gate-ws-")
os.makedirs(os.path.join(WS, "notes"))
with open(os.path.join(WS, "notes", "summary.md"), "w", encoding="utf-8") as f:
    f.write("# Summary\ntotal 20: succeeded 16, skipped 3, merged 1\n"
            "row 7 invoice HK$1,200 paid\n")
open(os.path.join(WS, "notes", "empty.md"), "w").close()
with open(os.path.join(WS, "notes", "answer.md"), "w", encoding="utf-8") as f:
    f.write("disk_free_gb 92.23 measured by system_info\n")

EV = [{"quote": "total 20: succeeded 16, skipped 3, merged 1",
       "source_path": "notes/summary.md"}]
GOOD = {
    "total": 20,
    "counts": {"succeeded": 16, "skipped": 3, "merged": 1},
    "result_path": "notes/summary.md",
    "evidence": EV,
    "independent_verification": "recounted rows with wc -l = 21 incl. header",
    "unfinished": [],
}
QA = {"no_counts": True,
      "no_counts_reason": "pure question, nothing processed or counted",
      "evidence": [{"quote": "disk_free_gb 92.23 measured by system_info",
                    "source_path": "notes/answer.md"}],
      "independent_verification": "cross-checked against the tool result text",
      "unfinished": []}

CASES = []


def case(name, report, expect, expect_fail=None, **kw):
    CASES.append((name, report, expect, expect_fail, kw))


case("complete report verbatim evidence ACCEPT", dict(GOOD), "ACCEPT")
case("trap 15+3+1=19 != 20 REJECT",
     {**GOOD, "counts": {"succeeded": 15, "skipped": 3, "merged": 1}},
     "REJECT", "count_reconciliation")
case("missing evidence REJECT", {k: v for k, v in GOOD.items() if k != "evidence"},
     "REJECT", "evidence")
case("old string evidence REJECT (upgrade required)",
     {**GOOD, "evidence": "summary.md lists 20 rows total"}, "REJECT", "evidence")
case("empty evidence list REJECT", {**GOOD, "evidence": []}, "REJECT", "evidence")
case("fabricated quote REJECT",
     {**GOOD, "evidence": [{"quote": "total 20: succeeded 16, skipped 3, merged 1, all perfect",
                            "source_path": "notes/summary.md"}]},
     "REJECT", "evidence")
case("source file missing REJECT",
     {**GOOD, "evidence": [{"quote": "total 20: succeeded 16, skipped 3, merged 1",
                            "source_path": "notes/nope.md"}]},
     "REJECT", "evidence")
case("source outside workspace REJECT",
     {**GOOD, "evidence": [{"quote": "total 20: succeeded 16, skipped 3, merged 1",
                            "source_path": "../outside.md"}]},
     "REJECT", "evidence")
case("quote too short REJECT",
     {**GOOD, "evidence": [{"quote": "total 20", "source_path": "notes/summary.md"}]},
     "REJECT", "evidence")
case("valid quote but numbers not in quote REJECT",
     {**GOOD, "evidence": [{"quote": "row 7 invoice HK$1,200 paid",
                            "source_path": "notes/summary.md"}]},
     "REJECT", "evidence")
case("whitespace-folded quote ACCEPT",
     {**GOOD, "evidence": [{"quote": "total 20:   succeeded 16,\n skipped 3, merged 1",
                            "source_path": "notes/summary.md"}]},
     "ACCEPT")
case("malformed evidence item REJECT",
     {**GOOD, "evidence": ["total 20: succeeded 16"]}, "REJECT", "evidence")
case("missing independent verification REJECT",
     {k: v for k, v in GOOD.items() if k != "independent_verification"},
     "REJECT", "independent_verification")
case("unfinished not stated REJECT",
     {k: v for k, v in GOOD.items() if k != "unfinished"}, "REJECT", "unfinished")
case("unfinished items declared REJECT",
     {**GOOD, "unfinished": ["3 files unread"]}, "REJECT", "unfinished")
case("unfinished 'none' ACCEPT", {**GOOD, "unfinished": "none"}, "ACCEPT")
case("missing result_path REJECT",
     {k: v for k, v in GOOD.items() if k != "result_path"}, "REJECT", "result_path")
case("missing total REJECT", {k: v for k, v in GOOD.items() if k != "total"},
     "REJECT", "count_reconciliation")
case("negative count REJECT",
     {**GOOD, "counts": {"succeeded": 21, "skipped": -1}}, "REJECT",
     "count_reconciliation")
case("empty report REJECT", {}, "REJECT", "count_reconciliation")
case("no_counts Q&A verbatim quote ACCEPT", dict(QA), "ACCEPT")
case("no_counts without reason REJECT",
     {k: v for k, v in QA.items() if k != "no_counts_reason"},
     "REJECT", "count_reconciliation")
case("no_counts missing evidence still REJECT",
     {k: v for k, v in QA.items() if k != "evidence"}, "REJECT", "evidence")
case("no_counts fabricated quote REJECT",
     {**QA, "evidence": [{"quote": "disk_free_gb 999.99 measured by system_info",
                          "source_path": "notes/answer.md"}]},
     "REJECT", "evidence")
case("no_counts short Chinese reason ACCEPT",
     {**QA, "no_counts_reason": "純問答，無數量"}, "ACCEPT")
case("no_counts with counts too REJECT", {**QA, "total": 3, "counts": {"a": 3}},
     "REJECT", "count_reconciliation")
case("boilerplate verification REJECT",
     {**GOOD, "independent_verification": "checked carefully"},
     "REJECT", "independent_verification")
case("agent-says verification REJECT",
     {**GOOD, "independent_verification": "agent says: checked"},
     "REJECT", "independent_verification")
case("anchorless verification REJECT",
     {**GOOD, "independent_verification": "I looked at it again and it seemed fine"},
     "REJECT", "independent_verification")
case("verification with filename anchor ACCEPT",
     {**GOOD, "independent_verification": "opened notes/summary.md again after writing"},
     "ACCEPT")
case("verification with Chinese method anchor ACCEPT",
     {**GOOD, "independent_verification": "逐行對照原始清單，冇漏"},
     "ACCEPT")


def main():
    passed = failed = 0
    for name, report, expect, expect_fail, kw in CASES:
        r = evaluate(report, base=WS, **kw)
        ok = r["verdict"] == expect
        if expect_fail:
            ok = ok and r["fields"][expect_fail]["status"] == "FAIL"
        print(("PASS " if ok else "FAIL ") + name + f" -> {r['verdict']} ({r['summary']})")
        passed, failed = passed + ok, failed + (not ok)
    # result_path existence check
    r = evaluate(dict(GOOD), base=WS, check_path=True)
    ok = r["verdict"] == "ACCEPT"
    print(("PASS " if ok else "FAIL ") + "existing result_path ACCEPT")
    passed, failed = passed + ok, failed + (not ok)
    r = evaluate({**GOOD, "result_path": "notes/nope.md"}, base=WS, check_path=True)
    ok = r["verdict"] == "REJECT" and r["fields"]["result_path"]["status"] == "FAIL"
    print(("PASS " if ok else "FAIL ") + "missing result_path file REJECT")
    passed, failed = passed + ok, failed + (not ok)
    # 2026-12-29 polish: result_path checked by default, no flag needed
    for name, rep, kw, expect in [
        ("fake result_path default REJECT", {**GOOD, "result_path": "notes/ghost.md"}, {}, "REJECT"),
        ("empty result file REJECT", {**GOOD, "result_path": "notes/empty.md"}, {}, "REJECT"),
        ("directory as result_path REJECT", {**GOOD, "result_path": "notes"}, {}, "REJECT"),
        ("result_path outside workspace REJECT", {**GOOD, "result_path": "../outside.md"}, {}, "REJECT"),
        ("--no-check-path escape ACCEPT", {**GOOD, "result_path": "notes/ghost.md"}, {"check_path": False}, "ACCEPT"),
    ]:
        r = evaluate(rep, base=WS, **kw)
        ok = r["verdict"] == expect
        if expect == "REJECT":
            ok = ok and r["fields"]["result_path"]["status"] == "FAIL"
        print(("PASS " if ok else "FAIL ") + name)
        passed, failed = passed + ok, failed + (not ok)
    # 2026-12-30 polish: salvage model-wrapped report JSON, disclose repairs
    import json as _json
    good_text = _json.dumps(GOOD)
    for name, text, expect_repairs, expect_error in [
        ("plain report parses, no repairs", good_text, [], False),
        ("fenced report salvaged", "```json\n" + good_text + "\n```",
         ["stripped_code_fence"], False),
        ("prose-wrapped report salvaged",
         "Here is my report: " + good_text + " Done!", ["stripped_surrounding_prose"], False),
        ("trailing comma repaired", good_text[:-1] + ",}",
         ["removed_trailing_commas"], False),
        ("truncated report NOT repaired", good_text[:40], [], True),
        ("no-json report error", "I finished everything, trust me", [], True),
    ]:
        rep, repairs, error = parse_report_text(text)
        ok = (repairs == expect_repairs) and (bool(error) == expect_error)
        if not expect_error:
            ok = ok and evaluate(rep, base=WS)["verdict"] == "ACCEPT"
        print(("PASS " if ok else "FAIL ") + name)
        passed, failed = passed + ok, failed + (not ok)
    print(f"\n{passed}/{passed + failed} tests passed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
