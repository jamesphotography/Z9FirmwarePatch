"""Equal-size Nikon Z9 C5.32 container reader/writer; zero keys shipped.

Both the 3-table XOR stream and the 8-byte SHA-1 authentication suffix are
recovered directly from the caller's official Z_9_0532.bin image.
The first 32 body bytes (space label) are unencrypted; stream indices are
body-relative.
"""
from __future__ import annotations

import binascii
import hashlib
import json
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[2]
RESOURCES = ROOT / "resources"

PACKAGE_BYTES = 101_846_611
OUTER_FIELD = bytes.fromhex("b6247a09547b1d60cfcd1fb4")
EG_INDEX = 2
EG_OFFSET = 581_876
EG_BYTES = 81_823_631

# Body-relative offsets for zero-key stream & K8 recovery on Z9 C5.32.
ZERO_WINDOW = 0x10000          # inside immutable ex1990_051000.bi (64 KiB of 0x00)
EMBEDDED_C = 0x33AD2E4         # embedded 256-byte C table inside eg1990
K8_SEED_OFFSET = 0x3D21384     # 8-byte model seed, 24 bytes before SHA-1 IV literal
K8_PARAMS = (0x95, 0xDD, 0x260)

MODULES = (
    ("ex1990_051000.bi", 240, 524_290, "e00fdf4ba68e1d8a7e7d51c921d9be2c55e55126fff75a864eebb1e5e22d6653"),
    ("_tpj01_0210.bin", 524_530, 57_346, "689f80feb0d271d73ac719e0c5872cfc0dac643097e528b6a1b156d4c55efe1a"),
    (None, EG_OFFSET, EG_BYTES, None),
    ("vr1990_010200.bi", 82_405_507, 838_664, "ad49236b258d7cac8bb6a8715251411e8cef5f9a3e7a1f9cc690e90fc6636a69"),
    ("_gst00_0017.bin", 83_244_171, 661_910, "fe400f1e67c7ecbdbeaec9301965cdbb5df9aa69b64dde0d7e7fde19b61f502a"),
    ("li1990_053200.bi", 83_906_081, 17_940_482, "46feac69ace6ed3e9be4b7628074df93a9f9008ee7cfdacf1ad949fa59126ca5"),
)

EG_NAME_RE = re.compile(r"eg1990_\d{4}[0-9a-z]\d\.bi")


def sha(data: bytes | bytearray | memoryview) -> str:
    return hashlib.sha256(data).hexdigest()


def require(condition: bool, message: str) -> None:
    """Always enforced, even under python -O."""
    if not condition:
        raise ValueError(message)


def require_official_input(raw: bytes) -> dict:
    profile = json.loads((RESOURCES / "input.json").read_text(encoding="utf-8"))
    require(
        len(raw) == profile["bytes"] and sha(raw) == profile["sha256"],
        "Input must match the official Nikon Z9 C5.32 SHA-256; modified inputs are not supported",
    )
    return profile


def recover_tables(encoded: bytes) -> tuple[bytes, bytes, bytes]:
    """Recover normalized XOR tables (A, B, C) directly from an encrypted body."""
    require(len(encoded) > EMBEDDED_C + 256, "Input too short for XOR table recovery")
    a = bytes(encoded[ZERO_WINDOW + x] ^ encoded[ZERO_WINDOW] for x in range(256))
    b = bytes(encoded[ZERO_WINDOW + 256 * y] ^ encoded[ZERO_WINDOW] for y in range(256))
    partial = bytes(
        encoded[EMBEDDED_C + x] ^ a[(EMBEDDED_C + x) & 255] ^ b[((EMBEDDED_C + x) >> 8) & 255]
        for x in range(256)
    )
    shift = partial[(ZERO_WINDOW >> 16) & 255] ^ encoded[ZERO_WINDOW]
    c = bytes(value ^ shift for value in partial)
    return a, b, c


def recover_auth_key(plain_body: bytes) -> bytes:
    """Recover the 8-byte Z9 SHA-1 suffix from the plaintext body seed."""
    require(len(plain_body) > K8_SEED_OFFSET + 8, "Plaintext body too short for K8 recovery")
    seed = plain_body[K8_SEED_OFFSET : K8_SEED_OFFSET + 8]
    a, b, mul = K8_PARAMS
    acc = b
    step = (a * mul) & 0xFFFFFFFF
    ks = bytearray()
    for _ in range(8):
        acc = (acc + step) & 0xFFFFFFFF
        ks.append(acc & 0xFF)
        step = (step + a) & 0xFFFFFFFF
    return bytes(s ^ k for s, k in zip(seed, ks))


