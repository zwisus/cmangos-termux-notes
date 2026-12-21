# -*- coding: utf-8 -*-
r"""
editor_dialog.py —— 单条技能编辑器：同时编辑 spell_template(SQL) 与 Spell.dbc

字段分三类：
  * 共享字段：改一个值，保存时同时写 SQL 列和 Spell.dbc 对应字段
  * 仅 DBC：Description / ToolTip / SpellVisual2 / 语言标志，只写 Spell.dbc
  * 仅 SQL：EffectBonusCoefficient* / IsServerSide 等，只写 spell_template
"""
import tkinter as tk
import traceback
from tkinter import messagebox, ttk

import spell_dbc_core as core
import spell_enums

_DESC_HINT = ("提示：带下拉菜单的字段可直接选择枚举（显示「值 · 中文名 (C++ 枚举名)」）；"
              "位掩码字段点「选择…」勾选多项。聚焦或选中字段后，这里显示该枚举的中文说明。")


def _is_long_text_item(item):
    return item["kind"] == "dbc" and 138 <= item["field"] <= 154


class FlagPickerDialog(tk.Toplevel):
    """位标志勾选弹窗：复选框列表 + 说明，确定后返回整数值（allow_all 时可返回 -1）。"""

    def __init__(self, parent, title, spec, current, flags_items=None, note="", allow_all=False):
        super().__init__(parent)
        self.result = None
        self.spec = spec
        self.items = list(flags_items if flags_items is not None else spec["items"])
        self._extra_bits = 0
        self._vars = []
        self._cbs = []
        self.var_extra = None
        self.theme = parent.theme
        t = self.theme
        c = t.c
        px = t.px

        self.title(title)
        self.configure(bg=c["bg"])
        self.transient(parent)
        try:
            self.grab_set()
        except Exception:
            pass
        t.center_window(self, 760, 640, parent=parent, min_w=580, min_h=420)

        head = tk.Frame(self, bg=c["card"], highlightbackground=c["border"], highlightthickness=1)
        head.pack(fill="x", padx=px(12), pady=(px(10), px(6)))
        hin = tk.Frame(head, bg=c["card"])
        hin.pack(fill="x", padx=px(12), pady=px(8))
        tk.Label(hin, text=spec["title"], bg=c["card"], fg=c["fg"], font=t.font_section,
                 anchor="w").pack(anchor="w")
        sub = spec.get("note") or ""
        if note and note != sub:
            sub = (sub + "\n" + note) if sub else note
        self.lbl_sub = tk.Label(hin, text=sub or "勾选需要的标志位；数值为各位相加。",
                                bg=c["card"], fg=c["muted"], font=t.font_small, anchor="w",
                                justify="left", wraplength=px(700))
        self.lbl_sub.pack(anchor="w", pady=(px(3), 0))

        all_init = bool(allow_all) and spell_enums.norm32(current) == 0xFFFFFFFF
        self.var_all = tk.BooleanVar(value=all_init)
        if allow_all:
            top = tk.Frame(self, bg=c["bg"])
            top.pack(fill="x", padx=px(14), pady=(0, px(4)))
            tk.Checkbutton(top, text="任意 / 全部（值 = -1，0xFFFFFFFF）",
                           variable=self.var_all, command=self._toggle_all,
                           bg=c["bg"], fg=c["fg"], activebackground=c["bg"],
                           activeforeground=c["fg"], selectcolor=c["card"],
                           font=t.font, highlightthickness=0, bd=0, anchor="w").pack(side="left")

        wrap = tk.Frame(self, bg=c["bg"])
        wrap.pack(fill="both", expand=True, padx=px(12), pady=(0, px(6)))
        self.canvas = tk.Canvas(wrap, bg=c["card"], highlightthickness=1,
                                highlightbackground=c["border"])
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview,
                            style="Card.Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(self.canvas, bg=c["card"])
        win = self.canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(win, width=e.width))
        self.bind("<MouseWheel>", self._on_wheel)

        picked, extra = spell_enums.decode_flags(self.items, current)
        picked_vals = {it[0] for it in picked}
        inner.columnconfigure(0, weight=1)
        r = 0
        for it in self.items:
            val, cpp, zh, desc = it
            var = tk.BooleanVar(value=(val in picked_vals))
            self._vars.append((var, val, it))
            row = tk.Frame(inner, bg=c["card"])
            row.grid(row=r, column=0, sticky="ew", padx=px(8), pady=px(2))
            cb = tk.Checkbutton(row, text="%s (%s)" % (zh, cpp), variable=var,
                                bg=c["card"], fg=c["fg"], activebackground=c["card"],
                                activeforeground=c["fg"], selectcolor="#ffffff",
                                font=t.font, anchor="w", highlightthickness=0, bd=0,
                                padx=0, pady=0)
            cb.pack(side="left")
            if desc:
                tk.Label(row, text="— " + desc, bg=c["card"], fg=c["muted"],
                         font=t.font_small, anchor="w").pack(side="left", padx=(px(6), 0))
            self._cbs.append(cb)
            r += 1
        if extra:
            self._extra_bits = extra
            self.var_extra = tk.BooleanVar(value=True)
            row = tk.Frame(inner, bg=c["card"])
            row.grid(row=r, column=0, sticky="ew", padx=px(8), pady=px(2))
            cb = tk.Checkbutton(row, text="保留未定义位 0x%X" % extra, variable=self.var_extra,
                                bg=c["card"], fg=c["warn"], activebackground=c["card"],
                                activeforeground=c["warn"], selectcolor="#ffffff",
                                font=t.font, anchor="w", highlightthickness=0, bd=0,
                                padx=0, pady=0)
            cb.pack(side="left")
            self._cbs.append(cb)
            r += 1

        bar = tk.Frame(self, bg=c["bg"])
        bar.pack(fill="x", padx=px(12), pady=(0, px(12)))
        ttk.Button(bar, text="全选", command=self.on_select_all).pack(side="left")
        ttk.Button(bar, text="清空", command=self.on_clear).pack(side="left", padx=px(6))
        self.lbl_preview = ttk.Label(bar, text="", style="Muted.TLabel")
        self.lbl_preview.pack(side="left", padx=px(10))
        ttk.Button(bar, text="取消", command=self.on_cancel).pack(side="right")
        ttk.Button(bar, text="确定", style="Accent.TButton", command=self.on_ok).pack(
            side="right", padx=(0, px(8)))
        self.bind("<Return>", lambda e: self.on_ok())
        self.bind("<Escape>", lambda e: self.on_cancel())
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        for var, _v, _it in self._vars:
            var.trace_add("write", lambda *a: self._update_preview())
        if self.var_extra is not None:
            self.var_extra.trace_add("write", lambda *a: self._update_preview())
        if all_init:
            self._toggle_all()
        self._update_preview()

    def _on_wheel(self, e):
        try:
            self.canvas.yview_scroll(int(-e.delta / 120), "units")
        except Exception:
            pass

    def _toggle_all(self):
        on = bool(self.var_all.get())
        for cb in self._cbs:
            try:
                cb.configure(state="disabled" if on else "normal")
            except Exception:
                pass
        self._update_preview()

    def _collect(self):
        if self.var_all.get():
            return -1
        val = 0
        for var, bit, _it in self._vars:
            if var.get():
                val |= bit
        if self.var_extra is not None and self.var_extra.get():
            val |= self._extra_bits
        return val

    def _update_preview(self):
        if self.var_all.get():
            self.lbl_preview.configure(text="当前值 = -1（任意）")
            return
        val = self._collect()
        self.lbl_preview.configure(
            text="当前值 %d (0x%X)：%s" % (val, val & 0xFFFFFFFF,
                                         spell_enums.format_flags(self.items, val)))

    def on_select_all(self):
        if self.var_all.get():
            self.var_all.set(False)
            self._toggle_all()
        for var, _bit, _it in self._vars:
            var.set(True)
        if self.var_extra is not None:
            self.var_extra.set(True)

    def on_clear(self):
        if self.var_all.get():
            self.var_all.set(False)
            self._toggle_all()
        for var, _bit, _it in self._vars:
            var.set(False)
        if self.var_extra is not None:
            self.var_extra.set(False)

    def on_ok(self):
        self.result = self._collect()
        self._close()

    def on_cancel(self):
        self.result = None
        self._close()

    def _close(self):
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()


