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
from patch import build_files

OFFICIAL = ROOT / "firmware" / "official" / "Z_9_0532.bin"
# The exact file running on the maintainer's camera since 2026-12-31.
PHOTO_SHA256 = "c90785240950a2832d88d525404b19fa8baea060f06db5229b91529fca6d32f0"


class TestCore(unittest.TestCase):
    def test_exactly_three_photo_choices(self) -> None:
        self.assertEqual(
            {key: choice.features for key, choice in core.CHOICES.items()},
            {
                "both": ("raw-precapture", "af-models"),
                "pre-raw": ("raw-precapture",),
                "af": ("af-models",),
            },
        )
        self.assertEqual(core.DEFAULT, "both")

    def test_only_the_combined_build_counts_as_camera_tested(self) -> None:
        self.assertEqual([k for k, c in core.CHOICES.items() if c.camera_tested], ["both"])

    def test_package_carries_every_license_and_credits_the_af_models(self) -> None:
        from app.package import license_data

        bundled = {(source.relative_to(ROOT).as_posix(), target) for source, target in license_data()}
        models = "LICENSES/expeed7-models"
        self.assertEqual(
            bundled,
            {("LICENSE", "."), ("NOTICE.md", "."), *((f"{models}/{n}", models) for n in ("LICENSE", "EXCEPTIONS.md", "NOTICE.md"))},
        )
        for source, _ in license_data():
            self.assertTrue(source.is_file(), source)
        notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
        for name in ("YCX81/expeed7-models", "RdWing", "CC BY-NC-SA 4.0"):
            self.assertIn(name, notice)
        self.assertIn("YCX81", core.CHOICES["af"].what)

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
            first = core.output_dir(Path(tmp), now, "both")
            self.assertIn("both", first.name)
            first.mkdir()
            self.assertNotEqual(core.output_dir(Path(tmp), now, "both"), first)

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
            report = build_files(OFFICIAL, core.CHOICES["both"].features, "05.32", "00", out, progress=steps.append)
            data = (out / "Z_9_0532.bin").read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), PHOTO_SHA256)
            self.assertEqual(report["output_sha256"], PHOTO_SHA256)
            self.assertEqual(json.loads((out / "manifest.json").read_text(encoding="utf-8"))["output_sha256"], PHOTO_SHA256)
            self.assertIn(PHOTO_SHA256, (out / "SHA256SUMS.txt").read_text(encoding="utf-8"))
            with self.assertRaisesRegex(ValueError, "already exists"):
                build_files(OFFICIAL, core.CHOICES["both"].features, "05.32", "00", out)
        self.assertEqual(steps, ["read", "compose", "verify", "write"])


if __name__ == "__main__":
    unittest.main()
