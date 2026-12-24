# Z9 固件开发工作区

目标机型：Nikon Z9，官方固件 **C5.32**。本目录只做离线开发，不含刷机步骤。

## 目录
| 路径 | 内容 | 入库 |
|---|---|---|
| `firmware/official/` | 官方 `Z_9_0532.bin` | 否 |
| `Fenestra/` | 模块运行时与 SDK（`release/v1.0`） | 否 |
| `refs/` | 参考源码：z9-qemu、NikonFirmwarePatch、z9-firmware-toolkit（已去除密钥文件） | 否 |
| `modules/` | 我们自己的模块 | 是 |
| `tools/` | 环境与 Ghidra 脚本 | 是 |
| `ghidra/` | Ghidra 工程 | 否 |

## 版本记录（2026-12-24）
- 官方 5.32 SHA-256：`2f13e75d38cd5b65da5b1f21a7828bc8a65ab17dc4c1b435b040ee62d2ed1d81`
- Fenestra `00c83d8`；z9-qemu `02990ab`；NikonFirmwarePatch `b01d1a6`；z9-firmware-toolkit `a9cae9e`
- LLVM/lld 19.1.7，Ghidra 12.2，Java 25，Python 3.11

## 编译模块
```bash
source tools/env.sh
cd Fenestra
.venv/bin/python fenestra.py module examples/hello/module.c --id hello --target z9-c532 --output-dir build/hello-z9 --overwrite
```

## Ghidra
主程序基址 `0x40160000`，处理器 `AARCH64:LE:64:v8A`。
- 导入并分析：`tools/ghidra/import_z9.sh firmware/z9_c532_main.bin`
- 按地址反编译：`tools/ghidra/DecompAt.java`（参数：输出文件 地址...）

## Fenestra 测试在本机的结果
226 项：34 项跳过，24 项未通过。其中 14 项关闭 macOS 的 FORTIFY 或改按 x86 编译后通过，属平台差异；
其余 10 项尚未全部查清（1 项缺 Linux 头文件），应在 Linux 中复核。上游 CI 只覆盖 Linux 和 Windows。

## 约定
- 固件、密钥、第三方源码不入库。
- 地址只对 C5.32 有效，不可用于其他版本。
- 未经明确确认，不生成或刷写相机固件。

## 分析记录
- [模拟器搭建与验证](docs/emulator.md)
- [开发避坑规则](docs/dev-safety-rules.md)（改固件前先读）
- [Ghidra 分析结果（2026-12-24）](docs/ghidra-analysis-2026-12-24.md)
