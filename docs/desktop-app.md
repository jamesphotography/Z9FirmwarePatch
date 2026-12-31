# 桌面打包工具（macOS、Windows）

不用命令行：选官方固件，勾功能，点“生成固件”。它和 `patch.py` 用的是同一套构建和校验代码。

## 使用
1. 从尼康官网下载 Z 9 的 C5.32 固件，得到 `Z_9_0532.bin`。工具不提供固件，也不接受改过的固件或其他版本。
2. 打开“Z9 固件构建器”，选择这个文件。
3. 勾选功能。默认是 RAW 预拍和 AF 识别模型，这是我们唯一在真机上刷过的组合。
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
- 两个版本都没有正式签名，首次打开会被系统拦截。
