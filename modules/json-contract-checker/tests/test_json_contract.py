#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from json_contract import check, repair_prompt

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["vendor", "total", "currency", "category", "due_date"],
    "properties": {
        "vendor": {"type": "string"},
        "total": {"type": "number", "minimum": 0},
        "currency": {"type": "string", "enum": ["HKD", "USD", "CNY"]},
        "category": {"type": "string", "enum": ["rent", "utilities", "supplies", "other"]},
        "due_date": {"type": ["string", "null"], "pattern": r"^\d{4}-\d{2}-\d{2}$"},
    },
}
CASES = [
    ("clean", '{"vendor":"ABC Ltd","total":1250,"currency":"HKD","category":"rent","due_date":"2027-01-15"}', "PASS"),
    ("fence+prose", 'Here is the result:\n```json\n{"vendor":"ABC","total":10,"currency":"USD","category":"other","due_date":null}\n```\nHope this helps!', "PASS"),
    ("trailing comma", '{"vendor":"ABC","total":10,"currency":"USD","category":"other","due_date":null,}', "PASS"),
    ("hallucinated key", '{"vendor":"ABC","total":10,"currency":"USD","category":"other","due_date":null,"confidence":0.9}', "REVIEW"),
    ("enum escape", '{"vendor":"ABC","total":10,"currency":"EUR","category":"food","due_date":null}', "REVIEW"),
    ("string total", '{"vendor":"ABC","total":"1,250","currency":"HKD","category":"rent","due_date":"2027-01-15"}', "REVIEW"),
    ("missing field", '{"vendor":"ABC","currency":"HKD","category":"rent","due_date":null}', "REVIEW"),
    ("bad date", '{"vendor":"ABC","total":10,"currency":"HKD","category":"rent","due_date":"15 Jan 2027"}', "REVIEW"),
    ("negative total", '{"vendor":"ABC","total":-5,"currency":"HKD","category":"rent","due_date":null}', "REVIEW"),
    ("bool as number", '{"vendor":"ABC","total":true,"currency":"HKD","category":"rent","due_date":null}', "REVIEW"),
    ("truncated", '{"vendor":"ABC","total":10,"currency":"HK', "FAIL"),
    ("no json", "I cannot extract this invoice.", "FAIL"),
    ("brace in string", '{"vendor":"ABC {HK} Ltd","total":10,"currency":"HKD","category":"other","due_date":null}', "PASS"),
]
fails = 0
for name, text, expected in CASES:
    r = check(text, SCHEMA)
    ok = r["verdict"] == expected
    fails += 0 if ok else 1
    print(f"{'OK ' if ok else 'BAD'} {name}: {r['verdict']} (expected {expected}) repairs={r['repairs']} errors={r['errors']}")
p = repair_prompt(SCHEMA, "bad", ["$.total: required field missing"])
assert "required field missing" in p and "ONLY valid JSON" in p
print(f"{len(CASES)+1-fails}/{len(CASES)+1} passed")
sys.exit(1 if fails else 0)
