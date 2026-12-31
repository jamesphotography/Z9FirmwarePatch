"""Logic behind the desktop builder. No window code here, so tests can run it anywhere."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Iterable

from features import FEATURES, PRESETS
from patches.z9.package import PACKAGE_BYTES, require, require_official_input

# The only version/tag that has been installed on our camera. Other values: use patch.py.
VERSION, TAG = "05.32", "00"
OUTPUT_NAME = "Z_9_0532.bin"

# name -> (title, what it does, what is and is not known to work)
DESCRIPTIONS = {
    "raw-precapture": (
        "RAW 预拍",
        "C15、C30 高速连拍时，保存按下快门之前的 RAW（HE、HE★）。",
        "我们的真机：C15、C30 的 HE★ 短连拍正常。HE 和长连拍没测过。",
    ),
    "af-models": (
        "AF 识别模型",
        "替换人、动物、鸟、车、飞机的识别模型。",
        "我们的真机：开机和拍照正常。识别是否更好，还没有对比过。",
    ),
    "video-quality": (
        "视频码率",
        "H.265 五档码率，另加 ProRes LT、Proxy 菜单。",
        "上游作者称 H.265 在真机可用，我们没测。ProRes 只有菜单，码率不变。",
    ),
    "log-colour": (
        "Log 曲线",
        "可选 N-Log、S-Log3、Log3G10。选择不会保存。",
        "上游作者称真机可用，我们没测。",
    ),
    "open-gate": (
        "Open Gate 3:2（实验）",
        "增加 3:2 视频菜单。",
        "目前没有实际效果：据上游记录，真机录出来仍是 16:9。",
    ),
    "open-gate-fix": (
        "Open Gate 3:2，菜单修复版（实验）",
        "同上，并修正菜单选择不能保持的问题。二者只能选一个。",
        "只在模拟器里测过，没有上过真机。",
    ),
}

EVIDENCE = {
    "camera": "这个组合在我们的一台 Z9 上刷过：冷启动和 RAW 预拍正常。其他相机不保证。",
    "qemu": "这个组合只在模拟器里通过了冷启动和菜单测试，我们没有刷过真机。",
    "untested": "这个组合没有在我们的真机上测过。刷机前请先用模拟器做冷启动测试。",
}


def evidence(features: Iterable[str]) -> tuple[str, str]:
    """How well this exact combination has been tested. Per-feature results do not add up."""
    chosen = set(features)
    if chosen == set(PRESETS["photo"]):
        level = "camera"
    elif chosen in (set(PRESETS["final35"]), set(PRESETS["final40-ogtest"])):
        level = "qemu"
    else:
        level = "untested"
    return level, EVIDENCE[level]


def toggle(selected: set[str], name: str, on: bool) -> set[str]:
    result = set(selected) - {name}
    if on:
        if name in ("open-gate", "open-gate-fix"):
            result -= {"open-gate", "open-gate-fix"}
        result.add(name)
    return result


def ordered(selected: Iterable[str]) -> list[str]:
    chosen = set(selected)
    return [name for name in FEATURES if name in chosen]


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


def output_dir(parent: Path, now: datetime) -> Path:
    base = f"Z9_5.32_{now:%Y%m%d_%H%M%S}"
    candidate, n = parent / base, 2
    while candidate.exists():
        candidate, n = parent / f"{base}_{n}", n + 1
    return candidate
