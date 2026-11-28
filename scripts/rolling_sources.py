#!/usr/bin/env python3
"""Build a rolling bundle from the selected suite and current component sources."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from build_bundle import COMPONENTS, ROOT, run
from workspace import source_url


def component_source(name, destination, prepared):
    source = prepared / name if prepared else destination
    if prepared:
        destination.symlink_to(source, target_is_directory=True)
        branch = "main"  # The package recipe checks out this branch for each source.
    else:
        subprocess.run(["git", "clone", "--depth=1", "--no-tags", "--",
                        source_url(name), str(source)], check=True)
        branch = run(["git", "symbolic-ref", "--short", "HEAD"], cwd=source)
    subprocess.run(["git", "submodule", "update", "--init", "--recursive",
                    "--checkout"], cwd=source, check=True)
    head, committed_at = run(["git", "show", "-s", "--format=%H%n%cI", "HEAD"],
                             cwd=source).splitlines()
    print(f"{name}: {branch} {head}", flush=True)
    return name, {"repository": source_url(name), "branch": branch, "commit": head,
                  "committed_at": committed_at}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--prepared-sources", type=Path,
                        help="directory of component checkouts supplied by the package manager")
    args = parser.parse_args()
    cache = ROOT / ".cache"
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rolling-", dir=cache) as directory:
        stage = Path(directory)
        for name in ("install.sh", "uninstall.sh", "VERSION", "LICENSE"):
            shutil.copy2(ROOT / name, stage / name)
        for name in ("bin", "config", "packaging", "scripts"):
            shutil.copytree(ROOT / name, stage / name, ignore=shutil.ignore_patterns("__pycache__"))
        components = stage / "components"
        components.mkdir()
        prepared = args.prepared_sources.resolve() if args.prepared_sources else None
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = [pool.submit(component_source, name, components / name, prepared)
                    for name in COMPONENTS]
            records = dict(job.result() for job in jobs)
        head, committed_at = run(["git", "show", "-s", "--format=%H%n%cI", "HEAD"]).splitlines()
        # Use commit dates so the same source selection does not get a new identity on every build.
        lock = {"schema": 2, "updated_at": max([committed_at, *(
            record["committed_at"] for record in records.values())]), "components": records}
        (stage / "dependencies.lock.json").write_text(json.dumps(lock, indent=2) + "\n")
        (stage / "ROLLING").write_text(head + "\n")
        subprocess.run([sys.executable, str(stage / "scripts/build_bundle.py"),
                        "--output", str(args.output.resolve())], cwd=stage, check=True)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"rolling bundle: {error}")
