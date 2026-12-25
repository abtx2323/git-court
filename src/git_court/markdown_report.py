"""GitHub-Flavored Markdown renderer for PR comments, CI summaries, and docs."""

from __future__ import annotations

from typing import List

from .models import TrialVerdict

SEVERITY_EMOJI = {
    "WAR CRIME": "🚨",
    "FELONY": "🔥",
    "MISDEMEANOR": "⚠️",
    "INFRACTION": "📋",
}


def _score_bar(score: int) -> str:
    filled = round(score / 10)
    return "🟩" * filled + "⬜" * (10 - filled)


def render_trial_markdown(verdict: TrialVerdict, *, marker: str = "<!-- git-court-verdict -->") -> str:
    """Render a crisp GitHub-Flavored Markdown courtroom verdict report."""
    f = verdict.forensics
    lines: List[str] = []
    if marker:
        lines.append(marker)

    lines.append(f"# ⚖️ GIT-COURT VERDICT: {verdict.verdict_title}")
    lines.append("")
    lines.append(
        f"> **{verdict.case_number}** · Defendant: `{f.repo_name}` (`{f.branch}` @ `{f.head_sha}`) · "
        f"Presiding: **{verdict.judge_name}**"
    )
    lines.append("")
    lines.append(
        f"| Innocence Score | Grade | Commits Analyzed | Bus Factor | Charges Filed |"
    )
    lines.append("| :---: | :---: | :---: | :---: | :---: |")
    lines.append(
        f"| **{verdict.score}/100** {_score_bar(verdict.score)} | **`{verdict.grade}`** | "
        f"{f.total_commits_analyzed} | **{f.bus_factor}** | **{len(verdict.charges)}** |"
    )
    lines.append("")

    # Opening & Ruling
    lines.append("### 🔨 Judicial Ruling")
    lines.append(f"> {verdict.closing_ruling}")
    lines.append("")

    # PR Diff Section if present
    if f.diff_report:
        dr = f.diff_report
        lines.append(
            f"### 🔍 Pull Request / Diff Audit (`{dr.base_ref}...{dr.head_ref}`)"
        )
        lines.append(
            f"- **Diff Size:** `{dr.files_changed}` file(s) changed, `+{dr.insertions}` / `-{dr.deletions}` lines"
        )
        lines.append(
            f"- **Test Coverage Touched:** {'✅ Yes' if dr.has_test_changes else ('⚠️ No (code changed without tests)' if dr.has_code_changes else '➖ Non-code diff')}"
        )
        if dr.findings:
            lines.append("")
            lines.append("| Severity | Code | Location | Offense |")
            lines.append("| :--- | :---: | :--- | :--- |")
            for item in dr.findings[:15]:
                em = SEVERITY_EMOJI.get(item.severity, "📋")
                loc = f"`{item.path}:{item.line}`" if item.line else f"`{item.path}`"
                lines.append(f"| {em} {item.severity} | `{item.code}` | {loc} | {item.message} |")
        else:
            lines.append("- **Diff Contraband:** ✨ None detected — clean diff!")
        lines.append("")

    # Formal Indictment
    lines.append(f"### 📜 Formal Indictment ({len(verdict.charges)} Charge(s))")
    if not verdict.charges:
        lines.append("✨ *No criminal charges filed. The Prosecution concedes in stunned silence.*")
    else:
        for idx, ch in enumerate(verdict.charges, start=1):
            em = SEVERITY_EMOJI.get(ch.severity, "📋")
            lines.append(
                f"<details {'open' if idx <= 2 else ''}>"
            )
            lines.append(
                f"<summary><strong>Count {idx}: {em} [{ch.severity}] {ch.title}</strong> "
                f"(<code>{ch.code}</code>, -{ch.penalty} pts)</summary>"
            )
            lines.append("")
            lines.append(f"{ch.summary}")
            lines.append("")
            lines.append(f"- **Prosecutor:** *\"{ch.prosecutor_line}\"*")
            lines.append(f"- **Defense:** *\"{ch.defense_line}\"*")
            if ch.exhibits:
                lines.append("")
                for ex in ch.exhibits:
                    lines.append(f"  - **{ex.label}** ({ex.title}): {ex.detail}")
            lines.append("")
            lines.append("</details>")
            lines.append("")

    # Most Wanted Files
    if f.most_wanted_files:
        lines.append("### 🎯 Most Wanted Files (Emotional Damage Leaderboard)")
        lines.append("| File | Damage | Commits | Bugfixes | Churn | Top Owner |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :--- |")
        for mf in f.most_wanted_files[:7]:
            lines.append(
                f"| `{mf.path}` | **{mf.emotional_damage:.1f}** | {mf.commits} | "
                f"{mf.bugfix_commits} | {mf.churn:,} | {mf.top_author} ({int(mf.top_author_share * 100)}%) |"
            )
        lines.append("")

    # Prime Suspects
    if f.suspects:
        lines.append("### 📸 Prime Suspects")
        lines.append("| Suspect | Archetype | Commits | +/- Lines | Highlights |")
        lines.append("| :--- | :--- | :---: | :---: | :--- |")
        for s in f.suspects[:6]:
            lines.append(
                f"| **{s.display_name}** | {s.archetype} (`{s.archetype_badge}`) | "
                f"{s.commits} | +{s.insertions:,} / -{s.deletions:,} | {s.rap_sheet[0] if s.rap_sheet else ''} |"
            )
        lines.append("")

    # Sentencing Orders
    lines.append("### 📋 Sentencing Orders")
    for order in verdict.sentences:
        lines.append(
            f"- [ ] **[{order.priority}] {order.humorous_order}** — {order.actionable_fix}"
        )
    lines.append("")
    lines.append(
        "<sub>Prosecuted by <a href=\"https://github.com/abtx2323/git-court\">⚖️ git-court</a> "
        f"(Judge: <code>{verdict.judge_id}</code>). All analysis ran 100% locally.</sub>"
    )
    return "\n".join(lines) + "\n"
