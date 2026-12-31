#!/usr/bin/env bash
# 只读：一次连接内备份引导区和整片 NOR，不发送任何擦写命令。先读 docs/recovery.md。
# 用法: tools/recovery/backup.sh <新的输出目录>
# 备份含这台相机独有的校准数据：丢了无法重新下载，也不要公开或入库。
set -euo pipefail
O="${1:?需要输出目录}"; C="${ZFLASHCLI:-/Applications/ZFlashKit.app/Contents/Resources/bin/ZFlashCli}"
[ -x "$C" ] || { echo "没找到 ZFlashCli: $C"; exit 1; }
[ ! -e "$O" ] || { echo "输出目录已存在: $O"; exit 1; }
T=""
for _ in $(seq 60); do T="$(find /dev -maxdepth 1 -name 'cu.usbmodem*' | head -1)"; [ -n "$T" ] && break; sleep 1; done
[ -n "$T" ] || { echo "60 秒内没看到相机"; exit 1; }
mkdir -p "$O"; sleep 2; echo "端口 $T，保存到 $O"
r=0; "$C" --tty "$T" --connect-timeout 20s --progress-interval 5s batch info --next nor-stat \
  --next nor-hash 0x0 0x160000 --next nor-pull 0x0 0x160000 --out "$O/boot.bin" \
  --next nor-pull 0x0 0x08000000 --out "$O/nor_full.bin" \
  --next nor-hash 0x0 0x160000 --next nor-hash 0x5980000 0x2680000 >"$O/out.ndjson" 2>"$O/err.ndjson" || r=$?
echo "退出码 $r"; cut -c1-400 "$O/out.ndjson"; tail -2 "$O/err.ndjson" | cut -c1-400; ls -l "$O"; exit $r
