# -*- coding: utf-8 -*-
r"""skill_line_ability.py —— SkillLineAbility.dbc 编辑器（技能书页签 / 技能线归属，纯客户端 DBC，与 SQL 无关）

SkillLineAbility.dbc（1.12.1 / build 5875）：15 字段 × 60 字节，5072 条。
字段布局（对应 CMaNGOS `DBCfmt.h` 的 `SkillLineAbilityfmt = "niiiixxiiiiixxi"`）：
  0  id                 记录 ID（唯一）
  1  skillId            SkillLine.dbc 技能线 ID（圣骑士技能书页签：184 惩戒 / 267 防护 / 594 神圣）
  2  spellId            Spell.dbc 法术 ID
  3  racemask           种族限制（0 = 不限）
  4  classmask          职业限制（0 = 不限；圣骑士 = 2）
  5/6                   保留（始终 0）
  7  req_skill_value    需求技能值（商业技能用；职业技能通常为 1）
  8  forward_spellid    后续法术 ID（0 = 无）
  9  learnOnGetSkill    学习方式（0 不自动 / 1 学会专业技能 / 2 学会种族或职业）
  10 max_value          技能上限
  11 min_value          技能下限
  12/13                 保留（始终 0）
  14 reqtrainpoints     训练点数

客户端按本表把法术放进技能书页签；服务端 `IsSpellFitByClassAndRace()` 也读它做职业/训练师过滤。
本模块只读写客户端 DBC 文件，不访问 MySQL（spell_template 里没有对应表）。
"""
import os
import struct
import tkinter as tk
from tkinter import messagebox, ttk

import spell_dbc_core as core
import spell_enums
from editor_dialog import FlagPickerDialog

SLA_FIELDS = 15
SLA_RECSIZE = 60
SKILLLINE_FIELDS = 22
SKILLLINE_RECSIZE = 88

SLA_HIDDEN_FIELDS = (5, 6, 12, 13)

SLA_FIELD_LABELS = [
    "记录 ID (id)",
    "技能线 (skillId)",
    "法术 (spellId)",
    "种族限制 (racemask)",
    "职业限制 (classmask)",
    "保留字段 5",
    "保留字段 6",
    "需求技能值 (req_skill_value)",
    "后续法术 (forward_spellid)",
    "学习方式 (learnOnGetSkill)",
    "技能上限 (max_value)",
    "技能下限 (min_value)",
    "保留字段 12",
    "保留字段 13",
    "训练点数 (reqtrainpoints)",
]

SKILLLINE_CATEGORY_NAMES = {
    5: "分类 5",
    6: "武器技能",
    7: "职业（技能书页签）",
    8: "护甲",
    9: "次要技能",
    10: "语言",
    11: "专业",
    12: "通用",
}


# ============================================================================
# 小工具
# ============================================================================
def parse_u32(text, label):
    """解析 0~0xFFFFFFFF 的非负整数（支持 0x 十六进制）。"""
    s = str(text).strip()
    if not s:
        raise ValueError("「%s」不能为空" % label)
    try:
        v = int(s, 16) if s.lower().startswith("0x") else int(s, 10)
    except ValueError:
        raise ValueError("「%s」不是有效整数：%r" % (label, text))
    if v < 0 or v > 0xFFFFFFFF:
        raise ValueError("「%s」超出 32 位无符号范围：%s" % (label, text))
    return v


def _fmt_classmask(v):
    if (int(v) & 0xFFFFFFFF) == 0:
        return "不限"
    return spell_enums.format_flags(spell_enums.ENUMS["ClassMask"]["items"], v)


def _fmt_racemask(v):
    if (int(v) & 0xFFFFFFFF) == 0:
        return "不限"
    return spell_enums.format_flags(spell_enums.ENUMS["RaceMask"]["items"], v)


def _fmt_learn(v):
    it = spell_enums.match_single("AbilityLearnType", v)
    return it[2] if it else "未知(%s)" % v


def _short_category(sl):
    if not sl:
        return "未知"
    if sl["category"] == 7:
        return "职业页签"
    return sl["category_name"]


def skill_line_option(sl):
    """技能线下拉显示文本：184 · 惩戒（职业页签）。"""
    return "%d · %s（%s）" % (sl["id"], sl["name"], _short_category(sl))


def _block_combo_wheel(widget):
    """拦截只读下拉框上的滚轮：不让滚轮改变选中值（避免滚动页面时误改）。"""
    def _on_wheel(event):
        return "break"

    widget.bind("<MouseWheel>", _on_wheel)


# ============================================================================
# 数据模型：SkillLineAbility.dbc
# ============================================================================
class SkillLineAbilityDbc:
    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            head = f.read(20)
            if len(head) < 20:
                raise ValueError("文件太小，不是有效的 WDBC：%s" % path)
            magic, records, fields, recsize, strsize = struct.unpack("<4sIIII", head)
            if magic != b"WDBC":
                raise ValueError("不是 WDBC 文件: %r" % magic)
            if fields != SLA_FIELDS or recsize != SLA_RECSIZE:
                raise ValueError(
                    "SkillLineAbility.dbc 布局不匹配: fields=%d recsize=%d（只支持 1.12.1 的 15/60）"
                    % (fields, recsize))
            raw = f.read(records * recsize)
            if len(raw) < records * recsize:
                raise ValueError("文件被截断：记录区长度不足")
            self.records = records
            self.fields = fields
            self.recsize = recsize
            self.strsize = strsize
            self.rows = [list(struct.unpack_from("<%dI" % SLA_FIELDS, raw, i * recsize))
                         for i in range(records)]
            self.sblock = f.read(strsize)
        self._id_index = None

    def _index(self):
        if self._id_index is None:
            self._id_index = {}
            for i, r in enumerate(self.rows):
                self._id_index.setdefault(r[0], i)
        return self._id_index

    def find(self, row_id):
        """返回记录下标；找不到返回 -1（文件里 ID 不保证有序，用字典索引）。"""
        return self._index().get(int(row_id), -1)

    def next_id(self):
        return max((r[0] for r in self.rows), default=0) + 1

    def save(self, path=None):
        path = path or self.path
        out = bytearray()
        for r in self.rows:
            if len(r) != SLA_FIELDS:
                raise ValueError("内部错误：记录字段数不是 %d" % SLA_FIELDS)
            out.extend(struct.pack("<%dI" % SLA_FIELDS, *[int(v) & 0xFFFFFFFF for v in r]))
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(struct.pack("<4sIIII", b"WDBC", len(self.rows), SLA_FIELDS,
                                SLA_RECSIZE, len(self.sblock)))
            f.write(out)
            f.write(self.sblock)
        os.replace(tmp, path)
        self.records = len(self.rows)
        self._id_index = None


