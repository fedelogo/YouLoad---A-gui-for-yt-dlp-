# -*- coding: utf-8 -*-
# YouLoad :: downloader yt-dlp con coda, temi e qualita' configurabile
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, font as tkfont

CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".youload_config.json")

# ---------------------------------------------------------------- TEMI
THEMES = {
    "ascii": {
        "name": "ascii",
        "bg": "#000000", "surface": "#0d0a04", "surface2": "#171106",
        "border": "#5a4310", "fg": "#ffd75e", "dim": "#b97e1e",
        "accent": "#ff9e2c", "accent2": "#ffd24a", "on_accent": "#140b00",
        "ok": "#8ce05f", "err": "#ff5340", "warn": "#ffd75e", "info": "#ffb347",
        "grad": ["#8a5a12", "#cc7722", "#e08a1e", "#ff9e2c", "#ffb347", "#ffd24a", "#ffe066"],
        "mono_all": True, "brackets": True,
    },
    "dark": {
        "name": "Dark",
        "bg": "#000000", "surface": "#0e0816", "surface2": "#1a0f2b",
        "border": "#3b2260", "fg": "#f1e9ff", "dim": "#9d7cd0",
        "accent": "#a855f7", "accent2": "#c084fc", "on_accent": "#000000",
        "ok": "#c4a1ff", "err": "#ff5d7a", "warn": "#e879f9", "info": "#a78bfa",
        "grad": ["#4c1d95", "#6d28d9", "#8b5cf6", "#a855f7", "#d8b4fe"],
        "mono_all": False, "brackets": False,
    },
    "light": {
        "name": "Light",
        "bg": "#ffffff", "surface": "#ffffff", "surface2": "#ececec",
        "border": "#b5b5b5", "fg": "#000000", "dim": "#4a4a4a",
        "accent": "#d10000", "accent2": "#8f0000", "on_accent": "#ffffff",
        "ok": "#000000", "err": "#d10000", "warn": "#8f0000", "info": "#2b2b2b",
        "grad": ["#000000", "#5c0000", "#a30000", "#e50000"],
        "mono_all": False, "brackets": False,
    },
}
THEME_ORDER = ["ascii", "dark", "light"]

# ------------------------------------------------- banner "YouLoad" (figlet)
_LETTERS = {
    "Y": ["__   __", r"\ \ / /", r" \ V / ", "  | |  ", "  |_|  "],
    "o": ["       ", "  ___  ", r" / _ \ ", "| (_) |", r" \___/ "],
    "u": ["       ", " _   _ ", "| | | |", "| |_| |", r" \__,_|"],
    "L": [" _     ", "| |    ", "| |    ", "| |___ ", "|_____|"],
    "a": ["       ", "  __ _ ", " / _` |", "| (_| |", r" \__,_|"],
    "d": ["     _ ", "  __| |", " / _` |", "| (_| |", r" \__,_|"],
}
BANNER_LINES = ["".join(_LETTERS[ch][r] for ch in "YouLoad") for r in range(5)]
BANNER_COLS = max(len(l) for l in BANNER_LINES)

SPINNER = "|/-\\"
PCT_RE = re.compile(r"(\d{1,3}(?:\.\d+)?)%")


# ---------------------------------------------------------------- utilita'
def load_config():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_config(data):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass


def hex_rgb(h):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_hex(r, g, b):
    return "#%02x%02x%02x" % (int(r), int(g), int(b))


def lerp_grad(stops, t):
    t = max(0.0, min(1.0, t))
    pos = t * (len(stops) - 1)
    i = min(int(pos), len(stops) - 2)
    f = pos - i
    a, b = hex_rgb(stops[i]), hex_rgb(stops[i + 1])
    return rgb_hex(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f)


