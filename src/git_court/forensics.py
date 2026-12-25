"""Forensic Git analysis engine for git-court.

Runs zero-dependency, read-only local `git` commands to uncover real engineering
hotspots, bus-factor monopolies, ancient TODOs, panic spirals, and PR sins.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import math
import os
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .models import (
    AncientArtifact,
    CommitInfo,
    DiffFinding,
    DiffReport,
    FileOffense,
    ForensicReport,
    PanicSpiral,
    SuspectProfile,
)


class GitCourtError(RuntimeError):
    """Raised when git-court cannot inspect the target repository."""


LOW_EFFORT_MESSAGES = {
    "fix",
    "wip",
    "test",
    "testing",
    "asdf",
    "asdfg",
    "qwerty",
    "tmp",
    "temp",
    "oops",
    "oopsie",
    "idk",
    "stuff",
    "things",
    "update",
    "updates",
    "change",
    "changes",
    "misc",
    "minor",
    "cleanup",
    "clean",
    "refactor",
    "lol",
    "lmao",
    "wtf",
    "pls",
    "please",
    "work",
    "works",
    "working",
    "final",
    "final2",
    "final3",
    "done",
    "ok",
    "okay",
    "yes",
    "no",
    "commit",
    "save",
    "push",
    "try",
    "trying",
    "debug",
    "debugging",
    "hmm",
    "uh",
    "ugh",
    "sigh",
    "sorry",
    "bruh",
    "whoops",
    "yolo",
    "here",
    "more",
    "again",
    "revert",
    "fix typo",
    "typo",
    "small fix",
    "quick fix",
    "more fixes",
    "fix stuff",
    "fix thing",
    "fix things",
    "it works",
    "pls work",
    "please work",
    "make it work",
    "idk anymore",
    "minor tweak",
    "minor fix",
    "tiny fix",
    "bugfix",
    "bug fix",
    "hotfix",
    "tweak",
    "tweaks",
    "fixed",
    "fixing",
    "wip wip",
    "work in progress",
    "commit changes",
    "save work",
    "checkpoint",
    "lint",
    "format",
    "formatting",
}

RAGE_KEYWORDS = re.compile(
    r"\b(wtf|ffs|fml|damn|dammit|hell|cursed|pray|praying|for the love of|"
    r"please god|god why|kill me|hate this|why does|screaming|crying|despair|"
    r"broken again|i give up|burn it|nuke it|shit|fuck|crap|borked)\b",
    re.IGNORECASE,
)

BUGFIX_PATTERN = re.compile(
    r"\b(fix|fixes|fixed|fixing|bug|bugs|bugfix|hotfix|crash|crashes|broken|"
    r"broken|revert|reverts|panic|regression|patch|workaround|oops|oopsie|"
    r"emergency|rollback)\b",
    re.IGNORECASE,
)

REVERT_PATTERN = re.compile(r"^revert\b|\brevert(ed|ing)?\b", re.IGNORECASE)

LOCKFILE_BASENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "cargo.lock",
    "go.sum",
    "composer.lock",
    "gemfile.lock",
    "pipfile.lock",
    "uv.lock",
    "bun.lockb",
    "bun.lock",
}

ANON_ADJECTIVES = [
    "Velvet",
    "Chaotic",
    "Midnight",
    "Phantom",
    "Caffeinated",
    "Quantum",
    "Ferocious",
    "Rogue",
    "Nocturnal",
    "Turbo",
    "Sneaky",
    "Baffled",
    "Electric",
    "Cryptic",
    "Spicy",
    "Spectral",
    "Feral",
    "Cosmic",
]

ANON_NOUNS = [
    "Raccoon",
    "Ferret",
    "Goblin",
    "Opossum",
    "Badger",
    "Wizard",
    "Pigeon",
    "Gremlin",
    "Octopus",
    "Capybara",
    "Marmot",
    "Fox",
    "Crow",
    "Lizard",
    "Walrus",
    "Mantis",
    "Wombat",
    "Pangolin",
]

DIFF_DEBUG_PATTERNS: List[Tuple[str, re.Pattern[str], str]] = [
    ("console.log", re.compile(r"\bconsole\.(log|debug|trace)\s*\("), "Leftover console.log() debug call"),
    ("debugger", re.compile(r"^\s*debugger\s*;?\s*$"), "Stray JavaScript `debugger;` statement"),
    ("breakpoint", re.compile(r"\b(breakpoint\s*\(|pdb\.set_trace\s*\(|ipdb\.set_trace\s*\()"), "Active Python debugger trap"),
    ("binding.pry", re.compile(r"\bbinding\.(pry|irb)\b"), "Active Ruby debugger trap"),
    ("var_dump", re.compile(r"\bvar_dump\s*\("), "Stray PHP var_dump() statement"),
]

DIFF_LINT_SILENCE_PATTERN = re.compile(
    r"(#\s*noqa\b|#\s*type:\s*ignore\b|eslint-disable|@ts-ignore|@ts-nocheck|//\s*nolint|#\[allow\()"
)

DIFF_TODO_PATTERN = re.compile(r"\b(TODO|FIXME|HACK|XXX|KLUDGE|WORKAROUND)\b")

DIFF_SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub Token", re.compile(r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("Private Key Block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (
        "Hardcoded Secret/API Key",
        re.compile(
            r"""(?i)\b(api[_-]?key|secret[_-]?key|access[_-]?token|private[_-]?key)\s*[:=]\s*["'][A-Za-z0-9_\-\/+]{16,}["']"""
        ),
    ),
]

