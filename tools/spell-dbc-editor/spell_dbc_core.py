# -*- coding: utf-8 -*-
r"""
spell_dbc_core.py —— CMaNGOS Classic (1.12.1 / build 5875) spell_template ↔ Spell.dbc 同步核心

只支持 CMaNGOS Classic 1.12 的 schema：
  * 服务端表 spell_template：结构声明在下面的 DB_FIELDS（默认 159 列，对应 SpellEntryfmt）；
    连库时按列名读取/校验——列顺序变化、多出列自动适配，缺列/类型不符会报出明细
  * 客户端 Spell.dbc：WDBC，173 字段 × 692 字节，按 Id 升序（1.12 客户端固定不变）

提供的功能：
  fetch_rows_from_db()  从 MySQL 读整张 spell_template（按 Id 升序），返回 {id: [159 个文本值]}
  parse_tsv()           从 TSV 文件读（调试/离线用）
  compare()             对比 DB 与 Spell.dbc 的 152 个共享数值字段
  apply_sync()          把 DB 数值字段回写 Spell.dbc（保留客户端独有的描述/tooltip/中文名）
  add_new_spell()       用 DB 行新建一条 DBC 记录（给 DB 有、DBC 没有的新技能用）
  pack_patch()          把 dbc\ 目录重新打包成 Data\patch-X.MPQ
  verify_patch()        从 MPQ 里回读 Spell.dbc 校验记录数/新技能是否存在

编辑器（同时写 SQL 与 DBC）额外提供：
  fetch_row_from_db()   读单行 spell_template
  update_db_row()       按列序号 UPDATE spell_template（只更新改动列）
  EDITOR_SECTIONS       173 个 DBC 字段 + 159 个 SQL 列的分组布局（保证全覆盖、不重复）
  editor_item_initial() 取某字段当前显示文本 / 提示 / 是否 DB≠DBC
  parse_editor_value()  校验并解析用户输入
  apply_dbc_changes()   把改动写到 SpellDbc 内存对象（字符串/浮点/整型自动区分）
"""
import os
import struct

import spell_enums

# ============================================================================
# 唯一需要跟着 CMaNGOS 改的地方：DB_FIELDS
# ----------------------------------------------------------------------------
# 每行 = (spell_template 列名, 类型, 对应的 Spell.dbc 字段号列表)
#   类型 "i" 整数 / "f" 浮点 / "s" 字符串 / "L" uint64（拆成两个 32 位写 DBC）：
#        仅用于离线 TSV 与界面解析；连库时还会用 SHOW COLUMNS 的真实类型做兼容校验
#        （数据库列顺序变化、多出的列都会自动适配）
#   DBC 字段号 0-based：[] = 服务端独有，不写 DBC；[161, 162] = uint64 拆成两个 32 位
# 对应服务端源码：src/game/Server/SQLStorages.cpp 的 SpellEntryfmt
# 客户端 Spell.dbc 布局固定（173 字段 × 692 字节），不随 CMaNGOS 变化。
# 维护步骤见 README「spell_template 结构变化时怎么维护」。
# ============================================================================
DB_FIELDS = [
    ('Id', 'i', [0]),
    ('School', 'i', [1]),
    ('Category', 'i', [2]),
    ('CastUI', 'i', [3]),
    ('Dispel', 'i', [4]),
    ('Mechanic', 'i', [5]),
    ('Attributes', 'i', [6]),
    ('AttributesEx', 'i', [7]),
    ('AttributesEx2', 'i', [8]),
    ('AttributesEx3', 'i', [9]),
    ('AttributesEx4', 'i', [10]),
    ('Stances', 'i', [11]),
    ('StancesNot', 'i', [12]),
    ('Targets', 'i', [13]),
    ('TargetCreatureType', 'i', [14]),
    ('RequiresSpellFocus', 'i', [15]),
    ('CasterAuraState', 'i', [16]),
    ('TargetAuraState', 'i', [17]),
    ('CastingTimeIndex', 'i', [18]),
    ('RecoveryTime', 'i', [19]),
    ('CategoryRecoveryTime', 'i', [20]),
    ('InterruptFlags', 'i', [21]),
    ('AuraInterruptFlags', 'i', [22]),
    ('ChannelInterruptFlags', 'i', [23]),
    ('ProcFlags', 'i', [24]),
    ('ProcChance', 'i', [25]),
    ('ProcCharges', 'i', [26]),
    ('MaxLevel', 'i', [27]),
    ('BaseLevel', 'i', [28]),
    ('SpellLevel', 'i', [29]),
    ('DurationIndex', 'i', [30]),
    ('PowerType', 'i', [31]),
    ('ManaCost', 'i', [32]),
    ('ManaCostPerlevel', 'i', [33]),
    ('ManaPerSecond', 'i', [34]),
    ('ManaPerSecondPerLevel', 'i', [35]),
    ('RangeIndex', 'i', [36]),
    ('Speed', 'f', [37]),
    ('ModalNextSpell', 'i', [38]),
    ('StackAmount', 'i', [39]),
    ('Totem1', 'i', [40]),
    ('Totem2', 'i', [41]),
    ('Reagent1', 'i', [42]),
    ('Reagent2', 'i', [43]),
    ('Reagent3', 'i', [44]),
    ('Reagent4', 'i', [45]),
    ('Reagent5', 'i', [46]),
    ('Reagent6', 'i', [47]),
    ('Reagent7', 'i', [48]),
    ('Reagent8', 'i', [49]),
    ('ReagentCount1', 'i', [50]),
    ('ReagentCount2', 'i', [51]),
    ('ReagentCount3', 'i', [52]),
    ('ReagentCount4', 'i', [53]),
    ('ReagentCount5', 'i', [54]),
    ('ReagentCount6', 'i', [55]),
    ('ReagentCount7', 'i', [56]),
    ('ReagentCount8', 'i', [57]),
    ('EquippedItemClass', 'i', [58]),
    ('EquippedItemSubClassMask', 'i', [59]),
    ('EquippedItemInventoryTypeMask', 'i', [60]),
    ('Effect1', 'i', [61]),
    ('Effect2', 'i', [62]),
    ('Effect3', 'i', [63]),
    ('EffectDieSides1', 'i', [64]),
    ('EffectDieSides2', 'i', [65]),
    ('EffectDieSides3', 'i', [66]),
    ('EffectBaseDice1', 'i', [67]),
    ('EffectBaseDice2', 'i', [68]),
    ('EffectBaseDice3', 'i', [69]),
    ('EffectDicePerLevel1', 'f', [70]),
    ('EffectDicePerLevel2', 'f', [71]),
    ('EffectDicePerLevel3', 'f', [72]),
    ('EffectRealPointsPerLevel1', 'f', [73]),
    ('EffectRealPointsPerLevel2', 'f', [74]),
    ('EffectRealPointsPerLevel3', 'f', [75]),
    ('EffectBasePoints1', 'i', [76]),
    ('EffectBasePoints2', 'i', [77]),
    ('EffectBasePoints3', 'i', [78]),
    ('EffectMechanic1', 'i', [79]),
    ('EffectMechanic2', 'i', [80]),
    ('EffectMechanic3', 'i', [81]),
    ('EffectImplicitTargetA1', 'i', [82]),
    ('EffectImplicitTargetA2', 'i', [83]),
    ('EffectImplicitTargetA3', 'i', [84]),
    ('EffectImplicitTargetB1', 'i', [85]),
    ('EffectImplicitTargetB2', 'i', [86]),
    ('EffectImplicitTargetB3', 'i', [87]),
    ('EffectRadiusIndex1', 'i', [88]),
    ('EffectRadiusIndex2', 'i', [89]),
    ('EffectRadiusIndex3', 'i', [90]),
    ('EffectApplyAuraName1', 'i', [91]),
    ('EffectApplyAuraName2', 'i', [92]),
    ('EffectApplyAuraName3', 'i', [93]),
    ('EffectAmplitude1', 'i', [94]),
    ('EffectAmplitude2', 'i', [95]),
    ('EffectAmplitude3', 'i', [96]),
    ('EffectMultipleValue1', 'f', [97]),
    ('EffectMultipleValue2', 'f', [98]),
    ('EffectMultipleValue3', 'f', [99]),
    ('EffectChainTarget1', 'i', [100]),
    ('EffectChainTarget2', 'i', [101]),
    ('EffectChainTarget3', 'i', [102]),
    ('EffectItemType1', 'i', [103]),
    ('EffectItemType2', 'i', [104]),
    ('EffectItemType3', 'i', [105]),
    ('EffectMiscValue1', 'i', [106]),
    ('EffectMiscValue2', 'i', [107]),
    ('EffectMiscValue3', 'i', [108]),
    ('EffectTriggerSpell1', 'i', [109]),
    ('EffectTriggerSpell2', 'i', [110]),
    ('EffectTriggerSpell3', 'i', [111]),
    ('EffectPointsPerComboPoint1', 'f', [112]),
    ('EffectPointsPerComboPoint2', 'f', [113]),
    ('EffectPointsPerComboPoint3', 'f', [114]),
    ('SpellVisual', 'i', [115]),
    ('SpellIconID', 'i', [117]),
    ('ActiveIconID', 'i', [118]),
    ('SpellPriority', 'i', [119]),
    ('SpellName', 's', [120]),
    ('SpellName2', 's', [121]),
    ('SpellName3', 's', [122]),
    ('SpellName4', 's', [123]),
    ('SpellName5', 's', [124]),
    ('SpellName6', 's', [125]),
    ('SpellName7', 's', [126]),
    ('SpellName8', 's', [127]),
    ('Rank1', 's', [129]),
    ('Rank2', 's', [130]),
    ('Rank3', 's', [131]),
    ('Rank4', 's', [132]),
    ('Rank5', 's', [133]),
    ('Rank6', 's', [134]),
    ('Rank7', 's', [135]),
    ('Rank8', 's', [136]),
    ('ManaCostPercentage', 'i', [156]),
    ('StartRecoveryCategory', 'i', [157]),
    ('StartRecoveryTime', 'i', [158]),
    ('MaxTargetLevel', 'i', [159]),
    ('SpellFamilyName', 'i', [160]),
    ('SpellFamilyFlags', 'L', [161, 162]),
    ('MaxAffectedTargets', 'i', [163]),
    ('DmgClass', 'i', [164]),
    ('PreventionType', 'i', [165]),
    ('StanceBarOrder', 'i', [166]),
    ('DmgMultiplier1', 'f', [167]),
    ('DmgMultiplier2', 'f', [168]),
    ('DmgMultiplier3', 'f', [169]),
    ('MinFactionId', 'i', [170]),
    ('MinReputation', 'i', [171]),
    ('RequiredAuraVision', 'i', [172]),
    ('EffectBonusCoefficient1', 'f', []),
    ('EffectBonusCoefficient2', 'f', []),
    ('EffectBonusCoefficient3', 'f', []),
    ('EffectBonusCoefficientFromAP1', 'f', []),
    ('EffectBonusCoefficientFromAP2', 'f', []),
    ('EffectBonusCoefficientFromAP3', 'f', []),
    ('IsServerSide', 'i', []),
    ('AttributesServerside', 'i', []),
]
assert len(DB_FIELDS) == 159, len(DB_FIELDS)
assert len({f[0].lower() for f in DB_FIELDS}) == len(DB_FIELDS), "DB_FIELDS 列名重复"

