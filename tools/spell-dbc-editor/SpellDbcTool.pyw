# -*- coding: utf-8 -*-
r"""
SpellDbcTool.pyw —— CMaNGOS Classic 1.12：spell_template(MySQL) ↔ Spell.dbc → patch-3.MPQ

两种用法：
  1. 在 Navicat 里改好 spell_template → 扫描差异 → 同步并打包 → 进游戏
  2. 直接在「技能编辑器」里搜索技能，同时改 SQL 列和 DBC 字段（含说明/提示文本）→ 保存

另附「SkillLineAbility（技能书页签 · 仅 DBC）」标签页：编辑客户端 SkillLineAbility.dbc
（技能书页签/技能线归属），不访问 MySQL。
"""
import json
import os
import shutil
import sys
import time
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "vendor")):
    if p not in sys.path:
        sys.path.insert(0, p)

import spell_dbc_core as core  # noqa: E402
import sftp_sync  # noqa: E402
import ui_theme  # noqa: E402
from editor_dialog import SpellEditorDialog, ask_new_spell_id  # noqa: E402
from skill_line_ability import SkillLineAbilityPanel, SkillLineAbilityDialog  # noqa: E402

ui_theme.enable_dpi_awareness()

CONFIG_PATH = os.path.join(HERE, "spell_dbc_tool.json")
DEFAULTS = {
    "host": "127.0.0.1",
    "port": "3306",
    "user": "mangos",
    "password": "mangos",
    "database": "classicmangos",
    "client_dir": r"F:\wow112",
    "dbc_dir": "",
    "patch_name": "patch-3.MPQ",
    "backup": True,
    "autopack": True,
    "sftp_enabled": False,
    "sftp_host": "192.0.2.4",
    "sftp_port": "8022",
    "sftp_user": "u0_a553",
    "sftp_password": "",
    "sftp_dir": "/data/data/com.termux/files/home/eluna-runtime/data/dbc",
    "sftp_auto_pull": True,
    "sftp_auto_push": True,
}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Spell.dbc 编辑器 — CMaNGOS Classic 1.12")
        self.theme = ui_theme.Theme(self)
        self.configure(bg=self.theme.c["bg"])
        self.theme.center_window(self, 1140, 940, min_w=940, min_h=700)

        self.cfg = dict(DEFAULTS)
        self._load_config()

        self.rows = None          # 最近一次扫描的 DB 数据
        self.diffs = {}
        self.missing_in_dbc = []
        self.dbc_index = None     # 编辑器搜索索引 [(sid, zh, en, in_db, in_dbc, has_diff)]
        self._sftp_pulled_this_session = False

        self._build_ui()
        self.after(250, self._startup_sftp_pull)

    # ---------------- 配置 ----------------
    def _load_config(self):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            for k in DEFAULTS:
                if k in data:
                    self.cfg[k] = data[k]
        except Exception:
            pass

    def _save_config(self):
        try:
            data = {
                "host": self.var_host.get().strip(),
                "port": self.var_port.get().strip(),
                "user": self.var_user.get().strip(),
                "password": self.var_pass.get(),
                "database": self.var_db.get().strip(),
                "client_dir": self.var_dir.get().strip(),
                "dbc_dir": self.var_dbc_dir.get().strip(),
                "patch_name": self.var_patch.get().strip() or "patch-3.MPQ",
                "backup": bool(self.var_backup.get()),
                "autopack": bool(self.var_autopack.get()),
                "sftp_enabled": bool(self.var_sftp_enabled.get()),
                "sftp_host": self.var_sftp_host.get().strip(),
                "sftp_port": self.var_sftp_port.get().strip(),
                "sftp_user": self.var_sftp_user.get().strip(),
                "sftp_password": self.var_sftp_pass.get(),
                "sftp_dir": self.var_sftp_dir.get().strip(),
                "sftp_auto_pull": bool(self.var_sftp_auto_pull.get()),
                "sftp_auto_push": bool(self.var_sftp_auto_push.get()),
            }
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # ---------------- UI ----------------
    def _build_ui(self):
        t = self.theme
        c = t.c
        px = t.px

        # 顶部标题
        head = ttk.Frame(self, style="Bar.TFrame")
        head.pack(fill="x", padx=px(16), pady=(px(12), px(6)))
        ttk.Label(head, text="Spell.dbc 编辑器", style="Title.TLabel").pack(side="left")
        ttk.Label(head, text="CMaNGOS Classic 1.12  ·  spell_template ↔ Spell.dbc ↔ patch MPQ",
                  style="Subtitle.TLabel").pack(side="left", padx=(px(12), 0), pady=(px(7), 0))

        # 连接与选项卡片
        card = ttk.Frame(self, style="Card.TFrame", padding=(px(14), px(10)))
        card.pack(fill="x", padx=px(16), pady=(0, px(8)))

        self.var_host = tk.StringVar(value=self.cfg["host"])
        self.var_port = tk.StringVar(value=self.cfg["port"])
        self.var_user = tk.StringVar(value=self.cfg["user"])
        self.var_pass = tk.StringVar(value=self.cfg["password"])
        self.var_db = tk.StringVar(value=self.cfg["database"])
        self.var_dir = tk.StringVar(value=self.cfg["client_dir"])
        self.var_dbc_dir = tk.StringVar(value=self.cfg["dbc_dir"])
        self.var_backup = tk.BooleanVar(value=bool(self.cfg["backup"]))
        self.var_autopack = tk.BooleanVar(value=bool(self.cfg["autopack"]))
        self.var_patch = tk.StringVar(value=self.cfg["patch_name"])
        self.var_sftp_enabled = tk.BooleanVar(value=bool(self.cfg["sftp_enabled"]))
        self.var_sftp_host = tk.StringVar(value=self.cfg["sftp_host"])
        self.var_sftp_port = tk.StringVar(value=self.cfg["sftp_port"])
        self.var_sftp_user = tk.StringVar(value=self.cfg["sftp_user"])
        self.var_sftp_pass = tk.StringVar(value=self.cfg["sftp_password"])
        self.var_sftp_dir = tk.StringVar(value=self.cfg["sftp_dir"])
        self.var_sftp_auto_pull = tk.BooleanVar(value=bool(self.cfg["sftp_auto_pull"]))
        self.var_sftp_auto_push = tk.BooleanVar(value=bool(self.cfg["sftp_auto_push"]))

        row1 = ttk.Frame(card, style="Card.TFrame")
        row1.pack(fill="x")
        for label, var, width in (("主机", self.var_host, 14), ("端口", self.var_port, 6),
                                  ("用户", self.var_user, 12), ("密码", self.var_pass, 12),
                                  ("数据库", self.var_db, 16)):
            ttk.Label(row1, text=label, style="Card.TLabel").pack(side="left", padx=(0, px(4)))
            show = "*" if label == "密码" else ""
            ttk.Entry(row1, textvariable=var, width=width, show=show).pack(
                side="left", padx=(0, px(12)))
        ttk.Button(row1, text="测试连接", command=self.on_test_conn).pack(side="left")

        row2 = ttk.Frame(card, style="Card.TFrame")
        row2.pack(fill="x", pady=(px(8), 0))
        ttk.Label(row2, text="客户端目录", style="Card.TLabel", width=10, anchor="w").pack(
            side="left", padx=(0, px(4)))
        ttk.Entry(row2, textvariable=self.var_dir).pack(side="left", fill="x", expand=True)
        ttk.Button(row2, text="浏览…", command=self.on_browse).pack(side="left", padx=(px(8), 0))
        ttk.Label(row2, text="含 Data\\（MPQ 输出目录）",
                  style="CardMuted.TLabel").pack(side="left", padx=(px(10), 0))

        row2b = ttk.Frame(card, style="Card.TFrame")
        row2b.pack(fill="x", pady=(px(6), 0))
        ttk.Label(row2b, text="DBC 目录", style="Card.TLabel", width=10, anchor="w").pack(
            side="left", padx=(0, px(4)))
        ttk.Entry(row2b, textvariable=self.var_dbc_dir).pack(side="left", fill="x", expand=True)
        ttk.Button(row2b, text="浏览…", command=self.on_browse_dbc).pack(
            side="left", padx=(px(8), 0))
        ttk.Label(row2b, text="留空 = 客户端目录\\dbc；需含 Spell.dbc，读写与打包都用此目录",
                  style="CardMuted.TLabel").pack(side="left", padx=(px(10), 0))

        # 远程 SFTP：服务端是 Termux，本机 DBC 目录作为工作缓存；可手动/自动同步。
        row_sftp1 = ttk.Frame(card, style="Card.TFrame")
        row_sftp1.pack(fill="x", pady=(px(8), 0))
        ttk.Label(row_sftp1, text="远程 SFTP", style="Card.TLabel", width=10, anchor="w").pack(
            side="left", padx=(0, px(4)))
        ttk.Checkbutton(row_sftp1, text="启用", variable=self.var_sftp_enabled).pack(
            side="left", padx=(0, px(10)))
        for label, var, width, show in (("主机", self.var_sftp_host, 15, ""),
                                        ("端口", self.var_sftp_port, 5, ""),
                                        ("用户", self.var_sftp_user, 11, ""),
                                        ("密码", self.var_sftp_pass, 12, "*")):
            ttk.Label(row_sftp1, text=label, style="Card.TLabel").pack(side="left", padx=(0, px(4)))
            ttk.Entry(row_sftp1, textvariable=var, width=width, show=show).pack(
                side="left", padx=(0, px(10)))
        ttk.Button(row_sftp1, text="测试 SFTP", command=self.on_test_sftp).pack(side="left")

        row_sftp2 = ttk.Frame(card, style="Card.TFrame")
        row_sftp2.pack(fill="x", pady=(px(6), 0))
        ttk.Label(row_sftp2, text="远程 DBC 目录", style="Card.TLabel", width=10, anchor="w").pack(
            side="left", padx=(0, px(4)))
        ttk.Entry(row_sftp2, textvariable=self.var_sftp_dir).pack(side="left", fill="x", expand=True)
        ttk.Checkbutton(row_sftp2, text="启动时拉取", variable=self.var_sftp_auto_pull).pack(
            side="left", padx=(px(8), 0))
        ttk.Checkbutton(row_sftp2, text="保存后上传", variable=self.var_sftp_auto_push).pack(
            side="left", padx=(px(4), 0))
        ttk.Button(row_sftp2, text="拉取远程 DBC", command=self.on_pull_sftp).pack(
            side="left", padx=(px(8), 0))
        ttk.Button(row_sftp2, text="上传修改", command=self.on_push_sftp).pack(
            side="left", padx=(px(4), 0))

        tk.Frame(card, bg=c["border"], height=1).pack(fill="x", pady=(px(10), px(8)))

        row3 = ttk.Frame(card, style="Card.TFrame")
        row3.pack(fill="x")
        ttk.Checkbutton(row3, text="同步前备份 Spell.dbc（dbc_backup\\）",
                        variable=self.var_backup).pack(side="left", padx=(0, px(18)))
        ttk.Checkbutton(row3, text="同步 / 保存后自动打包 MPQ",
                        variable=self.var_autopack).pack(side="left", padx=(0, px(18)))
        ttk.Label(row3, text="输出包名", style="Card.TLabel").pack(side="left", padx=(px(8), px(4)))
        ttk.Entry(row3, textvariable=self.var_patch, width=14).pack(side="left")

        # 操作栏
        act = ttk.Frame(self, style="Bar.TFrame")
        act.pack(fill="x", padx=px(16), pady=(0, px(8)))
        self.btn_scan = ttk.Button(act, text="扫描差异（只读）", command=self.on_scan)
        self.btn_scan.pack(side="left")
        self.btn_sync = ttk.Button(act, text="同步 Spell.dbc 并打包 MPQ",
                                   style="Accent.TButton", command=self.on_sync)
        self.btn_sync.pack(side="left", padx=px(8))
        ttk.Button(act, text="仅重新打包 MPQ", command=self.on_pack_only).pack(side="left")
        self.lbl_status = ttk.Label(act, text="就绪", style="Status.TLabel")
        self.lbl_status.pack(side="right")

        # 标签页
        nb = ttk.Notebook(self)
        self.nb = nb
        nb.pack(fill="both", expand=True, padx=px(16), pady=(0, px(8)))
        tab_pad = (px(10), px(8))

        # ---- 标签页 0：技能编辑器 ----
        tab0 = ttk.Frame(nb, style="Card.TFrame", padding=tab_pad)
        nb.add(tab0, text="技能编辑器（SQL + DBC）")
        bar0 = ttk.Frame(tab0, style="Card.TFrame")
        bar0.pack(fill="x", pady=(0, px(6)))
        ttk.Label(bar0, text="搜索", style="Card.TLabel").pack(side="left", padx=(0, px(6)))
        self.var_search = tk.StringVar()
        self.ent_search = ttk.Entry(bar0, textvariable=self.var_search, width=36)
        self.ent_search.pack(side="left", padx=(0, px(8)))
        self.ent_search.bind("<Return>", lambda e: self.on_search_spells())
        ttk.Button(bar0, text="搜索", command=self.on_search_spells).pack(side="left")
        ttk.Button(bar0, text="刷新数据", command=self.on_refresh_editor_data).pack(
            side="left", padx=px(6))
        ttk.Button(bar0, text="编辑选中", command=self.on_edit_selected).pack(side="left")
        ttk.Button(bar0, text="复制选中为新技能", command=self.on_copy_selected).pack(
            side="left", padx=(px(6), 0))
        self.lbl_search = ttk.Label(bar0, text="", style="CardMuted.TLabel")
        self.lbl_search.pack(side="left", padx=px(10))

        ttk.Label(tab0, style="CardMuted.TLabel",
                  text="双击一行打开编辑器；选中模板后点「复制选中为新技能」可填新 ID 复制整条技能"
                       "（SQL 行 + DBC 记录）再改。共享字段同时写 SQL 与 DBC；说明/提示等仅 DBC 字段只写 DBC。"
                  ).pack(anchor="w", pady=(0, px(6)))
        list0 = ttk.Frame(tab0, style="Card.TFrame")
        list0.pack(fill="both", expand=True)
        cols0 = ("id", "zh", "en", "src")
        self.tree_edit = ttk.Treeview(list0, columns=cols0, show="headings")
        for cid, text, w, anchor in (("id", "ID", 80, "e"), ("zh", "中文名（zhCN）", 260, "w"),
                                     ("en", "英文名（enUS / DB）", 300, "w"),
                                     ("src", "来源", 180, "center")):
            self.tree_edit.heading(cid, text=text)
            self.tree_edit.column(cid, width=px(w), anchor=anchor,
                                  stretch=(cid in ("zh", "en")))
        sb0 = ttk.Scrollbar(list0, orient="vertical", command=self.tree_edit.yview,
                            style="Card.Vertical.TScrollbar")
        self.tree_edit.configure(yscrollcommand=sb0.set)
        self.tree_edit.pack(side="left", fill="both", expand=True)
        sb0.pack(side="right", fill="y")
        self.tree_edit.bind("<Double-1>", self.on_edit_selected)

        # ---- 标签页：SkillLineAbility（技能书页签 · 仅 DBC，不访问 SQL）----
        tab_sla = ttk.Frame(nb, style="Card.TFrame", padding=tab_pad)
        nb.add(tab_sla, text="SkillLineAbility（技能书页签 · 仅 DBC）")
        self._tab_sla = tab_sla
        self.sla_panel = SkillLineAbilityPanel(tab_sla, self)
        self.sla_panel.pack(fill="both", expand=True)

        # ---- 标签页 1：数值差异 ----
        tab1 = ttk.Frame(nb, style="Card.TFrame", padding=tab_pad)
        nb.add(tab1, text="数值差异")
        cols1 = ("id", "name", "count", "detail")
        self.tree_diff = ttk.Treeview(tab1, columns=cols1, show="headings")
        for cid, text, w, anchor in (("id", "ID", 80, "e"), ("name", "DB 名称", 190, "w"),
                                     ("count", "差异字段数", 100, "center"),
                                     ("detail", "差异明细（DB → DBC）", 620, "w")):
            self.tree_diff.heading(cid, text=text)
            self.tree_diff.column(cid, width=px(w), anchor=anchor,
                                  stretch=(cid == "detail"))
        sb1 = ttk.Scrollbar(tab1, orient="vertical", command=self.tree_diff.yview,
                            style="Card.Vertical.TScrollbar")
        self.tree_diff.configure(yscrollcommand=sb1.set)
        self.tree_diff.pack(side="left", fill="both", expand=True)
        sb1.pack(side="right", fill="y")

        # ---- 标签页 2：新增技能 ----
        tab2 = ttk.Frame(nb, style="Card.TFrame", padding=tab_pad)
        nb.add(tab2, text="新增技能（DB 有 / DBC 无）")
        ttk.Label(tab2, style="CardMuted.TLabel",
                  text="双击「写入」切换勾选；双击「中文名」可编辑（留空则用英文名）。不勾选就不会写入客户端。"
                  ).pack(anchor="w", pady=(0, px(6)))
        cols2 = ("write", "id", "en", "zh", "server")
        self.tree_new = ttk.Treeview(tab2, columns=cols2, show="headings")
        for cid, text, w, anchor in (("write", "写入", 70, "center"), ("id", "ID", 80, "e"),
                                     ("en", "英文名（DB）", 280, "w"),
                                     ("zh", "中文名（客户端显示）", 280, "w"),
                                     ("server", "IsServerSide", 110, "center")):
            self.tree_new.heading(cid, text=text)
            self.tree_new.column(cid, width=px(w), anchor=anchor,
                                 stretch=(cid in ("en", "zh")))
        sb2 = ttk.Scrollbar(tab2, orient="vertical", command=self.tree_new.yview,
                            style="Card.Vertical.TScrollbar")
        self.tree_new.configure(yscrollcommand=sb2.set)
        self.tree_new.pack(side="left", fill="both", expand=True)
        sb2.pack(side="right", fill="y")
        self.tree_new.bind("<Double-1>", self.on_tree_new_dblclick)

        for tree in (self.tree_edit, self.tree_diff, self.tree_new):
            tree.tag_configure("odd", background=c["row_alt"])
            tree.tag_configure("even", background=c["card"])
        nb.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        # 日志（深色终端风格）
        log_card = tk.Frame(self, bg=c["log_bg"])
        log_card.pack(fill="x", padx=px(16), pady=(0, px(14)))
        log_head = tk.Frame(log_card, bg=c["log_bg"])
        log_head.pack(fill="x", padx=px(10), pady=(px(6), 0))
        tk.Label(log_head, text="运行日志", bg=c["log_bg"], fg=c["log_muted"],
                 font=t.font_small, anchor="w").pack(side="left")
        body = tk.Frame(log_card, bg=c["log_bg"])
        body.pack(fill="both", expand=True, padx=px(6), pady=(px(2), px(6)))
        self.txt_log = tk.Text(body, height=8, wrap="word", state="disabled",
                               font=t.font_mono, bg=c["log_bg"], fg=c["log_fg"],
                               insertbackground=c["log_fg"], relief="flat", bd=0,
                               padx=px(6), pady=px(4), highlightthickness=0,
                               selectbackground="#374151", selectforeground="#ffffff")
        sb3 = ttk.Scrollbar(body, orient="vertical", command=self.txt_log.yview,
                            style="Dark.Vertical.TScrollbar")
        self.txt_log.configure(yscrollcommand=sb3.set)
        self.txt_log.pack(side="left", fill="both", expand=True)
        sb3.pack(side="right", fill="y")

    # ---------------- 日志/状态 ----------------
    def log(self, msg):
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", "[%s] %s\n" % (time.strftime("%H:%M:%S"), msg))
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")
        self.update_idletasks()

    def set_status(self, text, color=None):
        cmap = {"#a60": self.theme.c["warn"], "#c33": self.theme.c["danger"],
                "#666": self.theme.c["muted"], "#0a6": self.theme.c["success"]}
        self.lbl_status.configure(text=text,
                                  foreground=cmap.get(color, color or self.theme.c["success"]))

    def _tree_insert(self, tree, values, **kw):
        """Treeview 插入一行并自动加斑马纹 tag。"""
        idx = len(tree.get_children())
        tags = kw.pop("tags", ("odd",) if idx % 2 else ("even",))
        return tree.insert("", "end", values=values, tags=tags, **kw)

    def _on_tab_changed(self, _event=None):
        """切到 SkillLineAbility 标签页时按需加载（纯 DBC，不连数据库）。"""
        try:
            if self.nb.select() == str(self._tab_sla):
                self.sla_panel.on_refresh()
        except Exception:
            pass

    # ---------------- 小工具 ----------------
    def _db_args(self):
        return dict(host=self.var_host.get().strip(), port=self.var_port.get().strip(),
                    user=self.var_user.get().strip(), password=self.var_pass.get(),
                    database=self.var_db.get().strip())

    def _sftp_args(self):
        host = self.var_sftp_host.get().strip()
        port = self.var_sftp_port.get().strip()
        user = self.var_sftp_user.get().strip()
        remote_dir = self.var_sftp_dir.get().strip()
        if not host:
            raise ValueError("请先填写 SFTP 主机")
        if not user:
            raise ValueError("请先填写 SFTP 用户")
        try:
            p = int(port)
        except Exception:
            raise ValueError("SFTP 端口必须是 1–65535 的整数")
        if not (1 <= p <= 65535):
            raise ValueError("SFTP 端口必须是 1–65535 的整数")
        if not remote_dir:
            raise ValueError("请先填写远程 DBC 目录")
        return dict(host=host, port=p, user=user, password=self.var_sftp_pass.get(),
                    remote_dir=remote_dir)

    def _sftp_ready(self):
        if not bool(self.var_sftp_enabled.get()):
            raise ValueError("请先勾选「远程 SFTP」旁的「启用」")
        return self._sftp_args()

    def auto_push_sftp(self, names):
        """Called after a successful local DBC save; never raises."""
        if not (bool(self.var_sftp_enabled.get()) and bool(self.var_sftp_auto_push.get())):
            return ""
        try:
            result = self._push_sftp(names=names, quiet=True)
            return "SFTP 已上传：" + "，".join(x["name"] for x in result["uploaded"])
        except Exception as exc:
            self.log("自动上传 SFTP 失败（本地 DBC 已保存）：%s" % exc)
            return "SFTP 上传失败（本地 DBC 已保存）：%s" % exc

    def _dbc_dir(self):
        """实际使用的 DBC 目录：填了「DBC 目录」就用它，留空用 <客户端目录>\\dbc。"""
        d = self.var_dbc_dir.get().strip().strip('"')
        if not d:
            cdir = self.var_dir.get().strip().strip('"')
            if not cdir:
                raise ValueError("请先填写客户端目录（或在「DBC 目录」里单独指定 Spell.dbc 所在目录）")
            d = os.path.join(cdir, "dbc")
        return os.path.normpath(d)

    def _client_dir(self):
        d = self.var_dir.get().strip().strip('"')
        if not d:
            raise ValueError("请先填写客户端目录")
        dbc_dir = self._dbc_dir()
        dbc = os.path.join(dbc_dir, "Spell.dbc")
        if not os.path.isfile(dbc):
            raise ValueError("找不到 %s（请检查客户端目录，或在「DBC 目录」里单独指定）" % dbc)
        data_dir = os.path.join(d, "Data")
        if not os.path.isdir(data_dir):
            raise ValueError("找不到目录 %s" % data_dir)
        return d, dbc

    def on_browse(self):
        d = filedialog.askdirectory(initialdir=self.var_dir.get() or "C:\\",
                                    title="选择 WoW 1.12 客户端目录")
        if d:
            self.var_dir.set(os.path.normpath(d))

    def on_browse_dbc(self):
        cur = self.var_dbc_dir.get().strip().strip('"')
        if not cur:
            try:
                cur = self._dbc_dir()
            except Exception:
                cur = self.var_dir.get().strip() or "C:\\"
        d = filedialog.askdirectory(initialdir=cur if os.path.isdir(cur) else "C:\\",
                                    title="选择 Spell.dbc 所在目录（DBC 目录）")
        if d:
            self.var_dbc_dir.set(os.path.normpath(d))

    # ---------------- 技能编辑器 ----------------
    def _ensure_editor_index(self, reload=False):
        """加载/复用搜索索引：[(sid, zh, en, in_db, in_dbc, has_diff)]"""
        if not reload and self.dbc_index is not None:
            return self.dbc_index
        self._save_config()
        self.set_status("加载数据中...", "#a60")
        _cdir, dbc_path = self._client_dir()
        dbc = core.SpellDbc(dbc_path)
        rows = self._fetch_rows()
        self.rows = rows
        diffs, _miss_dbc, _miss_db = core.compare(dbc, rows)
        self.diffs = diffs
        index = []
        for sid in sorted(set(rows) | set(dbc.ids())):
            row = rows.get(sid)
            idx = dbc.find(sid)
            zh = en = ""
            if idx >= 0:
                zh = dbc.get_string(idx, 124)
                en = dbc.get_string(idx, 120)
            if row is not None:
                if not zh:
                    zh = row[123]
                if not en:
                    en = row[119]
                if not zh:
                    zh = row[119]
            index.append((sid, zh, en, row is not None, idx >= 0, sid in diffs))
        self.dbc_index = index
        return index

    def on_refresh_editor_data(self):
        try:
            index = self._ensure_editor_index(reload=True)
            self.log("已刷新编辑器数据：SQL %d 行，Spell.dbc %d 条，数值有差异 %d 个技能"
                     % (len(self.rows), sum(1 for e in index if e[4]), len(self.diffs)))
            if self.var_search.get().strip():
                self.on_search_spells()
            else:
                self.tree_edit.delete(*self.tree_edit.get_children())
                self.lbl_search.configure(text="数据已刷新，共 %d 条；输入关键字搜索" % len(index))
            self.set_status("数据已刷新")
        except Exception as exc:
            self.log("刷新数据失败：%s" % exc)
            self.log(traceback.format_exc())
            self.set_status("刷新失败", "#c33")
            messagebox.showerror("刷新失败", str(exc))

    def on_search_spells(self):
        try:
            q = self.var_search.get().strip()
            index = self._ensure_editor_index()
            self.tree_edit.delete(*self.tree_edit.get_children())
            if not q:
                hits = index
            else:
                ql = q.lower()
                is_num = q.isdigit()
                hits = []
                for e in index:
                    sid, zh, en = e[0], e[1], e[2]
                    if is_num and str(sid).startswith(q):
                        hits.append(e)
                    elif ql in zh.lower() or ql in en.lower():
                        hits.append(e)
            total = len(hits)
            for sid, zh, en, in_db, in_dbc, has_diff in hits[:300]:
                if in_db and in_dbc:
                    src = "DB+DBC" + ("  ⚠ 数值有差异" if has_diff else "")
                elif in_db:
                    src = "仅 SQL"
                else:
                    src = "仅 DBC"
                self._tree_insert(self.tree_edit, (sid, zh, en, src))
            self.lbl_search.configure(
                text="共 %d 条%s" % (total, "，显示前 300 条" if total > 300 else ""))
            self.set_status("搜索完成")
        except Exception as exc:
            self.log("搜索失败：%s" % exc)
            self.log(traceback.format_exc())
            self.set_status("搜索失败", "#c33")
            messagebox.showerror("搜索失败", str(exc))

    def on_edit_selected(self, event=None):
        sid = None
        if event is not None:
            iid = self.tree_edit.identify_row(event.y)
            if iid:
                self.tree_edit.selection_set(iid)
                sid = int(self.tree_edit.item(iid, "values")[0])
        if sid is None:
            sel = self.tree_edit.selection()
            if sel:
                sid = int(self.tree_edit.item(sel[0], "values")[0])
        if sid is None:
            messagebox.showinfo("提示", "请先在列表里选中一个技能")
            return
        self.open_editor(sid)

    def on_copy_selected(self):
        sel = self.tree_edit.selection()
        if not sel:
            messagebox.showinfo("提示", "请先在列表里选中一个技能作为模板")
            return
        sid = int(self.tree_edit.item(sel[0], "values")[0])
        self.open_copy_spell(sid)

    def open_copy_spell(self, template_sid, new_id=None):
        """以 template_sid 为模板复制新技能：弹窗要新 ID → 打开新建模式编辑器。"""
        try:
            self._save_config()
            args = self._db_args()
            tpl_row = core.fetch_row_from_db(
                args["host"], args["port"], args["user"], args["password"],
                args["database"], template_sid)
            if tpl_row is None:
                messagebox.showerror(
                    "无法复制", "模板技能 ID %d 在 spell_template 里不存在，无法复制 SQL 行。" % template_sid)
                return
            _cdir, dbc_path = self._client_dir()
            dbc = core.SpellDbc(dbc_path)
            if new_id is None:
                new_id = ask_new_spell_id(self, self, template_sid)
                if new_id is None:
                    return
            new_row = list(tpl_row)
            new_row[0] = str(new_id)
            dlg = SpellEditorDialog(self, new_id, new_row, dbc, new_from=(template_sid, tpl_row))
            dlg.focus_set()
        except Exception as exc:
            self.log("复制为新技能失败：%s" % exc)
            self.log(traceback.format_exc())
            messagebox.showerror("复制为新技能失败", str(exc))

    def open_editor(self, sid):
        try:
            self._save_config()
            args = self._db_args()
            row = core.fetch_row_from_db(args["host"], args["port"], args["user"],
                                         args["password"], args["database"], sid)
            _cdir, dbc_path = self._client_dir()
            dbc = core.SpellDbc(dbc_path)
            if row is None and dbc.find(sid) < 0:
                messagebox.showerror("找不到技能", "SQL 与 Spell.dbc 里都没有 ID %d" % sid)
                return
            dlg = SpellEditorDialog(self, sid, row, dbc)
            dlg.focus_set()
        except Exception as exc:
            self.log("打开编辑器失败：%s" % exc)
            self.log(traceback.format_exc())
            messagebox.showerror("打开编辑器失败", str(exc))

    def open_sla_dialog(self, spell_id=None):
        """打开 SkillLineAbility.dbc 编辑弹窗（可预填某个法术，用于从技能编辑器跳转）。"""
        try:
            dlg = SkillLineAbilityDialog(self, initial_spell=spell_id)
            dlg.focus_set()
        except Exception as exc:
            self.log("打开 SkillLineAbility 编辑器失败：%s" % exc)
            self.log(traceback.format_exc())
            messagebox.showerror("打开 SkillLineAbility 编辑器失败", str(exc))

    def on_editor_saved(self, sid):
        """编辑器保存后刷新主界面缓存与差异表。"""
        self.dbc_index = None
        try:
            self.rows = self._fetch_rows()
            dbc = self._load_dbc()
            self._fill_trees(dbc)
        except Exception as exc:
            self.log("保存后刷新界面失败：%s" % exc)

    # ---------------- 测试连接 ----------------
    def on_test_conn(self):
        try:
            args = self._db_args()
            import pymysql
            conn = pymysql.connect(host=args["host"], port=int(args["port"]), user=args["user"],
                                   password=args["password"], database=args["database"],
                                   charset="utf8mb4", connect_timeout=8)
            cur = conn.cursor()
            cur.execute("SHOW COLUMNS FROM spell_template")
            meta = [(r[0], r[1]) for r in cur.fetchall()]
            cur.execute("SELECT COUNT(*) FROM spell_template")
            nrow = cur.fetchone()[0]
            conn.close()
            report = core.check_table_meta(meta)
            if not report["ok"]:
                msg = core.schema_error_message(report)
                self.log(msg)
                self.set_status("schema 不匹配", "#c33")
                messagebox.showerror("spell_template 结构不匹配", msg)
                return
            self.log("连接成功：%s@%s:%s/%s，spell_template %d 行 × %d 列，结构校验通过"
                     % (args["user"], args["host"], args["port"], args["database"],
                        nrow, report["db_count"]))
            detail = core.format_schema_report(report)
            if detail:
                for line in detail.splitlines():
                    self.log("  结构提示：" + line)
            self.set_status("连接正常")
        except Exception as exc:
            self.log("连接失败：%s" % exc)
            self.set_status("连接失败", "#c33")
            messagebox.showerror("连接失败", str(exc))

    # ---------------- 远程 SFTP ----------------
    def on_test_sftp(self):
        try:
            self._save_config()
            args = self._sftp_args()
            self.set_status("测试 SFTP...", "#a60")
            self.update_idletasks()
            r = sftp_sync.test_connection(**args)
            if not r["has_spell"]:
                raise ValueError("远程目录里没有 Spell.dbc：%s" % r["remote_dir"])
            self.log("SFTP 正常：%s@%s:%s %s，共 %d 个 .dbc / %.1f MB；Spell.dbc=%s SkillLineAbility.dbc=%s"
                     % (args["user"], args["host"], args["port"], r["remote_dir"], r["count"],
                        r["bytes"] / 1048576.0, "有" if r["has_spell"] else "无",
                        "有" if r["has_skill_line_ability"] else "无"))
            self.set_status("SFTP 正常")
        except Exception as exc:
            self.log("SFTP 测试失败：%s" % exc)
            self.set_status("SFTP 测试失败", "#c33")
            messagebox.showerror("SFTP 测试失败", str(exc))

    def _pull_sftp(self, quiet=False):
        args = self._sftp_ready()
        local_dir = self._dbc_dir()
        client_dir = self.var_dir.get().strip().strip('"')
        backup_dir = os.path.join(client_dir, "dbc_backup") if (
            bool(self.var_backup.get()) and client_dir) else None
        self.set_status("SFTP 拉取中...", "#a60")
        self.update_idletasks()
        r = sftp_sync.pull_dbc(**args, local_dir=local_dir, backup_dir=backup_dir)
        self.dbc_index = None
        self._sftp_pulled_this_session = True
        self.log("SFTP 拉取完成：%s -> %s；.dbc 共 %d，下载/更新 %d，未变 %d，约 %.1f MB%s"
                 % (r["remote_dir"], r["local_dir"], r["total"], r["downloaded"],
                    r["unchanged"], r["bytes"] / 1048576.0,
                    "；旧文件已备份 %d 个到 %s" % (len(r["backed_up"]), r["backup_dir"])
                    if r["backed_up"] else ""))
        # SkillLineAbility 页签若已加载，重新读刚拉下来的 DBC。
        try:
            if getattr(self.sla_panel, "loaded", False):
                self.sla_panel.reload(confirm=False)
        except Exception as exc:
            self.log("SFTP 拉取后刷新 SkillLineAbility 失败：%s" % exc)
        if not quiet:
            self.set_status("SFTP 拉取完成")
        return r

    def _startup_sftp_pull(self):
        if not (bool(self.var_sftp_enabled.get()) and bool(self.var_sftp_auto_pull.get())):
            return
        try:
            self._pull_sftp(quiet=True)
            self.set_status("SFTP 已同步")
        except Exception as exc:
            self.log("启动时自动从 SFTP 拉取失败（可手动点「拉取远程 DBC」）：%s" % exc)
            self.set_status("SFTP 自动拉取失败", "#c33")
            messagebox.showwarning("SFTP 自动拉取失败",
                                   "启动时自动从 SFTP 拉取 DBC 失败：\n%s\n\n本地现有 DBC 未改动，可检查设置后手动重试。" % exc)

    def on_pull_sftp(self):
        try:
            self._save_config()
            r = self._pull_sftp(quiet=False)
            messagebox.showinfo("拉取完成",
                                "已从 SFTP 拉取 %d 个 .dbc 到本地工作目录：\n%s\n\n更新 %d，未变 %d。"
                                % (r["total"], r["local_dir"], r["downloaded"], r["unchanged"]))
        except Exception as exc:
            self.log("SFTP 拉取失败：%s" % exc)
            self.set_status("SFTP 拉取失败", "#c33")
            messagebox.showerror("SFTP 拉取失败", str(exc))

    def _push_sftp(self, names=None, quiet=False):
        args = self._sftp_ready()
        local_dir = self._dbc_dir()
        names = list(names or sftp_sync.DEFAULT_PUSH_FILES)
        existing = [n for n in names if os.path.isfile(os.path.join(local_dir, n))]
        if not existing:
            raise ValueError("本地 DBC 目录里找不到可上传的文件：%s" % local_dir)
        self.set_status("SFTP 上传中...", "#a60")
        self.update_idletasks()
        # Remote backup is always on for overwrites, independent of the local
        # backup checkbox (a remote DBC is harder to recover than a local one).
        r = sftp_sync.push_dbc(**args, local_dir=local_dir, names=existing,
                               backup_remote=True)
        for x in r["uploaded"]:
            self.log("SFTP 已上传 %s（%d B，SHA-256 %s）-> %s；远程备份：%s"
                     % (x["name"], x["size"], x["sha256"], x["remote"],
                        x["backup"] or "无（首次上传）"))
        if not quiet:
            self.set_status("SFTP 上传完成")
        return r

    def on_push_sftp(self):
        try:
            self._save_config()
            args = self._sftp_args()
            if not messagebox.askyesno(
                    "上传到服务器",
                    "将把本地 DBC 目录里的 Spell.dbc / SkillLineAbility.dbc 上传到：\n"
                    "%s@%s:%s\n%s\n\n"
                    "上传前会按设置备份远程旧文件（Spell.dbc.bak.时间戳），然后原子替换。\n"
                    "服务端要重启/重载后才会使用新 DBC。确定上传吗？"
                    % (args["user"], args["host"], args["port"], args["remote_dir"])):
                return
            r = self._push_sftp(quiet=False)
            messagebox.showinfo("上传完成", "已上传：\n%s"
                                % "\n".join(x["remote"] for x in r["uploaded"]))
        except Exception as exc:
            self.log("SFTP 上传失败：%s" % exc)
            self.set_status("SFTP 上传失败", "#c33")
            messagebox.showerror("SFTP 上传失败", str(exc))

    # ---------------- 扫描 ----------------
    def _load_dbc(self):
        _cdir, dbc_path = self._client_dir()
        return core.SpellDbc(dbc_path)

    def _fetch_rows(self):
        args = self._db_args()
        return core.fetch_rows_from_db(args["host"], args["port"], args["user"],
                                       args["password"], args["database"])

    def _fill_trees(self, dbc):
        self.dbc_index = None
        diffs, missing_in_dbc, missing_in_db = core.compare(dbc, self.rows)
        self.diffs = diffs
        self.missing_in_dbc = missing_in_dbc

        self.tree_diff.delete(*self.tree_diff.get_children())
        for sid in sorted(diffs):
            items = diffs[sid]
            detail = "; ".join(
                "%s: DB=%s DBC=%s" % (core.COL_NAMES[col], want, got)
                for col, _fld, want, got in items[:4])
            if len(items) > 4:
                detail += " …(+%d)" % (len(items) - 4)
            name = self.rows[sid][119] if sid in self.rows else ""
            self._tree_insert(self.tree_diff, (sid, name, len(items), detail))

        # 新增技能：保持之前已填的中文名/勾选状态（按 id 记忆）
        old = {}
        for iid in self.tree_new.get_children():
            v = self.tree_new.item(iid, "values")
            old[int(v[1])] = (v[0] == "☑", v[3])
        self.tree_new.delete(*self.tree_new.get_children())
        # IsServerSide=0 排前面
        missing_sorted = sorted(missing_in_dbc, key=lambda x: (str(x[2]) != "0", x[0]))
        for sid, en, server in missing_sorted:
            checked, zh = old.get(sid, (False, ""))
            self._tree_insert(self.tree_new, ("☑" if checked else "☐", sid, en, zh, server))

        return diffs, missing_in_dbc, missing_in_db

    def on_scan(self):
        try:
            self._save_config()
            self.set_status("扫描中...", "#a60")
            dbc = self._load_dbc()
            self.rows = self._fetch_rows()
            diffs, missing_in_dbc, missing_in_db = self._fill_trees(dbc)
            self.log("扫描完成：DB %d 行，DBC %d 条；数值有差异的技能 %d 个；DB 有/DBC 无 %d 个；DBC 有/DB 无 %d 个"
                     % (len(self.rows), dbc.records, len(diffs), len(missing_in_dbc),
                        len(missing_in_db)))
            if missing_in_db:
                self.log("DBC 有但 DB 没有的 ID（不会自动删）：%s" % missing_in_db[:20])
            self.set_status("扫描完成")
        except Exception as exc:
            self.log("扫描失败：%s" % exc)
            self.log(traceback.format_exc())
            self.set_status("扫描失败", "#c33")
            messagebox.showerror("扫描失败", str(exc))

    # ---------------- 新增技能表格交互 ----------------
    def on_tree_new_dblclick(self, event):
        iid = self.tree_new.identify_row(event.y)
        col = self.tree_new.identify_column(event.x)
        if not iid:
            return
        vals = list(self.tree_new.item(iid, "values"))
        if col == "#1":
            vals[0] = "☐" if vals[0] == "☑" else "☑"
            self.tree_new.item(iid, values=vals)
        elif col == "#4":
            bbox = self.tree_new.bbox(iid, "#4")
            if not bbox:
                return
            x, y, w, h = bbox
            ent = ttk.Entry(self.tree_new)
            ent.insert(0, vals[3])
            ent.select_range(0, "end")
            ent.place(x=x, y=y, width=w, height=h)
            ent.focus_set()

            def commit(_evt=None):
                vals[3] = ent.get().strip()
                self.tree_new.item(iid, values=vals)
                ent.destroy()

            ent.bind("<Return>", commit)
            ent.bind("<FocusOut>", commit)
            ent.bind("<Escape>", lambda e: ent.destroy())

    def _checked_new_spells(self):
        out = []
        for iid in self.tree_new.get_children():
            v = self.tree_new.item(iid, "values")
            if v[0] == "☑":
                out.append((int(v[1]), str(v[2]), str(v[3]).strip()))
        return out

    # ---------------- 同步并打包 ----------------
    def _backup_dbc(self, client_dir, dbc_path, prefix="Spell"):
        bdir = os.path.join(client_dir, "dbc_backup")
        os.makedirs(bdir, exist_ok=True)
        base = "%s_%s" % (prefix, time.strftime("%Y%m%d_%H%M%S"))
        dst = os.path.join(bdir, base + ".dbc")
        n = 1
        while os.path.exists(dst):
            dst = os.path.join(bdir, "%s_%d.dbc" % (base, n))
            n += 1
        shutil.copy2(dbc_path, dst)
        return dst

    def on_sync(self):
        try:
            self._save_config()
            client_dir, dbc_path = self._client_dir()
            self.set_status("同步中...", "#a60")
            self.rows = self._fetch_rows()
            dbc = core.SpellDbc(dbc_path)
            diffs, missing_in_dbc, missing_in_db = self._fill_trees(dbc)
            new_spells = self._checked_new_spells()

            if not diffs and not new_spells:
                self.log("没有需要同步的改动（数值差异 0，新增技能未勾选）。")
                self.set_status("无改动")
                messagebox.showinfo("无需同步", "DB 与 Spell.dbc 数值一致，且没有勾选新增技能。")
                return

            if self.var_backup.get():
                bak = self._backup_dbc(client_dir, dbc_path)
                self.log("已备份 Spell.dbc -> %s" % bak)

            updated, fields, skipped = core.apply_sync(dbc, self.rows)
            self.log("数值同步：%d 个技能 / %d 个字段改动（跳过 DBC 中不存在的 %d 条）"
                     % (updated, fields, skipped))

            added_ids = []
            for sid, en, zh in new_spells:
                if sid not in self.rows:
                    self.log("跳过新增 %d：DB 里已不存在该行" % sid)
                    continue
                if dbc.find(sid) >= 0:
                    self.log("跳过新增 %d：Spell.dbc 里已存在" % sid)
                    continue
                dbc.add_record_from_row(self.rows[sid], zh_name=zh or None,
                                        en_name=en or None)
                added_ids.append(sid)
                self.log("新增技能 %d：%s -> 中文名 %r" % (sid, en, zh or en))

            dbc.save()
            self.log("已写入 %s（records=%d）" % (dbc_path, dbc.records))

            if self.var_autopack.get():
                self._pack(client_dir, check_ids=added_ids)

            sftp_note = ""
            if bool(self.var_sftp_enabled.get()) and bool(self.var_sftp_auto_push.get()):
                sftp_note = self.auto_push_sftp(["Spell.dbc"])
            self.log("全部完成。可以进游戏测试（如客户端有旧缓存，先删 WDB 目录）。")
            self.set_status("完成")
            messagebox.showinfo("完成", "同步完成%s%s"
                                % ("并已打包 MPQ" if self.var_autopack.get() else "",
                                   ("\n" + sftp_note) if sftp_note else ""))
            # 刷新差异表
            self.rows = self._fetch_rows()
            self._fill_trees(core.SpellDbc(dbc_path))
        except Exception as exc:
            self.log("同步失败：%s" % exc)
            self.log(traceback.format_exc())
            self.set_status("同步失败", "#c33")
            messagebox.showerror("同步失败", str(exc))

    def _pack(self, client_dir, check_ids=()):
        patch_name = self.var_patch.get().strip() or "patch-3.MPQ"
        if not patch_name.lower().endswith(".mpq"):
            patch_name += ".MPQ"
        dbc_dir = self._dbc_dir()
        out_path = os.path.join(client_dir, "Data", patch_name)
        count, size = core.pack_patch(dbc_dir, out_path)
        self.log("已打包 %s：%d 个文件，%.1f MB" % (out_path, count, size / 1048576.0))
        records, fields, recsize, found = core.verify_patch(out_path, check_ids)
        self.log("回读校验：Spell.dbc records=%d fields=%d recsize=%d" % (records, fields, recsize))
        for sid, ok in found.items():
            self.log("  校验技能 %d 在 MPQ 中：%s" % (sid, "存在" if ok else "缺失!"))
        # 其它一起打包的 DBC（目前是 SkillLineAbility.dbc）也回读确认
        for extra in ("SkillLineAbility.dbc",):
            if not os.path.isfile(os.path.join(dbc_dir, extra)):
                continue
            try:
                r = core.verify_dbc_in_patch(out_path, extra)
            except Exception as exc:
                self.log("  回读校验 %s 失败：%s" % (extra, exc))
                continue
            if r is None:
                self.log("  回读校验 %s：缺失!" % extra)
            else:
                self.log("  回读校验 %s：records=%d fields=%d recsize=%d" % (extra, r[0], r[1], r[2]))

    def on_pack_only(self):
        try:
            self._save_config()
            client_dir, _dbc_path = self._client_dir()
            self.set_status("打包中...", "#a60")
            self._pack(client_dir)
            self.set_status("打包完成")
        except Exception as exc:
            self.log("打包失败：%s" % exc)
            self.set_status("打包失败", "#c33")
            messagebox.showerror("打包失败", str(exc))

    def on_close(self):
        self._save_config()
        self.destroy()


if __name__ == "__main__":
    app = App()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