# ---------------------------------------------------------------- pulsanti
class AsciiButton(tk.Label):
    def __init__(self, master, app, text, command, primary=False):
        super().__init__(master, padx=8, pady=4, cursor="hand2")
        self.app, self.label, self.command = app, text, command
        self.primary, self.enabled = primary, True
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", lambda e: self.refresh())
        self.bind("<Button-1>", self._click)
        self.refresh()

    def refresh(self):
        t = self.app.theme
        txt = f"[ {self.label} ]" if t["brackets"] else f"  {self.label}  "
        if not self.enabled:
            self.configure(text=txt, bg=t["bg"] if t["brackets"] else t["surface2"],
                           fg=t["dim"], font=self.app.font("bold"), cursor="arrow")
        elif t["brackets"]:
            self.configure(text=txt, bg=t["bg"],
                           fg=t["accent"] if self.primary else t["fg"],
                           font=self.app.font("bold"), cursor="hand2")
        elif self.primary:
            self.configure(text=txt, bg=t["accent"], fg=t["on_accent"],
                           font=self.app.font("bold"), cursor="hand2")
        else:
            self.configure(text=txt, bg=t["surface2"], fg=t["fg"],
                           font=self.app.font("bold"), cursor="hand2")

    def _enter(self, _):
        if not self.enabled:
            return
        t = self.app.theme
        if t["brackets"]:
            self.configure(bg=t["accent"] if self.primary else t["fg"], fg=t["bg"])
        elif self.primary:
            self.configure(bg=t["accent2"])
        else:
            self.configure(bg=t["accent"], fg=t["on_accent"])

    def _click(self, _):
        if self.enabled:
            self.command()

    def set_enabled(self, v):
        self.enabled = v
        self.refresh()


class Chip(tk.Label):
    """Toggle/selettore piatto, completamente temabile."""
    def __init__(self, master, app, text, var, value=None):
        super().__init__(master, padx=10, pady=4, cursor="hand2")
        self.app, self.label, self.var, self.value = app, text, var, value
        self.enabled = True
        self.bind("<Button-1>", self._click)
        var.trace_add("write", lambda *a: self.refresh())
        self.refresh()

    def is_on(self):
        return bool(self.var.get()) if self.value is None else self.var.get() == self.value

    def _click(self, _):
        if not self.enabled:
            return
        self.var.set(not self.var.get()) if self.value is None else self.var.set(self.value)

    def refresh(self):
        t = self.app.theme
        on = self.is_on()
        txt = self.label
        if self.value is None:
            txt = ("[x] " if on else "[ ] ") + self.label
        bg = t["accent"] if on else t["surface2"]
        fg = t["on_accent"] if on else (t["fg"] if self.enabled else t["dim"])
        self.configure(text=txt, bg=bg, fg=fg, font=self.app.font("bold"),
                       cursor="hand2" if self.enabled else "arrow")

    def set_enabled(self, v):
        self.enabled = v
        self.refresh()