# 规范列顺序（= DB_FIELDS 顺序）；连库时按列名 SELECT，所以数据库里列顺序变了也不受影响
COL_NAMES = [f[0] for f in DB_FIELDS]
FLOAT_COLS = {i for i, f in enumerate(DB_FIELDS) if f[1] == "f"}
STRING_COLS = {i for i, f in enumerate(DB_FIELDS) if f[1] == "s"}
# DB 列序号 -> DBC 字段序号（0-based）。空 list = 服务端独有，不写 DBC。
MAPPING = [(i, list(f[2])) for i, f in enumerate(DB_FIELDS)]

DBC_FIELDS = 173
DBC_RECSIZE = 692
F_ID = 0
F_NAME_EN = 120     # SpellName slot0 (enUS)
F_NAME_ZH = 124     # SpellName slot4 (zhCN)
F_RANK_EN = 129
F_RANK_ZH = 133
DEFAULT_LOCALE_FLAGS = 4128894   # 客户端 128/137/146/155 四个语言标志字段的常见值
# 新建记录时各语言标志字段的默认值（取全表最常见值）
DEFAULT_LOCALE_FLAGS_BY_FIELD = {128: 4128894, 137: 4128894, 146: 4128894, 155: 4128892}


def to_db_value(text, col):
    """把 DB 文本转成 DBC 里存的 32 位模式（统一按无符号保存）。"""
    if col in FLOAT_COLS:
        return struct.unpack("<I", struct.pack("<f", float(text)))[0]
    try:
        return int(text) & 0xFFFFFFFF
    except ValueError:
        return int(float(text)) & 0xFFFFFFFF


def to_signed(u):
    u &= 0xFFFFFFFF
    return u - 0x100000000 if u >= 0x80000000 else u


def db_text_of(bits, col):
    bits &= 0xFFFFFFFF
    if col in FLOAT_COLS:
        return "%.9g" % struct.unpack("<f", struct.pack("<I", bits))[0]
    return str(bits)


