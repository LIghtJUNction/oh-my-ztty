import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DoctorDiagnosticsTest(unittest.TestCase):
    def test_display_diagnostics_cover_native_wayland_and_x11(self):
        with tempfile.TemporaryDirectory(prefix="omztty display doctor ") as temp:
            root = Path(temp)
            bindir = root / "bin"
            bindir.mkdir()
            shutil.copy2(ROOT / "bin/omztty", bindir / "omztty")
            (root / "VERSION").write_text("test-version\n")
            (root / "SYSTEM_TOOLS").write_text("1\n")
            for name in ("ztty", "ssmcp", "zdot", "zfetch", "zmem", "zsh", "git", "zshard"):
                program = bindir / name
                program.write_text("#!/bin/sh\nprintf '%s\\n' '" + name + " test'\n")
                program.chmod(0o755)
            native = bindir / "zrun"
            native.write_text("#!/bin/sh\n[ \"$1\" = --native-shell-version ] && printf '1\\n'\n")
            native.chmod(0o755)
            systemctl = bindir / "systemctl"
            systemctl.write_text("#!/bin/sh\nexit 3\n")
            systemctl.chmod(0o755)
            environment = dict(os.environ, HOME=str(root / "home"),
                               OMZTTY_ZTTY=str(bindir / "ztty"), OMZTTY_ZRUN=str(native),
                               PATH=str(bindir) + os.pathsep + os.environ.get("PATH", ""))
            for name in ("DISPLAY", "WAYLAND_DISPLAY", "WAYLAND_SOCKET"):
                environment.pop(name, None)
            cases = [
                ({}, False, False),
                ({"WAYLAND_DISPLAY": "wayland-test"}, True, False),
                ({"WAYLAND_SOCKET": "7"}, True, False),
                ({"DISPLAY": ":99"}, False, True),
                ({"WAYLAND_DISPLAY": "wayland-test", "DISPLAY": ":99"}, True, True),
            ]
            for displays, wayland, x11 in cases:
                with self.subTest(displays=displays):
                    result = subprocess.run([str(bindir / "omztty"), "doctor"],
                                            env={**environment, **displays},
                                            text=True, capture_output=True, timeout=5)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertEqual("ok   native Wayland display configured" in result.stdout, wayland)
                    self.assertEqual("ok   X11/XWayland display configured" in result.stdout, x11)
                    self.assertEqual("info no graphical display" in result.stdout, not (wayland or x11))
                    self.assertIn("No connection or background service was started.", result.stdout)

            environment.pop("OMZTTY_ZTTY")
            environment["PATH"] = str(bindir)
            for name in ("readlink", "cat", "uname"):
                (bindir / name).symlink_to(shutil.which(name))
            for name in ("ztty", "ssmcp"):
                (bindir / name).unlink()
            result = subprocess.run([str(bindir / "omztty"), "doctor"], env=environment,
                                    text=True, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("info optional ztty is unavailable", result.stdout)
            self.assertIn("info optional ssmcp is unavailable", result.stdout)

    def test_failed_bundled_program_reports_its_loader_error(self):
        with tempfile.TemporaryDirectory(prefix="omztty doctor ") as temp:
            root = Path(temp)
            bindir = root / "bin"
            bindir.mkdir()
            shutil.copy2(ROOT / "bin/omztty", bindir / "omztty")
            (root / "VERSION").write_text("0.0.0\n")
            component = root / "components/zshard"
            component.mkdir(parents=True)
            (component / "zshard.zsh").touch()
            error = "ztty: error while loading shared libraries: libwayland-client.so.0: cannot open shared object file"
            for name in ("ztty", "ssmcp", "zdot", "zfetch", "zmem", "zsh", "git"):
                program = bindir / name
                if name == "ztty":
                    program.write_text("#!/bin/sh\nprintf '%s\\n' '" + error + "' >&2\nexit 127\n")
                else:
                    program.write_text("#!/bin/sh\nprintf '%s\\n' '" + name + " 0.0.0'\n")
                program.chmod(0o755)
            env = dict(os.environ, OMZTTY_ZTTY=str(bindir / "ztty"), PATH=str(bindir) + os.pathsep + os.environ.get("PATH", ""))
            result = subprocess.run([str(bindir / "omztty"), "doctor"],
                                    env=env, text=True, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("fail system ztty\n" + error, result.stdout)
            self.assertIn("ok   ssmcp 0.0.0", result.stdout)
            self.assertIn("ok   zdot 0.0.0", result.stdout)
            self.assertIn("No connection or background service was started.", result.stdout)


if __name__ == "__main__":
    unittest.main()
