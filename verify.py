#!/usr/bin/env python3
"""Independent Z9 C5.32 byte/container verification.

Imports no builder, encoder, or packer from patches.z9.
"""
from __future__ import annotations

import argparse
import binascii
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct

HERE = Path(__file__).resolve().parent
PACKAGE_BYTES = 101_846_611
OUTER_FIELD_HEX = "b6247a09547b1d60cfcd1fb4"
EG_OFFSET = 581_876
EG_BYTES = 81_823_631
EG_VA = 0x40160000

PUBLIC_VERSION_OFFSET = 0xEB66F8
VERSION_STRING_OFFSETS = (0x14A4A8C, 0x4D2049F, 0x4E08780)
COPYBOUND_LO_OFF = 0x1029CA0
COPYBOUND_HI_OFF = 0x1029CA4

ORDER = (
    "raw-precapture",
    "af-models",
    "video-quality",
    "log-colour",
    "open-gate",
    "open-gate-fix",
)
CAVE_FEATURES = frozenset(("video-quality", "log-colour", "open-gate", "open-gate-fix"))

# Non-overlapping signature offsets inside EG for auto-detecting features.
FEATURE_PROBES = (
    ("raw-precapture", 0x762570, 4),
    ("af-models", 0x41100F0, 16),
    ("video-quality", 0x192174, 4),
    ("log-colour", 0x404A58, 4),
    ("open-gate-fix", 0x407EC0, 16),  # distinguished from open-gate below
)


def need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def sha(raw: bytes | bytearray | memoryview) -> str:
    return hashlib.sha256(raw).hexdigest()


def _recover_k8(body: bytes) -> bytes:
    seed = body[0x3D21384 : 0x3D2138C]
    acc, step = 0xDD, (0x95 * 0x260) & 0xFFFFFFFF
    ks = bytearray()
    for _ in range(8):
        acc = (acc + step) & 0xFFFFFFFF
        ks.append(acc & 0xFF)
        step = (step + 0x95) & 0xFFFFFFFF
    return bytes(s ^ k for s, k in zip(seed, ks))


def decode(raw: bytes) -> bytes:
    """Independently decrypt and validate a Z9 C5.32 package."""
    need(
        len(raw) == PACKAGE_BYTES and raw[20:32].hex() == OUTER_FIELD_HEX,
        "Wrong Z9 C5.32 package length or outer context",
    )
    cipher = memoryview(raw)[32:]
    zero, embedded = 0x10000, 0x33AD2E4
    low = bytes(cipher[zero : zero + 256])
    middle = bytes(cipher[zero + 256 * y] ^ cipher[zero] for y in range(256))
    temporary = bytes(
        cipher[embedded + i] ^ low[(embedded + i) & 255] ^ middle[((embedded + i) >> 8) & 255]
        for i in range(256)
    )
    plane = (zero >> 16) & 255
    high_key = bytes(t ^ temporary[plane] for t in temporary)

    b = bytearray(raw[32:])
    masks: dict[int, bytes] = {}
    for a in range(0, len(b), 65536):
        z = min(a + 65536, len(b))
        high = (a >> 16) & 255
        if high not in masks:
            masks[high] = b"".join(
                bytes(x ^ middle[j] ^ high_key[high] for x in low) for j in range(256)
            )
        mask = masks[high]
        value = int.from_bytes(b[a:z], "little") ^ int.from_bytes(mask[: z - a], "little")
        b[a:z] = value.to_bytes(z - a, "little")
    b[:32] = raw[32:64]
    body = bytes(b)

    need(body[:32] == b" " * 32 and struct.unpack_from(">4I", body, 32) == (6, 240, 0, 0), "Wrong directory")
    need(body[-14:] == bytes(14) and binascii.crc_hqx(body[:-14], 0) == 0, "Body CRC or trailer mismatch")
    need(hashlib.sha1(body + _recover_k8(body)).digest() == raw[:20], "Header SHA-1 mismatch")

    expected = (
        (240, 524_290),
        (524_530, 57_346),
        (581_876, 81_823_631),
        (82_405_507, 838_664),
        (83_244_171, 661_910),
        (83_906_081, 17_940_482),
    )
    for i, (a, n) in enumerate(expected):
        _, start, size, r0, r1 = struct.unpack_from(">16s4I", body, 48 + 32 * i)
        need((start, size, r0, r1) == (a, n, 0, 0), f"Module {i} boundary mismatch")
        need(binascii.crc_hqx(body[a : a + n], 0) == 0, f"Module {i} CRC mismatch")
    return body


