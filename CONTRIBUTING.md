# Contributing to `git-court` ⚖️

Welcome to the bar! We welcome Pull Requests, new forensic charges, new Judge Personas, and bug fixes.

## Ground Rules of the Court

1. **Zero external runtime dependencies.** Keep `git-court` pure Python 3.9+ standard library so anyone can run it anywhere in <1 second without dependency headaches.
2. **Real signal under the humor.** Every joke must be anchored in genuinely useful Git/codebase metrics that help developers spot hotspots, knowledge silos, or risky diffs.
3. **100% local & privacy-safe.** Never make network calls during analysis, never echo detected secret values, and always ensure new output fields respect `--anonymize`.
4. **Tests required.** Add unit tests under `tests/` and run the full suite before opening a PR:

```bash
python3 -m unittest discover -s tests -v
```

## Fun Ideas for Contributions

- **New Judge Personas** in `src/git_court/courtroom.py` (e.g. Pirate Admiral, Noir Detective, Gordon Ramsay)
- **New Forensic Charges** (e.g. merge-conflict marker fossils, binary bloat smuggling, copy-paste detection)
- **Pre-commit hook integration** (`git-court diff --staged --strict`)
- **Custom scoring config** (`.gitcourtrc.toml`)

*Note: Every PR to `git-court` is automatically put on trial in CI. Clean up your `console.log`s before approaching the bench!*
