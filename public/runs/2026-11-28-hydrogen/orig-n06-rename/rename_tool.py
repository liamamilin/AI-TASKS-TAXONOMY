#!/usr/bin/env python3
"""Safe sandbox batch renamer with plan/apply/undo — Hydrogen."""
import datetime, hashlib, json, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
SANDBOX = os.path.join(BASE, "sandbox")

def sha256_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def safe_path(name):
    if not name or "/" in name or "\\" in name or ".." in name:
        raise ValueError(f"Rejected path: {name}")
    full = os.path.abspath(os.path.join(SANDBOX, name))
    if os.path.dirname(full) != os.path.abspath(SANDBOX):
        raise ValueError(f"Escaped sandbox: {name}")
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
    ops, errs, seen = [], [], {}
    existing = set(os.listdir(SANDBOX)) if os.path.isdir(SANDBOX) else set()
    for idx, e in enumerate(manifest):
        src, dt, slug = e.get("from", ""), e.get("date", ""), e.get("slug", "")
        try:
            sp = safe_path(src)
        except ValueError as ex:
            errs.append({"index": idx, "type": "invalid_path", "detail": str(ex)}); continue
        if not os.path.isfile(sp):
            errs.append({"index": idx, "type": "missing_source", "from": src}); continue
        if not valid_date(dt):
            errs.append({"index": idx, "type": "invalid_date", "from": src, "date": dt}); continue
        cs = re.sub(r"\s+", "_", slug.strip())
        tgt = f"{dt}_{cs}.jpg"
        safe_path(tgt)
        if tgt in seen:
            errs.append({"index": idx, "type": "duplicate_target", "target": tgt})
        else:
            seen[tgt] = src
        if tgt in existing and tgt != src:
            errs.append({"index": idx, "type": "occupied_target", "target": tgt})
        ops.append({"from": src, "to": tgt, "sha256": sha256_file(sp)})
    return {"ok": len(errs) == 0, "operations": ops, "errors": errs}

def apply_plan(plan):
    if not plan.get("ok"):
        return {"applied": False, "errors": plan.get("errors", [])}
    undo = []
    for op in plan["operations"]:
        os.rename(safe_path(op["from"]), safe_path(op["to"]))
        undo.append({"from": op["to"], "to": op["from"], "sha256": op["sha256"]})
    return {"applied": True, "undo": undo}

def undo_changes(undo_ops):
    for op in reversed(undo_ops):
        t = safe_path(op["to"])
        if os.path.exists(t):
            return {"undone": False}
        os.rename(safe_path(op["from"]), t)
    return {"undone": True}
