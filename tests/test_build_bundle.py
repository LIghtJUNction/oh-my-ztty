"""Verify that the release and package stage ship only the suite's files."""
from pathlib import Path
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_bundle.py"
TOOLS = {"ssmcp", "ssmcpd", "zshard", "zrc", "zdot", "zfetch", "zmem", "ztty", "zrun"}


class BundleTests(unittest.TestCase):
    def test_archive_is_reproducible_and_keeps_third_party_tools_external(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            command = [sys.executable, str(SCRIPT), "--rolling", "--arch", "x86_64"]
            first = json.loads(subprocess.check_output(command + ["--output", output / "a"]))
            second = json.loads(subprocess.check_output(command + ["--output", output / "b"]))
            self.assertEqual(first["sha256"], second["sha256"])
            with tarfile.open(first["archive"]) as archive:
                names = {Path(name).relative_to("oh-my-ztty") for name in archive.getnames()}
                self.assertTrue({Path("SYSTEM_TOOLS"), Path("ROLLING"), Path("bin/omztty"),
                                 Path("config/zsh/.zshrc"), Path("MANIFEST.sha256")} <= names)
                self.assertFalse(any(path.parts and path.parts[0] == "components" for path in names))
                self.assertFalse(TOOLS & {p.name for p in names if p.parent == Path("bin")})
                metadata = archive.extractfile("oh-my-ztty/BUILD.json")
                self.assertEqual(json.load(metadata)["suite_commit"], first["suite_commit"])

    def test_packager_can_stage_an_architecture_independent_file_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory) / "usr/share/oh-my-ztty"
            subprocess.run([sys.executable, SCRIPT, "--stage", stage, "--arch", "any"], check=True)
            self.assertEqual((stage / "PLATFORM").read_text(), "linux-any\n")
            subprocess.run(["sha256sum", "--quiet", "-c", "MANIFEST.sha256"], cwd=stage, check=True)
            self.assertFalse((stage / "components").exists())
            self.assertEqual({path.name for path in (stage / "bin").iterdir()},
                             {path.name for path in (ROOT / "bin").glob("omztty*")})
