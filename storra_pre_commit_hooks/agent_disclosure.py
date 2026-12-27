"""commit-msg hook: a commit made inside an agent session must carry an Assisted-by trailer. Humans are untouched.

What a git hook sees: CLAUDECODE under Claude Code, CODEX_THREAD_ID under Codex, OPENCODE under OpenCode.
"""

import os
import re
import subprocess
import sys

# Innermost first: an agent launched from a Claude Code shell inherits CLAUDECODE.
AGENTS = (("OPENCODE", "OpenCode"), ("CODEX_THREAD_ID", "Codex"), ("CLAUDECODE", "Claude Code"))
# Merges, and commits being replayed (cherry-pick --continue, a rebase), keep their message.
REPLAYS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "rebase-merge", "rebase-apply")
TRAILER = re.compile(r"^Assisted-by:[ \t]*\S", re.IGNORECASE | re.MULTILINE)
SCISSORS = re.compile(r"^# -+ >8 -+$.*", re.MULTILINE | re.DOTALL)


def replaying():
    args = [a for state in REPLAYS for a in ("--git-path", state)]
    paths = subprocess.run(["git", "rev-parse", *args], capture_output=True, text=True, check=True).stdout
    return any(os.path.exists(p) for p in paths.splitlines())


def has_trailer(message):
    # Only what git will keep: stop at the `commit -v` scissors line. A comment line cannot match ^Assisted-by.
    return bool(TRAILER.search(SCISSORS.sub("", message)))


def main(argv=None):
    path = (sys.argv[1:] if argv is None else argv)[0]
    agent = next((name for var, name in AGENTS if os.environ.get(var)), None)
    # CI bots commit as themselves.
    if agent is None or os.environ.get("GITHUB_ACTIONS") or replaying():
        return 0
    with open(path, encoding="utf-8", errors="replace") as f:
        if has_trailer(f.read()):
            return 0
    print(
        "[commit-msg] agent commit without a disclosure trailer. Add this line to the message, with your model:\n\n"
        "  Assisted-by: %s (model: <model>, autonomous)\n\n"
        "  'supervised' only if a human wrote or reviewed the change line by line; 'model: unknown' only if it\n"
        "  cannot be determined." % agent
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
