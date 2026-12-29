# Issue #1 (GC-L1): only update git-court's own sticky verdict comment

- Repo: `abtx2323/git-court`
- Issue: #1 — GC-L1: Sticky PR verdict comment updater doesn't verify comment author
- Branch: `fix/issue-1-git-court-sticky-comment` (from `main` @ `0ebc5d897d6a58fd34ebb3b25890abaa0bb6d35d`)
- Date: 2026-12-29 (America/Chicago, CST)

## Problem

`action.yml` selected the first PR comment containing `<!-- git-court-verdict -->`, without checking the author or paginating through comments. If the PATCH of that comment failed, the whole step failed.

## Fix

- Match only comments written by `github-actions[bot]` whose body starts with `<!-- git-court-verdict -->`.
- Add `--paginate` to the comment lookup. `gh` applies `--jq` to each page, and the existing `head -n 1` keeps a single id across all pages.
- If the PATCH fails, post a new comment.

## Tests

`tests/test_action_sticky_comment.py` extracts the sticky-comment script from `action.yml` and runs it with a stubbed `gh`. It covers a spoofed user comment on page 1, the real bot comment on page 2, a bot comment where the marker is not at the start, duplicate bot comments, a failing PATCH, and no comments.

Command: `python3 -m unittest discover -s tests -p test_action_sticky_comment.py -v`

## RED (before the fix, exit 1)

```
test_edits_only_bot_comment_found_on_later_page (test_action_sticky_comment.TestActionStickyComment.test_edits_only_bot_comment_found_on_later_page) ... FAIL
test_falls_back_to_post_when_patch_fails (test_action_sticky_comment.TestActionStickyComment.test_falls_back_to_post_when_patch_fails) ... FAIL
test_posts_new_comment_when_only_untrusted_markers_exist (test_action_sticky_comment.TestActionStickyComment.test_posts_new_comment_when_only_untrusted_markers_exist) ... FAIL
test_posts_new_comment_when_there_are_no_comments (test_action_sticky_comment.TestActionStickyComment.test_posts_new_comment_when_there_are_no_comments) ... ok
test_uses_first_bot_comment_across_pages (test_action_sticky_comment.TestActionStickyComment.test_uses_first_bot_comment_across_pages) ... FAIL

======================================================================
FAIL: test_edits_only_bot_comment_found_on_later_page (test_action_sticky_comment.TestActionStickyComment.test_edits_only_bot_comment_found_on_later_page)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/workspace/fix-2026-12-29-git-court/tests/test_action_sticky_comment.py", line 168, in test_edits_only_bot_comment_found_on_later_page
    self.assertEqual(proc.returncode, 0, proc.stderr)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1 != 0 : HTTP 403: unable to edit comment


======================================================================
FAIL: test_falls_back_to_post_when_patch_fails (test_action_sticky_comment.TestActionStickyComment.test_falls_back_to_post_when_patch_fails)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/workspace/fix-2026-12-29-git-court/tests/test_action_sticky_comment.py", line 198, in test_falls_back_to_post_when_patch_fails
    self.assertEqual(
    ~~~~~~~~~~~~~~~~^
        self.writes(calls),
        ^^^^^^^^^^^^^^^^^^^
    ...<3 lines>...
        ],
        ^^
    )
    ^
AssertionError: Lists differ: [('PA[31 chars]comments/222')] != [('PA[31 chars]comments/222'), ('POST', 'repos/owner/repo/issues/7/comments')]

Second list contains 1 additional elements.
First extra element 1:
('POST', 'repos/owner/repo/issues/7/comments')

- [('PATCH', 'repos/owner/repo/issues/comments/222')]
?                                                   ^

+ [('PATCH', 'repos/owner/repo/issues/comments/222'),
?                                                   ^

+  ('POST', 'repos/owner/repo/issues/7/comments')]

======================================================================
FAIL: test_posts_new_comment_when_only_untrusted_markers_exist (test_action_sticky_comment.TestActionStickyComment.test_posts_new_comment_when_only_untrusted_markers_exist)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/workspace/fix-2026-12-29-git-court/tests/test_action_sticky_comment.py", line 179, in test_posts_new_comment_when_only_untrusted_markers_exist
    self.assertEqual(proc.returncode, 0, proc.stderr)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1 != 0 : HTTP 403: unable to edit comment


======================================================================
FAIL: test_uses_first_bot_comment_across_pages (test_action_sticky_comment.TestActionStickyComment.test_uses_first_bot_comment_across_pages)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/workspace/fix-2026-12-29-git-court/tests/test_action_sticky_comment.py", line 189, in test_uses_first_bot_comment_across_pages
    self.assertEqual(proc.returncode, 0, proc.stderr)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1 != 0 : HTTP 403: unable to edit comment


----------------------------------------------------------------------
Ran 5 tests in 0.757s

FAILED (failures=4)
```

