# Z9 摄影版固件工具

给 Nikon Z9 官方固件 **C5.32** 加两项照片功能：**Pre-RAW** 和 **AF 对焦增强**。不改视频。
这是非官方的实验项目，与尼康无关。

**[怎么用](#怎么用)** · [Windows 版下载](https://github.com/jamesphotography/Z9FirmwarePatch/releases) · [测试指南](docs/testing.md) · [提交测试结果](https://github.com/jamesphotography/Z9FirmwarePatch/issues/new/choose) · [变砖怎么救](docs/recovery.md)

> ## ⚠️ 先看这里
> - 刷改版固件**可能让相机开不了机**，也可能影响保修。风险由你自己承担。
> - 我们只在**一台** Z9 上刷过，之前还[刷坏过一次](docs/incident-2026-12-28.md)，花了约两小时才救回来。
> - 相机如果有工作要用，或者你承担不起送修，**请不要刷**。
> - 2026-12-31 之前从本仓库生成的 Pre-RAW 固件有缺陷，会导致不开机，**不要刷**，请用新版工具重新生成。

## 有什么功能
| 功能 | 作用 | 现状 |
|---|---|---|
| **Pre-RAW** | C15、C30 高速连拍时，把按下快门之前的画面存成 RAW（HE、HE★）。原厂 C30 只能存 JPEG | HE★ 短连拍在真机上正常；HE 和长连拍没测过 |
| **AF 对焦增强** | 替换人、动物、鸟、车、飞机的识别模型（[YCX81 等人制作](#许可与署名)） | 真机上开机和拍照正常；**是否真的比原厂好，还没有对比过** |

三种选择，生成的文件是固定的，可以用 SHA-256 核对：

| 选项 | 测试情况 | 生成文件的 SHA-256 |
|---|---|---|
| 两个都刷（默认） | 一台真机 + 模拟器 | `c90785240950a2832d88d525404b19fa8baea060f06db5229b91529fca6d32f0` |
| 只刷 Pre-RAW | 只有模拟器 | `4f3d5be88f70daa1c8906fd3aa245c3ba9968a6a5b3452fa4116176f371eec7c` |
| 只刷 AF 对焦增强 | 只有模拟器 | `a9134cc1f654d9fc445fede44cadbc6d28ef6bea7978cc8512f907f4351fd404` |

模拟器只能检查开机和菜单，**通过了也不代表真机安全**。

## 怎么用

### 1. 准备官方固件和工具
**官方固件**：到尼康官网下载 Z 9 的 C5.32，得到 `Z_9_0532.bin`。我们不提供尼康固件，工具也只认这个版本。

**工具**：任选一种。我们不提供 Mac 版的打包文件，Mac 请用前两种。

**A. 让 AI 助手帮你做**（Claude Code、Codex 等能在电脑上运行命令的工具）。把路径改成你的，然后发给它：
```text
把 https://github.com/jamesphotography/Z9FirmwarePatch 克隆到本地，先读 AGENTS.md。
我的官方固件在：/路径/Z_9_0532.bin
请检查 Python 是否为 3.11 以上，运行测试，然后打开 app/z9_builder.py 的窗口让我自己选。
只在电脑上生成文件，不要刷机，不要碰存储卡。
```
想要能双击打开的应用，就再说一句“按 docs/desktop-app.md 帮我打包”。

**B. 自己用 Python 运行**。先装 [python.org](https://www.python.org/downloads/) 的 Python 3.11 或更新版本，不用装别的库：
```bash
git clone https://github.com/jamesphotography/Z9FirmwarePatch
cd Z9FirmwarePatch
python3 app/z9_builder.py
```
Windows 上把 `python3` 换成 `py`。不想开窗口，可以用[命令行](docs/desktop-app.md#命令行)；想自己打包，看[打包说明](docs/desktop-app.md#自己打包)。

**C. Windows 下载即用**。到 [Releases](https://github.com/jamesphotography/Z9FirmwarePatch/releases) 下载 zip，完整解压，运行 `Z9FirmwareBuilder.exe`。弹出 SmartScreen 时点“更多信息 → 仍要运行”。

### 2. 生成固件
<img src="docs/images/desktop-app.png" width="520" alt="Z9 摄影版固件构建器界面">

选官方固件 → 三选一 → 勾选风险确认 → 点“生成固件”。完成后核对显示的 SHA-256 与上表一致。

### 3. 刷机前准备
1. 读完[刷机准备与变砖恢复](docs/recovery.md)，想清楚变砖后怎么办。
   **最好先把救砖卡做好，并确认相机能用它连上电脑。** 卡没有真正连通过，就不算准备好。
   我们救砖时用的程序是自己改过的，因许可证不能放在这里；官方救砖程序没有在我们的 Z9 上成功过。
2. 电池充满。取下副厂镜头，用尼康原厂镜头或不装镜头。
3. 备份存储卡，然后在相机里格式化。
4. 把生成的 `Z_9_0532.bin` 复制到卡的根目录，只放这一个固件文件。Mac 可能多建一个 `._Z_9_0532.bin`，删掉它。

### 4. 刷入
1. 卡插 1 号槽，在相机的设定菜单里找到“固件版本”，按提示更新。**更新过程中不要关机，不要取电池。**
2. 完成后关机，取出电池等 10 秒，装回再开机。这一步叫冷启动，我们上次变砖就是在这时发现的。
3. 版本号仍然显示 C 5.32，和官方一样，**看不出是否刷成功**，要靠实拍判断。

### 5. 确认 Pre-RAW 生效
1. 画质选 RAW，RAW 压缩选高效率★（HE★），打开预拍，释放模式选 C15 或 C30。
2. 半按快门等一两秒，再按到底拍一小段。
3. 卡上出现的是 NEF，并且包含按到底之前的画面，就是成功了。也可以用 [ExifTool](https://exiftool.org) 看，
   应出现 `Pre-capture` 和 `C15` 或 `C30`：
   ```bash
   exiftool -ShootingMode -HighFrameRate -NEFCompression *.NEF
   ```

### 想恢复原厂
相机还能开机时，把官方 `Z_9_0532.bin` 放到卡上，用同样的方法更新。我们还没有从这个摄影版刷回官方的测试记录。
相机不能开机，看[变砖恢复](docs/recovery.md)，不要反复尝试开机。

## 请帮忙测试
我们只有一台 Z9，下面这些需要更多人验证。**自愿参加，风险自负；没有做好变砖准备的，请不要为了帮忙而刷机。**

- C30 按住 5–10 秒，松手后能不能正常停下、继续拍
- HE 格式的 Pre-RAW
- AF 识别和原厂比，更好、一样还是更差
- 只刷 Pre-RAW、只刷 AF 这两种固件在真机上的表现
- 录像、回放和长时间使用是否稳定
- Windows 版工具能不能正常使用（**不用刷机也能帮忙**）

步骤见[测试指南](docs/testing.md)，结果[在这里提交](https://github.com/jamesphotography/Z9FirmwarePatch/issues/new/choose)。没问题也请告诉我们，正常的结果同样有用。

## 常见问题
**支持 Z8 或其他版本的固件吗？** 不支持，只能用于 Z9 的 C5.32。Z8 请看 [NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch)。

**为什么不直接提供改好的固件？** 固件的版权属于尼康，我们只能提供修改工具。

**工具会动我的相机或存储卡吗？** 不会。它只在电脑上生成文件，也不允许直接保存到存储卡。

**能不能加视频功能？** 不加，这个项目只做照片。

## 我们变砖又救回来的经过
[![视频：Z9 变砖 180 分钟，绕过第 79 步救活](https://i.ytimg.com/vi/ecVmMYWSLD4/hqdefault.jpg)](https://www.youtube.com/watch?v=ecVmMYWSLD4)

▶ [YouTube 视频](https://www.youtube.com/watch?v=ecVmMYWSLD4)（中文，约 18 分钟） · [事故记录](docs/incident-2026-12-28.md) · [当天的完整对话](docs/history/README.md)

## 全部文档
| 给用户 | 给开发者和 AI 助手 |
|---|---|
| [打包工具说明](docs/desktop-app.md) | [AGENTS.md](AGENTS.md)：从这里开始 |
| [测试指南](docs/testing.md) | [现状与未解决的问题](docs/STATUS.md) |
| [刷机准备与变砖恢复](docs/recovery.md) | [开发说明](docs/development.md)：命令行、目录、编译 |
| [事故记录](docs/incident-2026-12-28.md) | [开发避坑规则](docs/dev-safety-rules.md)、[模拟器](docs/emulator.md) |
| | [Ghidra 分析](docs/ghidra-analysis-2026-12-24.md)、[无损 RAW 预拍研究](docs/feasibility-lossless-precapture.md) |

## 许可与署名
这个项目建立在别人的工作之上，感谢：

| 内容 | 作者 | 许可 |
|---|---|---|
| **AF 对焦模型** | [YCX81/expeed7-models](https://github.com/YCX81/expeed7-models)（YCX81；车辆模型由 RdWing 校准） | **CC BY-NC-SA 4.0**，另有摄影例外 |
| **Pre-RAW**、构建和校验的架构 | [XinmiaoZhao/NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch)（Xinmiao Zhao 及贡献者） | GPL-3.0 |
| 以上功能在 Z9 C5.32 上的移植 | [monolight-33/z9-firmware-toolkit](https://github.com/monolight-33/z9-firmware-toolkit) | MIT |
| Z9 模拟器 | [WonderLantern/z9-qemu](https://github.com/WonderLantern/z9-qemu)（只用于测试，不随工具提供） | GPL-2.0 |

- **程序代码、文档和除 AF 模型外的补丁**：GPL-3.0-only，见 [LICENSE](LICENSE)。
- **AF 模型不属于 GPL**：可以装在自己的相机上使用，包括有偿拍摄；**不能出售，也不能放进收费固件、收费存储卡或收费刷机服务**。选了 AF 的成品固件同样受此限制。

**AF 模型是怎么来的**：模型不是我们训练的。YCX81 等人在 [expeed7-models](https://github.com/YCX81/expeed7-models) 发布，上游 [z9-firmware-toolkit](https://github.com/monolight-33/z9-firmware-toolkit) 把它们放进 Z9 固件，我们再从这个上游项目带过来，权重没有改动。模型的版权属于原作者。

作者如果对署名或分发方式有意见，请[开 Issue](https://github.com/jamesphotography/Z9FirmwarePatch/issues) 告诉我们。完整的来源和许可见 [NOTICE.md](NOTICE.md)。本仓库不包含尼康官方固件或密钥，与尼康无关。
