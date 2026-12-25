<p align="center">
  <img src="assets/banner.svg" alt="git-court — Put your Git repository on trial for its sins" width="100%">
</p>

<p align="center">
  <a href="https://github.com/abtx2323/git-court/actions/workflows/ci.yml"><img src="https://github.com/abtx2323/git-court/actions/workflows/ci.yml/badge.svg" alt="CI Status"></a>
  <img src="https://img.shields.io/badge/dependencies-ZERO-4ade80?style=flat-square" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/python-3.9%2B-3b82f6?style=flat-square" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/telemetry-0%20bytes-facc15?style=flat-square" alt="Zero Telemetry">
  <img src="https://img.shields.io/badge/license-MIT-a855f7?style=flat-square" alt="MIT License">
</p>

> **"All rise. Everything you have ever committed at 3:14 AM can and will be used against you in a court of code."**

**`git-court`** is an unhinged, zero-dependency forensic Git tribunal that puts any repository — or Pull Request — on trial for its version-control crimes.

Static analysis reports are boring and nobody reads them. **`git-court`** uncovers **real engineering risks** (bug-magnet churn hotspots, Bus Factor = 1 monopolies, 4-year-old `FIXME` fossils, panic commit spirals, Friday evening deploy roulette, leaked debug statements, and untested mega-PRs) and prosecutes them with a **Judge, Prosecutor, desperate Defense Attorney, procedural Suspect Mugshots, a 7×24 Crime Clock, an interactive HTML Case File, and a drop-in GitHub Action.**

---

## ✨ Why Teams Actually Use This

| Courtroom Charge | Real Engineering Signal Uncovered |
| :--- | :--- |
| **Harboring Bug-Magnet Hotspots** (`GC-201`) | Ranks files by *Emotional Damage* (`churn × bugfix frequency × reverts × author hot-potato factor`) |
| **Illegal Knowledge Monopoly** (`GC-202`) | Computes repository **Bus Factor** and flags critical files >85% owned by one person |
| **Ancient Artifact Abandonment** (`GC-203`) | Uses `git grep` + `git blame` to excavate the exact age of unresolved `TODO`/`FIXME`/`HACK` comments |
| **Panic Commit Spirals** (`GC-104`) | Detects rapid-fire 4+ commit bursts in 15 minutes ("using CI as a REPL") |
| **Contempt of Commit Message** (`GC-101`) | Flags cryptic history (`wip`, `fix`, `asdf`, `pls work`, `final2`) hurting `git bisect` & incident triage |
| **Witching Hour & Friday Roulette** (`GC-102`, `GC-103`) | Builds a 7×24 **author-local-timezone** Crime Clock (00:00–04:59 & Fri 16:00+) |
| **Grand Theft Diff & God Files** (`GC-106`, `GC-204`) | Spots unreviewable 1,000+ line commits and monolithic 1,000+ LOC files |
| **PR / Diff Contraband** (`GC-001`, `GC-002`) | Catches hardcoded secrets (safely redacted!), `console.log`/`breakpoint()`, silenced linters, & code changes without tests |

- **Zero dependencies** — Pure Python 3.9+ standard library. Installs in <1 second.
- **100% local & offline** — Never sends a single byte of your private codebase anywhere.
- **Witness Protection Mode (`--anonymize`)** — Replaces all real names & emails with deterministic codenames (`Suspect #1 (Velvet Raccoon)`) so you can share roasts publicly without doxxing coworkers.
- **CI Quality Gates** — Supports `--fail-under <score>` and `--strict` (exit code `2`) plus JSON & Markdown output.

---

## ⚡ 10-Second Quick Start

```bash
# Install directly from GitHub (zero third-party dependencies!)
pip install git+https://github.com/abtx2323/git-court.git

# Put the current repository on trial immediately
git-court
```

Or run straight from a clone without even installing:

```bash
git clone https://github.com/abtx2323/git-court.git
PYTHONPATH=git-court/src python3 -m git_court /path/to/any/repo
```

---

## 🔨 Terminal Preview

```text
           _______
          |=======|      ⚖️  S U P R E M E   G I T   T R I B U N A L
          |_______|          ────────────────────────────────────────
             | |             "All rise. Your git log will be used
             | |              against you in a court of code."
          ___|_|___
         [=========]
══════════════════════════════════════════════════════════════════════════════
  CASE NO. 2026-GC-9A4C2F   │   DEFENDANT: billing-service (main @ a91f02b)
  PRESIDING: Hon. Rufus McGavel — Chief Justice of the Supreme Git Tribunal
  EVIDENCE : 412 commits analyzed │ 89 tracked files │ Bus Factor: 1
══════════════════════════════════════════════════════════════════════════════

📜 FORMAL INDICTMENT (4 CHARGE(S))
──────────────────────────────────────────────────────────────────────────────
  Count 1. [FELONY] Contempt of Commit Message [GC-101, -15 pts]
     48 commit(s) (12%) have cryptic, one-word, or zero-context messages.
     Prosecutor: "Exhibit shows the defendant describing production changes as 'pls work'."
     Defense   : "Your Honor, the code is 'self-documenting'! Who even reads git log?!"
       • Exhibit A: `f4c21a9` by Alice — Committed "wip" (+312/-44 across 6 file(s))

  Count 2. [FELONY] Harboring Repeat-Offender Bug-Magnet Hotspots [GC-201, -12 pts]
     Prosecutor: "`src/billing/retry.py` has caused more emotional damage than a surprise migration!"
     Defense   : "Your Honor, that file is simply 'mission critical' and deeply misunderstood!"

╔════════════════════════════════════════════════════════════════════════════╗
║  VERDICT: GUILTY AS CHARGED   │   INNOCENCE SCORE: 54/100 (GRADE D)        ║
║  Significant codebase chaos detected across git history.                   ║
╚════════════════════════════════════════════════════════════════════════════╝
```

