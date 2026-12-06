#!/usr/bin/env python3
"""Install and exercise the release in an isolated home."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="oh-my-ztty-smoke-") as temp:
        home = Path(temp) / "home with spaces"
        home.mkdir()
        env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "OMZTTY_SHELL": "zsh",
               "ZSHARD_HOME": str(home / "no-zshard")}
        external_bin = Path(temp) / "external/bin"
        external_bin.mkdir(parents=True)
        env["PATH"] = f"{external_bin}:{env['PATH']}"

        def run(*argv):
            return subprocess.check_output(argv, text=True, env=env, timeout=30)

        install = ("sh", ROOT / "install.sh", "--from", args.archive.resolve(),
                   "--no-desktop", "--no-memory-manager")
        run(*install)
        current = home / ".local/share/oh-my-ztty/current"
        inode = current.lstat().st_ino
        # Simulate links left by an earlier installer and an independently owned tool.
        legacy = home / ".local/bin/ssmcp"
        legacy.symlink_to(current / "bin/ssmcp")
        foreign = home / ".local/bin/zfetch"
        foreign.symlink_to(external_bin / "zfetch")
        run(*install)
        assert not legacy.is_symlink()
        assert foreign.is_symlink()
        assert current.lstat().st_ino == inode
        cli = home / ".local/bin/omztty"
        assert set(cli.parent.iterdir()) == {cli, foreign}
        assert (current / "SYSTEM_TOOLS").is_file()
        assert not (current / "components").exists()
        assert "OMZTTY_SHELL_OK" in run(cli, "shell", "--zsh", "-ic", "print -r -- OMZTTY_SHELL_OK")
        for name, subcommand in (("ztty", "ztty"), ("ssmcp", "ssmcp"), ("zfetch", "info"),
                                 ("zmem", "zmem"), ("zdot", "zdot")):
            assert not (current / "bin" / name).exists()
            external = external_bin / name
            external.write_text(f'#!/bin/sh\nprintf "%s\\n" "external-{name}:$*"\n')
            external.chmod(0o755)
            assert run(cli, subcommand, "probe") == f"external-{name}:probe\n"
        assert run(cli, "ai", "connect", "target") == "external-ssmcp:target\n"
        run(cli, "uninstall")
        assert not current.parent.exists()
        assert not cli.is_symlink()
        assert (external_bin / "ssmcp").is_file()
        assert (external_bin / "ztty").is_file()
        assert foreign.is_symlink()
        print("Verified isolated install, repeat, shell, external tools, and uninstall.")


if __name__ == "__main__":
    main()
