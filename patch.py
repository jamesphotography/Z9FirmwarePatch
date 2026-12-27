#!/usr/bin/env python3
"""Build selected modular Nikon Z9 C5.32 features from a user-supplied official update package."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True

from features import FEATURE_INFO, FEATURES, PRESETS, build, compatibility
from patches.z9.package import PACKAGE_BYTES, Package, require, require_official_input, sha


def _print_features() -> None:
    print("Available Z9 C5.32 features:")
    for name in FEATURES:
        info = FEATURE_INFO[name]
        print(f"  {name:16s} [{info['status']}]")
        print(f"                   {info['label']}")
        print(f"                   {info['label_zh']}")
    print("\nPresets (--preset):")
    for preset, feats in PRESETS.items():
        print(f"  {preset:16s} -> {' '.join(feats)}")


def _interactive_select() -> list[str]:
    print("1: raw-precapture  / RAW 预拍摄（C15/C30 HE/HE★ + 闪存修复）")
    print("2: af-models       / 五类 AF 优化模型 + QDATA v2")
    print("3: video-quality   / H.265 五档码率 + ProRes LT/Proxy 菜单")
    print("4: log-colour      / Log 三档色彩（N-Log / S-Log3 / Log3G10）")
    print("5: open-gate       / Open Gate 3:2 菜单（实验性）")
    print("6: open-gate-fix   / Open Gate 3:2 + FINAL40 菜单保持修复（仅 QEMU）")
    print("7: final35 preset  / FINAL35 稳定全选（1,2,3,4,5）")
    choice = input("Select numbers separated by commas / 用逗号分隔 [1-6 or 7]: ").strip()
    parts = [v.strip() for v in choice.split(",") if v.strip()]
    require(
        bool(parts)
        and len(parts) == len(set(parts))
        and (parts == ["7"] or all(p in ("1", "2", "3", "4", "5", "6") for p in parts)),
        "Select 1-6 (comma-separated) or 7 for FINAL35 preset",
    )
    if parts == ["7"]:
        return list(PRESETS["final35"])
    return [FEATURES[int(p) - 1] for p in parts]


def _git_provenance(root: Path) -> dict:
    provenance: dict = {"source_commit": None, "source_tree_clean": None}
    try:
        commit = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True
        ).strip()
        dirty = subprocess.check_output(
            ["git", "-C", str(root), "status", "--porcelain"], stderr=subprocess.DEVNULL, text=True
        )
        top = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"], stderr=subprocess.DEVNULL, text=True
        ).strip()
        if Path(top).resolve() == root.resolve():
            provenance.update(source_commit=commit, source_tree_clean=not dirty.strip())
    except (OSError, subprocess.CalledProcessError):
        pass
    return provenance


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("firmware", nargs="?", type=Path, help="User-supplied official Z9 C5.32 firmware Z_9_0532.bin")
    ap.add_argument("--list-features", action="store_true", help="List available features and presets, then exit")
    ap.add_argument("--check", action="store_true", help="Read-only input compatibility and integrity check")
    ap.add_argument("--version", help="Output version NN.NN (e.g. 05.32 or 05.33)")
    ap.add_argument("--tag", default="00", help="2-char internal revision suffix [0-9a-z][0-9]; default 00")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--features", nargs="+", choices=FEATURES, help="Explicit non-empty list of features")
    group.add_argument("--preset", choices=sorted(PRESETS), help="Named feature preset (e.g. final35, photo)")
    group.add_argument("--interactive", action="store_true", help="Choose features interactively")
    ap.add_argument("--output", type=Path, help="New output directory; must not already exist")
    a = ap.parse_args()

    if a.list_features:
        _print_features()
        return

    if not a.firmware:
        ap.error("firmware path is required (or use --list-features)")
    if not a.check and (not a.version or not a.output):
        ap.error("Building requires --version and --output; use --check for read-only inspection")
    if a.check and (a.output or a.version or a.tag != "00" or a.interactive):
        ap.error("--check cannot be combined with output options")

    if a.interactive:
        selected = _interactive_select()
    elif a.preset:
        selected = list(PRESETS[a.preset])
    elif a.features:
        selected = list(a.features)
    else:
        require(a.check, "Choose --features, --preset, or --interactive explicitly")
        selected = list(PRESETS["final35"])

    require(a.firmware.is_file(), "Input must be a regular firmware file")
    require(a.firmware.stat().st_size == PACKAGE_BYTES, f"Unsupported firmware length (expected {PACKAGE_BYTES} bytes)")
    if not a.check:
        require(not a.output.exists(), "Output directory already exists; use a new directory")

    data = a.firmware.read_bytes()
    require_official_input(data)
    package = Package(data)
    profiles, identity = compatibility(package.eg, selected)

    if a.check:
        print(
            json.dumps(
                {
                    "status": "COMPATIBLE",
                    "camera": "Nikon Z 9",
                    "input_sha256": package.sha256,
                    "identity": identity,
                    "features": selected,
                    "composition": profiles["composition"],
                    "modules": package.modules,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    eg, report = build(package.eg, a.version, a.tag, selected)
    module_name = "eg1990_" + a.version.replace(".", "") + a.tag + ".bi"
    packet, checked = package.replace_eg(eg, module_name)
    out_name = "Z_9_" + a.version.replace(".", "") + ".bin"

    from verify import verify_pair

    independent = verify_pair(data, packet, selected, expected_version=a.version, expected_tag=a.tag)

    root = Path(__file__).resolve().parent
    report.update(
        provenance=_git_provenance(root),
        status="BUILT_AND_LOCALLY_VERIFIED",
        camera="Nikon Z 9",
        input_sha256=package.sha256,
        input_filename=a.firmware.name,
        input_bytes=len(data),
        output_sha256=sha(packet),
        output_bytes=len(packet),
        output_filename=out_name,
        output_eg_sha256=sha(eg),
        input_modules=package.modules,
        output_modules=checked.modules,
        independent_verification=independent,
        scope="Selected features plus declared shared resources, identity, and checksums only; untested combinations require camera verification",
    )

    # Create output directory ONLY after full independent verification passes.
    a.output.mkdir(parents=True, exist_ok=False)
    out_file = a.output / out_name
    with out_file.open("xb") as f:
        f.write(packet)
        f.flush()
        os.fsync(f.fileno())
    require(sha(out_file.read_bytes()) == report["output_sha256"], "Output readback mismatch")
    require(sha(a.firmware.read_bytes()) == package.sha256, "Input changed during build")
    with (a.output / "SHA256SUMS.txt").open("x", encoding="utf-8") as f:
        f.write(f"{report['output_sha256']}  {out_name}\n")
    with (a.output / "manifest.json").open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(
        json.dumps(
            {
                "status": report["status"],
                "output": str(out_file),
                "sha256": report["output_sha256"],
                "features": report["features"],
                "input_identity": identity,
                "output_identity": report["output_identity"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ImportError, EOFError) as e:
        raise SystemExit("ERROR: " + str(e))
