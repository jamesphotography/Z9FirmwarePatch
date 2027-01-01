#!/usr/bin/env python3
"""Package the desktop builder for the current system with PyInstaller.

    python -m pip install -r app/requirements-build.txt
    python app/package.py            # -> build/app/dist/

macOS: use a python.org Python 3.11+, not Homebrew's, or the app only runs on your own macOS version.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "build" / "app"
NAME = "Z9FirmwareBuilder"
PHOTO_FEATURES = ("raw-precapture", "af-models")  # video patches are not shipped in the app


def git(*args: str) -> str:
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def license_data() -> list[tuple[Path, str]]:
    """License texts that must travel with every packaged app. The AF models have their own license."""
    models = "LICENSES/expeed7-models"
    return [
        (ROOT / "LICENSE", "."),
        (ROOT / "NOTICE.md", "."),
        *((ROOT / models / name, models) for name in ("LICENSE", "EXCEPTIONS.md", "NOTICE.md")),
    ]


def main() -> None:
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    info = WORK / "build_info.json"
    info.write_text(
        json.dumps({"source_commit": git("rev-parse", "HEAD"), "source_tree_clean": not git("status", "--porcelain")}),
        encoding="utf-8",
    )
    data = [
        (ROOT / "resources" / "input.json", "resources"),
        (ROOT / "resources" / "blobs.json", "resources"),
        *((ROOT / "patches" / "z9" / "blobs" / f"{name}.z9p.gz", "patches/z9/blobs") for name in PHOTO_FEATURES),
        *license_data(),
        (info, "app"),
    ]
    command = [
        sys.executable, "-m", "PyInstaller", str(ROOT / "app" / "z9_builder.py"),
        "--name", NAME, "--windowed", "--noconfirm", "--clean", "--paths", str(ROOT),
        "--distpath", str(WORK / "dist"), "--workpath", str(WORK / "work"), "--specpath", str(WORK),
    ]
    for source, target in data:
        command += ["--add-data", f"{source}{os.pathsep}{target}"]
    if sys.platform == "darwin":
        command += ["--osx-bundle-identifier", "io.github.jamesphotography.z9firmwarebuilder"]
    subprocess.check_call(command)
    print("Packaged:", WORK / "dist")


if __name__ == "__main__":
    main()