def transform(body: bytes, tables: tuple[bytes, bytes, bytes]) -> bytes:
    """Apply the 16 MiB-periodic XOR stream to body[32:], preserving body[:32]."""
    a, b, c = tables
    masks = [bytes(x ^ k for x in a) for k in range(256)]
    stream = b"".join(masks[y ^ z] for z in c for y in b)
    out = bytearray()
    period = len(stream)
    for first in range(0, len(body), period):
        block = body[first : first + period]
        value = int.from_bytes(block, "little") ^ int.from_bytes(stream[: len(block)], "little")
        out.extend(value.to_bytes(len(block), "little"))
    out[:32] = body[:32]
    return bytes(out)


class Package:
    """Validated Nikon Z9 C5.32 firmware container."""

    def __init__(self, raw: bytes):
        require(len(raw) == PACKAGE_BYTES, "Unsupported package length; expected Z9 C5.32 layout")
        require(raw[20:32] == OUTER_FIELD, "Unsupported outer package context")
        self.tables = recover_tables(raw[32:])
        self.body = transform(raw[32:], self.tables)
        body = self.body
        require(body[:32] == b" " * 32, "Invalid body space header")
        require(struct.unpack_from(">4I", body, 32) == (6, 240, 0, 0), "Unsupported module directory")
        require(body[-14:] == bytes(14), "Invalid checksum trailer padding")
        require(binascii.crc_hqx(body[:-14], 0) == 0, "Package body CRC mismatch")
        self.auth_key = recover_auth_key(body)
        require(hashlib.sha1(body + self.auth_key).digest() == raw[:20], "Package SHA-1 mismatch")

        self.modules: list[dict] = []
        for i, (expected_name, start, size, expected_sha) in enumerate(MODULES):
            name_bytes, a, n, r0, r1 = struct.unpack_from(">16s4I", body, 48 + i * 32)
            name = name_bytes.rstrip(b"\0").decode("ascii")
            require(name_bytes == name.encode("ascii").ljust(16, b"\0"), "Noncanonical module name")
            require((a, n, r0, r1) == (start, size, 0, 0), f"Module {i} layout mismatch")
            if i == EG_INDEX:
                require(bool(EG_NAME_RE.fullmatch(name)), f"Unsupported EG module identity: {name}")
            else:
                require(name == expected_name, f"Unsupported module {i}: {name}")
            data = body[a : a + n]
            require(binascii.crc_hqx(data, 0) == 0, f"{name}: module CRC mismatch")
            digest = sha(data)
            require(expected_sha is None or digest == expected_sha, f"{name}: not a supported Z9 C5.32 module")
            self.modules.append(dict(name=name, start=a, bytes=n, sha256=digest))

        self.eg = body[EG_OFFSET : EG_OFFSET + EG_BYTES]
        self.eg_name = self.modules[EG_INDEX]["name"]
        self.sha256 = sha(raw)

    def replace_eg(self, eg: bytes, name: str) -> tuple[bytes, "Package"]:
        require(len(eg) == EG_BYTES and binascii.crc_hqx(eg, 0) == 0, "Invalid replacement EG or CRC")
        require(bool(EG_NAME_RE.fullmatch(name)), f"Invalid output EG name: {name}")
        body = bytearray(self.body)
        dir_off = 48 + EG_INDEX * 32
        body[dir_off : dir_off + 16] = name.encode("ascii").ljust(16, b"\0")
        body[EG_OFFSET : EG_OFFSET + EG_BYTES] = eg
        body[-16:-14] = binascii.crc_hqx(body[:-16], 0).to_bytes(2, "big")
        digest = hashlib.sha1(bytes(body) + self.auth_key).digest()
        packet = digest + OUTER_FIELD + transform(bytes(body), self.tables)
        checked = Package(packet)
        require(checked.eg == eg, "Replacement EG did not round-trip")
        for i in (0, 1, 3, 4, 5):
            require(checked.modules[i] == self.modules[i], f"Unselected module {i} changed")
        return packet, checked
