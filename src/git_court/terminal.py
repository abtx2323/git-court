"""Zero-dependency ANSI terminal renderer for git-court courtroom trials."""

from __future__ import annotations

import os
import sys
import textwrap
import time
from typing import List, Optional, TextIO

from .models import AncientArtifact, ForensicReport, SuspectProfile, TrialVerdict
from .mugshots import render_ascii_mugshot


class Palette:
    """Minimal ANSI color helper that respects NO_COLOR and non-TTY streams."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def _wrap(self, code: str, text: str) -> str:
        if not self.enabled:
            return text
        return f"\033[{code}m{text}\033[0m"

    def bold(self, text: str) -> str:
        return self._wrap("1", text)

    def dim(self, text: str) -> str:
        return self._wrap("2", text)

    def red(self, text: str) -> str:
        return self._wrap("38;5;203", text)

    def bright_red(self, text: str) -> str:
        return self._wrap("1;38;5;196", text)

    def gold(self, text: str) -> str:
        return self._wrap("1;38;5;220", text)

    def amber(self, text: str) -> str:
        return self._wrap("38;5;214", text)

    def green(self, text: str) -> str:
        return self._wrap("1;38;5;78", text)

    def cyan(self, text: str) -> str:
        return self._wrap("38;5;81", text)

    def purple(self, text: str) -> str:
        return self._wrap("38;5;141", text)

    def muted(self, text: str) -> str:
        return self._wrap("38;5;244", text)

    def severity_badge(self, sev: str) -> str:
        if sev == "WAR CRIME":
            return self._wrap("1;41;97", f" {sev} ")
        if sev == "FELONY":
            return self._wrap("1;38;5;203", f"[{sev}]")
        if sev == "MISDEMEANOR":
            return self._wrap("1;38;5;214", f"[{sev}]")
        return self._wrap("38;5;81", f"[{sev}]")


GAVEL_ART = r"""
           _______
          |=======|      ⚖️  S U P R E M E   G I T   T R I B U N A L
          |_______|          ────────────────────────────────────────
             | |             "All rise. Your git log will be used
             | |              against you in a court of code."
          ___|_|___
         [=========]
