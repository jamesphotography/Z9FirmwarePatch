#!/usr/bin/env bash
# 在虚拟机里对一个或多个主程序做冷启动 + 菜单测试。一般由 test_firmware.sh 调用。
# 用法: run_checks.sh <输出目录> <每个镜像的轮数> <主程序.bin>...
# 每轮跑两条路径: raw（RAW 记录改为 HE）和 video（视频文件类型）。每次约 75 秒，同时跑 2 个。
set -euo pipefail
export B="${Z9_HOME:-$HOME/z9}"; export OUT="$1"; N="$2"; shift 2
[ ! -e "$OUT" ] || { echo "输出目录已存在: $OUT"; exit 1; }
mkdir -p "$OUT"; cd "$B"; . z9-qemu/.venv/bin/activate
export Z9M_TOOLS="$B/z9m/tools" QMENU_RAW="$B/fw/z9-14bit.raw" QMENU_RUNS="$OUT"
one(){
  case $1 in
    raw) a='menu,menu,menu,left,left,right,down*8,ok,down,ok';;
    video) a='menu,menu,menu,left,left,down,right,down*5,ok,up*3,ok,ok,ok';;
  esac
  n="$(basename "$3" .bin)_$1_$2"; r=0
  QMENU_LOCK="$OUT/$n.lock" timeout 150 python qmenu/qmenu.py run --qemu "$B/build/build/qemu-system-aarch64" \
    --image "$3" --out "$OUT/$n" --gap-seconds 0.6 --actions "$a" >"$OUT/$n.log" 2>&1 </dev/null || r=$?
  shots=$(find "$OUT/$n/run" -name '0*.png' 2>/dev/null | wc -l)
  if [ $r = 0 ]; then echo "通过 $n 截图 $shots"; else echo "失败 $n 退出码 $r 截图 $shots: $(tail -1 "$OUT/$n.log" | cut -c1-160)"; fi
}
export -f one
# 同时最多 2 个：每个模拟器 4 个 vCPU，再多会让时序失真
for i in $(seq "$N"); do for f in "$@"; do printf '%s\0' raw "$i" "$f" video "$i" "$f"; done; done \
  | xargs -0 -P 2 -n 3 bash -c 'one "$@"' _ | tee "$OUT/summary.txt"
ok=$(grep -c '^通过' "$OUT/summary.txt" || true); all=$(wc -l <"$OUT/summary.txt")
echo "合计 $ok / $all 通过；截图和日志在 $OUT"; [ "$ok" = "$all" ]