# ============================================================================
# 关联 DBC 读取：SkillLine.dbc / Spell.dbc
# ============================================================================
def load_skill_lines(dbc_dir):
    """读取 SkillLine.dbc → (按分类排序的列表, {id: 条目})。"""
    path = os.path.join(dbc_dir, "SkillLine.dbc")
    if not os.path.isfile(path):
        raise ValueError("找不到 %s\nSkillLineAbility 编辑器需要同目录的 SkillLine.dbc 显示技能线名称"
                         % path)
    with open(path, "rb") as f:
        head = f.read(20)
        if len(head) < 20:
            raise ValueError("SkillLine.dbc 文件太小")
        magic, records, fields, recsize, strsize = struct.unpack("<4sIIII", head)
        if magic != b"WDBC" or fields != SKILLLINE_FIELDS or recsize != SKILLLINE_RECSIZE:
            raise ValueError("SkillLine.dbc 布局不匹配: fields=%d recsize=%d（只支持 1.12.1 的 22/88）"
                             % (fields, recsize))
        raw = f.read(records * recsize)
        sb = f.read(strsize)

    def get_str(off):
        if off <= 0 or off >= len(sb):
            return ""
        end = sb.find(b"\x00", off)
        if end < 0:
            end = len(sb)
        return sb[off:end].decode("utf-8", "replace")

    ordered = []
    by_id = {}
    for i in range(records):
        r = struct.unpack_from("<%dI" % SKILLLINE_FIELDS, raw, i * recsize)
        sid, cat = r[0], r[1]
        en = get_str(r[3])
        zh = get_str(r[7])
        item = {
            "id": sid,
            "category": cat,
            "name": zh or en or ("技能线 %d" % sid),
            "name_en": en,
            "category_name": SKILLLINE_CATEGORY_NAMES.get(cat, "分类 %d" % cat),
        }
        ordered.append(item)
        by_id[sid] = item
    # 职业页签（category 7）排前面，方便选择
    ordered.sort(key=lambda x: (0 if x["category"] == 7 else 1, x["id"]))
    return ordered, by_id


def load_spell_names(dbc_dir):
    """读取 Spell.dbc → {spell_id: (zhCN, enUS)}；文件缺失时返回 {}（仅影响显示，不阻止编辑）。"""
    path = os.path.join(dbc_dir, "Spell.dbc")
    if not os.path.isfile(path):
        return {}
    dbc = core.SpellDbc(path)
    names = {}
    for idx in range(dbc.records):
        sid = dbc.get(idx, 0)
        names[sid] = (dbc.get_string(idx, 124), dbc.get_string(idx, 120))
    return names


