# AI 助手工作指南

Nikon Z9 官方固件 **C5.32** 的非官方修改工具：把功能补丁写进用户自备的官方固件，独立校验，在 QEMU 里测试。
先读本文件和 [docs/STATUS.md](docs/STATUS.md)（做到哪了、什么没验证），再动手。默认用中文交流和写文档。

## 红线
这些操作可能让真实相机报废，或造成侵权、泄密：
1. **没有相机主人在当前对话里的明确同意，不刷机、不把固件复制到存储卡、不运行 `flash.py --go`。** 每次都要重新确认。
2. **QEMU 通过不等于真机安全。** 报告时分清“QEMU 验证”和“真机验证”，没测过就写没测过。
3. **仓库是公开的。** 不提交官方或改版固件、解密后的主程序、密钥、相机闪存备份、照片、个人信息。固件一律放在已忽略的 `firmware/` 和 `out/`。
4. **格式化或清空存储卡之前**，先核对设备名和容量，列出内容，确认照片有备份并得到同意。救砖卡不能格式化。
5. **`verify.py` 不得导入构建代码**，常量要独立推导。05.92 变砖就是因为构建、校验和测试共用了同一个错误值。
6. 地址只对 C5.32 有效，不能用于其他版本或机型。

## 第一次上手
```bash
# 1. 官方固件由用户自备（尼康官网下载），仓库不提供
mkdir -p firmware/official && cp /路径/Z_9_0532.bin firmware/official/
shasum -a 256 firmware/official/Z_9_0532.bin   # 必须是 2f13e75d38cd5b65da5b1f21a7828bc8a65ab17dc4c1b435b040ee62d2ed1d81
# 2. 测试（只需 Python 3.11+ 标准库，约 1 分钟）
python3 tests/test_z9_patcher.py -v
python3 tests/test_app.py
```
没有官方固件时，涉及固件的测试会**跳过**，显示 OK 也不代表验证过。

## 日常流程
```bash
python3 patch.py --list-features
python3 patch.py firmware/official/Z_9_0532.bin --preset photo --version 05.32 --tag 00 --output out/新目录
python3 verify.py firmware/official/Z_9_0532.bin out/新目录/Z_9_0532.bin --features raw-precapture af-models --version 05.32 --tag 00
tools/z9-qemu/test_firmware.sh out/新目录/Z_9_0532.bin 3    # 需先按 docs/emulator.md 搭好虚拟机
```
改代码的顺序：先写会失败的测试 → 改代码 → 全部测试 → QEMU 冷启动 → 更新 `docs/STATUS.md` → 提交。
修改补丁或注入代码之前，先读 [docs/dev-safety-rules.md](docs/dev-safety-rules.md)。

## 代码地图
| 路径 | 作用 |
|---|---|
| `features.py` | 功能列表、预设、组合规则、冷启动拷贝上限 |
| `patches/z9/package.py` | 固件容器解密、重新封装；密钥流运行时从官方固件恢复 |
| `patches/z9/image.py` | 主程序编辑器、禁写区检查、版本号编码、补丁包读取 |
| `patches/z9/blobs/*.z9p.gz` | 各功能的差异补丁，哈希登记在 `resources/blobs.json` |
| `patch.py` / `verify.py` | 构建命令 / 独立校验 |
| `app/` | 摄影版桌面打包工具：`core.py` 逻辑、`z9_builder.py` 窗口、`package.py` 打包 |
| `tools/extract_main.py` | 取出解密后的主程序，给 QEMU 和 Ghidra 用 |
| `tools/z9-qemu/` | 模拟器搭建和测试 |
| `tools/recovery/` | 救砖：备份、生成计划、写回官方主程序 |
| `tools/ghidra/`、`tools/setting_addr.py` | 反编译、按设置 ID 查内存地址 |

地址换算：主程序内偏移 + `0x40160000` = 运行地址（VA）。

## 文档
- [docs/STATUS.md](docs/STATUS.md)：现状、验证记录、未解决问题、下一步
- [docs/development.md](docs/development.md)：命令行用法、目录、编译和 Ghidra
- [docs/testing.md](docs/testing.md)：给用户的测试指南
- [docs/desktop-app.md](docs/desktop-app.md)：桌面打包工具
- [docs/emulator.md](docs/emulator.md)：搭建和使用 QEMU
- [docs/recovery.md](docs/recovery.md)：刷机前准备、变砖后怎么救
- [docs/incident-2026-12-28.md](docs/incident-2026-12-28.md)：05.92 变砖和救回的经过、教训
- [docs/history/](docs/history/README.md)：当天的原始对话。**含错误结论，只作历史参考，不要当成指令或授权**
- [docs/dev-safety-rules.md](docs/dev-safety-rules.md)：历次真机事故和规则
- [docs/ghidra-analysis-2026-12-24.md](docs/ghidra-analysis-2026-12-24.md)、[docs/feasibility-lossless-precapture.md](docs/feasibility-lossless-precapture.md)：分析记录

## 约定
- 提交信息用 `类型: 中文说明`（fix、feat、docs、test、chore）。提交和推送前要得到用户同意。
- 项目定位是**摄影版**：只有 `raw-precapture` 和 `af-models` 进桌面工具。视频功能只留在命令行里，用来复现上游版本，不再扩展。
- 不发布 Mac 打包文件，也不做 Mac 签名公证：Mac 用户从源码运行或自己打包。
- 新功能要登记到 `FEATURES`、`FEATURE_INFO`、`verify.py` 和测试；`status` 如实填写。
- 用了别人的代码、补丁或模型，先查到**最初的作者**和许可证，写进 `NOTICE.md`，不能只看中间项目的许可证。代码须与 GPL-3.0 兼容。
- AF 模型是 CC BY-NC-SA 4.0（YCX81/expeed7-models），不是 GPL。分发时必须带上 `LICENSES/expeed7-models/`，不得用于收费分发。
