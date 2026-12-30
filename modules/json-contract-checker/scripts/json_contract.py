#!/usr/bin/env python3
"""Zero-dependency JSON contract checker for small-model output.

Salvage -> parse -> validate against a JSON-Schema subset -> verdict.
Never silently invents values: deterministic repairs are listed, semantic
violations are reported for a bounded re-prompt, not auto-fixed.
"""
import json, re, sys

def salvage(text):
    repairs = []
    t = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip(); repairs.append("stripped_code_fence")
    # outermost balanced object/array, string-aware
    start = next((i for i, c in enumerate(t) if c in "{["), None)
    if start is None:
        return None, repairs, "no JSON object/array found"
    depth, in_str, esc = 0, False, False
    for i in range(start, len(t)):
        c = t[i]
        if in_str:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': in_str = False
            continue
        if c == '"': in_str = True
        elif c in "{[": depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                if start > 0 or i + 1 < len(t):
                    repairs.append("stripped_surrounding_prose")
                return t[start:i+1], repairs, None
    return None, repairs, "truncated: unbalanced braces (do not repair, re-ask with smaller schema / more tokens)"

def try_parse(s):
    try:
        return json.loads(s), []
    except json.JSONDecodeError as e:
        fixed = re.sub(r",(\s*[}\]])", r"\1", s)  # trailing commas
        if fixed != s:
            try:
                return json.loads(fixed), ["removed_trailing_commas"]
            except json.JSONDecodeError:
                pass
        return None, [f"parse_error: {e.msg} at char {e.pos}"]

TYPES = {"string": str, "number": (int, float), "integer": int,
         "boolean": bool, "object": dict, "array": list, "null": type(None)}

def validate(value, schema, path="$", errors=None):
    errors = [] if errors is None else errors
    types = schema.get("type")
    if types:
        types = [types] if isinstance(types, str) else types
        ok = any(isinstance(value, TYPES[t]) and not (t in ("number", "integer") and isinstance(value, bool))
                 for t in types)
        if not ok:
            errors.append(f"{path}: expected {'/'.join(types)}, got {type(value).__name__} ({value!r})")
            return errors
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} not in enum {schema['enum']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: {value} < minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: {value} > maximum {schema['maximum']}")
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        errors.append(f"{path}: {value!r} does not match pattern {schema['pattern']}")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errors.append(f"{path}.{k}: required field missing")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for k in value:
                if k not in props:
                    errors.append(f"{path}.{k}: additional property not allowed")
        for k, sub in props.items():
            if k in value:
                validate(value[k], sub, f"{path}.{k}", errors)
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            validate(item, schema["items"], f"{path}[{i}]", errors)
    return errors

def check(text, schema):
    raw, repairs, err = salvage(text)
    if err:
        return {"verdict": "FAIL", "repairs": repairs, "errors": [err], "value": None}
    value, parse_notes = try_parse(raw)
    if value is None:
        return {"verdict": "FAIL", "repairs": repairs, "errors": parse_notes, "value": None}
    repairs += parse_notes
    errors = validate(value, schema)
    verdict = "PASS" if not errors else "REVIEW"
    return {"verdict": verdict, "repairs": repairs, "errors": errors, "value": value}

def repair_prompt(schema, raw_output, errors):
    return ("Your previous reply failed validation:\n"
            + "\n".join(f"- {e}" for e in errors)
            + f"\nPrevious reply: {raw_output}\n"
            + "Return ONLY valid JSON matching this schema, no prose, no code fence:\n"
            + json.dumps(schema, ensure_ascii=False))

if __name__ == "__main__":
    schema = json.load(open(sys.argv[1], encoding="utf-8"))
    text = open(sys.argv[2], encoding="utf-8").read()
    result = check(text, schema)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["verdict"] == "PASS" else 2)
