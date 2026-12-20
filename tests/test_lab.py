"""Test the CLI from a different directory, using only public fixtures."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]


class FilmDesk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "predictions.jsonl"

    def lab(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, str(BASE / "lab/desk.py"), *args],
            cwd=self.path.parent, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_public_cases_and_baseline(self):
        rows = (BASE / "lab/cases.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(json.loads(row).get("kind", "retrieval") == "retrieval"
                            for row in rows))
        result = self.lab("eval", "--mode", "plain", status=1)
        self.assertIn("7/12 cases passed", result)
        ids = {line.split()[1].rstrip(":") for line in result.splitlines() if line.startswith("FAIL ")}
        self.assertEqual(ids, {"last-show", "pier-screen", "which-desk", "before-print", "pier-cards"})

    def test_date_boundary(self):
        for day, edition, deadline in [("2025-02-28", "winter", "18:00"),
                                       ("2025-03-01", "spring", "20:00")]:
            result = self.lab("ask", "When is the Moonbeam due back?", "--desk", "Loft",
                              "--topic", "moonbeam-return", "--on", day)
            self.assertIn("loft-" + edition, result)
            self.assertIn(deadline, result)

    def test_replay_and_tamper(self):
        self.assertIn("12/12 cases passed", self.lab("eval", "--save", self.path))
        self.assertIn("12/12 cases passed", self.lab("grade", self.path))
        rows = [json.loads(r) for r in self.path.read_text(encoding="utf-8").splitlines()]
        by_id = {r["id"]: r for r in rows}
        self.assertEqual(by_id["which-desk"]["action"], "clarify")
        self.assertEqual(by_id["rain-check"]["action"], "abstain")
        self.assertEqual(by_id["pier-cards"]["citation"]["doc"], "pier")
        by_id["last-show"]["citation"]["sha256"] = "0" * 64
        by_id["slate-label"]["citation"]["start"] += 1
        self.path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        result = self.lab("grade", self.path, status=1)
        self.assertIn("source digest mismatch", result)
        self.assertIn("span does not replay", result)
        self.assertIn("10/12 cases passed", result)

    def test_duplicate_rows_fail(self):
        self.lab("eval", "--save", self.path)
        data = self.path.read_text(encoding="utf-8")
        self.path.write_text(data + data, encoding="utf-8")
        self.assertIn("repeats id", self.lab("grade", self.path, status=1))
