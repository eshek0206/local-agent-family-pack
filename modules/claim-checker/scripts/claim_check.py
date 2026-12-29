#!/usr/bin/env python3
"""Claim Checker (宣傳講法拆解器) prototype.

Deterministic deconstruction of a sales/marketing pitch: code extracts
numbers and flags unsupported claims, missing denominators, hidden
commission and pressure tactics; the model only ranks and explains.
Zero dependencies, no network. Output JSON for the model / user.

Usage: claim_check.py <pitch.txt> [--out report.json]
Exit 0 always on readable input (flags are findings, not errors).
"""
import argparse
import json
import re
import sys

ABSOLUTE = ["guaranteed", "guarantee", "100% effective", "no risk", "risk-free",
            "miracle", "cure", "cures", "best in the world", "number one",
            "no.1", "保證", "無風險", "零風險", "根治", "奇蹟", "全港第一",
            "世界第一", "包賺", "穩賺", "冇乜可能蝕", "唔會蝕", "冇得輸",
            "實賺", "點都賺", "can't lose", "no way to lose",
            "practically guaranteed", "sure thing"]
HEALTH = ["improve", "boost", "detox", "anti-aging", "immune", "改善", "增強",
          "排毒", "抗衰老", "免疫", "護肝", "降血壓", "降血糖",
          "精神晒", "精神咗", "好瞓咗", "皮膚好咗", "瘦咗", "feel amazing",
          "more energy", "sleep better"]
EVIDENCE_MARKERS = ["study", "studies", "clinical", "trial", "research",
                    "journal", "研究", "臨床", "實驗", "論文", "數據顯示"]
URGENCY = ["limited time", "only today", "act now", "last chance", "spots left",
           "限時", "只限今日", "名額有限", "最後機會", "手快有手慢無",
           "名額就快冇", "就快冇位", "就快賣晒", "last spots",
           "almost gone", "selling fast", "few left"]
TESTIMONIAL = ["my friend", "customers say", "testimonial", "success story",
               "用家分享", "見證", "朋友用咗", "客人話", "個個都話", "人人都話",
               "啲客都話", "everyone says", "all our customers",
               "people are saying"]
REFERRAL = ["commission", "referral", "recruit", "downline", "upline",
            "佣金", "回饋", "推薦獎金", "拉人", "下線", "上線", "介紹費",
            "介紹朋友", "介紹人嚟", "有錢分", "refer a friend",
            "bring a friend"]
INCOME = ["earn", "income", "profit", "return", "passive income", "賺",
          "收入", "回報", "被動收入", "月入"]
COST_WORDS = ["cost", "fee", "expense", "成本", "費用", "開支", "投入"]
RISK_WORDS = ["risk", "may lose", "風險", "虧損", "蝕"]
TIME_WORDS = ["per month", "monthly", "per year", "annually", "每月", "每年",
              "月入", "年回報"]
COMPARISON = ["better than", "more effective", "cheaper than", "比其他",
              "更有效", "平過", "優勝"]

def cap_output(result, limit=6000):
    """Keep serialized JSON within host tool-result budget. Truncation is
    explicit: flag_count stays the true total, flags_omitted says how many
    flags were dropped from the list. Never silently lose flags."""
    result.setdefault("flags_truncated", False)
    result.setdefault("flags_omitted", 0)
    while len(json.dumps(result, ensure_ascii=False, indent=2)) > limit and (
            result.get("flags") or result.get("numbers_found")
            or result.get("questions_to_ask")):
        if result.get("numbers_found"):
            result["numbers_found"].pop()
            result["flags_truncated"] = True
            continue
        if result.get("questions_to_ask"):
            result["questions_to_ask"].pop()
            result["flags_truncated"] = True
            continue
        result["flags"].pop()
        for legacy in ("issues", "findings"):
            if result.get(legacy):
                result[legacy].pop()
        result["flags_truncated"] = True
        result["flags_omitted"] += 1
    return result


