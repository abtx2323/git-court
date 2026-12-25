"""Test helpers for synthesizing realistic chaotic Git repositories."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Dict, Optional


def git(repo: Path, *args: str, env_extra: Optional[Dict[str, str]] = None) -> str:
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "Alice Chaos")
    env.setdefault("GIT_AUTHOR_EMAIL", "alice@example.com")
    env.setdefault("GIT_COMMITTER_NAME", env["GIT_AUTHOR_NAME"])
    env.setdefault("GIT_COMMITTER_EMAIL", env["GIT_AUTHOR_EMAIL"])
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    return proc.stdout.strip()


def commit_file(
    repo: Path,
    rel_path: str,
    content: str,
    message: str,
    *,
    author: str = "Alice Chaos",
    email: str = "alice@example.com",
    date: str = "2026-06-15T14:00:00-07:00",
) -> None:
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    git(repo, "add", rel_path)
    git(
        repo,
        "commit",
        "-m",
        message,
        env_extra={
            "GIT_AUTHOR_NAME": author,
            "GIT_AUTHOR_EMAIL": email,
            "GIT_COMMITTER_NAME": author,
            "GIT_COMMITTER_EMAIL": email,
            "GIT_AUTHOR_DATE": date,
            "GIT_COMMITTER_DATE": date,
        },
    )


def build_chaotic_repo(base_dir: Path) -> Path:
    """Create a synthetic repo containing every major git-court offense."""
    repo = base_dir / "chaos-app"
    repo.mkdir(parents=True, exist_ok=True)
    git(repo, "init", "-b", "main")

    # 1. Ancient 2021 TODO & FIXME
    commit_file(
        repo,
        "src/billing.py",
        "# TODO: replace temporary hack before IPO\n# FIXME: retry logic explodes on leap years\ndef charge(x):\n    return x\n",
        "Initial billing scaffold",
        author="Alice Chaos",
        email="alice@example.com",
        date="2021-03-10T11:00:00-08:00",
    )

    # 2. Witching hour commits (02:15 AM, 03:40 AM) + low-effort + rage
    commit_file(
        repo,
        "src/billing.py",
        "# TODO: replace temporary hack before IPO\n# FIXME: retry logic explodes on leap years\ndef charge(x):\n    return x * 1.05\n",
        "wip",
        author="Alice Chaos",
        email="alice@example.com",
        date="2026-05-12T02:15:00-07:00",
    )
    commit_file(
        repo,
        "src/billing.py",
        "# TODO: replace temporary hack before IPO\n# FIXME: retry logic explodes on leap years\ndef charge(x):\n    return round(x * 1.05, 2)\n",
        "WHY DOES THIS BREAK EVERY TIME!!!",
        author="Alice Chaos",
        email="alice@example.com",
        date="2026-05-12T03:40:00-07:00",
    )

    # 3. Panic spiral: 4 commits in 6 minutes by Alice on Friday evening (2026-06-19 is a Friday)
    spiral_times = [
        ("2026-06-19T17:10:00-07:00", "fix"),
        ("2026-06-19T17:12:00-07:00", "pls work"),
        ("2026-06-19T17:14:00-07:00", "Revert broken billing patch"),
        ("2026-06-19T17:16:00-07:00", "Revert again oops"),
    ]
    for idx, (ts, msg) in enumerate(spiral_times, start=1):
        commit_file(
            repo,
            "src/billing.py",
            f"# TODO: replace temporary hack before IPO\n# FIXME: retry logic explodes on leap years\ndef charge(x):\n    # attempt {idx}\n    return round(x * 1.0{idx}, 2)\n",
            msg,
            author="Alice Chaos",
            email="alice@example.com",
            date=ts,
        )

    # 4. Second contributor Bob with clean commits (so repo is multi-author and Alice is Bus Factor = 1)
    commit_file(
        repo,
        "src/utils.py",
        "def slugify(text: str) -> str:\n    return text.strip().lower().replace(' ', '-')\n",
        "Add string slugify helper with clean typing",
        author="Bob Calm",
        email="bob@example.com",
        date="2026-06-20T10:30:00-07:00",
    )

    # 5. Another Alice commits on src/billing.py to ensure monopoly (>85%) + high bugfix churn
    commit_file(
        repo,
        "src/billing.py",
        "# TODO: replace temporary hack before IPO\n# FIXME: retry logic explodes on leap years\n"
        + "\n".join(f"LINE_{i} = {i}" for i in range(120))
        + "\n",
        "hotfix: patch billing precision bug",
        author="Alice Chaos",
        email="alice@example.com",
        date="2026-06-22T01:30:00-07:00",
    )

    return repo