class SpellEditorDialog(tk.Toplevel):
    def __init__(self, app, sid, row, dbc, new_from=None):
        super().__init__(app)
        self.app = app
        self.sid = int(sid)
        self.row = row              # [159 个文本] 或 None；新建模式下是带新 Id 的模板副本
        self.dbc = dbc
        self.is_new = new_from is not None
        if self.is_new:
            self.template_sid, self.template_row = new_from
            # 仅用于读取模板 DBC 字段（说明/提示/名称等）作为初始值
            self.idx = dbc.find(self.template_sid)
            self.title("新建技能 %d（复制自模板 %d）— Spell.dbc / spell_template"
                       % (self.sid, self.template_sid))
        else:
            self.template_sid = None
            self.template_row = None
            self.idx = dbc.find(self.sid)
            self.title("编辑技能 %d — Spell.dbc / spell_template" % self.sid)
        self.items = []             # 每行控件记录

        self.theme = app.theme
        self.configure(bg=self.theme.c["bg"])
        self.theme.center_window(self, 980, 840, parent=app, min_w=840, min_h=620)
        self.transient(app)
        try:
            self.grab_set()
        except Exception:
            pass

        self._build_ui()
        self._populate()
        self.bind("<Control-s>", lambda e: self.on_save())
        self.bind("<Escape>", lambda e: self.on_close())
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------------- 界面骨架 ----------------
    def _build_ui(self):
        t = self.theme
        c = t.c
        px = t.px

        head_card = tk.Frame(self, bg=c["card"], highlightbackground=c["border"],
                             highlightthickness=1)
        head_card.pack(fill="x", padx=px(14), pady=(px(12), px(8)))
        head_in = tk.Frame(head_card, bg=c["card"])
        head_in.pack(fill="x", padx=px(14), pady=px(10))
        self.lbl_head = tk.Label(head_in, text="", bg=c["card"], fg=c["fg"],
                                 font=t.font_title, anchor="w", justify="left")
        self.lbl_head.pack(anchor="w")
        self.lbl_sub = tk.Label(head_in, text="", bg=c["card"], fg=c["muted"],
                                font=t.font_small, anchor="w", justify="left",
                                wraplength=px(900))
        self.lbl_sub.pack(anchor="w", pady=(px(3), 0))

        bar = ttk.Frame(self, style="Bar.TFrame")
        bar.pack(fill="x", padx=px(14), pady=(0, px(6)))
        ttk.Button(bar, text="保存（写 SQL + Spell.dbc）", style="Accent.TButton",
                   command=self.on_save).pack(side="left")
        self.btn_copy = ttk.Button(bar, text="复制为新技能…", command=self.on_copy_as_new)
        self.btn_copy.pack(side="left", padx=px(6))
        if self.is_new:
            self.btn_copy.configure(state="disabled")
        ttk.Button(bar, text="技能书页签…", command=self.on_open_sla).pack(
            side="left", padx=(0, px(6)))
        ttk.Button(bar, text="还原修改", command=self.on_reload).pack(side="left", padx=px(6))
        ttk.Button(bar, text="重新加载", command=self.on_reload_disk).pack(side="left")
        ttk.Button(bar, text="关闭", command=self.on_close).pack(side="left", padx=px(6))
        self.lbl_status = ttk.Label(bar, text="", style="Status.TLabel")
        self.lbl_status.pack(side="right")
        self.lbl_hint = ttk.Label(bar, text="", style="Muted.TLabel")
        self.lbl_hint.pack(side="left", padx=px(8))

        desc_card = tk.Frame(self, bg=c["accent_soft"], highlightbackground=c["border"],
                             highlightthickness=1)
        desc_card.pack(fill="x", padx=px(14), pady=(0, px(6)))
        self.lbl_desc = tk.Label(desc_card, text=_DESC_HINT, bg=c["accent_soft"],
                                 fg=c["accent_soft_fg"], font=t.font_small, anchor="w",
                                 justify="left", wraplength=px(900))
        self.lbl_desc.pack(fill="x", padx=px(10), pady=px(6))
        desc_card.bind("<Configure>",
                       lambda e: self.lbl_desc.configure(wraplength=max(px(200), e.width - px(22))))

        wrap = ttk.Frame(self, style="Bar.TFrame")
        wrap.pack(fill="both", expand=True, padx=px(14), pady=(0, px(12)))
        self.canvas = tk.Canvas(wrap, highlightthickness=0, bg=c["bg"])
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=c["card"], highlightbackground=c["border"],
                              highlightthickness=1)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.bind("<MouseWheel>", self._on_wheel)

    def _on_inner_configure(self, _e=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, e):
        self.canvas.itemconfigure(self._win, width=e.width)

    def _on_wheel(self, e):
        try:
            self.canvas.yview_scroll(int(-e.delta / 120), "units")
        except Exception:
            pass

    def _bind_combo_wheel(self, widget):
        """滚轮落在只读下拉框上时只滚动外层页面，不改变下拉选中值（防误改枚举）。"""
        def _on_wheel(event):
            self._on_wheel(event)
            return "break"

        widget.bind("<MouseWheel>", _on_wheel)

    def _bind_percent(self, widget, is_text):
        """自己插入 %（半角/全角）：部分输入法下 Tk 默认插入会让光标左移。"""
        def _on_key(event):
            ch = event.char
            if ch not in ("%", "％"):
                return None
            try:
                if is_text:
                    if widget.tag_ranges("sel"):
                        widget.delete("sel.first", "sel.last")
                elif widget.select_present():
                    widget.delete("sel.first", "sel.last")
            except Exception:
                pass
            widget.insert("insert", ch)
            return "break"

        widget.bind("<KeyPress>", _on_key, add="+")

    # ---------------- 枚举下拉 / 位标志选择 ----------------
    def _set_desc(self, text):
        try:
            self.lbl_desc.configure(text=text)
        except Exception:
            pass

    def _on_combo_selected(self, rec):
        w = rec["widget"]
        it = rec.get("text_to_item", {}).get(w.get())
        if it is not None:
            rec["enum_value"] = it[0]
        self._show_enum_desc(rec)

    def _show_enum_desc(self, rec):
        spec = rec.get("enum_spec")
        if not spec:
            return
        item = rec["item"]
        val = rec.get("enum_value")
        it = None
        for cand in rec.get("options", []):
            if cand[0] == val:
                it = cand
                break
        if it is None:
            self._set_desc("%s — %s：值 %s（未知枚举值）" % (spec["title"], item["label"], val))
            return
        txt = "%s — %s：选中 %s" % (spec["title"], item["label"], spell_enums.option_text(it))
        if it[3]:
            txt += " — " + it[3]
        if spec.get("note"):
            txt += "\n说明：" + spec["note"]
        self._set_desc(txt)

    def _flag_items_for(self, rec):
        spec = rec["enum_spec"]
        if spec.get("dynamic") == "subclass":
            cls_val = self._current_col_value("EquippedItemClass")
            r = spell_enums.subclass_flags(cls_val)
            if r is None:
                return spec["items"]
            return r[1]
        return spec["items"]

    def _show_flag_desc(self, rec):
        spec = rec.get("enum_spec")
        if not spec:
            return
        item = rec["item"]
        text = rec["get"]()
        try:
            v = core._parse_int_text(text, item["label"])
        except ValueError:
            self._set_desc("%s — %s：当前输入不是整数（%r）" % (spec["title"], item["label"], text))
            return
        items = self._flag_items_for(rec)
        summary = spell_enums.format_flags(items, v)
        txt = "%s — %s：当前值 %s (0x%X) → %s" % (
            spec["title"], item["label"], text.strip(), spell_enums.norm32(v), summary)
        if spec.get("note"):
            txt += "\n说明：" + spec["note"]
        self._set_desc(txt)

    def _current_col_value(self, col_name):
        low = col_name.lower()
        for rec in self.items:
            it = rec["item"]
            col = it.get("col")
            if col is not None and 0 <= col < len(core.COL_NAMES) and \
                    core.COL_NAMES[col].lower() == low:
                try:
                    return core.parse_editor_value(it, rec["get"]())
                except Exception:
                    return None
        return None

    def _open_flag_picker(self, rec):
        spec = rec["enum_spec"]
        item = rec["item"]
        try:
            cur = core.parse_editor_value(item, rec["get"]())
        except ValueError:
            messagebox.showwarning("当前值不是整数",
                                   "请先把「%s」改成整数再打开选择器。" % item["label"],
                                   parent=self)
            return
        flags_items = spec["items"]
        note = spec.get("note", "")
        if spec.get("dynamic") == "subclass":
            cls_val = self._current_col_value("EquippedItemClass")
            r = spell_enums.subclass_flags(cls_val)
            if r is None:
                messagebox.showinfo(
                    "请先选择装备类型",
                    "「装备子类掩码」的子类列表取决于「装备类型 · EquippedItemClass」。\n"
                    "当前 EquippedItemClass = %s，没有对应的子类枚举。\n\n"
                    "请先把它设为：武器(2) / 护甲(4) / 弹药(6) / 商品(7) / 箭袋(11) / 杂项(15)。"
                    % (cls_val if cls_val is not None else "未读取到"), parent=self)
                return
            note, flags_items = r
        dlg = FlagPickerDialog(self, "选择位标志 — " + item["label"], spec, cur,
                               flags_items=flags_items, note=note,
                               allow_all=bool(spec.get("allow_all")))
        self.wait_window(dlg)
        if dlg.result is not None:
            rec["set"](str(dlg.result))
            self._show_flag_desc(rec)

    # ---------------- 数据 → 表单 ----------------
    def _summary(self):
        zh = en = ""
        if self.idx >= 0:
            zh = self.dbc.get_string(self.idx, 124)
            en = self.dbc.get_string(self.idx, 120)
        if self.row is not None:
            if not zh:
                zh = self.row[123]
            if not en:
                en = self.row[119]
        if not zh:
            zh = en
        parts = ["ID %d" % self.sid]
        if zh:
            parts.append(zh)
        if en and en != zh:
            parts.append(en)
        return " · ".join(parts)

    def _template_label(self):
        zh = ""
        if self.idx >= 0:
            zh = self.dbc.get_string(self.idx, 124)
        en = ""
        if self.template_row is not None:
            en = self.template_row[119]
        elif self.row is not None:
            en = self.row[119]
        parts = [x for x in (zh, en) if x]
        return " / ".join(parts)

    def _populate(self):
        try:
            pos = self.canvas.yview()[0]
        except Exception:
            pos = 0.0
        for child in self.inner.winfo_children():
            child.destroy()
        self.items = []
        self._set_desc(_DESC_HINT)

        has_row = self.row is not None
        has_dbc = self.idx >= 0
        if self.is_new:
            tpl = self._template_label()
            self.lbl_head.configure(text="新建技能 ID %d（模板 %d%s）" % (
                self.sid, self.template_sid, (" · " + tpl) if tpl else ""))
            self.lbl_sub.configure(text=(
                "SQL spell_template：保存时 INSERT 新行（复制自 Id=%d）    Spell.dbc：保存时新建记录（整条复制模板）\n"
                "共享字段同时写 SQL 与 DBC；标「仅 DBC」的只写 Spell.dbc；标「仅 SQL」的只写数据库。"
                % self.template_sid))
        else:
            self.lbl_head.configure(text=self._summary())
            self.lbl_sub.configure(text=(
                "SQL spell_template：%s    Spell.dbc：%s\n"
                "共享字段同时写 SQL 与 DBC；标「仅 DBC」的只写 Spell.dbc；标「仅 SQL」的只写数据库。"
                % ("有（Id=%d）" % self.sid if has_row else "无此行",
                   "有（记录索引 %d）" % self.idx if has_dbc else "无此记录（保存时自动新建）")))
        self.lbl_hint.configure(
            text="保存后自动打包 MPQ（主界面已勾选）" if self.app.var_autopack.get()
            else "保存后不自动打包（可在主界面勾选或点「仅重新打包 MPQ」）")

        t = self.theme
        c = t.c
        px = t.px
        inner = self.inner
        inner.columnconfigure(0, minsize=px(340))
        inner.columnconfigure(1, weight=1)
        inner.columnconfigure(2, minsize=px(200))

        entry_kw = dict(font=t.font, bg=c["card"], fg=c["fg"], relief="flat",
                        highlightthickness=1, highlightbackground=c["border"],
                        highlightcolor=c["accent"], insertbackground=c["fg"],
                        disabledbackground="#f3f4f6", disabledforeground=c["muted"],
                        readonlybackground="#f3f4f6")

        r = 0
        for title, items in core.EDITOR_SECTIONS:
            hdr = tk.Label(inner, text=title, anchor="w", bg=c["accent_soft"],
                           fg=c["accent_soft_fg"], font=t.font_bold,
                           padx=px(8), pady=px(4))
            hdr.grid(row=r, column=0, columnspan=3, sticky="ew", padx=(px(8), px(8)),
                     pady=(px(10), px(3)))
            r += 1
            for item in items:
                text, note, mismatch = core.editor_item_initial(
                    item, self.dbc, self.idx, self.row, copy_mode=self.is_new)
                raw = text
                try:
                    initial = core.parse_editor_value(item, text)
                except ValueError:
                    initial = None

                lbl = tk.Label(inner, text=item["label"], anchor="w", justify="left",
                               bg=c["card"], fg=c["fg"], font=t.font, width=38)
                lbl.grid(row=r, column=0, sticky="w", padx=(px(12), px(6)), pady=px(2))

                rec = {"item": item, "raw": raw, "initial": initial, "note": note,
                       "mismatch": mismatch, "widget": None,
                       "get": None, "set": None, "enum_spec": None, "enum_value": None}

                enum_id = item.get("enum")
                spec = spell_enums.ENUMS.get(enum_id) if enum_id else None
                grid_w = None
                if item["kind"] == "id":
                    w = tk.Entry(inner, **entry_kw)
                    w.insert(0, text)
                    w.configure(state="readonly")
                    rec["get"] = w.get
                    rec["set"] = lambda val, widget=w: None
                    grid_w = w
                elif _is_long_text_item(item):
                    w = tk.Text(inner, height=3, wrap="word", font=t.font, bg=c["card"],
                                fg=c["fg"], relief="flat", highlightthickness=1,
                                highlightbackground=c["border"], highlightcolor=c["accent"],
                                insertbackground=c["fg"], undo=True, padx=px(6), pady=px(4),
                                selectbackground=c["select"], selectforeground=c["fg"])
                    w.insert("1.0", text.replace("\r\n", "\n").replace("\r", "\n"))
                    crlf = "\r\n" in text

                    def _text_get(widget=w, crlf=crlf):
                        tval = widget.get("1.0", "end-1c")
                        return tval.replace("\n", "\r\n") if crlf else tval

                    def _text_set(val, widget=w):
                        widget.delete("1.0", "end")
                        widget.insert("1.0", str(val).replace("\r\n", "\n").replace("\r", "\n"))

                    rec["get"] = _text_get
                    rec["set"] = _text_set
                    w.bind("<MouseWheel>", lambda e: self._on_wheel(e))
                    self._bind_percent(w, True)
                    grid_w = w
                elif spec is not None and spec["kind"] == "single":
                    # 单值枚举：只读下拉，显示「值 · 中文名 (C++ 名)」
                    cur_int = initial if isinstance(initial, int) else None
                    options = list(spec["items"])
                    matched = None
                    if cur_int is not None:
                        matched = spell_enums.match_single(enum_id, cur_int)
                    if matched is None:
                        matched = (cur_int if cur_int is not None else 0, "UNKNOWN",
                                   "未知值（保留原值）", "不在 CMaNGOS 1.12 枚举表中")
                        options = [matched] + options
                    display_list = [spell_enums.option_text(it) for it in options]
                    text_to_item = {spell_enums.option_text(it): it for it in options}
                    w = ttk.Combobox(inner, state="readonly", values=display_list, font=t.font,
                                     style=("Warn.TCombobox" if mismatch else "TCombobox"))
                    w.set(spell_enums.option_text(matched))
                    rec["enum_spec"] = spec
                    rec["enum_value"] = matched[0]
                    rec["initial"] = matched[0]
                    rec["options"] = options
                    rec["text_to_item"] = text_to_item

                    def _combo_get(r=rec):
                        return str(r["enum_value"])

                    def _combo_set(val, widget=w, r=rec, eid=enum_id):
                        try:
                            iv = int(str(val))
                        except ValueError:
                            iv = None
                        it = spell_enums.match_single(eid, iv) if iv is not None else None
                        if it is None:
                            it = (val, "UNKNOWN", "未知值（保留原值）", "不在 CMaNGOS 1.12 枚举表中")
                            disp = spell_enums.option_text(it)
                            widget.configure(values=[disp] + list(widget.cget("values")))
                            widget.set(disp)
                            r["text_to_item"][disp] = it
                            r["options"] = [it] + r["options"]
                        else:
                            widget.set(spell_enums.option_text(it))
                        r["enum_value"] = it[0]

                    rec["get"] = _combo_get
                    rec["set"] = _combo_set
                    w.bind("<<ComboboxSelected>>", lambda e, r=rec: self._on_combo_selected(r))
                    w.bind("<FocusIn>", lambda e, r=rec: self._show_enum_desc(r))
                    self._bind_combo_wheel(w)
                    grid_w = w
                elif spec is not None and spec["kind"] == "flags":
                    # 位掩码：数字输入框 + 「选择…」勾选弹窗
                    cell = tk.Frame(inner, bg=c["card"])
                    w = tk.Entry(cell, **entry_kw)
                    w.insert(0, text)
                    disabled = (item["kind"] == "db" and not has_row)
                    if mismatch:
                        w.configure(bg=c["warn_bg"], highlightbackground="#e6c36a")
                    if disabled:
                        w.configure(state="disabled")
                    w.pack(side="left", fill="x", expand=True)
                    btn = ttk.Button(cell, text="选择…",
                                     command=lambda r=rec: self._open_flag_picker(r))
                    if disabled:
                        btn.configure(state="disabled")
                    btn.pack(side="left", padx=(px(4), 0))

                    def _flags_get(widget=w):
                        return widget.get()

                    def _flags_set(val, widget=w, dis=disabled):
                        if dis:
                            return
                        widget.delete(0, "end")
                        widget.insert(0, str(val))

                    rec["get"] = _flags_get
                    rec["set"] = _flags_set
                    rec["enum_spec"] = spec
                    rec["cell"] = cell
                    rec["btn"] = btn
                    if not disabled:
                        self._bind_percent(w, False)
                        w.bind("<FocusIn>", lambda e, r=rec: self._show_flag_desc(r))
                        w.bind("<KeyRelease>", lambda e, r=rec: self._show_flag_desc(r))
                    grid_w = cell
                else:
                    w = tk.Entry(inner, **entry_kw)
                    w.insert(0, text)
                    disabled = (item["kind"] == "db" and not has_row)
                    if mismatch:
                        w.configure(bg=c["warn_bg"], highlightbackground="#e6c36a")
                    if disabled:
                        w.configure(state="disabled")

                    def _entry_get(widget=w):
                        return widget.get()

                    def _entry_set(val, widget=w, dis=disabled):
                        if dis:
                            return
                        widget.delete(0, "end")
                        widget.insert(0, str(val))

                    rec["get"] = _entry_get
                    rec["set"] = _entry_set
                    if not disabled:
                        self._bind_percent(w, False)
                    grid_w = w

                if isinstance(grid_w, ttk.Combobox):
                    grid_w.grid(row=r, column=1, sticky="ew", padx=px(6), pady=px(2))
                elif grid_w is not w:
                    grid_w.grid(row=r, column=1, sticky="ew", padx=px(6), pady=px(2))
                else:
                    grid_w.grid(row=r, column=1, sticky="ew", padx=px(6), pady=px(2),
                                ipady=px(2))
                rec["widget"] = w

                color = c["muted"]
                if mismatch:
                    color = c["warn"]
                elif note.startswith("DBC 中无此记录") or note.startswith("SQL 中无此行（仅写"):
                    color = c["accent"]
                nl = tk.Label(inner, text=note, anchor="w", justify="left", font=t.font_small,
                              bg=c["card"], fg=color)
                nl.grid(row=r, column=2, sticky="w", padx=(px(6), px(10)), pady=px(2))
                rec["note_lbl"] = nl
                self.items.append(rec)
                r += 1

        self.update_idletasks()
        self._on_inner_configure()
        try:
            self.canvas.yview_moveto(pos)
        except Exception:
            pass

    # ---------------- 收集修改 ----------------
    def _gather(self):
        """返回 (changed_labels, db_changes, dbc_changes, first_error)"""
        db_changes = {}
        dbc_changes = {}
        changed = []
        first_error = None
        for rec in self.items:
            item = rec["item"]
            text = rec["get"]()
            try:
                val = core.parse_editor_value(item, text)
            except ValueError as exc:
                if text == rec["raw"]:
                    continue
                if first_error is None:
                    first_error = (str(exc), rec)
                continue
            if val == rec["initial"]:
                continue
            kind = item["kind"]
            if kind == "id":
                continue
            changed.append(item["label"])
            if kind in ("shared", "shared_str"):
                db_changes[item["col"]] = val
                dbc_changes[item["field"]] = val
            elif kind == "shared64":
                db_changes[item["col"]] = val
                dbc_changes[161] = val & 0xFFFFFFFF
                dbc_changes[162] = (val >> 32) & 0xFFFFFFFF
            elif kind == "dbc":
                dbc_changes[item["field"]] = val
            elif kind == "db":
                db_changes[item["col"]] = val
        return changed, db_changes, dbc_changes, first_error

    def _focus_rec(self, rec):
        w = rec.get("widget")
        if w is None:
            return
        try:
            w.focus_set()
            self.canvas.yview_moveto(0)
            self.update_idletasks()
            y = w.winfo_rooty() - self.inner.winfo_rooty()
            total = max(1, self.inner.winfo_height())
            self.canvas.yview_moveto(max(0.0, min(1.0, y / float(total) - 0.15)))
        except Exception:
            pass

    # ---------------- 保存 ----------------
    def on_save(self):
        changed, db_changes, dbc_changes, err = self._gather()
        if err is not None:
            msg, rec = err
            messagebox.showerror("输入有误", msg, parent=self)
            self._focus_rec(rec)
            return
        if not changed and not self.is_new:
            messagebox.showinfo("没有修改", "没有检测到任何字段改动。", parent=self)
            return

        app = self.app
        if self.is_new:
            lines = ["将基于模板 ID %d 新建技能 ID %d：" % (self.template_sid, self.sid)]
            if changed:
                for lbl in changed[:12]:
                    lines.append("  · " + lbl)
                if len(changed) > 12:
                    lines.append("  · … 还有 %d 个" % (len(changed) - 12))
            else:
                lines.append("  · （未改动任何字段，按模板原样复制）")
            lines.append("")
            lines.append("SQL spell_template：INSERT 新行（%d 个字段改动）" % len(db_changes))
            lines.append("Spell.dbc：新建记录（整条复制模板 + %d 个字段改动）" % len(dbc_changes))
        else:
            lines = ["共修改 %d 个字段：" % len(changed)]
            for lbl in changed[:12]:
                lines.append("  · " + lbl)
            if len(changed) > 12:
                lines.append("  · … 还有 %d 个" % (len(changed) - 12))
            lines.append("")
            lines.append("写入 SQL spell_template：%d 列%s" % (
                len(db_changes), "" if self.row is not None else "（SQL 中无此行，跳过）"))
            lines.append("写入 Spell.dbc：%d 个字段%s" % (
                len(dbc_changes), "（DBC 中无此记录，将自动新建）" if self.idx < 0 else ""))
        if app.var_backup.get():
            lines.append("保存前会备份 Spell.dbc。")
        if app.var_autopack.get():
            lines.append("保存后会自动打包 MPQ。")
        lines.append("确定保存吗？")
        if not messagebox.askyesno("确认保存", "\n".join(lines), parent=self):
            return

        try:
            if self.is_new:
                self._do_save_new(db_changes, dbc_changes, len(changed))
            else:
                self._do_save(db_changes, dbc_changes, len(changed))
        except Exception as exc:
            app.log("[编辑器] 保存失败：%s" % exc)
            app.log(traceback.format_exc())
            self.lbl_status.configure(text="保存失败", foreground=self.theme.c["danger"])
            messagebox.showerror("保存失败", str(exc), parent=self)

    def _do_save(self, db_changes, dbc_changes, n_changed):
        app = self.app
        self.lbl_status.configure(text="保存中...", foreground=self.theme.c["warn"])
        self.update_idletasks()

        client_dir, dbc_path = app._client_dir()
        args = app._db_args()

        if app.var_backup.get():
            bak = app._backup_dbc(client_dir, dbc_path)
            app.log("[编辑器] 已备份 Spell.dbc -> %s" % bak)

        # 1. SQL
        db_written = False
        if db_changes and self.row is not None:
            affected = core.update_db_row(
                args["host"], args["port"], args["user"], args["password"],
                args["database"], self.sid, db_changes)
            app.log("[编辑器] SQL spell_template Id=%d 更新 %d 列（影响 %d 行）"
                    % (self.sid, len(db_changes), affected))
            if affected <= 0:
                raise ValueError("SQL UPDATE 没有影响任何行（Id=%d 可能已被删除）" % self.sid)
            db_written = True
        elif db_changes:
            app.log("[编辑器] SQL 中没有 Id=%d 的行，跳过 SQL 写入" % self.sid)

        # 2. 重新取行（新建 DBC 记录要用更新后的名字）
        row_after = None
        if self.row is not None:
            row_after = core.fetch_row_from_db(
                args["host"], args["port"], args["user"], args["password"],
                args["database"], self.sid)

        # 3. DBC
        dbc = core.SpellDbc(dbc_path)
        idx = dbc.find(self.sid)
        created = False
        if idx < 0:
            if row_after is None:
                raise ValueError("Spell.dbc 中没有该技能，spell_template 里也没有这一行，无法新建")
            zh_name = (row_after[123] or "").strip() or None
            en_name = (row_after[119] or "").strip() or None
            idx = dbc.add_record_from_row(row_after, zh_name=zh_name, en_name=en_name)
            created = True
            app.log("[编辑器] Spell.dbc 中新建记录 Id=%d（索引 %d）" % (self.sid, idx))
        if dbc_changes:
            core.apply_dbc_changes(dbc, idx, dbc_changes)
        dbc_written = created or bool(dbc_changes)
        if dbc_written:
            dbc.save()
            app.log("[编辑器] Spell.dbc Id=%d 写入 %d 个字段（records=%d）"
                    % (self.sid, len(dbc_changes), dbc.records))

        # 4. 打包
        packed = False
        if dbc_written and app.var_autopack.get():
            app._pack(client_dir, check_ids=[self.sid] if created else ())
            packed = True

        sftp_note = ""
        if dbc_written and bool(app.var_sftp_enabled.get()) and bool(app.var_sftp_auto_push.get()):
            sftp_note = app.auto_push_sftp(["Spell.dbc"])

        # 5. 刷新主界面 + 本窗口
        app.on_editor_saved(self.sid)
        self.row = row_after
        self.dbc = core.SpellDbc(dbc_path)
        self.idx = self.dbc.find(self.sid)
        self._populate()
        self.lbl_status.configure(text="已保存", foreground=self.theme.c["success"])
        app.log("[编辑器] Id=%d 保存完成：%d 个字段（SQL %s，DBC %s）"
                % (self.sid, n_changed, "已写" if db_written else "未写",
                   "已写" if dbc_written else "未写"))

        tips = []
        if db_written:
            tips.append("SQL 改动需重启 mangos-worldd 后生效。")
        if dbc_written and not packed:
            tips.append("Spell.dbc 已改但尚未打包：回主界面点「仅重新打包 MPQ」（或勾选自动打包后再保存）。")
        if packed:
            tips.append("已重新打包 MPQ。")
        if not dbc_written and not packed:
            tips.append("只改了数据库字段，无需打包 MPQ。")
        if sftp_note:
            tips.append(sftp_note)
        messagebox.showinfo("保存成功", "已保存 %d 个字段。\n%s" % (n_changed, "\n".join(tips)),
                            parent=self)

    # ---------------- 技能书页签（SkillLineAbility.dbc） ----------------
    def on_open_sla(self):
        """打开 SkillLineAbility.dbc 编辑器，自动按当前法术 ID 筛选。"""
        try:
            self.app.open_sla_dialog(self.sid)
        except Exception as exc:
            messagebox.showerror("打开 SkillLineAbility 编辑器失败", str(exc), parent=self)

    # ---------------- 复制为新技能 ----------------
    def on_copy_as_new(self):
        if self.is_new:
            return
        if self.row is None:
            messagebox.showerror("无法复制", "当前技能在 spell_template 里没有 SQL 行，无法复制。", parent=self)
            return
        if not self._confirm_discard():
            return
        new_id = ask_new_spell_id(self, self.app, self.sid)
        if new_id is None:
            return
        tpl_sid = self.sid
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()
        self.app.open_copy_spell(tpl_sid, new_id=new_id)

    def _do_save_new(self, db_changes, dbc_changes, n_changed):
        app = self.app
        tpl_sid = self.template_sid
        self.lbl_status.configure(text="新建中...", foreground=self.theme.c["warn"])
        self.update_idletasks()

        client_dir, dbc_path = app._client_dir()
        args = app._db_args()

        if app.var_backup.get():
            bak = app._backup_dbc(client_dir, dbc_path)
            app.log("[编辑器] 已备份 Spell.dbc -> %s" % bak)

        # 1. SQL INSERT（先写库：唯一键冲突会在这里失败，不会动到 DBC）
        core.insert_db_row(args["host"], args["port"], args["user"], args["password"],
                           args["database"], self.row, db_changes)
        row_after = core.fetch_row_from_db(
            args["host"], args["port"], args["user"], args["password"],
            args["database"], self.sid)
        app.log("[编辑器] SQL spell_template 新建 Id=%d（复制自模板 %d，%d 个字段改动）"
                % (self.sid, tpl_sid, len(db_changes)))

        # 2. DBC 新建记录：整条复制模板记录（含说明/提示/语言标志），共享数值再以 SQL 新行为准
        dbc = core.SpellDbc(dbc_path)
        if dbc.find(self.sid) >= 0:
            raise ValueError("Spell.dbc 里已经存在 Id=%d（SQL 已插入新行，请检查后手动处理）" % self.sid)
        tpl_idx = dbc.find(tpl_sid)
        if tpl_idx >= 0:
            idx = dbc.copy_record(tpl_idx, self.sid)
            app.log("[编辑器] Spell.dbc 复制记录 %d -> 新 Id=%d（索引 %d）" % (tpl_sid, self.sid, idx))
        else:
            zh_name = (row_after[123] or "").strip() or None
            en_name = (row_after[119] or "").strip() or None
            idx = dbc.add_record_from_row(row_after, zh_name=zh_name, en_name=en_name)
            app.log("[编辑器] Spell.dbc 中模板 %d 不存在，按 SQL 行新建 Id=%d（索引 %d）"
                    % (tpl_sid, self.sid, idx))
        core.apply_sync(dbc, {self.sid: row_after}, only_id=self.sid)
        if dbc_changes:
            core.apply_dbc_changes(dbc, idx, dbc_changes)
        dbc.save()
        app.log("[编辑器] Spell.dbc 新建 Id=%d 完成（records=%d）" % (self.sid, dbc.records))

        # 3. 打包
        packed = False
        if app.var_autopack.get():
            app._pack(client_dir, check_ids=[self.sid])
            packed = True

        sftp_note = ""
        if bool(app.var_sftp_enabled.get()) and bool(app.var_sftp_auto_push.get()):
            sftp_note = app.auto_push_sftp(["Spell.dbc"])

        # 4. 刷新主界面，并把本窗口切换成普通编辑模式（之后再保存就是 UPDATE）
        app.on_editor_saved(self.sid)
        self.is_new = False
        self.template_sid = None
        self.template_row = None
        self.row = row_after
        self.dbc = core.SpellDbc(dbc_path)
        self.idx = self.dbc.find(self.sid)
        self.title("编辑技能 %d — Spell.dbc / spell_template" % self.sid)
        self.btn_copy.configure(state="normal")
        self._populate()
        self.lbl_status.configure(text="已新建", foreground=self.theme.c["success"])
        app.log("[编辑器] Id=%d 新建完成：%d 个字段改动（SQL 已插入，DBC 已新建）"
                % (self.sid, n_changed))
        tips = ["SQL 已插入新行，需重启 mangos-worldd 后生效。"]
        if packed:
            tips.append("已重新打包 MPQ。")
        else:
            tips.append("Spell.dbc 已新建但尚未打包：回主界面点「仅重新打包 MPQ」。")
        if sftp_note:
            tips.append(sftp_note)
        messagebox.showinfo("新建成功", "已新建技能 ID %d（模板 %d）。\n%s"
                            % (self.sid, tpl_sid, "\n".join(tips)), parent=self)

    # ---------------- 还原 / 重载 / 关闭 ----------------
    def _confirm_discard(self):
        changed, _db, _dbc, err = self._gather()
        if changed or err is not None:
            return messagebox.askyesno("未保存", "有未保存的修改，确定放弃吗？", parent=self)
        return True

    def on_reload(self):
        if not self._confirm_discard():
            return
        self._populate()
        self.lbl_status.configure(text="已还原", foreground=self.theme.c["muted"])

    def on_reload_disk(self):
        if not self._confirm_discard():
            return
        try:
            app = self.app
            args = app._db_args()
            self.row = core.fetch_row_from_db(
                args["host"], args["port"], args["user"], args["password"],
                args["database"], self.sid)
            _cdir, dbc_path = app._client_dir()
            self.dbc = core.SpellDbc(dbc_path)
            self.idx = self.dbc.find(self.sid)
            self._populate()
            self.lbl_status.configure(text="已重新加载", foreground=self.theme.c["muted"])
        except Exception as exc:
            messagebox.showerror("重新加载失败", str(exc), parent=self)

    def on_close(self):
        if not self._confirm_discard():
            return
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()


