"""Data models for git-court forensic analysis and courtroom verdicts."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class CommitInfo:
    sha: str
    short_sha: str
    author_name: str
    author_email: str
    timestamp: str
    epoch: int
    hour: int
    weekday: int  # 0=Mon .. 6=Sun
    subject: str
    body: str = ""
    is_merge: bool = False
    files_changed: int = 0
    insertions: int = 0
    deletions: int = 0
    touched_files: List[str] = field(default_factory=list)

    @property
    def total_lines(self) -> int:
        return self.insertions + self.deletions


@dataclass
class PanicSpiral:
    author: str
    start_timestamp: str
    duration_minutes: float
    commit_count: int
    shas: List[str]
    subjects: List[str]
    focus_file: Optional[str] = None


@dataclass
class FileOffense:
    path: str
    commits: int
    insertions: int
    deletions: int
    churn: int
    bugfix_commits: int
    revert_commits: int
    authors: Dict[str, int]
    top_author: str
    top_author_share: float
    emotional_damage: float
    lines_of_code: int = 0
    last_modified_days_ago: int = 0


@dataclass
class SuspectProfile:
    suspect_id: str
    display_name: str
    email: str
    codename: str
    archetype: str
    archetype_badge: str
    archetype_desc: str
    commits: int
    insertions: int
    deletions: int
    night_commits: int
    friday_evening_commits: int
    weekend_commits: int
    fix_commits: int
    revert_commits: int
    one_word_commits: int
    avg_msg_len: float
    monopolized_files: int
    notorious_commits: List[Tuple[str, str]] = field(default_factory=list)
    rap_sheet: List[str] = field(default_factory=list)


@dataclass
class AncientArtifact:
    path: str
    line: int
    tag: str
    text: str
    author: str
    age_days: int
    commit_sha: str
    commit_date: str


@dataclass
class DiffFinding:
    code: str
    severity: str  # WAR CRIME | FELONY | MISDEMEANOR | INFRACTION
    path: str
    line: int
    message: str
    snippet: str = ""


@dataclass
class DiffReport:
    base_ref: str
    head_ref: str
    files_changed: int
    insertions: int
    deletions: int
    changed_files: List[str]
    has_test_changes: bool
    has_code_changes: bool
    findings: List[DiffFinding] = field(default_factory=list)
    commits_in_diff: List[CommitInfo] = field(default_factory=list)


@dataclass
class EvidenceItem:
    label: str
    title: str
    detail: str
    reference: str = ""


@dataclass
class Charge:
    code: str
    title: str
    severity: str  # WAR CRIME | FELONY | MISDEMEANOR | INFRACTION
    penalty: int
    count: int
    summary: str
    prosecutor_line: str
    defense_line: str
    exhibits: List[EvidenceItem] = field(default_factory=list)


@dataclass
class SentenceOrder:
    priority: str  # HIGH | MEDIUM | LOW
    humorous_order: str
    actionable_fix: str
    target: str = ""


@dataclass
class ForensicReport:
    repo_name: str
    repo_path: str
    branch: str
    head_sha: str
    total_commits_analyzed: int
    non_merge_commits: int
    total_files_tracked: int
    first_commit_date: str
    last_commit_date: str
    anonymized: bool
    crime_clock: List[List[int]]  # 7 (Mon-Sun) x 24 (00-23)
    commits: List[CommitInfo] = field(default_factory=list)
    most_wanted_files: List[FileOffense] = field(default_factory=list)
    bus_factor: int = 0
    bus_factor_authors: List[Tuple[str, int]] = field(default_factory=list)
    monopoly_files: List[FileOffense] = field(default_factory=list)
    god_files: List[Tuple[str, int]] = field(default_factory=list)
    ghost_files: List[Tuple[str, int]] = field(default_factory=list)
    suspects: List[SuspectProfile] = field(default_factory=list)
    ancient_artifacts: List[AncientArtifact] = field(default_factory=list)
    night_commits: List[CommitInfo] = field(default_factory=list)
    friday_commits: List[CommitInfo] = field(default_factory=list)
    low_effort_commits: List[CommitInfo] = field(default_factory=list)
    rage_commits: List[CommitInfo] = field(default_factory=list)
    mega_commits: List[CommitInfo] = field(default_factory=list)
    revert_commits: List[CommitInfo] = field(default_factory=list)
    panic_spirals: List[PanicSpiral] = field(default_factory=list)
    diff_report: Optional[DiffReport] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TrialVerdict:
    case_number: str
    judge_id: str
    judge_name: str
    judge_title: str
    repo_name: str
    score: int
    grade: str
    verdict_title: str
    verdict_subtitle: str
    opening_statement: str
    defense_opening: str
    closing_ruling: str
    charges: List[Charge]
    sentences: List[SentenceOrder]
    forensics: ForensicReport

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        # Avoid dumping thousands of raw commits into summary JSON; keep top 100
        if len(data["forensics"].get("commits", [])) > 100:
            data["forensics"]["commits"] = data["forensics"]["commits"][:100]
        return data
