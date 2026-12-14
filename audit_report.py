"""Validate the structure of a mathematical audit, leaving the mathematics to the reviewer."""
import re


FIELDS = ("Kind", "Location", "Claim", "Evidence", "Action", "Affected", "Recheck")
KINDS = {"reconstruction error", "proof gap", "invalid inference", "false claim",
         "ill-defined expression"}


def sections(text, pattern, context):
    parts = re.split(pattern, text.strip(), flags=re.M)
    if parts[0] or len(parts) == 1:
        raise ValueError(f"{context}: missing headings or unexpected text")
    rows = {}
    for key, body in zip(parts[1::2], parts[2::2]):
        if key in rows or not body.strip():
            raise ValueError(f"{context}: empty or repeated {key}")
        rows[key] = body.strip()
    return rows


def fields(text, expected, context):
    rows = sections(text, r"^\*\*([A-Za-z ]+)\*\*[ \t]*", context)
    if tuple(rows) != expected:
        raise ValueError(f"{context}: expected fields {', '.join(expected)}")
    return rows


def records(text, context):
    seen = set()
    for heading, body in sections(text, r"^### ([^\n]+)$", context).items():
        m = re.fullmatch(r"(\S+) \[([a-z]+)\]", heading)
        if not m or m[1] in seen:
            raise ValueError(f"{context}: malformed or duplicate heading {heading}")
        seen.add(m[1])
        yield m[1], m[2], body


def affected_clauses(seeds, deps):
    """Follow explicit citations from a disputed clause to all its users."""
    affected = set(seeds)
    while True:
        users = {name for name, cited in deps.items() if cited & affected}
        if users <= affected:
            return affected
        affected.update(users)


def check_audit(text, deps):
    """Check the submitted report against the note's clause keys and result citations."""
    title, _, body = text.strip().partition("\n")
    if title != "# Mathematical audit":
        raise ValueError("expected # Mathematical audit")
    report = sections(body, r"^## ([^\n]+)$", "audit")
    if list(report) != ["Scope", "Clauses", "Findings"]:
        raise ValueError("expected Scope, Clauses and Findings in that order")
    fields(report["Scope"], ("Source", "Coverage", "Lean"), "Scope")

    clauses = list(records(report["Clauses"], "Clauses"))
    if [name for name, _, _ in clauses] != list(deps):
        raise ValueError("review each clause once in manifest order")
    pending = [f"{name} [{state}]" for name, state, _ in clauses if state != "checked"]
    findings = report["Findings"]
    count = 0
    if findings != "None.":
        for key, state, body in records(findings, "Findings"):
            count += 1
            if not re.fullmatch(r"F[1-9]\d*", key):
                raise ValueError(f"invalid finding identifier {key}")
            row = fields(body, FIELDS, key)
            kind = row["Kind"]
            allowed = {"refuted"} if kind == "false claim" else {"open", "resolved"}
            if kind not in KINDS or state not in allowed:
                raise ValueError(f"{key}: invalid finding kind or status")
            affected = row["Affected"]
            names = [] if affected == "none" else [s.strip() for s in affected.split(",")]
            if len(names) != len(set(names)) or not set(names) <= deps.keys():
                raise ValueError(f"{key}: unknown or duplicate affected clause")
            missing = affected_clauses(names, deps) - set(names)
            if missing:
                raise ValueError(f"{key}: recheck dependent clauses {', '.join(sorted(missing))}")
            if state != "resolved":
                pending.append(f"{key} [{state}]")
    if pending:
        raise ValueError("audit prevents acceptance of the original claims: " + ", ".join(pending))
    return count
