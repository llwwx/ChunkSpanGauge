"""Measure real coverage, gaps and redundant chunk tokens."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "ChunkSpanGauge"
TAGLINE = "Measure real coverage, gaps and redundant chunk tokens."


def _ranges(data, key, length):
    seen = set()
    for item in rows(data, key):
        name = item["id"]
        start = integer(item["start"], 0, length)
        end = integer(item["end"], 0, length)
        if not isinstance(name, str) or not name or name in seen or end <= start:
            raise ValueError(f"invalid {key} range or ID")
        seen.add(name)
        yield start, end, name


def _span_witnesses(spans, chunks, gaps):
    """One sweep over sorted starts, keeping the farthest reachable endpoint."""
    from bisect import bisect_right

    stop_points = [stop for _, stop in gaps]
    index = 0
    farthest = -1
    witness = None
    for start, end, name in sorted(spans):
        while index < len(chunks) and chunks[index][0] <= start:
            _, right, chunk_id = chunks[index]
            if right > farthest:
                farthest, witness = right, chunk_id
            index += 1
        if farthest >= end:
            yield {"id": name, "status": "contained", "chunk": witness}
        else:
            pos = bisect_right(stop_points, start)
            missing = pos < len(gaps) and gaps[pos][0] < end
            yield {"id": name, "status": "gap" if missing else "split", "chunk": None}


def analyze(data, base_dir):
    length = integer(data["length"], 1, 10**12)
    events = {0: 0, length: 0}
    chunks = list(_ranges(data, "chunks", length))
    total = 0
    for a, b, _ in chunks:
        events[a] = events.get(a, 0) + 1
        events[b] = events.get(b, 0) - 1
        total += b - a
    covered = 0
    depth = 0
    prev = 0
    gaps = []
    overlap = []
    peak = 0
    for t, delta in sorted(events.items()):
        if t > prev:
            if depth == 0:
                gaps.append([prev, t])
            else:
                covered += t - prev
                if depth > 1:
                    overlap.append({"start": prev, "end": t, "depth": depth})
            peak = max(peak, depth)
        depth += delta
        prev = t
    ratio = (total - covered) / covered if covered else 0.0
    limit = num(data.get("max_redundancy_ratio", 1))
    full = data.get("require_full", True)
    if limit < 0 or not isinstance(full, bool):
        raise ValueError("invalid policy")
    result = report(
        (not full or covered == length) and ratio <= limit,
        {
            "document_units": length,
            "covered_units": covered,
            "gap_units": length - covered,
            "extra_units": total - covered,
            "redundancy_ratio": round(ratio, 6),
            "peak_depth": peak,
        },
        {"gaps": gaps, "overlap_segments": overlap},
    )

    if "required_spans" in data:
        spans = _ranges(data, "required_spans", length)
        items = list(_span_witnesses(spans, sorted(chunks), gaps))
        missed = sum(row["chunk"] is None for row in items)
        result["details"]["required_spans"] = items
        result["summary"]["spans_without_chunk"] = missed
        result["ok"] = result["ok"] and not missed
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
