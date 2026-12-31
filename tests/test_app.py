"""Tests for the desktop builder's logic (no window needed)."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import core
from features import FEATURES, PRESETS
from patch import build_files

OFFICIAL = ROOT / "firmware" / "official" / "Z_9_0532.bin"
# The exact file running on the maintainer's camera since 2026-12-31.
PHOTO_SHA256 = "c90785240950a2832d88d525404b19fa8baea060f06db5229b91529fca6d32f0"


class TestCore(unittest.TestCase):
    def test_every_feature_is_described(self) -> None:
        self.assertEqual(set(core.DESCRIPTIONS), set(FEATURES))

    def test_only_photo_preset_counts_as_tested_on_our_camera(self) -> None:
        self.assertEqual(core.evidence(PRESETS["photo"])[0], "camera")
        self.assertEqual(core.evidence(reversed(PRESETS["photo"]))[0], "camera")
        self.assertEqual(core.evidence(PRESETS["final35"])[0], "qemu")
        self.assertEqual(core.evidence(PRESETS["final40-ogtest"])[0], "qemu")
        self.assertEqual(core.evidence(["raw-precapture", "log-colour"])[0], "untested")

    def test_selecting_one_open_gate_clears_the_other(self) -> None:
        self.assertEqual(core.toggle({"open-gate", "af-models"}, "open-gate-fix", True), {"open-gate-fix", "af-models"})
        self.assertEqual(core.toggle({"open-gate-fix"}, "open-gate", True), {"open-gate"})
        self.assertEqual(core.toggle({"af-models"}, "af-models", False), set())

    def test_memory_card_is_refused_as_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp)
            sub = card / "firmware"
            sub.mkdir()
            core.check_output_parent(sub)
            (card / "DCIM").mkdir()
            for target in (card, sub):
                with self.assertRaisesRegex(ValueError, "存储卡"):
                    core.check_output_parent(target)

    def test_output_folder_never_reuses_an_existing_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            now = datetime(2026, 12, 31, 22, 5, 9)
            first = core.output_dir(Path(tmp), now)
            first.mkdir()
            self.assertNotEqual(core.output_dir(Path(tmp), now), first)

    def test_wrong_input_is_explained_in_chinese(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "Z_9_0532.bin"
            bad.write_bytes(b"\0" * 100)
            with self.assertRaisesRegex(ValueError, "官方"):
                core.check_firmware(bad)


@unittest.skipUnless(OFFICIAL.is_file(), "Official firmware/official/Z_9_0532.bin not present")
class TestBuildFiles(unittest.TestCase):
    def test_photo_build_matches_the_firmware_on_the_camera(self) -> None:
        core.check_firmware(OFFICIAL)
        steps: list[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new"
            report = build_files(OFFICIAL, PRESETS["photo"], "05.32", "00", out, progress=steps.append)
            data = (out / "Z_9_0532.bin").read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), PHOTO_SHA256)
            self.assertEqual(report["output_sha256"], PHOTO_SHA256)
            self.assertEqual(json.loads((out / "manifest.json").read_text(encoding="utf-8"))["output_sha256"], PHOTO_SHA256)
            self.assertIn(PHOTO_SHA256, (out / "SHA256SUMS.txt").read_text(encoding="utf-8"))
            with self.assertRaisesRegex(ValueError, "already exists"):
                build_files(OFFICIAL, PRESETS["photo"], "05.32", "00", out)
        self.assertEqual(steps, ["read", "compose", "verify", "write"])


if __name__ == "__main__":
    unittest.main()
