#!/usr/bin/env bash
# 在 Mac 上一条命令测试固件包: 取出主程序，送进 lima 虚拟机，冷启动并走菜单。
# 用法: tools/z9-qemu/test_firmware.sh <Z_9_xxxx.bin> [轮数，默认 1]
# 环境变量: Z9_VM 虚拟机名（默认 z9）；Z9_VM_HOME 虚拟机内目录（默认 z9，相对用户主目录）
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; FW="${1:?需要固件路径}"; N="${2:-1}"
VM="${Z9_VM:-z9}"; H="${Z9_VM_HOME:-z9}"; ID="$(date +%Y%m%d-%H%M%S)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
python3 -B "$ROOT/tools/extract_main.py" "$FW" "$T/candidate.bin"
WAS="$(limactl list --format '{{.Status}}' "$VM")"
[ "$WAS" = Running ] || limactl start "$VM" --tty=false >/dev/null 2>&1
VMHOME="$(limactl shell --workdir /tmp "$VM" -- bash -c 'echo $HOME')"
limactl cp "$T/candidate.bin" "$VM:$VMHOME/$H/fw/candidate-$ID.bin"
limactl cp "$ROOT/tools/z9-qemu/run_checks.sh" "$VM:$VMHOME/$H/run_checks.sh"
r=0; limactl shell --workdir /tmp "$VM" -- env Z9_HOME="$VMHOME/$H" bash "$VMHOME/$H/run_checks.sh" \
  "$VMHOME/$H/runs/$ID" "$N" "$VMHOME/$H/fw/candidate-$ID.bin" || r=$?
limactl shell --workdir /tmp "$VM" -- rm -f "$VMHOME/$H/fw/candidate-$ID.bin"
[ "$WAS" = Running ] || limactl stop "$VM" >/dev/null 2>&1
exit $r
