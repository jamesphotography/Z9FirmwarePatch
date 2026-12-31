#!/usr/bin/env python3
"""Desktop builder for Nikon Z9 C5.32 (macOS and Windows). Uses the same build code as patch.py.

Run from source:  python3 app/z9_builder.py
Headless check:   z9_builder --self-test [Z_9_0532.bin output-dir]
"""
from __future__ import annotations

from datetime import datetime
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, ttk
import tkinter.font as tkfont
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from app import core
from features import FEATURES, PRESETS
from patch import build_files
from patches.z9.image import load_blob

GUIDE_URL = "https://github.com/jamesphotography/Z9FirmwarePatch/blob/main/docs/recovery.md"
STEPS = {
    "read": "正在读取官方固件…",
    "compose": "正在加入所选功能…",
    "verify": "正在独立校验…",
    "write": "正在写入并核对文件…",
}
GOOD, WARN, BAD = "#2a9d4a", "#c77700", "#d13b3b"
WIDTH = 660


def open_folder(path: Path) -> None:
    if sys.platform == "win32":
        os.startfile(path)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])


class Builder(ttk.Frame):
    def __init__(self, root: tk.Tk):
        super().__init__(root, padding=(22, 16))
        self.root = root
        self.events: queue.Queue = queue.Queue()
        self.firmware: Path | None = None
        self.parent_dir = Path.home() / "Downloads"
        if not self.parent_dir.is_dir():
            self.parent_dir = Path.home()
        self.result: Path | None = None
        self.busy = False
        self.selected = set(PRESETS["photo"])
        self.checks = {name: tk.BooleanVar(value=name in self.selected) for name in FEATURES}
        self.accepted = tk.BooleanVar(value=False)
        self.controls: list[ttk.Widget] = []

        root.title("Z9 固件构建器")
        root.resizable(False, False)
        base = tkfont.nametofont("TkDefaultFont")
        size = base.cget("size")
        self.bold = base.copy()
        self.bold.configure(weight="bold")
        self.head = base.copy()
        self.head.configure(weight="bold", size=size + (3 if size > 0 else -4))
        self._layout()
        self.pack(fill="both", expand=True)
        self._refresh()
        root.protocol("WM_DELETE_WINDOW", self._close)
        root.after(80, self._poll)

    def _text(self, parent, text="", font=None, colour=None, wrap=WIDTH):
        label = ttk.Label(parent, text=text, wraplength=wrap, justify="left")
        if font:
            label.configure(font=font)
        if colour:
            label.configure(foreground=colour)
        return label

    def _button(self, parent, text, command):
        button = ttk.Button(parent, text=text, command=command)
        self.controls.append(button)
        return button

    def _layout(self) -> None:
        self._text(self, "1. 选择官方固件", self.head).pack(anchor="w")
        row = ttk.Frame(self)
        row.pack(fill="x", pady=(4, 12))
        self._button(row, "选择文件…", self._pick_firmware).pack(side="right", anchor="n")
        self.firmware_label = self._text(row, "需要尼康官网下载的 Z 9 固件 C5.32（Z_9_0532.bin）。本工具不提供。", wrap=WIDTH - 130)
        self.firmware_label.pack(side="left")

        self._text(self, "2. 选择功能", self.head).pack(anchor="w")
        for name in FEATURES:
            title, what, known = core.DESCRIPTIONS[name]
            box = ttk.Checkbutton(self, text=title, variable=self.checks[name], command=lambda n=name: self._toggle(n))
            box.pack(anchor="w", pady=(6, 0))
            self.controls.append(box)
            self._text(self, what, wrap=WIDTH - 26).pack(anchor="w", padx=(26, 0))
            self._text(self, known, colour="#808080", wrap=WIDTH - 26).pack(anchor="w", padx=(26, 0))
        self.evidence_label = self._text(self, font=self.bold)
        self.evidence_label.pack(anchor="w", pady=(10, 12))

        self._text(self, "3. 生成", self.head).pack(anchor="w")
        row = ttk.Frame(self)
        row.pack(fill="x", pady=4)
        self._button(row, "更改…", self._pick_output).pack(side="right", anchor="n")
        self.output_label = self._text(row, wrap=WIDTH - 130)
        self.output_label.pack(side="left")
        accept = ttk.Checkbutton(
            self,
            text="我知道：刷入改版固件可能让相机开不了机，也可能影响保修，风险由我承担。",
            variable=self.accepted,
            command=self._refresh,
        )
        accept.pack(anchor="w", pady=(4, 8))
        self.controls.append(accept)

        row = ttk.Frame(self)
        row.pack(fill="x")
        self.build_button = ttk.Button(row, text="生成固件", command=self._build, default="active")
        self.build_button.pack(side="left")
        self.open_button = ttk.Button(row, text="打开文件夹", command=lambda: self.result and open_folder(self.result))
        self.open_button.pack(side="left", padx=8)
        ttk.Button(row, text="刷机前必读", command=lambda: webbrowser.open(GUIDE_URL)).pack(side="left")
        self.bar = ttk.Progressbar(row, mode="indeterminate", length=170)
        self.status = self._text(self)
        self.status.pack(anchor="w", pady=(10, 0))

    def _toggle(self, name: str) -> None:
        self.selected = core.toggle(self.selected, name, self.checks[name].get())
        for key, var in self.checks.items():
            var.set(key in self.selected)
        self._refresh()

    def _refresh(self) -> None:
        if self.selected:
            level, text = core.evidence(self.selected)
            self.evidence_label.configure(text=text, foreground={"camera": GOOD, "qemu": WARN, "untested": BAD}[level])
        else:
            self.evidence_label.configure(text="请至少选择一项功能。", foreground=WARN)
        self.output_label.configure(text=f"保存到：{self.parent_dir}（自动新建文件夹）")
        for widget in self.controls:
            widget.state(["disabled" if self.busy else "!disabled"])
        ready = bool(self.firmware and self.selected and self.accepted.get() and not self.busy)
        self.build_button.state(["!disabled" if ready else "disabled"])
        self.open_button.state(["!disabled" if self.result and not self.busy else "disabled"])

    def _pick_firmware(self) -> None:
        name = filedialog.askopenfilename(parent=self.root, title="选择官方 Z_9_0532.bin", filetypes=[("尼康固件", "*.bin")])
        if name:
            self.load_firmware(Path(name))

    def load_firmware(self, path: Path) -> None:
        self.firmware = None
        self.firmware_label.configure(text="正在核对…", foreground="")
        self._run("firmware", lambda: core.check_firmware(path) or path)

    def _pick_output(self) -> None:
        name = filedialog.askdirectory(parent=self.root, title="保存到哪个文件夹", initialdir=self.parent_dir)
        if not name:
            return
        try:
            core.check_output_parent(Path(name))
        except (ValueError, OSError) as error:
            self.status.configure(text=str(error), foreground=BAD)
            return
        self.parent_dir = Path(name)
        self.status.configure(text="")
        self._refresh()

    def _build(self) -> None:
        firmware, chosen, parent = self.firmware, core.ordered(self.selected), self.parent_dir
        self.result = None

        def work():
            core.check_output_parent(parent)
            out = core.output_dir(parent, datetime.now())
            report = build_files(
                firmware, chosen, core.VERSION, core.TAG, out,
                progress=lambda step: self.events.put(("step", step)),
            )
            return out, report["output_sha256"]

        self._run("built", work)

    def _run(self, kind: str, work) -> None:
        self.busy = True
        self.bar.pack(side="right")
        self.bar.start(12)
        self._refresh()

        def target():
            try:
                self.events.put((kind, work()))
            except Exception as error:  # shown to the user; nothing is written unless verification passed
                self.events.put((kind + "-failed", error))

        threading.Thread(target=target, daemon=True).start()

    def _poll(self) -> None:
        while not self.events.empty():
            self._handle(*self.events.get())
        self.root.after(80, self._poll)

    def _handle(self, kind: str, value) -> None:
        if kind == "step":
            self.status.configure(text=STEPS[value], foreground="")
            return
        self.busy = False
        self.bar.stop()
        self.bar.pack_forget()
        if kind == "firmware":
            self.firmware = value
            self.firmware_label.configure(text=f"✓ 官方 C5.32，校验一致\n{value}", foreground=GOOD)
        elif kind == "firmware-failed":
            self.firmware_label.configure(text=str(value), foreground=BAD)
        elif kind == "built":
            self.result, digest = value
            self.status.configure(
                text=f"✓ 已生成并通过独立校验：{core.OUTPUT_NAME}\nSHA-256：{digest}\n"
                "这只说明文件正确，不代表刷机安全。刷机前先看“刷机前必读”，并准备好救砖卡。\n"
                "文件名和相机里显示的版本号都与官方版相同，请勿混淆。",
                foreground=GOOD,
            )
        else:
            self.status.configure(text=f"没有生成可用的固件：{value}", foreground=BAD)
        self._refresh()

    def _close(self) -> None:
        if not self.busy:  # never leave a half-written package behind
            self.root.destroy()


def self_test(args: list[str]) -> None:
    """Prove a packaged app contains everything it needs. Any failure gives a non-zero exit code."""
    for name in ("string-pool", *FEATURES):
        load_blob(name)
    root = tk.Tk()
    Builder(root)
    root.update()
    root.destroy()
    if args:
        firmware, output = map(Path, args)
        core.check_firmware(firmware)
        build_files(firmware, PRESETS["photo"], core.VERSION, core.TAG, output)


def main() -> None:
    if sys.argv[1:2] == ["--self-test"]:
        self_test(sys.argv[2:])
        return
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text on high-DPI screens
    root = tk.Tk()
    Builder(root)
    root.mainloop()


if __name__ == "__main__":
    main()
