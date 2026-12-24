#!/usr/bin/env python3
"""给 z9-qemu (02990ab) 的 tools/guest.py 加两个开关，仅用于模拟器。参数: z9-qemu 目录
WL_ALLOW_MODIFIED=1  接受改过的主程序（长度仍须一致），结果里记录实际哈希
WL_EXTRA_MACHINE     以 | 分隔的额外 -M 属性
默认行为不变。上游许可证 GPL-2.0-or-later。
"""
import sys
from pathlib import Path

p = Path(sys.argv[1]) / 'tools/guest.py'
s = p.read_text()

def sub(old, new):
    global s
    assert s.count(old) == 1, '上游代码已变化，未找到: ' + old
    s = s.replace(old, new)

sub("self.firmware.stat().st_size!=81823629 or sha(self.firmware)!=MAIN_SHA:",
    "self.firmware.stat().st_size!=81823629 or (os.environ.get('WL_ALLOW_MODIFIED')!='1' and sha(self.firmware)!=MAIN_SHA):")
sub("machine=','.join([spec['machine'],*spec['properties'],'statistics-raw='+str(raw)])",
    "extra=[x for x in os.environ.get('WL_EXTRA_MACHINE','').split('|') if x]\n"
    "        machine=','.join([spec['machine'],*spec['properties'],'statistics-raw='+str(raw),*extra])")
sub("firmware_sha256=MAIN_SHA,", "firmware_sha256=sha(self.firmware),")
p.write_text(s)
print('已修改', p)

# 输入模块也锁定整镜像哈希；放开后它们对取用数据区的指纹校验仍然有效
import re
helper = """

def firmware_ok(path):
    import os
    if os.environ.get('WL_ALLOW_MODIFIED') == '1':
        return os.path.getsize(path) == 81823629
    return sha(path) == MAIN_SHA
"""
q = Path(sys.argv[1]) / 'tools/probe.py'
q.write_text(q.read_text() + helper)
for f in sorted((Path(sys.argv[1]) / 'tools').glob('*_input.py')):
    t = f.read_text()
    new, n = re.subn(r'sha\((MAIN|g\.firmware)\)\s*!=\s*MAIN_SHA', r'not firmware_ok(\1)', t)
    if n:
        new, m = re.subn(r'from probe import MAIN_SHA,\s*sha', 'from probe import MAIN_SHA, sha, firmware_ok', new)
        assert m == 1, f.name
        f.write_text(new)
        print('已修改', f.name)
