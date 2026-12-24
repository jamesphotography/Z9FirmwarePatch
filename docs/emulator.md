# z9-qemu 模拟器（Mac 上的 Linux 虚拟机）

2026-12-24 搭建并验证。只在电脑上运行，与相机无关。

## 环境
- lima 2.3.1，虚拟机名 `z9`：Ubuntu 24.04 arm64，8 核、12 GB、磁盘上限 40 GB，**不挂载主目录**。
- z9-qemu `02990ab`，QEMU 10.2.4，虚拟机内路径 `~/z9/`。
- 启动 / 停止：`limactl start z9` / `limactl stop z9`

## 补丁
公开版只接受原厂主程序。`tools/z9-qemu/allow_modified.py` 在副本 `~/z9/z9m` 上加
`WL_ALLOW_MODIFIED=1` 和 `WL_EXTRA_MACHINE`；原版 `~/z9/z9-qemu` 不改。

## 改版主程序
`python3 -I tools/z9-qemu/make_payloads.py <项目目录> <z9-firmware-toolkit 目录>`
用补丁前后容器的逐字节异或差套到原厂主程序上（不需要密钥），哈希与作者一致才写出。
输出在 `firmware/payloads/`（不入库）。需要 numpy。

## 运行示例
`limactl shell --workdir /tmp z9 -- bash -s < tools/z9-qemu/run_examples.sh`
重跑前删掉虚拟机里的 `~/z9/runs/ogfix3` 和 `ltreopen`。

## 验证结果
| 项目 | 结果 |
|---|---|
| 原厂 5.32，`run.py --menu-test` | 三次进出菜单与像素检查通过 |
| FINAL40_OGTEST `ogfix3`，44 步 | 44 张截图与作者逐像素相同 |
| FINAL35 `f35-lt-reopen`，19 步 | 16 张相同；前 3 张仅实时取景的快门读数不同 |

模拟器通过不等于真机安全，见 [开发避坑规则](dev-safety-rules.md)。拍照、录像、写卡未在此验证。
