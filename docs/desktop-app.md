# 摄影版打包工具（macOS、Windows）

只做照片功能，不含任何视频改动。不用命令行：选官方固件，三选一，点“生成固件”。它和 `patch.py` 用的是同一套构建和校验代码。

## 怎么得到工具
- **macOS**：不提供打包文件，请[从源码运行](#从源码运行)或[自己打包](#自己打包)，也可以让 AI 助手代劳（提示词见 [README](../README.md#怎么用)）。
- **Windows**：同样可以从源码运行，或到 [Releases](https://github.com/jamesphotography/Z9FirmwarePatch/releases) 下载。下载版没有正式签名：先完整解压，运行 `Z9FirmwareBuilder.exe`；弹出 SmartScreen 时点“更多信息 → 仍要运行”。

## 使用
1. 从尼康官网下载 Z 9 的 C5.32 固件，得到 `Z_9_0532.bin`。工具不提供固件，也不接受改过的固件或其他版本。
2. 打开“Z9 摄影版固件构建器”，选择这个文件。
3. 选一种：

| 选项 | 内容 | 测试情况 |
|---|---|---|
| 两个都刷（默认） | Pre-RAW + AF 对焦增强 | 我们的一台 Z9 刷过，冷启动和 Pre-RAW 正常 |
| 只刷 Pre-RAW | C15、C30 保存按下快门之前的 RAW | 模拟器冷启动通过，没上过真机 |
| 只刷 AF 对焦增强 | 替换人、动物、鸟、车、飞机的识别模型 | 模拟器冷启动通过，没上过真机 |

   AF 识别是否真的比原厂好，还没有对比过。
4. 生成。结果在新建的文件夹里：`Z_9_0532.bin`、`SHA256SUMS.txt`、`manifest.json`。
5. **刷机前先读 [recovery.md](recovery.md)。** 生成成功只说明文件正确，不代表刷机安全。

工具只在电脑上生成文件，不连接相机；选存储卡作为保存位置会被拒绝。
输出固定为 05.32，文件名和机内版本号都与官方版相同，不要弄混。要用别的版本号请用 `patch.py`。

## 从源码运行
需要 Python 3.11+，不用装别的库。推荐 [python.org](https://www.python.org/downloads/) 的安装包，自带窗口所需的 Tk。
macOS 自带的 `python3` 版本太旧。以下命令在 Windows 上把 `python3` 换成 `py`。
```bash
git clone https://github.com/jamesphotography/Z9FirmwarePatch
cd Z9FirmwarePatch
python3 app/z9_builder.py
```
没有 git，也可以在 GitHub 页面点“Code → Download ZIP”，解压后在该文件夹里运行最后一行。

## 命令行
不开窗口也能生成，结果与窗口版相同。`--output` 必须是还不存在的文件夹：
```bash
# 两个都刷
python3 patch.py /路径/Z_9_0532.bin --features raw-precapture af-models --version 05.32 --output out/both
# 只刷 Pre-RAW
python3 patch.py /路径/Z_9_0532.bin --features raw-precapture --version 05.32 --output out/pre-raw
# 只刷 AF 对焦增强
python3 patch.py /路径/Z_9_0532.bin --features af-models --version 05.32 --output out/af
```
完成后核对显示的 `sha256` 是否与 [README 的表](../README.md#有什么功能)一致。

## 自己打包
做成能双击打开的应用。只能打包当前系统的版本，必须用 `git clone` 得到的源码，结果在 `build/app/dist/`：
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows：.venv\Scripts\activate
python -m pip install -r app/requirements-build.txt
python app/package.py
```
- macOS 得到 `Z9FirmwareBuilder.app`，Windows 得到 `Z9FirmwareBuilder` 文件夹。
- 成品没有正式签名，建议只在自己的电脑上用。
- macOS 请用 python.org 的 Python；用 Homebrew 的，成品可能无法在较旧的系统上运行。
- `.github/workflows/desktop-app.yml` 会在两个平台上试打包并自检，只保留 Windows 版的文件。
- 检查成品：`Z9FirmwareBuilder --self-test [官方固件 新输出目录]`，退出码 0 表示通过。

## 现状
- macOS（Apple 芯片）：在一台 Mac 上测过，生成的照片版与真机所用固件逐字节相同。
- Windows：还没有在真实电脑上测过。
