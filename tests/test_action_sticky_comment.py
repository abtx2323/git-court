"""Regression tests for the action's sticky PR verdict comment step."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKER = "<!-- git-court-verdict -->"
BOT = "github-actions[bot]"


def extract_comment_script():
    """Extract the sticky-comment step's script from action.yml without PyYAML."""
    lines = (ROOT / "action.yml").read_text(encoding="utf-8").splitlines()
    start = next(
        i for i, line in enumerate(lines)
        if line.strip() == "- name: Post sticky verdict comment on Pull Request"
    )
    for i in range(start + 1, len(lines)):
        if lines[i].strip() == "run: |":
            indent = len(lines[i]) - len(lines[i].lstrip())
            body = []
            for line in lines[i + 1:]:
                if line.strip() and len(line) - len(line.lstrip()) <= indent:
                    break
                body.append(line)
            return textwrap.dedent("\n".join(body)) + "\n"
    raise AssertionError("sticky comment step has no run script")


# Fake gh: serves paginated comment lists and records every write.
FAKE_GH = r'''
import json
import os
import subprocess
import sys

args = sys.argv[1:]
state_path = os.environ["FAKE_GH_STATE"]
with open(state_path, encoding="utf-8") as f:
    state = json.load(f)

method = "GET"
endpoint = None
expr = None
paginate = False
slurp = False
fields = []
i = 1 if args and args[0] == "api" else 0
while i < len(args):
    a = args[i]
    if a in ("-X", "--method"):
        i += 1
        method = args[i]
    elif a in ("--jq", "-q"):
        i += 1
        expr = args[i]
    elif a.startswith("--jq="):
        expr = a.split("=", 1)[1]
    elif a in ("-F", "-f", "--field", "--raw-field"):
        i += 1
        fields.append(args[i])
    elif a == "--paginate":
        paginate = True
    elif a == "--slurp":
        slurp = True
    elif not a.startswith("-") and endpoint is None:
        endpoint = a
    i += 1

with open(os.environ["FAKE_GH_LOG"], "a", encoding="utf-8") as f:
    f.write(json.dumps({
        "method": method, "endpoint": endpoint, "paginate": paginate,
        "fields": fields, "args": args,
    }) + "\n")

if method == "GET":
    pages = state["pages"] if paginate else state["pages"][:1]
    if slurp:
        pages = [pages]
    for page in pages:
        data = json.dumps(page)
        if expr is None:
            sys.stdout.write(data + "\n")
        else:
            # gh applies --jq separately to each page.
            proc = subprocess.run(["jq", "-r", expr], input=data, stdout=subprocess.PIPE, universal_newlines=True)
            sys.stdout.write(proc.stdout)
            if proc.returncode:
                sys.exit(proc.returncode)
elif method == "PATCH":
    if state.get("patch_fails") or endpoint != "repos/owner/repo/issues/comments/222":
        sys.stderr.write("HTTP 403: unable to edit comment\n")
        sys.exit(1)
    print("{}")
elif method == "POST":
    print("{}")
else:
    sys.exit(2)
'''


def comment(cid, login, body):
    return {"id": cid, "user": {"login": login} if login else None, "body": body}


@unittest.skipUnless(
    os.name == "posix" and shutil.which("bash") and shutil.which("jq"),
    "requires bash and jq",
)
class TestActionStickyComment(unittest.TestCase):
    def run_step(self, pages, patch_fails=False):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bindir = tmp / "bin"
            bindir.mkdir()
            gh = bindir / "gh"
            gh.write_text("#!" + sys.executable + "\n" + FAKE_GH, encoding="utf-8")
            gh.chmod(0o755)
            state = tmp / "state.json"
            state.write_text(json.dumps({"pages": pages, "patch_fails": patch_fails}), encoding="utf-8")
            log = tmp / "calls.jsonl"
            log.write_text("", encoding="utf-8")
            report = tmp / "verdict.md"
            report.write_text(MARKER + "\n# verdict\n", encoding="utf-8")
            script = tmp / "step.sh"
            script.write_text(extract_comment_script(), encoding="utf-8")
            env = os.environ.copy()
            env.update({
                "PATH": str(bindir) + os.pathsep + env.get("PATH", ""),
                "FAKE_GH_STATE": str(state),
                "FAKE_GH_LOG": str(log),
                "PR_NUMBER": "7",
                "REPO": "owner/repo",
                "REPORT_MD": str(report),
            })
            proc = subprocess.run(
                ["bash", str(script)], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                universal_newlines=True, timeout=30,
            )
            calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line]
            return proc, calls

    def pages(self):
        return [
            [
                comment(111, "some-user", MARKER + "\nspoofed comment"),
                comment(112, BOT, "Earlier notes\n" + MARKER + " is not at the start"),
            ],
            [
                comment(222, BOT, MARKER + "\nprevious verdict"),
            ],
        ]

    def writes(self, calls):
        return [(c["method"], c["endpoint"]) for c in calls if c["method"] != "GET"]

    def test_edits_only_bot_comment_found_on_later_page(self):
        proc, calls = self.run_step(self.pages())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(
            self.writes(calls),
            [("PATCH", "repos/owner/repo/issues/comments/222")],
        )
        lookups = [c for c in calls if c["method"] == "GET"]
        self.assertEqual(len(lookups), 1)
        self.assertTrue(lookups[0]["paginate"], "comment lookup must use --paginate")

    def test_posts_new_comment_when_only_untrusted_markers_exist(self):
        proc, calls = self.run_step(self.pages()[:1])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(
            self.writes(calls),
            [("POST", "repos/owner/repo/issues/7/comments")],
        )

    def test_uses_first_bot_comment_across_pages(self):
        pages = self.pages()
        pages.append([comment(333, BOT, MARKER + "\nduplicate verdict")])
        proc, calls = self.run_step(pages)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(
            self.writes(calls),
            [("PATCH", "repos/owner/repo/issues/comments/222")],
        )

    def test_falls_back_to_post_when_patch_fails(self):
        pages = [[comment(222, BOT, MARKER + "\nprevious verdict")]]
        proc, calls = self.run_step(pages, patch_fails=True)
        self.assertEqual(
            self.writes(calls),
            [
                ("PATCH", "repos/owner/repo/issues/comments/222"),
                ("POST", "repos/owner/repo/issues/7/comments"),
            ],
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_posts_new_comment_when_there_are_no_comments(self):
        proc, calls = self.run_step([[]])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(
            self.writes(calls),
            [("POST", "repos/owner/repo/issues/7/comments")],
        )


if __name__ == "__main__":
    unittest.main()
