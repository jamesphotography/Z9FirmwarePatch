#!/usr/bin/env python3
"""用刚做的备份生成“写回官方 C5.32 主程序”的计划。只读写本机文件，不连接相机。
用法: python3 tools/recovery/plan.py <备份目录> <官方 Z_9_0532.bin> <新的计划目录>
只处理 unit 11..715（主程序区）里与官方不同的块；其他区域有差异时不会写入。
"""
import json, sys, zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from patches.z9.package import Package, require_official_input

UNIT, MAIN, TAIL = 0x20000, 0x160000, 0x5980000


def make_plan(backup: Path, official: Path, out: Path) -> dict:
    nor, boot = (backup / "nor_full.bin").read_bytes(), (backup / "boot.bin").read_bytes()
    raw = official.read_bytes()
    require_official_input(raw)
    if len(nor) != 0x8000000 or nor[:MAIN] != boot:
        raise SystemExit("备份大小不对，或引导区两次读取不一致；请重新备份，不要写入")
    main = Package(raw).eg[:-2]  # 末 2 字节是包内 CRC，不属于闪存内容
    want = bytearray(nor)
    want[MAIN:MAIN + len(main)] = main
    want = bytes(want)
    out.mkdir(parents=True)
    units = []
    for u in range(len(nor) // UNIT):
        old, new = nor[u * UNIT:(u + 1) * UNIT], want[u * UNIT:(u + 1) * UNIT]
        if old != new:
            assert 11 <= u <= 715
            (out / f"u{u:04d}.bin").write_bytes(new)
            units.append([u, zlib.crc32(old), zlib.crc32(new)])
    plan = dict(units=units, boot=zlib.crc32(boot), tail=zlib.crc32(nor[TAIL:]),
                eg=zlib.crc32(want[MAIN:TAIL]), full=zlib.crc32(want))
    (out / "plan.json").write_text(json.dumps(plan))
    return plan


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    p = make_plan(*map(Path, sys.argv[1:]))
    print("要写的块", len(p["units"]), "个" + (f"，unit {p['units'][0][0]}..{p['units'][-1][0]}" if p["units"] else "，主程序已是官方 5.32"))
