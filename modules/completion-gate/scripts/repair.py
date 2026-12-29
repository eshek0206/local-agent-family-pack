#!/usr/bin/env python3
"""Completion Gate Lite — finish JSON format repair layer (prototype).

Two-layer split: this layer repairs FORMAT only; gate.py verifies CONTENT.
Small models often emit almost-JSON at finish (code fences, trailing
commas, a missing closing brace, single quotes, prose around the object).
Each wasted retry costs steps; deterministic repair recovers the object
without asking the model again.

Hard safety rules (repair must never become a number-fudging channel):
- Only whitelisted mechanical fixes: strip code fence, extract the JSON
  object from surrounding prose, remove trailing commas, convert
  single-quoted strings to double-quoted, append missing closing
  brace/bracket AT THE END only.
- Never guess content: unterminated strings, mismatched closers,
  unquoted keys, missing values -> explicit failure.
- Invariant check before returning: the sequence of number tokens
  (outside strings) and the sequence of string contents in the extracted
  object must be identical before and after repair. If not, refuse.
- Every change is listed in "repairs" for audit.

API:  repair(raw_text) -> {"ok": bool, "data": dict|None,
                           "repaired_text": str|None,
                           "repairs": [str], "error": str|None}
CLI:  repair.py [file]   (no file = stdin)
      prints the envelope JSON; exit 0 = repaired/valid, 2 = unrepairable.
Zero dependencies. No network, no subprocess, no writes except stdout.
"""
import json
import re
import sys

MAX_INPUT = 200_000


def _scan(text):
    """Walk text tracking strings. Returns (stack, in_string, quote_char).
    stack holds unclosed '{'/'[' outside strings. Raises ValueError on a
    mismatched closer."""
    stack = []
    in_str = False
    quote = ""
    i = 0
    while i < len(text):
        ch = text[i]
        if in_str:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                in_str = False
        elif ch in "\"'":
            in_str, quote = True, ch
        elif ch in "{[":
            stack.append(ch)
        elif ch in "}]":
            want = "{" if ch == "}" else "["
            if not stack or stack[-1] != want:
                raise ValueError(f"mismatched closer {ch!r} at position {i}")
            stack.pop()
        i += 1
    return stack, in_str, quote