def _load_blob_spans(name: str, catalog: dict) -> list[tuple[int, bytes, bytes]]:
    meta = catalog[name]
    path = HERE / "patches" / "z9" / "blobs" / meta["file"]
    gz = path.read_bytes()
    need(sha(gz) == meta["sha256"], f"Blob SHA-256 mismatch: {meta['file']}")
    raw = gzip.decompress(gz)
    need(raw[:5] == b"Z9EG1", f"Bad blob magic: {name}")
    count = struct.unpack_from("<I", raw, 5)[0]
    pos = 9
    out: list[tuple[int, bytes, bytes]] = []
    for _ in range(count):
        off, ln = struct.unpack_from("<II", raw, pos)
        pos += 8
        old_h = raw[pos : pos + 32]
        pos += 32
        lbl_len = struct.unpack_from("<H", raw, pos)[0]
        pos += 2 + lbl_len
        new_b = raw[pos : pos + ln]
        pos += ln
        out.append((off, new_b, old_h))
    need(pos == len(raw) and len(out) == meta["entries"], f"Malformed blob: {name}")
    return out


def _detect_features(old: bytes, new: bytes, catalog: dict) -> list[str]:
    found: list[str] = []
    if old[0x762570:0x762574] != new[0x762570:0x762574]:
        found.append("raw-precapture")
    if old[0x1B72300:0x1B72310] != new[0x1B72300:0x1B72310]:
        found.append("af-models")
    if old[0x192174:0x192178] != new[0x192174:0x192178]:
        found.append("video-quality")
    if old[0x404A58:0x404A5C] != new[0x404A58:0x404A5C]:
        found.append("log-colour")
    # Distinguish open-gate vs open-gate-fix by checking full open-gate-fix blob match.
    if old[0x980700:0x980704] != new[0x980700:0x980704]:
        og_fix_spans = _load_blob_spans("open-gate-fix", catalog)
        matches_fix = all(new[o : o + len(nb)] == nb for o, nb, _ in og_fix_spans)
        found.append("open-gate-fix" if matches_fix else "open-gate")
    return found


