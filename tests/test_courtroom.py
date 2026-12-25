"""Unit tests for the courtroom drama engine, scoring, and Judge Personas."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from git_court.courtroom import JUDGES, conduct_trial, list_judges
from git_court.forensics import analyze_repository
from tests.helpers import build_chaotic_repo, commit_file, git


class TestCourtroom(unittest.TestCase):
    def test_all_judge_personas_produce_valid_verdicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_chaotic_repo(Path(tmp))
            forensics = analyze_repository(repo)

            self.assertGreaterEqual(len(list_judges()), 5)
            for judge_id in JUDGES:
                verdict = conduct_trial(forensics, judge_id=judge_id)
                self.assertEqual(verdict.judge_id, judge_id)
                self.assertGreaterEqual(verdict.score, 0)
                self.assertLessEqual(verdict.score, 100)
                self.assertTrue(verdict.case_number.startswith("CASE NO."))
                self.assertGreater(len(verdict.charges), 3)
                self.assertGreater(len(verdict.sentences), 0)
                # Chaotic repo should be heavily penalized
                self.assertLess(verdict.score, 60)

    def test_clean_repo_is_acquitted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "saintly-repo"
            repo.mkdir()
            git(repo, "init", "-b", "main")
            commit_file(
                repo,
                "src/math_ops.py",
                "def add(a: int, b: int) -> int:\n    return a + b\n",
                "Implement typed addition helper in math_ops",
                author="Ada Lovelace",
                email="ada@example.com",
                date="2026-06-10T10:00:00-07:00",
            )
            commit_file(
                repo,
                "tests/test_math_ops.py",
                "assert 1 + 1 == 2\n",
                "Add unit tests covering addition helper edge cases",
                author="Grace Hopper",
                email="grace@example.com",
                date="2026-06-11T11:30:00-07:00",
            )
            forensics = analyze_repository(repo)
            verdict = conduct_trial(forensics, judge_id="gavel")
            self.assertGreaterEqual(verdict.score, 90)
            self.assertIn(verdict.grade, ("S", "A"))
            self.assertIn("ACQUITTED", verdict.verdict_title)


if __name__ == "__main__":
    unittest.main()
