# -*- coding: utf-8 -*-
r"""
ui_theme.py —— 统一界面主题：高 DPI 适配（2K/4K）+ 扁平化浅色风格

用法：
    enable_dpi_awareness()      # 必须在创建 tk.Tk() 之前调用
    theme = Theme(root)         # 设置 tk scaling + ttk 样式
    theme.px(16)                # 按 DPI 缩放像素
"""
import ctypes
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

COLORS = {
    "bg": "#f3f5f8",
    "card": "#ffffff",
    "fg": "#1f2937",
    "muted": "#6b7280",
    "border": "#d7dde6",
    "accent": "#2563eb",
    "accent_hover": "#1d4ed8",
    "accent_soft": "#eaf1fb",
    "accent_soft_fg": "#1d4ed8",
    "success": "#15803d",
    "danger": "#dc2626",
    "warn": "#b45309",
    "warn_bg": "#fff8e1",
    "select": "#dbe7ff",
    "row_alt": "#f8fafc",
    "header": "#f1f4f8",
    "disabled_bg": "#f1f2f4",
    "log_bg": "#111827",
    "log_fg": "#d1d5db",
    "log_muted": "#9ca3af",
}


def enable_dpi_awareness():
    """Windows 下开启 Per-Monitor DPI 感知，避免 2K/4K 被系统位图拉伸导致发虚。"""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)   # PROCESS_PER_MONITOR_DPI_AWARE
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class Theme:
    def __init__(self, root):
        self.root = root
        try:
            self.dpi = float(root.winfo_fpixels("1i"))
        except Exception:
            self.dpi = 96.0
        self.scale = max(1.0, min(4.0, self.dpi / 96.0))
        try:
            root.tk.call("tk", "scaling", self.dpi / 72.0)
        except Exception:
            pass
        self.c = dict(COLORS)

        families = set(tkfont.families(root))
        ui = next((f for f in ("Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI")
                   if f in families), "TkDefaultFont")
        mono = next((f for f in ("Consolas", "Cascadia Mono", "Courier New")
                     if f in families), "TkFixedFont")
        self.font = (ui, 9)
        self.font_bold = (ui, 9, "bold")
        self.font_small = (ui, 8)
        self.font_title = (ui, 14, "bold")
        self.font_section = (ui, 10, "bold")
        self.font_mono = (mono, 9)
        try:
            root.option_add("*Font", self.font)
        except Exception:
            pass
        self._apply_styles()

    def px(self, n):
        return int(round(n * self.scale))

    def center_window(self, win, width, height, parent=None, min_w=0, min_h=0):
        """按 DPI 缩放尺寸并居中（限制在屏幕内）。width/height 为 96dpi 逻辑像素。"""
        w = self.px(width)
        h = self.px(height)
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        w = min(w, sw - self.px(40))
        h = min(h, sh - self.px(90))
        if parent is not None:
            try:
                px_, py_ = parent.winfo_rootx(), parent.winfo_rooty()
                pw, ph = parent.winfo_width(), parent.winfo_height()
                x = px_ + max(0, (pw - w) // 2)
                y = py_ + max(0, (ph - h) // 2)
            except Exception:
                x, y = (sw - w) // 2, (sh - h) // 2
        else:
            x, y = (sw - w) // 2, (sh - h) // 2 - self.px(16)
        x = max(0, min(x, sw - w))
        y = max(0, min(y, sh - h))
        win.geometry("%dx%d+%d+%d" % (w, h, x, y))
        if min_w and min_h:
            win.minsize(min(self.px(min_w), w), min(self.px(min_h), h))

    def _apply_styles(self):
        c = self.c
        st = ttk.Style(self.root)
        try:
            st.theme_use("clam")
        except Exception:
            pass
        px = self.px

        st.configure(".", background=c["bg"], foreground=c["fg"], font=self.font,
                     bordercolor=c["border"], focuscolor=c["accent"], troughcolor=c["bg"])
        st.configure("TFrame", background=c["bg"])
        st.configure("Card.TFrame", background=c["card"], borderwidth=1, relief="solid",
                     bordercolor=c["border"], lightcolor=c["card"], darkcolor=c["card"])
        st.configure("Bar.TFrame", background=c["bg"])

        st.configure("TLabel", background=c["bg"], foreground=c["fg"])
        st.configure("Card.TLabel", background=c["card"], foreground=c["fg"])
        st.configure("Muted.TLabel", background=c["bg"], foreground=c["muted"], font=self.font_small)
        st.configure("CardMuted.TLabel", background=c["card"], foreground=c["muted"],
                     font=self.font_small)
        st.configure("Title.TLabel", background=c["bg"], foreground=c["fg"], font=self.font_title)
        st.configure("Subtitle.TLabel", background=c["bg"], foreground=c["muted"],
                     font=self.font_small)
        st.configure("Status.TLabel", background=c["bg"], foreground=c["success"],
                     font=self.font_bold)
        st.configure("Section.TLabel", background=c["card"], foreground=c["muted"],
                     font=self.font_small)

        st.configure("TButton", background=c["card"], foreground=c["fg"],
                     bordercolor=c["border"], lightcolor=c["card"], darkcolor=c["card"],
                     relief="solid", borderwidth=1, padding=(px(12), px(5)), font=self.font)
        st.map("TButton",
               background=[("disabled", c["disabled_bg"]), ("pressed", "#e2e7ef"),
                           ("active", "#eef2f7")],
               foreground=[("disabled", c["muted"])],
               bordercolor=[("active", "#b9c3d0"), ("focus", c["accent"])],
               lightcolor=[("active", "#eef2f7"), ("pressed", "#e2e7ef")],
               darkcolor=[("active", "#eef2f7"), ("pressed", "#e2e7ef")])

        st.configure("Accent.TButton", background=c["accent"], foreground="#ffffff",
                     bordercolor=c["accent"], lightcolor=c["accent"], darkcolor=c["accent"],
                     relief="solid", borderwidth=1, padding=(px(16), px(6)),
                     font=self.font_bold)
        st.map("Accent.TButton",
               background=[("disabled", "#9db8f0"), ("pressed", c["accent_hover"]),
                           ("active", c["accent_hover"])],
               foreground=[("disabled", "#ffffff")],
               bordercolor=[("disabled", "#9db8f0"), ("active", c["accent_hover"])],
               lightcolor=[("disabled", "#9db8f0"), ("active", c["accent_hover"])],
               darkcolor=[("disabled", "#9db8f0"), ("active", c["accent_hover"])])

        st.configure("TEntry", fieldbackground="#ffffff", foreground=c["fg"],
                     bordercolor=c["border"], lightcolor=c["border"], darkcolor=c["border"],
                     relief="solid", borderwidth=1, padding=(px(7), px(4)),
                     insertcolor=c["fg"])
        st.map("TEntry",
               bordercolor=[("focus", c["accent"])],
               lightcolor=[("focus", c["accent"])],
               darkcolor=[("focus", c["accent"])])

        st.configure("TCombobox", fieldbackground="#ffffff", background=c["card"],
                     foreground=c["fg"], bordercolor=c["border"], lightcolor=c["border"],
                     darkcolor=c["border"], arrowcolor=c["muted"], relief="solid",
                     borderwidth=1, padding=(px(6), px(3)), arrowsize=px(13),
                     insertcolor=c["fg"], selectbackground="#ffffff", selectforeground=c["fg"])
        st.map("TCombobox",
               fieldbackground=[("disabled", c["disabled_bg"]), ("readonly", "#ffffff")],
               foreground=[("disabled", c["muted"]), ("readonly", c["fg"])],
               selectbackground=[("readonly", "#ffffff")],
               selectforeground=[("readonly", c["fg"])],
               bordercolor=[("focus", c["accent"])],
               lightcolor=[("focus", c["accent"])],
               darkcolor=[("focus", c["accent"])],
               arrowcolor=[("active", c["accent"])])
        try:
            self.root.option_add("*TCombobox*Listbox.font", self.font)
            self.root.option_add("*TCombobox*Listbox.background", "#ffffff")
            self.root.option_add("*TCombobox*Listbox.foreground", c["fg"])
            self.root.option_add("*TCombobox*Listbox.selectBackground", c["select"])
            self.root.option_add("*TCombobox*Listbox.selectForeground", c["fg"])
        except Exception:
            pass
        st.configure("Warn.TCombobox", fieldbackground=c["warn_bg"])
        st.map("Warn.TCombobox",
               fieldbackground=[("disabled", c["disabled_bg"]), ("readonly", c["warn_bg"])])

        st.configure("TCheckbutton", background=c["card"], foreground=c["fg"], font=self.font,
                     focuscolor=c["card"], indicatorcolor="#ffffff",
                     indicatorbackground="#ffffff", padding=(px(2), px(3)))
        st.map("TCheckbutton",
               background=[("active", c["card"])],
               indicatorcolor=[("selected", c["accent"]), ("active", c["accent_soft"])])

        st.configure("TNotebook", background=c["bg"], bordercolor=c["bg"], lightcolor=c["bg"],
                     darkcolor=c["bg"], tabmargins=(0, 0, 0, 0), borderwidth=0)
        st.configure("TNotebook.Tab", background="#e5eaf1", foreground=c["muted"],
                     padding=(px(18), px(8)), font=self.font, borderwidth=0,
                     lightcolor="#e5eaf1", darkcolor="#e5eaf1")
        st.map("TNotebook.Tab",
               background=[("selected", c["card"]), ("active", "#edf1f6")],
               foreground=[("selected", c["accent"]), ("active", c["fg"])],
               font=[("selected", self.font_bold)],
               lightcolor=[("selected", c["card"]), ("active", "#edf1f6")],
               darkcolor=[("selected", c["card"]), ("active", "#edf1f6")],
               expand=[("selected", (0, 0, 0, px(2)))])

        st.configure("Treeview", background=c["card"], fieldbackground=c["card"],
                     foreground=c["fg"], rowheight=px(30), font=self.font,
                     borderwidth=0, relief="flat")
        st.map("Treeview", background=[("selected", c["select"])],
               foreground=[("selected", c["fg"])])
        st.configure("Treeview.Heading", background=c["header"], foreground=c["muted"],
                     font=self.font_bold, relief="flat", borderwidth=0,
                     padding=(px(8), px(6)))
        st.map("Treeview.Heading", background=[("active", "#e8edf4")])

        st.configure("Vertical.TScrollbar", background="#c9d1dc", troughcolor=c["bg"],
                     bordercolor=c["bg"], arrowcolor=c["muted"], relief="flat",
                     borderwidth=0, width=px(12))
        st.map("Vertical.TScrollbar",
               background=[("active", "#aeb8c6"), ("pressed", "#93a0b1")])
        st.configure("Card.Vertical.TScrollbar", background="#c9d1dc", troughcolor=c["card"],
                     bordercolor=c["card"], arrowcolor=c["muted"], relief="flat",
                     borderwidth=0, width=px(12))
        st.map("Card.Vertical.TScrollbar",
               background=[("active", "#aeb8c6"), ("pressed", "#93a0b1")])
        st.configure("Dark.Vertical.TScrollbar", background="#374151", troughcolor=c["log_bg"],
                     bordercolor=c["log_bg"], arrowcolor=c["log_muted"], relief="flat",
                     borderwidth=0, width=px(12))
        st.map("Dark.Vertical.TScrollbar",
               background=[("active", "#4b5563"), ("pressed", "#6b7280")])
