# Attribution, Copyright, and License Scope / 版权继承、上游署名与许可说明

## License & Copyright Inheritance / 许可与版权继承

This repository (`Z9FirmwarePatch`) is licensed as a whole under **GNU General Public License v3.0 only (`GPL-3.0-only`)**; see [LICENSE](LICENSE).

Because this project adapts the modular patch/verify architecture and zero-key container recovery design from **NikonFirmwarePatch** (`GPL-3.0-only`) and incorporates Z9 C5.32 feature diff data derived from **z9-firmware-toolkit** (`MIT`, GPLv3-compatible), the combined work inherits **GPL-3.0-only** while preserving all upstream copyright and permission notices below.

- **NikonFirmwarePatch** (`GPL-3.0-only`):
  `Copyright (C) 2026 Xinmiao Zhao and contributors`
- **Z9 Firmware Toolkit** (`MIT License`):
  `Copyright (c) 2026 Z9 Firmware Toolkit contributors`
- **Z9FirmwarePatch** (`GPL-3.0-only`):
  `Copyright (C) 2026 jamesphotography / Z9FirmwarePatch contributors`

> **Notice of Modification (GPLv3 §5(a)) / 修改声明**：
> 基于 [NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch)（`b01d1a6`，原作者 Xinmiao Zhao 及贡献者，`GPL-3.0-only`）的模块化构建与校验架构，以及 `z9-firmware-toolkit`（`a9cae9e`，`MIT`）的 Nikon Z9 C5.32 差异补丁成果。由 `jamesphotography` 于 **2026-12-27** 修改并适配为专注 Nikon Z9 C5.32 的独立模块化工具链，主要改动包括：Z9 C5.32 零密钥 XOR 流与 `K8` 签名后缀恢复、模块化 `Z9EG1` 差异包拆分（`raw-precapture`、`af-models`、`video-quality`、`log-colour`、`open-gate`、`open-gate-fix`）、共享字符串池与冷启动 copy bound 管理、独立校验器 `verify.py`、自定义版本号/标签支持及自动化回归测试。

---

## Upstream Projects & References / 上游项目与参考来源

1. **[XinmiaoZhao/NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch)** (commit `b01d1a6`, `GPL-3.0-only`)
   - Modular `patch.py` / `verify.py` / `features.py` architecture, zero-key XOR table recovery concept, and upstream Z8 RAW pre-capture / video / colour research.
2. **[z9-firmware-toolkit](https://github.com/monolight-33/z9-firmware-toolkit)** (commit `a9cae9e`, `MIT License`)
   - Z9 C5.32 `base_v3` RAW pre-capture relocation, `FINAL35` 14-feature patch set, `FINAL40_OGTEST` Open Gate menu persistence override, and real-device freeze analysis (`docs/dev-safety-rules.md`).
3. **[Nikon Hacker — nikon-firmware-tools](https://github.com/simeonpilgrim/nikon-firmware-tools/blob/main/Nikon-Patch/LocalUI/Package.cs)**
   - Referenced for studying the Nikon firmware container XOR indexing structure. Neither its source code nor any lookup tables are included in this repository.
4. **External Development Tools (Not Bundled) / 外部开发工具（未随本仓库分发）**
   - **[WonderLantern/z9-qemu](https://github.com/WonderLantern/z9-qemu)** & **QEMU**: offline Z9 emulation environment referenced in `docs/emulator.md` and `tools/z9-qemu/`.
   - **Fenestra** (`release/v1.0`, commit `00c83d8`): module runtime & SDK referenced in `README.md`.
   - **[AnyZcam/ZFlashKit](https://github.com/AnyZcam/ZFlashKit)** & **ZFlashCore** (`CC BY-NC-SA 4.0`): used by `tools/recovery/` through its command line only; none of its code is included.
   - These external projects remain under their respective licenses and are not redistributed here.

---

## Preserved MIT Notice (z9-firmware-toolkit)

The Z9 C5.32 feature diff data in `patches/z9/blobs/` incorporates patch data derived from `z9-firmware-toolkit`, originally distributed under the MIT License:

```text
MIT License

Copyright (c) 2026 Z9 Firmware Toolkit contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## No Official Firmware or Keys / 不包含官方固件与密钥

This repository **does not contain or distribute** any official Nikon firmware, patched firmware binaries, XOR key tables, or signing keys. Users must supply their own official Nikon Z 9 C5.32 firmware (`Z_9_0532.bin`). The license of this repository does not grant any rights to user-supplied Nikon firmware.

Nikon and Z 9 are trademarks of Nikon Corporation. This project is independent and is not affiliated with, endorsed by, or supported by Nikon Corporation.

## Experimental Use & Disclaimer / 实验性质与免责声明

Generated firmware images are experimental. Building, installing, or using modified firmware may cause data loss, camera malfunction, or permanent hardware damage. The authors and contributors provide this software **AS IS**, without warranty of any kind, and accept no liability for any damage or loss.

本项目生成的固件属于实验性质。构建、刷写或使用修改版固件可能导致数据丢失、相机异常或不可逆硬件损坏。作者及贡献者不提供任何形式的担保，也不对由此产生的任何损失或损坏承担责任。
