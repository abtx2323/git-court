"""Command-line interface for git-court."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from . import __version__
from .courtroom import JUDGES, conduct_trial, list_judges
from .dossier import render_dossier_html
from .forensics import GitCourtError, analyze_repository
from .markdown_report import render_trial_markdown
from .terminal import (
    print_dramatic,
    render_archaeology_terminal,
    render_mugshots_terminal,
    render_trial_terminal,
)

SUBCOMMANDS = {"trial", "diff", "dossier", "mugshots", "archaeology", "judges"}


def _add_common_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to the target Git repository (default: current directory).",
    )
    parser.add_argument(
        "--judge",
        choices=sorted(JUDGES.keys()),
        default="gavel",
        help="Judge persona presiding over the trial (default: gavel).",
    )
    parser.add_argument(
        "--max-commits",
        type=int,
        default=1500,
        help="Maximum commits to inspect (0 = unlimited, default: 1500).",
    )
    parser.add_argument(
        "--since",
        default=None,
        help='Limit history to commits after date/period (e.g. "6 months ago", "2025-01-01").',
    )
    parser.add_argument(
        "--anonymize",
        action="store_true",
        help="Witness Protection Mode: replace author names & emails with codenames.",
    )
    parser.add_argument(
        "--skip-archaeology",
        action="store_true",
        help="Skip git-blame TODO/FIXME excavation for ultra-fast runs.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI terminal colors.",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="git-court",
        description="⚖️  Put your Git repository on trial for its sins.",
        epilog=(
            "Examples:\n"
            "  git-court                          Put the current repo on trial\n"
            "  git-court trial --judge chaos      Unleash Judge Chaos-9000\n"
            "  git-court diff --base origin/main  Prosecute your current PR diff\n"
            "  git-court dossier -o case.html     Generate an interactive HTML Case File\n"
            "  git-court mugshots --anonymize     View booking mugshots safely\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-V", "--version", action="version", version=f"git-court {__version__}"
    )

    sub = parser.add_subparsers(dest="command")

    # trial
    p_trial = sub.add_parser("trial", help="Put the full repository history on trial.")
    _add_common_flags(p_trial)
    p_trial.add_argument(
        "-f",
        "--format",
        choices=["terminal", "markdown", "json", "html"],
        default="terminal",
        help="Output format (default: terminal).",
    )
    p_trial.add_argument("-o", "--output", default=None, help="Write report to a file path.")
    p_trial.add_argument(
        "--compact",
        action="store_true",
        help="Compact terminal output (skip crime clock & extra tables).",
    )
    p_trial.add_argument(
        "--dramatic",
        action="store_true",
        help="Theatrical courtroom line-by-line delivery.",
    )
    p_trial.add_argument(
        "--fail-under",
        type=int,
        default=None,
        metavar="SCORE",
        help="Exit with status 2 if Innocence Score is below SCORE (great for CI gates).",
    )
    p_trial.add_argument(
        "--strict",
        action="store_true",
        help="Exit with status 2 if any WAR CRIME or FELONY charge is filed.",
    )

    # diff
    p_diff = sub.add_parser("diff", help="Prosecute a Pull Request, branch diff, or local changes.")
    _add_common_flags(p_diff)
    p_diff.add_argument(
        "--base",
        default=None,
        help="Base git ref to diff against (e.g. origin/main, HEAD~1). Omit to audit working tree.",
    )
    p_diff.add_argument(
        "--staged",
        action="store_true",
        help="Audit only staged (`git diff --cached`) changes.",
    )
    p_diff.add_argument(
        "-f",
        "--format",
        choices=["terminal", "markdown", "json", "html"],
        default="terminal",
        help="Output format (default: terminal).",
    )
    p_diff.add_argument("-o", "--output", default=None, help="Write report to a file path.")
    p_diff.add_argument(
        "--fail-under",
        type=int,
        default=None,
        metavar="SCORE",
        help="Exit with status 2 if Innocence Score is below SCORE.",
    )
    p_diff.add_argument(
        "--strict",
        action="store_true",
        help="Exit with status 2 if any WAR CRIME or FELONY charge is filed.",
    )

    # dossier
    p_dossier = sub.add_parser(
        "dossier", help="Generate a self-contained interactive HTML Case File."
    )
    _add_common_flags(p_dossier)
    p_dossier.add_argument(
        "-o",
        "--output",
        default="git-court-dossier.html",
        help="Output HTML file path (default: git-court-dossier.html).",
    )

    # mugshots
    p_mug = sub.add_parser("mugshots", help="Print the ASCII Police Lineup of Prime Suspects.")
    _add_common_flags(p_mug)

    # archaeology
    p_arch = sub.add_parser("archaeology", help="Excavate the oldest unresolved TODO/FIXME fossils.")
    _add_common_flags(p_arch)

    # judges
    sub.add_parser("judges", help="List all available Judge Personas.")

    return parser


def _write_or_print(content: str, output: Optional[str], *, dramatic: bool = False) -> None:
    if output:
        out_path = Path(output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8")
        print(f"⚖️  Court record filed at: {out_path.resolve()}")
    elif dramatic:
        print_dramatic(content)
    else:
        sys.stdout.write(content)
        if not content.endswith("\n"):
            sys.stdout.write("\n")


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)

    # Ergonomic default: `git-court` or `git-court /path/to/repo --judge chaos` -> `trial`
    if not raw_args:
        raw_args = ["trial"]
    elif raw_args[0] not in SUBCOMMANDS and raw_args[0] not in ("-h", "--help", "-V", "--version"):
        raw_args = ["trial", *raw_args]

    parser = _build_parser()
    args = parser.parse_args(raw_args)

    if args.command == "judges":
        print("⚖️  AVAILABLE PRESIDING JUDGES:\n")
        for j in list_judges():
            print(f"  --judge {j.judge_id:<12} {j.name} — {j.title}")
            print(f"                       {j.tagline}\n")
        return 0

    try:
        if args.command == "diff":
            forensics = analyze_repository(
                args.path,
                max_commits=min(args.max_commits, 300) if args.max_commits > 0 else 0,
                since=args.since,
                anonymize=args.anonymize,
                skip_archaeology=True,
                diff_base=args.base,
                diff_staged=args.staged,
            )
            verdict = conduct_trial(forensics, judge_id=args.judge)
        else:
            forensics = analyze_repository(
                args.path,
                max_commits=args.max_commits,
                since=args.since,
                anonymize=args.anonymize,
                skip_archaeology=args.skip_archaeology and args.command != "archaeology",
            )
            verdict = conduct_trial(forensics, judge_id=args.judge)
    except GitCourtError as exc:
        sys.stderr.write(f"⚖️  git-court error: {exc}\n")
        return 1

    if args.command == "mugshots":
        text = render_mugshots_terminal(forensics.suspects, no_color=args.no_color)
        _write_or_print(text, None)
        return 0

    if args.command == "archaeology":
        text = render_archaeology_terminal(
            forensics.ancient_artifacts, forensics.repo_name, no_color=args.no_color
        )
        _write_or_print(text, None)
        return 0

    if args.command == "dossier":
        html_doc = render_dossier_html(verdict)
        _write_or_print(html_doc, args.output)
        return 0

    # trial / diff formatting
    fmt = getattr(args, "format", "terminal")
    if fmt == "json":
        rendered = json.dumps(verdict.to_dict(), indent=2)
    elif fmt == "markdown":
        rendered = render_trial_markdown(verdict)
    elif fmt == "html":
        rendered = render_dossier_html(verdict)
    else:
        rendered = render_trial_terminal(
            verdict,
            no_color=args.no_color,
            compact=getattr(args, "compact", False),
        )

    _write_or_print(
        rendered,
        getattr(args, "output", None),
        dramatic=getattr(args, "dramatic", False) and fmt == "terminal",
    )

    # Optional CI quality gates
    fail_under = getattr(args, "fail_under", None)
    if fail_under is not None and verdict.score < fail_under:
        sys.stderr.write(
            f"⚖️  SENTENCE ENFORCED: Score {verdict.score} is below --fail-under {fail_under}.\n"
        )
        return 2

    if getattr(args, "strict", False):
        severe = [c for c in verdict.charges if c.severity in ("WAR CRIME", "FELONY")]
        if severe:
            sys.stderr.write(
                f"⚖️  STRICT MODE VIOLATION: {len(severe)} WAR CRIME/FELONY charge(s) filed.\n"
            )
            return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
