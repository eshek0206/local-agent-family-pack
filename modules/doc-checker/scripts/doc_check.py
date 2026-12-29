#!/usr/bin/env python3
"""Document delivery checker (own rewrite inspired by Kami checks concept).
Deterministic, zero-dep: placeholders, gap markers, markdown residue in HTML,
missing lang/title/alt, and source-number fidelity (numbers in source must
appear in output). Model judges; code counts."""
import json, re, sys
RULES = [
 ("placeholder", re.compile(r"\{\{[^}]+\}\}"), "unfilled template placeholder"),
 ("gap_marker", re.compile(r"\[DATA NEEDED[^\]]*\]|\bTODO\b|\bTBD\b|Lorem ipsum", re.I), "gap/TODO/lorem left in deliverable"),
 ("md_bold_residue", re.compile(r"\*\*[^*]+\*\*"), "unconverted markdown bold"),
 ("md_code_residue", re.compile(r"`[^`\n]+`"), "unconverted markdown code ticks"),
]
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

def check(text, is_html, source_text=None):
    issues=[]
    for name,rx,desc in RULES:
        if name.startswith("md_") and not is_html: continue
        for m in rx.finditer(text):
            line=text[:m.start()].count("\n")+1
            issues.append({"rule":name,"line":line,"evidence":m.group(0)[:60],"desc":desc})
    if is_html:
        if not re.search(r'<html[^>]+lang=',text,re.I): issues.append({"rule":"missing_lang","line":1,"evidence":"<html>","desc":"no lang attribute"})
        if not re.search(r'<title>[^<]+</title>',text,re.I): issues.append({"rule":"missing_title","line":1,"evidence":"<title>","desc":"missing/empty title"})
        for m in re.finditer(r'<img(?![^>]*\balt=)[^>]*>',text,re.I):
            issues.append({"rule":"img_no_alt","line":text[:m.start()].count("\n")+1,"evidence":m.group(0)[:60],"desc":"img without alt"})
    if source_text is not None:
        norm=lambda t: re.sub(r"(?<=\d),(?=\d)","",t)
        src_nums=set(re.findall(r"(?<!\d)\d+(?:\.\d+)?(?!\d)",norm(source_text)))
        out_nums=set(re.findall(r"(?<!\d)\d+(?:\.\d+)?(?!\d)",norm(re.sub(r"<[^>]+>"," ",text))))
        for n in sorted(src_nums-out_nums, key=lambda x: float(x)):
            issues.append({"rule":"source_number_missing","line":0,"evidence":n,"desc":"number in source absent from output"})
    ASK={"placeholder":"Fill or remove this placeholder before delivery.",
     "gap_marker":"Resolve this gap marker; what is the missing content?",
     "md_bold_residue":"Convert markdown bold to HTML before delivery.",
     "md_code_residue":"Convert markdown code ticks to HTML before delivery.",
     "missing_lang":"Add a lang attribute to the html tag.",
     "missing_title":"Add a non-empty title.",
     "img_no_alt":"Add alt text to this image.",
     "source_number_missing":"This source number is absent from the output: dropped or changed?"}
    flags=[{"kind":i["rule"],"detail":i["desc"],"ask":ASK.get(i["rule"],"Fix before delivery."),
            "evidence":i["evidence"],"line":i["line"]} for i in issues]
    return cap_output({"verdict":"REVIEW" if issues else "PASS","flags":flags,"flag_count":len(flags),
            "issues":issues,"count":len(issues)})
if __name__=="__main__":
    src=open(sys.argv[2],encoding="utf-8").read() if len(sys.argv)>2 else None
    text=open(sys.argv[1],encoding="utf-8").read()
    r=check(text, sys.argv[1].endswith((".html",".htm")), src)
    print(json.dumps(r,ensure_ascii=False,indent=2)); sys.exit(0 if r["verdict"]=="PASS" else 2)
