# Doc Checker（文件交付檢查器）

Deterministic delivery checks for small local models, extracted from
Kami (tw93, MIT) check concepts, rewritten zero-dependency. No
original code used. Placeholders, gap markers, markdown residue,
missing lang/title/alt, source-number fidelity.

Run: `python3 scripts/doc_check.py examples/bad.html examples/source.txt`
Tests: `python3 tests/test_doc_check.py` — 14/14 (2026-12-29).
Jarvis A/B (skill-explore-20261229): bare model missed source numbers
342/91 absent from output; with checker JSON it caught all.
