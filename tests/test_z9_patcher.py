"""Automated tests for the modular Nikon Z9 C5.32 patcher and verifier."""
from __future__ import annotations

import binascii
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from features import FEATURES, PRESETS, build, compatibility, selected_features
from patches.z9.image import COPYBOUND_LO_OFF, EG_VA, Image, decode_public_words, load_blob, public_words
from patches.z9.package import Package, sha
from verify import verify_pair

OFFICIAL = ROOT / "firmware" / "official" / "Z_9_0532.bin"
FINAL35_SHA256 = "d4db760c7bb625fadbe06952b614380f720d4049b3b57b96ce0309d9f1a275d3"
FINAL40_SHA256 = "9598a1830ff14d1bc65b02946e9fb0f7203c98ef3ce7fe68f0b7ca91bf5b27f6"

STOCK_COPY_END = 0x408C2570
ZEROED_WINDOW_START = 0x40C00000


def copy_bound(eg: bytes) -> int:
    """Decode the cold-start copy end address from its MOVZ/MOVK pair."""
    lo, hi = struct.unpack_from("<2I", eg, COPYBOUND_LO_OFF)
    return ((lo >> 5) & 0xFFFF) | (((hi >> 5) & 0xFFFF) << 16)


class TestPureLogic(unittest.TestCase):
    def test_public_words_roundtrip(self) -> None:
        for ver in ("05.32", "05.33", "09.99"):
            enc = public_words(ver)
            self.assertEqual(len(enc), 12)
            self.assertEqual(decode_public_words(enc, 0), ver.encode("ascii") + b"\0")

    def test_mutually_exclusive_open_gate(self) -> None:
        with self.assertRaises(ValueError):
            selected_features(["open-gate", "open-gate-fix"])

    def test_empty_or_duplicate_features_rejected(self) -> None:
        with self.assertRaises(ValueError):
            selected_features([])
        with self.assertRaises(ValueError):
            selected_features(["af-models", "af-models"])


