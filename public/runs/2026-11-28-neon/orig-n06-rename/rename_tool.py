#!/usr/bin/env python3
"""Safe sandbox batch renamer with plan / apply / undo (stdlib only)."""
import datetime
import hashlib
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SANDBOX = os.path.join(BASE, "sandbox")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def safe_sandbox_path(name):
    if not name or "/" in name or "\\" in name or ".." in name:
        raise ValueError(f"Rejected outside/invalid path: {name}")
    full = os.path.abspath(os.path.join(SANDBOX, name))
    if os.path.dirname(full) != os.path.abspath(SANDBOX):
        raise ValueError(f"Rejected path escaping sandbox: {name}")
    return full


def valid_date(s):
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return False
    try:
        datetime.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def make_plan(manifest):
    ops = []
    errors = []
    seen_targets = {}
    existing = set(os.listdir(SANDBOX)) if os.path.isdir(SANDBOX) else set()
    sources = set()

    for idx, entry in enumerate(manifest):
        src = entry.get("from", "")
        dt = entry.get("date", "")
        slug = entry.get("slug", "")
        try:
            src_path = safe_sandbox_path(src)
        except ValueError as exc:
            errors.append({"index": idx, "type": "invalid_path", "detail": str(exc)})
            continue
        if not os.path.isfile(src_path):
            errors.append({"index": idx, "type": "missing_source", "from": src})
            continue
        if not valid_date(dt):
            errors.append({"index": idx, "type": "invalid_date", "from": src, "date": dt})
            continue
        clean_slug = re.sub(r"\s+", "_", slug.strip())
        if not clean_slug or "/" in clean_slug or ".." in clean_slug:
            errors.append({"index": idx, "type": "invalid_slug", "from": src, "slug": slug})
            continue
        target = f"{dt}_{clean_slug}.jpg"
        safe_sandbox_path(target)
        sources.add(src)
        if target in seen_targets:
            errors.append({"index": idx, "type": "duplicate_target", "target": target, "sources": [seen_targets[target], src]})
        else:
            seen_targets[target] = src
        if target in existing and target != src:
            errors.append({"index": idx, "type": "occupied_target", "target": target, "from": src})
        ops.append({"from": src, "to": target, "sha256": sha256_file(src_path)})

    return {"ok": len(errors) == 0, "operations": ops, "errors": errors}


def apply_plan(plan):
    if not plan.get("ok"):
        return {"applied": False, "reason": "plan_has_conflicts", "errors": plan.get("errors", [])}
    undo_ops = []
    for op in plan["operations"]:
        s = safe_sandbox_path(op["from"])
        t = safe_sandbox_path(op["to"])
        if os.path.exists(t):
            return {"applied": False, "reason": f"target_exists:{op['to']}"}
        os.rename(s, t)
        undo_ops.append({"from": op["to"], "to": op["from"], "sha256": op["sha256"]})
    return {"applied": True, "undo": undo_ops}


def undo_changes(undo_ops):
    for op in reversed(undo_ops):
        s = safe_sandbox_path(op["from"])
        t = safe_sandbox_path(op["to"])
        if os.path.exists(t):
            return {"undone": False, "reason": f"occupied:{op['to']}"}
        os.rename(s, t)
    return {"undone": True}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "plan":
        manifest = json.load(open(sys.argv[2], encoding="utf-8"))
        res = make_plan(manifest)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0 if res["ok"] else 3)
    elif cmd == "apply":
        plan = json.load(open(sys.argv[2], encoding="utf-8"))
        res = apply_plan(plan)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0 if res["applied"] else 3)
    elif cmd == "undo":
        u = json.load(open(sys.argv[2], encoding="utf-8"))
        res = undo_changes(u.get("undo", u))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0 if res["undone"] else 6)
    else:
        print("Usage: rename_tool.py [plan|apply|undo] <file.json>")
        sys.exit(1)
