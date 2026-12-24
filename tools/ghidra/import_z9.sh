#!/usr/bin/env bash
# 将 Z9 C5.32 主程序按正确基址导入 Ghidra 并自动分析。
# 用法: tools/ghidra/import_z9.sh firmware/z9_c532_main.bin
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
source "$ROOT/tools/env.sh"
BIN="${1:?需要主程序文件路径}"
WANT=6380ded18395ce11cb327c766721274c85127d2cf1a1e887ee60e3d156810bdd
GOT="$(shasum -a 256 "$BIN" | cut -d' ' -f1)"
[ "$GOT" = "$WANT" ] || { echo "哈希不符，拒绝导入: $GOT" >&2; exit 1; }
HEADLESS="$(brew --prefix ghidra)/libexec/support/analyzeHeadless"
mkdir -p "$ROOT/ghidra"
export MAXMEM="${MAXMEM:-16G}"
exec "$HEADLESS" "$ROOT/ghidra" z9_c532 -import "$BIN" \
  -loader BinaryLoader -loader-baseAddr 0x40160000 \
  -processor AARCH64:LE:64:v8A -log "$ROOT/ghidra/import.log"
