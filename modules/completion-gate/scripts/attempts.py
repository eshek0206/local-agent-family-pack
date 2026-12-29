#!/usr/bin/env python3
"""REJECT retry/archive tracker for the completion gate.

The gate decides ACCEPT/REJECT; this decides what happens next.
After MAX_REJECTS consecutive REJECTs the task must be archived as
failed (never false-accepted) with an audit record.

Usage (library):
    from attempts import record_attempt
    action = record_attempt(state_path, verdict_dict, task_id="...")
    # action: {"action": "accept"|"retry"|"archive_failed",
    #          "rejects": n, "max_rejects": 3}
State is a JSON file the host owns; audit lines append to
<state_path>.audit.jsonl. Zero dependencies, no network.
"""
import json
import time
from pathlib import Path

MAX_REJECTS = 3


def record_attempt(state_path, verdict, task_id="task", max_rejects=MAX_REJECTS):
    state_path = Path(state_path)
    state = {}
    if state_path.exists():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            state = {}
    entry = state.get(task_id, {"rejects": 0, "history": []})
    decision = verdict.get("verdict", "REJECT")
    if decision == "ACCEPT":
        entry["rejects"] = 0
        action = "accept"
    else:
        entry["rejects"] = int(entry.get("rejects", 0)) + 1
        action = "archive_failed" if entry["rejects"] >= max_rejects else "retry"
    entry["history"].append({"time": time.strftime("%Y-%m-%d %H:%M:%S"),
                              "verdict": decision, "action": action,
                              "summary": verdict.get("summary", "")})
    state[task_id] = entry
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2),
                          encoding="utf-8")
    audit = Path(str(state_path) + ".audit.jsonl")
    with open(audit, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"time": entry["history"][-1]["time"],
                             "task_id": task_id, "verdict": decision,
                             "rejects": entry["rejects"], "action": action},
                            ensure_ascii=False) + "\n")
    return {"action": action, "rejects": entry["rejects"],
            "max_rejects": max_rejects}