class _NewIdDialog(tk.Toplevel):
    """输入新技能 ID 的小弹窗，确认时校验 SQL 与 Spell.dbc 里都不存在该 ID。"""

    def __init__(self, parent, app, template_sid):
        super().__init__(parent)
        self.app = app
        self.template_sid = template_sid
        self.result = None
        self.theme = app.theme
        t = self.theme
        c = t.c
        px = t.px
        self.title("复制为新技能（模板 ID %d）" % template_sid)
        self.resizable(False, False)
        self.configure(bg=c["bg"])
        self.transient(parent)
        try:
            self.grab_set()
        except Exception:
            pass

        card = tk.Frame(self, bg=c["card"], highlightbackground=c["border"], highlightthickness=1)
        card.pack(fill="both", expand=True, padx=px(14), pady=px(14))
        frm = tk.Frame(card, bg=c["card"])
        frm.pack(fill="both", expand=True, padx=px(18), pady=px(16))
        tk.Label(frm, text="以技能 ID %d 为模板，新建技能 ID：" % template_sid,
                 bg=c["card"], fg=c["fg"], font=t.font_section).grid(
            row=0, column=0, columnspan=2, sticky="w")
        tk.Label(frm, text="新技能 ID 必须唯一：SQL spell_template 和 Spell.dbc 里都不能已有该 ID。",
                 bg=c["card"], fg=c["muted"], font=t.font_small).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(px(4), px(8)))
        self.var_id = tk.StringVar()
        ent = tk.Entry(frm, textvariable=self.var_id, width=26, font=t.font, bg=c["card"],
                       fg=c["fg"], relief="flat", highlightthickness=1,
                       highlightbackground=c["border"], highlightcolor=c["accent"],
                       insertbackground=c["fg"])
        ent.grid(row=2, column=0, sticky="w", ipady=px(5))
        ent.focus_set()
        tk.Label(frm, text="建议用较大的 ID（如 50001 起），避免和官方技能冲突；保存前还能继续改各字段。",
                 bg=c["card"], fg=c["muted"], font=t.font_small).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(px(8), 0))
        self.lbl_err = tk.Label(frm, text="", bg=c["card"], fg=c["danger"], font=t.font_small,
                                anchor="w", justify="left")
        self.lbl_err.grid(row=4, column=0, columnspan=2, sticky="w", pady=(px(6), 0))
        btns = tk.Frame(frm, bg=c["card"])
        btns.grid(row=5, column=0, columnspan=2, sticky="e", pady=(px(14), 0))
        ttk.Button(btns, text="确定", style="Accent.TButton", command=self.on_ok).pack(
            side="left", padx=(0, px(8)))
        ttk.Button(btns, text="取消", command=self.on_cancel).pack(side="left")
        self.bind("<Return>", lambda e: self.on_ok())
        self.bind("<Escape>", lambda e: self.on_cancel())
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)

        self.update_idletasks()
        try:
            px_, py_ = parent.winfo_rootx(), parent.winfo_rooty()
            pw, ph = parent.winfo_width(), parent.winfo_height()
            w, h = self.winfo_reqwidth(), self.winfo_reqheight()
            self.geometry("+%d+%d" % (px_ + max(0, (pw - w) // 2), py_ + max(0, (ph - h) // 2)))
        except Exception:
            pass

    def on_ok(self):
        s = self.var_id.get().strip()
        if not s:
            self.lbl_err.configure(text="请输入新技能 ID")
            return
        try:
            nid = core._parse_int_text(s, "新技能 ID")
        except ValueError as exc:
            self.lbl_err.configure(text=str(exc))
            return
        if nid <= 0 or nid > 0x7FFFFFFF:
            self.lbl_err.configure(text="ID 需在 1 ~ 2147483647 之间")
            return
        try:
            app = self.app
            args = app._db_args()
            if core.fetch_row_from_db(args["host"], args["port"], args["user"],
                                      args["password"], args["database"], nid) is not None:
                self.lbl_err.configure(text="SQL spell_template 里已存在 ID %d，请换一个" % nid)
                return
            _cdir, dbc_path = app._client_dir()
            dbc = core.SpellDbc(dbc_path)
            if dbc.find(nid) >= 0:
                self.lbl_err.configure(text="Spell.dbc 里已存在 ID %d，请换一个" % nid)
                return
        except Exception as exc:
            self.lbl_err.configure(text="校验失败：%s" % exc)
            return
        self.result = nid
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()

    def on_cancel(self):
        self.result = None
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()


def ask_new_spell_id(parent, app, template_sid):
    dlg = _NewIdDialog(parent, app, template_sid)
    parent.wait_window(dlg)
    return dlg.result