# ============================================================================
# 法术选择弹窗
# ============================================================================
class SpellPickDialog(tk.Toplevel):
    """从 Spell.dbc 里按 ID / 名称搜索并选择法术。"""

    def __init__(self, parent, spell_names, current=None):
        super().__init__(parent)
        self.theme = parent.theme
        self.spell_names = spell_names
        self.result = None
        t = self.theme
        c = t.c
        px = t.px
        self.title("选择法术 — Spell.dbc")
        self.configure(bg=c["bg"])
        t.center_window(self, 640, 620, parent=parent, min_w=520, min_h=460)
        self.transient(parent)
        try:
            self.grab_set()
        except Exception:
            pass

        bar = ttk.Frame(self, style="Bar.TFrame")
        bar.pack(fill="x", padx=px(12), pady=(px(10), px(6)))
        ttk.Label(bar, text="搜索", style="Muted.TLabel").pack(side="left", padx=(0, px(6)))
        self.var_q = tk.StringVar(value=str(current) if current else "")
        self.ent_q = ttk.Entry(bar, textvariable=self.var_q)
        self.ent_q.pack(side="left", fill="x", expand=True)
        self.ent_q.bind("<Return>", lambda e: self.on_search())
        ttk.Button(bar, text="搜索", command=self.on_search).pack(side="left", padx=(px(6), 0))

        wrap = ttk.Frame(self, style="Bar.TFrame")
        wrap.pack(fill="both", expand=True, padx=px(12), pady=(0, px(6)))
        cols = ("id", "zh", "en")
        self.tree = ttk.Treeview(wrap, columns=cols, show="headings")
        for cid, text, w, anchor in (("id", "法术 ID", 90, "e"), ("zh", "中文名", 240, "w"),
                                     ("en", "英文名", 220, "w")):
            self.tree.heading(cid, text=text)
            self.tree.column(cid, width=px(w), anchor=anchor, stretch=(cid != "id"))
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview,
                           style="Card.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.tag_configure("odd", background=c["row_alt"])
        self.tree.tag_configure("even", background=c["card"])
        self.tree.bind("<Double-1>", self._on_dblclick)

        foot = ttk.Frame(self, style="Bar.TFrame")
        foot.pack(fill="x", padx=px(12), pady=(0, px(10)))
        ttk.Button(foot, text="确定", style="Accent.TButton",
                   command=self.on_ok).pack(side="right")
        ttk.Button(foot, text="取消", command=self.on_cancel).pack(side="right", padx=(0, px(6)))
        self.lbl_cnt = ttk.Label(foot, text="", style="Muted.TLabel")
        self.lbl_cnt.pack(side="left")

        self.bind("<Escape>", lambda e: self.on_cancel())
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        self._all_ids = sorted(spell_names.keys())
        self.after(60, self._initial)

    def _initial(self):
        try:
            self.ent_q.focus_set()
            self.ent_q.select_range(0, "end")
        except Exception:
            pass
        self.on_search()

    def on_search(self):
        q = self.var_q.get().strip()
        ql = q.lower()
        is_num = q.isdigit()
        self.tree.delete(*self.tree.get_children())
        hits = []
        for sid in self._all_ids:
            zh, en = self.spell_names.get(sid, ("", ""))
            if not q:
                hits.append(sid)
            elif is_num and str(sid).startswith(q):
                hits.append(sid)
            elif ql in (zh or "").lower() or ql in (en or "").lower():
                hits.append(sid)
            if len(hits) >= 300:
                break
        for i, sid in enumerate(hits):
            zh, en = self.spell_names.get(sid, ("", ""))
            self.tree.insert("", "end", values=(sid, zh, en),
                             tags=("odd",) if i % 2 else ("even",))
        self.lbl_cnt.configure(
            text="显示前 300 条" if len(hits) >= 300 else "共 %d 条" % len(hits))

    def _on_dblclick(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
            self.on_ok()

    def on_ok(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先选中一个法术", parent=self)
            return
        try:
            self.result = int(self.tree.item(sel[0], "values")[0])
        except Exception:
            return
        self.destroy()

    def on_cancel(self):
        self.result = None
        self.destroy()


# ============================================================================
# 单行编辑弹窗
# ============================================================================
class SlaRowDialog(tk.Toplevel):
    """编辑一条 SkillLineAbility 记录（新增 / 编辑 / 复制）。"""

    def __init__(self, parent, app, row, is_new, all_ids, skill_lines_ordered,
                 skill_lines_by_id, spell_names, same_spell_rows=()):
        super().__init__(parent)
        self.app = app
        self.theme = app.theme
        self.is_new = is_new
        self.all_ids = set(int(x) for x in all_ids)
        self.skill_lines_ordered = skill_lines_ordered
        self.skill_lines_by_id = skill_lines_by_id
        self.spell_names = spell_names
        self.same_spell_rows = list(same_spell_rows)
        self.orig_row = list(row)
        self.result = None
        self.suggest_id = max(self.all_ids) + 1 if self.all_ids else 1

        t = self.theme
        c = t.c
        px = t.px
        self.title(("新增" if is_new else "编辑") + " SkillLineAbility 记录（ID %s）" % row[0])
        self.configure(bg=c["bg"])
        t.center_window(self, 780, 730, parent=parent, min_w=660, min_h=600)
        self.transient(parent)
        try:
            self.grab_set()
        except Exception:
            pass

        # 头部
        head = tk.Frame(self, bg=c["card"], highlightbackground=c["border"], highlightthickness=1)
        head.pack(fill="x", padx=px(14), pady=(px(12), px(8)))
        hin = tk.Frame(head, bg=c["card"])
        hin.pack(fill="x", padx=px(14), pady=px(10))
        tk.Label(hin, text="SkillLineAbility 记录（技能书页签 / 技能线归属）", bg=c["card"],
                 fg=c["fg"], font=t.font_title, anchor="w").pack(anchor="w")
        tk.Label(hin, text="只写客户端 SkillLineAbility.dbc，不改 SQL。SkillLine 184=惩戒、267=防护、594=神圣（圣骑士）。",
                 bg=c["card"], fg=c["muted"], font=t.font_small, anchor="w",
                 justify="left", wraplength=px(700)).pack(anchor="w", pady=(px(3), 0))

        # 说明栏
        desc_card = tk.Frame(self, bg=c["accent_soft"], highlightbackground=c["border"],
                             highlightthickness=1)
        desc_card.pack(fill="x", padx=px(14), pady=(0, px(8)))
        self.lbl_desc = tk.Label(desc_card, text="", bg=c["accent_soft"], fg=c["accent_soft_fg"],
                                 font=t.font_small, anchor="w", justify="left",
                                 wraplength=px(720))
        self.lbl_desc.pack(fill="x", padx=px(10), pady=px(6))
        desc_card.bind("<Configure>",
                       lambda e: self.lbl_desc.configure(wraplength=max(px(240), e.width - px(22))))

        # 表单
        form = tk.Frame(self, bg=c["card"], highlightbackground=c["border"], highlightthickness=1)
        form.pack(fill="both", expand=True, padx=px(14), pady=(0, px(8)))
        form.columnconfigure(1, weight=1)
        self.form = form

        entry_kw = dict(font=t.font, bg="#ffffff", fg=c["fg"], relief="flat",
                        highlightthickness=1, highlightbackground=c["border"],
                        highlightcolor=c["accent"], insertbackground=c["fg"],
                        disabledbackground="#f3f4f6", disabledforeground=c["muted"],
                        readonlybackground="#f3f4f6")
        self._entry_kw = entry_kw

        # 技能线下拉
        self._sl_text_to_id = {}
        sl_values = []
        cur_sl = row[1]
        if cur_sl == 0:
            sl_values.append("（请选择技能线）")
            self._sl_text_to_id["（请选择技能线）"] = 0
        if cur_sl and cur_sl not in skill_lines_by_id:
            txt = "%d · 未知技能线" % cur_sl
            sl_values.append(txt)
            self._sl_text_to_id[txt] = cur_sl
        for sl in skill_lines_ordered:
            txt = skill_line_option(sl)
            sl_values.append(txt)
            self._sl_text_to_id[txt] = sl["id"]

        r = 0
        # 记录 ID
        cell = self._form_row(r, "记录 ID (id)")
        self.e_id = self._make_entry(cell, 14, str(row[0]))
        if not is_new:
            self.e_id.configure(state="readonly")
        self._hint(cell, "唯一；新增默认 = 当前最大 ID + 1")
        r += 1

        # 技能线
        cell = self._form_row(r, "技能线 (skillId)")
        self.cb_line = ttk.Combobox(cell, state="readonly", values=sl_values, font=t.font,
                                    width=40)
        self.cb_line.set(self._sl_text_for(cur_sl))
        self.cb_line.pack(side="left")
        self.cb_line.bind("<<ComboboxSelected>>", lambda e: self._update_info())
        _block_combo_wheel(self.cb_line)
        r += 1

        # 法术
        cell = self._form_row(r, "法术 (spellId)")
        self.e_spell = self._make_entry(cell, 14, str(row[2]))
        self.e_spell.bind("<KeyRelease>", lambda e: self._update_info())
        self.e_spell.bind("<FocusOut>", lambda e: self._update_info())
        ttk.Button(cell, text="选择法术…", command=self._pick_spell).pack(side="left", padx=(px(6), 0))
        self.lbl_spell = tk.Label(cell, text="", bg=c["card"], fg=c["muted"],
                                  font=t.font_small, anchor="w")
        self.lbl_spell.pack(side="left", padx=(px(8), 0))
        r += 1

        # 职业限制
        cell = self._form_row(r, "职业限制 (classmask)")
        self.e_cls = self._make_entry(cell, 14, str(row[4]))
        self.e_cls.bind("<KeyRelease>", lambda e: self._update_info())
        self.e_cls.bind("<FocusOut>", lambda e: self._update_info())
        ttk.Button(cell, text="选择…",
                   command=lambda: self._pick_mask(self.e_cls, "ClassMask")).pack(
            side="left", padx=(px(6), 0))
        self.lbl_cls = tk.Label(cell, text="", bg=c["card"], fg=c["muted"],
                                font=t.font_small, anchor="w")
        self.lbl_cls.pack(side="left", padx=(px(8), 0))
        r += 1

        # 种族限制
        cell = self._form_row(r, "种族限制 (racemask)")
        self.e_race = self._make_entry(cell, 14, str(row[3]))
        self.e_race.bind("<KeyRelease>", lambda e: self._update_info())
        self.e_race.bind("<FocusOut>", lambda e: self._update_info())
        ttk.Button(cell, text="选择…",
                   command=lambda: self._pick_mask(self.e_race, "RaceMask")).pack(
            side="left", padx=(px(6), 0))
        self.lbl_race = tk.Label(cell, text="", bg=c["card"], fg=c["muted"],
                                 font=t.font_small, anchor="w")
        self.lbl_race.pack(side="left", padx=(px(8), 0))
        r += 1

        # 学习方式
        learn_spec = spell_enums.ENUMS["AbilityLearnType"]
        self._learn_text_to_val = {}
        learn_values = []
        for it in learn_spec["items"]:
            txt = spell_enums.option_text(it)
            learn_values.append(txt)
            self._learn_text_to_val[txt] = it[0]
        cur_learn = row[9]
        matched = spell_enums.match_single("AbilityLearnType", cur_learn)
        if matched is None:
            txt = "%d · 未知（%s）" % (cur_learn, "UNKNOWN")
            learn_values.insert(0, txt)
            self._learn_text_to_val[txt] = cur_learn
            matched = (cur_learn, "UNKNOWN", "未知值", "")
        cell = self._form_row(r, "学习方式 (learnOnGetSkill)")
        self.cb_learn = ttk.Combobox(cell, state="readonly", values=learn_values,
                                     font=t.font, width=40)
        self.cb_learn.set(spell_enums.option_text(matched))
        self.cb_learn.pack(side="left")
        self.cb_learn.bind("<<ComboboxSelected>>", lambda e: self._update_info())
        _block_combo_wheel(self.cb_learn)
        r += 1

        # 需求技能值
        cell = self._form_row(r, "需求技能值 (req_skill_value)")
        self.e_req = self._make_entry(cell, 14, str(row[7]))
        self._hint(cell, "商业技能需求值；职业技能通常为 1")
        r += 1

        # 后续法术
        cell = self._form_row(r, "后续法术 (forward_spellid)")
        self.e_fwd = self._make_entry(cell, 14, str(row[8]))
        self.e_fwd.bind("<KeyRelease>", lambda e: self._update_info())
        self.e_fwd.bind("<FocusOut>", lambda e: self._update_info())
        self.lbl_fwd = tk.Label(cell, text="", bg=c["card"], fg=c["muted"],
                                font=t.font_small, anchor="w")
        self.lbl_fwd.pack(side="left", padx=(px(8), 0))
        r += 1

        # 上限 / 下限 / 训练点数
        cell = self._form_row(r, "技能上限 (max_value)")
        self.e_max = self._make_entry(cell, 14, str(row[10]))
        self._hint(cell, "职业技能通常为 0")
        r += 1
        cell = self._form_row(r, "技能下限 (min_value)")
        self.e_min = self._make_entry(cell, 14, str(row[11]))
        self._hint(cell, "职业技能通常为 0")
        r += 1
        cell = self._form_row(r, "训练点数 (reqtrainpoints)")
        self.e_train = self._make_entry(cell, 14, str(row[14]))
        self._hint(cell, "训练师学习所需点数，通常为 0")
        r += 1

        hidden_nz = [(i, row[i]) for i in SLA_HIDDEN_FIELDS if row[i]]
        if hidden_nz:
            tk.Label(form, text="保留字段保持原值：" + "，".join(
                "%d=%d" % (i, v) for i, v in hidden_nz),
                bg=c["card"], fg=c["muted"], font=t.font_small, anchor="w").grid(
                row=r, column=0, columnspan=2, sticky="w", padx=px(12), pady=(px(4), px(2)))

        # 底部按钮
        foot = ttk.Frame(self, style="Bar.TFrame")
        foot.pack(fill="x", padx=px(14), pady=(0, px(12)))
        ttk.Button(foot, text="确定", style="Accent.TButton",
                   command=self.on_ok).pack(side="right")
        ttk.Button(foot, text="取消", command=self.on_cancel).pack(side="right", padx=(0, px(8)))
        self.lbl_tip = ttk.Label(foot, text="保存后仍需在列表点「保存到 SkillLineAbility.dbc」才会写文件",
                                 style="Muted.TLabel")
        self.lbl_tip.pack(side="left")

        self.bind("<Escape>", lambda e: self.on_cancel())
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        self._update_info()

    # ---------- 构建辅助 ----------
    def _form_row(self, r, label):
        t = self.theme
        c = t.c
        px = t.px
        tk.Label(self.form, text=label, anchor="w", bg=c["card"], fg=c["fg"],
                 font=t.font, width=26).grid(row=r, column=0, sticky="w",
                                             padx=(px(12), px(6)), pady=px(5))
        cell = tk.Frame(self.form, bg=c["card"])
        cell.grid(row=r, column=1, sticky="ew", padx=(0, px(12)), pady=px(5))
        return cell

    def _make_entry(self, parent, width, value):
        e = tk.Entry(parent, width=width, **self._entry_kw)
        e.insert(0, value)
        e.pack(side="left")
        return e

    def _hint(self, parent, text):
        tk.Label(parent, text=text, bg=self.theme.c["card"], fg=self.theme.c["muted"],
                 font=self.theme.font_small, anchor="w").pack(side="left", padx=(self.theme.px(8), 0))

    def _sl_text_for(self, skill_id):
        for txt, sid in self._sl_text_to_id.items():
            if sid == skill_id:
                return txt
        return "（请选择技能线）"

    def _cur_int(self, entry):
        try:
            return parse_u32(entry.get(), "")
        except ValueError:
            return None

    # ---------- 交互 ----------
    def _pick_spell(self):
        cur = self._cur_int(self.e_spell)
        dlg = SpellPickDialog(self, self.spell_names, current=cur)
        self.wait_window(dlg)
        if dlg.result is not None:
            self.e_spell.delete(0, "end")
            self.e_spell.insert(0, str(dlg.result))
            self._update_info()

    def _pick_mask(self, entry, enum_key):
        spec = spell_enums.ENUMS[enum_key]
        try:
            cur = parse_u32(entry.get(), spec["title"])
        except ValueError as exc:
            messagebox.showwarning("当前值不是整数", str(exc), parent=self)
            return
        dlg = FlagPickerDialog(self, "选择 " + spec["title"], spec, cur)
        self.wait_window(dlg)
        if dlg.result is not None:
            entry.delete(0, "end")
            entry.insert(0, str(dlg.result))
            self._update_info()

    def _spell_display(self, sid):
        zh, en = self.spell_names.get(sid, ("", ""))
        if zh and en and zh != en:
            return "%s / %s" % (zh, en)
        return zh or en or "（Spell.dbc 中未找到）"

    def _update_info(self):
        t = self.theme
        c = t.c
        lines = []
        # 技能线
        sl_text = self.cb_line.get()
        sl_id = self._sl_text_to_id.get(sl_text)
        sl = self.skill_lines_by_id.get(sl_id) if sl_id else None
        if sl:
            if sl["category"] == 7:
                lines.append("技能线 %d · %s（职业技能书页签）：学会该法术后会显示在对应职业技能书的「%s」页签，"
                             "职业范围由 ClassMask 决定。" % (sl["id"], sl["name"], sl["name"]))
            else:
                lines.append("技能线 %d · %s（%s）" % (sl["id"], sl["name"], sl["category_name"]))
        elif sl_id:
            lines.append("技能线 %d：不在 SkillLine.dbc 中" % sl_id)
        else:
            lines.append("尚未选择技能线（必填）")
        # 法术
        sid = self._cur_int(self.e_spell)
        if sid:
            lines.append("法术 %d：%s" % (sid, self._spell_display(sid)))
        else:
            lines.append("法术 ID 尚未填写或不是整数")
        # 同法术已有记录
        same = []
        for rid, sline in self.same_spell_rows:
            sl2 = self.skill_lines_by_id.get(sline)
            same.append("ID %d → %s" % (rid, ("%d · %s" % (sline, sl2["name"]))
                                        if sl2 else ("技能线 %d" % sline)))
        if same:
            lines.append("该法术在表中已有记录：" + "；".join(same))
        self.lbl_desc.configure(text="\n".join(lines))

        # 各字段摘要
        if sid:
            self.lbl_spell.configure(text=self._spell_display(sid),
                                     fg=c["fg"] if sid in self.spell_names else c["warn"])
        else:
            self.lbl_spell.configure(text="", fg=c["muted"])
        cv = self._cur_int(self.e_cls)
        self.lbl_cls.configure(text=("不限职业" if cv == 0 else _fmt_classmask(cv)) if cv is not None
                               else "不是有效整数",
                               fg=c["muted"] if cv is not None else c["warn"])
        rv = self._cur_int(self.e_race)
        self.lbl_race.configure(text=("不限种族" if rv == 0 else _fmt_racemask(rv)) if rv is not None
                                else "不是有效整数",
                                fg=c["muted"] if rv is not None else c["warn"])
        fv = self._cur_int(self.e_fwd)
        if fv:
            self.lbl_fwd.configure(text="→ %d %s" % (fv, self._spell_display(fv)),
                                   fg=c["muted"] if fv in self.spell_names else c["warn"])
        else:
            self.lbl_fwd.configure(text="无" if fv == 0 else "不是有效整数",
                                   fg=c["muted"] if fv == 0 else c["warn"])

    # ---------- 确定 / 取消 ----------
    def on_ok(self):
        try:
            rid = parse_u32(self.e_id.get(), "记录 ID")
            if self.is_new and rid in self.all_ids:
                raise ValueError("记录 ID %d 已存在，请换一个（建议 %d）" % (rid, self.suggest_id))
            sl_text = self.cb_line.get()
            if sl_text not in self._sl_text_to_id:
                raise ValueError("请选择技能线")
            skill_id = self._sl_text_to_id[sl_text]
            if skill_id == 0:
                raise ValueError("请选择技能线")
            spell_id = parse_u32(self.e_spell.get(), "法术 ID")
            if spell_id == 0:
                raise ValueError("法术 ID 不能为 0")
            cls = parse_u32(self.e_cls.get(), "职业限制")
            race = parse_u32(self.e_race.get(), "种族限制")
            learn_text = self.cb_learn.get()
            if learn_text not in self._learn_text_to_val:
                raise ValueError("请选择学习方式")
            learn = self._learn_text_to_val[learn_text]
            req = parse_u32(self.e_req.get(), "需求技能值")
            fwd = parse_u32(self.e_fwd.get(), "后续法术")
            maxv = parse_u32(self.e_max.get(), "技能上限")
            minv = parse_u32(self.e_min.get(), "技能下限")
            train = parse_u32(self.e_train.get(), "训练点数")
        except ValueError as exc:
            messagebox.showerror("输入有误", str(exc), parent=self)
            return
        if self.spell_names and spell_id not in self.spell_names:
            if not messagebox.askyesno(
                    "Spell.dbc 中没有该法术",
                    "Spell.dbc 里没有法术 ID %d。\n仍然保存这条 SkillLineAbility 记录吗？" % spell_id,
                    parent=self):
                return
        if skill_id not in self.skill_lines_by_id:
            if not messagebox.askyesno(
                    "SkillLine.dbc 中没有该技能线",
                    "SkillLine.dbc 里没有技能线 ID %d。\n仍然保存这条记录吗？" % skill_id,
                    parent=self):
                return
        row = [
            rid, skill_id, spell_id, race, cls,
            self.orig_row[5], self.orig_row[6],
            req, fwd, learn, maxv, minv,
            self.orig_row[12], self.orig_row[13], train,
        ]
        self.result = row
        self.destroy()

    def on_cancel(self):
        self.result = None
        self.destroy()


# ============================================================================
# 编辑面板（可嵌入主界面标签页，也可放进独立弹窗）
# ============================================================================
class SkillLineAbilityPanel(tk.Frame):
    def __init__(self, parent, app, initial_spell=None):
        super().__init__(parent, bg=app.theme.c["card"])
        self.app = app
        self.theme = app.theme
        self.initial_spell = initial_spell
        self.loaded = False
        self.dbc_path = None
        self.rows = []             # 当前内存中的记录（list of 15 int）
        self.orig = {}             # 载入/保存时的快照 {id: tuple}
        self.deleted_ids = set()
        self.skill_lines_ordered = []
        self.skill_lines_by_id = {}
        self.spell_names = {}
        self._line_filter_map = {}
        self._build_ui()

    # ---------- 界面 ----------
    def _build_ui(self):
        t = self.theme
        c = t.c
        px = t.px

        # 第一行：筛选 + 搜索 + 刷新
        bar1 = ttk.Frame(self, style="Card.TFrame")
        bar1.pack(fill="x", pady=(0, px(6)))
        ttk.Label(bar1, text="技能线筛选", style="Card.TLabel").pack(side="left", padx=(0, px(6)))
        self.var_line_filter = tk.StringVar(value="全部技能线")
        self.cb_line_filter = ttk.Combobox(bar1, state="readonly", textvariable=self.var_line_filter,
                                           values=["全部技能线"], font=t.font, width=30)
        self.cb_line_filter.pack(side="left", padx=(0, px(10)))
        self.cb_line_filter.bind("<<ComboboxSelected>>", lambda e: self._apply_filter())
        _block_combo_wheel(self.cb_line_filter)
        ttk.Label(bar1, text="搜索", style="Card.TLabel").pack(side="left", padx=(0, px(6)))
        self.var_search = tk.StringVar(value=str(self.initial_spell) if self.initial_spell else "")
        self.ent_search = ttk.Entry(bar1, textvariable=self.var_search, width=28)
        self.ent_search.pack(side="left", padx=(0, px(6)))
        self.ent_search.bind("<Return>", lambda e: self._apply_filter())
        ttk.Button(bar1, text="搜索", command=self._apply_filter).pack(side="left")
        ttk.Button(bar1, text="重新加载", command=lambda: self.reload(confirm=True)).pack(
            side="left", padx=(px(6), 0))
        self.lbl_count = ttk.Label(bar1, text="", style="CardMuted.TLabel")
        self.lbl_count.pack(side="left", padx=px(10))

        # 第二行：操作按钮 + 状态
        bar2 = ttk.Frame(self, style="Card.TFrame")
        bar2.pack(fill="x", pady=(0, px(6)))
        ttk.Button(bar2, text="新增记录", command=self.on_new).pack(side="left")
        ttk.Button(bar2, text="编辑选中", command=self.on_edit_selected).pack(
            side="left", padx=(px(6), 0))
        ttk.Button(bar2, text="复制选中", command=self.on_copy_selected).pack(
            side="left", padx=(px(6), 0))
        ttk.Button(bar2, text="删除选中", command=self.on_delete_selected).pack(
            side="left", padx=(px(6), 0))
        ttk.Button(bar2, text="保存到 SkillLineAbility.dbc", style="Accent.TButton",
                   command=self.on_save).pack(side="left", padx=(px(10), 0))
        ttk.Button(bar2, text="撤销全部修改", command=lambda: self.reload(confirm=True)).pack(
            side="left", padx=(px(6), 0))
        self.lbl_status = ttk.Label(bar2, text="", style="Status.TLabel")
        self.lbl_status.pack(side="right")

        # 说明栏
        desc = tk.Frame(self, bg=c["accent_soft"], highlightbackground=c["border"],
                        highlightthickness=1)
        desc.pack(fill="x", pady=(0, px(6)))
        hint = ("SkillLineAbility.dbc 决定法术在客户端技能书里的页签 / 技能线归属（圣骑士：184 惩戒 · 267 防护 · 594 神圣）。"
                "此表与 SQL 无关，只写客户端 DBC，保存后可自动打包 MPQ。"
                "双击一行编辑；改动先暂存在内存（高亮显示），点「保存到 SkillLineAbility.dbc」才写文件。")
        self.lbl_hint = tk.Label(desc, text=hint, bg=c["accent_soft"], fg=c["accent_soft_fg"],
                                 font=t.font_small, anchor="w", justify="left",
                                 wraplength=px(1000))
        self.lbl_hint.pack(fill="x", padx=px(10), pady=px(6))
        desc.bind("<Configure>",
                  lambda e: self.lbl_hint.configure(wraplength=max(px(240), e.width - px(22))))

        # 表格
        wrap = ttk.Frame(self, style="Card.TFrame")
        wrap.pack(fill="both", expand=True)
        cols = ("id", "line", "kind", "spell", "name", "cls", "race", "learn", "req", "note")
        self.tree = ttk.Treeview(wrap, columns=cols, show="headings")
        for cid, text, w, anchor in (
                ("id", "记录 ID", 65, "e"),
                ("line", "技能线", 125, "w"),
                ("kind", "类型", 75, "center"),
                ("spell", "法术 ID", 65, "e"),
                ("name", "法术名（zhCN）", 190, "w"),
                ("cls", "职业限制", 105, "w"),
                ("race", "种族限制", 80, "w"),
                ("learn", "学习方式", 105, "w"),
                ("req", "需求值", 55, "center"),
                ("note", "备注", 130, "w")):
            self.tree.heading(cid, text=text)
            self.tree.column(cid, width=px(w), anchor=anchor,
                             stretch=(cid in ("name", "note")))
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview,
                           style="Card.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.tag_configure("odd", background=c["row_alt"])
        self.tree.tag_configure("even", background=c["card"])
        self.tree.tag_configure("changed", background=c["accent_soft"])
        self.tree.bind("<Double-1>", self.on_edit_selected)

    # ---------- 路径 / 加载 ----------
    def _paths(self):
        dbc_dir = self.app._dbc_dir()
        path = os.path.join(dbc_dir, "SkillLineAbility.dbc")
        if not os.path.isfile(path):
            raise ValueError(
                "找不到 %s\n请确认「DBC 目录」里有 SkillLineAbility.dbc（1.12.1 客户端 dbc 目录）"
                % path)
        return dbc_dir, path

    def on_refresh(self):
        """首次显示标签页时调用：已加载则跳过。"""
        if self.loaded:
            return
        self.reload(confirm=False)

    def reload(self, confirm=True):
        if confirm and not self.confirm_discard("重新加载"):
            return
        try:
            dbc_dir, path = self._paths()
            self._load(dbc_dir, path)
        except Exception as exc:
            self.app.log("[SkillLineAbility] 加载失败：%s" % exc)
            messagebox.showerror("加载 SkillLineAbility.dbc 失败", str(exc), parent=self)

    def _load(self, dbc_dir, path):
        model = SkillLineAbilityDbc(path)
        ordered, by_id = load_skill_lines(dbc_dir)
        names = load_spell_names(dbc_dir)
        self.skill_lines_ordered = ordered
        self.skill_lines_by_id = by_id
        self.spell_names = names
        self.rows = [list(r) for r in model.rows]
        self.orig = {r[0]: tuple(r) for r in self.rows}
        self.deleted_ids = set()
        self.dbc_path = path
        self.loaded = True
        # 更新筛选下拉
        self._line_filter_map = {"全部技能线": None}
        vals = ["全部技能线"]
        for sl in ordered:
            txt = skill_line_option(sl)
            vals.append(txt)
            self._line_filter_map[txt] = sl["id"]
        self.cb_line_filter.configure(values=vals)
        if self.var_line_filter.get() not in self._line_filter_map:
            self.var_line_filter.set("全部技能线")
        self._apply_filter()
        self.lbl_status.configure(text="已加载", foreground=self.theme.c["success"])
        self.app.log("[SkillLineAbility] 已加载 %s：%d 条记录，SkillLine %d 条，Spell.dbc 名称 %d 条"
                     % (path, len(self.rows), len(ordered), len(names)))

    # ---------- 脏状态 ----------
    def _dirty_counts(self):
        added = sum(1 for r in self.rows if r[0] not in self.orig)
        modified = sum(1 for r in self.rows
                       if r[0] in self.orig and tuple(r) != self.orig[r[0]])
        return added, modified, len(self.deleted_ids)

    def _is_dirty(self):
        a, m, d = self._dirty_counts()
        return (a + m + d) > 0

    def confirm_discard(self, action):
        if not self._is_dirty():
            return True
        a, m, d = self._dirty_counts()
        return messagebox.askyesno(
            "有未保存修改",
            "SkillLineAbility.dbc 有 %d 处未保存修改（新增 %d / 修改 %d / 删除 %d）。\n"
            "%s 将丢失这些修改，确定继续吗？" % (a + m + d, a, m, d, action),
            parent=self)

    # ---------- 表格渲染 ----------
    def _row_values(self, r):
        sl = self.skill_lines_by_id.get(r[1])
        line_txt = ("%d · %s" % (sl["id"], sl["name"])) if sl else "未知技能线 %d" % r[1]
        kind = _short_category(sl) if sl else "未知"
        zh, en = self.spell_names.get(r[2], ("", ""))
        name_txt = zh or en or "（Spell.dbc 中不存在）"
        notes = []
        if r[8]:
            fzh, fen = self.spell_names.get(r[8], ("", ""))
            fname = fzh or fen
            notes.append("后续法术 %d%s" % (r[8], (" " + fname) if fname else ""))
        hidden_nz = [i for i in SLA_HIDDEN_FIELDS if r[i]]
        if hidden_nz:
            notes.append("保留字段非 0: " + ",".join(str(i) for i in hidden_nz))
        return (r[0], line_txt, kind, r[2], name_txt,
                _fmt_classmask(r[4]), _fmt_racemask(r[3]), _fmt_learn(r[9]),
                r[7], "；".join(notes))

    def _apply_filter(self):
        if not self.loaded:
            return
        self.tree.delete(*self.tree.get_children())
        line_id = self._line_filter_map.get(self.var_line_filter.get())
        q = self.var_search.get().strip()
        ql = q.lower()
        is_num = q.isdigit()
        shown = 0
        idx = 0
        for r in self.rows:
            if line_id is not None and r[1] != line_id:
                continue
            if q:
                sid = r[2]
                zh, en = self.spell_names.get(sid, ("", ""))
                sl = self.skill_lines_by_id.get(r[1])
                sl_name = sl["name"] if sl else ""
                ok = False
                if is_num and (str(sid).startswith(q) or str(r[0]).startswith(q)):
                    ok = True
                elif ql in (zh or "").lower() or ql in (en or "").lower() or ql in sl_name.lower():
                    ok = True
                if not ok:
                    continue
            changed = (r[0] not in self.orig) or (tuple(r) != self.orig[r[0]])
            tags = ("changed",) if changed else (("odd",) if idx % 2 else ("even",))
            self.tree.insert("", "end", values=self._row_values(r), tags=tags)
            idx += 1
            shown += 1
        a, m, d = self._dirty_counts()
        self.lbl_count.configure(
            text="显示 %d / 共 %d 条%s" % (
                shown, len(self.rows),
                ("  · 待保存：新增 %d / 修改 %d / 删除 %d" % (a, m, d)) if (a + m + d) else ""))

    # ---------- 选中 ----------
    def _selected_row(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先在列表里选中一条记录", parent=self)
            return None
        try:
            rid = int(self.tree.item(sel[0], "values")[0])
        except Exception:
            return None
        for r in self.rows:
            if r[0] == rid:
                return r
        return None

    def _same_spell_rows(self, spell_id, exclude_id=None):
        out = []
        for r in self.rows:
            if r[2] == spell_id and r[0] != exclude_id:
                out.append((r[0], r[1]))
        return out

    # ---------- 新增 / 编辑 / 复制 / 删除 ----------
    def _ensure_loaded(self):
        if not self.loaded:
            self.on_refresh()
        return self.loaded

    def on_new(self):
        if not self._ensure_loaded():
            return
        new_id = max((r[0] for r in self.rows), default=0) + 1
        line_id = self._line_filter_map.get(self.var_line_filter.get()) or 0
        spell_id = self.initial_spell or 0
        row = [new_id, line_id, spell_id, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0]
        dlg = SlaRowDialog(
            self, self.app, row, is_new=True, all_ids=[r[0] for r in self.rows],
            skill_lines_ordered=self.skill_lines_ordered,
            skill_lines_by_id=self.skill_lines_by_id,
            spell_names=self.spell_names,
            same_spell_rows=self._same_spell_rows(spell_id))
        self.wait_window(dlg)
        if dlg.result is not None:
            self.rows.append(dlg.result)
            self._apply_filter()
            self.lbl_status.configure(text="已新增（未保存）", foreground=self.theme.c["warn"])

    def on_edit_selected(self, event=None):
        if event is not None:
            iid = self.tree.identify_row(event.y)
            if iid:
                self.tree.selection_set(iid)
        if not self._ensure_loaded():
            return
        row = self._selected_row()
        if row is None:
            return
        idx = self.rows.index(row)
        dlg = SlaRowDialog(
            self, self.app, list(row), is_new=False,
            all_ids=[r[0] for r in self.rows if r[0] != row[0]],
            skill_lines_ordered=self.skill_lines_ordered,
            skill_lines_by_id=self.skill_lines_by_id,
            spell_names=self.spell_names,
            same_spell_rows=self._same_spell_rows(row[2], exclude_id=row[0]))
        self.wait_window(dlg)
        if dlg.result is not None:
            self.rows[idx] = dlg.result
            self._apply_filter()
            self.lbl_status.configure(text="已修改（未保存）", foreground=self.theme.c["warn"])

    def on_copy_selected(self, event=None):
        if not self._ensure_loaded():
            return
        row = self._selected_row()
        if row is None:
            return
        new_id = max((r[0] for r in self.rows), default=0) + 1
        new_row = list(row)
        new_row[0] = new_id
        dlg = SlaRowDialog(
            self, self.app, new_row, is_new=True, all_ids=[r[0] for r in self.rows],
            skill_lines_ordered=self.skill_lines_ordered,
            skill_lines_by_id=self.skill_lines_by_id,
            spell_names=self.spell_names,
            same_spell_rows=self._same_spell_rows(row[2]))
        self.wait_window(dlg)
        if dlg.result is not None:
            self.rows.append(dlg.result)
            self._apply_filter()
            self.lbl_status.configure(text="已复制（未保存）", foreground=self.theme.c["warn"])

    def on_delete_selected(self):
        if not self._ensure_loaded():
            return
        row = self._selected_row()
        if row is None:
            return
        sl = self.skill_lines_by_id.get(row[1])
        zh, en = self.spell_names.get(row[2], ("", ""))
        if not messagebox.askyesno(
                "确认删除",
                "确定删除这条 SkillLineAbility 记录吗？\n\n"
                "记录 ID：%d\n技能线：%s\n法术：%d %s\n\n删除后需点「保存到 SkillLineAbility.dbc」才会写入文件。"
                % (row[0], ("%d · %s" % (row[1], sl["name"])) if sl else str(row[1]),
                   row[2], zh or en or ""),
                parent=self):
            return
        self.rows.remove(row)
        if row[0] in self.orig:
            self.deleted_ids.add(row[0])
        self._apply_filter()
        self.lbl_status.configure(text="已标记删除（未保存）", foreground=self.theme.c["warn"])

    # ---------- 保存 ----------
    def on_save(self):
        if not self._ensure_loaded():
            return
        added, modified, deleted = self._dirty_counts()
        if added + modified + deleted == 0:
            messagebox.showinfo("没有修改", "SkillLineAbility 记录没有任何改动。", parent=self)
            return
        try:
            seen = set()
            for r in self.rows:
                if r[1] == 0:
                    raise ValueError("记录 ID %d 的技能线为 0（未选择技能线）" % r[0])
                if r[2] == 0:
                    raise ValueError("记录 ID %d 的法术 ID 为 0" % r[0])
                if r[0] in seen:
                    raise ValueError("记录 ID %d 重复" % r[0])
                seen.add(r[0])
        except ValueError as exc:
            messagebox.showerror("数据有误", str(exc), parent=self)
            return
        lines = ["将写入 SkillLineAbility.dbc：",
                 "  · 新增 %d 条 / 修改 %d 条 / 删除 %d 条（共 %d 条）"
                 % (added, modified, deleted, len(self.rows)),
                 "  · 不修改 SQL / Spell.dbc"]
        if self.app.var_backup.get():
            lines.append("  · 保存前会备份 SkillLineAbility.dbc 到 dbc_backup\\")
        if self.app.var_autopack.get():
            lines.append("  · 保存后会自动打包 MPQ")
        lines.append("")
        lines.append("确定保存吗？")
        if not messagebox.askyesno("确认保存", "\n".join(lines), parent=self):
            return
        try:
            self._do_save(added, modified, deleted)
        except Exception as exc:
            self.app.log("[SkillLineAbility] 保存失败：%s" % exc)
            import traceback
            self.app.log(traceback.format_exc())
            self.lbl_status.configure(text="保存失败", foreground=self.theme.c["danger"])
            messagebox.showerror("保存失败", str(exc), parent=self)

    def _do_save(self, added, modified, deleted):
        app = self.app
        client_dir, _spell_path = app._client_dir()
        _dbc_dir, sla_path = self._paths()
        if app.var_backup.get():
            bak = app._backup_dbc(client_dir, sla_path, "SkillLineAbility")
            app.log("[SkillLineAbility] 已备份 SkillLineAbility.dbc -> %s" % bak)
        model = SkillLineAbilityDbc(sla_path)
        model.rows = [list(r) for r in self.rows]
        model.save()
        app.log("[SkillLineAbility] 已写入 %s：records=%d（新增 %d / 修改 %d / 删除 %d）"
                % (sla_path, len(model.rows), added, modified, deleted))
        packed = False
        if app.var_autopack.get():
            app._pack(client_dir)
            packed = True
        sftp_note = ""
        if bool(app.var_sftp_enabled.get()) and bool(app.var_sftp_auto_push.get()):
            sftp_note = app.auto_push_sftp(["SkillLineAbility.dbc"])
        # 从磁盘重载，更新快照
        self._load(os.path.dirname(sla_path), sla_path)
        self.lbl_status.configure(text="已保存", foreground=self.theme.c["success"])
        tips = ["SkillLineAbility.dbc 已保存（新增 %d / 修改 %d / 删除 %d）。" % (added, modified, deleted)]
        if packed:
            tips.append("已重新打包 MPQ。退出游戏删掉 WDB 目录后重新登录，技能书页签才会刷新。")
        else:
            tips.append("尚未打包：回主界面点「仅重新打包 MPQ」（或勾选自动打包后再保存）。")
        tips.append("如果服务端也在用这份 SkillLineAbility.dbc，记得同步到服务端 dbc 目录并重启 mangos-worldd。")
        if sftp_note:
            tips.append(sftp_note)
        messagebox.showinfo("保存成功", "\n".join(tips), parent=self)


# ============================================================================
# 独立弹窗（从技能编辑器「技能书页签…」打开）
# ============================================================================
class SkillLineAbilityDialog(tk.Toplevel):
    def __init__(self, app, initial_spell=None):
        super().__init__(app)
        self.app = app
        self.theme = app.theme
        self.title("SkillLineAbility.dbc — 技能书页签（仅 DBC）")
        self.configure(bg=self.theme.c["bg"])
        self.theme.center_window(self, 1180, 820, parent=app, min_w=980, min_h=640)
        self.transient(app)
        try:
            self.grab_set()
        except Exception:
            pass
        self.panel = SkillLineAbilityPanel(self, app, initial_spell=initial_spell)
        self.panel.pack(fill="both", expand=True, padx=self.theme.px(12),
                        pady=self.theme.px(12))
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Escape>", lambda e: self._on_close())
        self.after(80, self.panel.on_refresh)

    def _on_close(self):
        if not self.panel.confirm_discard("关闭窗口"):
            return
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()
