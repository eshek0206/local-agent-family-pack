#!/usr/bin/env python3
"""Deterministic pipeline tests (no model needed) + mock-model tests.
Run: python3 tests/test_pipeline.py
"""
import json, sys, tempfile, zipfile, zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import doc_butler as db

PASS = FAIL = 0
def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1; print(f"PASS {name}")
    else:
        FAIL += 1; print(f"FAIL {name} {detail}")


def make_docx(path, lines):
    paras = "".join(
        f"<w:p><w:r><w:t>{ln}</w:t></w:r></w:p>" for ln in lines)
    xml = ('<?xml version="1.0"?><w:document xmlns:w='
           '"http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           f"<w:body>{paras}</w:body></w:document>")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", xml)


def make_pdf(path, lines):
    content = "BT /F1 12 Tf 50 800 Td " + " ".join(
        f"({ln}) Tj 0 -20 Td" for ln in lines) + " ET"
    stream = zlib.compress(content.encode("latin-1"))
    pdf = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
           b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
           b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 842]"
           b"/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
           b"4 0 obj<</Length " + str(len(stream)).encode() +
           b"/Filter/FlateDecode>>stream\n" + stream + b"\nendstream endobj\n"
           b"5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n"
           b"trailer<</Root 1 0 R>>\n%%EOF")
    Path(path).write_bytes(pdf)


with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    (td / "invoice.txt").write_text(
        "Invoice INV-1\nOld total HK$9,999 VOID\nTotal amount: HK$12,500\n"
        "Due date: 2027-01-15\n", encoding="utf-8")
    make_docx(td / "contract.docx",
              ["Service Contract", "Revised contract amount HK$72,500",
               "Expiry date revised to 2027-06-30"])
    make_pdf(td / "receipt.pdf",
             ["Receipt R-9", "Total amount HK$3,200", "Date 2026-12-20"])
    (td / "notes.md").write_text("# Notes\nMeeting moved to Friday.\n",
                                 encoding="utf-8")
    (td / "filler.md").write_text(
        "\n".join(f"Filler line {i}: quarterly logistics summary and "
                  f"warehouse inventory notes." for i in range(300)),
        encoding="utf-8")

    docs, skipped = db.read_docs(td)
    names = {p.name for p, _ in docs}
    check("reads txt+docx+pdf+md", names ==
          {"invoice.txt", "contract.docx", "receipt.pdf", "notes.md",
           "filler.md"},
          str(names))
    check("nothing skipped", skipped == [], str(skipped))
    texts = {p.name: t for p, t in docs}
    check("docx text extracted", "72,500" in texts["contract.docx"])
    check("pdf text extracted", "3,200" in texts["receipt.pdf"],
          texts["receipt.pdf"][:120])

    # Retrieval: contract question must surface contract, not invoice void trap
    ctx, total, corpus = db.retrieve(docs, "合約金額到期日 contract amount expiry")
    check("retrieval hits contract", "72,500" in ctx, ctx[:200])
    check("sent smaller than total", len(ctx.encode()) <= total)

    # Validation: fabricated evidence must be rejected
    src = texts["invoice.txt"]
    bad = {"amount": "HK$88,888", "evidence": {"amount": "Total HK$88,888"}}
    errs = db.validate_extract(bad, ["amount"], src)
    check("fabricated evidence rejected", bool(errs), str(errs))
    good = {"amount": "HK$12,500",
            "evidence": {"amount": "Total amount: HK$12,500"},
            "confidence": 0.9}
    check("verbatim evidence accepted",
          db.validate_extract(good, ["amount"], src) == [])
    baddate = {"due_date": "next Friday",
               "evidence": {"due_date": "Due date: 2027-01-15"}}
    check("unparseable date rejected",
          bool(db.validate_extract(baddate, ["due_date"], src)))

    # Lite edition: pdf/docx skipped with reason, text still readable
    db.EDITION = "lite"
    docs_lite, skipped_lite = db.read_docs(td)
    check("lite reads text only",
          {p.name for p, _ in docs_lite} ==
          {"invoice.txt", "notes.md", "filler.md"})
    check("lite explains skips", len(skipped_lite) == 2, str(skipped_lite))
    db.EDITION = "pro"

    # Mock model: extract flow end-to-end incl. validation retry
    replies = iter([
        json.dumps({"amount": "HK$9,999",
                    "evidence": {"amount": "made up evidence"}}),
        json.dumps({"amount": "HK$12,500",
                    "evidence": {"amount": "Total amount: HK$12,500"},
                    "confidence": 0.95}),
    ])
    db.ask_model = lambda prompt, timeout=600: next(replies)
    data, errs = db.extract_with_validation(src, ["amount"])
    check("retry fixes fabricated evidence",
          data.get("amount") == "HK$12,500" and errs == [], f"{data} {errs}")

# needs_review path: validation errors drive needs_review=True in extract rows
src2 = "Total amount: HK$12,500 due 2026-01-15"
check("needs_review: fabricated evidence flagged",
      bool(db.validate_extract({"amount": "HK$9,999",
          "evidence": {"amount": "made up"}}, ["amount"], src2)))
check("needs_review: missing evidence flagged",
      bool(db.validate_extract({"amount": "HK$12,500"}, ["amount"], src2)))
check("needs_review: verbatim evidence clean",
      db.validate_extract({"amount": "HK$12,500",
          "evidence": {"amount": "Total amount: HK$12,500"}}, ["amount"], src2) == [])
check("needs_review: null field not flagged",
      db.validate_extract({"amount": None}, ["amount"], src2) == [])

print(f"\n{PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
