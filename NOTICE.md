# Attribution, Copyright, and License Scope / 版权继承、上游署名与许可说明

## License & Copyright Inheritance / 许可与版权继承

The **program code, documentation and every patch except the AF models** in this repository (`Z9FirmwarePatch`) are licensed under **GNU General Public License v3.0 only (`GPL-3.0-only`)**; see [LICENSE](LICENSE). Files that state another license keep it.

The **AF model weights are not under the GPL**. They are the work of `YCX81` and contributors, under **CC BY-NC-SA 4.0** with a photography exception; see the next section.

本仓库的**程序代码、文档以及除 AF 模型外的补丁**采用 GPL-3.0-only，文件内另有许可说明的从其说明。**AF 模型权重不属于 GPL 范围**，它们是 `YCX81` 及贡献者的作品，采用带摄影例外的 CC BY-NC-SA 4.0，见下一节。

Because this project adapts the modular patch/verify architecture and zero-key container recovery design from **NikonFirmwarePatch** (`GPL-3.0-only`) and incorporates Z9 C5.32 feature diff data derived from **z9-firmware-toolkit** (`MIT`, GPLv3-compatible), the code inherits **GPL-3.0-only** while preserving all upstream copyright and permission notices below.

- **NikonFirmwarePatch** (`GPL-3.0-only`):
  `Copyright (C) 2026 Xinmiao Zhao and contributors`
- **Z9 Firmware Toolkit** (`MIT License`):
  `Copyright (c) 2026 Z9 Firmware Toolkit contributors`
- **Z9FirmwarePatch** (`GPL-3.0-only`):
  `Copyright (C) 2026 jamesphotography / Z9FirmwarePatch contributors`

> **Notice of Modification (GPLv3 §5(a)) / 修改声明**：
> 基于 [NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch)（`b01d1a6`，原作者 Xinmiao Zhao 及贡献者，`GPL-3.0-only`）的模块化构建与校验架构，以及 `z9-firmware-toolkit`（`a9cae9e`，`MIT`）的 Nikon Z9 C5.32 差异补丁成果。由 `jamesphotography` 于 **2026-12-27** 修改并适配为专注 Nikon Z9 C5.32 的独立模块化工具链，主要改动包括：Z9 C5.32 零密钥 XOR 流与 `K8` 签名后缀恢复、模块化 `Z9EG1` 差异包拆分（`raw-precapture`、`af-models`、`video-quality`、`log-colour`、`open-gate`、`open-gate-fix`）、共享字符串池与冷启动 copy bound 管理、独立校验器 `verify.py`、自定义版本号/标签支持及自动化回归测试。

---

## AF Models / AF 对焦模型（CC BY-NC-SA 4.0）

