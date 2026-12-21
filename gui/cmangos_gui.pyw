# -*- coding: utf-8 -*-
"""
CMaNGOS 远程服务控制台（Windows / Linux / macOS 客户端）

功能与原版一致：MySQL / realmd / mangosd 状态与运行时长、一键启停重启、
实时控制台与日志、向 mangosd 控制台发送 GM 命令。

原理：GUI 通过 SSH 连接运行 Termux 的服务器，调用远程的
      <remote_dir>/gui/ctl.sh，并用 tmux 会话承载可交互的 mangosd 控制台。
      所有操作都在 SSH 加密通道内完成，无需把游戏控制台另开端口到公网。
依赖：Python 3.10+（带 tkinter），pip install paramiko
运行：双击 cmangos_gui.pyw，或 python cmangos_gui.pyw
"""

import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

try:
    from cmangos_remote import ControlClient, Tailer, load_cfg, save_cfg
except ImportError as exc:
    raise SystemExit("缺少依赖或模块（需要 paramiko，且 cmangos_remote.py 必须与 GUI 同目录）: %s" % exc)

# ---------------------------------------------------------------- 配置与格式化


def fmt_dur(sec):
    try:
        s = int(sec)
    except (TypeError, ValueError):
        return "—"
    if s < 60:
        return "%d 秒" % s
    m, s = divmod(s, 60)
    if m < 60:
        return "%d 分 %d 秒" % (m, s)
    h, m = divmod(m, 60)
    return "%d 时 %d 分" % (h, m)


# ---------------------------------------------------------------- 配色

BG = "#f4f5f7"
CARD = "#ffffff"
BORDER = "#dcdfe4"
TEXT = "#1f2328"
MUTED = "#6b7280"
GREEN = "#16a34a"
RED = "#dc2626"
AMBER = "#d97706"
BLUE = "#2563eb"
CONSOLE_BG = "#14161a"
CONSOLE_FG = "#d6d9de"
CONSOLE_DIM = "#8b949e"

UI_FONT = ("Microsoft YaHei UI", 10)
UI_FONT_B = ("Microsoft YaHei UI", 10, "bold")
UI_FONT_S = ("Microsoft YaHei UI", 9)
MONO = ("Consolas", 10)


# ---------------------------------------------------------------- 主界面

