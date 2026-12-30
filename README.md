<div align="center">

<img src="assets/banner.svg" alt="ChunkSpanGauge · Claim [35,65) extends beyond both overlapping chunks" width="100%">

**Check whether any one retrieval chunk contains a required claim, even when the whole document is covered.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/ChunkSpanGauge/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

A retriever can return only the beginning or end of a claim even when every token is indexed. Mark **the span that must travel together**.

## One minute · Can a retriever return the whole answer?

Chunks [0,60) and [40,100) cover every token. The claim [35,65) still crosses a seam. Declare it in `required_spans` to catch a failure that total coverage cannot show.

Run from the checkout with Python 3.11+. No install needed.

```bash
python chunkspangauge.py examples/answer_span.json --json
```

[Input](examples/answer_span.json) · [Full report](examples/answer_span.report.json) · Exit `1` · `details.required_spans`

```json
[
  {
    "id": "source",
    "status": "contained",
    "chunk": "a"
  },
  {
    "id": "claim",
    "status": "split",
    "chunk": null
  }
]
```

Use unique string IDs and half-open `start` and `end` offsets in the document unit system. Each span needs one containing chunk, even with `require_full:false`. `split` means the union covers it. `gap` means units are missing. A sweep selects a witness with the farthest end, breaking ties by earliest start then ID. It checks coordinates only, without tokenizing text.

<img src="assets/demo.svg" alt="answer_span.json · ChunkSpanGauge terminal output and exit 1" width="100%">

## Why ChunkSpanGauge?

- A final chunk stops early.
- Overlap inflates the indexed length.
- Touching spans are counted twice.

<img src="assets/concept.svg" alt="Claim [35,65) extends beyond both overlapping chunks" width="100%">

Chunk `a` misses the last five units. Chunk `b` misses the first five. The shorter `source` span fits in `a`, so it needs no change.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python chunkspangauge.py examples/clean.json
python -m pip install .
chunkspangauge examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
chunkspangauge examples/flagged.json
```

## How it works

Sweep sorted endpoints to find gaps, overlapping intervals and peak coverage depth. Redundancy is the sum of chunk lengths minus the covered union length, divided by that union length. With zero coverage the ratio is 0, and the full-coverage check still fails if enabled.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from chunkspangauge import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["max_redundancy_ratio"] = 0.1
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "document_units": 100,
  "covered_units": 100,
  "gap_units": 0,
  "extra_units": 20,
  "redundancy_ratio": 0.2,
  "peak_depth": 2
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
chunkspangauge examples/clean.json --json > report.json
```

## Input and output

Set integer `length` from 1 to 10¹². Each item in `chunks` needs a unique nonempty string `id` and integer offsets for `[start, end)` with `0 ≤ start < end ≤ length`. Boolean `require_full` defaults to `true` and nonnegative `max_redundancy_ratio` defaults to 1.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `length` | `100` | `100` |
| `chunks` | array (2) | array (2) |
| `max_redundancy_ratio` | `0.25` | `0.25` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `document_units` | `100` | `100` |
| `covered_units` | `100` | `50` |
| `gap_units` | `0` | `50` |
| `extra_units` | `20` | `20` |
| `redundancy_ratio` | `0.2` | `0.4` |
| `peak_depth` | `2` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
chunkspangauge [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Use one unit for every offset, span and document length. A byte offset and a token offset cannot be compared directly. Coverage alone says nothing about the relevance of the text.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
