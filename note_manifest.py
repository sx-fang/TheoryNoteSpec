"""Strict JSON input and structural checks shared by the note checkers."""
import json
import re


class _Object(list):
    """Keep JSON pairs until keys can be checked with their complete paths."""


def load_json(path):
    def convert(obj, at):
        if isinstance(obj, _Object):
            result = {}
            for key, item in obj:
                if key in result:
                    raise ValueError(f"{at}.{key}: duplicate JSON field")
                result[key] = convert(item, f"{at}.{key}")
            return result
        if isinstance(obj, list):
            return [convert(item, f"{at}[{i}]") for i, item in enumerate(obj)]
        return obj

    def invalid(value):
        raise ValueError(f"invalid JSON constant {value}")

    try:
        pairs = json.loads(path.read_text(encoding="utf-8-sig"),
                           object_pairs_hook=_Object, parse_constant=invalid)
        return convert(pairs, "$")
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def _check(ok, path, message):
    if not ok:
        raise ValueError(f"manifest {path}: {message}")


def _fields(obj, path, required, optional=(), *, extensions=False):
    _check(isinstance(obj, dict), path, "expected object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    _check(not missing, path, f"missing fields {sorted(missing)}")
    if not extensions:
        _check(not extra, path, f"unexpected fields {sorted(map(str, extra))}")


def _key(name, path, *, clause=False):
    pattern = r"[a-zA-Z][\w:-]*" if clause else r"[a-zA-Z][a-zA-Z0-9_-]*"
    _check(isinstance(name, str) and re.fullmatch(pattern, name), path, f"invalid key {name!r}")
    return name


def _strings(values, path, *, symbols=False):
    _check(isinstance(values, list), path, "expected an array")
    for i, v in enumerate(values):
        if symbols:
            _check(isinstance(v, str) and v and v.strip() == v, f"{path}[{i}]", "invalid symbol")
        else:
            _key(v, f"{path}[{i}]")
    _check(len(values) == len(set(values)), path, "duplicate item")
    return values


def validate_manifest(data, *, diagnostic=False):
    """Project diagnostics consume only groups and clauses, never attest to entries."""
    fields = ("groups", "clauses") if diagnostic else ("groups", "entries", "clauses")
    _fields(data, "$", fields, extensions=diagnostic)
    for section in ("groups", "clauses"):
        _check(isinstance(data[section], list), section, "expected an array")
    _check(data["clauses"], "clauses", "expected at least one clause")
    if not diagnostic:
        entries = data["entries"]
        _check(isinstance(entries, dict), "entries", "expected object")
        previous = set()
        for key, row in entries.items():
            path = f"entries.{key}"
            _key(key, path)
            _fields(row, path, ("introduces", "needs"))
            _strings(row["introduces"], path+".introduces", symbols=True)
            needs = _strings(row["needs"], path+".needs")
            unknown = set(needs) - previous
            _check(not unknown, path+".needs", f"missing, cyclic or forward dependency {sorted(unknown)}")
            previous.add(key)

    index, used, order = {}, set(), {}
    for i, group in enumerate(data["groups"]):
        path = f"groups[{i}]"
        _fields(group, path, ("key", "members"), ("entries",))
        key = _key(group["key"], path+".key")
        members = _strings(group["members"], path+".members")
        items = _strings(group.get("entries", members), path+".entries")
        _check(members and (members == [key] if len(members) == 1 else key not in items),
               path, "empty group or inconsistent group key")
        _check(items and items[0] == members[0] and items[-1] == members[-1] and
               [k for k in items if k in members] == members, path, "inconsistent member order")
        _check(key not in used and not used.intersection(items), path, "repeated group or entry")
        used.update([key, *items])
        if not diagnostic:
            _check(set(items) <= entries.keys(), path, "unknown entry in group")
        index[key] = members
        for member in members:
            index[member] = [member]
            order[member] = len(order)

    seen = set()
    for i, clause in enumerate(data["clauses"]):
        path = f"clauses[{i}]"
        _fields(clause, path, ("name", "references", "premises"), ("unconditional",),
                extensions=diagnostic)
        key = _key(clause["name"], path+".name", clause=True)
        _check(key not in seen, path, f"duplicate clause {key}")
        seen.add(key)
        refs = _strings(clause["references"], path+".references")
        members = _strings(clause["premises"], path+".premises")
        _check(clause.get("unconditional", False) is (not members), path, "invalid unconditional flag")
        missing = set(refs) - index.keys()
        _check(not missing, path, f"no named assumption for {sorted(missing)}")
        expanded = [m for k in refs for m in index[k]]
        _check(expanded == members == sorted(expanded, key=order.__getitem__),
               path, f"{key}: inconsistent references, premises or order")