`patches/z9/blobs/af-models.z9p.gz`, and any firmware built with `af-models`, contains seven model files from **[YCX81/expeed7-models](https://github.com/YCX81/expeed7-models)**:
`Copyright (c) 2026 YCX81 and repository contributors`.

`patches/z9/blobs/af-models.z9p.gz` 以及选用了 `af-models` 的固件，包含上述仓库的七个模型：

| 用途 / Use | 文件 / File | 作者 / Author | SHA-256 |
|---|---|---|---|
| 人 People | `PCNNP700.BIN` | YCX81 | `f5b0800857bbe9aacd9e4ae0ff8da704c2f79c941d11779a7a06bc94450df556` |
| 动物 Animal | `PCNNP740.BIN` | YCX81 | `7601c2aa6877a81c729c79a21ca12973ab5905f1f440818b9fd9cb29e3d15d1b` |
| 鸟 Bird | `PCNNP744_V4.BIN` | YCX81 | `e8bdffbbd230db63e8e8d451afa4377cdabfc5ac3d24ea759d97af158d12694a` |
| 车 Vehicle | `PCNNP750_CAL.BIN` | RdWing（校准 calibration），基于 based on YCX81 | `a5f1bb540d83d3dc44338e595feca75d4634e9330ff0986d0fc70d9d7f150d0c` |
| 飞机 Airplane | `PCNNP754.BIN` | YCX81 | `ebfdf5c2a568799c7ecc74f3bfd0fadc8c0f325c96d1368c0e90c8034b332682` |
| 自动模式动物 Auto animal | `QDATA_ANI_V2.BIN` | YCX81 | `1be1ce6e46203a1cbd9b422a4f4c695a121553b01034874aa1ba5b5b9431e82d` |
| 自动模式车辆 Auto vehicle | `QDATA_VEH_V2.BIN` | YCX81 | `70e33d0ffe4d7abf89d7da9423f60b15fd84b1ad54a0674fcb9145ac267f9f0e` |

- **Provenance / 来源**: we did not train these models. They were published in [YCX81/expeed7-models](https://github.com/YCX81/expeed7-models), placed in the Z9 firmware by [z9-firmware-toolkit](https://github.com/monolight-33/z9-firmware-toolkit) (`a9cae9e`), and taken over from there by this repository. Copyright stays with the original authors; the toolkit's MIT license does not cover them. 模型不是我们训练的：由 YCX81/expeed7-models 发布，经上游 z9-firmware-toolkit 放进 Z9 固件，本仓库从该上游带入。版权属于原作者，不适用该工具包的 MIT 许可。
- **License / 许可**: CC BY-NC-SA 4.0 plus a commercial photography exception. Full texts, unmodified: [LICENSE](LICENSES/expeed7-models/LICENSE), [EXCEPTIONS.md](LICENSES/expeed7-models/EXCEPTIONS.md), [NOTICE.md](LICENSES/expeed7-models/NOTICE.md).
- **Changes / 改动**: the weights are unchanged. The 64-byte `Z8M1` file header of the five `PCNNP` files is left out, and the data is stored as a difference to the official firmware. 权重未改动；五个 `PCNNP` 文件去掉了 64 字节的文件头，并以相对官方固件的差异形式保存。
- **Allowed / 可以**: using the models in your own camera, including for paid photography and filming. 在自己的相机上使用，包括有偿拍摄。
- **Not allowed / 不可以**: selling the models, or putting them in paid firmware, paid memory cards or paid flashing services. 出售模型，或把它们放进收费固件、收费存储卡、收费刷机服务。
- **Redistribution / 再分发**: keep the credit and these license files, and share adapted weights under the same license. 保留署名和以上许可文件；改过的权重须以相同许可分享。

> **Correction / 更正（2027-01-01）**：Earlier versions of this repository and the first `v5.32-photo-v0.1` packages did not credit the models and described everything as GPL-3.0. That was wrong; this section applies to them as well.
> 本仓库的早期版本和最初的 `v5.32-photo-v0.1` 下载包没有为模型署名，并把全部内容写成 GPL-3.0。这是错误的，以本节为准。

---

## Upstream Projects & References / 上游项目与参考来源

1. **[XinmiaoZhao/NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch)** (commit `b01d1a6`, `GPL-3.0-only`)
   - Modular `patch.py` / `verify.py` / `features.py` architecture, zero-key XOR table recovery concept, and upstream Z8 RAW pre-capture / video / colour research.
   - **Pre-RAW (`raw-precapture`) is derived from its `z8precapture/firmware.c`**, moved to Z9 C5.32 by z9-firmware-toolkit. Pre-RAW 源自它的 `z8precapture/firmware.c`，由 z9-firmware-toolkit 移植到 Z9。
2. **[z9-firmware-toolkit](https://github.com/monolight-33/z9-firmware-toolkit)** (commit `a9cae9e`, `MIT License`)
   - Port of Pre-RAW and placement of the AF models on Z9 C5.32. `base_v3` RAW pre-capture relocation, `FINAL35` 14-feature patch set, `FINAL40_OGTEST` Open Gate menu persistence override, and real-device freeze analysis (`docs/dev-safety-rules.md`).
3. **[YCX81/expeed7-models](https://github.com/YCX81/expeed7-models)** (`CC BY-NC-SA 4.0` + exception)
   - The AF models; see the section above. AF 对焦模型，见上一节。
4. **[Nikon Hacker — nikon-firmware-tools](https://github.com/simeonpilgrim/nikon-firmware-tools/blob/main/Nikon-Patch/LocalUI/Package.cs)**
   - Referenced for studying the Nikon firmware container XOR indexing structure. Neither its source code nor any lookup tables are included in this repository.
5. **External Development Tools (Not Bundled) / 外部开发工具（未随本仓库分发）**
   - **[WonderLantern/z9-qemu](https://github.com/WonderLantern/z9-qemu)** & **QEMU**: offline Z9 emulation environment referenced in `docs/emulator.md` and `tools/z9-qemu/`.
   - **Fenestra** (`release/v1.0`, commit `00c83d8`): module runtime & SDK referenced in `README.md`.
   - **[AnyZcam/ZFlashKit](https://github.com/AnyZcam/ZFlashKit)** & **ZFlashCore** (`CC BY-NC-SA 4.0`): used by `tools/recovery/` through its command line only; none of its code is included.
   - These external projects remain under their respective licenses and are not redistributed here.

---

## Preserved MIT Notice (z9-firmware-toolkit)

Apart from the AF model weights, the Z9 C5.32 feature diff data in `patches/z9/blobs/` incorporates patch data derived from `z9-firmware-toolkit`, originally distributed under the MIT License:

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