def sentences(text):
    parts = re.split(r"(?<=[.!?。！？\n])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def find_numbers(text):
    out = []
    for m in re.finditer(r"(HK\$|US\$|\$|¥)?\s?(\d[\d,]*\.?\d*)\s*(%|mg|g|kg|ml|粒|盒|元|蚊|倍|x)?",
                         text):
        raw = m.group(0).strip()
        if not raw or raw in (".", ","):
            continue
        try:
            value = float(m.group(2).replace(",", ""))
        except ValueError:
            continue
        out.append({"raw": raw, "value": value,
                    "currency": m.group(1), "unit": m.group(3)})
    return out


def contains(text_low, words):
    return [w for w in words if w.lower() in text_low]


def check(text):
    low = text.lower()
    # Negated absolutes ("唔保證", "not guaranteed") are honesty, not claims;
    # "無風險" must not count as stating a risk either.
    low_abs = re.sub(r"(唔|不|沒有|not\s+|no\s+)(保證|guarantee\w*)", "", low)
    low_risk = low
    for phrase in ("無風險", "零風險", "no risk", "risk-free", "冇乜可能蝕", "唔會蝕", "can't lose"):
        low_risk = low_risk.replace(phrase, "")
    flags = []

    def flag(kind, detail, question):
        flags.append({"kind": kind, "detail": detail, "ask": question})

    hits = contains(low_abs, ABSOLUTE)
    if hits:
        flag("absolute_claim", f"absolute/guarantee wording: {hits}",
             "What evidence supports an absolute claim, and what happens if it fails?")
    health = contains(low, HEALTH)
    if health and not contains(low, EVIDENCE_MARKERS):
        flag("health_claim_no_evidence",
             f"health benefit wording {health} with no study/clinical citation",
             "Which study, on how many people, measured what outcome?")
    percents = [n for n in find_numbers(text) if n["unit"] == "%"]
    for p in percents:
        ctx = low[max(0, low.find(str(int(p["value"])) if p["value"] == int(p["value"]) else str(p["value"])) - 40):]
        if any(w in ctx for w in ["success", "effective", "improve", "成功", "有效", "改善", "增長", "growth"]):
            if not re.search(r"\b(n\s*=|sample|participants|users surveyed|樣本|受訪|人參與)", low):
                flag("percent_no_denominator",
                     f"{p['raw']} claimed with no sample size / denominator",
                     f"{p['raw']} of what, out of how many, measured how?")
    income = contains(low, INCOME)
    if income:
        if not contains(low, COST_WORDS):
            flag("income_no_cost", f"income wording {income} with no cost stated",
                 "What is the total cost to start and to keep going?")
        if not contains(low_risk, RISK_WORDS):
            flag("income_no_risk", "income claimed with no risk stated",
                 "What can be lost, and how often does that happen?")
        if not contains(low, TIME_WORDS):
            flag("income_no_timeframe", "income claimed with no timeframe",
                 "Over what period, and is that typical or best case?")
    referral = contains(low, REFERRAL)
    commission_share = None
    if referral:
        price = None
        for m in re.finditer(r"(?:HK\$|US\$|\$)\s?(\d[\d,]*\.?\d*)", text):
            price = float(m.group(1).replace(",", ""))
            break
        comm_pct = None
        for p in percents:
            window = low[max(0, low.find(p["raw"].lower().replace(" ", "")) - 60):
                         low.find(p["raw"].lower().replace(" ", "")) + 60] if p["raw"].lower().replace(" ", "") in low.replace(" ", "") else ""
            if any(w in window for w in ["commission", "referral", "佣金", "回饋", "獎金"]):
                comm_pct = p["value"]
        if comm_pct is not None and price:
            commission_share = {"price": price, "commission_percent": comm_pct,
                                "commission_amount": round(price * comm_pct / 100, 2)}
            flag("commission_share",
                 f"commission is {comm_pct}% of price {price} = {commission_share['commission_amount']}",
                 "If this share goes to referrers, what is the product itself worth?")
        elif comm_pct is None:
            flag("referral_no_amount",
                 f"referral/commission wording {referral} but no amount or percent stated",
                 "Exactly how much of the price goes to the referrer/upline?")
    urgency = contains(low, URGENCY)
    if urgency:
        flag("pressure_tactic", f"urgency wording: {urgency}",
             "Why must this be decided now? What changes tomorrow?")
    testi = contains(low, TESTIMONIAL)
    if testi and not contains(low, EVIDENCE_MARKERS):
        flag("testimonial_only", f"testimonial wording {testi} used as evidence",
             "How many users saw no effect? Where is the full data?")
    comp = contains(low, COMPARISON)
    if comp and not re.search(r"(than|compared|versus|vs\.?|相比|對比)", low):
        flag("comparison_no_comparator", f"comparison wording {comp} with no named comparator",
             "Better than what, measured how?")

    walk_away = []
    kinds = {f["kind"] for f in flags}
    if "absolute_claim" in kinds:
        walk_away.append("Absolute/guarantee claim cannot be evidenced in writing.")
    if "referral_no_amount" in kinds:
        walk_away.append("Referral economics not disclosed after asking.")
    if "pressure_tactic" in kinds:
        walk_away.append("Decision forced today with no written terms to take away.")
    if "health_claim_no_evidence" in kinds:
        walk_away.append("Health benefit claimed with no study you can read.")

    return cap_output({
        "numbers_found": find_numbers(text),
        "flags": flags,
        "flag_count": len(flags),
        "commission_share": commission_share,
        "questions_to_ask": [f["ask"] for f in flags],
        "walk_away_conditions": walk_away,
        "verdict_hint": ("high caution" if len(flags) >= 4 else
                         "ask the questions first" if flags else
                         "no structural red flags found; still verify facts"),
    })


def main():
    ap = argparse.ArgumentParser(description="Claim Checker")
    ap.add_argument("pitch", help="text file containing the pitch")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    try:
        with open(args.pitch, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    result = check(text)
    out = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(out + "\n")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
