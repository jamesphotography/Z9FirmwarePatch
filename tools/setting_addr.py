#!/usr/bin/env python3
"""按固件设置表查设置 ID 的 RAM 地址 (Z9 C5.32)。参数: 主程序.bin ID...
表结构来自固件函数 0x41019238 的反编译。
"""
import struct, sys
b = open(sys.argv[1], 'rb').read(); B = 0x40160000
u = lambda fmt, va: struct.unpack_from(fmt, b, va - B)[0]
for s in sys.argv[2:]:
    i = int(s, 16); g = i >> 8 & 0xff; n = i & 0xff
    row = 0x433d3ea8 + g * 0x30
    if not u('<I', row) or n >= u('<H', row + 0x1a):
        print(f'{i:#010x} 不存在'); continue
    e = 0x433bb128 + (n + u('<H', row + 0x18)) * 0x18
    print(f'{i:#010x} 类型 {u("<I", e)} 地址 {u("<Q", e + 8):#x}')
