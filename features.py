"""Compose modular Nikon Z9 C5.32 features against one exact official EG payload."""
from __future__ import annotations

import json
import re
import struct

from patches.z9.image import (
    COPYBOUND_CAVE,
    COPYBOUND_HI_OFF,
    COPYBOUND_LO_OFF,
    COPYBOUND_PRECAPTURE,
    COPYBOUND_STOCK,
    Image,
    PUBLIC_VERSION_OFFSET,
    VERSION_STRING_OFFSETS,
    load_blob,
    public_words,
)
from patches.z9.package import EG_BYTES, RESOURCES, require, sha

FEATURES = (
    "raw-precapture",
    "af-models",
    "video-quality",
    "log-colour",
    "open-gate",
    "open-gate-fix",
)

CAVE_FEATURES = frozenset(("video-quality", "log-colour", "open-gate", "open-gate-fix"))

FEATURE_INFO = {
    "raw-precapture": {
        "label": "RAW pre-capture (C15/C30 HE/HE*) + flash commit fix",
        "label_zh": "RAW 预拍摄（C15/C30 HE/HE★）+ 闪存提交修复",
        "status": "camera-tested",
        "needs_string_pool": False,
    },
    "af-models": {
        "label": "AF neural models (5x PCNNP + QDATA Animal/Vehicle v2)",
        "label_zh": "五类 AF 优化模型 + QDATA Animal/Vehicle v2",
        "status": "camera-tested",
        "needs_string_pool": False,
    },
    "video-quality": {
        "label": "H.265 5-tier bitrates (100/60/45/30/20%) + ProRes LT/Proxy menu",
        "label_zh": "H.265 五档码率 + ProRes 422 LT/Proxy 菜单行（码率仍 HQ）",
        "status": "camera-tested-partial",
        "needs_string_pool": True,
    },
    "log-colour": {
        "label": "Log 3-tier colour (N-Log / S-Log3 / Log3G10, non-persistent)",
        "label_zh": "Log 三档色彩曲线（N-Log / S-Log3 / Log3G10，非持久化）",
        "status": "camera-tested",
        "needs_string_pool": True,
    },
    "open-gate": {
        "label": "Open Gate 3:2 N-RAW/ProRes RAW menu & 4.1K/8.3K tables",
        "label_zh": "Open Gate 3:2 菜单与 4.1K/8.3K 3:2 表（真机仍输出 16:9）",
        "status": "experimental",
        "needs_string_pool": True,
    },
    "open-gate-fix": {
        "label": "Open Gate 3:2 + FINAL40 menu persistence fix (QEMU only)",
        "label_zh": "Open Gate 3:2 + FINAL40 菜单保持修复（仅 QEMU 验证，未上真机）",
        "status": "experimental-qemu-only",
        "needs_string_pool": True,
    },
}

PRESETS = {
    "final35": ("raw-precapture", "af-models", "video-quality", "log-colour", "open-gate"),
    "final40-ogtest": ("raw-precapture", "af-models", "video-quality", "log-colour", "open-gate-fix"),
    "photo": ("raw-precapture", "af-models"),
}

STOCK_INPUT = json.loads((RESOURCES / "input.json").read_text(encoding="utf-8"))
STOCK_EG_SHA = STOCK_INPUT["eg_sha256"]
STOCK_IDENTITY = STOCK_INPUT["identity"]

VERSION_RE = re.compile(r"[0-9]{2}\.[0-9]{2}")
TAG_RE = re.compile(r"[0-9a-z][0-9]")


def selected_features(features: list[str] | tuple[str, ...]) -> list[str]:
    require(
        bool(features) and len(features) == len(set(features)) and set(features) <= set(FEATURES),
        "Select one or more supported features, without duplicates",
    )
    require(
        not ("open-gate" in features and "open-gate-fix" in features),
        "'open-gate' and 'open-gate-fix' are mutually exclusive; choose one",
    )
    return [f for f in FEATURES if f in features]


def compatibility(eg: bytes, features: list[str] | tuple[str, ...]) -> tuple[dict, str]:
    chosen = selected_features(features)
    require(
        len(eg) == EG_BYTES and sha(eg) == STOCK_EG_SHA,
        "Incompatible input: exact official Nikon Z9 C5.32 EG required",
    )
    ident = eg[VERSION_STRING_OFFSETS[0] + 4 : VERSION_STRING_OFFSETS[0] + 12].decode("ascii")
    require(ident == STOCK_IDENTITY, f"Unexpected stock identity: {ident}")
    needs_pool = any(FEATURE_INFO[f]["needs_string_pool"] for f in chosen)
    if needs_pool:
        copybound = "0x40C00000"
    elif "raw-precapture" in chosen:
        copybound = "0x408CF900"
    else:
        copybound = "0x408C2570 (stock)"
    return (
        {
            "composition": {
                "id": "+".join(chosen),
                "features": chosen,
                "shared_string_pool": needs_pool,
                "cold_start_copy_bound": copybound,
            }
        },
        ident,
    )


