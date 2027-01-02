# pre-commit-hooks

Storra's shared pre-commit hooks, one module per hook in `storra_pre_commit_hooks/` (the layout of
`pre-commit/pre-commit-hooks`). Started with `file-token-budget` (STO-1145), which replaced the per-repo
`scripts/check-file-token-budget.{py,mjs}` copies.

## Agent instructions

`CLAUDE.md` is this repository's canonical agent-instructions file. `AGENTS.md`
must remain a symlink to it, never a second copy. Read the repository's relevant
rules and skills before changing code or configuration.

## Working conventions

- Use a git worktree and branch for each piece of work. The primary
  checkout is reference-only. See `.claude/rules/git.md` for worktree conventions.
- Keep changes tightly scoped. Preserve unrelated work in a dirty tree and never
  discard it without explicit approval.
- Run the relevant automated checks. For meaningful changes, run the complete
  project test suite and review the diff before landing it.
- Keep documentation true to the implementation. Put detailed operating
  procedures in repository documentation rather than duplicating them here.
- When a repository's documentation and its existing code disagree, follow the conventions in the existing code for the task in hand, then sort each inconsistency out rather than only reporting it (Ed, 30 Oct 2026). For each one, ask Ed how to proceed - one AskUserQuestion question per inconsistency, naming the doc and the code that disagree, with the options (fix the doc to match the code, change the code to match the doc, or leave it) and your recommendation first - then carry out the answer in the same session. Fix one yourself without asking only when the doc is plainly stale (it names a file, flag or value the code has since replaced) and the fix is to the doc alone. In your final reply, list each inconsistency and what was done about it.

## Shared Claude plugins

This repository registers the internal `storra` marketplace from
[`storra-eng/claude-plugins`](https://github.com/storra-eng/claude-plugins).
The checked-in configuration enables the cross-repository `dev-loop`,
`code-standards`, `agent-ops`, `integrations`, and `herdr` plugins. Add
`database@storra` only when this repository uses a database.

Marketplace updates follow commits to the shared repository. A machine needs
non-interactive GitHub authentication for automatic updates; use
`/plugin marketplace update storra` to refresh immediately.

## Tests cover ZOMB+E

Tests for new or changed behaviour cover each case, in this order (Ed, 2 Jan 2027;
[ZOMBIES](https://blog.wingman-sw.com/tdd-guided-by-zombies)):

- **Zero**: nothing there - empty input, no rows, zero, a just-created object.
- **One**: exactly one item, and going from none to one and back.
- **Many**: several items - order, duplicates, totals, a second page.
- **Boundaries**: each limit - at it, one below, one above (first and last, full, max length, date edges).
- **Exceptions**: each way it can fail - invalid input, a dependency erroring, a limit exceeded.

Skip a case the behaviour cannot have, and say why in the test file or the report.

## Landing work

Work in a `git gtr` worktree and land it straight on the default branch: rebase onto `origin/<default>`, run the local
checks and `/code-review`, then fast-forward push. **No pull request** (Ed, 16 Nov 2026). Dependabot and other bot PRs
still arrive as PRs. Never commit in the main checkout, never force-push the default branch, never `--no-verify`.

## Hook rules

- Stdlib-only Python, one module per hook; no dependencies. Keep the repo free of Storra-specific values: it is meant to be
  consumable by public repos.
- Behaviour changes need a test in `tests/` first. Run `python3 -I -m unittest discover -s tests`.
- Release: land on `main`, tag `vX.Y.Z` (semver; a new generic exemption is minor, a changed rule is major).
  Then bump `rev:` in each consumer's `.pre-commit-config.yaml`.
- Generic exemptions only. A path specific to one repo goes in that repo's `.token-budget-exempt`.
- Consumers: cyrus, hive, skills, claude-plugins, agent-automation, canos, repo-template, storra-mcp (pre-commit); storra (husky
  runs `pre-commit run file-token-budget`).
