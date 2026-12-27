# Z9 固件开发工作区

目标机型：Nikon Z9，官方固件 **C5.32**。本目录只做离线开发，不含刷机步骤。

## 目录
| 路径 | 内容 | 入库 |
|---|---|---|
| `patch.py` / `verify.py` / `features.py` | Z9 模块化固件构建与独立校验工具（零密钥设计） | 是 |
| `patches/z9/` | Z9 容器加解密、镜像安全检查与差异补丁包（`.z9p.gz`） | 是 |
| `resources/` | 官方 C5.32 校验指纹（`input.json`）与补丁清单（`blobs.json`） | 是 |
| `tests/` | 自动化回归测试（含 FINAL35 / FINAL40_OGTEST 逐字节复现测试） | 是 |
| `firmware/official/` | 官方 `Z_9_0532.bin` | 否 |
| `Fenestra/` | 模块运行时与 SDK（`release/v1.0`） | 否 |
| `refs/` | 参考源码：z9-qemu、NikonFirmwarePatch、z9-firmware-toolkit（已去除密钥文件） | 否 |
| `modules/` | 我们自己的模块 | 是 |
| `tools/` | 环境与 Ghidra 脚本 | 是 |
| `ghidra/` | Ghidra 工程 | 否 |

## 模块化构建与校验（零密钥）
所有 XOR 流表与 SHA-1 签名后缀 `K8` 均在运行时直接从用户提供的官方 `Z_9_0532.bin` 恢复，仓库内不保存任何官方固件字节或密钥文件。

```bash
# 列出可用功能与预设
python3 patch.py --list-features

# 只读检查官方固件与组合兼容性（不写任何文件）
python3 patch.py firmware/official/Z_9_0532.bin --check --features raw-precapture af-models

# 按需组合功能并自定义版本号（生成前会自动执行独立 verify.py 校验）
python3 patch.py firmware/official/Z_9_0532.bin \
  --features raw-precapture af-models \
  --version 05.33 --tag p0 \
  --output out/z9_photo_0533

# 复现已验证的 FINAL35（逐字节一致）
python3 patch.py firmware/official/Z_9_0532.bin \
  --preset final35 --version 05.32 --tag 00 \
  --output out/final35

# 独立校验（不导入任何构建代码）
python3 verify.py firmware/official/Z_9_0532.bin out/z9_photo_0533/Z_9_0533.bin \
  --features raw-precapture af-models --version 05.33 --tag p0

# 运行自动化测试（仅在临时目录中验证，不留可刷固件）
python3 tests/test_z9_patcher.py -v
```

可选 `--features`：
- `raw-precapture`：C15/C30 HE/HE★ RAW 预拍摄 + 闪存提交修复（真机已验证）
- `af-models`：五类 AF 优化模型 + QDATA Animal/Vehicle v2（真机已验证）
- `video-quality`：H.265 五档码率（100/60/45/30/20%）+ ProRes 422 LT/Proxy 菜单（H.265 真机已验证，ProRes 码率仍 HQ）
- `log-colour`：Log 三档色彩曲线（N-Log / S-Log3 / Log3G10，非持久化；真机已验证）
- `open-gate`：Open Gate 3:2 菜单与 4.1K/8.3K 表（实验性，真机仍输出 16:9）
- `open-gate-fix`：Open Gate 3:2 + FINAL40 菜单保持修复（与 `open-gate` 互斥，仅 QEMU 验证，未上真机）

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
- [无损 RAW 预拍可行性研究](docs/feasibility-lossless-precapture.md)
- [模拟器搭建与验证](docs/emulator.md)
- [开发避坑规则](docs/dev-safety-rules.md)（改固件前先读）
- [Ghidra 分析结果（2026-12-24）](docs/ghidra-analysis-2026-12-24.md)

## 许可与署名
本项目整体继承并采用 **GPL-3.0-only** 许可（详见 [LICENSE](LICENSE)），并保留所有上游项目（`NikonFirmwarePatch`、`z9-firmware-toolkit` 等）的版权与许可声明（详见 [NOTICE.md](NOTICE.md)）。本仓库不包含任何尼康官方固件或密钥。
