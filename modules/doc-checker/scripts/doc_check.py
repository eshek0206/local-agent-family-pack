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
    return {"verdict":"REVIEW" if issues else "PASS","issues":issues,"count":len(issues)}
if __name__=="__main__":
    src=open(sys.argv[2],encoding="utf-8").read() if len(sys.argv)>2 else None
    text=open(sys.argv[1],encoding="utf-8").read()
    r=check(text, sys.argv[1].endswith((".html",".htm")), src)
    print(json.dumps(r,ensure_ascii=False,indent=2)); sys.exit(0 if r["verdict"]=="PASS" else 2)