class App:
    def __init__(self, root):
        self.root = root
        self.cfg = load_cfg()
        self.ctl = ControlClient(self.cfg)
        self.q = queue.Queue()
        self.tailers = {}
        self.history = []
        self.hist_idx = 0
        self.connected = False
        self.last_status = {}
        self.busy = False
        self._closing = threading.Event()

        root.title("CMaNGOS 服务控制台")
        root.minsize(900, 600)
        root.configure(bg=BG)

        self._build_style()
        self._build_ui()

        self._start_tails()
        threading.Thread(target=self._poll_loop, daemon=True).start()
        self.root.after(120, self._drain)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- 样式

    def _build_style(self):
        st = ttk.Style()
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("TNotebook", background=BG, borderwidth=0)
        st.configure("TNotebook.Tab", font=UI_FONT, padding=(16, 6))
        st.map("TNotebook.Tab",
               background=[("selected", CARD), ("!selected", BG)],
               foreground=[("selected", BLUE), ("!selected", MUTED)])
        st.configure("TFrame", background=BG)

    # ---------- 界面

    def _build_ui(self):
        # 顶部标题栏
        head = tk.Frame(self.root, bg=BG)
        head.pack(fill="x", padx=16, pady=(14, 6))

        tk.Label(head, text="CMaNGOS 服务控制台", bg=BG, fg=TEXT,
                 font=("Microsoft YaHei UI", 15, "bold")).pack(side="left")

        self.lbl_conn = tk.Label(head, text="● 未连接", bg=BG, fg=RED, font=UI_FONT)
        self.lbl_conn.pack(side="right")
        self.lbl_addr = tk.Label(head, text="", bg=BG, fg=MUTED, font=UI_FONT_S)
        self.lbl_addr.pack(side="right", padx=(0, 10))

        # 状态卡片区
        cards = tk.Frame(self.root, bg=BG)
        cards.pack(fill="x", padx=16, pady=(4, 8))
        for i in range(4):
            cards.columnconfigure(i, weight=1, uniform="c")

        self.card_db = self._make_card(cards, 0, "MySQL 数据库", str(self.cfg["db_port"]))
        self.card_auth = self._make_card(cards, 1, "登录服 realmd", str(self.cfg["realm_port"]))
        self.card_world = self._make_card(cards, 2, "世界服 mangosd", str(self.cfg["world_port"]))
        self.card_player = self._make_card(cards, 3, "在线玩家", "characters")

        # 操作按钮区
        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=16, pady=(0, 8))

        self.btn_start = self._make_btn(bar, "▶  启动全部", self._on_start, GREEN)
        self.btn_stop = self._make_btn(bar, "■  停止全部", self._on_stop, RED)
        self.btn_restart = self._make_btn(bar, "⟳  重启全部", self._on_restart, AMBER)

        self.btn_settings = tk.Button(
            bar, text="⚙  设置", font=UI_FONT, bg=CARD, fg=MUTED,
            activebackground="#eef0f3", relief="flat", bd=0,
            padx=14, pady=6, cursor="hand2", command=self._open_settings,
        )
        self.btn_settings.pack(side="right")

        self.lbl_tip = tk.Label(bar, text="", bg=BG, fg=MUTED, font=UI_FONT_S)
        self.lbl_tip.pack(side="left", padx=(12, 0))

        # 标签页（先创建，稍后再 pack，保证底部输入行优先占位）
        self.nb = ttk.Notebook(self.root)

        self.txt_world = self._make_console("世界服控制台（mangosd）")
        self.txt_auth = self._make_console("登录服控制台（realmd）")
        self.txt_log = self._make_console("服务端日志（mangosd.log）")

        # 命令输入行（先创建，最后统一 pack，保证不被窗口挤掉）
        self.cmdbar = tk.Frame(self.root, bg=BG)

        tk.Label(self.cmdbar, text="mangos>", bg=BG, fg=MUTED,
                 font=MONO).pack(side="left")

        self.entry = tk.Entry(
            self.cmdbar, font=MONO, bg=CARD, fg=TEXT, relief="flat",
            insertbackground=TEXT, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=BLUE,
        )
        self.entry.pack(side="left", fill="x", expand=True, padx=(6, 8), ipady=5)
        self.entry.bind("<Return>", lambda e: self._send_cmd())
        self.entry.bind("<Up>", lambda e: self._hist(-1))
        self.entry.bind("<Down>", lambda e: self._hist(1))

        tk.Button(self.cmdbar, text="发送", font=UI_FONT_B, bg=BLUE, fg="white",
                  activebackground="#1d4ed8", activeforeground="white",
                  relief="flat", bd=0, padx=18, pady=5, cursor="hand2",
                  command=self._send_cmd).pack(side="left")

        quick = tk.Frame(self.root, bg=BG)
        self.quickbar = quick
        tk.Label(quick, text="快捷：", bg=BG, fg=MUTED, font=UI_FONT_S).pack(side="left")
        for label, cmd, prefill in [
            ("服务器信息", ".server info", False),
            ("保存全服", ".save all", False),
            ("全服公告", ".announce ", True),
            ("重载配置", ".reload config", False),
            ("在线列表", ".server info", False),
            ("清空输出", "", None),
        ]:
            b = tk.Button(quick, text=label, font=UI_FONT_S, bg=CARD, fg=TEXT,
                          activebackground="#eef0f3", relief="flat", bd=0,
                          padx=10, pady=3, cursor="hand2")
            if prefill is None:
                b.configure(command=self._clear_console)
            elif prefill:
                b.configure(command=lambda c=cmd: (self.entry.delete(0, "end"),
                                                   self.entry.insert(0, c),
                                                   self.entry.focus_set()))
            else:
                b.configure(command=lambda c=cmd: self._send(c, echo=True))
            b.pack(side="left", padx=3)

        # 底部状态栏
        self.statusbar = tk.Label(self.root, text="就绪", bg="#eceef1", fg=MUTED,
                                  font=UI_FONT_S, anchor="w", padx=16, pady=4)
        self.statusbar.pack(fill="x", side="bottom")

        # 自下而上依次占位：状态栏 -> 快捷行 -> 命令输入行 -> 标签页吃剩余空间
        self.quickbar.pack(fill="x", side="bottom", padx=16, pady=(0, 8))
        self.cmdbar.pack(fill="x", side="bottom", padx=16, pady=(0, 6))
        self.nb.pack(fill="both", expand=True, padx=16, pady=(0, 6), side="top")

        # 布局完成后按内容自适应窗口大小（不超过屏幕 90%）
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = min(max(self.root.winfo_reqwidth(), 980), int(sw * 0.9))
        h = min(max(self.root.winfo_reqheight(), 660), int(sh * 0.85))
        self.root.geometry("%dx%d+%d+%d" % (w, h, (sw - w) // 2, max(0, (sh - h) // 2 - 30)))

    def _make_card(self, parent, col, title, sub):
        f = tk.Frame(parent, bg=CARD, highlightthickness=1,
                     highlightbackground=BORDER)
        f.grid(row=0, column=col, sticky="nsew",
               padx=(0 if col == 0 else 8, 0), ipady=8)

        top = tk.Frame(f, bg=CARD)
        top.pack(fill="x", padx=12, pady=(8, 0))
        dot = tk.Label(top, text="●", bg=CARD, fg=MUTED,
                       font=("Segoe UI", 13))
        dot.pack(side="left")
        tk.Label(top, text=title, bg=CARD, fg=TEXT,
                 font=UI_FONT_B).pack(side="left", padx=(6, 0))

        state = tk.Label(f, text="未知", bg=CARD, fg=MUTED,
                         font=("Microsoft YaHei UI", 14, "bold"), anchor="w")
        state.pack(fill="x", padx=12, pady=(2, 0))

        info = tk.Label(f, text=sub, bg=CARD, fg=MUTED, font=UI_FONT_S, anchor="w")
        info.pack(fill="x", padx=12, pady=(0, 4))
        return {"dot": dot, "state": state, "info": info}

    def _make_btn(self, parent, text, cmd, color):
        b = tk.Button(parent, text=text, font=UI_FONT_B, bg=color, fg="white",
                      activebackground=color, activeforeground="white",
                      relief="flat", bd=0, padx=18, pady=6, cursor="hand2",
                      command=cmd)
        b.pack(side="left", padx=(0, 8))
        return b

    def _make_console(self, title):
        wrap = tk.Frame(self.nb, bg=CONSOLE_BG)
        self.nb.add(wrap, text=title)

        txt = tk.Text(wrap, bg=CONSOLE_BG, fg=CONSOLE_FG, font=MONO,
                      relief="flat", bd=0, wrap="word", padx=10, pady=8,
                      insertbackground=CONSOLE_FG)
        sb = tk.Scrollbar(wrap, command=txt.yview, width=12)
        txt.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True)
        txt.tag_configure("dim", foreground=CONSOLE_DIM)
        txt.tag_configure("err", foreground="#ff7b72")
        txt.tag_configure("ok", foreground="#7ee787")
        txt.configure(state="disabled")
        return txt

    # ---------- 控制台写入

    def _append(self, widget, text, tag=None):
        widget.configure(state="normal")
        if tag:
            widget.insert("end", text + "\n", tag)
        else:
            widget.insert("end", text + "\n")
        # 限制行数，避免长跑后卡顿
        try:
            n = int(widget.index("end-1c").split(".")[0])
            if n > 4000:
                widget.delete("1.0", "%d.0" % (n - 4000))
        except Exception:
            pass
        widget.see("end")
        widget.configure(state="disabled")

    def _clear_console(self):
        cur = self.nb.index(self.nb.select())
        w = [self.txt_world, self.txt_auth, self.txt_log][cur]
        w.configure(state="normal")
        w.delete("1.0", "end")
        w.configure(state="disabled")

    # ---------- 状态轮询

    def _poll_loop(self):
        while not self._closing.is_set():
            ctl = self.ctl
            try:
                self.q.put(("status", ctl.status()))
            except Exception as exc:
                self.q.put(("status", {"_ok": False, "_err": str(exc)}))
            if self._closing.wait(3):
                break

    # ---------- 队列消费

    def _drain(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "status":
                    self._apply_status(payload)
                elif kind == "world":
                    tag = None
                    if "ERROR" in payload or "FATAL" in payload:
                        tag = "err"
                    self._append(self.txt_world, payload, tag)
                elif kind == "auth":
                    self._append(self.txt_auth, payload)
                elif kind == "log":
                    tag = "err" if ("ERROR" in payload or "FATAL" in payload) else None
                    self._append(self.txt_log, payload, tag)
                elif kind == "action":
                    msg, ok = payload
                    self.busy = False
                    self.lbl_tip.configure(text=msg, fg=GREEN if ok else RED)
                    self._append(self.txt_world, "[GUI] " + msg, "ok" if ok else "err")
        except queue.Empty:
            pass
        if not self._closing.is_set():
            self.root.after(120, self._drain)

    def _apply_status(self, d):
        now = time.strftime("%H:%M:%S")
        if not d.get("_ok"):
            self.connected = False
            self.lbl_conn.configure(text="● 未连接", fg=RED)
            self.lbl_addr.configure(text="%s:%s" % (self.cfg["host"], self.cfg["port"]))
            for c in (self.card_db, self.card_auth, self.card_world, self.card_player):
                c["dot"].configure(fg=MUTED)
                c["state"].configure(fg=MUTED, text="—")
            self.statusbar.configure(text="无法连接 %s:%s — %s" %
                                          (self.cfg["host"], self.cfg["port"],
                                           d.get("_err", "")[:80]))
            return

        self.connected = True
        self.lbl_conn.configure(text="● 已连接", fg=GREEN)
        self.lbl_addr.configure(text="%s@%s:%s" % (self.cfg["user"], self.cfg["host"],
                                                   self.cfg["port"]))

        def set_card(card, ok, label, info):
            card["dot"].configure(fg=GREEN if ok else RED)
            card["state"].configure(fg=GREEN if ok else RED, text=label)
            card["info"].configure(text=info)

        set_card(self.card_db, d.get("mysql") == "active",
                 "运行中" if d.get("mysql") == "active" else "已停止",
                 "端口 %s · 服务 %s" % (self.cfg["db_port"], d.get("mysql") or "unknown"))

        a_up = d.get("realmd_up")
        set_card(self.card_auth, bool(d.get("realmd_pid")),
                 "运行中" if d.get("realmd_pid") else "已停止",
                 "端口 %s · 已运行 %s" % (self.cfg["realm_port"],
                                          fmt_dur(a_up) if d.get("realmd_pid") else "—"))

        w_up = d.get("mangosd_up")
        set_card(self.card_world, bool(d.get("mangosd_pid")),
                 "运行中" if d.get("mangosd_pid") else "已停止",
                 "端口 %s · 已运行 %s" % (self.cfg["world_port"],
                                          fmt_dur(w_up) if d.get("mangosd_pid") else "—"))

        players = d.get("players") or "0"
        chars = d.get("chars") or "0"
        self.card_player["dot"].configure(fg=BLUE)
        self.card_player["state"].configure(fg=TEXT, text="%s 人" % players)
        self.card_player["info"].configure(text="角色总数 %s" % chars)

        self.statusbar.configure(text="已连接 · 最后刷新 %s" % now)

    # ---------- 命令发送

    def _send_cmd(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.history.append(text)
        self.hist_idx = len(self.history)
        self._send(text, echo=True)

    def _send(self, text, echo=False):
        if not self.connected:
            messagebox.showwarning("未连接", "还没有连上服务器，请检查设置。")
            return
        if echo:
            self._append(self.txt_world, "mangos>" + text, "dim")
        threading.Thread(target=self._do_send, args=(text,), daemon=True).start()

    def _do_send(self, text):
        ctl = self.ctl
        try:
            # The agent receives base64, decodes it and uses tmux's literal
            # send-keys mode, so quotes, "$", spaces and Chinese are safe.
            ctl.send(text, timeout=15)
        except Exception as exc:
            self.q.put(("world", "[GUI] 命令发送失败: %s" % exc))

    def _hist(self, direction):
        if not self.history:
            return "break"
        self.hist_idx = max(0, min(len(self.history), self.hist_idx + direction))
        self.entry.delete(0, "end")
        if self.hist_idx < len(self.history):
            self.entry.insert(0, self.history[self.hist_idx])
        return "break"

    # ---------- 启停

    def _action(self, verb, confirm=None):
        if self.busy:
            return
        if not self.connected:
            messagebox.showwarning("未连接", "还没有连上服务器，请检查设置。")
            return
        if confirm and not messagebox.askyesno("确认", confirm):
            return
        self.busy = True
        self.lbl_tip.configure(text="正在%s…" % verb, fg=AMBER)
        threading.Thread(target=self._do_action, args=(verb,), daemon=True).start()

    def _do_action(self, verb):
        ctl = self.ctl
        command = {"启动": "start", "停止": "stop", "重启": "restart"}[verb]
        try:
            rc, out, err = ctl.action(command, timeout=190)
            if rc == 0:
                msg = "%s完成" % verb
                ok = True
            else:
                detail = (err.strip() or out.strip()).replace("\n", " ")[:180]
                msg = "%s可能失败 (rc=%s) %s" % (verb, rc, detail)
                ok = False
            self.q.put(("action", (msg, ok)))
        except Exception as exc:
            self.q.put(("action", ("%s失败: %s" % (verb, exc), False)))

    def _on_start(self):
        self._action("启动")

    def _on_stop(self):
        self._action("停止", "确定要停止世界服和登录服吗？玩家会被踢下线。")

    def _on_restart(self):
        self._action("重启", "确定要重启世界服和登录服吗？玩家会被踢下线。")

    # ---------- 设置

    def _open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("连接设置")
        win.configure(bg=BG)
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        fields = [
            ("服务器地址（SSH）", "host"),
            ("SSH 端口", "port"),
            ("用户名", "user"),
            ("密码（或私钥口令）", "password"),
            ("SSH 私钥文件（可选）", "key_file"),
            ("远程运行时目录", "remote_dir"),
            ("登录服端口", "realm_port"),
            ("世界服端口", "world_port"),
            ("数据库端口", "db_port"),
        ]
        entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(win, text=label, bg=BG, fg=TEXT, font=UI_FONT,
                     anchor="w").grid(row=i, column=0, sticky="w", padx=16, pady=6)
            e = tk.Entry(win, font=UI_FONT, width=32, bg=CARD, relief="flat",
                         highlightthickness=1, highlightbackground=BORDER,
                         highlightcolor=BLUE)
            if key == "password":
                e.configure(show="*")
            e.insert(0, str(self.cfg.get(key, "")))
            e.grid(row=i, column=1, padx=(0, 16), pady=6, ipady=3)
            entries[key] = e

        def do_save():
            new_cfg = dict(self.cfg)
            for label, key in fields:
                e = entries[key]
                val = e.get().strip()
                if key in ("port", "realm_port", "world_port", "db_port"):
                    try:
                        number = int(val)
                        if not 1 <= number <= 65535:
                            raise ValueError
                    except ValueError:
                        messagebox.showerror("设置无效", "%s 必须是 1–65535 的整数" % label, parent=win)
                        return
                    new_cfg[key] = number
                else:
                    new_cfg[key] = val
            if not new_cfg["host"] or not new_cfg["user"] or not new_cfg["remote_dir"]:
                messagebox.showerror("设置无效", "服务器地址、用户名、远程运行时目录不能为空", parent=win)
                return
            try:
                save_cfg(new_cfg)
            except OSError as exc:
                messagebox.showerror("保存失败", "无法保存设置: %s" % exc, parent=win)
                return
            self.cfg = new_cfg
            win.destroy()
            self._restart_tails()
            self.statusbar.configure(text="设置已保存，正在重连…")

        btns = tk.Frame(win, bg=BG)
        btns.grid(row=len(fields), column=0, columnspan=2, pady=(6, 14))
        tk.Button(btns, text="保存并重连", font=UI_FONT_B, bg=BLUE, fg="white",
                  relief="flat", bd=0, padx=16, pady=5, cursor="hand2",
                  command=do_save).pack(side="left", padx=6)
        tk.Button(btns, text="取消", font=UI_FONT, bg=CARD, fg=MUTED,
                  relief="flat", bd=0, padx=16, pady=5, cursor="hand2",
                  command=win.destroy).pack(side="left", padx=6)

    # ---------- 日志流

    def _start_tails(self):
        base = str(self.cfg["remote_dir"]).rstrip("/")
        specs = [
            ("world", base + "/logs/mangosd-console.log", 200),
            ("auth", base + "/logs/realmd-console.log", 100),
            ("log", base + "/logs/mangosd.log", 300),
        ]
        for tag, path, n in specs:
            t = Tailer(self.cfg, path, n, tag, self.q)
            t.start()
            self.tailers[tag] = t

    def _restart_tails(self):
        for t in self.tailers.values():
            t.stop()
        self.tailers.clear()
        old_ctl = self.ctl
        self.connected = False
        self.ctl = ControlClient(self.cfg)
        threading.Thread(target=old_ctl.close, daemon=True).start()
        self._start_tails()

    # ---------- 退出

    def _on_close(self):
        self._closing.set()
        for t in self.tailers.values():
            t.stop()
        threading.Thread(target=self.ctl.close, daemon=True).start()
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", 1.25)
    except Exception:
        pass
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
