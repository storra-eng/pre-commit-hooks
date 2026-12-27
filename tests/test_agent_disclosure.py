"""An agent session's commit needs an Assisted-by trailer; a human's does not."""

import os
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "storra_pre_commit_hooks", "agent_disclosure.py")
TRAILER = "Assisted-by: Claude Code (model: x, autonomous)"
# Nothing from the session running the suite, nor from a git hook that is running it.
CLEAN = {k: v for k, v in os.environ.items()
         if not k.startswith("GIT_") and k not in ("CLAUDECODE", "CODEX_THREAD_ID", "OPENCODE", "GITHUB_ACTIONS")}
CLEAN.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
CLAUDE = {"CLAUDECODE": "1"}


class Commit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        self.git({}, "init", "-q", check=True)
        for key, value in (("user.name", "t"), ("user.email", "t@t")):
            self.git({}, "config", key, value, check=True)
        hook = os.path.join(self.dir, ".git", "hooks", "commit-msg")
        with open(hook, "w") as f:
            f.write('#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, os.path.abspath(HOOK)))
        os.chmod(hook, 0o755)

    def git(self, env, *args, check=False):
        return subprocess.run(["git", *args], cwd=self.dir, env={**CLEAN, **env}, capture_output=True, text=True,
                              check=check)

    def commit(self, env, message, *args):
        return self.git(env, "commit", "--allow-empty", "-m", message, *args)

    def test_agent_commit_without_trailer_rejected_with_the_line_to_add(self):
        for env, agent in ((CLAUDE, "Claude Code"), ({"CODEX_THREAD_ID": "t"}, "Codex"),
                           ({"OPENCODE": "1"}, "OpenCode"), ({**CLAUDE, "OPENCODE": "1"}, "OpenCode")):
            r = self.commit(env, "feat: x")
            self.assertNotEqual(r.returncode, 0, env)
            self.assertIn("Assisted-by: %s (model: <model>, autonomous)" % agent, r.stdout + r.stderr)

    def test_trailer_accepted_above_a_separate_co_author_paragraph(self):
        r = self.commit(CLAUDE, "feat: x\n\n%s\n\nCo-Authored-By: a <a@b>" % TRAILER)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_empty_commented_or_scissored_trailer_rejected(self):
        for message in ("feat: x\n\nAssisted-by:", "feat: x\n\n# " + TRAILER,
                        "feat: x\n\n# ------------------------ >8 ------------------------\n" + TRAILER):
            self.assertNotEqual(self.commit(CLAUDE, message, "--cleanup=strip").returncode, 0, message)

    def test_humans_and_ci_left_alone(self):
        self.assertEqual(self.commit({}, "feat: x").returncode, 0)
        self.assertEqual(self.commit({**CLAUDE, "GITHUB_ACTIONS": "true"}, "feat: y").returncode, 0)

    def test_merge_cherry_pick_and_rebase_in_progress_keep_their_message(self):
        self.commit({}, "base", "-q")
        head = self.git({}, "rev-parse", "HEAD", check=True).stdout
        for state in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "rebase-merge", "rebase-apply"):
            path = os.path.join(self.dir, ".git", state)
            if state.endswith("HEAD"):
                with open(path, "w") as f:
                    f.write(head)
            else:
                os.mkdir(path)
            r = self.commit(CLAUDE, "picked")
            self.assertEqual(r.returncode, 0, "%s: %s" % (state, r.stderr))
            if os.path.isdir(path):
                os.rmdir(path)
            elif os.path.exists(path):
                os.remove(path)


if __name__ == "__main__":
    unittest.main()
