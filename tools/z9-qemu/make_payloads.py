# 用容器密文的逐字节异或差，把补丁转到已取出的明文主程序上（XOR 按位置，不需要密钥）
import sys,gzip,struct,hashlib,json,glob,numpy as np
P,T=sys.argv[1:3]
off=np.fromfile(P+'/firmware/official/Z_9_0532.bin',np.uint8)
stock=np.fromfile(P+'/firmware/z9_c532_main.bin',np.uint8); B=0x20+0x8e0f4; N=len(stock)
def patched(path):
    r=gzip.open(path).read(); assert r[:8]==b'Z9PATCH1'; n,=struct.unpack_from('<I',r,8); o=12; b=off.copy()
    for _ in range(n):
        p,l=struct.unpack_from('<QI',r,o); o+=12; assert p+l<=len(b) and o+l<=len(r); b[p:p+l]=np.frombuffer(r[o:o+l],np.uint8); o+=l
    return b
f35=stock^(off[B:B+N]^patched(T+'/patches/final35.patch.gz')[B:B+N])
def put(name,a,want):
    h=hashlib.sha256(a.tobytes()).hexdigest(); ok=h.startswith(want) or h==want
    print(name,h[:16],'与作者一致' if ok else '不一致，期望 '+want[:16])
    if ok: a.tofile(P+f'/firmware/payloads/{name}.bin')
put('final35',f35,'9cfbd759cccdb1fa5a0505790c04bf89e3afaca8c17f48032e96645700c3eeb4')
f40=f35.copy()
for f in sorted(glob.glob(T+'/dev/features/final40_ogtest/*.json')):
    j=json.load(open(f)); L=j['patch'] if isinstance(j,dict) else j
    for q in L:
        o=int(q['eg_offset'],16) if isinstance(q['eg_offset'],str) else q['eg_offset']; d=np.frombuffer(bytes.fromhex(q['new']),np.uint8); f40[o:o+len(d)]=d
    print(' 叠加',f.split('/')[-1],len(L),'处')
put('final40',f40,'94a5e8bfd843f7687f3e5434e94de9e2c6afe8a3852508e2c06d578ffb726852')
