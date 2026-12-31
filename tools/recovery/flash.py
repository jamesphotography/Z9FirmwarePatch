#!/usr/bin/env python3
"""按计划把官方 C5.32 主程序写回相机。会擦写相机闪存；先读 docs/recovery.md。
用法: python3 tools/recovery/flash.py <计划目录>        只检查计划，不连接相机
      python3 tools/recovery/flash.py <计划目录> --go   真正写入，必须先得到相机主人明确同意
计划必须来自这台相机刚做的备份：每一块都带写入前的 CRC，内容对不上会拒绝写。
"""
import glob, json, os, subprocess, sys, time, zlib
from pathlib import Path

CLI = os.environ.get("ZFLASHCLI", "/Applications/ZFlashKit.app/Contents/Resources/bin/ZFlashCli")


def commands(d: Path, p: dict) -> list[list[str]]:
    cmds = [["nor-hash", "0x0", "0x160000"]]
    for u, old, new in p["units"]:
        f = d / f"u{u:04d}.bin"
        data = f.read_bytes()
        assert 11 <= u <= 715 and len(data) == 0x20000 and zlib.crc32(data) == new, f"计划文件不对: {f}"
        cmds.append(["nor-push", hex(u * 0x20000), hex(old), "--in", str(f)])
    return cmds + [["nor-hash", "0x0", "0x160000"], ["nor-hash", "0x5980000", "0x2680000"],
                   ["nor-hash", "0x160000", hex(0x5980000 - 0x160000)], ["nor-hash", "0x0", "0x8000000"]]


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--go"]
    if len(args) != 1:
        raise SystemExit(__doc__)
    d = Path(args[0]).resolve()
    p = json.loads((d / "plan.json").read_text())
    cmds = commands(d, p)
    if "--go" not in sys.argv:
        print("仅检查，不连接相机：", len(p["units"]), "块，", len(cmds), "条命令")
        return
    tty = next(iter(glob.glob("/dev/cu.usbmodem*")), None)
    if not tty:
        raise SystemExit("没看到相机")
    batch = [x for i, c in enumerate(cmds) for x in (["--next"] if i else []) + c]
    stamp = time.strftime("%H%M%S")
    with open(d / f"flash_{stamp}.out", "w+") as o, open(d / f"flash_{stamp}.err", "w") as e:
        rc = subprocess.run(["caffeinate", "-i", CLI, "--tty", tty, "--connect-timeout", "20s",
                             "--progress-interval", "10s", "batch"] + batch, stdout=o, stderr=e).returncode
        o.seek(0)
        rows = [json.loads(x) for x in o if x.strip()]
    ok = [r for r in rows if r["op"] == "nor-push" and r["result"] == "OK"]
    got = [int(r["data"]["crc32"], 16) for r in rows if r["op"] == "nor-hash" and r.get("data")]
    want = [p["boot"], p["boot"], p["tail"], p["eg"], p["full"]]
    print("退出码", rc, "写入成功", len(ok), "/", len(p["units"]))
    for r in rows:
        if r["result"] != "OK":
            print("失败", json.dumps(r, ensure_ascii=False)[:600])
    for name, x, y in zip(["写前引导区", "写后引导区", "校准数据区", "主程序区", "整片闪存"], got, want):
        print(name, "一致" if x == y else "不一致", f"{x:08x} {y:08x}")
    good = rc == 0 and got == want and len(ok) == len(p["units"])
    print("全部通过" if good else "未全部通过：先不要关机，保留现场再判断")
    raise SystemExit(0 if good else 1)


if __name__ == "__main__":
    main()
