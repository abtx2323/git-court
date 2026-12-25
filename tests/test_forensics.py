"""Unit tests for the git-court forensic analysis engine."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from git_court.forensics import GitCourtError, analyze_diff, analyze_repository
from tests.helpers import build_chaotic_repo, commit_file, git


class TestForensics(unittest.TestCase):
    def test_chaotic_repo_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_chaotic_repo(Path(tmp))
            report = analyze_repository(repo)

            self.assertEqual(report.repo_name, "chaos-app")
            self.assertEqual(report.total_commits_analyzed, 9)
            self.assertGreaterEqual(len(report.night_commits), 3)
            self.assertGreaterEqual(len(report.friday_commits), 4)
            self.assertGreaterEqual(len(report.low_effort_commits), 3)
            self.assertGreaterEqual(len(report.rage_commits), 1)
            self.assertGreaterEqual(len(report.revert_commits), 2)
            self.assertGreaterEqual(len(report.panic_spirals), 1)
            self.assertEqual(report.bus_factor, 1)
            self.assertTrue(any(f.path == "src/billing.py" for f in report.most_wanted_files))
            self.assertTrue(any(f.path == "src/billing.py" for f in report.monopoly_files))
            # Ancient 2021 TODO/FIXME excavated
            self.assertGreaterEqual(len(report.ancient_artifacts), 2)
            self.assertGreaterEqual(report.ancient_artifacts[0].age_days, 365)

    def test_anonymize_scrubs_real_identities(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_chaotic_repo(Path(tmp))
            report = analyze_repository(repo, anonymize=True)

            serialized = str(report.to_dict())
            self.assertNotIn("Alice Chaos", serialized)
            self.assertNotIn("alice@example.com", serialized)
            self.assertNotIn("Bob Calm", serialized)
            self.assertNotIn("bob@example.com", serialized)
            self.assertIn("Suspect #", serialized)

    def test_diff_prosecution_detects_contraband_and_redacts_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_chaotic_repo(Path(tmp))
            git(repo, "checkout", "-b", "feat/risky")
            fake_aws_key = "AKIA" + "IOSFODNN7EXAMPLE"
            commit_file(
                repo,
                "src/feature.js",
                f'const k = "{fake_aws_key}";\n'
                "console.log('debugging prod');\n"
                "// eslint-disable-next-line\n"
                "// TODO: clean this up someday\n",
                "Add risky feature",
                author="Alice Chaos",
                email="alice@example.com",
                date="2026-06-25T15:00:00-07:00",
            )

            diff_rep = analyze_diff(repo, base_ref="main", head_ref="HEAD")
            codes = {f.code for f in diff_rep.findings}
            self.assertIn("PR-001", codes)  # secret detected
            self.assertIn("PR-101", codes)  # console.log
            self.assertIn("PR-102", codes)  # eslint-disable
            self.assertIn("PR-103", codes)  # fresh TODO
            self.assertIn("PR-202", codes)  # missing tests

            # Ensure actual secret value is NEVER leaked in findings
            for finding in diff_rep.findings:
                self.assertNotIn(fake_aws_key, finding.snippet)
                self.assertNotIn(fake_aws_key, finding.message)

    def test_empty_repo_handled_gracefully(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "empty-repo"
            repo.mkdir()
            git(repo, "init", "-b", "main")
            report = analyze_repository(repo)
            self.assertEqual(report.total_commits_analyzed, 0)
            self.assertEqual(report.bus_factor, 0)
            self.assertEqual(report.suspects, [])

    def test_non_git_directory_raises_git_court_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(GitCourtError):
                analyze_repository(Path(tmp))


if __name__ == "__main__":
    unittest.main()
