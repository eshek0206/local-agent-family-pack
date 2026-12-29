#!/usr/bin/env python3
"""Deterministic AI-slop / craft checks for a single HTML file.
Program does the counting; the small model only judges fixes.
Usage: slop_check.py file.html  -> JSON findings with evidence lines."""
import json, re, sys
from pathlib import Path

RULES = [
    ("purple-blue-gradient", r"linear-gradient\([^)]*(#7c3aed|#8b5cf6|#6366f1|purple|violet|indigo)[^)]*(#3b82f6|#2563eb|blue)", "紫藍漸變係典型 AI 模板味"),
    ("gradient-text", r"background-clip\s*:\s*text|-webkit-background-clip\s*:\s*text", "漸變字標題，模板味重"),
    ("emoji-icon", r"<(h[1-6]|li|span|div)[^>]*>\s*[🚀✨🎯💡🔥⭐🎨📊🔒⚡]", "用 emoji 當圖示"),
    ("lorem-placeholder", r"lorem ipsum|placeholder text|your (text|content) here", "佔位文字未換"),
    ("generic-cta", r">\s*(Get Started|Learn More|Click Here|Submit)\s*<", "通用 CTA，無講明下一步"),
    ("img-no-alt", r"<img(?![^>]*\balt=)[^>]*>", "圖片冇 alt"),
    ("no-lang", r"<html(?![^>]*\blang=)", "html 冇 lang"),
    ("no-viewport", r"^(?!.*name=[\"']viewport)", "冇 viewport meta（手機會縮放錯）"),
    ("tiny-touch-target", r"\.(btn|button)[^{]*\{[^}]*height\s*:\s*([0-9]|[123][0-9])px", "按鈕高度可能 <44px 觸控目標"),
    ("all-rounded-cards", r"border-radius\s*:\s*(1[6-9]|2[0-9]|999)px", "大圓角（多處出現先算）"),
    ("low-contrast-grey", r"color\s*:\s*#(?:aaa|bbb|ccc|9ca3af|d1d5db)\b", "淺灰字可能對比不足"),
    ("three-col-feature-grid", r"(grid-template-columns\s*:\s*repeat\(3|class=[\"'][^\"']*grid-cols-3)", "三欄功能格，模板佈局"),
]

def cap_output(result, limit=6000):
    """Keep serialized JSON within host tool-result budget. Truncation is
    explicit: flag_count stays the true total, flags_omitted says how many
    flags were dropped from the list. Never silently lose flags."""
    result.setdefault("flags_truncated", False)
    result.setdefault("flags_omitted", 0)
    while len(json.dumps(result, ensure_ascii=False, indent=2)) > limit and (
            result.get("flags") or result.get("numbers_found")
            or result.get("questions_to_ask")
            or any(f.get("hits") for f in result.get("findings", []))):
        if result.get("findings") and any(f.get("hits") for f in result["findings"]):
            for f in result["findings"]:
                if f.get("hits"):
                    f["hits"].pop()
                    result["legacy_trimmed"] = True
                    break
            continue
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

def check(html: str):
    lines = html.splitlines()
    findings = []
    for rule_id, pattern, note in RULES:
        rx = re.compile(pattern, re.I | re.S)
        hits = []
        for i, line in enumerate(lines, 1):
            for _ in rx.finditer(line):
                hits.append({"line": i, "evidence": line.strip()[:120]})
        if rule_id == "no-viewport":
            if 'name="viewport"' not in html and "name='viewport'" not in html:
                hits = [{"line": 1, "evidence": "(absent)"}]
            else:
                hits = []
        if rule_id == "all-rounded-cards" and len(hits) < 2:
            hits = []
        if hits:
            findings.append({"rule": rule_id, "note": note, "count": len(hits), "hits": hits[:3]})
    flags = [{"kind": f["rule"], "detail": f["note"],
              "ask": "Fix or justify this template-slop signal before delivery.",
              "evidence": f["hits"][0]["evidence"] if f["hits"] else "",
              "line": f["hits"][0]["line"] if f["hits"] else 0,
              "count": f["count"]} for f in findings]
    return cap_output({"flags": flags, "flag_count": len(flags),
            "findings": findings, "finding_count": len(findings),
            "verdict": "PASS" if not findings else "REVIEW"})

if __name__ == "__main__":
    html = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
    print(json.dumps(check(html), ensure_ascii=False, indent=2))
