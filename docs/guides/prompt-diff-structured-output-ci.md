# Catch structured-output regressions across prompt versions in CI

A prompt edit that improves tone can also break the JSON your code parses. The field renamed to title case, the number that comes back as a string, the helpful extra key: each passes a quick manual look and fails in production. This guide shows how to save model outputs for a fixed set of inputs, check them against a strict contract with [prompt-diff-core](https://github.com/rxlee123/prompt-diff-core), and fail CI only when the new prompt makes a case worse. The [companion script](https://gist.github.com/rxlee123/24abad096a56dc90cf65575911dace48) runs the example on Python 3.12 with no model calls.

## Write the contract your code depends on

```json
{
  "type": "object",
  "properties": {
    "intent": {"type": "string", "enum": ["refund", "shipping", "other"]},
    "priority": {"type": "integer", "minimum": 1, "maximum": 3},
    "summary": {"type": "string", "minLength": 1, "maxLength": 120}
  },
  "required": ["intent", "priority", "summary"]
}
```

prompt-diff-core supports a strict subset of JSON Schema and fails closed. `additionalProperties` defaults to false, so an unexpected key is a violation. Unsupported keywords such as `$ref` or `format` raise an error instead of passing silently. That is what you want for a parser contract.

## Save outputs from both prompt versions

Run the same inputs through the current prompt and the candidate prompt and save one JSON object per line, in the same order: `baseline.jsonl` and `candidate.jsonl`. Pin the model version and temperature for both runs so the prompt is the only change. Commit the files, or produce them in a job step that runs before the gate.

## Check one file

```sh
python3.12 -m pip install "git+https://github.com/rxlee123/prompt-diff-core@v0.1.0"
python3.12 -m prompt_diff_core schema.json candidate.jsonl
```

```text
#2 $/intent: outside enum
#2 $/priority: expected integer
#3 $/confidence: unexpected key
FAIL: 1/3 valid
```

The exit code is 0 on pass, 1 on violations and 2 on bad input, so this works as a CI step as is.

## Gate on regressions, not absolute failures

Older prompts often have known failing cases. Blocking every PR on those trains people to ignore the check. The companion script compares case by case and fails only on cases that were valid in the baseline and invalid in the candidate:

```text
case 2: REGRESSION
  $/intent: outside enum
  $/priority: expected integer
case 3: REGRESSION
  $/confidence: unexpected key
baseline 3/3 valid, candidate 1/3 valid, 2 regressed, 0 fixed
FAIL
```

```yaml
- uses: actions/setup-python@v5
  with:
    python-version: '3.12'
- run: python -m pip install "git+https://github.com/rxlee123/prompt-diff-core@v0.1.0"
- run: python structured_output_gate.py schema.json evals/baseline.jsonl evals/candidate.jsonl
```

Cases the candidate fixes are reported too. After merging, promote `candidate.jsonl` to the new baseline.

## Limits

Schema checks catch shape, type, enum and range drift. They do not judge whether the summary is correct. Pair this gate with a task-level eval for content. Sampled outputs vary between runs, so use enough cases and fixed sampling settings before reading one regression as a trend. Python regexes in `pattern` have no time limit, so use trusted contracts only.

**Disclosure.** We maintain this free MIT project and sell the [$39 Complete Suite Bundle](https://rxlee3.gumroad.com/l/qklfjg). Nothing in this guide requires a purchase. [Browse the free tools](https://rxlee123.github.io/). Written with AI assistance.
