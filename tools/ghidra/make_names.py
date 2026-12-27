#!/usr/bin/env python3
"""从 z9-firmware-toolkit 生成命名清单。参数: toolkit目录 主程序.bin 输出.tsv
列: 类型(code|ram|data) 地址 名称 说明
函数名只取自 retarget_v2_manifest.json（作者第二版重定位），并用本固件里的 BL 调用次数复查：
没有任何直接调用的加后缀 _q。不使用 dev/maps 下的 z9_pointer_map*.json 和
z9_precapture_map_final.json：2026-12-24 检查发现其中地址几乎都不是函数入口。
"""
import collections, json, re, struct, sys
T, BIN, OUT = sys.argv[1:4]
BASE = 0x40160000
b = open(BIN, 'rb').read()
calls = collections.Counter()
for i in range(0, len(b) - 3, 4):
    w = struct.unpack_from('<I', b, i)[0]
    if w >> 26 == 0b100101:
        imm = w & 0x3ffffff
        imm -= (1 << 26) if imm >> 25 else 0
        calls[BASE + i + 4 * imm] += 1
m = json.load(open(T + '/dev/src/payload/retarget_v2_manifest.json'))

# 作者文档中说明用途的地址（未逐项独立核对）
DOC = {0x40567d78: 'menu_vft_apply_setting_ids', 0x403e74ac: 'setting_set',
       0x4056a66c: 'menu_framesize_summary', 0x40564220: 'menu_vft_summary', 0x40564f24: 'menu_vft_commit'}
DATA = {0x41ffbeb8: 'nraw_param_table', 0x42752600: 'language_table',
        0x44d519b0: 'menu_state_table', 0x44d13230: 'menu_page_descriptors'}

def ident(x): return re.sub(r'\W+', '_', x).strip('_')
rows, taken = [], set(DOC) | set(DATA)
for e in m['code']:
    va = int(e['z9'], 16); n = calls[va]
    rows.append(('code', va, ident(e['name']) + ('' if n else '_q'),
                 f"v2 重定位 Z8 {e['z8']}，sim={e['sim']} votes={e['votes']}，直接调用 {n} 次"))
    taken.add(va)
for x in json.load(open(T + '/dev/maps/z8_to_z9_symbols.json'))['symbols']:
    if x['z9_va'] and int(x['z9_va'], 16) not in taken:
        va = int(x['z9_va'], 16); taken.add(va)
        rows.append(('code', va, 'z8sym_' + x['z8_va'][2:].upper() + ('' if x['confidence'] == 'high' else '_q'),
                     f"对应 Z8 {x['z8_va']}（可能在函数中段）；置信度 {x['confidence']}"))
rows += [('code', va, n, '作者文档') for va, n in DOC.items()]
rows += [('data', va, n, '作者文档') for va, n in DATA.items()]
# v2 清单里这几个设置地址是错的；改用固件设置表查得并经模拟器确认的地址
FIX = {'G_QTYPE': 0xa03f1ea40, 'G_QGRADE': 0xa03f1ea44, 'G_QSTAR': 0xa03f1ea48}
for name, va in list(FIX.items()) + [('G_RAWREC', 0xa03f1ea50)]:
    rows.append(('ram', va, name, '固件设置表 + 模拟器确认 2026-12-24'))
for e in m['ram']:
    if e['name'] in FIX: continue
    c = e.get('confidence')
    rows.append(('ram', int(e['z9'], 16), ident(e['name']) + ('' if c == 'high' else '_q'), f'v2 RAM 映射；置信度 {c}'))
with open(OUT, 'w') as o:
    for k, va, n, why in rows: o.write(f'{k}\t{va:#x}\t{n}\t{why}\n')
v2 = [calls[int(e['z9'], 16)] for e in m['code']]
print('行数', dict(collections.Counter(r[0] for r in rows)), 'v2函数', len(v2), '有直接调用', sum(map(bool, v2)),
      '未解析(不命名)', len(m['unresolved_code']))
