#!/usr/bin/env python3
"""Package the suite's scripts and configuration for Linux."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ARCHES = ("x86_64", "aarch64", "any")
LAUNCHERS = ("omztty", "omztty-config", "omztty-dot", "omztty-manage",
             "omztty-setup", "omztty-sync", "omztty-completion")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stage_suite(stage, arch, rolling=False, prefix=None):
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    stage.mkdir(parents=True, exist_ok=True)
    commands = prefix / "bin" if prefix else stage / "bin"
    helpers = prefix / "lib/oh-my-ztty" if prefix else commands
    commands.mkdir(parents=True, exist_ok=True)
    helpers.mkdir(parents=True, exist_ok=True)
    for name in LAUNCHERS:
        destination = (commands if name == "omztty" else helpers) / name
        shutil.copy2(ROOT / "bin" / name, destination)
        destination.chmod(0o755)
    for name in ("LICENSE", "VERSION"):
        shutil.copy2(ROOT / name, stage / name)
    shutil.copy2(ROOT / "install.sh", helpers / "install.sh" if prefix else stage / "install.sh")
    if not prefix:
        shutil.copy2(ROOT / "uninstall.sh", stage / "uninstall.sh")
    shutil.copytree(ROOT / "config", stage / "config", ignore=shutil.ignore_patterns("zmem"))
    shutil.copytree(ROOT / "packaging", stage / "packaging", ignore=shutil.ignore_patterns("aur"))
    version = (stage / "VERSION").read_text().strip()
    (stage / "SYSTEM_TOOLS").write_text("1\n")
    (stage / "PLATFORM").write_text(f"linux-{arch}\n")
    if rolling:
        (stage / "ROLLING").write_text(revision + "\n")
    metadata = {"schema": 3, "suite_version": version, "platform": f"linux-{arch}",
                "suite_commit": revision}
    (stage / "BUILD.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
    if not prefix:
        manifest = [f"{digest(path)}  {path.relative_to(stage).as_posix()}"
                    for path in sorted(stage.rglob("*")) if path.is_file()]
        (stage / "MANIFEST.sha256").write_text("\n".join(manifest) + "\n")
    return version, revision


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arch", choices=ARCHES, default=platform.machine())
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--stage", type=Path, help="stage a system installation under this prefix")
    parser.add_argument("--rolling", action="store_true")
    args = parser.parse_args(argv)
    if args.stage:
        stage_suite(args.stage / "share/oh-my-ztty", args.arch, args.rolling, prefix=args.stage)
        return
    if args.arch == "any":
        parser.error("--arch any requires --stage")
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="oh-my-ztty-build-") as temp:
        stage = Path(temp) / "oh-my-ztty"
        version, revision = stage_suite(stage, args.arch, args.rolling)
        archive = args.output / f"oh-my-ztty-{version}-linux-{args.arch}.tar.gz"
        with archive.open("wb") as out, gzip.GzipFile(fileobj=out, mode="wb", filename="", mtime=0) as gz, tarfile.open(fileobj=gz, mode="w") as tar:
            for path in [stage, *sorted(stage.rglob("*"))]:
                info = tar.gettarinfo(str(path), arcname=str(path.relative_to(stage.parent)))
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                info.mtime = 0
                info.mode = 0o755 if path.is_dir() or path.stat().st_mode & 0o111 else 0o644
                if path.is_file():
                    with path.open("rb") as contents:
                        tar.addfile(info, contents)
                else:
                    tar.addfile(info)
        checksum = digest(archive)
        archive.with_name(archive.name + ".sha256").write_text(f"{checksum}  {archive.name}\n")
        print(json.dumps({"archive": str(archive), "sha256": checksum, "bytes": archive.stat().st_size, "suite_commit": revision}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"bundle: {error}")
