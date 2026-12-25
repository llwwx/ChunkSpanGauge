import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from chunkspangauge import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "chunkspangauge",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "chunkspangauge", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_overlap(self):
        r = analyze(GOOD, ROOT)
        self.assertEqual(r["summary"]["extra_units"], 20)

    def test_gap(self):
        self.assertEqual(analyze(BAD, ROOT)["details"]["gaps"], [[50, 100]])

    def test_bad_span(self):
        with self.assertRaises(ValueError):
            analyze({"length": 9, "chunks": [{"id": "a", "start": 0, "end": 10}]}, ROOT)

    def test_random_against_discrete_coverage(self):
        import random

        rng = random.Random(14)
        for _ in range(40):
            intervals = [sorted(rng.sample(range(21), 2)) for _ in range(6)]
            counts = [sum(a <= i < b for a, b in intervals) for i in range(20)]
            chunks = [{"id": str(i), "start": a, "end": b} for i, (a, b) in enumerate(intervals)]
            r = analyze({"length": 20, "chunks": chunks}, ROOT)
            self.assertEqual(r["summary"]["covered_units"], sum(c > 0 for c in counts))
            self.assertEqual(r["summary"]["extra_units"], sum(max(0, c - 1) for c in counts))
