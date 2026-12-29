#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from slop_check import check

EX = os.path.join(os.path.dirname(__file__), "..", "examples")
slop = open(os.path.join(EX, "slop.html"), encoding="utf-8").read()
clean = open(os.path.join(EX, "clean.html"), encoding="utf-8").read()

PASS = FAIL = 0


def expect(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS {name}")
    else:
        FAIL += 1
        print(f"FAIL {name}")


r = check(slop)
rules = {f["rule"] for f in r["findings"]}
expect("slop verdict REVIEW", r["verdict"] == "REVIEW")
expect("slop 12 rules hit", r["finding_count"] == 12)
for rule in ["purple-blue-gradient", "gradient-text", "emoji-icon",
             "lorem-placeholder", "generic-cta", "img-no-alt", "no-lang",
             "no-viewport", "tiny-touch-target", "all-rounded-cards",
             "low-contrast-grey", "three-col-feature-grid"]:
    expect(f"slop catches {rule}", rule in rules)
expect("clean PASS", check(clean)["verdict"] == "PASS")
expect("single rounded card not flagged",
       "all-rounded-cards" not in
       {f["rule"] for f in check('<html lang="en"><head><meta name="viewport" content="x"></head>'
                                 '<style>.a{border-radius:20px}</style></html>')["findings"]})

expect("unified flags schema", r["flag_count"] == 12 and all(
    set(f) >= {"kind", "detail", "ask"} for f in r["flags"]))
expect("cap fields present", r["flags_truncated"] is False and r["flags_omitted"] == 0)
print(f"\n{PASS}/{PASS + FAIL} tests passed")
sys.exit(1 if FAIL else 0)