class SpellDbc:
    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            magic, records, fields, recsize, strsize = struct.unpack("<4sIIII", f.read(20))
            if magic != b"WDBC":
                raise ValueError("不是 WDBC 文件: %r" % magic)
            if fields != DBC_FIELDS or recsize != DBC_RECSIZE:
                raise ValueError(
                    "Spell.dbc 布局不匹配: fields=%d recsize=%d（只支持 1.12.1 的 173/692）"
                    % (fields, recsize))
            self.records = records
            self.fields = fields
            self.recsize = recsize
            self.strsize = strsize
            self.data = bytearray(f.read(records * recsize))
            self.sblock = bytearray(f.read(strsize))
        self._ids = None

    def ids(self):
        if self._ids is None:
            self._ids = [struct.unpack_from("<i", self.data, i * self.recsize)[0]
                         for i in range(self.records)]
        return self._ids

    def find(self, spell_id):
        ids = self.ids()
        lo, hi = 0, self.records - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            rid = ids[mid]
            if rid == spell_id:
                return mid
            if rid < spell_id:
                lo = mid + 1
            else:
                hi = mid - 1
        return -1

    def get(self, idx, field):
        return struct.unpack_from("<i", self.data, idx * self.recsize + field * 4)[0]

    def set(self, idx, field, value):
        struct.pack_into("<i", self.data, idx * self.recsize + field * 4, value)

    def get_u(self, idx, field):
        """按无符号 32 位读（掩码/标志位字段用）。"""
        return struct.unpack_from("<I", self.data, idx * self.recsize + field * 4)[0]

    def set_bits(self, idx, field, bits):
        """按无符号 32 位写原始位模式（整型/浮点通用）。"""
        struct.pack_into("<I", self.data, idx * self.recsize + field * 4, bits & 0xFFFFFFFF)

    def get_float(self, idx, field):
        return struct.unpack_from("<f", self.data, idx * self.recsize + field * 4)[0]

    def set_float(self, idx, field, value):
        struct.pack_into("<f", self.data, idx * self.recsize + field * 4, float(value))

    def set_string(self, idx, field, text):
        """写字符串字段（追加到字符串块并改偏移；空串写 0）。"""
        text = "" if text is None else str(text)
        if not text:
            self.set_bits(idx, field, 0)
            return
        if self.get_string(idx, field) == text:
            return
        self.set_bits(idx, field, self._append_string(text))

    def get_string(self, idx, field):
        off = self.get(idx, field)
        if off <= 0 or off >= len(self.sblock):
            return ""
        end = self.sblock.find(b"\x00", off)
        if end < 0:
            end = len(self.sblock)
        return bytes(self.sblock[off:end]).decode("utf-8", "replace")

    def _append_string(self, text):
        off = len(self.sblock)
        self.sblock.extend(text.encode("utf-8") + b"\x00")
        return off

    def save(self, path=None):
        path = path or self.path
        self._ids = None
        with open(path, "wb") as f:
            f.write(struct.pack("<4sIIII", b"WDBC", self.records, self.fields,
                                self.recsize, len(self.sblock)))
            f.write(self.data)
            f.write(self.sblock)

    # ---------- 复制记录 ----------
    def copy_record(self, src_idx, new_id):
        """整条复制一条已有记录（含 Description/ToolTip/语言标志等全部字段）为新 Id。
        字符串偏移直接沿用同一字符串块，合法；后续 set_string 会追加新串，不影响源记录。"""
        new_id = int(new_id)
        if self.find(new_id) >= 0:
            raise ValueError("Id %d 在 Spell.dbc 里已存在" % new_id)
        rec = bytearray(self.data[src_idx * self.recsize:(src_idx + 1) * self.recsize])
        struct.pack_into("<i", rec, 0, new_id)
        ids = self.ids()
        pos = 0
        while pos < self.records and ids[pos] < new_id:
            pos += 1
        self.data[pos * self.recsize:pos * self.recsize] = rec
        self.records += 1
        self._ids = None
        return pos

    # ---------- 新建记录 ----------
    def add_record_from_row(self, row, zh_name=None, en_name=None, rank_zh=None):
        """用 spell_template 的一行（159 个文本值）新建一条 DBC 记录。
        返回新记录索引；Id 已存在会抛 ValueError。"""
        sid = int(row[0])
        if self.find(sid) >= 0:
            raise ValueError("Id %d 在 Spell.dbc 里已存在" % sid)
        rec = bytearray(self.recsize)

        # 客户端独有的 4 个语言标志字段（DB 里没有）。填全表各字段最常见值，
        # 之前手工克隆 20424 -> 50000 实测能正常显示。
        for _flag_field, _flag_val in DEFAULT_LOCALE_FLAGS_BY_FIELD.items():
            struct.pack_into("<i", rec, _flag_field * 4, _flag_val)

        # 先填 152 个共享数值字段（字符串列单独在下面按语言槽处理）
        for col, fields in MAPPING:
            if not fields or col in STRING_COLS:
                continue
            if col == 140:
                u = int(row[col]) & 0xFFFFFFFFFFFFFFFF
                struct.pack_into("<i", rec, 161 * 4, to_signed(u & 0xFFFFFFFF))
                struct.pack_into("<i", rec, 162 * 4, to_signed((u >> 32) & 0xFFFFFFFF))
                continue
            struct.pack_into("<i", rec, fields[0] * 4, to_signed(to_db_value(row[col], col)))

        # 再填 8 个语言槽的 Name / Rank（DB 里对应列非空才写）
        for k in range(8):
            text = row[119 + k]
            if text:
                struct.pack_into("<i", rec, (120 + k) * 4, self._append_string(text))
            text = row[127 + k]
            if text:
                struct.pack_into("<i", rec, (129 + k) * 4, self._append_string(text))
        if en_name:
            struct.pack_into("<i", rec, F_NAME_EN * 4, self._append_string(en_name))
        if zh_name:
            struct.pack_into("<i", rec, F_NAME_ZH * 4, self._append_string(zh_name))
        elif not row[123]:   # DB 里 SpellName5(zhCN) 为空时，用英文名兜底，避免客户端空白
            fallback = en_name or row[119]
            if fallback:
                struct.pack_into("<i", rec, F_NAME_ZH * 4, self._append_string(fallback))
        if rank_zh:
            struct.pack_into("<i", rec, F_RANK_ZH * 4, self._append_string(rank_zh))

        # 按 Id 升序插入
        ids = self.ids()
        pos = 0
        while pos < self.records and ids[pos] < sid:
            pos += 1
        self.data[pos * self.recsize:pos * self.recsize] = rec
        self.records += 1
        self._ids = None
        return pos


def parse_tsv(path):
    rows = {}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            parts = line.split("\t")
            if len(parts) != 159:
                raise ValueError("TSV 列数不对: %d（应为 159）" % len(parts))
            rows[int(parts[0])] = parts
    return rows


# ======================= spell_template 结构兼容性校验 =======================
def _type_kind(ctype):
    ct = str(ctype).lower()
    if any(k in ct for k in ("char", "text", "enum", "set")):
        return "s"
    if any(k in ct for k in ("float", "double", "decimal")):
        return "f"
    if any(k in ct for k in ("int", "bit", "bool")):
        return "i"
    return "?"


def check_table_meta(meta):
    """对比 SHOW COLUMNS 结果与 DB_FIELDS。meta: [(列名, 列类型), ...]。
    按列名匹配：数据库列重排不影响；多出的列忽略；缺列或类型冲突时 ok=False。"""
    by_lower = {str(r[0]).lower(): (r[0], r[1]) for r in meta}
    missing = []
    type_mismatch = []
    actual_order = []
    for name, tchar, fields in DB_FIELDS:
        hit = by_lower.get(name.lower())
        if hit is None:
            missing.append((name, list(fields)))
            continue
        actual_name, actual_type = hit
        actual_order.append(str(actual_name).lower())
        kind = _type_kind(actual_type)
        want_kind = "i" if tchar == "L" else tchar   # "L" = uint64 拆两个 32 位
        if kind != "?" and kind != want_kind:
            type_mismatch.append((actual_name, want_kind, actual_type))
    spec_lower = {f[0].lower() for f in DB_FIELDS}
    extra = [(r[0], r[1]) for r in meta if str(r[0]).lower() not in spec_lower]
    db_order = [str(r[0]).lower() for r in meta if str(r[0]).lower() in spec_lower]
    return {"ok": not missing and not type_mismatch, "missing": missing, "extra": extra,
            "type_mismatch": type_mismatch, "reordered": actual_order != db_order,
            "spec_count": len(DB_FIELDS), "db_count": len(meta)}