def _apply_blob(img: Image, feature_name: str, blob_name: str) -> dict:
    entries, meta = load_blob(blob_name)
    for offset, new_bytes, old_sha, label in entries:
        img.put(
            offset,
            new_bytes,
            f"{feature_name}: {label}",
            expect_sha256=old_sha,
        )
    return {
        "blob": meta["file"],
        "blob_sha256": meta["sha256"],
        "entries": meta["entries"],
        "bytes": meta["bytes"],
    }


def _apply_copy_bound(img: Image, chosen: list[str]) -> dict:
    needs_cave = any(f in CAVE_FEATURES for f in chosen)
    if needs_cave:
        target = COPYBOUND_CAVE
        end_va = "0x40C00000"
    elif "raw-precapture" in chosen:
        target = COPYBOUND_PRECAPTURE
        end_va = "0x408CF900"
    else:
        return {"end": "0x408C2570", "modified": False}

    lo_new, hi_new = target
    lo_stock, hi_stock = COPYBOUND_STOCK
    if lo_new != lo_stock:
        img.put(
            COPYBOUND_LO_OFF,
            struct.pack("<I", lo_new),
            f"loader: cold-start copy bound lo -> {end_va}",
            expect=struct.pack("<I", lo_stock),
        )
    if hi_new != hi_stock:
        img.put(
            COPYBOUND_HI_OFF,
            struct.pack("<I", hi_new),
            f"loader: cold-start copy bound hi -> {end_va}",
            expect=struct.pack("<I", hi_stock),
        )
    return {"end": end_va, "modified": True}


def compose(eg: bytes, features: list[str] | tuple[str, ...]) -> tuple[Image, dict]:
    """Apply selected modular feature blobs + shared resources onto stock Z9 C5.32 EG."""
    chosen = selected_features(features)
    require(
        len(eg) == EG_BYTES and sha(eg) == STOCK_EG_SHA,
        "Incompatible input: exact official Nikon Z9 C5.32 EG required",
    )
    img = Image(eg)
    detail: dict = {}

    if any(FEATURE_INFO[f]["needs_string_pool"] for f in chosen):
        detail["string-pool"] = _apply_blob(img, "string-pool", "string-pool")

    for feat in chosen:
        detail[feat] = _apply_blob(img, feat, feat)

    detail["loader"] = _apply_copy_bound(img, chosen)
    return img, detail


def build(eg: bytes, version: str, tag: str, features: list[str] | tuple[str, ...]) -> tuple[bytes, dict]:
    """Compose features, stamp version/tag identity if changed, recompute EG CRC, and audit."""
    chosen = selected_features(features)
    profiles, old_identity = compatibility(eg, chosen)
    public_words(version)
    require(bool(TAG_RE.fullmatch(tag)), "Tag must be two characters matching [0-9a-z][0-9] (e.g. 00, p0)")

    img, detail = compose(eg, chosen)
    new_identity = f"{version}.{tag}"

    if new_identity != old_identity:
        pub_new = public_words(version)
        if pub_new != eg[PUBLIC_VERSION_OFFSET : PUBLIC_VERSION_OFFSET + 12]:
            img.put(
                PUBLIC_VERSION_OFFSET,
                pub_new,
                "public version MOVZ/MOVK",
                expect=public_words(old_identity[:5]),
            )
        old_ver = f"Ver.{old_identity}".encode("ascii")
        new_ver = f"Ver.{new_identity}".encode("ascii")
        for idx, off in enumerate(VERSION_STRING_OFFSETS):
            img.put(off, new_ver, f"internal version string #{idx + 1}", expect=old_ver)

    result = img.finalize_crc()

    # Audit: every byte outside declared edit windows must equal stock EG.
    end = 0
    rows = []
    preserved = []
    for e in sorted(img.edits, key=lambda r: r["offset"]):
        at = e["offset"]
        require(end <= at and result[end:at] == eg[end:at], "Change outside declared edit windows")
        if end < at:
            preserved.append(dict(start=end, end=at, bytes=at - end))
        rows.append(
            dict(
                offset=hex(at),
                bytes=len(e["new"]),
                purpose=e["purpose"],
                before_sha256=sha(e["old"]),
                after_sha256=sha(e["new"]),
            )
        )
        end = e["end"]
    require(result[end:] == eg[end:], "Unlisted trailing change in EG")

    return result, {
        "features": chosen,
        "input_identity": old_identity,
        "output_identity": new_identity,
        "profiles": {k: v["id"] for k, v in profiles.items()},
        "edit_count": len(rows),
        "total_edited_bytes": sum(r["bytes"] for r in rows),
        "preserved_range_count": len(preserved),
        "all_bytes_outside_edits_preserved": True,
        "details": detail,
    }
