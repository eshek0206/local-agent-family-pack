# Doc Checker

Before delivering a document, run the checker. Code counts; you judge.
Run: `python3 scripts/doc_check.py output.html [source.txt]`
Exit 0 = PASS, 2 = REVIEW (issues listed with line + evidence).

Checks: unfilled {{placeholders}}, [DATA NEEDED]/TODO/lorem gaps,
unconverted markdown in HTML, missing lang/title/img alt, and
source-number fidelity (every number in the source must appear in
the output; thousands commas are normalised).

Fix every issue from the source, re-run until PASS. Never delete a
source number to make it pass; if a number is intentionally omitted,
say so in the delivery report. Limits: structure and numbers only,
not wording quality or factual correctness of new text.
