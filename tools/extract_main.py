#!/usr/bin/env python3
"""从 Z9 C5.32 固件包（官方或本工具生成的）取出解密后的主程序，供 QEMU 和 Ghidra 使用。
用法: python3 tools/extract_main.py <Z_9_0532.bin> <输出.bin>
输出含尼康代码，只留本机，不要入库或公开。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from patches.z9.package import Package, sha

STOCK_MAIN = "6380ded18395ce11cb327c766721274c85127d2cf1a1e887ee60e3d156810bdd"

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main = Package(Path(sys.argv[1]).read_bytes()).eg[:-2]  # 末 2 字节是包内 CRC，不属于主程序
    out = Path(sys.argv[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(main)
    print(sha(main), out, "（官方原版）" if sha(main) == STOCK_MAIN else "（已修改）")
