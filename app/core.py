"""Logic behind the desktop builder. No window code here, so tests can run it anywhere."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import NamedTuple

from patches.z9.package import PACKAGE_BYTES, require, require_official_input

APP_VERSION = "0.1"  # release tag: v5.32-photo-v0.1

# The only version/tag that has been installed on our camera. Other values: use patch.py.
VERSION, TAG = "05.32", "00"
OUTPUT_NAME = "Z_9_0532.bin"


class Choice(NamedTuple):
    title: str
    features: tuple[str, ...]
    what: str
    known: str
    camera_tested: bool


# This app is for stills only. patch.py keeps the video features for reproducing upstream builds.
CHOICES = {
    "both": Choice(
        "两个都刷",
        ("raw-precapture", "af-models"),
        "Pre-RAW + AF 对焦增强。",
        "在我们的一台 Z9 上刷过：冷启动正常，C15、C30 的 HE★ Pre-RAW 正常。",
        True,
    ),
    "pre-raw": Choice(
        "只刷 Pre-RAW",
        ("raw-precapture",),
        "C15、C30 高速连拍时，保存按下快门之前的 RAW（HE、HE★）。",
        "单独刷这一项：模拟器冷启动通过，没有上过真机。",
        False,
    ),
    "af": Choice(
        "只刷 AF 对焦增强",
        ("af-models",),
        "替换人、动物、鸟、车、飞机的识别模型。模型作者：YCX81、RdWing，禁止商用分发。",
        "单独刷这一项：模拟器冷启动通过，没有上过真机。",
        False,
    ),
}
DEFAULT = "both"
# Shown under the choices: what nobody has checked yet, whichever choice is made.
NOT_TESTED = "还没测过：长时间连拍、HE 格式的 Pre-RAW，以及 AF 识别是否真的比原厂好。"


def check_firmware(path: Path) -> None:
    """Accept only the exact official C5.32 package."""
    require(path.is_file(), "找不到这个文件。")
    message = "这不是官方 C5.32 固件。请从尼康官网下载 Z 9 的 5.32 版，解压后选择 Z_9_0532.bin；改过的固件不能用。"
    require(path.stat().st_size == PACKAGE_BYTES, message)
    try:
        require_official_input(path.read_bytes())
    except ValueError as error:
        raise ValueError(message) from error


def check_output_parent(folder: Path) -> None:
    require(folder.is_dir(), "找不到输出文件夹。")
    folder = folder.resolve()
    for place in (folder, *folder.parents):
        require(
            not (place / "DCIM").is_dir(),
            "这里像是相机存储卡。请先保存到电脑，读完刷机说明再复制到卡上。",
        )


def output_dir(parent: Path, now: datetime, choice: str) -> Path:
    base = f"Z9_5.32_{choice}_{now:%Y%m%d_%H%M%S}"
    candidate, n = parent / base, 2
    while candidate.exists():
        candidate, n = parent / f"{base}_{n}", n + 1
    return candidate
