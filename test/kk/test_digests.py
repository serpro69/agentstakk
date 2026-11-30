from pathlib import Path
import tempfile
import unittest

from test_install import cli


def bundle(root):
    """A small tree with every entry type and a file longer than any read buffer."""
    (root / ".codex-plugin").mkdir(parents=True)
    (root / ".codex-plugin/plugin.json").write_bytes(b'{"name": "kk-guard", "version": "1.2.3"}\n')
    (root / "scripts").mkdir()
    adapter = root / "scripts/adapter.sh"
    adapter.write_bytes(b"#!/bin/sh\nexit 0\n")
    adapter.chmod(0o755)
    data = root / "data.bin"
    data.write_bytes((bytes(range(256)) * 1200)[:300001])
    data.chmod(0o644)
    (root / "empty").write_bytes(b"")
    (root / "empty").chmod(0o644)
    (root / "link").symlink_to("scripts/adapter.sh")
    return root


class PinnedDigests(unittest.TestCase):
    """Journaled candidates and Codex guard receipts store these digests, so they must not change."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = bundle(Path(temporary.name).resolve() / "bundle")

    def test_release_fingerprint(self):
        self.assertEqual(cli.payload.fingerprint(self.root),
                         "1a56179ee9ec2e6c80664ad354f031b21d932a32527442c34b75a119b49cef31")

    def test_guard_identity(self):
        self.assertEqual(cli.codex_plugins.guard_identity(self.root),
                         "fc8fc38c6a51944594a30a50ca90a3f2efbef597465cf1c40f31cb3f75255b6f")


if __name__ == "__main__":
    unittest.main()