def verify_pair(
    original: bytes,
    candidate: bytes,
    features: list[str] | tuple[str, ...] | None = None,
    *,
    expected_version: str | None = None,
    expected_tag: str | None = None,
) -> dict:
    requested_features = features is not None
    source = json.loads((HERE / "resources" / "input.json").read_text(encoding="utf-8"))
    catalog = json.loads((HERE / "resources" / "blobs.json").read_text(encoding="utf-8"))
    need(
        len(original) == source["bytes"] and sha(original) == source["sha256"],
        "Original must match the official Nikon Z9 C5.32 SHA-256",
    )
    need(expected_version is not None or expected_tag is None, "Expected tag requires an expected version")
    if expected_version is not None:
        need(bool(re.fullmatch(r"[0-9]{2}\.[0-9]{2}", expected_version)), "Invalid expected version")
        expected_tag = "00" if expected_tag is None else expected_tag
        need(bool(re.fullmatch(r"[0-9a-z][0-9]", expected_tag)), "Invalid expected tag")

    a, b = decode(original), decode(candidate)
    # Non-EG directory entries and all 5 other modules must be bit-for-bit identical.
    need(
        a[:112] == b[:112] and a[128:EG_OFFSET] == b[128:EG_OFFSET] and a[EG_OFFSET + EG_BYTES : -16] == b[EG_OFFSET + EG_BYTES : -16],
        "Non-EG module or container header changed",
    )
    old = a[EG_OFFSET : EG_OFFSET + EG_BYTES]
    new = b[EG_OFFSET : EG_OFFSET + EG_BYTES]

    if features is None:
        features = _detect_features(old, new, catalog)
    need(
        bool(features) and len(features) == len(set(features)) and set(features) <= set(ORDER),
        "Invalid or empty feature selection",
    )
    need(
        not ("open-gate" in features and "open-gate-fix" in features),
        "'open-gate' and 'open-gate-fix' are mutually exclusive",
    )
    chosen = [f for f in ORDER if f in features]

    # Identity consistency check (public MOVZ/MOVK, 3x Ver.NN.NN.TT, EG directory name).
    old_ident = old[VERSION_STRING_OFFSETS[0] + 4 : VERSION_STRING_OFFSETS[0] + 12]
    new_ident = new[VERSION_STRING_OFFSETS[0] + 4 : VERSION_STRING_OFFSETS[0] + 12]
    if expected_version is not None:
        need(
            new_ident == f"{expected_version}.{expected_tag}".encode("ascii"),
            f"Output identity {new_ident!r} differs from requested {expected_version}.{expected_tag}",
        )
    for buf, ident in ((old, old_ident), (new, new_ident)):
        need(bool(re.fullmatch(rb"[0-9]{2}\.[0-9]{2}\.[0-9a-z][0-9]", ident)), f"Invalid identity: {ident!r}")
        ver_str = b"Ver." + ident
        for off in VERSION_STRING_OFFSETS:
            need(buf[off : off + 12] == ver_str, f"Version string mismatch at eg+0x{off:X}")
        w0, w1, w2 = struct.unpack_from("<3I", buf, PUBLIC_VERSION_OFFSET)
        need(
            (w0 & ~0x1FFFE0, w1 & ~0x1FFFE0, w2 & ~0x1FFFE0) == (0x52800008, 0x72A00008, 0x52800009),
            "Public version MOVZ/MOVK instruction shape mismatch",
        )
        val = struct.pack("<I", ((w0 >> 5) & 65535) | (((w1 >> 5) & 65535) << 16)) + struct.pack(
            "<H", (w2 >> 5) & 65535
        )
        need(val == ident[:5] + b"\0", "Public version MOVZ/MOVK differs from internal identity")

    expected_mod = b"eg1990_" + new_ident[:5].replace(b".", b"") + new_ident[6:] + b".bi"
    need(b[112:128] == expected_mod.ljust(16, b"\0"), "Output directory EG module name mismatch")

    # Verify every expected edit span from the verified blobs.
    spans: list[tuple[int, int]] = []
    needs_pool = any(f in CAVE_FEATURES for f in chosen)
    blobs_to_check = (["string-pool"] if needs_pool else []) + chosen

    for blob_name in blobs_to_check:
        for off, new_b, old_h in _load_blob_spans(blob_name, catalog):
            end = off + len(new_b)
            need(hashlib.sha256(old[off:end]).digest() == old_h, f"{blob_name}: stock mismatch at eg+0x{off:X}")
            need(new[off:end] == new_b, f"{blob_name}: candidate differs at eg+0x{off:X}")
            # Forbidden zero-memory safety guard.
            va_lo, va_hi = EG_VA + off, EG_VA + end - 1
            if not (va_hi < 0x40C00000 or va_lo > 0x412A817C):
                need(any(old[off:end]), f"{blob_name}: write into zeroed forbidden window VA 0x{va_lo:X}")
            spans.append((off, end))

    # Verify cold-start copy bound.
    if needs_pool:
        need(
            struct.unpack_from("<2I", new, COPYBOUND_LO_OFF) == (0xD2800008, 0xF2A81808),
            "Cold-start copy bound not set to 0x40C00000",
        )
        spans.append((COPYBOUND_LO_OFF, COPYBOUND_LO_OFF + 8))
        copy_bound = "0x40C00000"
    elif "raw-precapture" in chosen:
        need(
            struct.unpack_from("<2I", new, COPYBOUND_LO_OFF) == (0xD29F2008, 0xF2A81188),
            "Cold-start copy bound not set to 0x408CF900",
        )
        spans.append((COPYBOUND_LO_OFF, COPYBOUND_LO_OFF + 4))
        copy_bound = "0x408CF900"
    else:
        need(
            struct.unpack_from("<2I", new, COPYBOUND_LO_OFF) == (0xD284AE08, 0xF2A81188),
            "Cold-start copy bound unexpectedly modified",
        )
        copy_bound = "0x408C2570"

    if new_ident != old_ident:
        if new_ident[:5] != old_ident[:5]:
            spans.append((PUBLIC_VERSION_OFFSET, PUBLIC_VERSION_OFFSET + 12))
        for off in VERSION_STRING_OFFSETS:
            spans.append((off, off + 12))

    # EG CRC16 trailer.
    spans.append((EG_BYTES - 2, EG_BYTES))

    # Check non-overlap and zero undeclared changes anywhere in EG.
    cursor = 0
    for lo, hi in sorted(spans):
        need(cursor <= lo and old[cursor:lo] == new[cursor:lo], f"Overlapping edit or undeclared change before eg+0x{lo:X}")
        cursor = hi
    need(old[cursor:] == new[cursor:], "Undeclared trailing change in EG")

    return {
        "status": "PASS",
        "input_sha256": sha(original),
        "output_sha256": sha(candidate),
        "output_eg_sha256": sha(new),
        "output_identity": new_ident.decode("ascii"),
        "output_eg_module": expected_mod.decode("ascii"),
        "features": chosen,
        "shared_string_pool": needs_pool,
        "cold_start_copy_bound": copy_bound,
        "verified_edit_spans": len(spans),
        "official_input_verified": True,
        "requested_identity_checked": expected_version is not None,
        "requested_features_checked": requested_features,
        "all_non_patch_eg_bytes_preserved": True,
        "other_modules_preserved": True,
        "scope": "Offline container, crypto, safety-window, and byte equivalence check; not a camera test",
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("original", type=Path, help="Official Nikon Z9 C5.32 Z_9_0532.bin")
    ap.add_argument("candidate", type=Path, help="Patched candidate Z9 firmware .bin")
    ap.add_argument(
        "--features",
        nargs="+",
        choices=ORDER,
        help="Expected features; omit to auto-detect from entry hooks",
    )
    ap.add_argument("--version", help="Expected output version NN.NN; omit to check internal consistency only")
    ap.add_argument("--tag", help="Expected 2-char tag [0-9a-z][0-9]; requires --version; default 00")
    a = ap.parse_args()
    need(
        a.original.stat().st_size == PACKAGE_BYTES and a.candidate.stat().st_size == PACKAGE_BYTES,
        f"Expected both files to be {PACKAGE_BYTES} bytes",
    )
    result = verify_pair(
        a.original.read_bytes(),
        a.candidate.read_bytes(),
        a.features,
        expected_version=a.version,
        expected_tag=a.tag,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as e:
        raise SystemExit("ERROR: " + str(e))