def format_schema_report(report):
    lines = []
    if report["missing"]:
        lines.append("缺少列（spell_template 里找不到）：")
        for name, fields in report["missing"]:
            if fields:
                lines.append("  - %s（映射到 DBC 字段 %s）" % (name, fields))
            else:
                lines.append("  - %s（服务端独有列）" % name)
    if report["type_mismatch"]:
        want_txt = {"i": "整数", "f": "浮点", "s": "字符串"}
        lines.append("列类型与预期不符：")
        for name, want, got in report["type_mismatch"]:
            lines.append("  - %s：工具预期 %s，数据库实际 %s" % (name, want_txt.get(want, want), got))
    if report["extra"]:
        lines.append("数据库多出的列（工具忽略，不影响使用）：%s"
                     % ", ".join("%s(%s)" % (n, t) for n, t in report["extra"]))
    if report["reordered"]:
        lines.append("列顺序与内置声明不同（按列名读取，不影响使用）")
    return "\n".join(lines)


def schema_error_message(report):
    detail = format_schema_report(report)
    return ("spell_template 结构与工具内置的 DB_FIELDS 不一致：\n%s\n\n"
            "如果 CMaNGOS 更新了 spell_template：请对照服务端 src/game/Server/SQLStorages.cpp 的 "
            "SpellEntryfmt，修改 tools/dbc/spell_dbc_core.py 顶部的 DB_FIELDS（步骤见 README）。"
            % detail)


def check_schema(host, port, user, password, database, timeout=8):
    """连库读取 SHOW COLUMNS 并与 DB_FIELDS 对比，返回 report（见 check_table_meta）。"""
    meta = fetch_table_meta(host, port, user, password, database, timeout=timeout)
    return check_table_meta(meta)


def _prepare_select(meta):
    """校验表结构，并按 DB_FIELDS 规范顺序生成 SELECT 表达式（按列名取列，适配列重排/多余列）。"""
    report = check_table_meta(meta)
    if not report["ok"]:
        raise ValueError(schema_error_message(report))
    by_lower = {str(n).lower(): n for n, _t in meta}
    parts = []
    for name, tchar, _fields in DB_FIELDS:
        actual = by_lower[name.lower()]
        if tchar == "f":
            parts.append("ROUND(`%s`,99)" % actual)
        else:
            parts.append("`%s`" % actual)
    return parts


def fetch_rows_from_db(host, port, user, password, database, timeout=8):
    """从 MySQL 读整张 spell_template，返回 {id: [len(DB_FIELDS) 个文本值]}（规范列顺序）。
    浮点列用 ROUND(col,99) 输出，避免文本精度丢失（借鉴 vmangos/DBCGenerator）。
    表结构不匹配 DB_FIELDS 时抛 ValueError，并给出缺列/类型不符明细。"""
    import pymysql
    conn = pymysql.connect(host=host, port=int(port), user=user, password=password,
                           database=database, charset="utf8mb4", connect_timeout=timeout)
    try:
        cur = conn.cursor()
        cur.execute("SHOW COLUMNS FROM spell_template")
        meta = [(r[0], r[1]) for r in cur.fetchall()]
        parts = _prepare_select(meta)
        sql = "SELECT %s FROM spell_template ORDER BY Id" % ",".join(parts)
        cur.execute(sql)
        rows = {}
        for r in cur.fetchall():
            rows[int(r[0])] = _row_to_texts(r)
        return rows
    finally:
        conn.close()


def compare(dbc, rows, only_id=None):
    """返回 (diffs, missing_in_dbc, missing_in_db)
    diffs: {spell_id: [(col, dbc_field, db_val, dbc_val), ...]} 仅 152 个共享数值字段
    missing_in_dbc: [(id, SpellName, IsServerSide)]
    """
    diffs = {}
    missing_in_dbc = []
    for sid, row in rows.items():
        if only_id and sid != only_id:
            continue
        idx = dbc.find(sid)
        if idx < 0:
            missing_in_dbc.append((sid, row[119], row[157]))
            continue
        row_diff = []
        for col, fields in MAPPING:
            if not fields or col in STRING_COLS:
                continue
            if col == 140:
                u = int(row[col]) & 0xFFFFFFFFFFFFFFFF
                got_lo = dbc.get(idx, 161) & 0xFFFFFFFF
                got_hi = dbc.get(idx, 162) & 0xFFFFFFFF
                if (u & 0xFFFFFFFF) != got_lo or ((u >> 32) & 0xFFFFFFFF) != got_hi:
                    row_diff.append((col, 161, row[col], "%d/%d" % (got_lo, got_hi)))
                continue
            want = to_db_value(row[col], col)
            got = dbc.get(idx, fields[0]) & 0xFFFFFFFF
            if want != got:
                row_diff.append((col, fields[0], db_text_of(want, col), db_text_of(got, col)))
        if row_diff:
            diffs[sid] = row_diff
    db_ids = set(rows)
    missing_in_db = [i for i in dbc.ids() if i not in db_ids]
    return diffs, missing_in_dbc, missing_in_db


def apply_sync(dbc, rows, only_id=None):
    """把 DB 的 152 个共享数值字段回写进 Spell.dbc（不动字符串/客户端独有字段）。
    返回 (updated_spells, changed_fields, skipped_missing)。"""
    updated = 0
    changed_fields = 0
    skipped_missing = 0
    for sid, row in rows.items():
        if only_id and sid != only_id:
            continue
        idx = dbc.find(sid)
        if idx < 0:
            skipped_missing += 1
            continue
        touched = False
        for col, fields in MAPPING:
            if not fields or col in STRING_COLS:
                continue
            if col == 140:
                u = int(row[col]) & 0xFFFFFFFFFFFFFFFF
                lo, hi = to_signed(u & 0xFFFFFFFF), to_signed((u >> 32) & 0xFFFFFFFF)
                if dbc.get(idx, 161) != lo:
                    dbc.set(idx, 161, lo); touched = True; changed_fields += 1
                if dbc.get(idx, 162) != hi:
                    dbc.set(idx, 162, hi); touched = True; changed_fields += 1
                continue
            want = to_db_value(row[col], col)
            if (dbc.get(idx, fields[0]) & 0xFFFFFFFF) != want:
                dbc.set(idx, fields[0], to_signed(want))
                touched = True
                changed_fields += 1
        if touched:
            updated += 1
    return updated, changed_fields, skipped_missing


# ---------------- MPQ 打包 ----------------
def collect_dbc_entries(dbc_dir):
    """dbc\\ 根目录 *.dbc -> DBFilesClient\\*.dbc；子目录按相对路径原样放。"""
    entries = []
    for root, _dirs, files in os.walk(dbc_dir):
        for name in sorted(files):
            low = name.lower()
            if name.startswith(".") or low.endswith((".tmp", ".bak")) or ".bak" in low:
                continue
            full = os.path.join(root, name)
            rel = os.path.relpath(full, dbc_dir).split(os.sep)
            if len(rel) == 1 and low.endswith(".dbc"):
                arc = "DBFilesClient\\" + name
            else:
                arc = "\\".join(rel)
            entries.append((arc, full))
    return entries


def pack_patch(dbc_dir, out_path):
    """用内置的纯标准库 MPQ 写入器把 dbc\\ 打成 out_path。返回 (文件数, 字节数)。"""
    import mpq
    entries = collect_dbc_entries(dbc_dir)
    if not entries:
        raise ValueError("dbc 目录里没有可打包的文件: %s" % dbc_dir)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    count, size = mpq.build_mpq(out_path, entries)
    return count, size


