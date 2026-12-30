# JSON Contract Checker

Zero-dependency checker for small-model structured output. Constraint
keeps the shape, the validator keeps it honest: schema-constrained
generation alone silently fills wrong values on trap inputs (live A/B on
qwen3:8b: shape 3/3 PASS, values 2/3 wrong), while bare output plus this
validator flags every violation. Note: Ollama wire schemas containing
`pattern` returned HTTP 500 in testing (0.23.1); strip pattern from the
wire schema and let this checker validate it.