"""

DAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
HEAT_CHARS = ["·", "░", "▒", "▓", "█"]


def should_use_color(no_color: bool = False, stream: Optional[TextIO] = None) -> bool:
    if no_color or os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    target = stream or sys.stdout
    return hasattr(target, "isatty") and target.isatty()


def _wrap_block(text: str, prefix: str = "  ", width: int = 78) -> str:
    return textwrap.fill(text, width=width, initial_indent=prefix, subsequent_indent=prefix)


def _render_crime_clock(forensics: ForensicReport, p: Palette) -> List[str]:
    lines: List[str] = []
    max_val = max((v for row in forensics.crime_clock for v in row), default=0)
    lines.append(p.gold("⏰ COMMIT CRIME CLOCK (Author Local Time — 00h to 23h)"))
    lines.append(p.muted("      00 02 04 06 08 10 12 14 16 18 20 22   (shaded = witching hrs 00-04)"))
    for day_idx, row in enumerate(forensics.crime_clock):
        cells: List[str] = []
        for hr, count in enumerate(row):
            if count == 0:
                ch = "·"
                styled = p.muted(ch)
            else:
                level = min(4, max(1, int((count / max(1, max_val)) * 4 + 0.5)))
                ch = HEAT_CHARS[level]
                if 0 <= hr < 5 or (day_idx == 4 and hr >= 16):
                    styled = p.bright_red(ch) if level >= 3 else p.red(ch)
                elif level >= 3:
                    styled = p.amber(ch)
                else:
                    styled = p.cyan(ch)
            cells.append(styled)
        row_sum = sum(row)
        day_lbl = DAY_LABELS[day_idx]
        if day_idx == 4:
            day_lbl = p.amber(day_lbl)
        lines.append(f"  {day_lbl} {''.join(cells)}  {p.muted(f'({row_sum})')}")
    lines.append(p.muted("  Legend: · 0   ░ low   ▒ med   ▓ high   █ unhinged   (red = 00-04h / Fri 16h+)"))
    return lines


def render_mugshots_terminal(
    suspects: List[SuspectProfile],
    *,
    no_color: bool = False,
) -> str:
    """Render the Police Lineup / Suspect Mugshots view for the terminal."""
    p = Palette(should_use_color(no_color))
    out: List[str] = []
    out.append(p.gold("═" * 78))
    out.append(p.gold("  📸 GIT-COURT BOOKING GALLERY — THE USUAL SUSPECTS"))
    out.append(p.gold("═" * 78))

    if not suspects:
        out.append("  No suspects on record yet. Make some commits first!")
        return "\n".join(out)

    for s in suspects:
        art = render_ascii_mugshot(s)
        info = [
            f"{p.bold(s.display_name)}  {p.purple(f'aka {s.codename}')}",
            f"Archetype : {p.gold(s.archetype)}  {p.cyan(f'[{s.archetype_badge}]')}",
            f"Profile   : {s.archetype_desc}",
            f"Record    : {s.commits} commits | +{s.insertions:,} / -{s.deletions:,} lines | avg msg {s.avg_msg_len} chars",
            f"Rap Sheet : {' • '.join(s.rap_sheet[:3])}",
        ]
        if s.notorious_commits:
            sha, subj = s.notorious_commits[0]
            info.append(f"Exhibit   : {p.muted(sha)} \"{subj[:52]}\"")
        out.append("")
        max_rows = max(len(art), len(info))
        for i in range(max_rows):
            left = p.amber(art[i]) if i < len(art) else " " * 23
            right = info[i] if i < len(info) else ""
            out.append(f"  {left}   {right}")
    out.append("")
    return "\n".join(out)


def render_archaeology_terminal(
    artifacts: List[AncientArtifact],
    repo_name: str,
    *,
    no_color: bool = False,
) -> str:
    """Render the Ancient TODO / FIXME Archaeology Museum for the terminal."""
    p = Palette(should_use_color(no_color))
    out: List[str] = []
    out.append(p.gold("═" * 78))
    out.append(p.gold(f"  🏺 CODEBASE ARCHAEOLOGY MUSEUM — {repo_name}"))
    out.append(p.gold("═" * 78))

    if not artifacts:
        out.append(p.green("  ✨ Zero unresolved TODO/FIXME/HACK fossils excavated! Suspiciously clean."))
        return "\n".join(out)

    for idx, art in enumerate(artifacts, start=1):
        age_str = f"{art.age_days / 365.25:.1f} yrs" if art.age_days >= 365 else f"{art.age_days} days"
        tag_colored = p.bright_red(art.tag) if art.tag in ("FIXME", "HACK", "XXX") else p.amber(art.tag)
        out.append(
            f"  {p.bold(f'#{idx:02d}')} [{tag_colored}] {p.cyan(f'{art.path}:{art.line}')} "
            f"— {p.gold(age_str)} old (since {art.commit_date}, by {art.author}, {p.muted(art.commit_sha)})"
        )
        out.append(f"      {p.muted(art.text)}")
    out.append("")
    return "\n".join(out)


def render_trial_terminal(
    verdict: TrialVerdict,
    *,
    no_color: bool = False,
    compact: bool = False,
) -> str:
    """Render a full dramatic courtroom trial transcript for the terminal."""
    p = Palette(should_use_color(no_color))
    f = verdict.forensics
    out: List[str] = []

    out.append(p.gold(GAVEL_ART.strip("\n")))
    out.append(p.gold("═" * 78))
    out.append(
        f"  {p.bold(verdict.case_number)}   │   "
        f"DEFENDANT: {p.cyan(f.repo_name)} ({f.branch} @ {f.head_sha})"
    )
    out.append(
        f"  PRESIDING: {p.gold(verdict.judge_name)} — {p.muted(verdict.judge_title)}"
    )
    out.append(
        f"  EVIDENCE : {f.total_commits_analyzed} commits analyzed │ {f.total_files_tracked} tracked files │ "
        f"Bus Factor: {p.bold(str(f.bus_factor))} │ Span: {f.first_commit_date} → {f.last_commit_date}"
    )
    if f.anonymized:
        out.append(f"  PRIVACY  : {p.green('WITNESS PROTECTION ACTIVE (--anonymize)')}")
    out.append(p.gold("═" * 78))
    out.append("")

    # Opening & Defense
    out.append(p.gold("🔨 OPENING STATEMENT"))
    out.append(_wrap_block(verdict.opening_statement))
    out.append("")
    out.append(p.purple("💼 DEFENSE COUNSEL"))
    out.append(_wrap_block(verdict.defense_opening))
    out.append("")

    # Indictment Sheet
    out.append(p.gold(f"📜 FORMAL INDICTMENT ({len(verdict.charges)} CHARGE(S))"))
    out.append(p.muted("─" * 78))
    if not verdict.charges:
        out.append(p.green("  Zero criminal charges filed! The Prosecution is visibly baffled."))
    else:
        for idx, ch in enumerate(verdict.charges, start=1):
            badge = p.severity_badge(ch.severity)
            out.append(
                f"  {p.bold(f'Count {idx}.')} {badge} {p.bold(ch.title)} "
                f"{p.muted(f'[{ch.code}, -{ch.penalty} pts]')}"
            )
            out.append(_wrap_block(ch.summary, prefix="     "))
            out.append(p.red(_wrap_block(f'Prosecutor: "{ch.prosecutor_line}"', prefix="     ")))
            out.append(p.purple(_wrap_block(f'Defense   : "{ch.defense_line}"', prefix="     ")))
            for ex in ch.exhibits[:3]:
                out.append(f"       • {p.amber(ex.label)}: {p.bold(ex.title)} — {ex.detail}")
            out.append("")

    if not compact:
        # Crime Clock
        if f.non_merge_commits > 0:
            out.extend(_render_crime_clock(f, p))
            out.append("")

        # Most Wanted Files
        if f.most_wanted_files:
            out.append(p.gold("🎯 MOST WANTED FILES (Emotional Damage Leaderboard)"))
            out.append(p.muted("─" * 78))
            out.append(
                p.muted(
                    f"  {'DAMAGE':>7}  {'COMMITS':>7}  {'FIXES':>5}  {'CHURN':>8}  {'OWNER':>6}  FILE"
                )
            )
            for mf in f.most_wanted_files[:7]:
                dmg_str = f"{mf.emotional_damage:7.1f}"
                dmg_styled = p.bright_red(dmg_str) if mf.emotional_damage >= 90 else (
                    p.amber(dmg_str) if mf.emotional_damage >= 50 else p.cyan(dmg_str)
                )
                share = f"{int(mf.top_author_share * 100):>4}%"
                out.append(
                    f"  {dmg_styled}  {mf.commits:7d}  {mf.bugfix_commits:5d}  "
                    f"{mf.churn:8,d}  {share:>6}  {p.bold(mf.path)}"
                )
            out.append("")

        # Top Suspects
        if f.suspects:
            out.append(p.gold("📸 PRIME SUSPECTS (Run `git-court mugshots` for full booking gallery)"))
            out.append(p.muted("─" * 78))
            for s in f.suspects[:4]:
                out.append(
                    f"  • {p.bold(s.display_name)} — {p.gold(s.archetype)} "
                    f"{p.cyan(f'[{s.archetype_badge}]')} ({s.commits} commits, +{s.insertions:,}/-{s.deletions:,})"
                )
                out.append(f"    {p.muted(s.archetype_desc)}")
            out.append("")

        # Ancient TODOs
        if f.ancient_artifacts:
            out.append(p.gold("🏺 ANCIENT ARTIFACTS (Oldest Unresolved TODOs/FIXMEs)"))
            out.append(p.muted("─" * 78))
            for art in f.ancient_artifacts[:4]:
                age = f"{art.age_days / 365.25:.1f}y" if art.age_days >= 365 else f"{art.age_days}d"
                out.append(
                    f"  • [{p.amber(art.tag)}] {p.cyan(f'{art.path}:{art.line}')} "
                    f"({p.bold(age)} old, {art.commit_date}) — {art.text[:72]}"
                )
            out.append("")

    # Final Verdict Box
    score_color = p.green if verdict.score >= 80 else (p.amber if verdict.score >= 55 else p.bright_red)
    out.append(p.gold("╔" + "═" * 76 + "╗"))
    title_line = f"  VERDICT: {verdict.verdict_title}   │   INNOCENCE SCORE: {verdict.score}/100 (GRADE {verdict.grade})"
    out.append(p.gold("║") + score_color(title_line.ljust(76)) + p.gold("║"))
    sub_line = f"  {verdict.verdict_subtitle}"
    out.append(p.gold("║") + sub_line[:76].ljust(76) + p.gold("║"))
    out.append(p.gold("╚" + "═" * 76 + "╝"))
    out.append("")
    out.append(p.bold("⚖️  JUDICIAL RULING:"))
    out.append(_wrap_block(verdict.closing_ruling))
    out.append("")

    # Sentencing Orders (genuinely actionable!)
    out.append(p.gold("📋 SENTENCING ORDERS (Actionable Rehabilitation Plan)"))
    out.append(p.muted("─" * 78))
    for i, order in enumerate(verdict.sentences, start=1):
        prio_s = (
            p.bright_red(f"[{order.priority}]")
            if order.priority == "HIGH"
            else (p.amber(f"[{order.priority}]") if order.priority == "MEDIUM" else p.cyan(f"[{order.priority}]"))
        )
        out.append(f"  {i}. {prio_s} {p.bold(order.humorous_order)}")
        out.append(f"     → Fix: {order.actionable_fix}")
    out.append("")
    return "\n".join(out)


def print_dramatic(text: str, stream: Optional[TextIO] = None, delay: float = 0.018) -> None:
    """Print the courtroom transcript line-by-line with theatrical courtroom pacing."""
    out = stream or sys.stdout
    for line in text.splitlines():
        out.write(line + "\n")
        out.flush()
        if "VERDICT:" in line or "FORMAL INDICTMENT" in line:
            time.sleep(delay * 6)
        else:
            time.sleep(delay)
