"""Unit tests for CLI commands, Terminal, Markdown, JSON, HTML dossier, and mugshots."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from git_court.cli import main
from git_court.courtroom import conduct_trial
from git_court.dossier import render_dossier_html
from git_court.forensics import analyze_repository
from git_court.markdown_report import render_trial_markdown
from git_court.mugshots import render_ascii_mugshot, render_svg_mugshot
from git_court.terminal import render_trial_terminal
from tests.helpers import build_chaotic_repo


class TestRenderersAndCLI(unittest.TestCase):
    def test_renderers_and_mugshots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_chaotic_repo(Path(tmp))
            forensics = analyze_repository(repo)
            verdict = conduct_trial(forensics, judge_id="chaos")

            term = render_trial_terminal(verdict, no_color=True)
            self.assertIn("SUPREME", term.upper().replace(" ", ""))
            self.assertIn("FORMAL INDICTMENT", term)
            self.assertIn("SENTENCING ORDERS", term)

            md = render_trial_markdown(verdict)
            self.assertIn("<!-- git-court-verdict -->", md)
            self.assertIn("# ⚖️ GIT-COURT VERDICT:", md)
            self.assertIn("Most Wanted Files", md)

            html_doc = render_dossier_html(verdict)
            self.assertIn("<!DOCTYPE html>", html_doc)
            self.assertIn('meta name="color-scheme"', html_doc)
            self.assertIn('id="most-wanted-table"', html_doc)
            self.assertIn('<dialog id="evidence-dialog"', html_doc)
            self.assertIn("Judge Chaos-9000", html_doc)

            # Mugshots deterministic & valid
            self.assertGreater(len(forensics.suspects), 0)
            s = forensics.suspects[0]
            ascii_lines = render_ascii_mugshot(s)
            self.assertEqual(ascii_lines, render_ascii_mugshot(s))
            self.assertGreaterEqual(len(ascii_lines), 8)
            svg = render_svg_mugshot(s)
            self.assertIn("<svg", svg)
            self.assertIn(s.suspect_id, svg)

    def test_cli_subcommands_and_exit_gates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_chaotic_repo(Path(tmp))

            # judges list
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["judges"])
            self.assertEqual(code, 0)
            self.assertIn("gavel", buf.getvalue())
            self.assertIn("shakespeare", buf.getvalue())

            # json output
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["trial", str(repo), "--format", "json"])
            self.assertEqual(code, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["repo_name"], "chaos-app")

            # dossier HTML generation
            out_html = Path(tmp) / "out.html"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["dossier", str(repo), "-o", str(out_html)])
            self.assertEqual(code, 0)
            self.assertTrue(out_html.is_file())
            self.assertIn("<!DOCTYPE html>", out_html.read_text(encoding="utf-8"))

            # mugshots & archaeology subcommands
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(main(["mugshots", str(repo), "--no-color"]), 0)
            self.assertIn("BOOKING GALLERY", buf.getvalue())

            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(main(["archaeology", str(repo), "--no-color"]), 0)
            self.assertIn("ARCHAEOLOGY MUSEUM", buf.getvalue())

            # --fail-under gate triggers exit code 2
            buf_out, buf_err = io.StringIO(), io.StringIO()
            with redirect_stdout(buf_out), redirect_stderr(buf_err):
                code = main(["trial", str(repo), "--fail-under", "99", "--no-color"])
            self.assertEqual(code, 2)
            self.assertIn("SENTENCE ENFORCED", buf_err.getvalue())

            # --strict gate triggers exit code 2 on FELONY
            buf_out, buf_err = io.StringIO(), io.StringIO()
            with redirect_stdout(buf_out), redirect_stderr(buf_err):
                code = main(["trial", str(repo), "--strict", "--no-color"])
            self.assertEqual(code, 2)
            self.assertIn("STRICT MODE VIOLATION", buf_err.getvalue())


if __name__ == "__main__":
    unittest.main()
