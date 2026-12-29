#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from doc_check import check

EX = os.path.join(os.path.dirname(__file__), "..", "examples")
bad = open(os.path.join(EX, "bad.html"), encoding="utf-8").read()
clean = open(os.path.join(EX, "clean.html"), encoding="utf-8").read()
comma = open(os.path.join(EX, "clean-comma.html"), encoding="utf-8").read()
source = open(os.path.join(EX, "source.txt"), encoding="utf-8").read()

PASS = FAIL = 0


def expect(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS {name}")
    else:
        FAIL += 1
        print(f"FAIL {name}")


r = check(bad, True, source)
rules = {i["rule"] for i in r["issues"]}
expect("bad verdict REVIEW", r["verdict"] == "REVIEW")
expect("bad 11 issues", r["count"] == 11)
for rule in ["placeholder", "gap_marker", "md_bold_residue", "md_code_residue",
             "missing_lang", "missing_title", "img_no_alt",
             "source_number_missing"]:
    expect(f"bad catches {rule}", rule in rules)
missing = {i["evidence"] for i in r["issues"] if i["rule"] == "source_number_missing"}
expect("missing numbers 342 and 91", missing == {"342", "91"})
expect("clean PASS", check(clean, True, source)["verdict"] == "PASS")
expect("thousands comma not false missing",
       check(comma, True, source)["verdict"] == "PASS")
expect("md residue ignored in plain text",
       check("**bold** is fine here", False)["verdict"] == "PASS")

expect("unified flags schema", r["flag_count"] == 11 and all(
    set(f) >= {"kind", "detail", "ask"} for f in r["flags"]))
expect("cap fields present", r["flags_truncated"] is False and r["flags_omitted"] == 0)
print(f"\n{PASS}/{PASS + FAIL} tests passed")
sys.exit(1 if FAIL else 0)
