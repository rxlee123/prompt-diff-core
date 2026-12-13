"""A deliberately small, fail-closed contract dialect. SPDX-License-Identifier: MIT"""

import json
import math
import re
from pathlib import Path


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def finite(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite JSON number")
    return number


def parse(text):
    return json.loads(
        text, object_pairs_hook=unique, parse_constant=finite, parse_float=finite
    )


def load(path):
    return parse(Path(path).read_text(encoding="utf-8"))


def records(path):
    file = Path(path)
    if file.suffix.lower() != ".jsonl":
        return [load(file)]
    rows = []
    for i, line in enumerate(file.read_text(encoding="utf-8").split("\n"), 1):
        if line.strip():
            try:
                rows.append(parse(line))
            except ValueError as exc:
                raise ValueError(f"{file}:{i}: {exc}") from exc
    if not rows:
        raise ValueError("empty JSONL")
    return rows


def equal(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return isinstance(a, bool) == isinstance(b, bool) and a == b


def number(v):
    return type(v) is int or (type(v) is float and math.isfinite(v))


TYPES = {
    "number": number,
    "integer": lambda v: number(v) and int(v) == v,
    "string": lambda v: isinstance(v, str),
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}
LIMITS = {
    "string": ("minLength", "maxLength"),
    "array": ("minItems", "maxItems"),
    "integer": ("minimum", "maximum"),
    "number": ("minimum", "maximum"),
}


def check(s):
    if not isinstance(s, dict) or s.get("type") not in tuple(TYPES):
        raise ValueError("each schema needs one supported type")
    kind = s["type"]
    allowed = {"type", "title", "description", "enum"} | set(LIMITS.get(kind, ()))
    if "enum" in s:
        values = s["enum"]
        if (
            not isinstance(values, list)
            or not values
            or any(any(equal(v, w) for w in values[:i]) for i, v in enumerate(values))
        ):
            raise ValueError("expected nonempty unique enum")
    if kind == "object":
        allowed.update(["properties", "required", "additionalProperties"])
        props, req = s.get("properties", {}), s.get("required", [])
        if not isinstance(props, dict) or not isinstance(
            s.get("additionalProperties", False), bool
        ):
            raise ValueError("invalid object schema")
        if (
            not isinstance(req, list)
            or not all(isinstance(k, str) and k in props for k in req)
            or len(set(req)) != len(req)
        ):
            raise ValueError("required must list unique declared keys")
        for child in props.values():
            check(child)
    if kind == "array":
        allowed.add("items")
        check(s.get("items"))
    if kind == "string":
        allowed.add("pattern")
        if not isinstance(s.get("pattern", ""), str):
            raise ValueError("pattern must be a string")
        try:
            re.compile(s.get("pattern", ""))
        except (re.error, OverflowError) as exc:
            raise ValueError("invalid pattern") from exc
    if kind in LIMITS:
        low, high = LIMITS[kind]
        for key in (low, high):
            if key in s and (
                not number(s[key])
                or (
                    kind in ("array", "string")
                    and (type(s[key]) is not int or s[key] < 0)
                )
            ):
                raise ValueError(f"invalid {key}")
        if low in s and high in s and s[low] > s[high]:
            raise ValueError("inverted bounds")
    if extra := s.keys() - allowed:
        raise ValueError(f"unsupported keywords: {sorted(extra)}")


def pointer(path, key):
    return path + "/" + str(key).replace("~", "~0").replace("/", "~1")


def errors(v, s, path="$"):
    kind = s["type"]
    if not TYPES[kind](v):
        yield f"{path}: expected {kind}"
        return
    if "enum" in s and not any(equal(v, x) for x in s["enum"]):
        yield f"{path}: outside enum"
    if kind in LIMITS:
        low, high = LIMITS[kind]
        size = len(v) if kind in ("string", "array") else v
        if low in s and size < s[low]:
            yield f"{path}: below {low}"
        if high in s and size > s[high]:
            yield f"{path}: above {high}"
    if "pattern" in s and not re.search(s["pattern"], v):
        yield f"{path}: pattern mismatch"
    if kind == "array":
        for i, item in enumerate(v):
            yield from errors(item, s["items"], pointer(path, i))
    if kind == "object":
        props = s.get("properties", {})
        for k in s.get("required", []):
            if k not in v:
                yield f"{pointer(path, k)}: required"
        for k in sorted(v):
            if k in props:
                yield from errors(v[k], props[k], pointer(path, k))
            elif not s.get("additionalProperties", False):
                yield f"{pointer(path, k)}: unexpected key"


def validate(value, schema):
    check(schema)
    return list(errors(value, schema))


def summary(schema, path):
    check(schema)
    values = records(path)
    failed = 0
    for i, value in enumerate(values, 1):
        issues = list(errors(value, schema))
        failed += bool(issues)
        for issue in issues:
            print(f"#{i} {issue}")
    print(f"{'FAIL' if failed else 'PASS'}: {len(values) - failed}/{len(values)} valid")
    return int(bool(failed))
