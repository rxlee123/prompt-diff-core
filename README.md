# prompt-diff-core

[![CI](https://github.com/rxlee123/prompt-diff-core/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/rxlee123/prompt-diff-core/actions/workflows/ci.yml)

Check saved model outputs locally with Python 3.12+, no runtime dependencies or network calls. MIT licensed. From this checkout:

```sh
printf '%s\n' '{"type":"object","properties":{"priority":{"type":"integer","minimum":1}},"required":["priority"],"additionalProperties":false}' > schema.json
printf '%s\n' '{"priority":1}' '{"priority":0}' > samples.jsonl
python -m prompt_diff_core schema.json samples.jsonl  # FAIL: 1/2 valid, exit 1
# Optional console installation in an active virtual environment:
python -m pip install .
prompt-diff-core schema.json samples.jsonl
```

`from prompt_diff_core import validate` then `validate(value, schema)` with decoded JSON returns a list of violations (empty is success); malformed contracts raise ValueError. Test with `python -m pip install pytest && python -m pytest -q`.

## Contract reference
This is a strict **subset**, not a complete JSON Schema implementation. Use trusted contracts; Python regexes have no time limit. Every node needs one `type`: object, array, string, number, integer, boolean or null. Optional `enum` uses structural JSON equality (booleans distinct from numbers). `title` and `description` are ignored. Unknown keywords such as `$ref`, `format`, `oneOf` or `$schema` are errors, not silent passes.

- Object: `properties`, `required` (declared names only), boolean `additionalProperties` (**defaults false**, unlike standard JSON Schema).
- Array: one mandatory `items` schema; optional `minItems` / `maxItems`.
- String: `pattern` (Python re.search; anchor for whole strings), `minLength` / `maxLength` in code points.
- Numbers: inclusive `minimum` / `maximum`; integral floats count as integers. Uses Python floats, not exact decimal arithmetic.

UTF-8 `.jsonl` means one value per nonblank line; other extensions mean one JSON value, even an array. Duplicate JSON keys, nonfinite numbers and empty streams are errors. Diagnostics start at `$` with slash paths (`~0` for tilde, `~1` for slash). Inputs must fit in memory. Exit 0 pass, 1 violations, 2 usage, file or input errors.

## Engineering Guide

[Catch structured-output regressions across prompt versions in CI](docs/guides/prompt-diff-structured-output-ci.md) · [Run the example](https://gist.github.com/rxlee123/24abad096a56dc90cf65575911dace48)

[RannyX tools](https://rxlee123.github.io/) · [5-in-1 Suite — $39](https://rxlee3.gumroad.com/l/qklfjg)

To catch changed answers even when both outputs pass validation, compare saved runs by case ID with the [PromptDiff Pro Kit — $19](https://rxlee3.gumroad.com/l/xeobr). The [7-in-1 All-Access Suite — $49](https://rxlee3.gumroad.com/l/memccg) includes PromptDiff, AgentTrace and the five original kits.

## Try it without installing anything

Check a schema for unsupported keywords with the [Structured Output Schema Checker](https://rxlee123.github.io/tools/structured-output-schema-checker.html) or run [`json_schema_compat_lint.py`](https://gist.github.com/rxlee123/b2b9a0dd19c0bb231c006f6e4efb915e) locally.

Compare two prompts and spot missing variables in the free offline [LLM Prompt Diff & Regression Checker](https://rxlee123.github.io/tools/prompt-diff-checker.html).

Use [`prompt-diff-mcp-server`](https://github.com/rxlee123/prompt-diff-mcp-server) in your MCP client. [Official MCP Registry](https://registry.modelcontextprotocol.io/) ID: `io.github.rxlee123/prompt-diff-mcp-server`.

Try the same checks in your browser with the free [Prompt & JSON Schema Diff Sandbox](https://rxlee123.github.io/tools/prompt-diff-sandbox.html) page — no install, no upload, no account. It loads a local fixture you can edit and copies a ready-to-paste CI gate when you are done.

[Free browser tool](https://rxlee123.github.io/tools/prompt-diff-sandbox.html) · [All free tools](https://rxlee123.github.io/tools/) · [Fixed-scope RannyX Engineering Studio services](https://rxlee123.github.io/#services)