---

## 🧭 Commands & Superpowers

| Command | What It Does |
| :--- | :--- |
| `git-court [PATH]` | Full courtroom trial in the terminal (alias for `git-court trial`) |
| `git-court trial --judge chaos --dramatic` | Unleash Judge Chaos-9000 with theatrical line-by-line courtroom playback |
| `git-court diff --base origin/main` | Prosecute your current branch / Pull Request diff for contraband & missing tests |
| `git-court diff --staged` | Put your staged changes on trial right before `git commit` |
| `git-court dossier -o case-file.html` | Generate a **single-file interactive HTML Case File** (dark/light mode, sortable Most Wanted table, SVG mugshots, 7×24 crime clock, native `<dialog>` JSON Evidence Locker) |
| `git-court mugshots` | Print the **ASCII Police Lineup** with deterministic mugshots & developer archetypes |
| `git-court archaeology` | Excavate the **Codebase Archaeology Museum** of oldest `TODO`/`FIXME`/`HACK` fossils |
| `git-court judges` | Meet all 5 presiding Judge Personas |

### Useful Flags

```bash
--judge {gavel,chaos,corporate,shakespeare,wholesome}  # Pick your presiding judge
--format {terminal,markdown,json,html}                 # Export anywhere
--output FILE                                          # Save report to disk
--anonymize                                            # Witness Protection Mode (scrubs names/emails)
--since "6 months ago"                                 # Limit trial window
--max-commits 1500                                     # Cap history depth (0 = unlimited)
--fail-under 70                                        # Exit 2 in CI if score < 70
--strict                                               # Exit 2 in CI on any WAR CRIME or FELONY
--skip-archaeology                                     # Ultra-fast mode (skip git blame scan)
--no-color                                             # Clean plain text (also respects NO_COLOR)
```

---

## 👩‍⚖️ Choose Your Judge Persona

| Flag | Presiding Judge | Vibe |
| :--- | :--- | :--- |
| `--judge gavel` | **Hon. Rufus McGavel** | Classic theatrical courtroom thunder (default) |
| `--judge chaos` | **Judge Chaos-9000** | Unhinged chaotic-neutral gremlin roast energy |
| `--judge corporate` | **Chief Compliance Officer Brenda** | *"Per my last three emails, let's circle back on your 2 AM force push"* |
| `--judge shakespeare` | **Justice William von Blame** | *"Out, damned FIXME! Something is rotten in the state of this branch!"* |
| `--judge wholesome` | **Judge Sunny Compassion** | Gentle therapist-judge who validates your feelings AND still makes you write tests |

---

## 🤖 Drop-In GitHub Action (PR Prosecutor)

Automatically prosecute every Pull Request and post a single clean, auto-updating courtroom verdict comment (plus a full Job Summary):

```yaml
name: Git Court PR Trial

on:
  pull_request:

permissions:
  contents: read
  pull-requests: write

jobs:
  prosecute:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - uses: abtx2323/git-court@main
        with:
          judge: gavel          # gavel | chaos | corporate | shakespeare | wholesome
          mode: diff            # diff (PR changes) | trial (full repo)
          anonymize: "false"    # "true" to redact author names
          strict: "false"       # "true" to fail PR on WAR CRIME / FELONY charges
          # fail-under: "60"    # optional minimum Innocence Score gate
```

---

## 📸 Developer Archetypes (Suspect Booking)

`git-court` profiles contributors from real git forensics and assigns procedural ASCII + SVG mugshots:

- **The Midnight Cowboy** — Ships 25%+ of commits between `00:00` and `04:59` local time
- **The Friday Daredevil** — Pushes code after Friday 4 PM with zero fear of pager duty
- **The One-Word Poet** — Treats commit messages like haikus (`wip`, `fix`, `ok`)
- **The Arsonist & Firefighter** — High bugfix & revert ratio; always first on the scene
- **The Code Landlord** — Holds >85% commit ownership over critical files
- **The Refactor Barbarian** — Deletes more lines than they add; leaves no dead code alive
- **The Weekend Phantom** — Haunts the repository on Saturdays & Sundays
- **The Mega-Drop Smuggler** — Appears briefly, drops 2,000 lines, vanishes into the mist
- **The Suspiciously Normal Dev** — Clean record. Definitely hiding something.

---

## 🧪 Development & Testing

Zero external packages required — even the test suite runs on pure Python stdlib!

```bash
git clone https://github.com/abtx2323/git-court.git
cd git-court
python3 -m unittest discover -s tests -v
```

---

## 🤝 Contributing

Want to add a new Judge Persona, a new forensic charge, or a wilder archetype? See [CONTRIBUTING.md](CONTRIBUTING.md) — bailiffs are standing by for your Pull Request!

## 📄 License

MIT © 2026 [abtx2323](https://github.com/abtx2323)
