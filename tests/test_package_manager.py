"""Exercise packaged lifecycle guards and shell runtime discovery."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PackagedInstallationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="packaged suite ")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / "home"
        self.home.mkdir()
        self.package = self.runtime(self.base / "usr/share/oh-my-ztty", "package")
        self.commands = self.base / "usr/bin"
        self.commands.mkdir(parents=True)
        shutil.copy2(ROOT / "bin/omztty", self.commands / "omztty")
        (self.base / "usr/lib/oh-my-ztty").mkdir(parents=True)
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("OMZTTY_", "ZSHARD_", "XDG_", "ZDOTDIR"))}
        self.env.update(HOME=str(self.home),
                        XDG_DATA_HOME=str(self.home / ".local/share"),
                        PATH=str(self.commands) + os.pathsep + self.env["PATH"])
        sentinel = self.base / "unexpected-action"
        self.sentinel = sentinel
        for name in ("curl", "uninstall.sh"):
            target = self.commands / name if name == "curl" else self.package / name
            target.write_text("#!/bin/sh\ntouch \"$ACTION_SENTINEL\"\nexit 99\n")
            target.chmod(0o755)
        self.env["ACTION_SENTINEL"] = str(sentinel)
        shutil.copy2(ROOT / "install.sh", self.base / "usr/lib/oh-my-ztty/install.sh")
        (self.commands / "pacman").symlink_to("/bin/true")
        (self.commands / "yay").symlink_to("/bin/false")
        git = self.commands / "git"
        git.write_text('#!/bin/sh\nset -eu\n[ "$1" = clone ]\n'
                       'mkdir -p -- "$6/packaging/aur/oh-my-ztty-git"\n')
        git.chmod(0o755)
        makepkg = self.commands / "makepkg"
        makepkg.write_text('#!/bin/sh\nprintf "%s\\n" "$@" "${PWD##*/}" > "$ACTION_SENTINEL"\n')
        makepkg.chmod(0o755)

    def runtime(self, path, marker):
        (path / "bin").mkdir(parents=True)
        shutil.copy2(ROOT / "bin/omztty", path / "bin/omztty")
        (path / "VERSION").write_text("0.2.2\n")
        (path / "PACKAGE_MANAGER").write_text("pacman\noh-my-ztty-git\n")
        (path / "config/zsh").mkdir(parents=True)
        (path / "config/zsh/.zshrc").write_text(f"typeset -g BOOT_MARKER={marker}\n")
        return path

    def test_packaged_update_uses_the_rolling_system_package(self):
        result = subprocess.run([str(self.commands / "omztty"), "update"],
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.sentinel.read_text(), "-si\noh-my-ztty-git\n")
        self.assertFalse((self.home / ".local/share/oh-my-ztty").exists())

    def test_default_installer_uses_installed_system_package_despite_legacy_user_state(self):
        legacy = self.home / ".local/share/oh-my-ztty"
        legacy.mkdir(parents=True)
        (legacy / ".owner").write_text("oh-my-ztty-v1\n")
        result = subprocess.run(["sh", str(ROOT / "install.sh")], env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.sentinel.read_text(), "-si\noh-my-ztty-git\n")
        self.assertFalse((legacy / "releases").exists())

    def test_packaged_uninstall_leaves_removal_to_pacman(self):
        result = subprocess.run([str(self.commands / "omztty"), "uninstall"],
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("sudo pacman -R oh-my-ztty-git", result.stderr)
        self.assertFalse(self.sentinel.exists())
        self.assertTrue((self.package / "VERSION").is_file())

    def boot(self):
        result = subprocess.run(
            ["zsh", "-dfc", 'source "$1"; print -r -- "$OMZTTY_ROOT"; print -r -- "$BOOT_MARKER"',
             "probe", str(ROOT / "config/home/.zshrc")],
            env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.splitlines()

    def test_system_only_profile_finds_runtime_from_command_symlink(self):
        self.assertEqual(self.boot(), [str(self.package), "package"])

    def test_dangling_legacy_system_root_falls_back_to_relocated_package(self):
        legacy = self.home / ".local/share/oh-my-ztty/current"
        legacy.parent.mkdir(parents=True)
        legacy.symlink_to(self.base / "usr/lib/oh-my-ztty")
        self.assertEqual(self.boot(), [str(self.package), "package"])

    def test_per_user_runtime_keeps_precedence(self):
        user = self.runtime(self.home / ".local/share/oh-my-ztty/current", "user")
        self.assertEqual(self.boot(), [str(user), "user"])

    def test_explicit_runtime_is_preserved(self):
        explicit = self.runtime(self.base / "explicit runtime", "explicit")
        self.env["OMZTTY_ROOT"] = str(explicit)
        self.assertEqual(self.boot(), [str(explicit), "explicit"])


if __name__ == "__main__":
    unittest.main()
