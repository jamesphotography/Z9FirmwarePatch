# Z9 C5.32 主程序 Ghidra 分析记录（2026-12-24）

## 输入
- 官方 `Z_9_0532.bin` 中的 `eg1990_053200.bi`，去掉末尾 2 字节 CRC。
- 大小 81,823,629 字节，SHA-256 `6380ded18395ce11cb327c766721274c85127d2cf1a1e887ee60e3d156810bdd`。
- 与 z9-qemu 文档要求的主程序一致。

## 设置
Ghidra 12.2，BinaryLoader，基址 `0x40160000`，处理器 `AARCH64:LE:64:v8A`。自动分析用时 424 秒。
`Stats.java` 打印的 image base 为 0：BinaryLoader 把内存块放在基址上，但不改 image base。

## 结果
- 函数 50,262；指令 3,281,411。
- 字符串 28,664；有引用 11,198；被函数引用 5,061。
- 日志有 3 条 ERROR：`0x41f82f70` 无效 PNG 数据（1 条）、`0x40e51554` address spaces 耗尽（2 条）。
- 反编译时读不到 `0xA0…` 地址：这些是运行时 RAM，固件文件里没有。

## 加载地址的依据
按假设基址统计“正好指向字符串开头”的 8 字节指针：
`0x40160000` 为 5,081 个，`0x40000000` 为 30 个，`0` 为 2 个。

## 抽查
反编译了 `0x40567d78 0x403e74a8 0x403e74ac 0x4056a8a0 0x40564f24 0x40f99b88 0x402d9eb4`。
- `0x4056a8a0` 位于起点为 `0x4056a66c` 的函数内部。
- `0x403e74a8` / `0x403e74ac` 是跳转函数，目标为 `0x410db64c` / `0x410db954`。

`0x40567d78` 与 z9-firmware-toolkit 作者的描述一致：读设置 `0x06000F06`；扫描 `0x41FFBEB8` 的参数表（80 条，每条 24 字节）；
格式 6（N-RAW）使用设置 `0x05000F5A`、`0x05000F5C`。
其余地址只确认能反编译，含义未逐项核对。

## 地址命名（同日追加）
```
python3 -I tools/ghidra/make_names.py refs/z9-firmware-toolkit firmware/z9_c532_main.bin build/names.tsv
analyzeHeadless ghidra z9_c532 -process z9_c532_main.bin -noanalysis -scriptPath tools/ghidra -postScript ApplyNames.java $PWD/build/names.tsv
```
`ApplyNames.java` 会先清除工程里所有用户定义的名字（函数只复原默认名，不删函数），手工命名过以后不要直接重跑。

- 函数名来自 `dev/src/payload/retarget_v2_manifest.json`：39 个中 32 个有直接 `BL` 调用；其余加 `_q`
  （可能是回调或跳转目标，未核实）。11 个作者未解析的函数没有命名。
- `z8sym_*` 是 Z8 对应位置，很多在函数中段，只作书签。
- RAM 名称放在新建的未初始化内存块 `runtime_ram`。
- 名字是作者的推断，引用前看反编译确认。

### 不要使用的旧映射
`dev/maps/z9_pointer_map.json`、`z9_pointer_map_extra.json`、`z9_precapture_map_final.json`，
以及 `firmware_z9.c`、`firmware_z9_full.c`、`firmware_z9_precap_v2.c` 里的函数地址：
按源码宏名检查，这些版本 50 个函数地址只有 1 个是 `BL` 目标，`firmware_z9_v2.c` 有 32 个。
±2 MB 内的任何固定偏移都不能让旧映射对齐。

结果：命名函数 71 个、标签 119 个（新建函数 3 个），连续执行两次结果相同；函数总数 50,265。

更正：v2 清单的 `G_QTYPE`／`G_QGRADE`／`G_QSTAR` 地址是错的，`make_names.py` 已改用设置表地址。
