#!/usr/bin/env python3
"""BioDendrite local memory protocol v1. Python >= 3.9; standard library only."""
import argparse
import base64
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

VERSION = 1
CATEGORIES = ("BACKGROUND", "HYPOTHESES", "EVIDENCE", "REFERENCES", "DECISIONS", "PROGRESS", "TODO")
KINDS = {"background", "experimental_observation", "experimental_result", "literature_claim", "hypothesis", "inference", "decision", "progress", "open_question", "task", "research_preference"}
STATUSES = {"reported", "unverified", "verified", "provisional", "disputed", "superseded", "open", "completed"}
SOURCE_KINDS = {"codex", "chatgpt", "import"}
COVERAGE = {"complete", "partial", "unknown"}
REF_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})#(m-[a-f0-9]{64})$")
NOTE_RE = re.compile(r"^n-[a-f0-9]{64}$")
MARK = "<!-- bd:record "
NOTEMARK = "<!-- bd:state "


def require(condition, message):
    if not condition:
        raise ValueError(message)


def string(obj, name):
    v = obj.get(name)
    require(isinstance(v, str) and bool(v.strip()), f"{name} must be a nonempty string")
    return v


def strings(obj, name, default=None):
    v = obj.get(name, [] if default is None else default)
    require(isinstance(v, list) and all(isinstance(s, str) and bool(s.strip()) for s in v), f"{name} must be an array of nonempty strings")
    return v


def objlist(obj, name):
    v = obj.get(name, [])
    require(isinstance(v, list) and all(isinstance(x, dict) for x in v), f"{name} must be an array of objects")
    return v


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(obj):
    return hashlib.sha256(canonical(obj).encode("utf-8")).hexdigest()


def b64(obj):
    return base64.urlsafe_b64encode(canonical(obj).encode("utf-8")).decode("ascii")


def unb64(s):
    return json.loads(base64.urlsafe_b64decode(s.encode("ascii")).decode("utf-8"))


def date(s):
    require(isinstance(s, str), "date must be YYYY-MM-DD")
    d = dt.date.fromisoformat(s)
    require(d.isoformat() == s, "date must be YYYY-MM-DD")
    return s


def tz(name):
    if name in {"UTC", "Etc/UTC"}:
        return dt.timezone.utc
    return ZoneInfo(name)


def timestamp(s):
    require(isinstance(s, str), "timestamp must be ISO 8601 with offset")
    v = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    require(v.tzinfo is not None and v.utcoffset() is not None, "timestamp must include an offset")
    return v


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def readtext(path):
    # Disable universal-newline normalization: source text is archived verbatim.
    return path.read_bytes().decode("utf-8")


def readjson(path):
    return json.loads(readtext(path))


