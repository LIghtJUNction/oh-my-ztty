"""Exercise activation, recovery, and migration in isolated home directories."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "bin/omztty-dot"
ZDOT = os.environ.get("OMZTTY_ZDOT") or shutil.which("zdot")


@unittest.skipUnless(ZDOT, "requires a built or installed zdot")
class DotGenerations(unittest.TestCase):
    def setUp(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="omztty generations ")))
        self.home = work / "home"
        self.repo = work / "repo"
        self.state = work / "state"
        self.home.mkdir()
        self.repo.mkdir()
        self.manifest = self.repo / "profile.zdot"
        self.source = self.repo / "config"
        self.source.write_text("version 1\n")
        self.manifest.write_text("config\t.conf\n")
        self.target = self.home / ".conf"
        self.target.write_text("original\n")
        self.flags = ["--root", str(self.repo), "--target", str(self.home), "--state-dir", str(self.state)]
        self.env = dict(os.environ, OMZTTY_ZDOT=ZDOT)

    def cli(self, *args, expected=0, command=None):
        command = command or [str(ROOT / "bin/omztty"), "dot"]
        result = subprocess.run([*command, *args, *self.flags, "--json"], env=self.env,
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout) if result.stdout and expected == 0 else result

    def test_add_remove_and_rollback_saved_contents(self):
        self.assertEqual(self.cli("switch", "--dry-run")["entries"][0]["action"], "conflict")
        self.assertFalse(self.state.exists())
        self.cli("switch", expected=2)
        self.assertEqual(self.target.read_text(), "original\n")
        self.assertEqual(self.cli("switch", "--backup")["generation"], 1)
        self.assertFalse(self.target.stat().st_mode & 0o222)
        self.assertEqual(self.cli("switch")["generation"], 1)
        self.source.write_text("version 2\n")
        self.manifest.write_text("config\t.new\n")
        self.assertEqual(self.cli("switch")["generation"], 2)
        self.assertEqual(self.target.read_text(), "original\n")
        self.assertEqual((self.home / ".new").read_text(), "version 2\n")
        self.cli("rollback", expected=2)
        self.assertEqual(self.cli("rollback", "--backup")["generation"], 1)
        self.assertEqual(self.target.read_text(), "version 1\n")
        self.assertFalse((self.home / ".new").exists())
        self.cli("remove")
        self.assertEqual(self.target.read_text(), "original\n")
        self.assertFalse(self.target.is_symlink())

    def test_migrate_moved_repository_preserves_original(self):
        legacy_repo = self.repo.with_name("old repo")
        self.repo.rename(legacy_repo)
        subprocess.run([ZDOT, "apply", "--backup", "--root", str(legacy_repo),
                        "--target", str(self.home), "--state-dir", str(self.state)],
                       check=True, capture_output=True)
        journal, = self.state.iterdir()
        original_inode = (journal / "backups/000").stat().st_ino
        legacy_repo.rename(self.repo)
        legacy_repo.symlink_to(self.repo)
        self.cli("migrate", "--from-root", str(legacy_repo), "--dry-run")
        self.assertTrue(journal.is_dir())
        self.assertEqual(self.cli("migrate", "--from-root", str(legacy_repo))["generation"], 1)
        self.assertFalse(journal.exists())
        self.assertEqual(self.target.read_text(), "version 1\n")
        self.cli("remove")
        self.assertEqual(self.target.read_text(), "original\n")
        self.assertEqual(self.target.stat().st_ino, original_inode)

    def test_refuses_drift_before_changing_other_targets(self):
        self.manifest.write_text("config\t.conf\nconfig\t.second\n")
        self.cli("switch", "--backup")
        self.target.unlink()
        self.target.write_text("replaced externally")
        second = self.home / ".second"
        previous = second.readlink()
        self.source.write_text("version 2\n")
        self.cli("switch", expected=2)
        self.assertEqual(self.target.read_text(), "replaced externally")
        self.assertEqual(second.readlink(), previous)

    def test_interrupted_switch_recovers_before_retry(self):
        self.manifest.write_text("config\t.conf\nconfig\t.second\n")
        self.cli("switch", "--backup")
        self.source.write_text("version 2\n")
        crash = [sys.executable, "-c", """
import os, runpy, sys
main = runpy.run_path(sys.argv[1])["main"]
original = main.__globals__["run_step"]
def stop_after_mutation(step, undo=False):
    original(step, undo)
    os._exit(97)
main.__globals__["run_step"] = stop_after_mutation
main(sys.argv[2:])
""", str(HELPER)]
        self.cli("switch", command=crash, expected=97)
        self.cli("status", expected=2)
        self.source.write_text("version 1\n")
        self.assertEqual(self.cli("switch")["generation"], 1)
        self.assertEqual(self.target.read_text(), "version 1\n")
        self.assertEqual((self.home / ".second").read_text(), "version 1\n")


if __name__ == "__main__":
    unittest.main()