TEST_PATH_PATTERN = re.compile(
    r"(^|/)(tests?|__tests__|spec|specs)/|(\.|_)(test|spec)\.[A-Za-z0-9]+$|test_[^/]+\.py$",
    re.IGNORECASE,
)

CODE_EXTS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".kt", ".swift",
    ".c", ".cc", ".cpp", ".h", ".hpp", ".cs", ".rb", ".php", ".scala", ".dart",
    ".sh", ".bash", ".zsh", ".sql", ".vue", ".svelte",
}


def _run_git(
    repo_path: Path,
    args: Sequence[str],
    *,
    check: bool = True,
    timeout: int = 30,
) -> subprocess.CompletedProcess[str]:
    cmd = ["git", "-C", str(repo_path), *args]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitCourtError("`git` executable not found on PATH.") from exc
    except subprocess.TimeoutExpired as exc:
        raise GitCourtError(f"Git command timed out: {' '.join(args[:4])}") from exc

    if check and proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        raise GitCourtError(f"Git command failed ({' '.join(args[:4])}): {stderr}")
    return proc


def _normalize_git_path(raw_path: str) -> str:
    """Normalize git numstat rename syntax like `src/{a.py => b.py}` -> `src/b.py`."""
    path = raw_path.strip()
    if " => " not in path:
        return path
    brace_match = re.search(r"\{([^{}]*?) => ([^{}]*?)\}", path)
    if brace_match:
        replaced = path[: brace_match.start()] + brace_match.group(2) + path[brace_match.end() :]
        return re.sub(r"//+", "/", replaced).lstrip("/")
    return path.split(" => ")[-1].strip()


def _parse_iso_local_time(iso_str: str, fallback_epoch: int) -> Tuple[int, int]:
    """Return (local_hour, local_weekday) from an ISO 8601 author timestamp."""
    s = iso_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
        return parsed.hour, parsed.weekday()
    except ValueError:
        parsed = dt.datetime.fromtimestamp(fallback_epoch, tz=dt.timezone.utc)
        return parsed.hour, parsed.weekday()


def _is_low_effort_message(subject: str, is_merge: bool) -> bool:
    if is_merge:
        return False
    cleaned = subject.strip()
    if not cleaned:
        return True
    # Strip trailing punctuation/numbers/exclamation for matching e.g. "wip...", "fix 2"
    normalized = re.sub(r"[^a-zA-Z\s]+$", "", cleaned.lower()).strip()
    normalized_no_digits = re.sub(r"[\d\s._!?-]+$", "", cleaned.lower()).strip()
    if normalized in LOW_EFFORT_MESSAGES or normalized_no_digits in LOW_EFFORT_MESSAGES:
        return True
    alnum = re.sub(r"[^a-zA-Z0-9]", "", cleaned)
    if len(alnum) < 4:
        return True
    # Single short word (excluding revert or conventional tags with description)
    words = cleaned.split()
    if len(words) == 1 and len(cleaned) <= 10:
        return True
    return False


def _is_rage_message(subject: str) -> bool:
    if RAGE_KEYWORDS.search(subject):
        return True
    if "!!!" in subject or "???" in subject:
        return True
    letters = [ch for ch in subject if ch.isalpha()]
    if len(letters) >= 8 and all(ch.isupper() for ch in letters):
        return True
    return False


