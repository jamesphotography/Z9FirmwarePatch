"""EG image editor, safety guards, version encoding, and Z9EG1 blob loader."""
from __future__ import annotations

import binascii
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct

from patches.z9.package import EG_BYTES, RESOURCES, require, sha

BLOBS_DIR = Path(__file__).resolve().parent / "blobs"
BLOB_MAGIC = b"Z9EG1"

EG_VA = 0x40160000
EG_PAYLOAD_BYTES = EG_BYTES - 2

# Cold-start copy stops at 0x40C00000; injecting into zeroed memory in this
# window causes uninitialized reads on real hardware.
FORBIDDEN_ZERO_LO = 0x40C00000
FORBIDDEN_ZERO_HI = 0x412A817C

# Version identity sites in Z9 C5.32 EG payload.
PUBLIC_VERSION_OFFSET = 0xEB66F8
VERSION_STRING_OFFSETS = (0x14A4A8C, 0x4D2049F, 0x4E08780)

# Cold-start copy bound sites (eg+0x1029CA0..0x1029CA8, VA 0x41189CA0..0x41189CA8).
# base_v3's own bound, 0x408CF900, is 136 bytes short of its injected code: 05.92 used it
# and bricked a real Z9. Every feature that injects code must use COPYBOUND_CAVE.
COPYBOUND_LO_OFF = 0x1029CA0
COPYBOUND_HI_OFF = 0x1029CA4
COPYBOUND_STOCK = (0xD284AE08, 0xF2A81188)  # 0x408C2570 (C5.32 stock)
COPYBOUND_CAVE = (0xD2800008, 0xF2A81808)  # 0x40C00000 (all code-injecting features)


def public_words(version: str) -> bytes:
    """Encode NN.NN as the 3 AArch64 MOVZ/MOVK instructions at eg+0xEB66F8."""
    require(bool(re.fullmatch(r"[0-9]{2}\.[0-9]{2}", version)), "Version must be NN.NN (e.g. 05.33)")
    raw = version.encode("ascii") + b"\0"
    u32 = struct.unpack_from("<I", raw, 0)[0]
    u16 = struct.unpack_from("<H", raw, 4)[0]
    w0 = 0x52800008 | ((u32 & 0xFFFF) << 5)
    w1 = 0x72A00008 | (((u32 >> 16) & 0xFFFF) << 5)
    w2 = 0x52800009 | (u16 << 5)
    return struct.pack("<3I", w0, w1, w2)


def decode_public_words(buf: bytes | bytearray, offset: int = PUBLIC_VERSION_OFFSET) -> bytes:
    """Decode the 3 AArch64 MOVZ/MOVK version instructions back to b'NN.NN\\0'."""
    w0, w1, w2 = struct.unpack_from("<3I", buf, offset)
    require(
        (w0 & ~0x1FFFE0, w1 & ~0x1FFFE0, w2 & ~0x1FFFE0) == (0x52800008, 0x72A00008, 0x52800009),
        f"Unexpected public version instruction shape at eg+0x{offset:X}",
    )
    lo = (w0 >> 5) & 0xFFFF
    hi = (w1 >> 5) & 0xFFFF
    tail = (w2 >> 5) & 0xFFFF
    return struct.pack("<IH", lo | (hi << 16), tail)


def load_blob(name: str) -> tuple[list[tuple[int, bytes, bytes, str]], dict]:
    """Load and verify a Z9EG1 feature blob from patches/z9/blobs/<name>.z9p.gz."""
    catalog = json.loads((RESOURCES / "blobs.json").read_text(encoding="utf-8"))
    require(name in catalog, f"Unknown feature blob: {name}")
    meta = catalog[name]
    path = BLOBS_DIR / meta["file"]
    require(path.is_file(), f"Missing feature blob file: {path}")
    gz = path.read_bytes()
    require(sha(gz) == meta["sha256"], f"Feature blob SHA-256 mismatch: {meta['file']}")
    raw = gzip.decompress(gz)
    require(raw[:5] == BLOB_MAGIC and len(raw) >= 9, f"Invalid Z9EG1 blob header: {name}")
    count = struct.unpack_from("<I", raw, 5)[0]
    pos = 9
    entries: list[tuple[int, bytes, bytes, str]] = []
    last_end = -1
    for _ in range(count):
        off, length = struct.unpack_from("<II", raw, pos)
        pos += 8
        old_sha = raw[pos : pos + 32]
        pos += 32
        label_len = struct.unpack_from("<H", raw, pos)[0]
        pos += 2
        label = raw[pos : pos + label_len].decode("utf-8")
        pos += label_len
        new_bytes = raw[pos : pos + length]
        pos += length
        require(len(new_bytes) == length, f"Truncated blob entry in {name}")
        require(off >= last_end, f"Unsorted or overlapping entries in {name}")
        last_end = off + length
        entries.append((off, new_bytes, old_sha, label))
    require(pos == len(raw), f"Trailing data in blob {name}")
    require(len(entries) == meta["entries"], f"Entry count mismatch in blob {name}")
    return entries, meta


class Image:
    """Tracks non-overlapping edits against a stock Z9 C5.32 EG module."""

    def __init__(self, eg: bytes):
        require(len(eg) == EG_BYTES, "Expected Z9 C5.32 EG module length")
        self.base = eg
        self.new = bytearray(eg)
        self.edits: list[dict] = []
        self._spans: list[tuple[int, int, str]] = []

    def put(
        self,
        offset: int,
        data: bytes,
        purpose: str,
        *,
        expect: bytes | None = None,
        expect_sha256: bytes | None = None,
        allow_crc: bool = False,
    ) -> None:
        end = offset + len(data)
        limit = EG_BYTES if allow_crc else EG_PAYLOAD_BYTES
        require(0 <= offset <= end <= limit, f"Edit out of EG bounds: 0x{offset:X}..0x{end:X} ({purpose})")
        old = self.base[offset:end]
        if expect is not None:
            require(old == expect, f"Stock byte mismatch at eg+0x{offset:X} ({purpose})")
        if expect_sha256 is not None:
            require(hashlib.sha256(old).digest() == expect_sha256, f"Stock SHA-256 mismatch at eg+0x{offset:X} ({purpose})")

        # Forbidden zero-memory guard (cold-start copy stops at 0x40C00000).
        va_lo = EG_VA + offset
        va_hi = EG_VA + end - 1
        if len(data) > 0 and not (va_hi < FORBIDDEN_ZERO_LO or va_lo > FORBIDDEN_ZERO_HI):
            require(
                any(old),
                f"Refusing to inject into zeroed forbidden window VA 0x{va_lo:X} ({purpose})",
            )

        # Reject overlapping edits across features.
        for s_lo, s_hi, s_purpose in self._spans:
            require(
                end <= s_lo or offset >= s_hi,
                f"Feature conflict at eg+0x{max(offset, s_lo):X}: '{purpose}' overlaps '{s_purpose}'",
            )

        self._spans.append((offset, end, purpose))
        self.new[offset:end] = data
        self.edits.append(dict(offset=offset, end=end, old=old, new=data, purpose=purpose))

    def finalize_crc(self) -> bytes:
        crc = binascii.crc_hqx(self.new[:-2], 0).to_bytes(2, "big")
        self.put(EG_BYTES - 2, crc, "EG CRC16", allow_crc=True)
        result = bytes(self.new)
        require(binascii.crc_hqx(result, 0) == 0, "Invalid final EG CRC16")
        return result
