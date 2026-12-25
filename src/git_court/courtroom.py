"""Courtroom drama engine, Judge Personas, charges, scoring, and sentencing."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Dict, List, Tuple

from .models import (
    Charge,
    EvidenceItem,
    ForensicReport,
    SentenceOrder,
    TrialVerdict,
)


@dataclass(frozen=True)
class JudgePersona:
    judge_id: str
    name: str
    title: str
    tagline: str
    opening_template: str
    defense_opening_template: str
    ruling_acquitted: str
    ruling_probation: str
    ruling_guilty: str
    ruling_chaos: str


JUDGES: Dict[str, JudgePersona] = {
    "gavel": JudgePersona(
        judge_id="gavel",
        name="Hon. Rufus McGavel",
        title="Chief Justice of the Supreme Git Tribunal",
        tagline="Classic theatrical courtroom thunder and ruthless evidentiary precision.",
        opening_template=(
            "ORDER! ORDER IN THIS REPOSITORY! The Court is now in session in the matter of "
            "The People vs. `{repo}` ({commits} commits examined, branch `{branch}`). "
            "Bailiff, lock the `main` branch — nobody is force-pushing out of this courtroom."
        ),
        defense_opening_template=(
            "Your Honor, the Defense moves to dismiss on the grounds that 'it worked on my machine', "
            "the sprint deadline was yesterday, and Coffee was an unindicted co-conspirator."
        ),
        ruling_acquitted=(
            "Remarkable. Against all odds, `{repo}` appears to be maintained by actual adults. "
            "Case dismissed — though this Court reserves the right to audit your next Friday deploy."
        ),
        ruling_probation=(
            "The defendant `{repo}` is placed on STRICT PROBATION. Not quite a felony crime scene, "
            "but the Court strongly advises resolving the cited hotspots before they achieve sentience."
        ),
        ruling_guilty=(
            "*BANGS GAVEL SO HARD CI FAILS* — GUILTY AS CHARGED! `{repo}` stands convicted of "
            "{charges} count(s) of Crimes Against Version Control. Execute the Sentencing Orders immediately."
        ),
        ruling_chaos=(
            "I have presided over 10,000 repositories and never witnessed chaos this artisanal. "
            "`{repo}` is hereby REMANDED TO GIT JAIL without bail until tests and docs are posted."
        ),
    ),
    "chaos": JudgePersona(
        judge_id="chaos",
        name="Judge Chaos-9000",
        title="Unhinged Chaotic-Neutral Gremlin of the Bench",
        tagline="Maximum roast energy, unhinged objections, and brutally real metrics.",
        opening_template=(
            "WAKE UP CHAT, WE ARE PUTTING `{repo}` ON TRIAL LIVE! "
            "We scraped {commits} commits off `{branch}` and honestly my CPU fans just spun up out of fear. "
            "Let's see who broke prod and blamed DNS!"
        ),
        defense_opening_template=(
            "Your Honor, my client pleads 'Oopsie Daisy' and would like to remind the jury that "
            "shipping fast and breaking things is technically a Silicon Valley religion."
        ),
        ruling_acquitted=(
            "WAIT... `{repo}` is actually CLEAN?! Bro who writes commit messages like this? "
            "Acquitted, I guess. Boringly competent. 10/10 would begrudgingly star."
        ),
        ruling_probation=(
            "`{repo}` gets PROBATION and an ankle monitor on `git push --force`. "
            "You're one 2 AM hotfix away from a full Netflix documentary."
        ),
        ruling_guilty=(
            "GUILTY!! LOCK THE MERGE BUTTON!! `{repo}` racked up {charges} charges and the jury "
            "is actively updating their LinkedIn profiles. Fix your hotspots before prod catches fire!"
        ),
        ruling_chaos=(
            "ABSOLUTE CINEMA. `{repo}` is a certified museum of software crimes. "
            "Sentence: mandatory pair-programming, two glasses of water, and rewriting the top hotspot."
        ),
    ),
    "corporate": JudgePersona(
        judge_id="corporate",
        name="Chief Compliance Officer Brenda",
        title="VP of Passive-Aggressive Repository Alignment",
        tagline="Per-my-last-email corporate tribunal energy.",
        opening_template=(
            "Hi team! Just circling back to put `{repo}` on a quick Performance Improvement Trial. "
            "We reviewed {commits} historical touchpoints on `{branch}` to ensure cross-functional alignment "
            "with our core engineering excellence synergies."
        ),
        defense_opening_template=(
            "Thanks for flagging, Brenda! The Defense would love to take these {charges} findings offline "
            "and put a pin in them for Q4 bandwidth considerations."
        ),
        ruling_acquitted=(
            "Kudos to `{repo}` for demonstrating best-in-class git hygiene! Let's give everyone a virtual "
            "high-five (no budget for raises, obviously)."
        ),
        ruling_probation=(
            "`{repo}` has some exciting growth opportunities! Let's schedule a recurring 8 AM Monday "
            "sync until these {charges} action items are socialized and closed out."
        ),
        ruling_guilty=(
            "Per my last three emails, `{repo}` is OUT OF COMPLIANCE across {charges} audit dimensions. "
            "Please treat the Sentencing Orders below as P0 deliverables before EOD Friday."
        ),
        ruling_chaos=(
            "Let's unpack this together: `{repo}` has achieved Critical Technical Debt Escalation Status. "
            "I've invited Legal, Security, and three Scrum Masters to your calendar."
        ),
    ),
    "shakespeare": JudgePersona(
        judge_id="shakespeare",
        name="Justice William von Blame",
        title="Magistrate of the Globe & Repository",
        tagline="Elizabethan courtroom tragedy for thy cursed commits.",
        opening_template=(
            "Hark! Gather 'round the parchment of `{repo}`, where {commits} chronicles upon `{branch}` "
            "cry out to the heavens for justice! Something is rotten in the state of this codebase."
        ),
        defense_opening_template=(
            "Good my Lord, have mercy! To push, or not to push — that was the question; "
            "and lo, the sprint clock struck midnight ere the tests were writ."
        ),
        ruling_acquitted=(
            "O brave new codebase, that hath such tidy commits in't! `{repo}` goeth free, "
            "crowned in laurel and green CI checks."
        ),
        ruling_probation=(
            "Though `{repo}` be not wholly damned, dark clouds gather o'er its hotspots. "
            "Mend thy ways ere tragedy befalleth production!"
        ),
        ruling_guilty=(
            "FIE UPON THEE, `{repo}`! Guilty on {charges} grievous counts! "
            "Out, damned FIXME! Out, I say! Perform thy penance in the Sentencing Scroll below."
        ),
        ruling_chaos=(
            "A plague o' both thy branches! `{repo}` hath wrought carnage most foul. "
            "Banished to the dungeon of refactoring until light returns to `main`!"
        ),
    ),
    "wholesome": JudgePersona(
        judge_id="wholesome",
        name="Judge Sunny Compassion",
        title="Therapist-Magistrate of Gentle Code Reviews",
        tagline="Supportive, kind, and genuinely helpful — still brings receipts.",
        opening_template=(
            "Welcome to a safe, judgment-minimal courtroom, `{repo}`! We lovingly reviewed "
            "{commits} commits on `{branch}` together. Remember: you are not your git history, "
            "and growth starts with seeing the data clearly."
        ),
        defense_opening_template=(
            "Your Honor, the developers were doing their very best with limited sleep, shifting specs, "
            "and an ambitious roadmap — and that is honestly so valid."
        ),
        ruling_acquitted=(
            "Gold star for `{repo}`! Your commit history radiates calm, clarity, and care for future "
            "teammates. Keep doing what you're doing!"
        ),
        ruling_probation=(
            "`{repo}` is doing great overall, with just a few tender spots that could use some love. "
            "Take a deep breath, hydrate, and tackle one Sentencing Order at a time."
        ),
        ruling_guilty=(
            "Sending big hugs, `{repo}`, AND a gentle Guilty verdict on {charges} counts. "
            "These hotspots have been carrying a lot of emotional weight — let's give them a refactor!"
        ),
        ruling_chaos=(
            "Oh sweetie, `{repo}` has been through SO much. We're issuing a Loving Intervention: "
            "step away from the keyboard, drink water, then follow the recovery plan below."
        ),
    ),
}


def list_judges() -> List[JudgePersona]:
    return list(JUDGES.values())


def _case_number(forensics: ForensicReport) -> str:
    seed = f"{forensics.repo_name}:{forensics.head_sha}:{forensics.total_commits_analyzed}".encode("utf-8")
    digest = hashlib.sha256(seed).hexdigest()[:6].upper()
    year = forensics.last_commit_date[:4] if forensics.last_commit_date[:4].isdigit() else "2026"
    return f"CASE NO. {year}-GC-{digest}"


def _format_age(days: int) -> str:
    if days >= 365:
        years = round(days / 365.25, 1)
        return f"{years} yr(s) ({days}d)"
    if days >= 30:
        months = round(days / 30.4, 1)
        return f"{months} mo(s) ({days}d)"
    return f"{days} day(s)"


def _grade_and_verdict(score: int) -> Tuple[str, str, str]:
    if score >= 95:
        return "S", "ACQUITTED WITH HONORS", "Suspiciously immaculate version control discipline."
    if score >= 85:
        return "A", "ACQUITTED", "Minor scuffs, strong engineering hygiene overall."
    if score >= 70:
        return "B", "PROBATION", "Mostly solid, but several hotspots warrant attention."
    if score >= 55:
        return "C", "GUILTY OF MISDEMEANORS", "Clear signs of technical debt and late-night heroics."
    if score >= 35:
        return "D", "GUILTY AS CHARGED", "Significant codebase chaos detected across git history."
    if score >= 15:
        return "F", "CONTEMPT OF GIT", "Severe maintainability hazards; intervention required."
    return "F-", "SENTENCED TO REWRITE IN RUST", "Catastrophic version-control felony spree."


def conduct_trial(
    forensics: ForensicReport,
    *,
    judge_id: str = "gavel",
) -> TrialVerdict:
    """Turn raw forensic evidence into a complete courtroom prosecution and verdict."""
    persona = JUDGES.get(judge_id, JUDGES["gavel"])
    charges: List[Charge] = []
    sentences: List[SentenceOrder] = []
    exhibit_ord = ord("A")

    def next_exhibit_label() -> str:
        nonlocal exhibit_ord
        idx = exhibit_ord - ord("A")
        exhibit_ord += 1
        if idx < 26:
            return f"Exhibit {chr(ord('A') + idx)}"
        return f"Exhibit {chr(ord('A') + (idx // 26) - 1)}{chr(ord('A') + (idx % 26))}"

    total_nm = max(1, forensics.non_merge_commits)

    # 1. Diff / PR Crimes (highest priority when diff mode is active)
    if forensics.diff_report and forensics.diff_report.findings:
        dr = forensics.diff_report
        war_crimes = [f for f in dr.findings if f.severity == "WAR CRIME"]
        other_findings = [f for f in dr.findings if f.severity != "WAR CRIME"]

        if war_crimes:
            exhibits = [
                EvidenceItem(
                    label=next_exhibit_label(),
                    title=f"{f.path}:{f.line}",
                    detail=f"{f.message} ({f.snippet})",
                    reference=f"{f.path}:{f.line}",
                )
                for f in war_crimes[:4]
            ]
            charges.append(
                Charge(
                    code="GC-001",
                    title="Smuggling Hardcoded Secrets Into a Diff",
                    severity="WAR CRIME",
                    penalty=30,
                    count=len(war_crimes),
                    summary=f"{len(war_crimes)} potential hardcoded credential(s) found in {dr.base_ref}...{dr.head_ref}.",
                    prosecutor_line="The accused attempted to traffic live credentials directly into version control!",
                    defense_line="Your Honor, my client swore it was 'just a staging key' they meant to rotate later!",
                    exhibits=exhibits,
                )
            )
            sentences.append(
                SentenceOrder(
                    priority="HIGH",
                    humorous_order="Immediate witness protection for leaked credentials.",
                    actionable_fix="Remove hardcoded secrets, load via environment variables, and rotate exposed keys.",
                    target=war_crimes[0].path,
                )
            )

        if other_findings:
            sev = "FELONY" if any(f.severity == "FELONY" for f in other_findings) else "MISDEMEANOR"
            pen = min(20, 4 * len(other_findings))
            exhibits = [
                EvidenceItem(
                    label=next_exhibit_label(),
                    title=f"{f.path}:{f.line}" if f.line else f.path,
                    detail=f.message + (f" -> `{f.snippet}`" if f.snippet else ""),
                    reference=f"{f.path}:{f.line}" if f.line else f.path,
                )
                for f in other_findings[:6]
            ]
            charges.append(
                Charge(
                    code="GC-002",
                    title="Contraband Detected in Pull Request / Diff",
                    severity=sev,
                    penalty=pen,
                    count=len(other_findings),
                    summary=f"{len(other_findings)} diff offense(s) across {dr.files_changed} changed file(s) (+{dr.insertions}/-{dr.deletions}).",
                    prosecutor_line="Debug prints, silenced linters, or untested mega-diffs — right under the reviewer's nose!",
                    defense_line="Your Honor, `console.log('here 2')` is the purest form of observability!",
                    exhibits=exhibits,
                )
            )
            sentences.append(
                SentenceOrder(
                    priority="HIGH" if sev == "FELONY" else "MEDIUM",
                    humorous_order="Strip all contraband from the diff before approaching the merge button.",
                    actionable_fix="Clean debug leftovers, add tests for modified code, and split oversized diffs.",
                    target=f"{dr.base_ref}...{dr.head_ref}",
                )
            )

    # 2. Contempt of Commit Message (low-effort commit subjects)
    if forensics.low_effort_commits:
        cnt = len(forensics.low_effort_commits)
        ratio = cnt / total_nm
        if cnt >= 2 or ratio >= 0.15:
            sev = "FELONY" if (ratio >= 0.35 or cnt >= 15) else "MISDEMEANOR"
            pen = min(18, max(4, int(ratio * 32) + (3 if cnt >= 10 else 0)))
            exhibits = [
                EvidenceItem(
                    label=next_exhibit_label(),
                    title=f"`{c.short_sha}` by {c.author_name}",
                    detail=f'Committed "{c.subject}" (+{c.insertions}/-{c.deletions} across {c.files_changed} file(s))',
                    reference=c.short_sha,
                )
                for c in forensics.low_effort_commits[:4]
            ]
            charges.append(
                Charge(
                    code="GC-101",
                    title="Contempt of Commit Message",
                    severity=sev,
                    penalty=pen,
                    count=cnt,
                    summary=f"{cnt} commit(s) ({int(ratio * 100)}%) have cryptic, one-word, or zero-context messages.",
                    prosecutor_line=f"Exhibit shows the defendant describing actual production changes as \"{forensics.low_effort_commits[0].subject}\".",
                    defense_line="Your Honor, the code is 'self-documenting'! Who even reads `git log` during an outage?!",
                    exhibits=exhibits,
                )
            )
            sentences.append(
                SentenceOrder(
                    priority="MEDIUM",
                    humorous_order="Revoke one-word commit privileges for 30 days.",
                    actionable_fix="Adopt Conventional Commits or a commit-msg hook explaining *why* a change was made.",
                    target="git history",
                )
            )

    # 3. Witching Hour Coding (00:00 - 04:59 local time)
    if forensics.night_commits:
        cnt = len(forensics.night_commits)
        ratio = cnt / total_nm
        sev = "FELONY" if (cnt >= 10 or ratio >= 0.25) else "MISDEMEANOR"
        pen = min(14, max(3, int(ratio * 24) + (2 if cnt >= 5 else 0)))
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"`{c.short_sha}` at {c.timestamp[11:16]} ({c.author_name})",
                detail=f'"{c.subject}"',
                reference=c.short_sha,
            )
            for c in forensics.night_commits[:4]
        ]
        charges.append(
            Charge(
                code="GC-102",
                title="Operating Heavy Git Machinery While Sleep-Deprived",
                severity=sev,
                penalty=pen,
                count=cnt,
                summary=f"{cnt} commit(s) ({int(ratio * 100)}%) authored between 00:00 and 04:59 local time.",
                prosecutor_line="Nothing good has ever happened in a codebase at 3:14 AM, Your Honor.",
                defense_line="In my client's defense, Slack was finally quiet and the bugs only come out at night.",
                exhibits=exhibits,
            )
        )
        sentences.append(
            SentenceOrder(
                priority="LOW",
                humorous_order="Mandatory 8 hours of sleep and chamomile tea.",
                actionable_fix="Require daytime peer review before merging late-night commits into protected branches.",
                target="branch protection",
            )
        )

    # 4. Friday Evening Deployment Roulette
    if forensics.friday_commits:
        cnt = len(forensics.friday_commits)
        sev = "FELONY" if cnt >= 5 else "MISDEMEANOR"
        pen = min(12, max(3, cnt * 2))
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"`{c.short_sha}` on Fri {c.timestamp[11:16]} ({c.author_name})",
                detail=f'"{c.subject}" (+{c.insertions}/-{c.deletions})',
                reference=c.short_sha,
            )
            for c in forensics.friday_commits[:4]
        ]
        charges.append(
            Charge(
                code="GC-103",
                title="Reckless Endangerment of the On-Call Weekend",
                severity=sev,
                penalty=pen,
                count=cnt,
                summary=f"{cnt} commit(s) pushed on Friday after 16:00 local time.",
                prosecutor_line="The accused looked directly at Friday 5 PM and whispered, 'What could possibly go wrong?'",
                defense_line="Your Honor, it was a 'tiny one-line config tweak'! Nobody could foresee the cascade!",
                exhibits=exhibits,
            )
        )
        sentences.append(
            SentenceOrder(
                priority="LOW",
                humorous_order="Confiscate deploy keys every Friday at 15:59.",
                actionable_fix="Add a Friday deploy freeze or automated canary/rollback checks for late-week merges.",
                target="release workflow",
            )
        )

    # 5. Panic Spirals (rapid-fire debugging in git)
    if forensics.panic_spirals:
        cnt = len(forensics.panic_spirals)
        sev = "FELONY" if cnt >= 3 or forensics.panic_spirals[0].commit_count >= 7 else "MISDEMEANOR"
        pen = min(14, max(4, cnt * 4))
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"{s.commit_count} commits in {s.duration_minutes}m by {s.author}",
                detail=f"Sequence: {' -> '.join(repr(sub) for sub in s.subjects[:4])}",
                reference=s.shas[0] if s.shas else "",
            )
            for s in forensics.panic_spirals[:3]
        ]
        charges.append(
            Charge(
                code="GC-104",
                title="Debugging in Production / Panic Commit Spiral",
                severity=sev,
                penalty=pen,
                count=cnt,
                summary=f"Detected {cnt} rapid-fire burst(s) of 4+ commits within 15 minutes.",
                prosecutor_line="Witness the classic five-stage grief cycle playing out live in `git log`!",
                defense_line="Your Honor, CI is simply a distributed REPL if you are brave enough!",
                exhibits=exhibits,
            )
        )
        sentences.append(
            SentenceOrder(
                priority="MEDIUM",
                humorous_order="Prescribe local test runs and `git rebase -i`.",
                actionable_fix="Enable squash-merging on PRs and run fast local pre-push checks to avoid CI trial-and-error.",
                target=forensics.panic_spirals[0].focus_file or "PR merge settings",
            )
        )

    # 6. Rage / Despair Commits
    if forensics.rage_commits:
        cnt = len(forensics.rage_commits)
        sev = "MISDEMEANOR" if cnt >= 2 else "INFRACTION"
        pen = min(10, max(2, cnt * 2))
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"`{c.short_sha}` by {c.author_name}",
                detail=f'Screamed into git log: "{c.subject}"',
                reference=c.short_sha,
            )
            for c in forensics.rage_commits[:4]
        ]
        charges.append(
            Charge(
                code="GC-105",
                title="Disturbing the Peace in Commit History",
                severity=sev,
                penalty=pen,
                count=cnt,
                summary=f"{cnt} commit(s) exhibit ALL-CAPS yelling, profanity, or existential despair.",
                prosecutor_line="The git log is an engineering record, not a Victorian fainting couch!",
                defense_line="Your Honor, have YOU ever debugged a webpack/TLS mismatch on a Tuesday?!",
                exhibits=exhibits,
            )
        )

    # 7. Mega-Commit Smuggling
    if forensics.mega_commits:
        cnt = len(forensics.mega_commits)
        sev = "FELONY" if cnt >= 3 else "MISDEMEANOR"
        pen = min(12, max(3, cnt * 3))
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"`{c.short_sha}` (+{c.insertions:,}/-{c.deletions:,}, {c.files_changed} files)",
                detail=f'By {c.author_name}: "{c.subject}"',
                reference=c.short_sha,
            )
            for c in forensics.mega_commits[:3]
        ]
        charges.append(
            Charge(
                code="GC-106",
                title="Grand Theft Diff (Mega-Commit Smuggling)",
                severity=sev,
                penalty=pen,
                count=cnt,
                summary=f"{cnt} commit(s) altered 20+ files or 1,000+ lines in a single blast.",
                prosecutor_line="Nobody can code-review 1,500 lines at once; reviewers just type 'LGTM' and pray!",
                defense_line="Your Honor, it was 'all tightly coupled' and splitting it would have disrupted the vibe!",
                exhibits=exhibits,
            )
        )
        sentences.append(
            SentenceOrder(
                priority="MEDIUM",
                humorous_order="Break giant commits into human-digestible portions.",
                actionable_fix="Keep commits & PRs focused (<400 lines) so `git bisect` and code review remain effective.",
                target="commit hygiene",
            )
        )

    # 8. Revert Whiplash
    if len(forensics.revert_commits) >= 2:
        cnt = len(forensics.revert_commits)
        sev = "FELONY" if cnt >= 5 else "MISDEMEANOR"
        pen = min(12, cnt * 2)
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"`{c.short_sha}` by {c.author_name}",
                detail=f'"{c.subject}"',
                reference=c.short_sha,
            )
            for c in forensics.revert_commits[:4]
        ]
        charges.append(
            Charge(
                code="GC-107",
                title="Chronic Revert Whiplash",
                severity=sev,
                penalty=pen,
                count=cnt,
                summary=f"{cnt} revert commit(s) recorded — high churn of broken landings.",
                prosecutor_line="The git graph looks like a yo-yo operated by someone on three espressos!",
                defense_line="Your Honor, reverting quickly proves world-class incident response velocity!",
                exhibits=exhibits,
            )
        )

    # 9. High Emotional Damage Hotspot Files
    severe_hotspots = [f for f in forensics.most_wanted_files if f.emotional_damage >= 65.0 and f.bugfix_commits >= 2]
    if severe_hotspots:
        top = severe_hotspots[0]
        sev = "FELONY" if top.emotional_damage >= 110 else "MISDEMEANOR"
        pen = min(14, max(4, len(severe_hotspots) * 3))
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"`{f.path}` (Damage: {f.emotional_damage})",
                detail=(
                    f"{f.commits} commits, {f.bugfix_commits} bugfixes, "
                    f"{f.churn:,} lines churned across {len(f.authors)} author(s)"
                ),
                reference=f.path,
            )
            for f in severe_hotspots[:4]
        ]
        charges.append(
            Charge(
                code="GC-201",
                title="Harboring Repeat-Offender Bug-Magnet Hotspots",
                severity=sev,
                penalty=pen,
                count=len(severe_hotspots),
                summary=f"{len(severe_hotspots)} file(s) combine heavy churn with repeated bugfixes; top suspect `{top.path}`.",
                prosecutor_line=f"`{top.path}` has caused more emotional damage than a surprise production migration!",
                defense_line="Your Honor, that file is simply 'mission critical' and deeply misunderstood!",
                exhibits=exhibits,
            )
        )
        sentences.append(
            SentenceOrder(
                priority="HIGH",
                humorous_order=f"Place `{top.path}` into court-ordered refactoring therapy.",
                actionable_fix=f"Decompose `{top.path}` into smaller well-tested modules to curb defect churn.",
                target=top.path,
            )
        )

    # 10. Bus Factor & Code Monopolies
    if forensics.bus_factor == 1 and len(forensics.suspects) >= 2 and forensics.non_merge_commits >= 10:
        top_owner, top_cnt = forensics.bus_factor_authors[0]
        share = int((top_cnt / total_nm) * 100)
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"Bus Factor = 1 ({top_owner})",
                detail=f"Authors {top_cnt}/{total_nm} commits ({share}%) in this repository.",
                reference=top_owner,
            )
        ]
        for mf in forensics.monopoly_files[:3]:
            exhibits.append(
                EvidenceItem(
                    label=next_exhibit_label(),
                    title=f"Monopoly on `{mf.path}`",
                    detail=f"{mf.top_author} owns {int(mf.top_author_share * 100)}% of {mf.commits} commits.",
                    reference=mf.path,
                )
            )
        charges.append(
            Charge(
                code="GC-202",
                title="Illegal Knowledge Monopoly (Bus Factor = 1)",
                severity="FELONY",
                penalty=12,
                count=max(1, len(forensics.monopoly_files)),
                summary=f"Single contributor ({top_owner}) holds {share}% of commit history across a multi-author repo.",
                prosecutor_line=f"If {top_owner} wins the lottery tomorrow, this entire repo becomes a museum exhibit!",
                defense_line="Your Honor, we have 'tribal knowledge' and a 2021 Confluence page!",
                exhibits=exhibits,
            )
        )
        sentences.append(
            SentenceOrder(
                priority="HIGH",
                humorous_order=f"Forbid {top_owner} from taking an undocumented sabbatical.",
                actionable_fix="Rotate code reviews, pair on monopolized modules, and document core architecture.",
                target=forensics.monopoly_files[0].path if forensics.monopoly_files else "team ownership",
            )
        )
    elif forensics.monopoly_files:
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"`{mf.path}`",
                detail=f"{mf.top_author} authored {int(mf.top_author_share * 100)}% of {mf.commits} commits.",
                reference=mf.path,
            )
            for mf in forensics.monopoly_files[:4]
        ]
        charges.append(
            Charge(
                code="GC-202",
                title="Unlicensed Code Landlordism",
                severity="INFRACTION",
                penalty=5,
                count=len(forensics.monopoly_files),
                summary=f"{len(forensics.monopoly_files)} active file(s) are >85% owned by a single author.",
                prosecutor_line="These files have a single landlord and zero backup keys!",
                defense_line="Your Honor, nobody else volunteered to touch that regex parser!",
                exhibits=exhibits,
            )
        )

    # 11. Ancient TODO / FIXME Archaeology
    old_artifacts = [a for a in forensics.ancient_artifacts if a.age_days >= 180]
    if old_artifacts:
        oldest = old_artifacts[0]
        sev = "FELONY" if oldest.age_days >= 730 else "MISDEMEANOR"
        pen = min(12, max(4, len(old_artifacts) * 2 + (4 if oldest.age_days >= 730 else 0)))
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"`{a.path}:{a.line}` — {a.tag} aged {_format_age(a.age_days)}",
                detail=f'By {a.author} ({a.commit_date}): {a.text}',
                reference=f"{a.path}:{a.line}",
            )
            for a in old_artifacts[:4]
        ]
        charges.append(
            Charge(
                code="GC-203",
                title="Abandonment of Ancient TODO / FIXME Artifacts",
                severity=sev,
                penalty=pen,
                count=len(old_artifacts),
                summary=f"{len(old_artifacts)} unresolved TODO/FIXME/HACK comment(s) older than 6 months (oldest: {_format_age(oldest.age_days)}).",
                prosecutor_line=f"That `{oldest.tag}` in `{oldest.path}:{oldest.line}` is old enough to pay taxes!",
                defense_line="Your Honor, 'TODO: fix later' never specified WHICH decade!",
                exhibits=exhibits,
            )
        )
        sentences.append(
            SentenceOrder(
                priority="MEDIUM",
                humorous_order="Excavate and either fix or formally bury ancient TODO fossils.",
                actionable_fix=f"Triage `{oldest.path}:{oldest.line}` and convert long-lived TODOs into tracked issues.",
                target=f"{oldest.path}:{oldest.line}",
            )
        )
    elif len(forensics.ancient_artifacts) >= 5:
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"`{a.path}:{a.line}` ({a.tag})",
                detail=f"{a.text}",
                reference=f"{a.path}:{a.line}",
            )
            for a in forensics.ancient_artifacts[:3]
        ]
        charges.append(
            Charge(
                code="GC-203",
                title="Hoarding Unresolved TODOs",
                severity="INFRACTION",
                penalty=3,
                count=len(forensics.ancient_artifacts),
                summary=f"{len(forensics.ancient_artifacts)} unresolved TODO/FIXME/HACK markers tracked in code.",
                prosecutor_line="The repository is accumulating IOU notes faster than it pays them off.",
                defense_line="Your Honor, those TODOs are aspirational vision boards!",
                exhibits=exhibits,
            )
        )

    # 12. God Files
    huge_files = [(p, loc) for p, loc in forensics.god_files if loc >= 1000]
    if huge_files:
        top_p, top_loc = huge_files[0]
        exhibits = [
            EvidenceItem(
                label=next_exhibit_label(),
                title=f"`{p}` ({loc:,} lines)",
                detail="Monolithic source file exceeding 1,000 lines of code.",
                reference=p,
            )
            for p, loc in huge_files[:3]
        ]
        charges.append(
            Charge(
                code="GC-204",
                title="Harboring an Unregistered God File",
                severity="MISDEMEANOR",
                penalty=min(10, len(huge_files) * 3),
                count=len(huge_files),
                summary=f"{len(huge_files)} file(s) exceed 1,000 lines (largest: `{top_p}` at {top_loc:,} LOC).",
                prosecutor_line=f"Scrolling to the bottom of `{top_p}` qualifies as cardio, Your Honor!",
                defense_line="Your Honor, at least everything is in ONE place — zero import errors!",
                exhibits=exhibits,
            )
        )
        sentences.append(
            SentenceOrder(
                priority="LOW",
                humorous_order=f"Split `{top_p}` before it develops its own gravitational field.",
                actionable_fix=f"Extract cohesive submodules from `{top_p}` ({top_loc:,} LOC).",
                target=top_p,
            )
        )

    # Sort charges by severity then penalty descending
    sev_rank = {"WAR CRIME": 0, "FELONY": 1, "MISDEMEANOR": 2, "INFRACTION": 3}
    charges.sort(key=lambda c: (sev_rank.get(c.severity, 9), -c.penalty, c.code))

    total_penalty = sum(c.penalty for c in charges)
    score = max(0, min(100, 100 - total_penalty))
    grade, verdict_title, verdict_subtitle = _grade_and_verdict(score)

    if not sentences:
        sentences.append(
            SentenceOrder(
                priority="LOW",
                humorous_order="Maintain exemplary behavior and treat the team to good coffee.",
                actionable_fix="No urgent codebase crimes detected — keep up clean commits and test coverage.",
                target=forensics.repo_name,
            )
        )

    opening = persona.opening_template.format(
        repo=forensics.repo_name,
        commits=forensics.total_commits_analyzed,
        branch=forensics.branch,
        charges=len(charges),
    )
    defense_open = persona.defense_opening_template.format(
        repo=forensics.repo_name,
        commits=forensics.total_commits_analyzed,
        branch=forensics.branch,
        charges=len(charges),
    )
    if score >= 85:
        closing = persona.ruling_acquitted
    elif score >= 65:
        closing = persona.ruling_probation
    elif score >= 35:
        closing = persona.ruling_guilty
    else:
        closing = persona.ruling_chaos
    closing = closing.format(repo=forensics.repo_name, charges=len(charges), score=score)

    return TrialVerdict(
        case_number=_case_number(forensics),
        judge_id=persona.judge_id,
        judge_name=persona.name,
        judge_title=persona.title,
        repo_name=forensics.repo_name,
        score=score,
        grade=grade,
        verdict_title=verdict_title,
        verdict_subtitle=verdict_subtitle,
        opening_statement=opening,
        defense_opening=defense_open,
        closing_ruling=closing,
        charges=charges,
        sentences=sentences,
        forensics=forensics,
    )
