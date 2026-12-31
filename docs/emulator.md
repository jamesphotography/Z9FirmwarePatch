# QEMU 模拟器

用来在刷机前检查**冷启动和菜单**。连拍、RAW 预拍、AF、录像编码和真实时序都测不了。

## 搭建（Mac + lima，约几分钟）
在仓库根目录运行：
```bash
brew install lima
limactl start --name=z9 --cpus=8 --memory=12 --disk=40 --mount-none --tty=false template:ubuntu-24.04
VMHOME=$(limactl shell --workdir /tmp z9 -- bash -c 'echo $HOME')
limactl shell --workdir /tmp z9 -- mkdir -p "$VMHOME/setup"
limactl cp tools/z9-qemu/setup_vm.sh tools/z9-qemu/allow_modified.py "z9:$VMHOME/setup/"
limactl shell --workdir /tmp z9 -- bash "$VMHOME/setup/setup_vm.sh"
```
`setup_vm.sh` 可以重复运行，会固定使用这些版本：
[z9-qemu](https://github.com/WonderLantern/z9-qemu) `02990ab`、
[z9-firmware-toolkit](https://github.com/monolight-33/z9-firmware-toolkit) `a9cae9e`（提供 qmenu）、QEMU 10.2.4。

直接用 Ubuntu 24.04 的话，在仓库里运行 `bash tools/z9-qemu/setup_vm.sh`，然后用 `run_checks.sh` 测试。

## 测试固件
```bash
tools/z9-qemu/test_firmware.sh out/新目录/Z_9_0532.bin 3
```
每轮冷启动 2 次：一次把 RAW 记录改成 HE，一次进入视频文件类型页。每次约 75 秒，2 个并行。
全部通过时退出码为 0；截图和日志留在虚拟机的 `~/z9/runs/`。
脚本只判断有没有跑完，**菜单内容对不对要看截图**。

- 不要同时跑超过 2 个，每个模拟器有 4 个 vCPU。
- 偶发 `continuous native MCU reads ACK high` 时重跑，并记录次数，见 [STATUS.md](STATUS.md)。
- 冷启动失败（没有截图，`native ADC breakpoint` 之类报错）要当作真故障处理：05.92 在这里就是这样表现的。
- 同一固件多次运行，前 3 张实时取景截图可能不同，后面的菜单截图应逐字节相同。

## 自己写测试路径
qmenu 的 `--actions` 接受 `menu ok up down left right`，`down*5` 表示连按 5 次。
`--probe '名字=0x地址'` 可以同时读内存，地址用 `tools/setting_addr.py` 查。例子见 `tools/z9-qemu/run_examples.sh`。

## 复现上游的测试（可选）
`python3 -I tools/z9-qemu/make_payloads.py <本仓库目录> <z9-firmware-toolkit 目录>` 生成 FINAL35、FINAL40 主程序，需要 numpy，
以及 `python3 tools/extract_main.py firmware/official/Z_9_0532.bin firmware/z9_c532_main.bin` 的输出。
把结果放进虚拟机的 `~/z9/fw/` 后运行 `run_examples.sh`。2026-12-24 的结果：FINAL40 的 44 张截图与作者逐像素相同；
FINAL35 的 19 张中 16 张相同，前 3 张只有实时取景的快门读数不同。