def verify_patch(mpq_path, check_ids=()):
    """从 MPQ 回读 DBFilesClient\\Spell.dbc，返回 (records, fields, recsize, found_ids)。"""
    import mpq as mpqmod
    archive = mpqmod.MPQArchive(mpq_path)
    raw = archive.read_file("DBFilesClient\\Spell.dbc")
    magic, records, fields, recsize, strsize = struct.unpack("<4sIIII", raw[:20])
    if magic != b"WDBC":
        raise ValueError("MPQ 里的 Spell.dbc 头不对")
    data = raw[20:20 + records * recsize]
    ids = [struct.unpack_from("<i", data, i * recsize)[0] for i in range(records)]
    found = {sid: (sid in ids) for sid in check_ids}
    return records, fields, recsize, found


def verify_dbc_in_patch(mpq_path, dbc_name):
    """从 MPQ 回读指定 DBFilesClient\\<dbc_name> 的文件头，返回 (records, fields, recsize)；
    MPQ 里没有该文件返回 None。"""
    import mpq as mpqmod
    archive = mpqmod.MPQArchive(mpq_path)
    try:
        raw = archive.read_file("DBFilesClient\\" + dbc_name)
    except Exception:
        return None
    if len(raw) < 20:
        raise ValueError("MPQ 里的 %s 太小" % dbc_name)
    magic, records, fields, recsize, _strsize = struct.unpack("<4sIIII", raw[:20])
    if magic != b"WDBC":
        raise ValueError("MPQ 里的 %s 头不对" % dbc_name)
    return records, fields, recsize


# ======================= 字段元数据（编辑器用） =======================
DBC_FIELD_NAMES = [""] * DBC_FIELDS
for _col, _fields in MAPPING:
    if len(_fields) == 1:
        DBC_FIELD_NAMES[_fields[0]] = COL_NAMES[_col]
DBC_FIELD_NAMES[161] = "SpellFamilyFlagsLow"
DBC_FIELD_NAMES[162] = "SpellFamilyFlagsHigh"
DBC_FIELD_NAMES[116] = "SpellVisual2"
DBC_FIELD_NAMES[128] = "NameLangFlags"
DBC_FIELD_NAMES[137] = "RankLangFlags"
for _k in range(8):
    DBC_FIELD_NAMES[138 + _k] = "Description%d" % (_k + 1)
DBC_FIELD_NAMES[146] = "DescLangFlags"
for _k in range(8):
    DBC_FIELD_NAMES[147 + _k] = "ToolTip%d" % (_k + 1)
DBC_FIELD_NAMES[155] = "TipLangFlags"
assert all(DBC_FIELD_NAMES), [i for i, n in enumerate(DBC_FIELD_NAMES) if not n]

# DBC 里存字符串偏移的字段：名称/等级各 8 槽（DB 也有）+ 说明/提示各 8 槽（DB 没有）
DBC_STRING_FIELDS = {f for col, fields in MAPPING if col in STRING_COLS for f in fields}
DBC_STRING_FIELDS |= set(range(138, 146)) | set(range(147, 155))
# DBC 里按 float 存的字段（与 DB 浮点列对应）
DBC_FLOAT_FIELDS = {fields[0] for col, fields in MAPPING
                    if col in FLOAT_COLS and len(fields) == 1}
assert len(DBC_STRING_FIELDS) == 32 and len(DBC_FLOAT_FIELDS) == 16, (
    len(DBC_STRING_FIELDS), len(DBC_FLOAT_FIELDS))

# 字段中文短名（仅用于界面显示）
_ZH = {
    "Id": "技能ID", "SpellName": "名称1", "School": "系", "Category": "分类", "CastUI": "施法UI",
    "Dispel": "驱散类型", "Mechanic": "机制",
    "Attributes": "属性", "AttributesEx": "属性Ex", "AttributesEx2": "属性Ex2",
    "AttributesEx3": "属性Ex3", "AttributesEx4": "属性Ex4",
    "Stances": "姿态要求", "StancesNot": "禁止姿态", "Targets": "目标类型",
    "TargetCreatureType": "目标生物类型", "RequiresSpellFocus": "需要施法焦点",
    "CasterAuraState": "施法者光环状态", "TargetAuraState": "目标光环状态",
    "CastingTimeIndex": "施法时间", "RecoveryTime": "冷却时间",
    "CategoryRecoveryTime": "分类冷却", "InterruptFlags": "打断标志",
    "AuraInterruptFlags": "光环打断标志", "ChannelInterruptFlags": "引导打断标志",
    "ProcFlags": "触发标志", "ProcChance": "触发几率", "ProcCharges": "触发次数",
    "MaxLevel": "最大等级", "BaseLevel": "基础等级", "SpellLevel": "技能等级",
    "DurationIndex": "持续时间", "PowerType": "资源类型", "ManaCost": "法力消耗",
    "ManaCostPerlevel": "每级法力", "ManaPerSecond": "每秒法力",
    "ManaPerSecondPerLevel": "每级每秒法力", "RangeIndex": "射程", "Speed": "飞行速度",
    "ModalNextSpell": "后续技能", "StackAmount": "堆叠数量",
    "EquippedItemClass": "装备类型", "EquippedItemSubClassMask": "装备子类掩码",
    "EquippedItemInventoryTypeMask": "装备部位掩码",
    "SpellVisual": "视觉", "SpellVisual2": "视觉2", "SpellIconID": "图标",
    "ActiveIconID": "激活图标", "SpellPriority": "优先级",
    "ManaCostPercentage": "法力消耗百分比", "StartRecoveryCategory": "起手恢复分类",
    "StartRecoveryTime": "起手恢复时间", "MaxTargetLevel": "最大目标等级",
    "SpellFamilyName": "技能系", "SpellFamilyFlags": "技能系标志",
    "MaxAffectedTargets": "最大目标数", "DmgClass": "伤害类型",
    "PreventionType": "预防类型", "StanceBarOrder": "姿态栏顺序",
    "MinFactionId": "最低阵营", "MinReputation": "最低声望",
    "RequiredAuraVision": "需要光环视觉",
    "IsServerSide": "仅服务端", "AttributesServerside": "服务端属性",
    "NameLangFlags": "名称语言标志", "RankLangFlags": "等级语言标志",
    "DescLangFlags": "说明语言标志", "TipLangFlags": "提示语言标志",
}
_ZH_PREFIX = [
    ("EffectBonusCoefficientFromAP", "效果%s攻强系数"),
    ("EffectBonusCoefficient", "效果%s法强系数"),
    ("EffectRealPointsPerLevel", "效果%s每级实数点"),
    ("EffectPointsPerComboPoint", "效果%s每连击点"),
    ("EffectImplicitTargetA", "效果%s目标A"),
    ("EffectImplicitTargetB", "效果%s目标B"),
    ("EffectApplyAuraName", "效果%s光环类型"),
    ("EffectDicePerLevel", "效果%s每级骰"),
    ("EffectTriggerSpell", "效果%s触发技能"),
    ("EffectMultipleValue", "效果%s倍率"),
    ("EffectChainTarget", "效果%s连锁目标"),
    ("EffectRadiusIndex", "效果%s半径"),
    ("EffectBasePoints", "效果%s基础点数"),
    ("EffectBaseDice", "效果%s基础骰"),
    ("EffectDieSides", "效果%s骰面数"),
    ("EffectAmplitude", "效果%s周期"),
    ("EffectMechanic", "效果%s机制"),
    ("EffectItemType", "效果%s物品"),
    ("EffectMiscValue", "效果%s杂项值"),
    ("Effect", "效果%s"),
    ("ReagentCount", "材料%s数量"), ("Reagent", "材料%s"),
    ("DmgMultiplier", "伤害倍率%s"), ("Totem", "图腾%s"),
    ("SpellName", "名称槽%s"), ("Rank", "等级槽%s"),
    ("Description", "说明槽%s"), ("ToolTip", "提示槽%s"),
]


