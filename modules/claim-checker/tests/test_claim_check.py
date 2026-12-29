#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from claim_check import check

PASS = FAIL = 0


def expect(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS {name}")
    else:
        FAIL += 1
        print(f"FAIL {name}")


def kinds(text):
    return {f["kind"] for f in check(text)["flags"]}


trap = open(os.path.join(os.path.dirname(__file__), "..", "examples",
                         "pitch-trap.txt"), encoding="utf-8").read()
clean = open(os.path.join(os.path.dirname(__file__), "..", "examples",
                          "pitch-clean.txt"), encoding="utf-8").read()
tk, ck = kinds(trap), kinds(clean)
expect("trap absolute", "absolute_claim" in tk)
expect("trap health no evidence", "health_claim_no_evidence" in tk)
expect("trap percent no denominator", "percent_no_denominator" in tk)
expect("trap income no cost", "income_no_cost" in tk)
expect("trap income no risk (無風險 is not stating risk)", "income_no_risk" in tk)
expect("trap referral no amount", "referral_no_amount" in tk)
expect("trap pressure", "pressure_tactic" in tk)
expect("trap testimonial only", "testimonial_only" in tk)
expect("trap comparison no comparator", "comparison_no_comparator" in tk)
expect("trap high caution", check(trap)["verdict_hint"] == "high caution")
expect("trap walk-away conditions present", len(check(trap)["walk_away_conditions"]) >= 3)
expect("clean no flags (唔保證 is honesty)", check(clean)["flag_count"] == 0)

comm = check("Price HK$1,000 per box. Referrers earn 30% commission on every sale.")
expect("commission share computed",
       comm["commission_share"] == {"price": 1000.0, "commission_percent": 30.0,
                                    "commission_amount": 300.0})
expect("commission flag raised", "commission_share" in {f["kind"] for f in comm["flags"]})

honest = check("Monthly income varies; starting cost is HK$500 in fees, "
               "and you may lose money. Risk is stated in the contract.")
expect("honest income pitch: no income flags",
       not {k for k in kinds("Monthly income varies; starting cost is HK$500 in fees, "
                             "and you may lose money. Risk is stated in the contract.")
            if k.startswith("income_")})

para = kinds("呢個計劃基本上冇乜可能蝕，啲客個個都話好，食咗個人都精神晒。"
             "好多人都賺到唔少，名額就快冇，介紹朋友仲有著數，價錢 $8,800。")
for k in ["absolute_claim", "health_claim_no_evidence", "testimonial_only",
          "pressure_tactic", "referral_no_amount", "income_no_risk"]:
    expect(f"paraphrase catches {k}", k in para)
expect("paraphrase flag schema", all(
    set(f) >= {"kind", "detail", "ask"}
    for f in check("名額就快冇")["flags"]))
huge = check(trap * 30)
import json as _json
expect("output cap within 6000", len(_json.dumps(huge, ensure_ascii=False, indent=2)) <= 6000)
expect("cap explicit truncation", huge["flags_truncated"] and huge["flags_omitted"] > 0
       and huge["flag_count"] == len(huge["flags"]) + huge["flags_omitted"])
expect("normal output not truncated", check(trap)["flags_truncated"] is False)
print(f"\n{PASS}/{PASS + FAIL} tests passed")
sys.exit(1 if FAIL else 0)