## GREEN (after the fix, exit 0)

```
test_edits_only_bot_comment_found_on_later_page (test_action_sticky_comment.TestActionStickyComment.test_edits_only_bot_comment_found_on_later_page) ... ok
test_falls_back_to_post_when_patch_fails (test_action_sticky_comment.TestActionStickyComment.test_falls_back_to_post_when_patch_fails) ... ok
test_posts_new_comment_when_only_untrusted_markers_exist (test_action_sticky_comment.TestActionStickyComment.test_posts_new_comment_when_only_untrusted_markers_exist) ... ok
test_posts_new_comment_when_there_are_no_comments (test_action_sticky_comment.TestActionStickyComment.test_posts_new_comment_when_there_are_no_comments) ... ok
test_uses_first_bot_comment_across_pages (test_action_sticky_comment.TestActionStickyComment.test_uses_first_bot_comment_across_pages) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.822s

OK
```

## Full suite

Ran in a venv (Python 3.13.5) with `pip install -e .`.

- `python -m unittest discover -s tests -v`: 14 tests, OK, exit 0
- `python -m compileall -q src tests`: exit 0
- `git-court trial --judge chaos --no-color`: exit 0

```
test_edits_only_bot_comment_found_on_later_page (test_action_sticky_comment.TestActionStickyComment.test_edits_only_bot_comment_found_on_later_page) ... ok
test_falls_back_to_post_when_patch_fails (test_action_sticky_comment.TestActionStickyComment.test_falls_back_to_post_when_patch_fails) ... ok
test_posts_new_comment_when_only_untrusted_markers_exist (test_action_sticky_comment.TestActionStickyComment.test_posts_new_comment_when_only_untrusted_markers_exist) ... ok
test_posts_new_comment_when_there_are_no_comments (test_action_sticky_comment.TestActionStickyComment.test_posts_new_comment_when_there_are_no_comments) ... ok
test_uses_first_bot_comment_across_pages (test_action_sticky_comment.TestActionStickyComment.test_uses_first_bot_comment_across_pages) ... ok
test_all_judge_personas_produce_valid_verdicts (test_courtroom.TestCourtroom.test_all_judge_personas_produce_valid_verdicts) ... ok
test_clean_repo_is_acquitted (test_courtroom.TestCourtroom.test_clean_repo_is_acquitted) ... ok
test_anonymize_scrubs_real_identities (test_forensics.TestForensics.test_anonymize_scrubs_real_identities) ... ok
test_chaotic_repo_detection (test_forensics.TestForensics.test_chaotic_repo_detection) ... ok
test_diff_prosecution_detects_contraband_and_redacts_secrets (test_forensics.TestForensics.test_diff_prosecution_detects_contraband_and_redacts_secrets) ... ok
test_empty_repo_handled_gracefully (test_forensics.TestForensics.test_empty_repo_handled_gracefully) ... ok
test_non_git_directory_raises_git_court_error (test_forensics.TestForensics.test_non_git_directory_raises_git_court_error) ... ok
test_cli_subcommands_and_exit_gates (test_renderers.TestRenderersAndCLI.test_cli_subcommands_and_exit_gates) ... ok
test_renderers_and_mugshots (test_renderers.TestRenderersAndCLI.test_renderers_and_mugshots) ... ok

----------------------------------------------------------------------
Ran 14 tests in 1.840s

OK
unittest exit: 0
```
