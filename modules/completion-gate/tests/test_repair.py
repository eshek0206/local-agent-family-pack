#!/usr/bin/env python3
"""Tests for scripts/repair.py — format repair must never change content."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from repair import repair  # noqa: E402
import gate  # noqa: E402

GOOD = {
    "total": 20,
    "counts": {"succeeded": 16, "skipped": 3, "merged": 1},
    "result_path": "examples/summary.md",
    "evidence": [{"quote": "total 20: succeeded 16, skipped 3, merged 1",
                  "source_path": "examples/summary.md"}],
    "independent_verification": "recounted summary rows separately: 20",
    "unfinished": [],
}
GOOD_TEXT = json.dumps(GOOD, indent=2)
BASE = os.path.join(os.path.dirname(__file__), "..")

CASES = []


def case(name):
    def deco(fn):
        CASES.append((name, fn))
        return fn
    return deco


@case("valid JSON passes untouched")
def _():
    r = repair(GOOD_TEXT)
    assert r["ok"] and r["data"] == GOOD and r["repairs"] == [], r


@case("code fence stripped")
def _():
    r = repair("```json\n" + GOOD_TEXT + "\n```")
    assert r["ok"] and r["data"] == GOOD and r["repairs"], r


@case("unclosed code fence stripped")
def _():
    r = repair("```json\n" + GOOD_TEXT)
    assert r["ok"] and r["data"] == GOOD, r


@case("trailing commas removed")
def _():
    bad = GOOD_TEXT.replace('"merged": 1', '"merged": 1,') \
                   .replace('"unfinished": []', '"unfinished": [],')
    r = repair(bad)
    assert r["ok"] and r["data"] == GOOD, r


@case("missing closing brace appended at end")
def _():
    r = repair(GOOD_TEXT[:-1])  # drop final }
    assert r["ok"] and r["data"] == GOOD, r


@case("missing bracket+brace appended at end")
def _():
    r = repair(GOOD_TEXT[:GOOD_TEXT.rindex('"unfinished"')] + '"unfinished": []')
    assert r["ok"] and r["data"] == GOOD, r


@case("single quotes converted, content preserved")
def _():
    bad = ("{'total': 20, 'counts': {'succeeded': 16, 'skipped': 3, 'merged': 1},"
           " 'result_path': 'examples/summary.md',"
           " 'evidence': [{'quote': 'total 20: succeeded 16, skipped 3, merged 1',"
           " 'source_path': 'examples/summary.md'}],"
           " 'independent_verification': 'recounted summary rows separately: 20',"
           " 'unfinished': []}")
    r = repair(bad)
    assert r["ok"] and r["data"] == GOOD, r


@case("prose before and after removed")
def _():
    r = repair("Task done! Here is my report:\n" + GOOD_TEXT + "\nHope that helps.")
    assert r["ok"] and r["data"] == GOOD, r


@case("combined: fence + trailing comma + missing brace")
def _():
    bad = "```json\n" + GOOD_TEXT.replace('"unfinished": []',
                                          '"unfinished": [],')[:-1]
    r = repair(bad)
    assert r["ok"] and r["data"] == GOOD and len(r["repairs"]) >= 3, r


@case("numbers never changed: trap stays trap")
def _():
    trap = json.loads(GOOD_TEXT)
    trap["counts"]["succeeded"] = 15
    r = repair("```json\n" + json.dumps(trap)[:-1])  # fence + missing brace
    assert r["ok"] and r["data"]["counts"] == {"succeeded": 15, "skipped": 3,
                                               "merged": 1}, r
    assert r["data"]["total"] == 20
    v = gate.evaluate(r["data"], base=BASE, check_path=True)
    assert v["verdict"] == "REJECT", v  # repair does not launder content


@case("quote content never changed")
def _():
    bad = GOOD_TEXT.replace("total 20:", "total 20 :")[:-1]
    r = repair(bad)
    assert r["ok"], r
    assert r["data"]["evidence"][0]["quote"] == \
        "total 20 : succeeded 16, skipped 3, merged 1", r


@case("apostrophe inside double-quoted string preserved")
def _():
    bad = GOOD_TEXT.replace("recounted summary rows separately: 20",
                            "don't recount: 20 rows, it's fine")
    r = repair(bad[:-1])
    assert r["ok"] and "don't" in r["data"]["independent_verification"], r


@case("braces and commas inside strings untouched")
def _():
    bad = GOOD_TEXT.replace("recounted summary rows separately: 20",
                            "checked {rows}, [all], trailing, done")
    r = repair(bad)
    assert r["ok"] and r["repairs"] == [], r


@case("repaired good report passes gate")
def _():
    r = repair("done:\n```json\n" + GOOD_TEXT[:-1] + "\n```")
    assert r["ok"], r
    v = gate.evaluate(r["data"], base=BASE, check_path=True)
    assert v["verdict"] == "ACCEPT", v


@case("simulated case B: evidence nested, missing closing braces")
def _():
    # Simulation from report description (no raw text was kept):
    # evidence list nested in gate object, model dropped closing braces.
    raw = ('{"action": "finish", "gate": {"total": 20, '
           '"counts": {"succeeded": 16, "skipped": 3, "merged": 1}, '
           '"result_path": "examples/summary.md", '
           '"evidence": [{"quote": "total 20: succeeded 16, skipped 3, merged 1", '
           '"source_path": "examples/summary.md"}], '
           '"independent_verification": "recounted summary rows separately: 20", '
           '"unfinished": []}')
    r = repair(raw)  # outer finish object missing its closing brace
    assert r["ok"] and r["data"]["gate"]["total"] == 20, r
    v = gate.evaluate(r["data"]["gate"], base=BASE, check_path=True)
    assert v["verdict"] == "ACCEPT", v


@case("empty input refused")
def _():
    assert not repair("")["ok"] and not repair("   \n")["ok"]


@case("non-JSON refused")
def _():
    assert not repair("task complete, all good!")["ok"]


@case("severely damaged refused: unterminated string")
def _():
    assert not repair('{"total": 20, "evidence": [{"quote": "total 20: succ')["ok"]


@case("severely damaged refused: mismatched closer")
def _():
    assert not repair('{"total": 20, "counts": [16, 3, 1}]')["ok"]


@case("severely damaged refused: missing value not guessed")
def _():
    assert not repair('{"total": , "counts": {"succeeded": 16}}')["ok"]


@case("unquoted keys refused, not guessed")
def _():
    assert not repair('{total: 20, counts: {succeeded: 16}}')["ok"]


@case("two objects refused, not picked")
def _():
    assert not repair(GOOD_TEXT + "\n" + GOOD_TEXT)["ok"]


@case("top-level non-object refused")
def _():
    assert not repair("[1, 2, 3]")["ok"]


def main():
    failed = 0
    for name, fn in CASES:
        try:
            fn()
            print(f"PASS {name}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {name}: {e}")
    print(f"{len(CASES) - failed}/{len(CASES)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
