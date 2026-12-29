#!/usr/bin/env python3
"""Context Firewall v3 for Jarvis.

Index a folder into SQLite FTS5, retrieve only the cleanest matching
windows for a question, and let the local model answer from those
windows with verbatim evidence. Zero dependencies (stdlib only).

v3 fixes (2026-12-23 A/B: 7/7 correct, evidence verbatim 6/7):
- no >> << highlight markers in what the model sees
- recall by question-term hit scoring (CJK bigrams + words),
  top 6 chunks, max 2 per source, 600-char densest window
- evidence must be verbatim; one validation retry with the error

Usage:
  context_firewall.py index <folder> [--db firewall.db]
  context_firewall.py search "<question>" [--db firewall.db]
  context_firewall.py ask "<question>" [--db firewall.db]
"""
import argparse, json, os, re, sqlite3, sys, time, urllib.request
from pathlib import Path

CHUNK = 800
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL = os.environ.get("JARVIS_MODEL", "qwen3:8b")
EXTS = {".txt", ".md", ".py", ".json", ".csv", ".log"}


def chunks(text):
    lines, buf, size = text.splitlines(), [], 0
    for ln in lines:
        buf.append(ln); size += len(ln) + 1
        if size >= CHUNK:
            yield "\n".join(buf); buf, size = [], 0
    if buf:
        yield "\n".join(buf)


def cmd_index(args):
    db = sqlite3.connect(args.db)
    db.execute("DROP TABLE IF EXISTS docs")
    db.execute("CREATE VIRTUAL TABLE docs USING fts5(source, body)")
    total = n_files = n_chunks = 0
    for p in sorted(Path(args.folder).rglob("*")):
        if p.suffix.lower() not in EXTS or not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        total += len(text.encode()); n_files += 1
        for c in chunks(text):
            db.execute("INSERT INTO docs(source, body) VALUES (?, ?)",
                       (str(p), c)); n_chunks += 1
    db.execute("CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v INTEGER)")
    db.execute("INSERT OR REPLACE INTO meta VALUES ('total_bytes', ?)", (total,))
    db.commit()
    print(json.dumps({"indexed_files": n_files, "chunks": n_chunks,
                      "total_bytes": total, "db": args.db}, ensure_ascii=False))


def terms(text):
    words = re.findall(r"[A-Za-z][A-Za-z0-9_.-]*|\d[\d,.-]*", text)
    cjk = re.findall(r"[\u4e00-\u9fff]+", text)
    grams = [s[i:i+2] for s in cjk for i in range(len(s) - 1)]
    return set(words) | set(grams)


def retrieve(db_path, question, top=6, per_source=2):
    db = sqlite3.connect(db_path)
    rows = db.execute("SELECT source, body FROM docs").fetchall()
    total_row = db.execute(
        "SELECT v FROM meta WHERE k='total_bytes'").fetchone()
    total = total_row[0] if total_row else 0
    qt = terms(question)
    scored = []
    for source, body in rows:
        hits = sum(1 for t in qt if t in body)
        if hits:
            scored.append((hits, source, body))
    scored.sort(key=lambda x: -x[0])
    picked, counts = [], {}
    for hits, source, body in scored:
        if counts.get(source, 0) >= per_source:
            continue
        picked.append((source, body))
        counts[source] = counts.get(source, 0) + 1
        if len(picked) >= top:
            break
    out = []
    for source, body in picked:
        best, best_hits = 0, -1
        for m in range(0, max(len(body) - 600, 1), 100):
            h = sum(1 for t in qt if t in body[m:m+600])
            if h > best_hits:
                best, best_hits = m, h
        out.append(f"[{Path(source).name}]\n{body[best:best+600]}")
    context = "\n\n".join(out)
    corpus = "\n".join(b for _, b in rows)
    return context, total, corpus


def cmd_search(args):
    context, total, _ = retrieve(args.db, args.question)
    sent = len(context.encode())
    print(context)
    print(json.dumps({"total_bytes": total, "sent_bytes": sent,
                      "saved_pct": round(100 * (1 - sent / total), 1)
                      if total else None}, ensure_ascii=False))


def ask_model(messages):
    data = json.dumps({"model": MODEL, "stream": False, "think": False,
                       "keep_alive": "10m",
                       "options": {"temperature": 0.1, "num_ctx": 32768,
                                   "num_predict": 400},
                       "messages": messages}).encode()
    req = urllib.request.Request(OLLAMA, data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())["message"]["content"].strip()


def parse(reply):
    try:
        obj = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
        return str(obj.get("answer", "")), str(obj.get("evidence", ""))
    except Exception:
        return reply, ""


def cmd_ask(args):
    context, total, corpus = retrieve(args.db, args.question)
    if not context:
        print(json.dumps({"answer": "null", "evidence": "",
                          "note": "索引裡沒有命中片段"}, ensure_ascii=False))
        return
    prompt = ("只根據下面資料回答，唔好用資料以外知識。資料冇就答 null。\n"
              "只回一個 JSON，格式例子：{\"answer\": \"答案內容\", "
              "\"evidence\": \"資料入面逐字抄出嘅一句\"}\n"
              "問題問幾樣嘢，answer 就要答齊幾樣，唔好只答一樣。\n"
              "evidence 必須係資料入面逐字抄出嘅一句，唔可以改字、唔可以自己作。\n\n"
              f"資料：\n{context}\n\n問題：{args.question}")
    messages = [{"role": "user", "content": prompt}]
    t0 = time.time()
    reply = ask_model(messages)
    ans, ev = parse(reply)
    retries = 0
    if not (ev and ev.strip("「」\"") in corpus):
        retries = 1
        messages.append({"role": "assistant", "content": reply})
        messages.append({"role": "user", "content":
            f"你嘅 evidence「{ev}」唔係資料入面逐字存在嘅句子。"
            "請重新回答同一問題，evidence 逐字抄資料入面支持答案嗰一句，"
            "一個字都唔好改。只回 JSON。"})
        ans2, ev2 = parse(ask_model(messages))
        if ev2 and ev2.strip("「」\"") in corpus:
            ans, ev = ans2, ev2
    print(json.dumps({
        "answer": ans, "evidence": ev,
        "evidence_verbatim": bool(ev) and ev.strip("「」\"") in corpus,
        "retries": retries, "secs": round(time.time() - t0, 1),
        "sent_bytes": len(prompt.encode()), "total_bytes": total,
    }, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("index"); a.add_argument("folder")
    a.add_argument("--db", default="firewall.db"); a.set_defaults(fn=cmd_index)
    b = sub.add_parser("search"); b.add_argument("question")
    b.add_argument("--db", default="firewall.db"); b.set_defaults(fn=cmd_search)
    c = sub.add_parser("ask"); c.add_argument("question")
    c.add_argument("--db", default="firewall.db"); c.set_defaults(fn=cmd_ask)
    args = ap.parse_args(); args.fn(args)