def _tokens(text):
    """(number tokens outside strings, string contents) for the invariant
    check. String contents are raw inner text with quote escapes for the
    delimiting quote normalised, so 'a' and "a" compare equal but any
    content change is caught."""
    numbers, strings = [], []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch in "\"'":
            quote, j, buf = ch, i + 1, []
            while j < n:
                c = text[j]
                if c == "\\" and j + 1 < n:
                    nxt = text[j + 1]
                    if nxt == quote:
                        buf.append(quote)
                    elif nxt == '"' and quote == "'":
                        buf.append('\\"')  # becomes \" after conversion
                    else:
                        buf.append(c)
                        buf.append(nxt)
                    j += 2
                    continue
                if c == quote:
                    break
                buf.append(c)
                j += 1
            strings.append("".join(buf))
            i = j + 1
        elif ch.isdigit() or (ch == "-" and i + 1 < n and text[i + 1].isdigit()):
            m = re.match(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", text[i:])
            numbers.append(m.group(0))
            i += len(m.group(0))
        else:
            i += 1
    return numbers, strings


def _strip_code_fence(text, repairs):
    m = re.search(r"```(?:json)?[ \t]*\n(.*?)```", text, re.S)
    if m:
        repairs.append("stripped code fence")
        return m.group(1).strip()
    m = re.match(r"\s*```(?:json)?[ \t]*\n", text)
    if m:  # opening fence, model forgot to close it
        repairs.append("stripped unclosed code fence")
        return text[m.end():].strip()
    return text


def _extract_object(text, repairs):
    start = text.find("{")
    if start == -1:
        raise ValueError("no JSON object found")
    if start > 0 and text[:start].strip():
        repairs.append("removed prose before JSON object")
    body = text[start:]
    # Trailing prose: if the object closes and non-space junk follows that
    # is not another object, cut it. A second object is ambiguous -> the
    # parse below will fail and we refuse rather than pick one.
    try:
        stack, in_str, _ = _scan(body)
    except ValueError:
        stack, in_str = None, False
    if stack == [] and not in_str:
        # find where depth returns to 0
        depth, in_s, q, end = 0, False, "", None
        for i, ch in enumerate(body):
            if in_s:
                if ch == "\\":
                    continue
                if ch == q:
                    in_s = False
            elif ch in "\"'":
                in_s, q = True, ch
            elif ch in "{[":
                depth += 1
            elif ch in "}]":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        if end is not None and body[end:].strip():
            if "{" in body[end:]:
                raise ValueError("multiple JSON objects; refusing to guess")
            repairs.append("removed prose after JSON object")
            body = body[:end]
    return body.strip()


def _remove_trailing_commas(text, repairs):
    out, in_str, quote, removed, i = [], False, "", 0, 0
    while i < len(text):
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < len(text):
                out.append(text[i + 1])
                i += 2
                continue
            if ch == quote:
                in_str = False
        elif ch in "\"'":
            in_str, quote = True, ch
            out.append(ch)
        elif ch == ",":
            j = i + 1
            while j < len(text) and text[j] in " \t\r\n":
                j += 1
            if j >= len(text) or text[j] in "}]":
                removed += 1
                i += 1
                continue
            out.append(ch)
        else:
            out.append(ch)
        i += 1
    if removed:
        repairs.append(f"removed {removed} trailing comma(s)")
    return "".join(out)


def _single_to_double_quotes(text, repairs):
    out, i, converted = [], 0, 0
    while i < len(text):
        ch = text[i]
        if ch == '"':  # copy double-quoted string untouched
            j = i + 1
            while j < len(text):
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    break
                j += 1
            out.append(text[i:j + 1])
            i = j + 1
        elif ch == "'":
            j, buf = i + 1, []
            closed = False
            while j < len(text):
                c = text[j]
                if c == "\\" and j + 1 < len(text):
                    nxt = text[j + 1]
                    if nxt == "'":
                        buf.append("'")
                    elif nxt == '"':
                        buf.append('\\"')
                    else:
                        buf.append(c)
                        buf.append(nxt)
                    j += 2
                    continue
                if c == "'":
                    closed = True
                    break
                if c == '"':
                    buf.append('\\"')
                else:
                    buf.append(c)
                j += 1
            if not closed:
                raise ValueError("unterminated single-quoted string")
            out.append('"' + "".join(buf) + '"')
            converted += 1
            i = j + 1
        else:
            out.append(ch)
            i += 1
    if converted:
        repairs.append(f"converted {converted} single-quoted string(s)")
    return "".join(out)


def _append_missing_closers(text, repairs):
    stack, in_str, quote = _scan(text)  # raises on mismatch
    if in_str:
        raise ValueError(f"unterminated string (quote {quote}); not guessing content")
    if stack:
        closers = "".join("}" if c == "{" else "]" for c in reversed(stack))
        repairs.append(f"appended {len(closers)} missing closer(s) at end: {closers}")
        text = text.rstrip() + closers
    return text


def repair(raw):
    repairs = []
    if raw is None or not str(raw).strip():
        return {"ok": False, "data": None, "repaired_text": None,
                "repairs": repairs, "error": "empty input"}
    text = str(raw)
    if len(text) > MAX_INPUT:
        return {"ok": False, "data": None, "repaired_text": None,
                "repairs": repairs, "error": f"input over {MAX_INPUT} chars"}
    try:
        text = _strip_code_fence(text.strip(), repairs)
        text = _extract_object(text, repairs)
        before_numbers, before_strings = _tokens(text)
        text = _remove_trailing_commas(text, repairs)
        text = _single_to_double_quotes(text, repairs)
        text = _append_missing_closers(text, repairs)
        text = _remove_trailing_commas(text, repairs)
        data = json.loads(text)
    except (ValueError, json.JSONDecodeError) as e:
        return {"ok": False, "data": None, "repaired_text": None,
                "repairs": repairs, "error": f"unrepairable: {e}"}
    if not isinstance(data, dict):
        return {"ok": False, "data": None, "repaired_text": None,
                "repairs": repairs, "error": "top level is not a JSON object"}
    after_numbers, after_strings = _tokens(text)
    if before_numbers != after_numbers or before_strings != after_strings:
        return {"ok": False, "data": None, "repaired_text": None,
                "repairs": repairs,
                "error": "invariant violated: numbers or string contents "
                         "changed during repair; refusing"}
    return {"ok": True, "data": data, "repaired_text": text,
            "repairs": repairs, "error": None}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) > 1:
        print(json.dumps({"ok": False, "error": "usage: repair.py [file]"}))
        return 1
    try:
        raw = open(argv[0], encoding="utf-8").read() if argv else sys.stdin.read()
    except OSError as e:
        print(json.dumps({"ok": False, "error": f"input error: {e}"}))
        return 1
    result = repair(raw)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