def jsontext(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"


def atomic(path, text):
    require(not path.is_symlink(), f"refusing symlink: {path}")
    fd, tmp = tempfile.mkstemp(prefix=".bd-tmp-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(text.encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def store_path(args):
    p = Path(args.store).expanduser() if args.store else Path(args.project).expanduser() / ".biodendrite"
    require(not p.is_symlink(), "store root must not be a symlink; choose its real path explicitly")
    return p.resolve()


def within(root, *parts):
    p = root
    for part in parts:
        require(part not in ("", ".", "..") and "/" not in part and "\\" not in part, "invalid path component")
        p = p / part
        require(not p.is_symlink(), f"refusing symlink: {p}")
    return p


def config(root):
    p = within(root, "config.json")
    require(p.is_file(), f"not an initialized BioDendrite store: {root}")
    c = readjson(p)
    require(c.get("schema_version") == VERSION, "unsupported storage schema; do not upgrade implicitly")
    tz(c["timezone"])
    return c


@contextlib.contextmanager
def lock(root):
    p = within(root, "state", "write.lock")
    try:
        p.mkdir(mode=0o700)
    except FileExistsError:
        raise ValueError("store locked; wait for writer, or inspect a stale lock manually (never auto-break)")
    try:
        yield
    finally:
        p.rmdir()


def input_obj(path):
    data = json.load(sys.stdin) if path == "-" else readjson(Path(path))
    require(isinstance(data, dict), "input must be a JSON object")
    return data


def daily_header(day):
    return f"# BioDendrite Daily — {day}\n\n"


def safe_fence(text):
    longest = max((len(x) for x in re.findall(r"~+", text)), default=0)
    return "~" * max(3, longest + 1)


def pack_record(meta, text):
    fence = safe_fence(text)
    return (MARK + b64(meta) + " -->\n"
            + f"### {meta['role']} · {meta['timestamp'] or 'date-only'} · {meta['ref']}\n\n"
            + fence + "text\n" + text + "\n" + fence + "\n\n")


def parse_daily(root, day):
    date(day)
    p = within(root, "daily", day + ".md")
    if not p.exists():
        return []
    raw = readtext(p)
    header = daily_header(day)
    require(raw.startswith(header), f"invalid daily header: {p.name}")
    pos, records, seen = len(header), [], set()
    while pos < len(raw):
        require(raw.startswith(MARK, pos), f"invalid record marker in {p.name}")
        e = raw.find("\n", pos)
        require(e >= pos and raw[pos:e].endswith(" -->"), f"incomplete record marker in {p.name}")
        meta = unb64(raw[pos+len(MARK):e-4])
        require(isinstance(meta, dict), "invalid metadata")
        heading = f"### {meta['role']} · {meta['timestamp'] or 'date-only'} · {meta['ref']}\n\n"
        pos2 = e + 1
        require(raw.startswith(heading, pos2), "daily heading mismatch")
        start = pos2 + len(heading)
        end = raw.find("\n", start)
        require(end >= start, "missing fence")
        fence = raw[start:end]
        require(re.fullmatch(r"~{3,}text", fence) is not None, "invalid text fence")
        count = meta["chars"]
        require(type(count) is int and count >= 0, "invalid transcript length")
        text = raw[end+1:end+1+count]
        tail = "\n" + fence[:-4] + "\n\n"
        require(len(text) == count and raw.startswith(tail, end+1+count), "truncated transcript")
        body = {k: v for k, v in meta.items() if k not in ("ref", "chars")}
        ref = day + "#m-" + digest({"metadata": body, "text": text})
        require(meta["ref"] == ref and ref not in seen and meta["day"] == day, "transcript hash/identity mismatch")
        seen.add(ref)
        records.append({"meta": meta, "text": text})
        pos = end+1+count+len(tail)
    return records


def daily_days(root):
    return sorted(date(p.stem) for p in within(root, "daily").glob("????-??-??.md"))


def record_for(root, ref, cache):
    require(isinstance(ref, str) and REF_RE.fullmatch(ref), f"invalid daily reference: {ref}")
    day = ref.split("#", 1)[0]
    if day not in cache:
        cache[day] = {r["meta"]["ref"]: r for r in parse_daily(root, day)}
    require(ref in cache[day], f"source record not found: {ref}")
    return cache[day][ref]


def make_record(batch, m, c):
    day = date(batch["day"])
    role = string(m, "role")
    require(role in {"user", "assistant"}, "archive only visible user/assistant messages")
    mid = string(m, "id")
    require(isinstance(m.get("text"), str), "text must be the exact source string (empty allowed)")
    text = m["text"]
    ts = m.get("timestamp")
    if ts is not None:
        local = timestamp(ts).astimezone(tz(c["timezone"])).date().isoformat()
        require(local == day, f"message {mid} belongs to {local}, not {day}")
        basis = "timestamp"
    else:
        basis = m.get("date_basis")
        require(basis in {"source_date", "user_assigned"}, "missing timestamp: specify date_basis source_date or user_assigned")
        require(basis != "user_assigned" or batch["coverage"] != "complete", "assigned date cannot claim complete coverage")
    attachments = objlist(m, "attachments")
    position = m.get("source_position")
    require(position is None or (type(position) is int and position >= 0), "source_position must be a nonnegative integer")
    # These are references, not claims that binary files were copied.
    body = {"day": day, "source_kind": batch["source_kind"], "source_id": batch["source_id"],
            "message_id": mid, "role": role, "timestamp": ts, "date_basis": basis,
            "attachments": attachments, "source_position": position}
    ref = day + "#m-" + digest({"metadata": body, "text": text})
    return {"meta": {**body, "ref": ref, "chars": len(text)}, "text": text}


def read_receipts(root, day):
    p = within(root, "state", "receipts", date(day) + ".json")
    return readjson(p) if p.exists() else []


def ledger_path(root):
    return within(root, "state", "archive-ledger.json")


def read_ledger(root):
    ledger = readjson(ledger_path(root))
    require(isinstance(ledger, dict), "invalid archive ledger")
    return ledger


def archive(root, payload):
    day = date(string(payload, "day"))
    kind, source = string(payload, "source_kind"), string(payload, "source_id")
    require(payload.get("coverage") in COVERAGE, "coverage must be complete, partial or unknown")
    require("messages" in payload, "messages must be explicitly supplied, even for empty days")
    note = string(payload, "coverage_note")
    with lock(root):
        c = config(root)
        require({"kind": kind, "id": source} in c["sources"], "source not registered; bind an explicitly authorized thread/import first")
        records = [make_record(payload, m, c) for m in objlist(payload, "messages")]
        refs = [r["meta"]["ref"] for r in records]
        require(len(set(refs)) == len(refs), "duplicate exact message in one input batch; deduplicate input by ID and content")
        existing = parse_daily(root, day)
        seen = {r["meta"]["ref"] for r in existing}
        ledger = read_ledger(root)
        receipts = read_receipts(root, day)
        if day in ledger:
            require(set(ledger[day]["message_refs"]) <= seen, "previously recorded Daily data missing; stop and restore backup")
            require(set(ledger[day]["receipt_ids"]) <= {r["id"] for r in receipts}, "previously recorded receipt missing; stop and restore backup")
        new = [r for r in records if r["meta"]["ref"] not in seen]
        if new:
            p = within(root, "daily", day + ".md")
            raw = readtext(p) if p.exists() else daily_header(day)
            atomic(p, raw + "".join(pack_record(r["meta"], r["text"]) for r in new))
            actual = {r["meta"]["ref"] for r in parse_daily(root, day)}
            require(set(refs) <= actual, "post-write archive verification failed")
        receipt = {"source_kind": kind, "source_id": source, "day": day,
                   "reported_coverage": payload["coverage"], "coverage_note": note,
                   "message_refs": refs}
        rid = digest(receipt)
        if not any(r["id"] == rid for r in receipts):
            receipts.append({**receipt, "id": rid, "recorded_at": now()})
            atomic(within(root, "state", "receipts", day + ".json"), jsontext(receipts))
        manifest = {"message_refs": sorted(seen | set(refs)), "receipt_ids": sorted(r["id"] for r in receipts)}
        if ledger.get(day) != manifest:
            ledger[day] = manifest
            atomic(ledger_path(root), jsontext(ledger))
    return {"date": day, "added": len(new), "already_archived": len(records)-len(new),
            "reported_coverage": payload["coverage"], "receipt": rid, "refs": refs,
            "warning": "Coverage is caller-reported, not independently established by this script."}


def note_payload(entry):
    category = string(entry, "category")
    classification = string(entry, "classification")
    status = string(entry, "status")
    require(category in CATEGORIES, "invalid category")
    require(classification in KINDS, "invalid classification")
    require(status in STATUSES, "invalid status")
    p = {"category": category, "title": string(entry, "title"), "classification": classification,
         "status": status, "statement": string(entry, "statement"), "details": strings(entry, "details"),
         "external_refs": strings(entry, "external_refs")}
    relations = entry.get("relations", {})
    require(isinstance(relations, dict) and set(relations) <= {"supports", "contradicts", "supersedes"}, "invalid relations")
    p["relations"] = {k: sorted(set(strings(relations, k))) for k in sorted(relations) if strings(relations, k)}
    return p


def note_id(payload):
    return "n-" + digest(payload)


def one_line(s):
    return " ".join(s.split())


def render_category(category, entries):
    out = [f"# {category}\n\n", NOTEMARK + b64(entries) + " -->\n",
           "\n> Managed by BioDendrite. Use merge to update; source references point to Daily records.\n\n"]
    for entry in entries:
        p = entry["payload"]
        # The canonical state is the encoded header; human-readable body is derived and checked.
        out += [f"## {one_line(p['title'])}\n\n", f"ID: `{entry['id']}`\n\n",
                f"Classification: **{p['classification']}** · Status: **{p['status']}**\n\n",
                p["statement"] + "\n\n"]
        if entry["keywords"]:
            out += ["Retrieval keywords: " + "; ".join(one_line(k) for k in entry["keywords"]) + "\n\n"]
        if p["details"]:
            out += ["### Details\n\n"] + ["- " + d.replace("\n", "\n  ") + "\n" for d in p["details"]] + ["\n"]
        if p["external_refs"]:
            out += ["### External references (status as documented in the note)\n\n"] + ["- " + s.replace("\n", "\n  ") + "\n" for s in p["external_refs"]] + ["\n"]
        if p["relations"]:
            out += ["### Relations\n\n"] + [f"- {k}: {', '.join(v)}\n" for k,v in p["relations"].items()] + ["\n"]
        out += ["### Provenance\n\n"] + [f"- [{r}](../daily/{r.split('#')[0]}.md)\n" for r in entry["sources"]] + ["\n"]
        out += ["---\n\n"]
    return "".join(out)


def read_notes(root):
    bycat = {}
    seen = set()
    for category in CATEGORIES:
        path = within(root, "essence", category + ".md")
        raw = readtext(path)
        lines = raw.split("\n", 4)
        require(len(lines) >= 4 and lines[2].startswith(NOTEMARK) and lines[2].endswith(" -->"), f"invalid essence file {path.name}")
        entries = unb64(lines[2][len(NOTEMARK):-4])
        require(isinstance(entries, list), "invalid essence state")
        for e in entries:
            require(e["payload"]["category"] == category and e["id"] == note_id(e["payload"]), "note identity mismatch")
            require(e["id"] not in seen and e["sources"] and len(set(e["sources"])) == len(e["sources"]), "duplicate note/source or missing provenance")
            strings(e, "keywords")
            seen.add(e["id"])
        require(raw == render_category(category, entries), f"manual/corrupt changes detected in {path.name}; preserve file and reconcile explicitly")
        bycat[category] = entries
    return bycat


def flatten(bycat):
    return {e["id"]: e for entries in bycat.values() for e in entries}


def render_index(bycat):
    lines = ["# BioDendrite Index\n\n", "Generated from essence. Use search for targeted retrieval instead of loading the entire index.\n\n"]
    for cat in CATEGORIES:
        lines.append(f"## [{cat}](essence/{cat}.md) ({len(bycat[cat])})\n\n")
        for e in bycat[cat]:
            p = e["payload"]
            lines.append(f"- `{e['id']}` · {one_line(p['title'])} · {p['classification']}/{p['status']}\n")
        lines.append("\n")
    return "".join(lines)


def disposition_file(root, day):
    return within(root, "state", "processed", date(day) + ".json")


def read_processed(root, day):
    p = disposition_file(root, day)
    return readjson(p) if p.exists() else {}


def add_sources(e, refs):
    e["sources"] = sorted(set(e["sources"]) | set(refs))


def add_keywords(e, keywords):
    e["keywords"] = sorted(set(e["keywords"]) | set(keywords))


def merge(root, payload):
    config(root)
    with lock(root):
        bycat = read_notes(root)
        notes = flatten(bycat)
        cache, aliases = {}, {}
        changed = set()
        added, reused = 0, 0
        # All validation precedes any writes.
        for entry in objlist(payload, "entries"):
            p = note_payload(entry)
            nid = note_id(p)
            refs = strings(entry, "sources")
            keywords = strings(entry, "keywords")
            require(refs, "new or repeated note requires Daily provenance")
            for r in refs:
                record_for(root, r, cache)
            if "key" in entry:
                key = "@" + string(entry, "key")
                require(key not in aliases, "duplicate entry alias")
                aliases[key] = nid
            if nid not in notes:
                e = {"id": nid, "payload": p, "sources": sorted(set(refs)), "keywords": sorted(set(keywords)), "reuse_log": []}
                notes[nid] = e
                bycat[p["category"]].append(e)
                changed.add(p["category"])
                added += 1
            else:
                e = notes[nid]
                before = (list(e["sources"]), list(e["keywords"]))
                add_sources(e, refs)
                add_keywords(e, keywords)
                if (e["sources"], e["keywords"]) != before:
                    changed.add(p["category"])
                reused += 1
        for e in notes.values():
            for ids in e["payload"]["relations"].values():
                require(all(NOTE_RE.fullmatch(i) and i in notes and i != e["id"] for i in ids), "relations must reference existing, distinct note IDs")
        for item in objlist(payload, "reuse"):
            nid = string(item, "note_id")
            require(nid in notes, "reuse note not found")
            reason = string(item, "reason")
            refs = strings(item, "sources")
            require(refs, "reuse requires source(s)")
            for r in refs:
                record_for(root, r, cache)
            e = notes[nid]
            event = {"sources": sorted(set(refs)), "reason": reason}
            before = (list(e["sources"]), list(e["keywords"]))
            add_sources(e, refs)
            add_keywords(e, strings(item, "keywords"))
            if event not in e["reuse_log"]:
                e["reuse_log"].append(event)
                changed.add(e["payload"]["category"])
            if before != (e["sources"], e["keywords"]):
                changed.add(e["payload"]["category"])
        processed = {}
        for d in objlist(payload, "dispositions"):
            ref = string(d, "ref")
            record_for(root, ref, cache)
            outcome = string(d, "outcome")
            require(outcome in {"represented", "duplicate", "not_research_relevant", "defer"}, "invalid disposition")
            reason = string(d, "reason")
            ids = sorted(set(aliases.get(i, i) for i in strings(d, "note_ids")))
            if outcome in {"represented", "duplicate"}:
                require(ids and all(i in notes and ref in notes[i]["sources"] for i in ids), "represented/duplicate messages require referenced notes containing that Daily provenance")
            else:
                require(not ids, "defer/non-research dispositions must not claim notes")
            if outcome == "defer":
                continue
            day = ref.split("#", 1)[0]
            if day not in processed:
                processed[day] = read_processed(root, day)
            event = {"outcome": outcome, "reason": reason, "note_ids": ids}
            history = processed[day].setdefault(ref, [])
            if event not in history:
                history.append(event)
        # Commit notes before recording processed dispositions. Re-running after interruption is safe.
        for cat in sorted(changed):
            atomic(within(root, "essence", cat + ".md"), render_category(cat, bycat[cat]))
        for day, state in processed.items():
            atomic(disposition_file(root, day), jsontext(state))
        atomic(within(root, "INDEX.md"), render_index(bycat))
    return {"new_notes": added, "exact_matches": reused, "changed_categories": sorted(changed),
            "processed_days": sorted(processed), "aliases": aliases}


def init(root, args):
    require(bool(args.name and args.name.strip()), "project display name required")
    tz(args.timezone)
    require(not root.exists() or (root.is_dir() and not any(root.iterdir())), "store directory is not empty; use status, never reinitialize")
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    for parts in [("daily",), ("essence",), ("state",), ("state","receipts"), ("state","processed")]:
        within(root, *parts).mkdir(mode=0o700)
    atomic(within(root, ".gitignore"), "# Research data is private by default.\n*\n!.gitignore\n")
    c = {"schema_version": VERSION, "project_id": str(uuid.uuid4()), "project_name": args.name,
         "timezone": args.timezone, "sources": []}
    bycat = {cat: [] for cat in CATEGORIES}
    for cat in CATEGORIES:
        atomic(within(root, "essence", cat+".md"), render_category(cat, []))
    atomic(within(root, "INDEX.md"), render_index(bycat))
    atomic(within(root, "MEMORY.md"), "# BioDendrite — Core memory\n\n"
           "Maintain a concise, source-linked project orientation here; do not invent facts.\n\n"
           "## Research scope\n\nNot yet established.\n\n## Current research state\n\nNot yet established.\n\n"
           "## Important constraints and preferences\n\nNot yet established.\n\n"
           "## Current open questions\n\nNot yet established.\n\n"
           "Use INDEX.md or the search command for evidence and Daily provenance.\n")
    atomic(ledger_path(root), jsontext({}))
    atomic(within(root, "config.json"), jsontext(c))
    return {"store": str(root), **c}


def bind(root, args):
    with lock(root):
        c = config(root)
        source = {"kind": args.kind, "id": args.id}
        require(bool(args.id.strip()), "source ID required")
        if source not in c["sources"]:
            c["sources"].append(source)
            atomic(within(root, "config.json"), jsontext(c))
    return {"sources": c["sources"]}


def unbind(root, args):
    with lock(root):
        c = config(root)
        source = {"kind": args.kind, "id": args.id}
        require(source in c["sources"], "source is not bound")
        c["sources"].remove(source)
        atomic(within(root, "config.json"), jsontext(c))
    return {"sources": c["sources"], "archived_data_retained": True}


def receipts(root, args):
    config(root)
    days = [date(args.date)] if args.date else sorted(date(p.stem) for p in within(root, "state", "receipts").glob("*.json"))
    rows = []
    for day in days:
        for r in read_receipts(root, day):
            rows.append({**{k:v for k,v in r.items() if k != "message_refs"}, "message_count": len(r["message_refs"])})
    rows.sort(key=lambda r: (r["day"], r["recorded_at"]), reverse=True)
    return {"total": len(rows), "items": rows[:args.limit], "more": len(rows)>args.limit}


def pending(root, args):
    config(root)
    days = [date(args.date)] if args.date else daily_days(root)
    items, count = [], 0
    for day in days:
        processed = read_processed(root, day)
        for r in parse_daily(root, day):
            if r["meta"]["ref"] not in processed:
                count += 1
                if len(items) < args.limit:
                    items.append({"ref": r["meta"]["ref"], "role": r["meta"]["role"],
                                  "source_kind": r["meta"]["source_kind"], "source_id": r["meta"]["source_id"],
                                  "message_id": r["meta"]["message_id"], "timestamp": r["meta"]["timestamp"],
                                  "preview": r["text"][:args.preview]})
    return {"pending_count": count, "items": items, "more": count > len(items)}


def messages(root, args):
    config(root)
    records = parse_daily(root, date(args.date))
    if args.source_id:
        records = [r for r in records if r["meta"]["source_id"] == args.source_id
                   and (not args.source_kind or r["meta"]["source_kind"] == args.source_kind)]
    elif args.source_kind:
        records = [r for r in records if r["meta"]["source_kind"] == args.source_kind]
    # Explicitly return journal order: timestamps/positions permit contextual ordering,
    # including late additions and revised text, without rewriting the source archive.
    require(args.offset >= 0, "offset must be nonnegative")
    if args.around:
        matches = [i for i,r in enumerate(records) if r["meta"]["ref"] == args.around]
        require(matches, "around record is not in the selected Daily/source")
        offset = max(0, matches[0]-args.limit//2)
    else:
        offset = args.offset
    items = [{"meta":r["meta"], "preview":r["text"][:args.preview]} for r in records[offset:offset+args.limit]]
    return {"date":args.date, "order":"journal", "total":len(records), "offset":offset,
            "items":items, "more":offset+len(items)<len(records)}


def show(root, args):
    config(root)
    if REF_RE.fullmatch(args.ref):
        r = record_for(root, args.ref, {})
        if args.start is not None or args.chars is not None:
            start = args.start or 0
            end = min(len(r["text"]), start + (args.chars or 16000))
            require(start <= len(r["text"]), "start exceeds message length")
            return {"meta": r["meta"], "text": r["text"][start:end],
                    "start": start, "end": end, "total_chars": len(r["text"]),
                    "more": end < len(r["text"])}
        return r
    require(args.start is None and args.chars is None, "slice applies only to Daily records")
    require(NOTE_RE.fullmatch(args.ref), "invalid reference")
    notes = flatten(read_notes(root))
    require(args.ref in notes, "note not found")
    return notes[args.ref]


def search(root, args):
    config(root)
    terms = [t.casefold().strip() for t in args.term if t.strip()]
    require(terms, "at least one search term required")
    items = []
    def match(ref, fields, label, scope):
        text = "\n".join(fields)
        lowered = text.casefold()
        hits = [t for t in terms if t in lowered]
        if not hits:
            return
        score = 10*len(hits) + sum(min(lowered.count(t), 5) for t in hits)
        score += sum(5 for t in hits if t in label.casefold())
        if len(hits) == len(set(terms)):
            score += 5
        # Casefold can expand a character; this offset is only for a preview, not provenance.
        offset = min(lowered.find(t) for t in hits)
        start = max(0, offset - args.preview//3)
        items.append({"ref": ref, "scope": scope, "title": label, "score": score,
                      "matched_terms": hits, "preview": text[start:start+args.preview]})
    if args.scope in {"essence", "all"}:
        for e in flatten(read_notes(root)).values():
            p = e["payload"]
            match(e["id"], [p["title"], p["statement"], *p["details"], *p["external_refs"], *e["keywords"]], p["title"], "essence")
    if args.scope in {"daily", "all"}:
        days = [date(args.date)] if args.date else daily_days(root)
        for day in days:
            for r in parse_daily(root, day):
                match(r["meta"]["ref"], [r["text"]], f"{day} {r['meta']['role']}", "daily")
    items.sort(key=lambda i: (-i["score"], i["ref"]))
    require(args.offset >= 0, "offset must be nonnegative")
    return {"matched": len(items), "offset": args.offset, "items": items[args.offset:args.offset+args.limit],
            "more": len(items) > args.offset + args.limit,
            "method": "local lexical retrieval over content and curated retrieval keywords; try synonyms, Chinese/English terms or Daily if needed"}


def status(root):
    c = config(root)
    bycat = read_notes(root)
    days = daily_days(root)
    counts = {}
    for day in days:
        records = parse_daily(root, day)
        processed = read_processed(root, day)
        counts[day] = {"messages": len(records), "pending": sum(r["meta"]["ref"] not in processed for r in records)}
    return {"store": str(root), **c, "note_counts": {k:len(v) for k,v in bycat.items()},
            "daily": counts}


def verify(root):
    c = config(root)
    require(bool(readtext(within(root, "MEMORY.md")).strip()), "core MEMORY.md missing or empty")
    ledger = read_ledger(root)
    bycat = read_notes(root)
    notes = flatten(bycat)
    cache = {}
    days = daily_days(root)
    for day in days:
        cache[day] = {r["meta"]["ref"]:r for r in parse_daily(root, day)}
    for e in notes.values():
        for r in e["sources"]:
            record_for(root, r, cache)
        for ids in e["payload"]["relations"].values():
            require(all(i in notes and i != e["id"] for i in ids), "broken note relation")
        for event in e["reuse_log"]:
            require(event["reason"] and all(r in e["sources"] for r in event["sources"]), "invalid equivalence provenance")
    receipt_days = [date(p.stem) for p in within(root, "state","receipts").glob("*.json")]
    require(set(ledger) == (set(days) | set(receipt_days)), "archive ledger/date mismatch; inspect backup or retry interrupted archive")
    for day in sorted(ledger):
        receipts = read_receipts(root, day)
        current_refs = set(cache.get(day, {}))
        require(set(ledger[day]["message_refs"]) == current_refs, "Daily archive ledger mismatch")
        require(set(ledger[day]["receipt_ids"]) == {r["id"] for r in receipts} and len(ledger[day]["receipt_ids"]) == len(receipts), "archive receipt ledger mismatch")
        covered = set()
        for receipt in receipts:
            content = {k:v for k,v in receipt.items() if k not in {"id","recorded_at"}}
            require(digest(content) == receipt["id"] and receipt["day"] == day, "receipt checksum mismatch")
            for r in receipt["message_refs"]:
                covered.add(r)
                source = record_for(root, r, cache)["meta"]
                require(source["source_kind"] == receipt["source_kind"] and source["source_id"] == receipt["source_id"] and source["day"] == day, "receipt/source mismatch")
        require(current_refs == covered, "one or more Daily records lack a receipt; retry original batch")
    for p in within(root, "state","processed").glob("*.json"):
        day = date(p.stem)
        for ref, events in read_processed(root, day).items():
            require(ref.startswith(day+"#") and events, "invalid processed record")
            record_for(root, ref, cache)
            for event in events:
                if event["outcome"] in {"represented","duplicate"}:
                    require(event["note_ids"] and all(n in notes and ref in notes[n]["sources"] for n in event["note_ids"]), "broken disposition provenance")
                else:
                    require(event["outcome"] == "not_research_relevant" and not event["note_ids"], "invalid disposition")
    require(readtext(within(root, "INDEX.md")) == render_index(bycat), "derived index stale; run an empty merge to rebuild after checking notes")
    return {"ok": True, "project_id": c["project_id"], "daily_files": len(days),
            "messages": sum(len(cache[day]) for day in days), "notes": len(notes),
            "coverage_verified": False, "note": "Integrity checked; completeness and scientific accuracy require source/model verification."}


def bounded_int(value):
    n = int(value)
    if not 1 <= n <= 200:
        raise argparse.ArgumentTypeError("limit must be 1..200")
    return n


def preview_int(value):
    n = int(value)
    if not 40 <= n <= 4000:
        raise argparse.ArgumentTypeError("preview must be 40..4000")
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=".", help="confirmed project root; default current directory")
    parser.add_argument("--store", help="explicit alternative data store (global/custom)")
    subs = parser.add_subparsers(dest="cmd", required=True)
    p = subs.add_parser("init")
    p.add_argument("--name", required=True)
    p.add_argument("--timezone", required=True, help="IANA timezone, e.g. Europe/Dublin or UTC")
    for command in ("bind", "unbind"):
        p = subs.add_parser(command)
        p.add_argument("--kind", choices=sorted(SOURCE_KINDS), required=True)
        p.add_argument("--id", required=True)
    p = subs.add_parser("receipts")
    p.add_argument("--date")
    p.add_argument("--limit", type=bounded_int, default=30)
    for c in ("archive","merge"):
        p = subs.add_parser(c)
        p.add_argument("--input", required=True, help="JSON file or - for stdin")
    p = subs.add_parser("pending")
    p.add_argument("--date")
    p.add_argument("--limit", type=bounded_int, default=20)
    p.add_argument("--preview", type=preview_int, default=400)
    p = subs.add_parser("messages")
    p.add_argument("--date", required=True)
    p.add_argument("--source-id")
    p.add_argument("--source-kind", choices=sorted(SOURCE_KINDS))
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--around")
    p.add_argument("--limit", type=bounded_int, default=20)
    p.add_argument("--preview", type=preview_int, default=400)
    p = subs.add_parser("show")
    p.add_argument("--ref", required=True)
    p.add_argument("--start", type=int)
    p.add_argument("--chars", type=int)
    p = subs.add_parser("search")
    p.add_argument("--term", action="append", required=True)
    p.add_argument("--scope", choices=["essence","daily","all"], default="essence")
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--date", help="limit Daily scope to this date")
    p.add_argument("--limit", type=bounded_int, default=6)
    p.add_argument("--preview", type=preview_int, default=500)
    subs.add_parser("status")
    subs.add_parser("verify")
    args = parser.parse_args()
    try:
        if args.cmd == "show":
            require(args.start is None or args.start >= 0, "start must be nonnegative")
            require(args.chars is None or 1 <= args.chars <= 100000, "chars must be 1..100000")
        root = store_path(args)
        handlers = {"init":lambda:init(root,args), "bind":lambda:bind(root,args),
                    "unbind":lambda:unbind(root,args), "receipts":lambda:receipts(root,args),
                    "archive":lambda:archive(root,input_obj(args.input)),
                    "merge":lambda:merge(root,input_obj(args.input)),
                    "pending":lambda:pending(root,args), "messages":lambda:messages(root,args), "show":lambda:show(root,args),
                    "search":lambda:search(root,args), "status":lambda:status(root),
                    "verify":lambda:verify(root)}
        print(jsontext(handlers[args.cmd]()), end="")
    except (ValueError, KeyError, TypeError, OSError, ZoneInfoNotFoundError) as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