@unittest.skipUnless(OFFICIAL.is_file(), "Official firmware/official/Z_9_0532.bin not present")
class TestOfficialZ9Firmware(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = OFFICIAL.read_bytes()
        cls.pkg = Package(cls.raw)

    def test_zero_key_roundtrip_bit_identical(self) -> None:
        packet, checked = self.pkg.replace_eg(self.pkg.eg, self.pkg.eg_name)
        self.assertEqual(packet, self.raw)
        self.assertEqual(checked.eg, self.pkg.eg)

    def test_forbidden_zero_window_guard(self) -> None:
        img = Image(self.pkg.eg)
        # Find a 4-byte zero span inside 0x40C00000..0x412A817C (eg offset 0xAA0000..0x114817C)
        off = self.pkg.eg.find(b"\0\0\0\0", 0xAA0000, 0x114817C)
        self.assertGreater(off, 0)
        with self.assertRaisesRegex(ValueError, "forbidden window"):
            img.put(off, b"\x01\x02\x03\x04", "forbidden write test")

    def test_reproduce_final35_bit_for_bit(self) -> None:
        eg, _ = build(self.pkg.eg, "05.32", "00", PRESETS["final35"])
        packet, _ = self.pkg.replace_eg(eg, "eg1990_053200.bi")
        self.assertEqual(sha(packet), FINAL35_SHA256)
        res = verify_pair(self.raw, packet, expected_version="05.32", expected_tag="00")
        self.assertEqual(res["status"], "PASS")
        self.assertEqual(res["features"], list(PRESETS["final35"]))
        self.assertEqual(res["cold_start_copy_bound"], "0x40C00000")

    def test_reproduce_final40_ogtest_bit_for_bit(self) -> None:
        eg, _ = build(self.pkg.eg, "05.32", "00", PRESETS["final40-ogtest"])
        packet, _ = self.pkg.replace_eg(eg, "eg1990_053200.bi")
        self.assertEqual(sha(packet), FINAL40_SHA256)
        res = verify_pair(self.raw, packet, expected_version="05.32", expected_tag="00")
        self.assertEqual(res["status"], "PASS")
        self.assertEqual(res["features"], list(PRESETS["final40-ogtest"]))

    def test_individual_and_partial_combinations(self) -> None:
        cases = [
            (["raw-precapture"], "05.32", "00", "0x40C00000", False),
            (["af-models"], "05.32", "00", "0x408C2570", False),
            (["raw-precapture", "af-models"], "05.33", "p0", "0x40C00000", False),
            (["video-quality", "log-colour"], "05.33", "a1", "0x40C00000", True),
        ]
        for feats, ver, tag, expected_cb, expected_pool in cases:
            with self.subTest(features=feats, version=ver, tag=tag):
                eg, _ = build(self.pkg.eg, ver, tag, feats)
                mod = f"eg1990_{ver.replace('.', '')}{tag}.bi"
                packet, _ = self.pkg.replace_eg(eg, mod)
                res = verify_pair(self.raw, packet, expected_version=ver, expected_tag=tag)
                self.assertEqual(res["status"], "PASS")
                self.assertEqual(res["features"], feats)
                self.assertEqual(res["cold_start_copy_bound"], expected_cb)
                self.assertEqual(res["shared_string_pool"], expected_pool)
                self.assertEqual(res["output_identity"], f"{ver}.{tag}")
                self.assertEqual(res["output_eg_module"], mod)

    def test_cold_start_copy_covers_all_injected_code(self) -> None:
        # 05.92 bricked a real Z9: code was injected past the end of the cold-start copy.
        for feature in FEATURES:
            with self.subTest(feature=feature):
                eg, _ = build(self.pkg.eg, "05.32", "00", [feature])
                ends = [EG_VA + off + len(new) for off, new, _, _ in load_blob(feature)[0]]
                injected = [end for end in ends if STOCK_COPY_END < end <= ZEROED_WINDOW_START]
                self.assertGreaterEqual(copy_bound(eg), max(injected, default=STOCK_COPY_END))

    def test_check_reports_the_copy_bound_that_is_built(self) -> None:
        for feature in FEATURES:
            with self.subTest(feature=feature):
                eg, _ = build(self.pkg.eg, "05.32", "00", [feature])
                profiles, _ = compatibility(self.pkg.eg, [feature])
                reported = profiles["composition"]["cold_start_copy_bound"].split()[0]
                self.assertEqual(int(reported, 16), copy_bound(eg))

    def test_verify_rejects_truncated_precapture_copy_bound(self) -> None:
        eg, _ = build(self.pkg.eg, "05.32", "00", ["raw-precapture", "af-models"])
        bad_eg = bytearray(eg)
        struct.pack_into("<2I", bad_eg, COPYBOUND_LO_OFF, 0xD29F2008, 0xF2A81188)  # 0x408CF900, as in 05.92
        bad_eg[-2:] = binascii.crc_hqx(bad_eg[:-2], 0).to_bytes(2, "big")
        packet, _ = self.pkg.replace_eg(bytes(bad_eg), "eg1990_053200.bi")
        with self.assertRaisesRegex(ValueError, "copy bound"):
            verify_pair(self.raw, packet, ["raw-precapture", "af-models"])

    def test_tampered_byte_rejected_by_verify(self) -> None:
        eg, _ = build(self.pkg.eg, "05.32", "00", ["af-models"])
        # Flip an undeclared byte inside EG and reseal properly so container CRCs pass.
        bad_eg = bytearray(eg)
        bad_eg[0x100] ^= 0xFF
        bad_eg[-2:] = binascii.crc_hqx(bad_eg[:-2], 0).to_bytes(2, "big")
        packet, _ = self.pkg.replace_eg(bytes(bad_eg), "eg1990_053200.bi")
        with self.assertRaises(ValueError):
            verify_pair(self.raw, packet, ["af-models"])

    def test_cli_check_and_ephemeral_build_verify(self) -> None:
        # --list-features
        r = subprocess.run([sys.executable, str(ROOT / "patch.py"), "--list-features"], capture_output=True, text=True, check=True)
        self.assertIn("raw-precapture", r.stdout)

        # --check
        r = subprocess.run(
            [sys.executable, str(ROOT / "patch.py"), str(OFFICIAL), "--check", "--features", "raw-precapture", "af-models"],
            capture_output=True,
            text=True,
            check=True,
        )
        info = json.loads(r.stdout)
        self.assertEqual(info["status"], "COMPATIBLE")
        self.assertEqual(info["features"], ["raw-precapture", "af-models"])

        # Ephemeral build + verify CLI inside a temporary directory (auto-removed)
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "build_out"
            r = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "patch.py"),
                    str(OFFICIAL),
                    "--features",
                    "raw-precapture",
                    "af-models",
                    "--version",
                    "05.33",
                    "--tag",
                    "p0",
                    "--output",
                    str(out_dir),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            built = json.loads(r.stdout)
            self.assertEqual(built["status"], "BUILT_AND_LOCALLY_VERIFIED")
            self.assertTrue((out_dir / "Z_9_0533.bin").is_file())
            self.assertTrue((out_dir / "SHA256SUMS.txt").is_file())
            self.assertTrue((out_dir / "manifest.json").is_file())

            v = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "verify.py"),
                    str(OFFICIAL),
                    str(out_dir / "Z_9_0533.bin"),
                    "--features",
                    "raw-precapture",
                    "af-models",
                    "--version",
                    "05.33",
                    "--tag",
                    "p0",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            ver = json.loads(v.stdout)
            self.assertEqual(ver["status"], "PASS")
            self.assertEqual(ver["output_identity"], "05.33.p0")


if __name__ == "__main__":
    unittest.main()