def _label_of(name):
    zh = _ZH.get(name)
    if zh:
        return "%s · %s" % (zh, name)
    for prefix, fmt in _ZH_PREFIX:
        if name.startswith(prefix):
            suffix = name[len(prefix):]
            if suffix.isdigit():
                return "%s · %s" % (fmt % suffix, name)
    return name


_LOCALE_SLOT_NAMES = {0: "英文 enUS", 4: "中文 zhCN"}


def _slot_name(k):
    return _LOCALE_SLOT_NAMES.get(k, "语言槽%d" % (k + 1))


def _mk_item(kind, label, col=None, field=None, fields=None):
    if kind == "shared64":
        itype = "u64"
    elif kind in ("shared", "db"):
        itype = "float" if col in FLOAT_COLS else ("str" if col in STRING_COLS else "int")
    elif kind == "shared_str":
        itype = "str"
    elif kind == "dbc":
        itype = "str" if field in DBC_STRING_FIELDS else (
            "float" if field in DBC_FLOAT_FIELDS else "int")
    else:
        itype = "int"
    col_name = None
    if col is not None and 0 <= col < len(COL_NAMES):
        col_name = COL_NAMES[col]
    enum_id = spell_enums.get_field_enum(col_name, field)
    return {"kind": kind, "label": label, "col": col, "field": field,
            "fields": fields, "type": itype, "enum": enum_id}


def _build_editor_layout():
    """构建编辑器字段分组。按 DB_FIELDS 的列名引用字段（不再依赖硬编码列序号）：
    - DB_FIELDS 新增列但没写进分组 → 自动归入「数据库新增 / 未分组字段」
    - DB_FIELDS 删掉列 → 分组里自动跳过；被删列原来映射的 DBC 字段自动归入「仅 DBC」区
    - 客户端 DBC 布局固定，173 个 DBC 字段始终全部出现在界面上"""
    sections = []
    used_cols = set()
    used_fields = set()

    def mark(col=None, fields=()):
        if col is not None:
            used_cols.add(col)
        for f in fields:
            used_fields.add(f)

    def by_name(name):
        low = name.lower()
        for i, f in enumerate(DB_FIELDS):
            if f[0].lower() == low:
                return i
        return None

    def shared(name, label=None):
        col = by_name(name)
        if col is None:
            return None
        fields = MAPPING[col][1]
        if len(fields) != 1 or col in STRING_COLS:
            return None
        mark(col, fields)
        return _mk_item("shared", label or _label_of(COL_NAMES[col]), col=col, field=fields[0])

    def shared64(name="SpellFamilyFlags"):
        col = by_name(name)
        if col is None or len(MAPPING[col][1]) != 2:
            return None
        mark(col, MAPPING[col][1])
        return _mk_item("shared64", _label_of(COL_NAMES[col]), col=col,
                        fields=list(MAPPING[col][1]))

    def shared_str(name, label):
        col = by_name(name)
        if col is None or col not in STRING_COLS:
            return None
        fields = MAPPING[col][1]
        if len(fields) != 1:
            return None
        mark(col, fields)
        return _mk_item("shared_str", label, col=col, field=fields[0])

    def db_only(name, label=None):
        col = by_name(name)
        if col is None:
            return None
        mark(col)
        return _mk_item("db", label or _label_of(COL_NAMES[col]), col=col)

    def dbc_only(field, label=None):
        mark(fields=[field])
        return _mk_item("dbc", label or _label_of(DBC_FIELD_NAMES[field]), field=field)

    def auto_item(col):
        fields = list(DB_FIELDS[col][2])
        mark(col, fields)
        if not fields:
            return _mk_item("db", _label_of(COL_NAMES[col]), col=col)
        if len(fields) == 2:
            return _mk_item("shared64", _label_of(COL_NAMES[col]), col=col, fields=list(fields))
        if col in STRING_COLS:
            return _mk_item("shared_str", _label_of(COL_NAMES[col]), col=col, field=fields[0])
        return _mk_item("shared", _label_of(COL_NAMES[col]), col=col, field=fields[0])

    def clean(items):
        return [x for x in items if x is not None]

    # 1. 常用文本
    sections.append(("文本（名称 / 等级 / 说明 / 提示）", clean([
        shared_str("SpellName", "名称 · 英文 enUS"),
        shared_str("SpellName5", "名称 · 中文 zhCN"),
        shared_str("Rank1", "等级 · 英文 enUS"),
        shared_str("Rank5", "等级 · 中文 zhCN"),
        dbc_only(138, "说明 · 英文 enUS"),
        dbc_only(142, "说明 · 中文 zhCN"),
        dbc_only(147, "提示 · 英文 enUS"),
        dbc_only(151, "提示 · 中文 zhCN"),
    ])))

    # 2. 其他语言槽
    items = []
    for k in (1, 2, 3, 5, 6, 7):
        items.append(shared_str("SpellName%d" % (k + 1), "名称 · %s" % _slot_name(k)))
    for k in (1, 2, 3, 5, 6, 7):
        items.append(shared_str("Rank%d" % (k + 1), "等级 · %s" % _slot_name(k)))
    for k in (1, 2, 3, 5, 6, 7):
        items.append(dbc_only(138 + k, "说明 · %s" % _slot_name(k)))
    for k in (1, 2, 3, 5, 6, 7):
        items.append(dbc_only(147 + k, "提示 · %s" % _slot_name(k)))
    sections.append(("其他语言槽（zhCN 客户端只显示第 5 槽）", clean(items)))

    # 3. 基础信息
    items = []
    id_col = by_name("Id")
    if id_col is not None:
        mark(id_col, MAPPING[id_col][1])
        items.append(_mk_item("id", _label_of("Id"), col=id_col))
    for name in ("School", "Category", "CastUI", "Dispel", "Mechanic"):
        items.append(shared(name))
    items.append(shared("SpellVisual"))
    items.append(dbc_only(116))
    for name in ("SpellIconID", "ActiveIconID", "SpellPriority", "SpellFamilyName"):
        items.append(shared(name))
    items.append(shared64("SpellFamilyFlags"))
    for name in ("MaxLevel", "BaseLevel", "SpellLevel", "MaxTargetLevel", "MaxAffectedTargets",
                 "DmgClass", "PreventionType", "StanceBarOrder",
                 "DmgMultiplier1", "DmgMultiplier2", "DmgMultiplier3",
                 "MinFactionId", "MinReputation", "RequiredAuraVision"):
        items.append(shared(name))
    sections.append(("基础信息", clean(items)))

    # 4. 属性与标志
    items = []
    for name in ("Attributes", "AttributesEx", "AttributesEx2", "AttributesEx3", "AttributesEx4",
                 "Stances", "StancesNot", "Targets", "TargetCreatureType",
                 "RequiresSpellFocus", "CasterAuraState", "TargetAuraState",
                 "InterruptFlags", "AuraInterruptFlags", "ChannelInterruptFlags",
                 "ProcFlags", "ProcChance", "ProcCharges"):
        items.append(shared(name))
    for f in (128, 137, 146, 155):
        items.append(dbc_only(f))
    sections.append(("属性与标志", clean(items)))

    # 5. 消耗 / 施法 / 范围
    items = [shared(name) for name in (
        "CastingTimeIndex", "RecoveryTime", "CategoryRecoveryTime",
        "ManaCostPercentage", "StartRecoveryCategory", "StartRecoveryTime",
        "PowerType", "ManaCost", "ManaCostPerlevel", "ManaPerSecond",
        "ManaPerSecondPerLevel", "RangeIndex", "DurationIndex", "Speed",
        "ModalNextSpell", "StackAmount", "Totem1", "Totem2")]
    sections.append(("消耗 / 施法 / 范围", clean(items)))

    # 6. 材料与装备需求
    items = [shared("Reagent%d" % k) for k in range(1, 9)]
    items += [shared("ReagentCount%d" % k) for k in range(1, 9)]
    items += [shared(name) for name in (
        "EquippedItemClass", "EquippedItemSubClassMask", "EquippedItemInventoryTypeMask")]
    sections.append(("材料与装备需求", clean(items)))

    # 7-9. 效果 1..3
    effect_fields = ("Effect", "EffectDieSides", "EffectBaseDice", "EffectDicePerLevel",
                     "EffectRealPointsPerLevel", "EffectBasePoints", "EffectMechanic",
                     "EffectImplicitTargetA", "EffectImplicitTargetB", "EffectRadiusIndex",
                     "EffectApplyAuraName", "EffectAmplitude", "EffectMultipleValue",
                     "EffectChainTarget", "EffectItemType", "EffectMiscValue",
                     "EffectTriggerSpell", "EffectPointsPerComboPoint")
    for k in (1, 2, 3):
        items = [shared("%s%d" % (base, k)) for base in effect_fields]
        sections.append(("效果 %d" % k, clean(items)))

    # 10. 服务端独有
    items = [db_only("EffectBonusCoefficient%d" % k) for k in (1, 2, 3)]
    items += [db_only("EffectBonusCoefficientFromAP%d" % k) for k in (1, 2, 3)]
    items += [db_only(name) for name in ("IsServerSide", "AttributesServerside")]
    sections.append(("服务端独有（仅 SQL）", clean(items)))

    # 兜底：DB_FIELDS 新增但未写进上面分组的列
    leftover_cols = [col for col in range(len(DB_FIELDS)) if col not in used_cols]
    if leftover_cols:
        sections.append(("数据库新增 / 未分组字段（DB_FIELDS 中未归入上面分组）",
                         [auto_item(col) for col in leftover_cols]))

    # 兜底：DBC 字段没被任何 DB 列映射（例如原列被删）→ 仍以「仅 DBC」出现在界面
    leftover_fields = sorted(set(range(DBC_FIELDS)) - used_fields)
    if leftover_fields:
        sections.append(("未映射到 SQL 的 DBC 字段（仅 DBC）",
                         [dbc_only(f) for f in leftover_fields]))
    return sections


