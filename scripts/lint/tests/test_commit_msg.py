"""Tests for commit_msg."""

import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import commit_msg


def quiet_main(argv):
    with contextlib.redirect_stderr(io.StringIO()):
        return commit_msg.main(argv)


class SubjectTest(unittest.TestCase):
    def test_valid(self):
        for subject in (
            "feat: add sign-in form",
            "fix(api): reject expired tokens",
            "feat(auth)!: drop the legacy cookie",
            "ci(deps): bump actions/checkout",
            "Merge pull request #12 from example/branch",
        ):
            self.assertIsNone(commit_msg.subject_problem(subject), subject)

    def test_invalid(self):
        for subject in (
            "",
            "Add sign-in",
            "feature: x",
            "feat:missing space",
            "feat(): empty scope",
            "fix(api) : x",
            "fix(API): x",
            "fix: Reject tokens",
            "fix: reject tokens.",
        ):
            self.assertIsNotNone(commit_msg.subject_problem(subject), subject)

    def test_length(self):
        self.assertIsNone(commit_msg.subject_problem("feat: " + "x" * 66))
        self.assertIn("max 72", commit_msg.subject_problem("feat: " + "x" * 67))

    def test_subject_skips_git_comment_lines(self):
        self.assertEqual(commit_msg.subject_of("# Please enter\n\nfix: x  \n\nbody\n"), "fix: x")


class MainTest(unittest.TestCase):
    def run_file(self, message):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "COMMIT_EDITMSG")
            path.write_text(message, encoding="utf-8")
            return quiet_main([str(path)])

    def test_message_file(self):
        self.assertEqual(self.run_file("docs: update SPEC-001\n\nBody.\n"), 0)
        self.assertEqual(self.run_file("updated stuff\n"), 1)

    def test_title(self):
        self.assertEqual(quiet_main(["--title", "feat(web): add the sign-in screen"]), 0)
        self.assertEqual(quiet_main(["--title", "Sign-in screen"]), 1)

    def test_nothing_to_check(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            commit_msg.main([])

    def test_range_skips_merges(self):
        with tempfile.TemporaryDirectory() as tmp:
            git = ["git", "-C", tmp, "-c", "user.name=dev", "-c", "user.email=dev@example.com"]
            subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
            for message in ("chore: start", "feat: good", "bad subject"):
                subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", message], check=True)
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                self.assertEqual(quiet_main(["--range", "HEAD~2..HEAD~1"]), 0)
                self.assertEqual(quiet_main(["--range", "HEAD~2..HEAD"]), 1)
            finally:
                os.chdir(cwd)


class BranchTest(unittest.TestCase):
    def test_valid(self):
        for name in (
            "main",
            "feat/signin-typo-hint",
            "fix/session-expiry",
            "p0-api",
            "dependabot/npm/x-1.2",
            "claude/x",
            "release-please--branches--main",
        ):
            self.assertIsNone(commit_msg.branch_problem(name), name)

    def test_invalid(self):
        for name in ("", "feature/x", "feat/", "feat/Upper", "p5-api", "p0_api", "my-branch", "feat/a/b"):
            self.assertIsNotNone(commit_msg.branch_problem(name), name)

    def test_main_flag(self):
        self.assertEqual(quiet_main(["--branch", "p0-tooling"]), 0)
        self.assertEqual(quiet_main(["--branch", "wip"]), 1)


if __name__ == "__main__":
    unittest.main()
