# ChunkSpanGauge

**Measure real coverage, gaps and redundant chunk tokens.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Chunking with overlap can miss content or repeatedly consume context. Sweep half-open intervals, merge their union, and locate uncovered or multiply represented regions.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
chunkspangauge examples/clean.json
chunkspangauge examples/flagged.json --json
```

Or run without installing: `python chunkspangauge.py examples/clean.json`.

## Input contract

length: total document units; chunks: unique id, start, end (integer half-open intervals). Optional max_redundancy_ratio (nonnegative), require_full (boolean). See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from chunkspangauge import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
document_units: 100
covered_units: 100
gap_units: 0
extra_units: 20
redundancy_ratio: 0.2
peak_depth: 2
exit: 0
```
### Flagged fixture

```text
document_units: 100
covered_units: 50
gap_units: 50
extra_units: 20
redundancy_ratio: 0.4
peak_depth: 2
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Offsets must use a consistent unit. It measures geometry, not textual relevance.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