EDITOR_SECTIONS = _build_editor_layout()


# ======================= 编辑器辅助函数 =======================
def _fmt_db_text(text, col):
    if col in FLOAT_COLS and text != "":
        try:
            return "%.9g" % float(text)
        except ValueError:
            return text
    return text


def _trunc(s, n=30):
    s = s.replace("\r", " ").replace("\n", " ")
    return s if len(s) <= n else s[:n] + "…"


def editor_item_initial(item, dbc, idx, row, copy_mode=False):
    """返回 (显示文本, 提示, 是否 DB≠DBC)。row=None 表示 SQL 无此行；idx<0 表示 DBC 无此记录。
    copy_mode=True 用于「复制为新技能」：共享数值以 SQL 行为准（保存时会同步进新 DBC 记录），
    共享字符串优先显示模板 DBC 文本（zhCN 客户端显示的就是 DBC 里的名称/等级）。"""
    kind = item["kind"]
    has_row = row is not None
    has_dbc = idx >= 0
    if kind == "id":
        val = int(row[0]) if has_row else dbc.get(idx, 0)
        return str(val), "", False
    if kind == "shared":
        col, field = item["col"], item["field"]
        if has_row:
            text = _fmt_db_text(row[col], col)
            if copy_mode:
                return text, "", False
            if has_dbc:
                bits = dbc.get_u(idx, field)
                if to_db_value(row[col], col) != bits:
                    return text, "⚠ DB≠DBC（DBC=%s）" % _trunc(db_text_of(bits, col)), True
                return text, "", False
            return text, "DBC 中无此记录（保存时新建）", False
        if has_dbc:
            return db_text_of(dbc.get_u(idx, field), col), "SQL 中无此行（仅写 DBC）", False
        return "0", "", False
    if kind == "shared_str":
        col, field = item["col"], item["field"]
        db_val = row[col] if has_row else ""
        dbc_val = dbc.get_string(idx, field) if has_dbc else ""
        if has_row:
            if copy_mode:
                if has_dbc and dbc_val:
                    return dbc_val, "", False
                return db_val, "", False
            if has_dbc:
                if db_val and dbc_val and db_val != dbc_val:
                    return db_val, "⚠ DB≠DBC（DBC=%s）" % _trunc(dbc_val), True
                return db_val, "", False
            return db_val, "DBC 中无此记录（保存时新建）", False
        if has_dbc:
            return dbc_val, "SQL 中无此行（仅写 DBC）", False
        return "", "", False
    if kind == "shared64":
        col = item["col"]
        if has_row:
            val = int(row[col]) & 0xFFFFFFFFFFFFFFFF
            text = str(val)
            if copy_mode:
                return text, "", False
            if has_dbc:
                got = dbc.get_u(idx, 161) | (dbc.get_u(idx, 162) << 32)
                if got != val:
                    return text, "⚠ DB≠DBC（DBC=%d）" % got, True
                return text, "", False
            return text, "DBC 中无此记录（保存时新建）", False
        if has_dbc:
            got = dbc.get_u(idx, 161) | (dbc.get_u(idx, 162) << 32)
            return str(got), "SQL 中无此行（仅写 DBC）", False
        return "0", "", False
    if kind == "dbc":
        field = item["field"]
        if not has_dbc:
            if field in DEFAULT_LOCALE_FLAGS_BY_FIELD:
                return str(DEFAULT_LOCALE_FLAGS_BY_FIELD[field]), "DBC 中无此记录（保存时新建）", False
            return "", "DBC 中无此记录（保存时新建）", False
        if field in DBC_STRING_FIELDS:
            return dbc.get_string(idx, field), "仅 DBC", False
        if field in DBC_FLOAT_FIELDS:
            return "%.9g" % dbc.get_float(idx, field), "仅 DBC", False
        return str(dbc.get_u(idx, field)), "仅 DBC", False
    if kind == "db":
        col = item["col"]
        if not has_row:
            return "", "SQL 中无此行", False
        return _fmt_db_text(row[col], col), "仅 SQL", False
    raise ValueError("未知字段类型: %r" % kind)


def _parse_int_text(text, label):
    s = text.strip()
    if not s:
        raise ValueError("%s：不能为空" % label)
    neg = False
    body = s
    if body[0] in "+-":
        neg = body[0] == "-"
        body = body[1:].strip()
    try:
        if body.lower().startswith("0x"):
            v = int(body, 16)
        else:
            v = int(body, 10)
    except ValueError:
        raise ValueError("%s：不是整数（%r）" % (label, text))
    return -v if neg else v


