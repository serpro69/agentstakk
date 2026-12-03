"""Upgrade from a released kk whose python3 is older than the floor (design §3).

Released kk runs `python3`. During `kk upgrade` it self-tests the candidate's
guard under that interpreter, stages the candidate, then imports the candidate's
cli.py in-process. The candidate refuses there with the command that finishes
the upgrade through its own dispatcher, which selects a qualifying interpreter.

Set KK_TEST_OLD_PYTHON to an interpreter older than 3.11 (3.9 or 3.10). The
test interpreter and the host's interpreter discovery supply the new side.
"""

import os
import pty
import shlex
import shutil
import subprocess
import sys
import unittest

from test_install import ROOT, InstallFixture


_requested = os.environ.get("KK_TEST_OLD_PYTHON", "")
# The wrapper below is named python3 and first on PATH, so it must exec an absolute path.
OLD_PYTHON = os.path.abspath(shutil.which(_requested) or _requested) if _requested else ""
FINISH = "; finish it with: "


@unittest.skipUnless(OLD_PYTHON, "set KK_TEST_OLD_PYTHON to a Python older than 3.11")
class UpgradeFromRelease(InstallFixture):
    tag = "v0.27.0"

    def setUp(self):
        super().setUp()
        probe = subprocess.run([OLD_PYTHON, "-I", "-c", "import sys; print(sys.version_info < (3, 11))"],
                               capture_output=True, text=True)
        self.assertEqual(probe.stdout.strip(), "True", "KK_TEST_OLD_PYTHON must be older than 3.11")
        tag = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "-q", "--verify", "refs/tags/" + self.tag],
                             capture_output=True, text=True)
        # CI sets KK_TEST_OLD_PYTHON, so a missing tag fails instead of skipping.
        self.assertEqual(tag.returncode, 0, "fetch tag {} to run the transition test".format(self.tag))
        self.release = self.root / "release"
        self.release.mkdir()
        subprocess.run(["bash", "-c", 'git -C "$1" archive "$2" | tar -x -C "$3"', "_",
                        str(ROOT), self.tag, str(self.release)], check=True)
        # Released kk runs plain python3: make that the old interpreter and log
        # each kk start (a release's run.py or the installer's stdin bootstrap).
        self.starts = self.root / "old-python-starts"
        old_bin = self.root / "old-bin"
        old_bin.mkdir()
        wrapper = old_bin / "python3"
        wrapper.write_text('#!/bin/sh\ncase " $* " in *kk/lib/run.py*|*" - "*) printf "%s\\n" "$*" >>{} ;; esac\n'
                           'exec {} "$@"\n'.format(shlex.quote(str(self.starts)), shlex.quote(OLD_PYTHON)))
        wrapper.chmod(0o755)
        # The fixture's vendor shims keep the fake CLIs on the test interpreter,
        # which the new side can also find by its versioned name wherever it is installed.
        versioned = self.root / "versioned-bin"
        versioned.mkdir()
        (versioned / "python3.{}".format(sys.version_info[1])).symlink_to(sys.executable)
        self.env["PATH"] = os.pathsep.join((str(versioned), str(old_bin), self.env["PATH"]))
        # Like test_lifecycle's fixture releases: the candidate exits abruptly
        # after the checkpoint named in $HOME/stop-at, leaving its journal behind.
        with (self.checkout / "kk/lib/state.py").open("a") as stream:
            stream.write("""
import os as _os
_checkpoint = checkpoint
def checkpoint(home, record, step):
    _checkpoint(home, record, step)
    stop = Path(_os.environ["HOME"]) / "stop-at"
    if stop.exists() and stop.read_text() == step:
        _os._exit(79)
""")

    def old_python_started(self):
        started = self.starts.exists() and bool(self.starts.read_text().strip())
        self.starts.unlink(missing_ok=True)
        return started

    def upgrade_under_old_python(self, *source):
        """kk upgrade through the released dispatcher must stop; return the printed command."""
        stopped = subprocess.run([str(self.link), "upgrade", *map(str, source)], env=self.env,
                                 cwd=self.root, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=45)
        self.assertEqual(stopped.returncode, 1, stopped.stdout + stopped.stderr)
        self.assertTrue(self.old_python_started())
        self.assertIn(FINISH, stopped.stderr)
        return stopped.stderr.split(FINISH, 1)[1].rstrip("\n")

    def expected_command(self, release_dir):
        return "KK_HOME={} {} upgrade".format(shlex.quote(str(self.toolbox)),
                                              shlex.quote(str(release_dir / "kk/bin/kk")))

    def finish(self, command, status=0):
        """Run the printed command as a user would, answering the Codex guard prompt."""
        env = dict(self.env)
        del env["KK_HOME"]  # The printed command is complete on its own.
        master, terminal = pty.openpty()
        try:
            os.write(master, b"yes\n")
            finished = subprocess.run(["sh", "-c", command], env=env, cwd=self.root, stdin=terminal,
                                      capture_output=True, text=True, timeout=45)
        finally:
            os.close(terminal)
            os.close(master)
        self.assertEqual(finished.returncode, status, finished.stdout + finished.stderr)
        return finished

    def test_printed_command_finishes_the_upgrade_when_left_to_run(self):
        self.invoke(self.release / "install.sh", "--local", self.release)
        command = self.upgrade_under_old_python("--local", self.checkout)
        version = self.state()["candidate"]["version"]
        self.assertEqual(command, self.expected_command(self.toolbox / "staging" / version))
        self.finish(command)
        record = self.state()
        self.assertEqual((record["active"], record["candidate"]), (version, None))
        self.assertIn("claude: ready", self.invoke(self.link, "status").stdout)

    def test_upgrade_stops_with_the_finishing_command_and_resumes_with_it(self):
        self.invoke(self.release / "install.sh", "--local", self.release)
        released = self.state()["active"]
        self.assertTrue(self.old_python_started())

        # The old interpreter imports the staged candidate and stops before activation.
        command = self.upgrade_under_old_python("--local", self.checkout)
        record = self.state()
        candidate = record["candidate"]
        self.assertEqual(record["active"], released)
        self.assertEqual(candidate["phase"], "staged")
        self.assertNotIn("step", candidate)
        staged = self.toolbox / "staging" / candidate["version"]
        self.assertTrue(staged.is_dir())
        self.assertEqual(command, self.expected_command(staged))

        # Interrupt that activation after placement: staging/<v> becomes
        # releases/<v> while the released dispatcher is still the published one.
        # The candidate's finish_install writes "marketplace" first after "place".
        stop = self.home / "stop-at"
        stop.write_text("marketplace")
        self.finish(command, status=79)
        candidate = self.state()["candidate"]
        self.assertEqual((candidate["phase"], candidate["step"]), ("activating", "marketplace"))
        self.assertFalse(staged.exists())
        placed = self.toolbox / "releases" / candidate["version"]
        self.assertTrue(placed.is_dir())
        # Resuming through the released dispatcher imports the placed candidate.
        command = self.upgrade_under_old_python()
        self.assertEqual(command, self.expected_command(placed))
        stop.unlink()
        self.finish(command)
        record = self.state()
        self.assertEqual(record["active"], candidate["version"])
        self.assertIsNone(record["candidate"])
        self.assertIn("claude: ready", self.invoke(self.link, "status").stdout)

        self.invoke(self.link, "rollback")
        self.assertEqual(self.state()["active"], released)
        self.assertEqual((self.toolbox / "bin/kk").read_bytes(), (self.release / "kk/bin/kk").read_bytes())
        self.old_python_started()  # Discard starts before the restored dispatcher runs.
        self.assertIn("claude: ready", self.invoke(self.link, "status").stdout)
        self.assertTrue(self.old_python_started(), "the restored dispatcher should run the old python3")

        # Rolling forward from the restored release runs the newer release's run.py
        # under the old python3, which names the newer release's own dispatcher.
        self.assertEqual(self.state()["rollback_target"], candidate["version"])
        refused = self.invoke(self.link, "rollback", ok=False)
        self.assertEqual(refused.returncode, 1)
        command = refused.stderr.split("; rerun with: ", 1)[1].rstrip("\n")
        self.assertEqual(command, "KK_HOME={} {} rollback".format(
            shlex.quote(str(self.toolbox)), shlex.quote(str(placed / "kk/bin/kk"))))
        self.finish(command)
        self.assertEqual(self.state()["active"], candidate["version"])


class UpgradeFromV026(UpgradeFromRelease):
    """v0.26.x imports the candidate's cli.py the same way (design Assumption 3)."""

    tag = "v0.26.1"


if __name__ == "__main__":
    unittest.main(verbosity=2)
