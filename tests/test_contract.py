import pytest
from prompt_diff_core import validate
from prompt_diff_core.contract import parse, records, summary


@pytest.mark.parametrize(
    "kind,good,bad",
    [
        ("integer", 1, True),
        ("integer", 2.0, 1.5),
        ("number", -3, False),
        ("number", 0.1, "3"),
        ("boolean", True, 1),
        ("boolean", False, None),
        ("null", None, ""),
        ("object", {}, []),
        ("string", "", None),
        ("string", "ü", 3),
    ],
)
def test_types(kind, good, bad):
    assert not validate(good, {"type": kind})
    assert validate(bad, {"type": kind})


@pytest.mark.parametrize(
    "schema,good,bad",
    [
        ({"type": "string", "minLength": 2}, "éa", "é"),
        ({"type": "string", "maxLength": 2}, "ab", "abc"),
        ({"type": "integer", "minimum": 0}, 0, -1),
        ({"type": "number", "maximum": 0.5}, 0.5, 0.501),
        ({"type": "integer", "enum": [1, 2]}, 2, 3),
        ({"type": "boolean", "enum": [True, 0]}, True, False),
        ({"type": "string", "pattern": "^AB"}, "AB1", "1AB"),
        ({"type": "string", "pattern": "xyz"}, "axyzb", "xy"),
        ({"type": "array", "items": {"type": "integer"}}, [1], [True]),
        ({"type": "array", "items": {"type": "string"}, "minItems": 1}, ["a"], []),
        ({"type": "array", "items": {"type": "null"}, "maxItems": 1}, [], [None, None]),
        ({"type": "object"}, {}, {"foo": 1}),
        (
            {
                "type": "object",
                "required": ["x"],
                "properties": {"x": {"type": "null"}},
            },
            {"x": None},
            {},
        ),
        ({"type": "object", "additionalProperties": True}, {"a": 1}, 1),
        (
            {"type": "object", "additionalProperties": True, "enum": [{"a": 1}]},
            {"a": 1},
            {"a": True},
        ),
    ],
)
def test_rules(schema, good, bad):
    assert validate(good, schema) == []
    assert len(validate(bad, schema)) == 1


@pytest.mark.parametrize(
    "schema",
    [
        {},
        [],
        {"type": "money"},
        {"type": ["integer"]},
        {"type": "string", "pattern": "["},
        {"type": "number", "minimum": True},
        {"type": "string", "maxLength": -1},
        {"type": "string", "enum": []},
        {"type": "number", "enum": [1, 1.0]},
        {"type": "array"},
        {"type": "array", "items": False},
        {"type": "object", "required": ["a"]},
        {"type": "object", "additionalProperties": {}},
        {"type": "integer", "maximum": 1, "minimum": 2},
        {"type": "integer", "pattern": "abc"},
        {"type": "string", "format": "date"},
        {"type": "object", "properties": {"bad": {}}},
    ],
)
def test_invalid_contract(schema):
    with pytest.raises(ValueError):
        validate(None, schema)


@pytest.mark.parametrize(
    "raw", ["NaN", "1e400", "-Infinity", '{"x":1,"x":2}', "[1,]", "true false"]
)
def test_invalid_json(raw):
    with pytest.raises(ValueError):
        parse(raw)


def test_nested_path():
    s = {
        "type": "array",
        "items": {"type": "object", "properties": {"a/b~": {"type": "boolean"}}},
    }
    assert validate([{"a/b~": 0}], s) == ["$/0/a~1b~0: expected boolean"]


def test_json_array(tmp_path):
    p = tmp_path / "out.json"
    p.write_text("[1,2]")
    assert records(p) == [[1, 2]]


def test_jsonl(tmp_path, capsys):
    p = tmp_path / "out.jsonl"
    p.write_text("1\n\nfalse\n")
    assert summary({"type": "number"}, p) == 1
    assert "FAIL: 1/2 valid" in capsys.readouterr().out


@pytest.mark.parametrize("raw", ["", "  \n", "{}\n{"])
def test_bad_stream(tmp_path, raw):
    p = tmp_path / "out.jsonl"
    p.write_text(raw)
    with pytest.raises(ValueError):
        records(p)
