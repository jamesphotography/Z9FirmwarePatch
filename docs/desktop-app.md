# 摄影版打包工具（macOS、Windows）

只做照片功能，不含任何视频改动。不用命令行：选官方固件，三选一，点“生成固件”。它和 `patch.py` 用的是同一套构建和校验代码。

下载：[Releases](https://github.com/jamesphotography/Z9FirmwarePatch/releases)。两个版本都没有正式签名，首次打开会被拦截：
- macOS：先双击一次，再到“系统设置 → 隐私与安全性”点“仍要打开”。
- Windows：先完整解压，运行里面的 `Z9FirmwareBuilder.exe`；弹出 SmartScreen 时点“更多信息 → 仍要运行”。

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
需要 Python 3.11+（带 Tk），不用装别的：
```bash
python3 app/z9_builder.py
```

## 打包
只能打包当前系统的版本，结果在 `build/app/dist/`：
```bash
python3 -m pip install -r app/requirements-build.txt
python3 app/package.py
```
- macOS 请用 python.org 的 Python；用 Homebrew 的，成品可能无法在较旧的系统上运行。
- `.github/workflows/desktop-app.yml` 会打包两个平台的版本并自检。
- 检查成品：`Z9FirmwareBuilder --self-test [官方固件 新输出目录]`，退出码 0 表示通过。

## 现状
- macOS（Apple 芯片）：在一台 Mac 上测过，生成的照片版与真机所用固件逐字节相同。
- Windows：还没有在真实电脑上测过。
