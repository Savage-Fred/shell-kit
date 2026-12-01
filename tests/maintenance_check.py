"""Exercise Git updates and doctor dispatch without a network or AI sessions."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Helpers(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.env = dict(os.environ, HOME=temp.name, GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=str(self.home / ".gitconfig"),
                        PULL_ALL_OWNER="Example")

    def run_cmd(self, *args, cwd=None, check=True):
        return subprocess.run(args, cwd=cwd or self.home, env=self.env, text=True,
                              capture_output=True, check=check)

    def test_pull(self):
        git = lambda *a, **kw: self.run_cmd("git", *a, **kw)
        git("config", "--global", "user.name", "Fixture")
        git("config", "--global", "user.email", "fixture@example.invalid")
        remote = self.home / "repo.git"
        git("init", "--bare", "-b", "main", remote)
        url = "https://github.com/example/repo.git"
        git("config", "--global", f"url.{remote}.insteadOf", url)
        git("clone", url, "source")
        source = self.home / "source"
        git("commit", "--allow-empty", "-m", "first", cwd=source)
        git("push", "origin", "main", cwd=source)
        root = self.home / "dev"
        root.mkdir()
        for name in ("clean space", "dirty", "ahead", "diverged", "detached", "foreign", "untracked"):
            git("clone", url, root / name)
        git("remote", "set-url", "origin", "https://github.com/elsewhere/repo.git", cwd=root/"foreign")
        git("checkout", "--detach", cwd=root/"detached")
        git("branch", "--unset-upstream", cwd=root/"untracked")
        (root / "dirty" / "uncommitted").touch()
        git("commit", "--allow-empty", "-m", "local", cwd=root / "diverged")
        git("commit", "--allow-empty", "-m", "second", cwd=source)
        git("push", cwd=source)
        git("pull", "--ff-only", cwd=root/"ahead")
        git("commit", "--allow-empty", "-m", "third", cwd=root/"ahead")
        pull = ROOT / "vanilla/pull-all"
        before = git("rev-parse", "HEAD", cwd=root/"clean space").stdout
        preview = self.run_cmd(pull, "--root", root, "--dry-run").stdout
        self.assertIn("WOULD-UPDATE", preview)
        self.assertEqual(before, git("rev-parse", "HEAD", cwd=root/"clean space").stdout)
        output = self.run_cmd(pull, "--root", root).stdout
        for reason in ("uncommitted changes", "1 unpublished, 1 behind", "1 unpublished, 0 behind",
                       "detached HEAD", "no tracking branch", "1 updated", "5 skipped"):
            self.assertIn(reason, output)
        self.assertNotIn(str(root/"foreign"), output)
        self.assertEqual(git("rev-parse", "HEAD", cwd=source).stdout,
                         git("rev-parse", "HEAD", cwd=root/"clean space").stdout)

    def test_doctor(self):
        self.env["PATH"] = f"{self.home}:/usr/bin:/bin"
        for name in ("codex", "agy", "claude"):
            exe = self.home / name
            exe.write_text("#!/bin/sh\n" + (
                "case $1 in --help) echo '  doctor    Check';; doctor) echo called; exit 1;; esac\n"
                if name == "claude" else
                "case $1 in --help) echo '  update    Update';; --version) echo running;; esac\n"))
            exe.chmod(0o755)
        p = self.run_cmd(ROOT/"vanilla/doctor", "claude", "gemini", "chat", "chatgpt", check=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("called", p.stdout)
        self.assertEqual(p.stdout.count("running"), 2)
        self.assertEqual(p.stdout.count("[codex]"), 1)
        self.assertEqual(self.run_cmd(ROOT/"vanilla/doctor", "--help").returncode, 0)


if __name__ == "__main__":
    unittest.main()
