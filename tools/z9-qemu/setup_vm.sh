#!/usr/bin/env bash
# 在 Ubuntu 24.04（建议用专门的虚拟机）里搭好 Z9 模拟器和 qmenu 菜单测试工具。
# 用法: Z9_HOME=~/z9 bash setup_vm.sh   （需要 sudo 安装依赖；目录里已有的部分会跳过）
set -euo pipefail
B="${Z9_HOME:-$HOME/z9}"; HERE="$(cd "$(dirname "$0")" && pwd)"
QEMU_REV=02990ab; TOOLKIT_REV=a9cae9e
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git build-essential ninja-build patch pkg-config \
  python3-venv libglib2.0-dev libpixman-1-dev zlib1g-dev libfdt-dev libjpeg-dev libx265-dev libx264-dev \
  exfatprogs tesseract-ocr >/dev/null
mkdir -p "$B/fw" "$B/runs"; cd "$B"
[ -d z9-qemu ] || git clone -q https://github.com/WonderLantern/z9-qemu
git -C z9-qemu checkout -q "$QEMU_REV"
[ -d toolkit ] || git clone -q https://github.com/monolight-33/z9-firmware-toolkit toolkit
git -C toolkit checkout -q "$TOOLKIT_REV"
[ -e qmenu ] || cp -R toolkit/dev/src/qmenu qmenu
[ -d z9-qemu/.venv ] || python3 -m venv z9-qemu/.venv
. z9-qemu/.venv/bin/activate
pip install -q -r z9-qemu/requirements.txt -r z9-qemu/requirements-capture.txt pillow numpy
# 上游只接受官方主程序；z9m 是允许修改版的副本，z9-qemu 保持原样
if [ ! -d z9m ]; then cp -R z9-qemu z9m.tmp; python3 "$HERE/allow_modified.py" z9m.tmp; mv z9m.tmp z9m; fi
[ -x build/build/qemu-system-aarch64 ] || python3 z9-qemu/tools/build.py --work-dir "$B/build" --jobs "$(nproc)" >build.log 2>&1 \
  || { tail -20 build.log; exit 1; }
[ -f fw/z9-14bit.raw ] || python3 z9-qemu/tools/make_cmos.py --width 8256 --height 5504 --bits 14 --output "$B/fw/z9-14bit.raw"
build/build/qemu-system-aarch64 -M help | grep nikon-z9-lab
echo "完成: $B"
