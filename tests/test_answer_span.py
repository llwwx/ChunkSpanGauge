"""Regressions for answer span."""

import json
import unittest
from pathlib import Path

from chunkspangauge import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="answer_span"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class AnswerSpanTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("answer_span.report"))
        self.assertEqual(data, example())

    def test_partial_union_versus_seam(self):
        result = analyze(example(), ROOT)
        self.assertEqual(result["summary"]["gap_units"], 0)
        self.assertEqual(result["summary"]["spans_without_chunk"], 1)
        self.assertEqual(result["details"]["required_spans"][1]["status"], "split")
        data = dict(
            example("flagged"), required_spans=example()["required_spans"], require_full=False
        )
        self.assertEqual(analyze(data, ROOT)["details"]["required_spans"][1]["status"], "gap")

    def test_half_open_gap_boundaries_and_ties(self):
        data = {
            "length": 20,
            "chunks": [{"id": i, "start": 2, "end": 8} for i in ["z", "a"]],
            "required_spans": [{"id": "s", "start": 2, "end": 8}],
            "require_full": False,
        }
        result = analyze(data, ROOT)
        self.assertEqual(result["details"]["required_spans"][0]["chunk"], "a")
        self.assertTrue(result["ok"])
        self.assertEqual(result, analyze(dict(data, chunks=data["chunks"][::-1]), ROOT))

    def test_scale_and_empty_collection(self):
        data = {
            "length": 10**12,
            "chunks": [],
            "required_spans": [{"id": "x", "start": 0, "end": 10**12}],
        }
        result = analyze(data, ROOT)
        self.assertEqual(result["details"]["required_spans"][0]["status"], "gap")
        data["chunks"] = data["required_spans"]
        self.assertTrue(analyze(data, ROOT)["ok"])

    def test_invalid_spans(self):
        item = example()["required_spans"][0]
        for bad in (
            [item, item],
            [dict(item, end=101)],
            [dict(item, start=True)],
            [dict(item, end=35)],
            {},
        ):
            with self.assertRaises(ValueError):
                analyze(dict(example(), required_spans=bad), ROOT)