# ---------------------------------------------------------------- app
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("YouLoad")
        self.geometry("920x780")
        self.minsize(800, 660)

        fams = set(tkfont.families())
        self.mono = next((c for c in ("Consolas", "Cascadia Mono", "Menlo",
                          "DejaVu Sans Mono", "Liberation Mono", "Courier New") if c in fams), "Courier")
        self.ui_font = next((c for c in ("Segoe UI", "SF Pro Text", "Helvetica Neue",
                        "Ubuntu", "DejaVu Sans", "Arial") if c in fams), "Helvetica")

        self.cfg = load_config()
        key = self.cfg.get("theme", "ascii")
        self.theme_key = key if key in THEMES else "ascii"
        self.theme = THEMES[self.theme_key]

        self.process = None
        self.running = False
        self.abort_all = False
        self._closing = False
        self.percent = 0.0
        self.spin_i = 0
        self.phase = "ready"
        self.queue = [{"url": u, "status": "pending"} for u in self.cfg.get("queue", [])]
        self.run_list, self.run_pos = [], 0
        self.settings = {}
        self.themed = []          # (widget, kind, role)
        self.chips, self.buttons, self.options = [], [], []

        self.url_var = tk.StringVar()
        self.dest_var = tk.StringVar(value=self.cfg.get("dest", os.path.join(os.path.expanduser("~"), "Downloads")))
        self.threads_var = tk.StringVar(value=str(self.cfg.get("threads", 16)))
        self.split_var = tk.BooleanVar(value=bool(self.cfg.get("split", False)))
        self.format_var = tk.StringVar(value=self.cfg.get("format", "mp4"))
        self.res_var = tk.StringVar(value=self.cfg.get("res", "720p"))
        self.fps_var = tk.StringVar(value=str(self.cfg.get("fps", "30")))
        self.theme_var = tk.StringVar(value=self.theme["name"])

        self._build_ui()
        self.apply_theme()
        self.refresh_queue()
        self.update_quality_state()
        self._check_deps(log=True)
        self.url_entry.focus()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(120, self._animate)

    # -------------------------------------------------- font / registrazione
    def font(self, role):
        fam = self.mono if (self.theme["mono_all"] or role in ("mono", "banner")) else self.ui_font
        size = {"ui": 10, "bold": 10, "small": 9, "mono": 10, "banner": 13}[role]
        weight = "bold" if role in ("bold", "banner") else "normal"
        return (fam, size, weight)

    def reg(self, w, kind, role="ui"):
        self.themed.append((w, kind, role))
        return w

    def ui(self, fn, *a):
        try:
            self.after(0, fn, *a)
        except tk.TclError:
            pass

    # -------------------------------------------------- costruzione UI
    def _build_ui(self):
        root = self.reg(tk.Frame(self, padx=16, pady=10), "frame")
        root.pack(fill="both", expand=True)

        # barra superiore: menu tema + stato dipendenze
        top = self.reg(tk.Frame(root), "frame")
        top.pack(fill="x", pady=(0, 6))
        self.reg(tk.Label(top, text="THEME"), "dim", "bold").pack(side="left", padx=(0, 6))
        om = tk.OptionMenu(top, self.theme_var, *[THEMES[k]["name"] for k in THEME_ORDER],
                           command=self._on_theme_menu)
        om.configure(relief="flat", bd=0, highlightthickness=1, padx=8, pady=2)
        om.pack(side="left")
        self.options.append((om, False))
        self.reg(om, "option", "bold")
        self.dep_label = self.reg(tk.Label(top, text=""), "dim", "small")
        self.dep_label.pack(side="right")

        # banner sfumato
        self.banner = tk.Text(root, height=len(BANNER_LINES), width=BANNER_COLS,
                              wrap="none", bd=0, highlightthickness=0, takefocus=0, cursor="arrow")
        self.banner.pack(anchor="w")
        self.reg(self.banner, "banner", "banner")
        self.reg(tk.Label(root, text=">> YouLoad // fedor design", anchor="w"), "dim", "small").pack(fill="x", pady=(2, 6))

        # ---- CODA ----
        self._rule(root, "DOWNLOAD QUEUE")
        row = self.reg(tk.Frame(root), "frame")
        row.pack(fill="x", pady=3)
        row.columnconfigure(1, weight=1)
        self.reg(tk.Label(row, text="LINK >"), "label", "bold").grid(row=0, column=0, sticky="w")
        self.url_entry = self._entry(row, self.url_var)
        self.url_entry.grid(row=0, column=1, sticky="ew", padx=8, ipady=4)
        bf = self.reg(tk.Frame(row), "frame")
        bf.grid(row=0, column=2)
        self.btn_add = self._btn(bf, "ADD", self.add_to_queue, primary=True)
        self.btn_add.pack(side="left", padx=2)
        self.btn_paste = self._btn(bf, "PASTE", self.paste_url)
        self.btn_paste.pack(side="left", padx=2)
        self.url_entry.bind("<Return>", lambda e: self.add_to_queue())

        qc = self.reg(tk.Frame(root, height=110), "frame")
        qc.pack(fill="x", pady=4)
        qc.pack_propagate(False)
        self.lb = tk.Listbox(qc, relief="flat", bd=0, highlightthickness=1, activestyle="none")
        qsb = tk.Scrollbar(qc, command=self.lb.yview, relief="flat")
        self.lb.configure(yscrollcommand=qsb.set)
        qsb.pack(side="right", fill="y")
        self.lb.pack(side="left", fill="both", expand=True)
        self.reg(self.lb, "listbox", "mono")
        self.reg(qsb, "sb")
        self.lb.bind("<Double-Button-1>", lambda e: self.remove_from_queue())

        qr = self.reg(tk.Frame(root), "frame")
        qr.pack(fill="x")
        self.btn_rem = self._btn(qr, "REMOVE", self.remove_from_queue)
        self.btn_rem.pack(side="left", padx=(0, 6))
        self.btn_clr = self._btn(qr, "CLEAR", self.clear_queue)
        self.btn_clr.pack(side="left")
        self.count_lbl = self.reg(tk.Label(qr, text="items: 0"), "dim", "small")
        self.count_lbl.pack(side="right")

        # ---- IMPOSTAZIONI ----
        self._rule(root, "SETTINGS")
        g = self.reg(tk.Frame(root), "frame")
        g.pack(fill="x", pady=3)
        g.columnconfigure(1, weight=1)
        self.reg(tk.Label(g, text="SAVE TO >"), "label", "bold").grid(row=0, column=0, sticky="w")
        self.dest_entry = self._entry(g, self.dest_var)
        self.dest_entry.grid(row=0, column=1, sticky="ew", padx=8, ipady=4)
        self.btn_browse = self._btn(g, "BROWSE", self.browse)
        self.btn_browse.grid(row=0, column=2)

        r1 = self.reg(tk.Frame(g), "frame")
        r1.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 2))
        self.reg(tk.Label(r1, text="FORMAT:"), "dim", "small").pack(side="left", padx=(0, 6))
        for txt, val in (("MP3", "mp3"), ("MP4", "mp4"), ("BEST", "best")):
            c = Chip(r1, self, txt, self.format_var, val)
            c.pack(side="left", padx=3)
            self.chips.append(c)
        self.split_chip = Chip(r1, self, "SPLIT CHAPTERS", self.split_var)
        self.split_chip.pack(side="left", padx=(14, 3))
        self.chips.append(self.split_chip)
        self.reg(tk.Label(r1, text="THREAD:"), "dim", "small").pack(side="left", padx=(14, 4))
        self.threads_entry = self._entry(r1, self.threads_var, width=5)
        self.threads_entry.pack(side="left", ipady=2)

        r2 = self.reg(tk.Frame(g), "frame")
        r2.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(6, 2))
        self.q_lbl1 = self.reg(tk.Label(r2, text="QUALITY (MP4 only):"), "dim", "small")
        self.q_lbl1.pack(side="left", padx=(0, 6))
        self.res_om = tk.OptionMenu(r2, self.res_var, "444p", "720p", "1080p", command=lambda v: self._save())
        self.res_om.configure(relief="flat", bd=0, highlightthickness=1, padx=6, pady=1)
        self.res_om.pack(side="left", padx=(0, 10))
        self.options.append((self.res_om, True))
        self.reg(self.res_om, "option", "bold")
        self.q_lbl2 = self.reg(tk.Label(r2, text="FPS:"), "dim", "small")
        self.q_lbl2.pack(side="left", padx=(0, 6))
        self.fps_om = tk.OptionMenu(r2, self.fps_var, "24", "30", command=lambda v: self._save())
        self.fps_om.configure(relief="flat", bd=0, highlightthickness=1, padx=6, pady=1)
        self.fps_om.pack(side="left")
        self.options.append((self.fps_om, True))
        self.reg(self.fps_om, "option", "bold")
        self.format_var.trace_add("write", lambda *a: self.update_quality_state())

        # ---- AZIONI ----
        self._rule(root, "ACTIONS")
        act = self.reg(tk.Frame(root), "frame")
        act.pack(fill="x", pady=4)
        self.start_btn = self._btn(act, "START QUEUE", self.start_queue, primary=True)
        self.start_btn.pack(side="left", padx=(0, 8))
        self.stop_btn = self._btn(act, "STOP", self.stop)
        self.stop_btn.pack(side="left")
        self.stop_btn.set_enabled(False)

        self.bar = tk.Canvas(root, height=18, highlightthickness=0, bd=0)
        self.bar.pack(fill="x", pady=(6, 2))
        self.reg(self.bar, "bar")
        self.bar.bind("<Configure>", lambda e: self.draw_bar())
        self.status_lbl = self.reg(tk.Label(root, text="ready", anchor="w"), "label", "small")
        self.status_lbl.pack(fill="x")

        # ---- LOG ----
        self._rule(root, "LOG")
        lf = self.reg(tk.Frame(root), "frame")
        lf.pack(fill="both", expand=True, pady=4)
        self.log = tk.Text(lf, height=8, relief="flat", bd=0, highlightthickness=1,
                           wrap="word", state="disabled")
        lsb = tk.Scrollbar(lf, command=self.log.yview, relief="flat")
        self.log.configure(yscrollcommand=lsb.set)
        lsb.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        self.reg(self.log, "log", "mono")
        self.reg(lsb, "sb")
        for tag in ("dim", "ok", "err", "info", "warn"):
            self.log.tag_configure(tag)

    def _rule(self, parent, title):
        lbl = tk.Label(parent, text="+--[ " + title + " ]" + "-" * 300, anchor="w")
        lbl.pack(fill="x", pady=(8, 2))
        self.reg(lbl, "dim", "small")

    def _entry(self, parent, var, width=1):
        e = tk.Entry(parent, textvariable=var, width=width, relief="flat", bd=0, highlightthickness=1)
        self.reg(e, "entry", "mono")
        return e

    def _btn(self, parent, text, cmd, primary=False):
        b = AsciiButton(parent, self, text, cmd, primary)
        self.buttons.append(b)
        return b

    # -------------------------------------------------- temi
    def _on_theme_menu(self, label):
        for k in THEME_ORDER:
            if THEMES[k]["name"] == label:
                self.theme_key, self.theme = k, THEMES[k]
                break
        self.apply_theme()
        self._save()
        self.write_log(f"[theme] {label}\n", "info")

    def apply_theme(self):
        t = self.theme
        self.configure(bg=t["bg"])
        for w, kind, role in self.themed:
            try:
                if kind == "frame":
                    w.configure(bg=t["bg"])
                elif kind == "label":
                    w.configure(bg=t["bg"], fg=t["fg"], font=self.font(role))
                elif kind == "dim":
                    w.configure(bg=t["bg"], fg=t["dim"], font=self.font(role))
                elif kind == "entry":
                    w.configure(bg=t["surface"], fg=t["fg"], font=self.font(role),
                                insertbackground=t["accent"], selectbackground=t["accent"],
                                selectforeground=t["on_accent"], highlightbackground=t["border"],
                                highlightcolor=t["accent"], disabledbackground=t["surface"],
                                disabledforeground=t["dim"])
                elif kind == "option":
                    w.configure(bg=t["surface2"], fg=t["fg"], font=self.font(role),
                                activebackground=t["accent"], activeforeground=t["on_accent"],
                                highlightbackground=t["border"], disabledforeground=t["dim"],
                                indicatoron=False)
                    w["menu"].configure(bg=t["surface"], fg=t["fg"], font=self.font(role),
                                        activebackground=t["accent"], activeforeground=t["on_accent"],
                                        relief="flat", bd=0)
                elif kind == "listbox":
                    w.configure(bg=t["surface"], fg=t["fg"], font=self.font(role),
                                selectbackground=t["accent"], selectforeground=t["on_accent"],
                                highlightbackground=t["border"], highlightcolor=t["accent"])
                elif kind == "log":
                    w.configure(bg=t["surface"], fg=t["dim"], font=self.font(role),
                                insertbackground=t["accent"], highlightbackground=t["border"])
                    for tag, col in (("dim", t["dim"]), ("ok", t["ok"]), ("err", t["err"]),
                                     ("info", t["info"]), ("warn", t["warn"])):
                        w.tag_configure(tag, foreground=col)
                elif kind == "sb":
                    w.configure(bg=t["border"], troughcolor=t["bg"],
                                activebackground=t["accent"], highlightthickness=0, bd=0)
                elif kind == "banner":
                    w.configure(font=self.font(role))
                elif kind == "bar":
                    w.configure(bg=t["bg"])
            except tk.TclError:
                pass
        for b in self.buttons:
            b.refresh()
        for c in self.chips:
            c.refresh()
        self._render_banner()
        self.refresh_queue()
        self.update_quality_state()
        self.draw_bar()

    def _render_banner(self):
        b, t = self.banner, self.theme
        b.configure(state="normal", bg=t["bg"])
        b.delete("1.0", "end")
        for tag in b.tag_names():
            b.tag_delete(tag)
        rows = len(BANNER_LINES)
        for r, line in enumerate(BANNER_LINES):
            for c, ch in enumerate(line):
                if ch == " ":
                    b.insert("end", " ")
                    continue
                tt = (c / max(1, BANNER_COLS - 1)) * 0.75 + (r / max(1, rows - 1)) * 0.25
                col = lerp_grad(t["grad"], tt)
                tag = "g" + col[1:]
                if tag not in b.tag_names():
                    b.tag_configure(tag, foreground=col)
                b.insert("end", ch, tag)
            b.insert("end", "\n")
        b.configure(state="disabled")

    def update_quality_state(self):
        mp4 = self.format_var.get() == "mp4"
        t = self.theme
        for om, is_quality in self.options:
            if is_quality:
                state = "normal" if (mp4 and not self.running) else "disabled"
                om.configure(state=state, fg=t["fg"] if state == "normal" else t["dim"])
        for lbl in (self.q_lbl1, self.q_lbl2):
            lbl.configure(fg=t["dim"] if mp4 else t["border"])
        self._save()

    # -------------------------------------------------- dipendenze
    def _check_deps(self, log=False):
        y, f = shutil.which("yt-dlp"), shutil.which("ffmpeg")
        parts = [("yt-dlp", bool(y)), ("ffmpeg", bool(f))]
        self.dep_label.configure(text="   ".join(f"{n} {'OK' if ok else 'MISSING'}" for n, ok in parts),
                                 fg=self.theme["ok"] if all(ok for _, ok in parts) else self.theme["warn"])
        if log:
            self.write_log("YouLoad ready.\n", "ok")
            for n, ok in parts:
                self.write_log(f"  {n}: {'found' if ok else 'NOT found in PATH'}\n", "dim" if ok else "err")

    # -------------------------------------------------- helpers UI
    def write_log(self, text, tag=None):
        self.log.configure(state="normal")
        self.log.insert("end", text, tag)
        self.log.see("end")
        self.log.configure(state="disabled")

    def paste_url(self):
        try:
            self.url_var.set(self.clipboard_get().strip())
        except tk.TclError:
            pass

    def browse(self):
        d = filedialog.askdirectory(initialdir=self.dest_var.get() or None)
        if d:
            self.dest_var.set(os.path.normpath(d))
            self._save()

    def draw_bar(self):
        c, t = self.bar, self.theme
        c.delete("all")
        w = max(c.winfo_width(), 10)
        h = max(c.winfo_height(), 10)
        c.create_rectangle(0, 0, w, h, fill=t["surface2"], outline=t["border"])
        fw = int((w - 2) * self.percent / 100.0)
        if fw > 0:
            steps = max(1, min(60, fw // 4))
            for i in range(steps):
                x0 = 1 + fw * i / steps
                x1 = 1 + fw * (i + 1) / steps
                col = lerp_grad(t["grad"], i / max(1, steps - 1))
                c.create_rectangle(x0, 1, x1, h - 1, fill=col, outline="")
        if self.running:
            spin = SPINNER[self.spin_i % 4]
            n = len(self.run_list)
            self.status_lbl.configure(
                text=f"{spin}  {self.percent:5.1f}%  -  item {self.run_pos + 1}/{n}  -  {self.phase}",
                fg=t["fg"])
        else:
            self.status_lbl.configure(text=self.phase, fg=t["dim"])

    def _animate(self):
        if self._closing:
            return
        if self.running:
            self.spin_i += 1
            self.draw_bar()
        self.after(120, self._animate)

    # -------------------------------------------------- coda
    def refresh_queue(self):
        t = self.theme
        icons = {"pending": "[ ]", "active": "[>]", "done": "[+]", "error": "[!]", "skip": "[-]"}
        colors = {"pending": t["fg"], "active": t["accent"], "done": t["ok"],
                  "error": t["err"], "skip": t["dim"]}
        self.lb.delete(0, "end")
        for it in self.queue:
            self.lb.insert("end", f"{icons[it['status']]}  {it['url']}")
        for i, it in enumerate(self.queue):
            self.lb.itemconfig(i, fg=colors[it["status"]])
        self.count_lbl.configure(text=f"items: {len(self.queue)}")

    def add_to_queue(self):
        if self.running:
            return
        url = self.url_var.get().strip()
        if not url:
            self.write_log("[!] empty URL, ignored\n", "warn")
            return
        self.queue.append({"url": url, "status": "pending"})
        self.url_var.set("")
        self.refresh_queue()
        self._save()
        self.write_log(f"[+] queued: {url}\n", "dim")

    def remove_from_queue(self):
        if self.running:
            return
        sel = self.lb.curselection()
        if sel:
            it = self.queue.pop(sel[0])
            self.refresh_queue()
            self._save()
            self.write_log(f"[-] removed: {it['url']}\n", "dim")

    def clear_queue(self):
        if self.running:
            return
        self.queue.clear()
        self.refresh_queue()
        self._save()
        self.write_log("[!] queue cleared\n", "warn")

    def _set_locked(self, locked):
        for b in (self.btn_add, self.btn_paste, self.btn_rem, self.btn_clr, self.btn_browse, self.start_btn):
            b.set_enabled(not locked)
        for c in self.chips:
            c.set_enabled(not locked)
        for e in (self.url_entry, self.dest_entry, self.threads_entry):
            e.configure(state="disabled" if locked else "normal")
        self.stop_btn.set_enabled(locked)
        self.update_quality_state()

    # -------------------------------------------------- download
    def start_queue(self):
        if self.running:
            return
        todo = [i for i, it in enumerate(self.queue) if it["status"] in ("pending", "error", "skip")]
        if not todo:
            messagebox.showwarning("Empty queue", "Add at least one URL (or incomplete items).")
            return
        dest = self.dest_var.get().strip()
        if not dest:
            messagebox.showwarning("Destination", "Choose a destination folder.")
            return
        exe = shutil.which("yt-dlp")
        if not exe:
            messagebox.showerror("yt-dlp missing", "yt-dlp is not in PATH.\nInstall it with:  winget install yt-dlp")
            return
        try:
            n = max(1, int(self.threads_var.get()))
        except ValueError:
            n = 16
        fmt = self.format_var.get()
        split = bool(self.split_var.get())
        if (fmt in ("mp3", "mp4") or split) and not shutil.which("ffmpeg"):
            messagebox.showerror("ffmpeg missing",
                                 "ffmpeg is required for MP3/MP4 and chapter splitting.\n"
                                 "Install it with:  winget install ffmpeg")
            return
        os.makedirs(dest, exist_ok=True)
        self.settings = {"exe": exe, "dest": dest, "threads": n, "format": fmt,
                         "split": split, "res": self.res_var.get(), "fps": self.fps_var.get()}
        self.run_list, self.run_pos, self.abort_all = todo, 0, False
        self.running = True
        self._set_locked(True)
        self._save()
        self.write_log(f"\n=== STARTING QUEUE ({len(todo)} items) ===\n", "ok")
        self._process_next()

    def _build_cmd(self, url):
        s = self.settings
        cmd = [s["exe"], "-N", str(s["threads"]), "--newline", "-P", s["dest"]]
        if s["format"] == "mp3":
            cmd += ["-f", "ba/b", "-x", "--audio-format", "mp3", "--audio-quality", "0"]
        elif s["format"] == "mp4":
            h = int(s["res"].rstrip("p"))
            fps = s["fps"]
            f = (f"bv*[height<={h}][fps<={fps}][ext=mp4]+ba[ext=m4a]/"
                 f"bv*[height<={h}][fps<={fps}]+ba/"
                 f"b[height<={h}][fps<={fps}]/"
                 f"bv*[height<={h}]+ba/b[height<={h}]/b")
            cmd += ["-f", f, "--merge-output-format", "mp4"]
        if s["split"]:
            cmd += ["--split-chapters", "--force-keyframes-at-cuts",
                    "-o", "chapter:%(chapter_number)03d - %(chapter_title)s.%(ext)s"]
        cmd += ["-o", "%(title)s.%(ext)s", url]
        return cmd

    def _process_next(self):
        if self.abort_all or self.run_pos >= len(self.run_list):
            self._finish_all("stopped" if self.abort_all else "completed")
            return
        idx = self.run_list[self.run_pos]
        self.queue[idx]["status"] = "active"
        self.refresh_queue()
        self.lb.see(idx)
        url = self.queue[idx]["url"]
        cmd = self._build_cmd(url)
        self.percent = 0.0
        self.phase = "download"
        self.write_log(f"\n>>> item {self.run_pos + 1}/{len(self.run_list)}\n", "ok")
        self.write_log("$ " + " ".join(cmd) + "\n", "dim")
        self.draw_bar()
        threading.Thread(target=self._run, args=(cmd,), daemon=True).start()

    def _run(self, cmd):
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
        ok = False
        try:
            self.process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                            text=True, encoding="utf-8", errors="replace",
                                            creationflags=flags)
            for line in self.process.stdout:
                self.ui(self._on_line, line)
            ok = self.process.wait() == 0
        except Exception as e:
            self.ui(self.write_log, f"[!!] error: {e}\n", "err")
        self.ui(self._finish_item, ok)

    def _on_line(self, line):
        m = PCT_RE.search(line)
        if m and "[download]" in line:
            try:
                self.percent = min(100.0, float(m.group(1)))
            except ValueError:
                pass
        if "[ExtractAudio]" in line or "[VideoConvertor]" in line or "[Merger]" in line:
            self.phase = "converting"
        if "[SplitChapters]" in line:
            self.phase = "chapters"
            self.percent = 100.0
        tag = "dim"
        if "ERROR" in line:
            tag = "err"
        elif "[download] 100%" in line or "[SplitChapters]" in line:
            tag = "ok"
        elif "[ExtractAudio]" in line or "[Merger]" in line:
            tag = "info"
        elif "WARNING" in line:
            tag = "warn"
        self.write_log(line, tag)

    def _finish_item(self, ok):
        self.process = None
        idx = self.run_list[self.run_pos]
        if self.abort_all:
            self.queue[idx]["status"] = "skip"
            for j in self.run_list[self.run_pos + 1:]:
                if self.queue[j]["status"] == "pending":
                    self.queue[j]["status"] = "skip"
        else:
            self.queue[idx]["status"] = "done" if ok else "error"
            self.write_log("[+] completed\n" if ok else "[!!] failed\n", "ok" if ok else "err")
        self.refresh_queue()
        self.run_pos += 1
        self._process_next()

    def _finish_all(self, msg):
        self.running = False
        self.phase = msg
        self.percent = 100.0 if msg == "completed" else self.percent
        self._set_locked(False)
        self.refresh_queue()
        self.draw_bar()
        self._save()
        self.write_log(f"\n=== QUEUE {msg.upper()} ===\n", "ok" if msg == "completed" else "warn")
        self.url_entry.focus()

    def stop(self):
        if self.process:
            self.abort_all = True
            self.process.terminate()
            self.write_log("\n[!!] stop requested...\n", "err")

    # -------------------------------------------------- persistenza / chiusura
    def _save(self):
        save_config({"theme": self.theme_key, "dest": self.dest_var.get(),
                     "threads": self.threads_var.get(), "split": bool(self.split_var.get()),
                     "format": self.format_var.get(), "res": self.res_var.get(),
                     "fps": self.fps_var.get(),
                     "queue": [it["url"] for it in self.queue if it["status"] != "done"]})

    def _on_close(self):
        self._closing = True
        if self.process:
            try:
                self.process.terminate()
            except Exception:
                pass
        self._save()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()