class Anonymizer:
    """Deterministic privacy-preserving alias generator for suspects."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled
        self._map: Dict[str, Tuple[str, str]] = {}

    def alias(self, name: str, email: str = "") -> Tuple[str, str]:
        if not self.enabled:
            return name or "Unknown Suspect", email or ""
        key = (email or name or "unknown").strip().lower()
        if key not in self._map:
            digest = hashlib.sha256(key.encode("utf-8")).digest()
            adj = ANON_ADJECTIVES[digest[0] % len(ANON_ADJECTIVES)]
            noun = ANON_NOUNS[digest[1] % len(ANON_NOUNS)]
            idx = len(self._map) + 1
            codename = f"Suspect #{idx} ({adj} {noun})"
            anon_email = f"suspect-{idx}@redacted.court"
            self._map[key] = (codename, anon_email)
        return self._map[key]

    def codename_for(self, name: str, email: str = "") -> str:
        key = (email or name or "unknown").strip().lower()
        digest = hashlib.sha256(key.encode("utf-8")).digest()
        adj = ANON_ADJECTIVES[digest[0] % len(ANON_ADJECTIVES)]
        noun = ANON_NOUNS[digest[1] % len(ANON_NOUNS)]
        return f"The {adj} {noun}"


def _verify_git_repo(repo_path: Path) -> Tuple[Path, str, str, str]:
    if not repo_path.exists():
        raise GitCourtError(f"Path does not exist: {repo_path}")

    top = _run_git(repo_path, ["rev-parse", "--show-toplevel"], check=False)
    if top.returncode != 0:
        raise GitCourtError(f"Not a Git repository: {repo_path}")

    root = Path(top.stdout.strip())
    repo_name = root.name

    branch_proc = _run_git(root, ["rev-parse", "--abbrev-ref", "HEAD"], check=False)
    branch = branch_proc.stdout.strip() if branch_proc.returncode == 0 else "HEAD"

    head_proc = _run_git(root, ["rev-parse", "--short", "HEAD"], check=False)
    head_sha = head_proc.stdout.strip() if head_proc.returncode == 0 else "0000000"

    return root, repo_name, branch, head_sha


def _parse_git_log(
    root: Path,
    max_commits: int,
    since: Optional[str],
    anonymizer: Anonymizer,
) -> Tuple[List[CommitInfo], Dict[str, Dict[str, object]]]:
    fmt = "%x1e%H%x00%h%x00%aN%x00%aE%x00%aI%x00%at%x00%P%x00%s%x00%b%x1f"
    args = ["log", f"--format={fmt}", "--numstat"]
    if max_commits > 0:
        args.extend(["-n", str(max_commits)])
    if since:
        args.extend(["--since", since])

    proc = _run_git(root, args, check=False, timeout=60)
    if proc.returncode != 0:
        # Empty repo (no commits yet) returns non-zero with "does not have any commits yet"
        if "does not have any commits yet" in proc.stderr or "bad default revision" in proc.stderr:
            return [], {}
        raise GitCourtError(f"Could not read git log: {proc.stderr.strip()}")

    raw = proc.stdout
    if not raw.strip():
        return [], {}

    commits: List[CommitInfo] = []
    file_stats: Dict[str, Dict[str, object]] = {}
    records = raw.split("\x1e")
    for rec in records:
        if not rec.strip():
            continue
        header_part, _, stat_part = rec.partition("\x1f")
        fields = header_part.split("\x00")
        if len(fields) < 9:
            continue
        sha, short_sha, raw_name, raw_email, iso_ts, epoch_s, parents, subject, body = fields[:9]
        try:
            epoch = int(epoch_s.strip())
        except ValueError:
            epoch = 0

        hour, weekday = _parse_iso_local_time(iso_ts, epoch)
        is_merge = len(parents.strip().split()) > 1
        author_name, author_email = anonymizer.alias(raw_name.strip(), raw_email.strip())
        subj_clean = subject.strip()
        is_bugfix = bool(BUGFIX_PATTERN.search(subj_clean))
        is_revert = bool(REVERT_PATTERN.search(subj_clean))

        insertions = 0
        deletions = 0
        touched: List[str] = []
        for line in stat_part.splitlines():
            line = line.strip()
            if not line or "\t" not in line:
                continue
            parts = line.split("\t", 2)
            if len(parts) < 3:
                continue
            ins_s, del_s, raw_path = parts
            path = _normalize_git_path(raw_path)
            touched.append(path)
            ins_n = int(ins_s) if ins_s.isdigit() else 0
            del_n = int(del_s) if del_s.isdigit() else 0
            insertions += ins_n
            deletions += del_n

            if not is_merge:
                entry = file_stats.get(path)
                if entry is None:
                    entry = {
                        "commits": 0,
                        "ins": 0,
                        "dels": 0,
                        "bugfix": 0,
                        "reverts": 0,
                        "authors": Counter(),
                        "last_epoch": epoch,
                    }
                    file_stats[path] = entry
                entry["commits"] = int(entry["commits"]) + 1
                entry["ins"] = int(entry["ins"]) + ins_n
                entry["dels"] = int(entry["dels"]) + del_n
                if is_bugfix:
                    entry["bugfix"] = int(entry["bugfix"]) + 1
                if is_revert:
                    entry["reverts"] = int(entry["reverts"]) + 1
                entry["authors"][author_name] += 1  # type: ignore[index]
                if epoch > int(entry["last_epoch"]):
                    entry["last_epoch"] = epoch

        commits.append(
            CommitInfo(
                sha=sha.strip(),
                short_sha=short_sha.strip(),
                author_name=author_name,
                author_email=author_email,
                timestamp=iso_ts.strip(),
                epoch=epoch,
                hour=hour,
                weekday=weekday,
                subject=subj_clean,
                body=body.strip(),
                is_merge=is_merge,
                files_changed=len(touched),
                insertions=insertions,
                deletions=deletions,
                touched_files=touched,
            )
        )
    return commits, file_stats


def _detect_panic_spirals(commits: Sequence[CommitInfo]) -> List[PanicSpiral]:
    """Find bursts of >=4 commits by the same author within 15 minutes."""
    by_author: Dict[str, List[CommitInfo]] = defaultdict(list)
    for c in commits:
        if not c.is_merge:
            by_author[c.author_name].append(c)

    spirals: List[PanicSpiral] = []
    for author, author_commits in by_author.items():
        ordered = sorted(author_commits, key=lambda c: c.epoch)
        n = len(ordered)
        i = 0
        while i < n:
            j = i
            while j + 1 < n and (ordered[j + 1].epoch - ordered[i].epoch) <= 900:
                j += 1
            window = ordered[i : j + 1]
            if len(window) >= 4:
                duration_min = max(0.1, round((window[-1].epoch - window[0].epoch) / 60.0, 1))
                file_counts = Counter(f for c in window for f in c.touched_files)
                focus_file = file_counts.most_common(1)[0][0] if file_counts else None
                spirals.append(
                    PanicSpiral(
                        author=author,
                        start_timestamp=window[0].timestamp,
                        duration_minutes=duration_min,
                        commit_count=len(window),
                        shas=[c.short_sha for c in window[:6]],
                        subjects=[c.subject for c in window[:5]],
                        focus_file=focus_file,
                    )
                )
                i = j + 1
            else:
                i += 1

    spirals.sort(key=lambda s: (-s.commit_count, s.duration_minutes))
    return spirals[:15]


def _get_tracked_files_and_loc(root: Path) -> Tuple[List[str], Dict[str, int]]:
    proc = _run_git(root, ["ls-files", "-z"], check=False)
    if proc.returncode != 0 or not proc.stdout:
        return [], {}

    files = [f for f in proc.stdout.split("\x00") if f]
    loc_map: Dict[str, int] = {}
    for rel in files:
        if Path(rel).name.lower() in LOCKFILE_BASENAMES:
            continue
        full = root / rel
        try:
            if not full.is_file():
                continue
            size = full.stat().st_size
            if size > 1_500_000:  # skip >1.5MB generated/binary assets
                continue
            with full.open("rb") as fh:
                chunk = fh.read()
                if b"\x00" in chunk[:4096]:
                    continue
                loc_map[rel] = chunk.count(b"\n") + (1 if chunk and not chunk.endswith(b"\n") else 0)
        except OSError:
            continue
    return files, loc_map


def _excavate_ancient_artifacts(
    root: Path,
    anonymizer: Anonymizer,
    max_files: int = 20,
    max_results: int = 20,
) -> List[AncientArtifact]:
    """Find tracked TODO/FIXME/HACK/XXX comments and blame their exact age."""
    proc = _run_git(
        root,
        ["grep", "-n", "-I", "-E", r"\b(TODO|FIXME|HACK|XXX|KLUDGE|WORKAROUND)\b"],
        check=False,
        timeout=20,
    )
    if proc.returncode not in (0, 1) or not proc.stdout:
        return []

    hits_by_file: Dict[str, List[Tuple[int, str, str]]] = defaultdict(list)
    skip_exts = {".md", ".rst", ".txt", ".svg", ".json", ".yml", ".yaml", ".toml", ".xml", ".csv"}
    comment_tag_re = re.compile(
        r"(?:^|\s)(?:#|//|/\*|\*|--|<!--|;)\s*(TODO|FIXME|HACK|XXX|KLUDGE|WORKAROUND)\b(?:\s*[:(\[-]|$)"
    )

    for line in proc.stdout.splitlines():
        parts = line.split(":", 2)
        if len(parts) < 3:
            continue
        path, lineno_s, text = parts
        if not lineno_s.isdigit():
            continue
        # Skip prose docs, minified bundles, and lockfiles
        p_obj = Path(path)
        if (
            p_obj.name.lower() in LOCKFILE_BASENAMES
            or p_obj.suffix.lower() in skip_exts
            or path.endswith(".min.js")
        ):
            continue
        m = comment_tag_re.search(text)
        if not m:
            continue
        clean_text = text.strip()
        if len(clean_text) > 160:
            clean_text = clean_text[:157] + "..."
        hits_by_file[path].append((int(lineno_s), m.group(1), clean_text))

    now_epoch = int(dt.datetime.now(tz=dt.timezone.utc).timestamp())
    artifacts: List[AncientArtifact] = []

    # Sort files deterministically and cap to keep runtime snappy on giant monorepos
    candidate_files = sorted(hits_by_file.keys())[:max_files]
    for path in candidate_files:
        blame_proc = _run_git(root, ["blame", "--porcelain", "--", path], check=False, timeout=15)
        if blame_proc.returncode != 0:
            continue

        # Parse porcelain blame into line -> (sha, author, author_mail, author_time)
        line_meta: Dict[int, Tuple[str, str, str, int]] = {}
        commit_cache: Dict[str, Tuple[str, str, int]] = {}
        cur_sha = ""
        cur_line = 0
        cur_author = ""
        cur_mail = ""
        cur_time = 0

        for bline in blame_proc.stdout.splitlines():
            if bline.startswith("\t"):
                if cur_line > 0 and cur_sha:
                    if cur_sha not in commit_cache:
                        commit_cache[cur_sha] = (cur_author, cur_mail, cur_time)
                    a_name, a_mail, a_time = commit_cache[cur_sha]
                    line_meta[cur_line] = (cur_sha, a_name, a_mail, a_time)
                continue
            header_match = re.match(r"^([0-9a-f]{40}) \d+ (\d+)", bline)
            if header_match:
                cur_sha = header_match.group(1)
                cur_line = int(header_match.group(2))
                if cur_sha in commit_cache:
                    cur_author, cur_mail, cur_time = commit_cache[cur_sha]
                else:
                    cur_author, cur_mail, cur_time = "Unknown", "", now_epoch
            elif bline.startswith("author "):
                cur_author = bline[7:].strip()
            elif bline.startswith("author-mail "):
                cur_mail = bline[12:].strip().strip("<>")
            elif bline.startswith("author-time "):
                try:
                    cur_time = int(bline[12:].strip())
                except ValueError:
                    cur_time = now_epoch

        for lineno, tag, text in hits_by_file[path]:
            sha, raw_author, raw_mail, epoch = line_meta.get(
                lineno, ("0000000", "Unknown", "", now_epoch)
            )
            age_days = max(0, (now_epoch - epoch) // 86400)
            date_str = dt.datetime.fromtimestamp(epoch, tz=dt.timezone.utc).strftime("%Y-%m-%d")
            author_name, _ = anonymizer.alias(raw_author, raw_mail)
            artifacts.append(
                AncientArtifact(
                    path=path,
                    line=lineno,
                    tag=tag,
                    text=text,
                    author=author_name,
                    age_days=age_days,
                    commit_sha=sha[:7],
                    commit_date=date_str,
                )
            )

    artifacts.sort(key=lambda a: (-a.age_days, a.path, a.line))
    return artifacts[:max_results]


def _build_suspect_profiles(
    commits: Sequence[CommitInfo],
    monopoly_files: Sequence[FileOffense],
    anonymizer: Anonymizer,
) -> List[SuspectProfile]:
    non_merge = [c for c in commits if not c.is_merge]
    by_author: Dict[str, List[CommitInfo]] = defaultdict(list)
    email_for: Dict[str, str] = {}
    for c in non_merge:
        by_author[c.author_name].append(c)
        email_for[c.author_name] = c.author_email

    monopoly_counts = Counter(f.top_author for f in monopoly_files)
    profiles: List[SuspectProfile] = []

    for idx, (author, clist) in enumerate(
        sorted(by_author.items(), key=lambda kv: -len(kv[1])), start=1
    ):
        total = len(clist)
        ins = sum(c.insertions for c in clist)
        dels = sum(c.deletions for c in clist)
        night = sum(1 for c in clist if 0 <= c.hour < 5)
        fri_eve = sum(1 for c in clist if c.weekday == 4 and c.hour >= 16)
        weekend = sum(1 for c in clist if c.weekday >= 5)
        fixes = sum(1 for c in clist if BUGFIX_PATTERN.search(c.subject))
        reverts = sum(1 for c in clist if REVERT_PATTERN.search(c.subject))
        one_word = sum(1 for c in clist if _is_low_effort_message(c.subject, False))
        avg_len = round(sum(len(c.subject) for c in clist) / max(1, total), 1)
        mono = monopoly_counts.get(author, 0)

        night_ratio = night / max(1, total)
        fix_ratio = fixes / max(1, total)
        low_effort_ratio = one_word / max(1, total)
        del_ratio = dels / max(1, ins + dels)

        # Assign primary archetype based on strongest forensic signal
        if night >= 2 and night_ratio >= 0.25:
            archetype = "The Midnight Cowboy"
            badge = "NIGHT OWL"
            desc = f"Commits {int(night_ratio * 100)}% of their code between midnight and 5 AM."
        elif fri_eve >= 2 or (fri_eve >= 1 and fri_eve / max(1, total) >= 0.15):
            archetype = "The Friday Daredevil"
            badge = "YOLO DEPLOYER"
            desc = f"Pushed {fri_eve} commit(s) after Friday 4 PM with zero fear of pager duty."
        elif one_word >= 2 and low_effort_ratio >= 0.3:
            archetype = "The One-Word Poet"
            badge = "MINIMALIST"
            desc = f"Average commit message length: {avg_len} chars. Brevity is the soul of chaos."
        elif reverts >= 2 or (fixes >= 3 and fix_ratio >= 0.45):
            archetype = "The Arsonist & Firefighter"
            badge = "HOTFIX HERO"
            desc = f"{int(fix_ratio * 100)}% of commits are bugfixes or reverts. Always on the scene."
        elif mono >= 2:
            archetype = "The Code Landlord"
            badge = "BUS FACTOR RISK"
            desc = f"Holds a >85% monopoly over {mono} file(s). Please never take a vacation."
        elif dels > ins and dels >= 200 and del_ratio > 0.55:
            archetype = "The Refactor Barbarian"
            badge = "CODE SLAYER"
            desc = f"Deleted {dels:,} lines vs {ins:,} added. Leaves no dead code alive."
        elif weekend >= 2 and weekend / max(1, total) >= 0.35:
            archetype = "The Weekend Phantom"
            badge = "NO DAYS OFF"
            desc = f"Haunts the repository on Saturdays & Sundays ({weekend} weekend commits)."
        elif ins >= 1500 and total <= 5:
            archetype = "The Mega-Drop Smuggler"
            badge = "DIFF TITAN"
            desc = f"Drops massive payloads ({ins:,} lines in {total} commits) and vanishes."
        else:
            archetype = "The Suspiciously Normal Dev"
            badge = "ACCOMPLICE"
            desc = "Suspiciously disciplined commit history. Almost certainly hiding something."

        # Gather notorious commits for the rap sheet
        notorious: List[Tuple[str, str]] = []
        for c in clist:
            if (
                _is_rage_message(c.subject)
                or _is_low_effort_message(c.subject, False)
                or REVERT_PATTERN.search(c.subject)
                or (0 <= c.hour < 5)
                or (c.weekday == 4 and c.hour >= 16)
            ):
                notorious.append((c.short_sha, c.subject))
            if len(notorious) >= 4:
                break
        if not notorious and clist:
            notorious.append((clist[0].short_sha, clist[0].subject))

        rap_sheet: List[str] = []
        if night:
            rap_sheet.append(f"{night} witching-hour commit(s) (00:00–04:59)")
        if fri_eve:
            rap_sheet.append(f"{fri_eve} Friday evening commit(s)")
        if one_word:
            rap_sheet.append(f"{one_word} low-effort commit message(s)")
        if reverts:
            rap_sheet.append(f"{reverts} revert commit(s)")
        if mono:
            rap_sheet.append(f"Monopolizes {mono} file(s)")
        if not rap_sheet:
            rap_sheet.append(f"Clean record across {total} commit(s) — under surveillance")

        profiles.append(
            SuspectProfile(
                suspect_id=f"SUSP-{idx:03d}",
                display_name=author,
                email=email_for[author],
                codename=anonymizer.codename_for(author, email_for[author]),
                archetype=archetype,
                archetype_badge=badge,
                archetype_desc=desc,
                commits=total,
                insertions=ins,
                deletions=dels,
                night_commits=night,
                friday_evening_commits=fri_eve,
                weekend_commits=weekend,
                fix_commits=fixes,
                revert_commits=reverts,
                one_word_commits=one_word,
                avg_msg_len=avg_len,
                monopolized_files=mono,
                notorious_commits=notorious,
                rap_sheet=rap_sheet,
            )
        )

    return profiles[:12]


def analyze_diff(
    repo_path: str | Path = ".",
    *,
    base_ref: Optional[str] = None,
    head_ref: str = "HEAD",
    staged: bool = False,
    anonymize: bool = False,
) -> DiffReport:
    """Audit a branch diff, PR range, or local uncommitted changes."""
    root, _, _, _ = _verify_git_repo(Path(repo_path))
    anonymizer = Anonymizer(anonymize)

    if staged:
        diff_args = ["diff", "--cached", "-U0"]
        stat_args = ["diff", "--cached", "--numstat"]
        label_base = "HEAD"
        label_head = "STAGED"
        commits_in_diff: List[CommitInfo] = []
    elif base_ref:
        diff_args = ["diff", "-U0", f"{base_ref}...{head_ref}"]
        stat_args = ["diff", "--numstat", f"{base_ref}...{head_ref}"]
        label_base = base_ref
        label_head = head_ref
        # Also pull commits inside the PR range
        fmt = "%x1e%H%x00%h%x00%aN%x00%aE%x00%aI%x00%at%x00%P%x00%s%x00%b%x1f"
        log_proc = _run_git(
            root,
            ["log", f"{base_ref}..{head_ref}", f"--format={fmt}", "--numstat"],
            check=False,
        )
        commits_in_diff = []
        if log_proc.returncode == 0 and log_proc.stdout.strip():
            for rec in log_proc.stdout.split("\x1e"):
                if not rec.strip():
                    continue
                header_part, _, _ = rec.partition("\x1f")
                fields = header_part.split("\x00")
                if len(fields) < 9:
                    continue
                sha, short_sha, r_name, r_email, iso_ts, ep_s, parents, subj, body = fields[:9]
                ep = int(ep_s) if ep_s.strip().isdigit() else 0
                hr, wd = _parse_iso_local_time(iso_ts, ep)
                aname, aemail = anonymizer.alias(r_name.strip(), r_email.strip())
                commits_in_diff.append(
                    CommitInfo(
                        sha=sha.strip(),
                        short_sha=short_sha.strip(),
                        author_name=aname,
                        author_email=aemail,
                        timestamp=iso_ts.strip(),
                        epoch=ep,
                        hour=hr,
                        weekday=wd,
                        subject=subj.strip(),
                        body=body.strip(),
                        is_merge=len(parents.strip().split()) > 1,
                    )
                )
    else:
        diff_args = ["diff", "-U0", "HEAD"]
        stat_args = ["diff", "--numstat", "HEAD"]
        label_base = "HEAD"
        label_head = "WORKING TREE"
        commits_in_diff = []

    stat_proc = _run_git(root, stat_args, check=False)
    diff_proc = _run_git(root, diff_args, check=False)

    insertions = 0
    deletions = 0
    changed_files: List[str] = []
    if stat_proc.returncode == 0:
        for line in stat_proc.stdout.splitlines():
            parts = line.split("\t", 2)
            if len(parts) < 3:
                continue
            ins_s, del_s, raw_p = parts
            path = _normalize_git_path(raw_p)
            changed_files.append(path)
            if ins_s.isdigit():
                insertions += int(ins_s)
            if del_s.isdigit():
                deletions += int(del_s)

    has_test_changes = any(TEST_PATH_PATTERN.search(p) for p in changed_files)
    has_code_changes = any(
        Path(p).suffix.lower() in CODE_EXTS and not TEST_PATH_PATTERN.search(p)
        for p in changed_files
    )

    findings: List[DiffFinding] = []
    current_file = ""
    current_line = 0

    for line in diff_proc.stdout.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
            continue
        if line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            if m:
                current_line = int(m.group(1))
            continue
        if line.startswith("+") and not line.startswith("+++"):
            added = line[1:]
            is_test_file = bool(TEST_PATH_PATTERN.search(current_file))

            # Check hardcoded secrets (always redact snippet!)
            for secret_name, pat in DIFF_SECRET_PATTERNS:
                if pat.search(added):
                    findings.append(
                        DiffFinding(
                            code="PR-001",
                            severity="WAR CRIME",
                            path=current_file,
                            line=current_line,
                            message=f"Potential {secret_name} detected in added line",
                            snippet="<REDACTED FOR COURT SECURITY>",
                        )
                    )
                    break

            # Check debug leftovers (skip inside tests or self-detectors)
            if not is_test_file:
                for _, pat, desc in DIFF_DEBUG_PATTERNS:
                    if pat.search(added):
                        findings.append(
                            DiffFinding(
                                code="PR-101",
                                severity="MISDEMEANOR",
                                path=current_file,
                                line=current_line,
                                message=desc,
                                snippet=added.strip()[:100],
                            )
                        )
                        break

                if DIFF_LINT_SILENCE_PATTERN.search(added):
                    findings.append(
                        DiffFinding(
                            code="PR-102",
                            severity="INFRACTION",
                            path=current_file,
                            line=current_line,
                            message="Muzzling the linter / type-checker to hide evidence",
                            snippet=added.strip()[:100],
                        )
                    )

                if DIFF_TODO_PATTERN.search(added):
                    findings.append(
                        DiffFinding(
                            code="PR-103",
                            severity="INFRACTION",
                            path=current_file,
                            line=current_line,
                            message="Fresh TODO/FIXME/HACK smuggled into the diff",
                            snippet=added.strip()[:100],
                        )
                    )

            current_line += 1

    total_churn = insertions + deletions
    if total_churn >= 1000:
        findings.append(
            DiffFinding(
                code="PR-201",
                severity="FELONY",
                path="(entire diff)",
                line=0,
                message=f"Attempted smuggling of {total_churn:,} changed lines past code review ('LGTM' bait)",
            )
        )
    elif total_churn >= 500:
        findings.append(
            DiffFinding(
                code="PR-201",
                severity="MISDEMEANOR",
                path="(entire diff)",
                line=0,
                message=f"Hefty diff of {total_churn:,} lines across {len(changed_files)} files",
            )
        )

    if has_code_changes and not has_test_changes:
        findings.append(
            DiffFinding(
                code="PR-202",
                severity="MISDEMEANOR",
                path="(tests)",
                line=0,
                message="Source code modified with zero test files touched ('trust me bro' methodology)",
            )
        )

    return DiffReport(
        base_ref=label_base,
        head_ref=label_head,
        files_changed=len(changed_files),
        insertions=insertions,
        deletions=deletions,
        changed_files=changed_files,
        has_test_changes=has_test_changes,
        has_code_changes=has_code_changes,
        findings=findings,
        commits_in_diff=commits_in_diff,
    )


def analyze_repository(
    repo_path: str | Path = ".",
    *,
    max_commits: int = 1500,
    since: Optional[str] = None,
    anonymize: bool = False,
    skip_archaeology: bool = False,
    diff_base: Optional[str] = None,
    diff_staged: bool = False,
) -> ForensicReport:
    """Run full forensic inspection on a Git repository."""
    root, repo_name, branch, head_sha = _verify_git_repo(Path(repo_path))
    anonymizer = Anonymizer(anonymize)

    commits, exact_file_stats = _parse_git_log(
        root, max_commits=max_commits, since=since, anonymizer=anonymizer
    )
    non_merge = [c for c in commits if not c.is_merge]

    crime_clock: List[List[int]] = [[0 for _ in range(24)] for _ in range(7)]
    night_commits: List[CommitInfo] = []
    friday_commits: List[CommitInfo] = []
    low_effort_commits: List[CommitInfo] = []
    rage_commits: List[CommitInfo] = []
    mega_commits: List[CommitInfo] = []
    revert_commits: List[CommitInfo] = []

    for c in non_merge:
        crime_clock[c.weekday][c.hour] += 1
        if 0 <= c.hour < 5:
            night_commits.append(c)
        if c.weekday == 4 and c.hour >= 16:
            friday_commits.append(c)
        if _is_low_effort_message(c.subject, c.is_merge):
            low_effort_commits.append(c)
        if _is_rage_message(c.subject):
            rage_commits.append(c)
        if c.files_changed >= 20 or c.total_lines >= 1000:
            mega_commits.append(c)
        if REVERT_PATTERN.search(c.subject):
            revert_commits.append(c)

    tracked_files, loc_map = _get_tracked_files_and_loc(root)
    tracked_set = set(tracked_files)
    now_epoch = int(dt.datetime.now(tz=dt.timezone.utc).timestamp())

    file_offenses: List[FileOffense] = []
    for path, stats in exact_file_stats.items():
        if tracked_set and path not in tracked_set:
            continue  # Deleted files don't belong on current Most Wanted list
        commits_cnt = stats["commits"]
        ins = stats["ins"]
        dels = stats["dels"]
        churn = ins + dels
        bugfix = stats["bugfix"]
        reverts = stats["reverts"]
        authors_counter: Counter[str] = stats["authors"]
        last_ep = stats["last_epoch"]
        if not authors_counter:
            continue
        top_author, top_cnt = authors_counter.most_common(1)[0]
        top_share = round(top_cnt / max(1, commits_cnt), 3)

        # Downweight lockfiles so real source code hotspots shine
        is_lock = Path(path).name.lower() in LOCKFILE_BASENAMES
        weight = 0.2 if is_lock else 1.0
        damage = round(
            weight
            * (
                math.log1p(churn) * 4.5
                + bugfix * 9.0
                + reverts * 18.0
                + max(0, len(authors_counter) - 1) * 3.5
                + commits_cnt * 1.8
            ),
            1,
        )
        days_ago = max(0, (now_epoch - last_ep) // 86400) if last_ep else 0
        file_offenses.append(
            FileOffense(
                path=path,
                commits=commits_cnt,
                insertions=ins,
                deletions=dels,
                churn=churn,
                bugfix_commits=bugfix,
                revert_commits=reverts,
                authors=dict(authors_counter.most_common(10)),
                top_author=top_author,
                top_author_share=top_share,
                emotional_damage=damage,
                lines_of_code=loc_map.get(path, 0),
                last_modified_days_ago=days_ago,
            )
        )

    file_offenses.sort(key=lambda f: (-f.emotional_damage, -f.commits, f.path))
    most_wanted = file_offenses[:12]

    # Bus factor calculation across non-merge commits
    author_totals = Counter(c.author_name for c in non_merge)
    bus_factor = 0
    bus_authors: List[Tuple[str, int]] = []
    if author_totals:
        target = sum(author_totals.values()) * 0.5
        running = 0
        for a_name, cnt in author_totals.most_common():
            running += cnt
            bus_factor += 1
            bus_authors.append((a_name, cnt))
            if running >= target:
                break

    monopoly_files = [
        f
        for f in file_offenses
        if f.commits >= 5 and f.top_author_share >= 0.85 and len(author_totals) >= 2
    ][:10]

    god_files = sorted(
        [(p, loc) for p, loc in loc_map.items() if loc >= 500],
        key=lambda x: -x[1],
    )[:10]

    ghost_files = sorted(
        [(f.path, f.last_modified_days_ago) for f in file_offenses if f.last_modified_days_ago >= 365],
        key=lambda x: -x[1],
    )[:10]

    panic_spirals = _detect_panic_spirals(non_merge)
    suspects = _build_suspect_profiles(commits, monopoly_files, anonymizer)

    ancient_artifacts = (
        []
        if skip_archaeology or not commits
        else _excavate_ancient_artifacts(root, anonymizer=anonymizer)
    )

    diff_report: Optional[DiffReport] = None
    if diff_base is not None or diff_staged:
        diff_report = analyze_diff(
            root,
            base_ref=diff_base,
            staged=diff_staged,
            anonymize=anonymize,
        )

    first_date = commits[-1].timestamp[:10] if commits else "N/A"
    last_date = commits[0].timestamp[:10] if commits else "N/A"

    return ForensicReport(
        repo_name=repo_name,
        repo_path=str(root),
        branch=branch,
        head_sha=head_sha,
        total_commits_analyzed=len(commits),
        non_merge_commits=len(non_merge),
        total_files_tracked=len(tracked_files),
        first_commit_date=first_date,
        last_commit_date=last_date,
        anonymized=anonymize,
        crime_clock=crime_clock,
        commits=commits,
        most_wanted_files=most_wanted,
        bus_factor=bus_factor,
        bus_factor_authors=bus_authors,
        monopoly_files=monopoly_files,
        god_files=god_files,
        ghost_files=ghost_files,
        suspects=suspects,
        ancient_artifacts=ancient_artifacts,
        night_commits=night_commits,
        friday_commits=friday_commits,
        low_effort_commits=low_effort_commits,
        rage_commits=rage_commits,
        mega_commits=mega_commits,
        revert_commits=revert_commits,
        panic_spirals=panic_spirals,
        diff_report=diff_report,
    )