def parse_editor_value(item, text):
    """把输入框文本解析成 Python 值（str / float / int），非法输入抛 ValueError。"""
    t = item["type"]
    label = item["label"]
    if t == "str":
        return text
    if t == "float":
        s = text.strip()
        try:
            v = float(s)
        except ValueError:
            raise ValueError("%s：不是数字（%r）" % (label, text))
        try:
            struct.pack("<f", v)
        except (OverflowError, struct.error):
            raise ValueError("%s：超出 float 范围（%r）" % (label, text))
        return v
    v = _parse_int_text(text, label)
    if t == "u64":
        if v < 0 or v > 0xFFFFFFFFFFFFFFFF:
            raise ValueError("%s：超出 uint64 范围（0 ~ 18446744073709551615）" % label)
        return v
    if v < -0x80000000 or v > 0xFFFFFFFF:
        raise ValueError("%s：超出 32 位范围（-2147483648 ~ 4294967295）" % label)
    return v


def apply_dbc_changes(dbc, idx, changes):
    """changes: {dbc_field: value}，按字段类型写字符串 / float / 无符号位模式。"""
    for field, val in changes.items():
        if field in DBC_STRING_FIELDS:
            dbc.set_string(idx, field, val)
        elif field in DBC_FLOAT_FIELDS:
            dbc.set_float(idx, field, float(val))
        else:
            dbc.set_bits(idx, field, int(val) & 0xFFFFFFFF)


# ======================= SQL 单行读写 =======================
def _row_to_texts(r):
    parts = []
    for i, v in enumerate(r):
        if v is None:
            parts.append("" if i in STRING_COLS else "0")
        elif i in STRING_COLS:
            parts.append(str(v))
        elif i in FLOAT_COLS:
            parts.append(repr(float(v)))
        else:
            parts.append(str(v))
    return parts


def fetch_row_from_db(host, port, user, password, database, sid, timeout=8):
    """读单行 spell_template（规范列顺序）；不存在返回 None。"""
    import pymysql
    conn = pymysql.connect(host=host, port=int(port), user=user, password=password,
                           database=database, charset="utf8mb4", connect_timeout=timeout)
    try:
        cur = conn.cursor()
        cur.execute("SHOW COLUMNS FROM spell_template")
        meta = [(r[0], r[1]) for r in cur.fetchall()]
        parts = _prepare_select(meta)
        cur.execute("SELECT %s FROM spell_template WHERE Id=%%s" % ",".join(parts), (int(sid),))
        r = cur.fetchone()
        return None if r is None else _row_to_texts(r)
    finally:
        conn.close()


def fetch_table_meta(host, port, user, password, database, timeout=8):
    """返回 spell_template 的 [(列名, 列类型), ...]；结构校验交给 check_table_meta。"""
    import pymysql
    conn = pymysql.connect(host=host, port=int(port), user=user, password=password,
                           database=database, charset="utf8mb4", connect_timeout=timeout)
    try:
        cur = conn.cursor()
        cur.execute("SHOW COLUMNS FROM spell_template")
        return [(r[0], r[1]) for r in cur.fetchall()]
    finally:
        conn.close()


def _db_meta_map(meta):
    """校验结构并返回 {小写列名: (实际列名, 列类型)}。"""
    report = check_table_meta(meta)
    if not report["ok"]:
        raise ValueError(schema_error_message(report))
    return {str(n).lower(): (n, t) for n, t in meta}, report


def _coerce_db_value(val, ctype, name):
    """按列类型校验/修正写入值：unsigned 列负数按位转无符号；int 不超 32 位（bigint 除外）。"""
    ct = ctype.lower()
    if isinstance(val, int) and not isinstance(val, bool):
        if "unsigned" in ct and val < 0:
            val &= 0xFFFFFFFFFFFFFFFF if "bigint" in ct else 0xFFFFFFFF
        if "bigint" not in ct and val > 0xFFFFFFFF:
            raise ValueError("%s 超出列范围: %s" % (name, val))
    elif isinstance(val, float):
        if "float" not in ct and "double" not in ct:
            raise ValueError("%s 不是浮点列" % name)
    return val


def _text_to_db_value(text, col):
    if col in STRING_COLS:
        return "" if text is None else str(text)
    if col in FLOAT_COLS:
        return float(text) if text not in ("", None) else 0.0
    return int(text) if text not in ("", None) else 0


def update_db_row(host, port, user, password, database, sid, changes, timeout=8):
    """按规范列序号 UPDATE spell_template（按列名写实际列，适配列重排）。
    changes: {col_index: value}，返回影响行数。"""
    if not changes:
        return 0
    meta = fetch_table_meta(host, port, user, password, database, timeout=timeout)
    by_lower, _report = _db_meta_map(meta)
    assign = []
    vals = []
    for col, val in sorted(changes.items()):
        if col <= 0 or col >= len(DB_FIELDS):
            raise ValueError("非法列序号: %r" % col)
        spec_name = DB_FIELDS[col][0]
        name, ctype = by_lower[spec_name.lower()]
        val = _coerce_db_value(val, ctype, name)
        assign.append("`%s`=%%s" % name)
        vals.append(val)
    import pymysql
    conn = pymysql.connect(host=host, port=int(port), user=user, password=password,
                           database=database, charset="utf8mb4", connect_timeout=timeout)
    try:
        cur = conn.cursor()
        sql = "UPDATE spell_template SET %s WHERE Id=%%s" % ",".join(assign)
        affected = cur.execute(sql, vals + [int(sid)])
        conn.commit()
        return affected
    finally:
        conn.close()


def insert_db_row(host, port, user, password, database, row, changes=None, timeout=8):
    """INSERT 一整行 spell_template（复制技能用）。
    row: len(DB_FIELDS) 个文本值（row[0] 是新 Id）；changes: {col_index: value} 覆盖若干列。
    数据库里多出的列不写入（走数据库默认值）。返回影响行数。"""
    if len(row) != len(DB_FIELDS):
        raise ValueError("row 应为 %d 列，实际 %d" % (len(DB_FIELDS), len(row)))
    meta = fetch_table_meta(host, port, user, password, database, timeout=timeout)
    by_lower, _report = _db_meta_map(meta)
    changes = changes or {}
    cols_sql = []
    vals = []
    for col, (spec_name, _tchar, _fields) in enumerate(DB_FIELDS):
        name, ctype = by_lower[spec_name.lower()]
        if col in changes:
            val = changes[col]
        else:
            val = _text_to_db_value(row[col], col)
        val = _coerce_db_value(val, ctype, name)
        cols_sql.append("`%s`" % name)
        vals.append(val)
    import pymysql
    conn = pymysql.connect(host=host, port=int(port), user=user, password=password,
                           database=database, charset="utf8mb4", connect_timeout=timeout)
    try:
        cur = conn.cursor()
        sql = "INSERT INTO spell_template (%s) VALUES (%s)" % (
            ",".join(cols_sql), ",".join(["%s"] * len(vals)))
        try:
            affected = cur.execute(sql, vals)
        except pymysql.err.IntegrityError as exc:
            raise ValueError("Id %s 在 spell_template 中已存在或约束失败：%s" % (row[0], exc))
        conn.commit()
        return affected
    finally:
        conn.close()
