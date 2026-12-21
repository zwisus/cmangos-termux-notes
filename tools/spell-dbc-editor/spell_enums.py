# -*- coding: utf-8 -*-
r"""spell_enums.py —— spell_template / Spell.dbc 字段的 C++ 枚举与位标志（CMaNGOS Classic 1.12.1 / build 5875）

数据来源：Eluna-CMaNGOS-Classic 源码（同版本 MaNGOS / CMaNGOS 枚举一致）：
  src/game/Globals/SharedDefines.h        Powers / SpellSchools / Mechanics / DispelType /
                                          SpellDmgClass / SpellPreventionType / CreatureType
  src/game/Server/DBCEnums.h              SpellFamily
  src/game/Spells/SpellEffectDefines.h    SpellEffects
  src/game/Spells/SpellTargetDefines.h    SpellTarget / SpellCastTargetFlags
  src/game/Spells/SpellAuraDefines.h      AuraType / AuraState
  src/game/Spells/SpellDefines.h          SpellAttributes(Ex..Ex4) / SpellInterruptFlags /
                                          SpellAuraInterruptFlags / ShapeshiftForm / SpellAttributesServerside
  src/game/Spells/SpellMgr.h              ProcFlags
  src/game/Entities/ItemPrototype.h       ItemClass / InventoryType / ItemSubclass*

每个条目：(数值, C++ 枚举名, 中文名, 说明)
  * single（单值枚举）：数值 = 字段应填的数字
  * flags（位标志掩码）：数值 = 该标志对应的位（0x...），多个可同时勾选
字段 → 枚举的映射见文件末尾 FIELD_ENUMS。服务端版本升级导致枚举变化时，只改本文件即可。
"""

ENUMS = {}


def _add(key, title, kind, items, note="", allow_all=False, dynamic=None):
    ENUMS[key] = {
        "key": key, "title": title, "kind": kind, "items": items, "note": note,
        "allow_all": allow_all, "dynamic": dynamic,
    }


# ============================================================================
# 基础单值枚举
# ============================================================================
_add("SpellSchools", "法术系 (SpellSchools)", "single", [
    (0, "SPELL_SCHOOL_NORMAL", "物理", "物理/护甲系"),
    (1, "SPELL_SCHOOL_HOLY", "神圣", "神圣系"),
    (2, "SPELL_SCHOOL_FIRE", "火焰", "火焰系"),
    (3, "SPELL_SCHOOL_NATURE", "自然", "自然系"),
    (4, "SPELL_SCHOOL_FROST", "冰霜", "冰霜系"),
    (5, "SPELL_SCHOOL_SHADOW", "暗影", "暗影系"),
    (6, "SPELL_SCHOOL_ARCANE", "奥术", "奥术系"),
], note="School 字段填的是法术系索引 0~6（不是位掩码）")

_add("DispelType", "驱散类型 (DispelType)", "single", [
    (0, "DISPEL_NONE", "无", "不可驱散"),
    (1, "DISPEL_MAGIC", "魔法", "魔法效果"),
    (2, "DISPEL_CURSE", "诅咒", "诅咒效果"),
    (3, "DISPEL_DISEASE", "疾病", "疾病效果"),
    (4, "DISPEL_POISON", "中毒", "中毒效果"),
    (5, "DISPEL_STEALTH", "潜行", "潜行（旧，很少用）"),
    (6, "DISPEL_INVISIBILITY", "隐形", "隐形（旧，很少用）"),
    (7, "DISPEL_ALL", "全部", "全部类型（旧）"),
    (8, "DISPEL_SPE_NPC_ONLY", "仅 NPC", "仅 NPC 可驱散（旧）"),
    (9, "DISPEL_ENRAGE", "狂暴", "狂暴效果（如猎人宁神射击）"),
    (10, "DISPEL_ZG_TICKET", "ZG 门票", "祖尔格拉布门票（旧）"),
])

_add("Mechanics", "控制机制 (Mechanics)", "single", [
    (0, "MECHANIC_NONE", "无", "无控制机制"),
    (1, "MECHANIC_CHARM", "魅惑", "目标被魅惑"),
    (2, "MECHANIC_DISORIENTED", "迷惑", "目标混乱、随机移动"),
    (3, "MECHANIC_DISARM", "缴械", "目标被缴械"),
    (4, "MECHANIC_DISTRACT", "扰乱", "目标分心"),
    (5, "MECHANIC_FEAR", "恐惧", "目标恐惧逃跑"),
    (6, "MECHANIC_FUMBLE", "失误", "攻击失误（旧）"),
    (7, "MECHANIC_ROOT", "定身", "目标无法移动"),
    (8, "MECHANIC_PACIFY", "安抚", "无法攻击/施法（源码注释 0 技能使用）"),
    (9, "MECHANIC_SILENCE", "沉默", "目标无法施法"),
    (10, "MECHANIC_SLEEP", "睡眠", "目标睡眠"),
    (11, "MECHANIC_SNARE", "减速", "移动速度降低"),
    (12, "MECHANIC_STUN", "昏迷", "目标无法行动"),
    (13, "MECHANIC_FREEZE", "冰冻", "目标被冰冻"),
    (14, "MECHANIC_KNOCKOUT", "击昏", "目标被击昏"),
    (15, "MECHANIC_BLEED", "流血", "流血效果"),
    (16, "MECHANIC_BANDAGE", "绷带", "绷带相关"),
    (17, "MECHANIC_POLYMORPH", "变形", "变形术"),
    (18, "MECHANIC_BANISH", "放逐", "放逐目标"),
    (19, "MECHANIC_SHIELD", "护盾", "护盾类（如圣盾/寒冰屏障）"),
    (20, "MECHANIC_SHACKLE", "枷锁", "束缚（如禁锢亡灵）"),
    (21, "MECHANIC_MOUNT", "坐骑", "坐骑相关"),
    (22, "MECHANIC_PERSUADE", "说服", "说服（源码注释 0 技能使用）"),
    (23, "MECHANIC_TURN", "转向", "强制目标转向"),
    (24, "MECHANIC_HORROR", "恐惧（Horror）", "恐惧类机制"),
    (25, "MECHANIC_INVULNERABILITY", "无敌", "无敌"),
    (26, "MECHANIC_INTERRUPT", "打断", "打断施法"),
    (27, "MECHANIC_DAZE", "眩晕（Daze）", "眩晕（被击下马类）"),
    (28, "MECHANIC_DISCOVERY", "发现", "发现"),
    (29, "MECHANIC_IMMUNE_SHIELD", "免疫护盾", "免疫护盾（如圣盾/寒冰屏障）"),
    (30, "MECHANIC_SAPPED", "闷棍（Sapped）", "闷棍/击晕"),
])

_add("Powers", "资源类型 (Powers)", "single", [
    (0, "POWER_MANA", "法力", "法力值"),
    (1, "POWER_RAGE", "怒气", "怒气值"),
    (2, "POWER_FOCUS", "集中值", "集中值（宠物）"),
    (3, "POWER_ENERGY", "能量", "能量值"),
    (4, "POWER_HAPPINESS", "快乐值", "快乐值（宠物）"),
    (-2, "POWER_HEALTH", "生命值", "生命值（POWER_HEALTH = -2，数据库里常显示为 4294967294）"),
])

_add("SpellDmgClass", "伤害类型 (SpellDmgClass)", "single", [
    (0, "SPELL_DAMAGE_CLASS_NONE", "无", "无伤害类型"),
    (1, "SPELL_DAMAGE_CLASS_MAGIC", "法术", "法术伤害"),
    (2, "SPELL_DAMAGE_CLASS_MELEE", "近战", "近战伤害"),
    (3, "SPELL_DAMAGE_CLASS_RANGED", "远程", "远程伤害"),
])

_add("SpellPreventionType", "预防类型 (SpellPreventionType)", "single", [
    (0, "SPELL_PREVENTION_TYPE_NONE", "无", "无预防类型"),
    (1, "SPELL_PREVENTION_TYPE_SILENCE", "沉默", "沉默类（打断施法）"),
    (2, "SPELL_PREVENTION_TYPE_PACIFY", "安抚", "安抚类（打断攻击）"),
])

_add("SpellFamily", "技能系 (SpellFamily)", "single", [
    (0, "SPELLFAMILY_GENERIC", "通用", "通用技能系"),
    (1, "SPELLFAMILY_UNK1", "事件/节日", "事件、节日（UNK1）"),
    (3, "SPELLFAMILY_MAGE", "法师", "法师技能系"),
    (4, "SPELLFAMILY_WARRIOR", "战士", "战士技能系"),
    (5, "SPELLFAMILY_WARLOCK", "术士", "术士技能系"),
    (6, "SPELLFAMILY_PRIEST", "牧师", "牧师技能系"),
    (7, "SPELLFAMILY_DRUID", "德鲁伊", "德鲁伊技能系"),
    (8, "SPELLFAMILY_ROGUE", "盗贼", "盗贼技能系"),
    (9, "SPELLFAMILY_HUNTER", "猎人", "猎人技能系"),
    (10, "SPELLFAMILY_PALADIN", "圣骑士", "圣骑士技能系"),
    (11, "SPELLFAMILY_SHAMAN", "萨满祭司", "萨满技能系"),
    (12, "SPELLFAMILY_UNK2", "未知（UNK2）", "源码未使用"),
    (13, "SPELLFAMILY_POTION", "药水", "药水技能系"),
    (15, "SPELLFAMILY_DEATHKNIGHT", "死亡骑士", "死亡骑士（1.12 占位）"),
    (17, "SPELLFAMILY_UNK3", "未知（UNK3）", "源码未使用"),
])

_add("AuraState", "光环状态 (AuraState)", "single", [
    (0, "AURA_STATE_NONE", "无", "不要求光环状态"),
    (1, "AURA_STATE_DEFENSE", "防御", "防御状态（可施放条件）"),
    (2, "AURA_STATE_HEALTHLESS_20_PERCENT", "生命低于20%", "生命值低于 20%"),
    (3, "AURA_STATE_BERSERKING", "狂暴", "狂暴（巨魔种族天赋）"),
    (4, "AURA_STATE_FROZEN", "被冰冻", "被冰冻（1.12 客户端未使用）"),
    (5, "AURA_STATE_JUDGEMENT", "审判", "审判（圣骑士）"),
    (7, "AURA_STATE_HUNTER_PARRY / ROGUE_ATTACK_FROM_STEALTH", "猎人招架 / 盗贼潜行攻击", "两个枚举同值：猎人招架、盗贼潜行攻击"),
])

# ============================================================================
# 位标志（flags）：数值 = 对应位，可多选
# ============================================================================
_add("SpellCastTargetFlags", "施法目标标志 (SpellCastTargetFlags)", "flags", [
    (0x00000001, "TARGET_FLAG_UNUSED1", "未使用1", "动态设置，1.12 技能未使用"),
    (0x00000002, "TARGET_FLAG_UNIT", "单位", "目标为单位 GUID"),
    (0x00000004, "TARGET_FLAG_UNIT_RAID", "团队成员", "团队成员（动态设置）"),
    (0x00000008, "TARGET_FLAG_UNIT_PARTY", "小队成员", "小队成员（动态设置）"),
    (0x00000010, "TARGET_FLAG_ITEM", "物品", "目标为物品 GUID"),
    (0x00000020, "TARGET_FLAG_SOURCE_LOCATION", "源坐标", "源位置（3×float 坐标）"),
    (0x00000040, "TARGET_FLAG_DEST_LOCATION", "目标坐标", "目标位置（3×float 坐标）"),
    (0x00000080, "TARGET_FLAG_UNIT_ENEMY", "敌方单位", "可攻击的敌方单位"),
    (0x00000100, "TARGET_FLAG_UNIT_ALLY", "友方单位", "可协助的友方单位"),
    (0x00000200, "TARGET_FLAG_CORPSE_ENEMY", "敌方尸体", "敌方玩家尸体"),
    (0x00000400, "TARGET_FLAG_UNIT_DEAD", "死亡单位", "死亡单位（剥皮类）"),
    (0x00000800, "TARGET_FLAG_GAMEOBJECT", "游戏物件", "目标为游戏物件 GUID"),
    (0x00001000, "TARGET_FLAG_TRADE_ITEM", "交易物品", "交易窗口中的物品"),
    (0x00002000, "TARGET_FLAG_STRING", "字符串", "附带字符串参数"),
    (0x00004000, "TARGET_FLAG_LOCKED", "锁定目标", "已锁定目标（开锁）"),
    (0x00008000, "TARGET_FLAG_CORPSE_ALLY", "友方尸体", "友方玩家尸体"),
    (0x00010000, "TARGET_FLAG_UNIT_MINIPET", "小宠物", "非战斗宠物"),
], note="0 = 自身（TARGET_FLAG_SELF，不设置任何位）")

_add("CreatureTypeMask", "目标生物类型掩码 (CreatureType)", "flags", [
    (1 << 0, "CREATURE_TYPE_BEAST", "野兽", "CREATURE_TYPE_BEAST = 1"),
    (1 << 1, "CREATURE_TYPE_DRAGONKIN", "龙类", "CREATURE_TYPE_DRAGONKIN = 2"),
    (1 << 2, "CREATURE_TYPE_DEMON", "恶魔", "CREATURE_TYPE_DEMON = 3"),
    (1 << 3, "CREATURE_TYPE_ELEMENTAL", "元素", "CREATURE_TYPE_ELEMENTAL = 4"),
    (1 << 4, "CREATURE_TYPE_GIANT", "巨人", "CREATURE_TYPE_GIANT = 5"),
    (1 << 5, "CREATURE_TYPE_UNDEAD", "亡灵", "CREATURE_TYPE_UNDEAD = 6"),
    (1 << 6, "CREATURE_TYPE_HUMANOID", "人型", "CREATURE_TYPE_HUMANOID = 7"),
    (1 << 7, "CREATURE_TYPE_CRITTER", "小动物", "CREATURE_TYPE_CRITTER = 8"),
    (1 << 8, "CREATURE_TYPE_MECHANICAL", "机械", "CREATURE_TYPE_MECHANICAL = 9"),
    (1 << 9, "CREATURE_TYPE_NOT_SPECIFIED", "未指定", "CREATURE_TYPE_NOT_SPECIFIED = 10"),
    (1 << 10, "CREATURE_TYPE_TOTEM", "图腾", "CREATURE_TYPE_TOTEM = 11"),
], note="位 = 1 << (生物类型编号 - 1)，例如野兽=1、亡灵=32、人型=64")

_add("SpellInterruptFlags", "打断标志 (SpellInterruptFlags)", "flags", [
    (0x01, "SPELL_INTERRUPT_FLAG_MOVEMENT", "移动打断", "移动时打断施法"),
    (0x02, "SPELL_INTERRUPT_FLAG_DAMAGE_PUSHBACK", "受伤延迟", "受伤时施法条被推迟（仅玩家）"),
    (0x04, "SPELL_INTERRUPT_FLAG_STUN", "昏迷打断", "昏迷时打断施法"),
    (0x08, "SPELL_INTERRUPT_FLAG_COMBAT", "战斗打断", "进入战斗时打断施法"),
    (0x10, "SPELL_INTERRUPT_FLAG_DAMAGE_CANCELS", "受伤打断", "受到伤害时打断施法（仅玩家）"),
])

_add("SpellAuraInterruptFlags", "光环/引导打断标志 (SpellAuraInterruptFlags)", "flags", [
    (0x00000001, "AURA_INTERRUPT_FLAG_HOSTILE_ACTION", "敌对动作", "被敌对法术命中时移除"),
    (0x00000002, "AURA_INTERRUPT_FLAG_DAMAGE", "受到伤害", "受到任何伤害时移除"),
    (0x00000004, "AURA_INTERRUPT_FLAG_ACTION", "施放动作", "施放任何法术时移除"),
    (0x00000008, "AURA_INTERRUPT_FLAG_MOVING", "移动", "移动时移除"),
    (0x00000010, "AURA_INTERRUPT_FLAG_TURNING", "转向", "转向时移除"),
    (0x00000020, "AURA_INTERRUPT_FLAG_ANIM_CANCELS", "动画", "动画时移除"),
    (0x00000040, "AURA_INTERRUPT_FLAG_DISMOUNT", "下马", "下马时移除"),
    (0x00000080, "AURA_INTERRUPT_FLAG_UNDERWATER_CANCELS", "入水", "进入水中时移除"),
    (0x00000100, "AURA_INTERRUPT_FLAG_ABOVEWATER_CANCELS", "出水", "离开水中时移除"),
    (0x00000200, "AURA_INTERRUPT_FLAG_SHEATHING_CANCELS", "拔武器", "拔出武器时移除"),
    (0x00000400, "AURA_INTERRUPT_FLAG_INTERACTING", "交互", "与 NPC 交互/对话时移除"),
    (0x00000800, "AURA_INTERRUPT_FLAG_LOOTING", "拾取/使用", "采矿/使用/打开物件时移除"),
    (0x00001000, "AURA_INTERRUPT_FLAG_ATTACKING", "攻击", "攻击时移除"),
    (0x00002000, "AURA_INTERRUPT_FLAG_ITEM_USE", "使用物品", "使用物品时移除"),
    (0x00004000, "AURA_INTERRUPT_FLAG_DAMAGE_CHANNEL_DURATION", "受伤缩短引导", "受伤时缩短引导时间"),
    (0x00008000, "AURA_INTERRUPT_FLAG_SHAPESHIFTING", "变形", "变形时移除"),
    (0x00010000, "AURA_INTERRUPT_FLAG_ACTION_LATE", "延后动作", "延后施法动作时移除"),
    (0x00020000, "AURA_INTERRUPT_FLAG_MOUNTING", "上马", "上马时移除"),
    (0x00040000, "AURA_INTERRUPT_FLAG_STANDING_CANCELS", "站起", "站起时移除（吃喝/睡眠/假死）"),
    (0x00080000, "AURA_INTERRUPT_FLAG_LEAVE_WORLD", "离开世界", "传送/切换地图时移除"),
    (0x00100000, "AURA_INTERRUPT_FLAG_STEALTH_INVIS_CANCELS", "潜行/隐形", "进入潜行/隐形时移除"),
    (0x00200000, "AURA_INTERRUPT_FLAG_INVULNERABILITY_BUFF_CANCELS", "无敌增益", "获得无敌增益时移除"),
    (0x00400000, "AURA_INTERRUPT_FLAG_ENTER_WORLD", "进入世界", "进入世界时移除"),
    (0x00800000, "AURA_INTERRUPT_FLAG_PVP_ACTIVE_CANCELS", "进入PvP", "进入 PvP 战斗时移除"),
    (0x01000000, "AURA_INTERRUPT_FLAG_NON_PERIODIC_DAMAGE", "直接伤害", "受到直接伤害时移除"),
], note="AuraInterruptFlags 与 ChannelInterruptFlags 共用这一套枚举")

_add("ProcFlags", "触发标志 (ProcFlags)", "flags", [
    (0x00000001, "PROC_FLAG_HEARTBEAT", "心跳", "每次心跳"),
    (0x00000002, "PROC_FLAG_KILL", "击杀", "击杀目标（通常需经验/荣誉）"),
    (0x00000004, "PROC_FLAG_DEAL_MELEE_SWING", "近战命中", "成功近战自动攻击"),
    (0x00000008, "PROC_FLAG_TAKE_MELEE_SWING", "受到近战", "受到近战自动攻击伤害"),
    (0x00000010, "PROC_FLAG_DEAL_MELEE_ABILITY", "近战技能命中", "使用近战武器技能命中"),
    (0x00000020, "PROC_FLAG_TAKE_MELEE_ABILITY", "受到近战技能", "受到近战武器技能伤害"),
    (0x00000040, "PROC_FLAG_DEAL_RANGED_ATTACK", "远程命中", "成功远程自动攻击"),
    (0x00000080, "PROC_FLAG_TAKE_RANGED_ATTACK", "受到远程攻击", "受到远程自动攻击伤害"),
    (0x00000100, "PROC_FLAG_DEAL_RANGED_ABILITY", "远程技能命中", "使用远程武器技能命中"),
    (0x00000200, "PROC_FLAG_TAKE_RANGED_ABILITY", "受到远程技能", "受到远程武器技能伤害"),
    (0x00000400, "PROC_FLAG_DEAL_HELPFUL_ABILITY", "增益技能施放", "施放 dmgClass=none 的增益技能"),
    (0x00000800, "PROC_FLAG_TAKE_HELPFUL_ABILITY", "受到增益技能", "受到 dmgClass=none 的增益技能"),
    (0x00001000, "PROC_FLAG_DEAL_HARMFUL_ABILITY", "减益技能施放", "施放 dmgClass=none 的减益技能"),
    (0x00002000, "PROC_FLAG_TAKE_HARMFUL_ABILITY", "受到减益技能", "受到 dmgClass=none 的减益技能"),
    (0x00004000, "PROC_FLAG_DEAL_HELPFUL_SPELL", "增益法术施放", "成功施放增益法术（默认仅治疗）"),
    (0x00008000, "PROC_FLAG_TAKE_HELPFUL_SPELL", "受到增益法术", "受到增益法术命中（默认仅治疗）"),
    (0x00010000, "PROC_FLAG_DEAL_HARMFUL_SPELL", "减益法术施放", "成功施放减益法术（默认仅伤害）"),
    (0x00020000, "PROC_FLAG_TAKE_HARMFUL_SPELL", "受到减益法术", "受到减益法术命中（默认仅伤害）"),
    (0x00040000, "PROC_FLAG_DEAL_HARMFUL_PERIODIC", "周期性效果造成", "成功造成周期性效果（伤害/治疗）"),
    (0x00080000, "PROC_FLAG_TAKE_HARMFUL_PERIODIC", "受到周期性效果", "受到周期性效果"),
    (0x00100000, "PROC_FLAG_TAKE_ANY_DAMAGE", "受到任意伤害", "受到任何伤害"),
    (0x00200000, "PROC_FLAG_ON_TRAP_ACTIVATION", "陷阱激活", "陷阱触发时"),
    (0x00400000, "PROC_FLAG_MAIN_HAND_WEAPON_SWING", "主手命中", "主手近战命中"),
    (0x00800000, "PROC_FLAG_OFF_HAND_WEAPON_SWING", "副手命中", "副手近战命中"),
])

_add("SpellAttributesServerside", "服务端属性 (SpellAttributesServerside)", "flags", [
    (0x00000001, "SPELL_ATTR_SS_PREVENT_INVIS", "阻止隐身", "防止进入隐身"),
    (0x00000002, "SPELL_ATTR_SS_AOE_CAP", "范围上限", "范围效果受目标上限限制"),
    (0x00000004, "SPELL_ATTR_SS_IGNORE_EVADE", "无视逃脱", "不因目标逃脱而失效"),
    (0x00000008, "SPELL_ATTR_SS_FACING_BACK", "背对施法", "要求目标背对施法者"),
])

_add("SpellEffects", "效果类型 (SpellEffects)", "single", [
    (0, "SPELL_EFFECT_NONE", "无效果", "占位/无效果"),
    (1, "SPELL_EFFECT_INSTAKILL", "秒杀", "直接杀死目标"),
    (2, "SPELL_EFFECT_SCHOOL_DAMAGE", "法术伤害", "按法术系造成伤害"),
    (3, "SPELL_EFFECT_DUMMY", "脚本占位", "不直接生效，由核心脚本/Eluna 处理"),
    (4, "SPELL_EFFECT_PORTAL_TELEPORT", "传送门传送", "通过传送门传送到目标位置"),
    (5, "SPELL_EFFECT_TELEPORT_UNITS", "传送目标", "把目标单位传送到指定坐标"),
    (6, "SPELL_EFFECT_APPLY_AURA", "施加光环", "给目标挂光环，具体效果看 EffectApplyAuraName"),
    (7, "SPELL_EFFECT_ENVIRONMENTAL_DAMAGE", "环境伤害", "造成环境伤害（坠落/溺水/岩浆等）"),
    (8, "SPELL_EFFECT_POWER_DRAIN", "法力吸取", "抽取目标能量并转给施法者"),
    (9, "SPELL_EFFECT_HEALTH_LEECH", "生命偷取", "造成伤害并治疗施法者"),
    (10, "SPELL_EFFECT_HEAL", "治疗", "恢复目标生命值"),
    (11, "SPELL_EFFECT_BIND", "绑定墓地", "把目标灵魂绑定到当前位置（炉石/墓地）"),
    (12, "SPELL_EFFECT_PORTAL", "创建传送门", "生成传送门物件"),
    (13, "SPELL_EFFECT_RITUAL_BASE", "仪式基础", "仪式法术占位"),
    (14, "SPELL_EFFECT_RITUAL_SPECIALIZE", "仪式专精", "仪式法术占位"),
    (15, "SPELL_EFFECT_RITUAL_ACTIVATE_PORTAL", "激活仪式传送门", "开启仪式传送门"),
    (16, "SPELL_EFFECT_QUEST_COMPLETE", "完成任务", "直接完成目标的任务"),
    (17, "SPELL_EFFECT_WEAPON_DAMAGE_NOSCHOOL", "无系武器伤害", "武器伤害但不计法术系"),
    (18, "SPELL_EFFECT_RESURRECT", "复活（旧）", "复活目标（旧版）"),
    (19, "SPELL_EFFECT_ADD_EXTRA_ATTACKS", "增加额外攻击", "下一次攻击追加攻击次数"),
    (20, "SPELL_EFFECT_DODGE", "闪避", "提高闪避（技能效果）"),
    (21, "SPELL_EFFECT_EVADE", "逃脱", "让目标进入逃脱状态"),
    (22, "SPELL_EFFECT_PARRY", "招架", "提高招架"),
    (23, "SPELL_EFFECT_BLOCK", "格挡", "提高格挡"),
    (24, "SPELL_EFFECT_CREATE_ITEM", "创建物品", "在目标背包/地上生成物品"),
    (25, "SPELL_EFFECT_WEAPON", "武器伤害", "造成武器伤害"),
    (26, "SPELL_EFFECT_DEFENSE", "防御技能", "提高防御技能"),
    (27, "SPELL_EFFECT_PERSISTENT_AREA_AURA", "持久区域光环", "在目标区域生成持续区域光环"),
    (28, "SPELL_EFFECT_SUMMON", "召唤", "召唤生物/物件"),
    (29, "SPELL_EFFECT_LEAP", "跳跃", "施法者跃向目标"),
    (30, "SPELL_EFFECT_ENERGIZE", "恢复能量", "恢复法力/怒气/能量等"),
    (31, "SPELL_EFFECT_WEAPON_PERCENT_DAMAGE", "武器百分比伤害", "按武器伤害百分比造成伤害"),
    (32, "SPELL_EFFECT_TRIGGER_MISSILE", "触发飞弹", "向目标发射飞弹并触发法术"),
    (33, "SPELL_EFFECT_OPEN_LOCK", "开锁", "开锁（需要目标物品/物件）"),
    (34, "SPELL_EFFECT_SUMMON_CHANGE_ITEM", "召唤变化物品", "生成/替换物品"),
    (35, "SPELL_EFFECT_APPLY_AREA_AURA_PARTY", "小队范围光环", "对小队成员施加光环"),
    (36, "SPELL_EFFECT_LEARN_SPELL", "学习技能", "让目标学会指定技能"),
    (37, "SPELL_EFFECT_SPELL_DEFENSE", "法术防御", "提高法术防御技能"),
    (38, "SPELL_EFFECT_DISPEL", "驱散", "驱散目标身上的魔法/诅咒等"),
    (39, "SPELL_EFFECT_LANGUAGE", "语言", "让目标学会/使用某种语言"),
    (40, "SPELL_EFFECT_DUAL_WIELD", "双持", "允许双持武器"),
    (41, "SPELL_EFFECT_SUMMON_WILD", "召唤野生生物", "召唤野外生物"),
    (42, "SPELL_EFFECT_SUMMON_GUARDIAN", "召唤守护者", "召唤守护者"),
    (43, "SPELL_EFFECT_TELEPORT_UNITS_FACE_CASTER", "传送并面向施法者", "传送目标并让其面向施法者"),
    (44, "SPELL_EFFECT_SKILL_STEP", "技能提升", "提升技能等级"),
    (45, "SPELL_EFFECT_ADD_HONOR", "增加荣誉", "奖励荣誉点"),
    (46, "SPELL_EFFECT_SPAWN", "生成", "生成临时物件/生物"),
    (47, "SPELL_EFFECT_TRADE_SKILL", "商业技能", "制作类技能效果"),
    (48, "SPELL_EFFECT_STEALTH", "潜行", "使目标进入潜行"),
    (49, "SPELL_EFFECT_DETECT", "侦测", "侦测潜行/隐形"),
    (50, "SPELL_EFFECT_TRANS_DOOR", "传送门交互", "传送门物件交互"),
    (51, "SPELL_EFFECT_FORCE_CRITICAL_HIT", "强制暴击", "本次法术必定暴击"),
    (52, "SPELL_EFFECT_GUARANTEE_HIT", "必定命中", "本次法术必定命中"),
    (53, "SPELL_EFFECT_ENCHANT_ITEM", "附魔物品", "给物品附加永久附魔"),
    (54, "SPELL_EFFECT_ENCHANT_ITEM_TEMPORARY", "临时附魔物品", "给物品附加临时附魔"),
    (55, "SPELL_EFFECT_TAMECREATURE", "驯服野兽", "驯服野兽成为宠物"),
    (56, "SPELL_EFFECT_SUMMON_PET", "召唤宠物", "召唤宠物"),
    (57, "SPELL_EFFECT_LEARN_PET_SPELL", "学习宠物技能", "让宠物学会技能"),
    (58, "SPELL_EFFECT_WEAPON_DAMAGE", "武器伤害", "造成武器伤害（含攻击强度加成）"),
    (59, "SPELL_EFFECT_OPEN_LOCK_ITEM", "开锁物品", "对物品使用开锁"),
    (60, "SPELL_EFFECT_PROFICIENCY", "熟练度", "学会武器/护甲熟练"),
    (61, "SPELL_EFFECT_SEND_EVENT", "发送事件", "触发脚本事件"),
    (62, "SPELL_EFFECT_POWER_BURN", "燃烧能量", "消耗目标能量并造成伤害"),
    (63, "SPELL_EFFECT_THREAT", "威胁", "增加/降低目标仇恨"),
    (64, "SPELL_EFFECT_TRIGGER_SPELL", "触发法术", "对目标施放指定技能（EffectTriggerSpell）"),
    (65, "SPELL_EFFECT_HEALTH_FUNNEL", "生命引导", "持续抽取施法者生命治疗目标"),
    (66, "SPELL_EFFECT_POWER_FUNNEL", "能量引导", "持续抽取施法者能量给目标"),
    (67, "SPELL_EFFECT_HEAL_MAX_HEALTH", "治疗至满血", "把目标治疗到最大生命"),
    (68, "SPELL_EFFECT_INTERRUPT_CAST", "打断施法", "打断目标当前施法"),
    (69, "SPELL_EFFECT_DISTRACT", "扰乱", "让目标转向/分心"),
    (70, "SPELL_EFFECT_PULL", "拉拽", "把目标拉到施法者身边"),
    (71, "SPELL_EFFECT_PICKPOCKET", "偷窃", "对目标使用偷窃"),
    (72, "SPELL_EFFECT_ADD_FARSIGHT", "获得远视", "获得远视视野"),
    (73, "SPELL_EFFECT_SUMMON_POSSESSED", "召唤被控生物", "召唤并控制目标"),
    (74, "SPELL_EFFECT_SUMMON_TOTEM", "召唤图腾", "召唤图腾"),
    (75, "SPELL_EFFECT_HEAL_MECHANICAL", "修复机械", "治疗机械单位"),
    (76, "SPELL_EFFECT_SUMMON_OBJECT_WILD", "召唤野生物件", "生成物件"),
    (77, "SPELL_EFFECT_SCRIPT_EFFECT", "脚本效果", "由服务端脚本处理的效果"),
    (78, "SPELL_EFFECT_ATTACK", "攻击", "命令目标攻击"),
    (79, "SPELL_EFFECT_SANCTUARY", "圣域", "进入圣域/脱离战斗"),
    (80, "SPELL_EFFECT_ADD_COMBO_POINTS", "增加连击点", "增加连击点数"),
    (81, "SPELL_EFFECT_CREATE_HOUSE", "创建房屋", "未使用（旧功能）"),
    (82, "SPELL_EFFECT_BIND_SIGHT", "绑定视野", "绑定视野到目标"),
    (83, "SPELL_EFFECT_DUEL", "决斗", "发起决斗"),
    (84, "SPELL_EFFECT_STUCK", "卡死", "卡死/脱离卡死"),
    (85, "SPELL_EFFECT_SUMMON_PLAYER", "召唤玩家", "把玩家召唤过来"),
    (86, "SPELL_EFFECT_ACTIVATE_OBJECT", "激活物件", "激活游戏物件"),
    (87, "SPELL_EFFECT_SUMMON_TOTEM_SLOT1", "召唤图腾（栏位1）", "在指定图腾栏位召唤图腾"),
    (88, "SPELL_EFFECT_SUMMON_TOTEM_SLOT2", "召唤图腾（栏位2）", "在指定图腾栏位召唤图腾"),
    (89, "SPELL_EFFECT_SUMMON_TOTEM_SLOT3", "召唤图腾（栏位3）", "在指定图腾栏位召唤图腾"),
    (90, "SPELL_EFFECT_SUMMON_TOTEM_SLOT4", "召唤图腾（栏位4）", "在指定图腾栏位召唤图腾"),
    (91, "SPELL_EFFECT_THREAT_ALL", "全体威胁", "对所有目标增加威胁"),
    (92, "SPELL_EFFECT_ENCHANT_HELD_ITEM", "附魔手持物品", "给手中物品临时附魔"),
    (93, "SPELL_EFFECT_SUMMON_PHANTASM", "召唤幻象", "召唤幻象生物"),
    (94, "SPELL_EFFECT_SELF_RESURRECT", "自我复活", "死亡时自动复活"),
    (95, "SPELL_EFFECT_SKINNING", "剥皮", "剥皮相关效果"),
    (96, "SPELL_EFFECT_CHARGE", "冲锋", "冲向目标并造成伤害"),
    (97, "SPELL_EFFECT_SUMMON_CRITTER", "召唤小动物", "召唤小动物"),
    (98, "SPELL_EFFECT_KNOCK_BACK", "击退", "把目标击退"),
    (99, "SPELL_EFFECT_DISENCHANT", "分解", "分解物品"),
    (100, "SPELL_EFFECT_INEBRIATE", "醉酒", "让目标醉酒"),
    (101, "SPELL_EFFECT_FEED_PET", "喂养宠物", "喂养宠物"),
    (102, "SPELL_EFFECT_DISMISS_PET", "解散宠物", "解散宠物"),
    (103, "SPELL_EFFECT_REPUTATION", "声望", "增加声望"),
    (104, "SPELL_EFFECT_SUMMON_OBJECT_SLOT1", "召唤物件（栏位1）", "生成指定栏位物件"),
    (105, "SPELL_EFFECT_SUMMON_OBJECT_SLOT2", "召唤物件（栏位2）", "生成指定栏位物件"),
    (106, "SPELL_EFFECT_SUMMON_OBJECT_SLOT3", "召唤物件（栏位3）", "生成指定栏位物件"),
    (107, "SPELL_EFFECT_SUMMON_OBJECT_SLOT4", "召唤物件（栏位4）", "生成指定栏位物件"),
    (108, "SPELL_EFFECT_DISPEL_MECHANIC", "按机制驱散", "驱散指定机制的效果"),
    (109, "SPELL_EFFECT_SUMMON_DEAD_PET", "复活宠物", "复活死亡的宠物"),
    (110, "SPELL_EFFECT_DESTROY_ALL_TOTEMS", "摧毁所有图腾", "摧毁目标的所有图腾"),
    (111, "SPELL_EFFECT_DURABILITY_DAMAGE", "降低耐久", "降低装备耐久度"),
    (112, "SPELL_EFFECT_SUMMON_DEMON", "召唤恶魔", "召唤恶魔"),
    (113, "SPELL_EFFECT_RESURRECT_NEW", "复活", "复活目标并回复一定生命/法力"),
    (114, "SPELL_EFFECT_ATTACK_ME", "嘲讽", "强制目标攻击施法者"),
    (115, "SPELL_EFFECT_DURABILITY_DAMAGE_PCT", "按百分比降低耐久", "按百分比降低装备耐久"),
    (116, "SPELL_EFFECT_SKIN_PLAYER_CORPSE", "剥玩家尸体", "对玩家尸体使用剥皮"),
    (117, "SPELL_EFFECT_SPIRIT_HEAL", "灵魂治疗", "在灵魂状态治疗/复活"),
    (118, "SPELL_EFFECT_SKILL", "提升技能", "提升指定技能"),
    (119, "SPELL_EFFECT_APPLY_AREA_AURA_PET", "宠物范围光环", "对宠物施加范围光环"),
    (120, "SPELL_EFFECT_TELEPORT_GRAVEYARD", "传送墓地", "传送到墓地"),
    (121, "SPELL_EFFECT_NORMALIZED_WEAPON_DMG", "标准化武器伤害", "按标准化武器速度计算伤害"),
    (122, "SPELL_EFFECT_122", "未使用（122）", "占位（源码无处理）"),
    (123, "SPELL_EFFECT_SEND_TAXI", "发送航线", "开始飞行路线"),
    (124, "SPELL_EFFECT_PULL_TOWARDS", "拉向施法者", "把目标拉向施法者"),
    (125, "SPELL_EFFECT_MODIFY_THREAT_PERCENT", "按百分比修改威胁", "按百分比修改威胁值"),
    (126, "SPELL_EFFECT_126", "未使用（126）", "占位（源码无处理）"),
    (127, "SPELL_EFFECT_127", "未使用（127）", "占位（源码无处理）"),
    (128, "SPELL_EFFECT_APPLY_AREA_AURA_FRIEND", "友方范围光环", "对友方目标施加范围光环"),
    (129, "SPELL_EFFECT_APPLY_AREA_AURA_ENEMY", "敌方范围光环", "对敌方目标施加范围光环"),
], note="Effect1~3 字段的取值（0~129）")
_add("AuraType", "光环类型 (AuraType)", "single", [
    (0, "SPELL_AURA_NONE", "无光环", "占位/无光环"),
    (1, "SPELL_AURA_BIND_SIGHT", "绑定视野", "绑定视野到目标"),
    (2, "SPELL_AURA_MOD_POSSESS", "控制目标", "控制目标单位"),
    (3, "SPELL_AURA_PERIODIC_DAMAGE", "周期性伤害", "每周期造成伤害"),
    (4, "SPELL_AURA_DUMMY", "脚本占位", "不直接生效，由脚本处理"),
    (5, "SPELL_AURA_MOD_CONFUSE", "迷惑", "使目标迷惑（随机移动）"),
    (6, "SPELL_AURA_MOD_CHARM", "魅惑", "魅惑目标"),
    (7, "SPELL_AURA_MOD_FEAR", "恐惧", "使目标恐惧逃跑"),
    (8, "SPELL_AURA_PERIODIC_HEAL", "周期性治疗", "每周期恢复生命"),
    (9, "SPELL_AURA_MOD_ATTACKSPEED", "攻击速度", "修改近战攻击速度"),
    (10, "SPELL_AURA_MOD_THREAT", "威胁", "修改产生的威胁值（EffectMiscValue=法术系掩码）"),
    (11, "SPELL_AURA_MOD_TAUNT", "嘲讽", "强制目标攻击施法者"),
    (12, "SPELL_AURA_MOD_STUN", "昏迷", "使目标昏迷"),
    (13, "SPELL_AURA_MOD_DAMAGE_DONE", "造成伤害加成", "提高指定法术系伤害（MiscValue=法术系掩码）"),
    (14, "SPELL_AURA_MOD_DAMAGE_TAKEN", "承受伤害修正", "修改受到的伤害"),
    (15, "SPELL_AURA_DAMAGE_SHIELD", "伤害盾", "受击时反弹伤害"),
    (16, "SPELL_AURA_MOD_STEALTH", "潜行", "修改潜行等级"),
    (17, "SPELL_AURA_MOD_STEALTH_DETECT", "侦测潜行", "提高侦测潜行能力"),
    (18, "SPELL_AURA_MOD_INVISIBILITY", "隐形", "使目标隐形"),
    (19, "SPELL_AURA_MOD_INVISIBILITY_DETECTION", "侦测隐形", "提高侦测隐形能力"),
    (20, "SPELL_AURA_OBS_MOD_HEALTH", "生命值显示修正", "仅客户端显示生命值（旧，20/21 非官方）"),
    (21, "SPELL_AURA_OBS_MOD_MANA", "法力值显示修正", "仅客户端显示法力值（旧）"),
    (22, "SPELL_AURA_MOD_RESISTANCE", "抗性", "修改指定法术系抗性（MiscValue=法术系）"),
    (23, "SPELL_AURA_PERIODIC_TRIGGER_SPELL", "周期性触发法术", "每周期触发指定技能"),
    (24, "SPELL_AURA_PERIODIC_ENERGIZE", "周期性恢复能量", "每周期恢复法力/能量"),
    (25, "SPELL_AURA_MOD_PACIFY", "安抚", "使目标无法攻击（安抚）"),
    (26, "SPELL_AURA_MOD_ROOT", "定身", "使目标无法移动"),
    (27, "SPELL_AURA_MOD_SILENCE", "沉默", "使目标无法施法"),
    (28, "SPELL_AURA_REFLECT_SPELLS", "反射法术", "反射法术"),
    (29, "SPELL_AURA_MOD_STAT", "属性", "修改力量/敏捷/耐力/智力/精神（MiscValue=属性编号）"),
    (30, "SPELL_AURA_MOD_SKILL", "技能", "修改技能等级"),
    (31, "SPELL_AURA_MOD_INCREASE_SPEED", "提高移动速度", "提高移动速度"),
    (32, "SPELL_AURA_MOD_INCREASE_MOUNTED_SPEED", "提高骑乘速度", "提高骑乘移动速度"),
    (33, "SPELL_AURA_MOD_DECREASE_SPEED", "降低移动速度", "降低移动速度"),
    (34, "SPELL_AURA_MOD_INCREASE_HEALTH", "提高生命上限", "提高最大生命值"),
    (35, "SPELL_AURA_MOD_INCREASE_ENERGY", "提高能量上限", "提高最大法力/能量"),
    (36, "SPELL_AURA_MOD_SHAPESHIFT", "变形形态", "变身为指定形态（MiscValue=ShapeshiftForm）"),
    (37, "SPELL_AURA_EFFECT_IMMUNITY", "效果免疫", "免疫指定效果类型（MiscValue=SpellEffects）"),
    (38, "SPELL_AURA_STATE_IMMUNITY", "光环免疫", "免疫指定光环类型（MiscValue=AuraType）"),
    (39, "SPELL_AURA_SCHOOL_IMMUNITY", "法术系免疫", "免疫指定法术系（MiscValue=法术系掩码）"),
    (40, "SPELL_AURA_DAMAGE_IMMUNITY", "伤害免疫", "免疫指定伤害类型"),
    (41, "SPELL_AURA_DISPEL_IMMUNITY", "驱散免疫", "免疫指定驱散类型（MiscValue=DispelType）"),
    (42, "SPELL_AURA_PROC_TRIGGER_SPELL", "触发技能", "触发时施放指定技能（EffectTriggerSpell）"),
    (43, "SPELL_AURA_PROC_TRIGGER_DAMAGE", "触发伤害", "触发时造成伤害"),
    (44, "SPELL_AURA_TRACK_CREATURES", "追踪生物", "追踪指定类型生物（MiscValue=生物类型）"),
    (45, "SPELL_AURA_TRACK_RESOURCES", "追踪资源", "追踪采集资源"),
    (46, "SPELL_AURA_46", "未使用（46）", "占位（忽略装备测试）"),
    (47, "SPELL_AURA_MOD_PARRY_PERCENT", "招架几率", "提高招架百分比"),
    (48, "SPELL_AURA_48", "未使用（48）", "占位（周期技能）"),
    (49, "SPELL_AURA_MOD_DODGE_PERCENT", "闪避几率", "提高闪避百分比"),
    (50, "SPELL_AURA_MOD_BLOCK_SKILL", "格挡技能", "提高格挡技能值"),
    (51, "SPELL_AURA_MOD_BLOCK_PERCENT", "格挡几率", "提高格挡百分比"),
    (52, "SPELL_AURA_MOD_CRIT_PERCENT", "暴击几率", "提高暴击百分比"),
    (53, "SPELL_AURA_PERIODIC_LEECH", "周期性偷取", "每周期造成伤害并治疗施法者"),
    (54, "SPELL_AURA_MOD_HIT_CHANCE", "命中几率", "提高命中几率"),
    (55, "SPELL_AURA_MOD_SPELL_HIT_CHANCE", "法术命中几率", "提高法术命中几率"),
    (56, "SPELL_AURA_TRANSFORM", "变形", "变成指定生物模型（MiscValue=生物模型）"),
    (57, "SPELL_AURA_MOD_SPELL_CRIT_CHANCE", "法术暴击几率", "提高法术暴击几率"),
    (58, "SPELL_AURA_MOD_INCREASE_SWIM_SPEED", "提高游泳速度", "提高游泳速度"),
    (59, "SPELL_AURA_MOD_DAMAGE_DONE_CREATURE", "对生物伤害加成", "提高对特定生物类型伤害"),
    (60, "SPELL_AURA_MOD_PACIFY_SILENCE", "安抚与沉默", "同时安抚并沉默"),
    (61, "SPELL_AURA_MOD_SCALE", "体型缩放", "修改模型大小"),
    (62, "SPELL_AURA_PERIODIC_HEALTH_FUNNEL", "周期性生命引导", "每周期转移生命"),
    (63, "SPELL_AURA_PERIODIC_MANA_FUNNEL", "周期性法力引导", "每周期转移法力"),
    (64, "SPELL_AURA_PERIODIC_MANA_LEECH", "周期性法力偷取", "每周期偷取法力"),
    (65, "SPELL_AURA_MOD_CASTING_SPEED_NOT_STACK", "施法速度（不叠加）", "提高/降低施法速度"),
    (66, "SPELL_AURA_FEIGN_DEATH", "假死", "进入假死状态"),
    (67, "SPELL_AURA_MOD_DISARM", "缴械", "缴械目标"),
    (68, "SPELL_AURA_MOD_STALKED", "被追踪", "使目标可被追踪"),
    (69, "SPELL_AURA_SCHOOL_ABSORB", "法术系吸收", "吸收指定法术系伤害"),
    (70, "SPELL_AURA_EXTRA_ATTACKS", "额外攻击", "增加额外攻击次数"),
    (71, "SPELL_AURA_MOD_SPELL_CRIT_CHANCE_SCHOOL", "法术系暴击几率", "提高指定法术系暴击"),
    (72, "SPELL_AURA_MOD_POWER_COST_SCHOOL_PCT", "法术系消耗百分比修正", "按百分比修改法术消耗"),
    (73, "SPELL_AURA_MOD_POWER_COST_SCHOOL", "法术系消耗修正", "修改法术消耗"),
    (74, "SPELL_AURA_REFLECT_SPELLS_SCHOOL", "反射法术（指定系）", "反射指定法术系法术"),
    (75, "SPELL_AURA_MOD_LANGUAGE", "语言", "改变目标语言"),
    (76, "SPELL_AURA_FAR_SIGHT", "远视", "获得远视视野"),
    (77, "SPELL_AURA_MECHANIC_IMMUNITY", "机制免疫", "免疫指定机制（MiscValue=Mechanics）"),
    (78, "SPELL_AURA_MOUNTED", "骑乘", "允许骑乘"),
    (79, "SPELL_AURA_MOD_DAMAGE_PERCENT_DONE", "造成伤害百分比加成", "提高造成的伤害百分比"),
    (80, "SPELL_AURA_MOD_PERCENT_STAT", "属性百分比", "按百分比修改属性"),
    (81, "SPELL_AURA_SPLIT_DAMAGE_PCT", "伤害分摊（百分比）", "按百分比分摊伤害"),
    (82, "SPELL_AURA_WATER_BREATHING", "水下呼吸", "允许水下呼吸"),
    (83, "SPELL_AURA_MOD_BASE_RESISTANCE", "基础抗性", "修改基础抗性"),
    (84, "SPELL_AURA_MOD_REGEN", "生命回复", "修改生命回复"),
    (85, "SPELL_AURA_MOD_POWER_REGEN", "能量回复", "修改能量回复"),
    (86, "SPELL_AURA_CHANNEL_DEATH_ITEM", "引导死亡物品", "引导时死亡掉落物品（旧）"),
    (87, "SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN", "承受伤害百分比", "修改承受伤害百分比"),
    (88, "SPELL_AURA_MOD_HEALTH_REGEN_PERCENT", "生命回复百分比", "按百分比修改生命回复"),
    (89, "SPELL_AURA_PERIODIC_DAMAGE_PERCENT", "周期性百分比伤害", "每周期造成百分比伤害"),
    (90, "SPELL_AURA_MOD_RESIST_CHANCE", "抗性几率", "修改抗性几率"),
    (91, "SPELL_AURA_MOD_DETECT_RANGE", "侦测范围", "修改侦测范围"),
    (92, "SPELL_AURA_PREVENTS_FLEEING", "防止逃跑", "防止目标逃跑"),
    (93, "SPELL_AURA_MOD_UNATTACKABLE", "不可攻击", "使目标不可被攻击"),
    (94, "SPELL_AURA_INTERRUPT_REGEN", "打断回复", "受击打断回复"),
    (95, "SPELL_AURA_GHOST", "幽灵", "变成幽灵状态"),
    (96, "SPELL_AURA_SPELL_MAGNET", "法术磁力", "吸引法术（如根基图腾）"),
    (97, "SPELL_AURA_MANA_SHIELD", "法力护盾", "用法力吸收伤害"),
    (98, "SPELL_AURA_MOD_SKILL_TALENT", "技能/天赋修正", "修改技能等级"),
    (99, "SPELL_AURA_MOD_ATTACK_POWER", "攻击强度", "提高攻击强度"),
    (100, "SPELL_AURA_AURAS_VISIBLE", "光环可见", "使光环对所有人可见"),
    (101, "SPELL_AURA_MOD_RESISTANCE_PCT", "抗性百分比", "按百分比修改抗性"),
    (102, "SPELL_AURA_MOD_MELEE_ATTACK_POWER_VERSUS", "对特定目标近战攻强", "提高对特定类型目标的近战攻强"),
    (103, "SPELL_AURA_MOD_TOTAL_THREAT", "总威胁", "修改总威胁值"),
    (104, "SPELL_AURA_WATER_WALK", "水上行走", "可在水面行走"),
    (105, "SPELL_AURA_FEATHER_FALL", "缓落", "减缓坠落速度"),
    (106, "SPELL_AURA_HOVER", "悬浮", "悬浮"),
    (107, "SPELL_AURA_ADD_FLAT_MODIFIER", "增加法术固定修正", "修改法术固定值（MiscValue=SpellModOp）"),
    (108, "SPELL_AURA_ADD_PCT_MODIFIER", "增加法术百分比修正", "修改法术百分比（MiscValue=SpellModOp）"),
    (109, "SPELL_AURA_ADD_TARGET_TRIGGER", "增加目标触发", "修改目标触发（MiscValue=SpellModOp）"),
    (110, "SPELL_AURA_MOD_POWER_REGEN_PERCENT", "能量回复百分比", "按百分比修改能量回复"),
    (111, "SPELL_AURA_ADD_CASTER_HIT_TRIGGER", "增加施法者命中触发", "命中时触发"),
    (112, "SPELL_AURA_OVERRIDE_CLASS_SCRIPTS", "覆盖职业脚本", "覆盖职业脚本处理"),
    (113, "SPELL_AURA_MOD_RANGED_DAMAGE_TAKEN", "承受远程伤害修正", "修改受到的远程伤害"),
    (114, "SPELL_AURA_MOD_RANGED_DAMAGE_TAKEN_PCT", "承受远程伤害百分比", "按百分比修改远程伤害"),
    (115, "SPELL_AURA_MOD_HEALING", "治疗效果", "修改治疗效果"),
    (116, "SPELL_AURA_MOD_REGEN_DURING_COMBAT", "战斗中生命回复", "战斗中生命回复"),
    (117, "SPELL_AURA_MOD_MECHANIC_RESISTANCE", "机制抗性", "提高对指定机制的抵抗"),
    (118, "SPELL_AURA_MOD_HEALING_PCT", "治疗效果百分比", "按百分比修改治疗效果"),
    (119, "SPELL_AURA_SHARE_PET_TRACKING", "共享宠物追踪", "共享宠物追踪"),
    (120, "SPELL_AURA_UNTRACKABLE", "不可追踪", "无法被追踪"),
    (121, "SPELL_AURA_EMPATHY", "共情", "观察目标视角（旧）"),
    (122, "SPELL_AURA_MOD_OFFHAND_DAMAGE_PCT", "副手伤害百分比", "修改副手伤害"),
    (123, "SPELL_AURA_MOD_TARGET_RESISTANCE", "目标抗性修正", "降低目标抗性"),
    (124, "SPELL_AURA_MOD_RANGED_ATTACK_POWER", "远程攻击强度", "提高远程攻强"),
    (125, "SPELL_AURA_MOD_MELEE_DAMAGE_TAKEN", "承受近战伤害修正", "修改受到的近战伤害"),
    (126, "SPELL_AURA_MOD_MELEE_DAMAGE_TAKEN_PCT", "承受近战伤害百分比", "按百分比修改近战伤害"),
    (127, "SPELL_AURA_RANGED_ATTACK_POWER_ATTACKER_BONUS", "远程攻强攻击者加成", "远程攻强加成"),
    (128, "SPELL_AURA_MOD_POSSESS_PET", "控制宠物", "控制宠物"),
    (129, "SPELL_AURA_MOD_SPEED_ALWAYS", "移动速度（常驻）", "提高移动速度"),
    (130, "SPELL_AURA_MOD_MOUNTED_SPEED_ALWAYS", "骑乘速度（常驻）", "提高骑乘速度"),
    (131, "SPELL_AURA_MOD_RANGED_ATTACK_POWER_VERSUS", "对特定目标远程攻强", "提高对特定目标远程攻强"),
    (132, "SPELL_AURA_MOD_INCREASE_ENERGY_PERCENT", "能量上限百分比", "按百分比提高能量上限"),
    (133, "SPELL_AURA_MOD_INCREASE_HEALTH_PERCENT", "生命上限百分比", "按百分比提高生命上限"),
    (134, "SPELL_AURA_MOD_MANA_REGEN_INTERRUPT", "施法时法力回复", "施法时仍可回复法力"),
    (135, "SPELL_AURA_MOD_HEALING_DONE", "治疗加成", "提高造成的治疗"),
    (136, "SPELL_AURA_MOD_HEALING_DONE_PERCENT", "治疗加成百分比", "按百分比提高治疗"),
    (137, "SPELL_AURA_MOD_TOTAL_STAT_PERCENTAGE", "总属性百分比", "按百分比提高所有属性"),
    (138, "SPELL_AURA_MOD_MELEE_HASTE", "近战急速", "提高近战攻击速度"),
    (139, "SPELL_AURA_FORCE_REACTION", "强制声望反应", "强制目标对施法者的声望反应"),
    (140, "SPELL_AURA_MOD_RANGED_HASTE", "远程急速", "提高远程攻击速度"),
    (141, "SPELL_AURA_MOD_RANGED_AMMO_HASTE", "弹药急速", "提高远程弹药速度"),
    (142, "SPELL_AURA_MOD_BASE_RESISTANCE_PCT", "基础抗性百分比", "按百分比修改基础抗性"),
    (143, "SPELL_AURA_MOD_RESISTANCE_EXCLUSIVE", "抗性（不叠加）", "修改抗性（独占）"),
    (144, "SPELL_AURA_SAFE_FALL", "安全坠落", "减少坠落伤害"),
    (145, "SPELL_AURA_CHARISMA", "魅力", "提高魅力（宠物）"),
    (146, "SPELL_AURA_PERSUADED", "说服", "宠物被说服"),
    (147, "SPELL_AURA_MECHANIC_IMMUNITY_MASK", "机制免疫掩码", "免疫指定机制组合"),
    (148, "SPELL_AURA_RETAIN_COMBO_POINTS", "保留连击点", "使用后保留连击点"),
    (149, "SPELL_AURA_RESIST_PUSHBACK", "抵抗打断", "抵抗施法击退"),
    (150, "SPELL_AURA_MOD_SHIELD_BLOCKVALUE_PCT", "盾牌格挡值百分比", "按百分比修改盾牌格挡值"),
    (151, "SPELL_AURA_TRACK_STEALTHED", "追踪潜行", "可追踪潜行目标"),
    (152, "SPELL_AURA_MOD_DETECTED_RANGE", "被侦测范围", "修改被侦测范围"),
    (153, "SPELL_AURA_SPLIT_DAMAGE_FLAT", "伤害分摊（固定值）", "分摊固定伤害"),
    (154, "SPELL_AURA_MOD_STEALTH_LEVEL", "潜行等级", "修改潜行等级"),
    (155, "SPELL_AURA_MOD_WATER_BREATHING", "水下呼吸时间", "修改水下呼吸时间"),
    (156, "SPELL_AURA_MOD_REPUTATION_GAIN", "声望获取", "修改声望获取"),
    (157, "SPELL_AURA_PET_DAMAGE_MULTI", "宠物伤害倍率", "修改宠物伤害"),
    (158, "SPELL_AURA_MOD_SHIELD_BLOCKVALUE", "盾牌格挡值", "修改盾牌格挡值"),
    (159, "SPELL_AURA_NO_PVP_CREDIT", "无荣誉击杀", "击杀不给 PvP 奖励"),
    (160, "SPELL_AURA_MOD_AOE_AVOIDANCE", "范围伤害规避", "减少受到的范围伤害"),
    (161, "SPELL_AURA_MOD_HEALTH_REGEN_IN_COMBAT", "战斗中生命回复", "战斗中持续回复生命"),
    (162, "SPELL_AURA_POWER_BURN_MANA", "燃烧法力", "燃烧法力并造成伤害"),
    (163, "SPELL_AURA_MOD_CRIT_DAMAGE_BONUS", "暴击伤害加成", "提高暴击伤害"),
    (164, "SPELL_AURA_164", "未使用（164）", "占位"),
    (165, "SPELL_AURA_MELEE_ATTACK_POWER_ATTACKER_BONUS", "近战攻强攻击者加成", "近战攻强加成"),
    (166, "SPELL_AURA_MOD_ATTACK_POWER_PCT", "攻击强度百分比", "按百分比提高攻强"),
    (167, "SPELL_AURA_MOD_RANGED_ATTACK_POWER_PCT", "远程攻强百分比", "按百分比提高远程攻强"),
    (168, "SPELL_AURA_MOD_DAMAGE_DONE_VERSUS", "对特定目标伤害加成", "提高对特定类型目标伤害"),
    (169, "SPELL_AURA_MOD_CRIT_PERCENT_VERSUS", "对特定目标暴击加成", "提高对特定类型目标暴击"),
    (170, "SPELL_AURA_DETECT_AMORE", "侦测爱意", "情人节侦测"),
    (171, "SPELL_AURA_MOD_SPEED_NOT_STACK", "移动速度（不叠加）", "提高移动速度"),
    (172, "SPELL_AURA_MOD_MOUNTED_SPEED_NOT_STACK", "骑乘速度（不叠加）", "提高骑乘速度"),
    (173, "SPELL_AURA_ALLOW_CHAMPION_SPELLS", "允许勇士技能", "竞技场勇士技能（旧）"),
    (174, "SPELL_AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT", "属性转化法伤", "按属性百分比提高法伤（1.12 仅精神）"),
    (175, "SPELL_AURA_MOD_SPELL_HEALING_OF_STAT_PERCENT", "属性转化治疗", "按属性百分比提高治疗"),
    (176, "SPELL_AURA_SPIRIT_OF_REDEMPTION", "救赎之魂", "变成救赎之魂形态"),
    (177, "SPELL_AURA_AOE_CHARM", "范围魅惑", "范围魅惑"),
    (178, "SPELL_AURA_MOD_DEBUFF_RESISTANCE", "减益抵抗", "提高对减益的抵抗"),
    (179, "SPELL_AURA_MOD_ATTACKER_SPELL_CRIT_CHANCE", "攻击者法术暴击几率", "修改攻击者法术暴击"),
    (180, "SPELL_AURA_MOD_FLAT_SPELL_DAMAGE_VERSUS", "对特定目标固定法伤", "提高对特定目标法伤"),
    (181, "SPELL_AURA_MOD_FLAT_SPELL_CRIT_DAMAGE_VERSUS", "对特定目标固定法暴伤害", "提高对特定目标法暴伤害"),
    (182, "SPELL_AURA_MOD_RESISTANCE_OF_STAT_PERCENT", "属性转化抗性", "按属性百分比提高抗性"),
    (183, "SPELL_AURA_MOD_CRITICAL_THREAT", "暴击威胁", "修改暴击威胁"),
    (184, "SPELL_AURA_MOD_ATTACKER_MELEE_HIT_CHANCE", "攻击者近战命中几率", "修改攻击者近战命中"),
    (185, "SPELL_AURA_MOD_ATTACKER_RANGED_HIT_CHANCE", "攻击者远程命中几率", "修改攻击者远程命中"),
    (186, "SPELL_AURA_MOD_ATTACKER_SPELL_HIT_CHANCE", "攻击者法术命中几率", "修改攻击者法术命中"),
    (187, "SPELL_AURA_MOD_ATTACKER_MELEE_CRIT_CHANCE", "攻击者近战暴击几率", "修改攻击者近战暴击"),
    (188, "SPELL_AURA_MOD_ATTACKER_RANGED_CRIT_CHANCE", "攻击者远程暴击几率", "修改攻击者远程暴击"),
    (189, "SPELL_AURA_MOD_RATING", "战斗等级", "修改武器/防御技能等级"),
    (190, "SPELL_AURA_MOD_FACTION_REPUTATION_GAIN", "阵营声望获取", "修改阵营声望获取"),
    (191, "SPELL_AURA_USE_NORMAL_MOVEMENT_SPEED", "使用正常移动速度", "强制使用正常移动速度"),
], note="EffectApplyAuraName1~3 字段的取值（0~191，TOTAL_AURAS=192）")
_add("SpellTarget", "目标选择 (SpellTarget)", "single", [
    (0, "TARGET_NONE", "无", "无目标"),
    (1, "TARGET_UNIT_CASTER", "施法者自身", "施法者自己"),
    (2, "TARGET_UNIT_ENEMY_NEAR_CASTER", "施法者附近敌人", "施法者附近最近的敌人"),
    (3, "TARGET_UNIT_FRIEND_NEAR_CASTER", "施法者附近友方", "施法者附近最近的友方"),
    (4, "TARGET_UNIT_NEAR_CASTER", "施法者附近单位", "施法者附近最近的单位"),
    (5, "TARGET_UNIT_CASTER_PET", "施法者宠物", "施法者的宠物"),
    (6, "TARGET_UNIT_ENEMY", "敌方单位", "当前敌方目标"),
    (7, "TARGET_ENUM_UNITS_SCRIPT_AOE_AT_SRC_LOC", "源位置脚本范围单位", "在源位置由脚本筛选范围单位"),
    (8, "TARGET_ENUM_UNITS_SCRIPT_AOE_AT_DEST_LOC", "目标位置脚本范围单位", "在目标位置由脚本筛选范围单位"),
    (9, "TARGET_LOCATION_CASTER_HOME_BIND", "施法者炉石位置", "施法者的家/炉石绑定位置"),
    (10, "TARGET_LOCATION_CASTER_DIVINE_BIND_NYI", "神圣绑定位置（未实现）", "圣骑士神圣绑定位置，未实现"),
    (11, "TARGET_PLAYER_NYI", "玩家（未实现）", "未实现"),
    (12, "TARGET_PLAYER_NEAR_CASTER_NYI", "附近玩家（未实现）", "未实现"),
    (13, "TARGET_PLAYER_ENEMY_NYI", "敌方玩家（未实现）", "未实现"),
    (14, "TARGET_PLAYER_FRIEND_NYI", "友方玩家（未实现）", "未实现"),
    (15, "TARGET_ENUM_UNITS_ENEMY_AOE_AT_SRC_LOC", "源位置敌方范围单位", "在源位置选取敌方范围单位"),
    (16, "TARGET_ENUM_UNITS_ENEMY_AOE_AT_DEST_LOC", "目标位置敌方范围单位", "在目标位置选取敌方范围单位"),
    (17, "TARGET_LOCATION_DATABASE", "数据库坐标位置", "从数据库读取坐标位置"),
    (18, "TARGET_LOCATION_CASTER_DEST", "目标位置", "当前目标所在位置"),
    (19, "TARGET_UNK_19", "未知（19）", "未使用"),
    (20, "TARGET_ENUM_UNITS_PARTY_WITHIN_CASTER_RANGE", "施法范围内小队成员", "施法者范围内的小队成员"),
    (21, "TARGET_UNIT_FRIEND", "友方单位", "当前友方目标"),
    (22, "TARGET_LOCATION_CASTER_SRC", "源位置", "施法者/源位置"),
    (23, "TARGET_GAMEOBJECT", "游戏物件", "当前游戏物件目标"),
    (24, "TARGET_ENUM_UNITS_ENEMY_IN_CONE_24", "前方锥形敌方单位", "施法者前方锥形范围内的敌人"),
    (25, "TARGET_UNIT", "单位", "当前目标单位"),
    (26, "TARGET_LOCKED", "锁定目标", "已锁定的目标（如开锁）"),
    (27, "TARGET_UNIT_CASTER_MASTER", "施法者主人", "施法者的主人"),
    (28, "TARGET_ENUM_UNITS_ENEMY_AOE_AT_DYNOBJ_LOC", "动态物件位置敌方范围", "在动态物件位置选取敌方"),
    (29, "TARGET_ENUM_UNITS_FRIEND_AOE_AT_DYNOBJ_LOC", "动态物件位置友方范围", "在动态物件位置选取友方"),
    (30, "TARGET_ENUM_UNITS_FRIEND_AOE_AT_SRC_LOC", "源位置友方范围", "在源位置选取友方范围单位"),
    (31, "TARGET_ENUM_UNITS_FRIEND_AOE_AT_DEST_LOC", "目标位置友方范围", "在目标位置选取友方范围单位"),
    (32, "TARGET_LOCATION_UNIT_MINION_POSITION", "随从位置", "目标随从/召唤物位置"),
    (33, "TARGET_ENUM_UNITS_PARTY_AOE_AT_SRC_LOC", "源位置小队范围", "在源位置选取小队范围单位"),
    (34, "TARGET_ENUM_UNITS_PARTY_AOE_AT_DEST_LOC", "目标位置小队范围", "在目标位置选取小队范围单位"),
    (35, "TARGET_UNIT_PARTY", "小队成员", "小队成员"),
    (36, "TARGET_ENUM_UNITS_ENEMY_WITHIN_CASTER_RANGE", "施法范围内敌人", "施法者范围内的敌人"),
    (37, "TARGET_UNIT_FRIEND_AND_PARTY", "友方及小队", "友方目标及小队成员"),
    (38, "TARGET_UNIT_SCRIPT_NEAR_CASTER", "附近脚本单位", "施法者附近由脚本选择的单位"),
    (39, "TARGET_LOCATION_CASTER_FISHING_SPOT", "钓鱼点", "施法者前方的钓鱼点"),
    (40, "TARGET_GAMEOBJECT_SCRIPT_NEAR_CASTER", "附近脚本物件", "施法者附近由脚本选择的物件"),
    (41, "TARGET_LOCATION_CASTER_FRONT_RIGHT", "施法者右前方", "施法者右前方位置"),
    (42, "TARGET_LOCATION_CASTER_BACK_RIGHT", "施法者右后方", "施法者右后方位置"),
    (43, "TARGET_LOCATION_CASTER_BACK_LEFT", "施法者左后方", "施法者左后方位置"),
    (44, "TARGET_LOCATION_CASTER_FRONT_LEFT", "施法者左前方", "施法者左前方位置"),
    (45, "TARGET_UNIT_FRIEND_CHAIN_HEAL", "友方链式治疗", "链式治疗友方单位"),
    (46, "TARGET_LOCATION_SCRIPT_NEAR_CASTER", "附近脚本位置", "施法者附近由脚本选择的位置"),
    (47, "TARGET_LOCATION_CASTER_FRONT", "施法者前方", "施法者前方位置"),
    (48, "TARGET_LOCATION_CASTER_BACK", "施法者后方", "施法者后方位置"),
    (49, "TARGET_LOCATION_CASTER_LEFT", "施法者左侧", "施法者左侧位置"),
    (50, "TARGET_LOCATION_CASTER_RIGHT", "施法者右侧", "施法者右侧位置"),
    (51, "TARGET_ENUM_GAMEOBJECTS_SCRIPT_AOE_AT_SRC_LOC", "源位置脚本范围物件", "在源位置选取范围物件"),
    (52, "TARGET_ENUM_GAMEOBJECTS_SCRIPT_AOE_AT_DEST_LOC", "目标位置脚本范围物件", "在目标位置选取范围物件"),
    (53, "TARGET_LOCATION_CASTER_TARGET_POSITION", "目标位置（施法者）", "当前目标的位置"),
    (54, "TARGET_ENUM_UNITS_ENEMY_IN_CONE_54", "前方锥形敌方单位（54）", "施法者前方锥形范围内的敌人"),
    (55, "TARGET_LOCATION_CASTER_FRONT_LEAP", "前跃落点", "施法者前跃的落点"),
    (56, "TARGET_ENUM_UNITS_RAID_WITHIN_CASTER_RANGE", "施法范围内团队成员", "施法者范围内的团队成员"),
    (57, "TARGET_UNIT_RAID", "团队成员", "团队成员"),
    (58, "TARGET_UNIT_RAID_NEAR_CASTER", "附近团队成员", "施法者附近的团队成员"),
    (59, "TARGET_ENUM_UNITS_FRIEND_IN_CONE", "前方锥形友方单位", "施法者前方锥形范围内的友方"),
    (60, "TARGET_ENUM_UNITS_SCRIPT_IN_CONE_60", "前方锥形脚本单位", "前方锥形内由脚本选择的单位"),
    (61, "TARGET_UNIT_RAID_AND_CLASS", "团队成员（按职业）", "团队成员（按职业筛选）"),
    (62, "TARGET_PLAYER_RAID_NYI", "团队玩家（未实现）", "未实现"),
    (63, "TARGET_LOCATION_UNIT_POSITION", "单位位置", "目标单位所在位置"),
], note="EffectImplicitTargetA1~3 / B1~3 字段的取值（0~63）")
_add("SpellAttributes", "属性 (SpellAttributes)", "flags", [
    (0x00000001, "SPELL_ATTR_PROC_FAILURE_BURNS_CHARGE", "触发失败消耗充能", "触发失败时仍消耗一层充能"),
    (0x00000002, "SPELL_ATTR_USES_RANGED_SLOT", "使用远程栏", "所有远程技能都有此标志"),
    (0x00000004, "SPELL_ATTR_ON_NEXT_SWING_NO_DAMAGE", "下次攻击无伤害", "下次挥击不造成伤害"),
    (0x00000008, "SPELL_ATTR_NEED_EXOTIC_AMMO", "需要特殊弹药", "1.12 未使用"),
    (0x00000010, "SPELL_ATTR_IS_ABILITY", "是技能", "客户端按技能显示（非法术）"),
    (0x00000020, "SPELL_ATTR_IS_TRADESKILL", "是商业技能", "加入商业技能列表"),
    (0x00000040, "SPELL_ATTR_PASSIVE", "被动", "被动技能"),
    (0x00000080, "SPELL_ATTR_DO_NOT_DISPLAY", "不显示", "不在技能书/光环/战斗日志显示"),
    (0x00000100, "SPELL_ATTR_DO_NOT_LOG", "不写日志", "不记录战斗日志"),
    (0x00000200, "SPELL_ATTR_HELD_ITEM_ONLY", "仅手持物品", "客户端自动选主手物品作为目标"),
    (0x00000400, "SPELL_ATTR_ON_NEXT_SWING", "下次攻击", "下次挥击触发"),
    (0x00000800, "SPELL_ATTR_WEARER_CASTS_PROC_TRIGGER", "装备者触发", "由装备者触发"),
    (0x00001000, "SPELL_ATTR_DAYTIME_ONLY", "仅白天", "只能白天使用"),
    (0x00002000, "SPELL_ATTR_NIGHT_ONLY", "仅夜晚", "只能夜晚使用"),
    (0x00004000, "SPELL_ATTR_ONLY_INDOORS", "仅室内", "只能室内使用"),
    (0x00008000, "SPELL_ATTR_ONLY_OUTDOORS", "仅室外", "只能室外使用"),
    (0x00010000, "SPELL_ATTR_NOT_SHAPESHIFT", "非变形形态", "变形状态下不可用"),
    (0x00020000, "SPELL_ATTR_ONLY_STEALTHED", "仅潜行", "必须潜行状态"),
    (0x00040000, "SPELL_ATTR_DO_NOT_SHEATH", "不收武器", "施法时不收起武器"),
    (0x00080000, "SPELL_ATTR_SCALES_WITH_CREATURE_LEVEL", "随生物等级缩放", "法伤随施法者等级变化"),
    (0x00100000, "SPELL_ATTR_CANCELS_AUTO_ATTACK_COMBAT", "取消自动攻击", "使用后停止自动攻击"),
    (0x00200000, "SPELL_ATTR_NO_ACTIVE_DEFENSE", "无主动防御", "不可被闪避/招架/格挡"),
    (0x00400000, "SPELL_ATTR_TRACK_TARGET_IN_CAST_PLAYER_ONLY", "施法时追踪目标", "仅玩家施法时设置追踪目标"),
    (0x00800000, "SPELL_ATTR_ALLOW_CAST_WHILE_DEAD", "死亡可施放", "死亡状态下可施放"),
    (0x01000000, "SPELL_ATTR_ALLOW_WHILE_MOUNTED", "骑乘可施放", "骑乘状态下可施放"),
    (0x02000000, "SPELL_ATTR_COOLDOWN_ON_EVENT", "事件后冷却", "光环结束/召唤物消失后才开始冷却"),
    (0x04000000, "SPELL_ATTR_AURA_IS_DEBUFF", "光环是减益", "光环视为减益"),
    (0x08000000, "SPELL_ATTR_ALLOW_WHILE_SITTING", "坐下可施放", "坐下状态下可施放"),
    (0x10000000, "SPELL_ATTR_NOT_IN_COMBAT_ONLY_PEACEFUL", "仅非战斗可用", "战斗中不可用"),
    (0x20000000, "SPELL_ATTR_NO_IMMUNITIES", "无视免疫", "不受无敌/免疫影响"),
    (0x40000000, "SPELL_ATTR_HEARTBEAT_RESIST", "心跳抵抗", "法术效果有几率提前结束"),
    (0x80000000, "SPELL_ATTR_NO_AURA_CANCEL", "不可取消光环", "增益光环不可手动取消"),
])

_add("SpellAttributesEx", "属性Ex (SpellAttributesEx)", "flags", [
    (0x00000001, "SPELL_ATTR_EX_DISMISS_PET_FIRST", "先解散宠物", "施法前先解散宠物"),
    (0x00000002, "SPELL_ATTR_EX_USE_ALL_MANA", "耗尽法力", "使用全部法力"),
    (0x00000004, "SPELL_ATTR_EX_IS_CHANNELED", "是引导法术", "引导类法术"),
    (0x00000008, "SPELL_ATTR_EX_NO_REDIRECTION", "无重定向", "不会被重定向"),
    (0x00000010, "SPELL_ATTR_EX_NO_SKILL_INCREASE", "不提升技能", "不增加技能熟练度"),
    (0x00000020, "SPELL_ATTR_EX_ALLOW_WHILE_STEALTHED", "潜行可施放", "潜行状态下可施放"),
    (0x00000040, "SPELL_ATTR_EX_IS_SELF_CHANNELED", "自身引导", "自身引导法术"),
    (0x00000080, "SPELL_ATTR_EX_NO_REFLECTION", "不可反射", "不可被反射"),
    (0x00000100, "SPELL_ATTR_EX_ONLY_PEACEFUL_TARGETS", "仅和平目标", "目标必须不在战斗"),
    (0x00000200, "SPELL_ATTR_EX_INITIATES_COMBAT_ENABLES_AUTO_ATTACK", "进入战斗并自动攻击", "触发战斗并开启自动攻击"),
    (0x00000400, "SPELL_ATTR_EX_NO_THREAT", "无威胁", "不产生威胁"),
    (0x00000800, "SPELL_ATTR_EX_AURA_UNIQUE", "光环唯一", "同一施法者只能存在一个"),
    (0x00001000, "SPELL_ATTR_EX_FAILURE_BREAKS_STEALTH", "失败破潜行", "失败时脱离潜行"),
    (0x00002000, "SPELL_ATTR_EX_TOGGLE_FARSIGHT", "切换远视", "开启/关闭远视"),
    (0x00004000, "SPELL_ATTR_EX_TRACK_TARGET_IN_CHANNEL", "引导时追踪目标", "引导时保持目标追踪"),
    (0x00008000, "SPELL_ATTR_EX_IMMUNITY_PURGES_EFFECT", "免疫清除效果", "免疫光环会清除对应效果"),
    (0x00010000, "SPELL_ATTR_EX_IMMUNITY_TO_HOSTILE_AND_FRIENDLY_EFFECTS", "免疫敌对与友方效果", "对敌友效果都免疫"),
    (0x00020000, "SPELL_ATTR_EX_NO_AUTOCAST_AI", "无自动施放AI", "禁止宠物/AI 自动施放"),
    (0x00040000, "SPELL_ATTR_EX_PREVENTS_ANIM", "阻止动画", "阻止客户端动画"),
    (0x00080000, "SPELL_ATTR_EX_EXCLUDE_CASTER", "排除施法者", "范围/友方目标排除施法者"),
    (0x00100000, "SPELL_ATTR_EX_FINISHING_MOVE_DAMAGE", "终结技伤害", "使用连击点决定伤害"),
    (0x00200000, "SPELL_ATTR_EX_THREAT_ONLY_ON_MISS", "仅未命中产生威胁", "未命中时才产生威胁"),
    (0x00400000, "SPELL_ATTR_EX_FINISHING_MOVE_DURATION", "终结技持续时间", "使用连击点决定时长"),
    (0x00800000, "SPELL_ATTR_EX_UNK23", "未知23", "1.12 与后续版本含义不同"),
    (0x01000000, "SPELL_ATTR_EX_SPECIAL_SKILLUP", "特殊技能提升", "特殊技能提升规则"),
    (0x02000000, "SPELL_ATTR_EX_AURA_STAYS_AFTER_COMBAT", "战斗后光环保留", "战斗结束后光环不消失"),
    (0x04000000, "SPELL_ATTR_EX_REQUIRE_ALL_TARGETS", "需要所有目标", "要求所有目标都有效"),
    (0x08000000, "SPELL_ATTR_EX_DISCOUNT_POWER_ON_MISS", "未命中返还消耗", "未命中时减免消耗"),
    (0x10000000, "SPELL_ATTR_EX_NO_AURA_ICON", "无光环图标", "不显示光环图标"),
    (0x20000000, "SPELL_ATTR_EX_NAME_IN_CHANNEL_BAR", "引导条显示名称", "引导条显示技能名"),
    (0x40000000, "SPELL_ATTR_EX_COMBO_ON_BLOCK", "格挡获得连击点", "格挡时获得连击点（未实现）"),
    (0x80000000, "SPELL_ATTR_EX_CAST_WHEN_LEARNED", "学会即施放", "学会技能时自动施放"),
])

_add("SpellAttributesEx2", "属性Ex2 (SpellAttributesEx2)", "flags", [
    (0x00000001, "SPELL_ATTR_EX2_ALLOW_DEAD_TARGET", "允许死亡目标", "可选中死亡单位/尸体"),
    (0x00000002, "SPELL_ATTR_EX2_NO_SHAPESHIFT_UI", "无变形界面", "不改变客户端变形界面"),
    (0x00000004, "SPELL_ATTR_EX2_IGNORE_LINE_OF_SIGHT", "无视视线", "不需要视线"),
    (0x00000008, "SPELL_ATTR_EX2_ALLOW_LOW_LEVEL_BUFF", "允许低等级增益", "可对低等级目标施加增益"),
    (0x00000010, "SPELL_ATTR_EX2_USE_SHAPESHIFT_BAR", "使用形态栏", "学会后显示在形态栏"),
    (0x00000020, "SPELL_ATTR_EX2_AUTO_REPEAT", "自动重复", "可自动重复施放"),
    (0x00000040, "SPELL_ATTR_EX2_CANNOT_CAST_ON_TAPPED", "不可对已锁定目标施放", "只能对自己锁定的目标使用"),
    (0x00000080, "SPELL_ATTR_EX2_DO_NOT_REPORT_SPELL_FAILURE", "不报告施法失败", "客户端不提示失败"),
    (0x00000100, "SPELL_ATTR_EX2_INCLUDE_IN_ADVANCED_COMBAT_LOG", "写入高级战斗日志", "未使用"),
    (0x00000200, "SPELL_ATTR_EX2_ALWAYS_CAST_AS_UNIT", "始终以单位施放", "未知"),
    (0x00000400, "SPELL_ATTR_EX2_SPECIAL_TAMING_FLAG", "特殊驯服标志", "未知"),
    (0x00000800, "SPELL_ATTR_EX2_NO_TARGET_PER_SECOND_COSTS", "无每秒目标消耗", "不产生每秒消耗"),
    (0x00001000, "SPELL_ATTR_EX2_CHAIN_FROM_CASTER", "从施法者链式", "链式效果从施法者开始"),
    (0x00002000, "SPELL_ATTR_EX2_ENCHANT_OWN_ITEM_ONLY", "仅附魔自己物品", "只能附魔自己的物品"),
    (0x00004000, "SPELL_ATTR_EX2_ALLOW_WHILE_INVISIBLE", "隐形可施放", "隐形状态下可施放"),
    (0x00008000, "SPELL_ATTR_EX2_UNK15", "未知15", "未使用"),
    (0x00010000, "SPELL_ATTR_EX2_NO_ACTIVE_PETS", "无激活宠物", "施法时宠物不激活"),
    (0x00020000, "SPELL_ATTR_EX2_DO_NOT_RESET_COMBAT_TIMERS", "不重置战斗计时", "暂停武器计时而非重置"),
    (0x00040000, "SPELL_ATTR_EX2_REQ_DEAD_PET", "需要死亡宠物", "要求宠物已死亡"),
    (0x00080000, "SPELL_ATTR_EX2_ALLOW_WHILE_NOT_SHAPESHIFTED", "非变形可施放", "非变形状态下可施放"),
    (0x00100000, "SPELL_ATTR_EX2_INITIATE_COMBAT_POST_CAST", "施放后进入战斗", "施放结束后进入战斗（未实现）"),
    (0x00200000, "SPELL_ATTR_EX2_FAIL_ON_ALL_TARGETS_IMMUNE", "所有目标免疫则失败", "全部目标免疫时施法失败"),
    (0x00400000, "SPELL_ATTR_EX2_NO_INITIAL_THREAT", "无初始威胁", "不产生初始威胁"),
    (0x00800000, "SPELL_ATTR_EX2_PROC_COOLDOWN_ON_FAILURE", "触发失败仍冷却", "触发失败也进入冷却"),
    (0x01000000, "SPELL_ATTR_EX2_ITEM_CAST_WITH_OWNER_SKILL", "物品施法用主人技能", "未实现"),
    (0x02000000, "SPELL_ATTR_EX2_DONT_BLOCK_MANA_REGEN", "不阻止法力回复", "施法不打断法力回复"),
    (0x04000000, "SPELL_ATTR_EX2_NO_SCHOOL_IMMUNITIES", "无视法术系免疫", "不受法术系免疫影响"),
    (0x08000000, "SPELL_ATTR_EX2_IGNORE_WEAPONSKILL", "无视武器技能", "未实现"),
    (0x10000000, "SPELL_ATTR_EX2_NOT_AN_ACTION", "不是动作", "不视为动作"),
    (0x20000000, "SPELL_ATTR_EX2_CANT_CRIT", "不可暴击", "法术不能暴击"),
    (0x40000000, "SPELL_ATTR_EX2_ACTIVE_THREAT", "主动威胁", "有主动威胁组件（未实现）"),
    (0x80000000, "SPELL_ATTR_EX2_RETAIN_ITEM_CAST", "保留物品施法", "保留物品施法 GUID"),
])

_add("SpellAttributesEx3", "属性Ex3 (SpellAttributesEx3)", "flags", [
    (0x00000001, "SPELL_ATTR_EX3_PVP_ENABLING", "开启PvP", "命中即视为敌对行为并开启 PvP"),
    (0x00000002, "SPELL_ATTR_EX3_NO_PROC_EQUIP_REQUIREMENT", "触发无装备要求", "触发不检查装备"),
    (0x00000004, "SPELL_ATTR_EX3_NO_CASTING_BAR_TEXT", "不显示施法条文字", "施法条不显示文字"),
    (0x00000008, "SPELL_ATTR_EX3_COMPLETELY_BLOCKED", "完全被格挡", "完全格挡"),
    (0x00000010, "SPELL_ATTR_EX3_NO_RES_TIMER", "无复活计时", "不产生复活计时"),
    (0x00000020, "SPELL_ATTR_EX3_NO_DURABILITY_LOSS", "不损失耐久", "不损失装备耐久"),
    (0x00000040, "SPELL_ATTR_EX3_NO_AVOIDANCE", "不可规避", "不可闪避/招架/格挡"),
    (0x00000080, "SPELL_ATTR_EX3_DOT_STACKING_RULE", "持续伤害独立叠层", "每个施法者独立叠层"),
    (0x00000100, "SPELL_ATTR_EX3_ONLY_ON_PLAYER", "仅对玩家", "只能以玩家为目标"),
    (0x00000200, "SPELL_ATTR_EX3_NOT_A_PROC", "不算触发", "周期性触发不按触发处理"),
    (0x00000400, "SPELL_ATTR_EX3_REQUIRES_MAIN_HAND_WEAPON", "需要主手武器", "必须装备主手武器"),
    (0x00000800, "SPELL_ATTR_EX3_ONLY_BATTLEGROUNDS", "仅战场", "只能在战场施放"),
    (0x00001000, "SPELL_ATTR_EX3_ONLY_ON_GHOSTS", "仅灵魂", "只能对灵魂施放"),
    (0x00002000, "SPELL_ATTR_EX3_HIDE_CHANNEL_BAR", "隐藏引导条", "隐藏引导条"),
    (0x00004000, "SPELL_ATTR_EX3_HIDE_IN_RAID_FILTER", "团队框架隐藏", "团队框架过滤器中隐藏"),
    (0x00008000, "SPELL_ATTR_EX3_NORMAL_RANGED_ATTACK", "普通远程攻击", "客户端按远程攻击处理"),
    (0x00010000, "SPELL_ATTR_EX3_SUPPRESS_CASTER_PROCS", "抑制施法者触发", "不触发施法者触发"),
    (0x00020000, "SPELL_ATTR_EX3_SUPPRESS_TARGET_PROCS", "抑制目标触发", "不触发目标触发"),
    (0x00040000, "SPELL_ATTR_EX3_ALWAYS_HIT", "必定命中", "必定命中目标"),
    (0x00080000, "SPELL_ATTR_EX3_INSTANT_TARGET_PROCS", "立即目标触发", "与法术批处理相关"),
    (0x00100000, "SPELL_ATTR_EX3_ALLOW_AURA_WHILE_DEAD", "死亡保留光环", "死亡后光环仍存在"),
    (0x00200000, "SPELL_ATTR_EX3_ONLY_PROC_OUTDOORS", "仅室外触发", "仅室外可触发"),
    (0x00400000, "SPELL_ATTR_EX3_CASTING_CANCELS_AUTOREPEAT", "施法取消自动重复", "施法打断自动重复"),
    (0x00800000, "SPELL_ATTR_EX3_NO_DAMAGE_HISTORY", "无伤害历史", "不记录伤害历史"),
    (0x01000000, "SPELL_ATTR_EX3_REQUIRES_OFFHAND_WEAPON", "需要副手武器", "必须装备副手武器"),
    (0x02000000, "SPELL_ATTR_EX3_TREAT_AS_PERIODIC", "视为周期性", "按周期性法术处理"),
    (0x04000000, "SPELL_ATTR_EX3_CAN_PROC_FROM_PROCS", "可被触发触发", "触发法术可再次触发"),
    (0x08000000, "SPELL_ATTR_EX3_ONLY_PROC_ON_CASTER", "仅对施法者触发", "只在施法者身上触发"),
    (0x10000000, "SPELL_ATTR_EX3_IGNORE_CASTER_AND_TARGET_RESTRICTIONS", "无视施法者与目标限制", "忽略双方限制"),
    (0x20000000, "SPELL_ATTR_EX3_IGNORE_CASTER_MODIFIERS", "无视施法者修正", "抗性仍影响伤害"),
    (0x40000000, "SPELL_ATTR_EX3_DO_NOT_DISPLAY_RANGE", "不显示射程", "客户端不显示射程"),
    (0x80000000, "SPELL_ATTR_EX3_NOT_ON_AOE_IMMUNE", "无视范围免疫", "不受范围免疫影响"),
])

_add("SpellAttributesEx4", "属性Ex4 (SpellAttributesEx4)", "flags", [
    (0x00000001, "SPELL_ATTR_EX4_NO_CAST_LOG", "不记施法日志", "不记录施法日志"),
    (0x00000002, "SPELL_ATTR_EX4_CLASS_TRIGGER_ONLY_ON_TARGET", "仅目标触发职业效果", "职业触发只对目标生效"),
    (0x00000004, "SPELL_ATTR_EX4_AURA_EXPIRES_OFFLINE", "离线光环过期", "离线时光环计时继续"),
    (0x00000008, "SPELL_ATTR_EX4_NO_HELPFUL_THREAT", "无增益威胁", "增益效果不产生威胁"),
    (0x00000010, "SPELL_ATTR_EX4_NO_HARMFUL_THREAT", "无减益威胁", "减益效果不产生威胁"),
    (0x00000020, "SPELL_ATTR_EX4_ALLOW_CLIENT_TARGETING", "允许客户端选目标", "允许客户端选择目标"),
    (0x00000040, "SPELL_ATTR_EX4_CANNOT_BE_STOLEN", "不可被偷取", "可驱散但不能被法术偷取"),
    (0x00000080, "SPELL_ATTR_EX4_ALLOW_CAST_WHILE_CASTING", "施法中可施放", "引导/施法中可用"),
    (0x00000100, "SPELL_ATTR_EX4_IGNORE_DAMAGE_TAKEN_MODIFIERS", "无视承受伤害修正", "忽略受伤修正"),
    (0x00000200, "SPELL_ATTR_EX4_COMBAT_FEEDBACK_WHEN_USABLE", "可用时战斗反馈", "可用时给出反馈"),
    (0x00000400, "SPELL_ATTR_EX4_WEAPON_SPEED_COST_SCALING", "武器速度消耗缩放", "消耗随武器速度缩放"),
    (0x00000800, "SPELL_ATTR_EX4_NO_PARTIAL_IMMUNITY", "无部分免疫", "不受部分免疫影响（如语言诅咒）"),
])
_STANCE_NAMES = {
    1: ("FORM_CAT", "猎豹形态", "德鲁伊猎豹形态"),
    2: ("FORM_TREE", "生命之树形态", "德鲁伊生命之树（旧）"),
    3: ("FORM_TRAVEL", "旅行形态", "德鲁伊旅行形态"),
    4: ("FORM_AQUA", "水生形态", "德鲁伊水栖形态"),
    5: ("FORM_BEAR", "熊形态", "德鲁伊熊形态"),
    6: ("FORM_AMBIENT", "环境形态", "环境变形（旧）"),
    7: ("FORM_GHOUL", "食尸鬼形态", "食尸鬼形态"),
    8: ("FORM_DIREBEAR", "巨熊形态", "德鲁伊巨熊形态"),
    14: ("FORM_CREATUREBEAR", "生物熊形态", "NPC 熊形态"),
    15: ("FORM_CREATURECAT", "生物豹形态", "NPC 豹形态"),
    16: ("FORM_GHOSTWOLF", "幽灵狼形态", "萨满幽灵狼形态"),
    17: ("FORM_BATTLESTANCE", "战斗姿态", "战士战斗姿态"),
    18: ("FORM_DEFENSIVESTANCE", "防御姿态", "战士防御姿态"),
    19: ("FORM_BERSERKERSTANCE", "狂暴姿态", "战士狂暴姿态"),
    28: ("FORM_SHADOW", "暗影形态", "牧师暗影形态"),
    30: ("FORM_STEALTH", "潜行", "盗贼潜行形态"),
    31: ("FORM_MOONKIN", "枭兽形态", "德鲁伊枭兽形态"),
    32: ("FORM_SPIRITOFREDEMPTION", "救赎之魂", "牧师救赎之魂形态"),
}
_add("StancesMask", "姿态/形态掩码 (ShapeshiftForm)", "flags", [
    (1 << (form - 1),
     _STANCE_NAMES.get(form, ("FORM_UNNAMED_%d" % form, "形态 %d（未命名）" % form,
                              "ShapeshiftForm = %d，源码未定义名称" % form))[0],
     _STANCE_NAMES.get(form, (None, "形态 %d（未命名）" % form))[1],
     _STANCE_NAMES.get(form, (None, None, "ShapeshiftForm = %d，源码未定义名称" % form))[2])
    for form in range(1, 33)
], note="位 = 1 << (ShapeshiftForm - 1)，例如猎豹形态(1)=1、巨熊形态(8)=128、战斗姿态(17)=65536")

_add("ItemClass", "装备类型 (ItemClass)", "single", [
    (-1, "ITEM_CLASS_NONE", "无限制", "不限制装备类型（常见默认值）"),
    (0, "ITEM_CLASS_CONSUMABLE", "消耗品", "消耗品"),
    (1, "ITEM_CLASS_CONTAINER", "容器", "容器/背包"),
    (2, "ITEM_CLASS_WEAPON", "武器", "武器（子类看 ItemSubclassWeapon）"),
    (3, "ITEM_CLASS_GEM", "宝石", "宝石（1.12 未用）"),
    (4, "ITEM_CLASS_ARMOR", "护甲", "护甲（子类看 ItemSubclassArmor）"),
    (5, "ITEM_CLASS_REAGENT", "材料", "施法材料"),
    (6, "ITEM_CLASS_PROJECTILE", "弹药", "弹药/投掷物"),
    (7, "ITEM_CLASS_TRADE_GOODS", "商品", "商品/贸易品"),
    (8, "ITEM_CLASS_GENERIC", "通用", "通用物品"),
    (9, "ITEM_CLASS_RECIPE", "配方", "配方/图纸"),
    (10, "ITEM_CLASS_MONEY", "金钱", "金钱"),
    (11, "ITEM_CLASS_QUIVER", "箭袋", "箭袋/弹药袋"),
    (12, "ITEM_CLASS_QUEST", "任务物品", "任务物品"),
    (13, "ITEM_CLASS_KEY", "钥匙", "钥匙"),
    (14, "ITEM_CLASS_PERMANENT", "永久物品", "永久物品"),
    (15, "ITEM_CLASS_MISC", "杂项", "杂项物品"),
])

_add("InventoryTypeMask", "装备部位掩码 (InventoryType)", "flags", [
    (1 << 1, "INVTYPE_HEAD", "头部", "INVTYPE_HEAD = 1"),
    (1 << 2, "INVTYPE_NECK", "颈部", "INVTYPE_NECK = 2"),
    (1 << 3, "INVTYPE_SHOULDERS", "肩部", "INVTYPE_SHOULDERS = 3"),
    (1 << 4, "INVTYPE_BODY", "衬衣", "INVTYPE_BODY = 4"),
    (1 << 5, "INVTYPE_CHEST", "胸部", "INVTYPE_CHEST = 5"),
    (1 << 6, "INVTYPE_WAIST", "腰部", "INVTYPE_WAIST = 6"),
    (1 << 7, "INVTYPE_LEGS", "腿部", "INVTYPE_LEGS = 7"),
    (1 << 8, "INVTYPE_FEET", "脚部", "INVTYPE_FEET = 8"),
    (1 << 9, "INVTYPE_WRISTS", "手腕", "INVTYPE_WRISTS = 9"),
    (1 << 10, "INVTYPE_HANDS", "手部", "INVTYPE_HANDS = 10"),
    (1 << 11, "INVTYPE_FINGER", "手指", "INVTYPE_FINGER = 11"),
    (1 << 12, "INVTYPE_TRINKET", "饰品", "INVTYPE_TRINKET = 12"),
    (1 << 13, "INVTYPE_WEAPON", "单手武器", "INVTYPE_WEAPON = 13"),
    (1 << 14, "INVTYPE_SHIELD", "盾牌", "INVTYPE_SHIELD = 14"),
    (1 << 15, "INVTYPE_RANGED", "远程", "INVTYPE_RANGED = 15"),
    (1 << 16, "INVTYPE_CLOAK", "披风", "INVTYPE_CLOAK = 16"),
    (1 << 17, "INVTYPE_2HWEAPON", "双手武器", "INVTYPE_2HWEAPON = 17"),
    (1 << 18, "INVTYPE_BAG", "背包", "INVTYPE_BAG = 18"),
    (1 << 19, "INVTYPE_TABARD", "战袍", "INVTYPE_TABARD = 19"),
    (1 << 20, "INVTYPE_ROBE", "长袍", "INVTYPE_ROBE = 20"),
    (1 << 21, "INVTYPE_WEAPONMAINHAND", "主手武器", "INVTYPE_WEAPONMAINHAND = 21"),
    (1 << 22, "INVTYPE_WEAPONOFFHAND", "副手武器", "INVTYPE_WEAPONOFFHAND = 22"),
    (1 << 23, "INVTYPE_HOLDABLE", "副手物品", "INVTYPE_HOLDABLE = 23"),
    (1 << 24, "INVTYPE_AMMO", "弹药", "INVTYPE_AMMO = 24"),
    (1 << 25, "INVTYPE_THROWN", "投掷武器", "INVTYPE_THROWN = 25"),
    (1 << 26, "INVTYPE_RANGEDRIGHT", "远程武器", "INVTYPE_RANGEDRIGHT = 26"),
    (1 << 27, "INVTYPE_QUIVER", "箭袋", "INVTYPE_QUIVER = 27"),
    (1 << 28, "INVTYPE_RELIC", "圣物", "INVTYPE_RELIC = 28"),
], note="位 = 1 << InventoryType，例如头部=2、肩部=8、腿部=128")

# ============================================================================
# SkillLineAbility.dbc 用到的枚举（职业 / 种族掩码、学习方式）
# ============================================================================
_add("ClassMask", "职业限制 (ClassMask)", "flags", [
    (1 << 0, "CLASSMASK_WARRIOR", "战士", "CLASS_WARRIOR = 1"),
    (1 << 1, "CLASSMASK_PALADIN", "圣骑士", "CLASS_PALADIN = 2"),
    (1 << 2, "CLASSMASK_HUNTER", "猎人", "CLASS_HUNTER = 3"),
    (1 << 3, "CLASSMASK_ROGUE", "潜行者", "CLASS_ROGUE = 4"),
    (1 << 4, "CLASSMASK_PRIEST", "牧师", "CLASS_PRIEST = 5"),
    (1 << 6, "CLASSMASK_SHAMAN", "萨满祭司", "CLASS_SHAMAN = 7"),
    (1 << 7, "CLASSMASK_MAGE", "法师", "CLASS_MAGE = 8"),
    (1 << 8, "CLASSMASK_WARLOCK", "术士", "CLASS_WARLOCK = 9"),
    (1 << 10, "CLASSMASK_DRUID", "德鲁伊", "CLASS_DRUID = 11"),
], note="0 = 不限职业；位 = 1 << (职业ID - 1)，例如圣骑士 = 2、战士 = 1、德鲁伊 = 1024")

_add("RaceMask", "种族限制 (RaceMask)", "flags", [
    (1 << 0, "RACEMASK_HUMAN", "人类", "RACE_HUMAN = 1"),
    (1 << 1, "RACEMASK_ORC", "兽人", "RACE_ORC = 2"),
    (1 << 2, "RACEMASK_DWARF", "矮人", "RACE_DWARF = 3"),
    (1 << 3, "RACEMASK_NIGHTELF", "暗夜精灵", "RACE_NIGHTELF = 4"),
    (1 << 4, "RACEMASK_UNDEAD", "亡灵", "RACE_UNDEAD_PLAYER = 5"),
    (1 << 5, "RACEMASK_TAUREN", "牛头人", "RACE_TAUREN = 6"),
    (1 << 6, "RACEMASK_GNOME", "侏儒", "RACE_GNOME = 7"),
    (1 << 7, "RACEMASK_TROLL", "巨魔", "RACE_TROLL = 8"),
], note="0 = 不限种族；位 = 1 << (种族ID - 1)，例如人类 = 1、亡灵 = 16")

_add("AbilityLearnType", "学习方式 (learnOnGetSkill)", "single", [
    (0, "ABILITY_LEARNED_NONE", "不自动学习", "0：不会随技能/职业自动学会（职业技能、训练师技能通常为 0）"),
    (1, "ABILITY_LEARNED_ON_GET_PROFESSION_SKILL", "学会专业技能时获得",
     "1：获得对应专业技能时自动学会（商业技能配方类）"),
    (2, "ABILITY_LEARNED_ON_GET_RACE_OR_CLASS_SKILL", "学会种族/职业时获得",
     "2：获得对应种族或职业技能线时自动学会（如正义圣印 20154）"),
], note="SkillLineAbility.dbc 第 9 字段（learnOnGetSkill）")

# ============================================================================
# 字段名 → 枚举 key
# ============================================================================
FIELD_ENUMS = {
    "School": "SpellSchools",
    "Dispel": "DispelType",
    "Mechanic": "Mechanics",
    "Attributes": "SpellAttributes",
    "AttributesEx": "SpellAttributesEx",
    "AttributesEx2": "SpellAttributesEx2",
    "AttributesEx3": "SpellAttributesEx3",
    "AttributesEx4": "SpellAttributesEx4",
    "Stances": "StancesMask",
    "StancesNot": "StancesMask",
    "Targets": "SpellCastTargetFlags",
    "TargetCreatureType": "CreatureTypeMask",
    "CasterAuraState": "AuraState",
    "TargetAuraState": "AuraState",
    "InterruptFlags": "SpellInterruptFlags",
    "AuraInterruptFlags": "SpellAuraInterruptFlags",
    "ChannelInterruptFlags": "SpellAuraInterruptFlags",
    "ProcFlags": "ProcFlags",
    "PowerType": "Powers",
    "EquippedItemClass": "ItemClass",
    "EquippedItemSubClassMask": "EquippedItemSubClassMask",
    "EquippedItemInventoryTypeMask": "InventoryTypeMask",
    "SpellFamilyName": "SpellFamily",
    "DmgClass": "SpellDmgClass",
    "PreventionType": "SpellPreventionType",
    "AttributesServerside": "SpellAttributesServerside",
}
for _k in (1, 2, 3):
    FIELD_ENUMS["Effect%d" % _k] = "SpellEffects"
    FIELD_ENUMS["EffectMechanic%d" % _k] = "Mechanics"
    FIELD_ENUMS["EffectImplicitTargetA%d" % _k] = "SpellTarget"
    FIELD_ENUMS["EffectImplicitTargetB%d" % _k] = "SpellTarget"
    FIELD_ENUMS["EffectApplyAuraName%d" % _k] = "AuraType"


def get_field_enum(col_name, field=None):
    """按 DB 列名取枚举 key；返回 None 表示该字段没有枚举下拉。"""
    if col_name:
        return FIELD_ENUMS.get(col_name)
    return None


# ============================================================================
# 单值 / 位标志 辅助函数（编辑器 UI 与校验脚本共用）
# ============================================================================
def norm32(value):
    return int(value) & 0xFFFFFFFF


def match_single(enum_id, value):
    """在 single 枚举中按 32 位无符号语义找匹配项；找不到返回 None。"""
    spec = ENUMS.get(enum_id)
    if not spec or spec["kind"] != "single":
        return None
    v = norm32(value)
    for it in spec["items"]:
        if norm32(it[0]) == v:
            return it
    return None


def option_text(it):
    """下拉菜单里的单行显示文本：值 · 中文名 (C++名)。"""
    return "%s · %s (%s)" % (it[0], it[2], it[1])


def format_single(enum_id, value):
    """把单值枚举格式化成中文说明文本；未知值返回 None。"""
    it = match_single(enum_id, value)
    if not it:
        return None
    return "%s (%s)" % (it[2], it[1])


def decode_flags(items, value):
    """把位掩码拆成 (已选条目列表, 未定义位掩码)。"""
    u = norm32(value)
    known = 0
    picked = []
    for it in items:
        bit = norm32(it[0])
        if bit and (u & bit) == bit:
            picked.append(it)
            known |= bit
    extra = u & ~known & 0xFFFFFFFF
    return picked, extra


def format_flags(items, value):
    """位掩码 → 中文摘要（如「火焰、冰霜」）；0 返回「无」。"""
    picked, extra = decode_flags(items, value)
    parts = [it[2] for it in picked]
    if extra:
        parts.append("未定义位 0x%X" % extra)
    return "、".join(parts) if parts else "无"


# ============================================================================
# 装备子类掩码：子类编号取决于 EquippedItemClass
# ============================================================================
_add("EquippedItemSubClassMask", "装备子类掩码 (ItemSubclass)", "flags", [],
     note="位 = 1 << 子类编号；子类列表取决于 EquippedItemClass（武器/护甲/弹药等）",
     allow_all=True, dynamic="subclass")

SUBCLASS_FLAGS = {
    2: ("武器子类 (ItemSubclassWeapon)", [
        (1 << 0, "ITEM_SUBCLASS_WEAPON_AXE", "单手斧", "AXE = 0"),
        (1 << 1, "ITEM_SUBCLASS_WEAPON_AXE2", "双手斧", "AXE2 = 1"),
        (1 << 2, "ITEM_SUBCLASS_WEAPON_BOW", "弓", "BOW = 2"),
        (1 << 3, "ITEM_SUBCLASS_WEAPON_GUN", "枪", "GUN = 3"),
        (1 << 4, "ITEM_SUBCLASS_WEAPON_MACE", "单手锤", "MACE = 4"),
        (1 << 5, "ITEM_SUBCLASS_WEAPON_MACE2", "双手锤", "MACE2 = 5"),
        (1 << 6, "ITEM_SUBCLASS_WEAPON_POLEARM", "长柄武器", "POLEARM = 6"),
        (1 << 7, "ITEM_SUBCLASS_WEAPON_SWORD", "单手剑", "SWORD = 7"),
        (1 << 8, "ITEM_SUBCLASS_WEAPON_SWORD2", "双手剑", "SWORD2 = 8"),
        (1 << 9, "ITEM_SUBCLASS_WEAPON_obsolete", "废弃武器", "obsolete = 9（旧）"),
        (1 << 10, "ITEM_SUBCLASS_WEAPON_STAFF", "法杖", "STAFF = 10"),
        (1 << 11, "ITEM_SUBCLASS_WEAPON_EXOTIC", "特殊武器1", "EXOTIC = 11"),
        (1 << 12, "ITEM_SUBCLASS_WEAPON_EXOTIC2", "特殊武器2", "EXOTIC2 = 12"),
        (1 << 13, "ITEM_SUBCLASS_WEAPON_FIST", "拳套", "FIST = 13"),
        (1 << 14, "ITEM_SUBCLASS_WEAPON_MISC", "杂项武器", "MISC = 14"),
        (1 << 15, "ITEM_SUBCLASS_WEAPON_DAGGER", "匕首", "DAGGER = 15"),
        (1 << 16, "ITEM_SUBCLASS_WEAPON_THROWN", "投掷武器", "THROWN = 16"),
        (1 << 17, "ITEM_SUBCLASS_WEAPON_SPEAR", "长矛", "SPEAR = 17"),
        (1 << 18, "ITEM_SUBCLASS_WEAPON_CROSSBOW", "弩", "CROSSBOW = 18"),
        (1 << 19, "ITEM_SUBCLASS_WEAPON_WAND", "魔杖", "WAND = 19"),
        (1 << 20, "ITEM_SUBCLASS_WEAPON_FISHING_POLE", "鱼竿", "FISHING_POLE = 20"),
    ]),
    4: ("护甲子类 (ItemSubclassArmor)", [
        (1 << 0, "ITEM_SUBCLASS_ARMOR_MISC", "杂项护甲", "MISC = 0"),
        (1 << 1, "ITEM_SUBCLASS_ARMOR_CLOTH", "布甲", "CLOTH = 1"),
        (1 << 2, "ITEM_SUBCLASS_ARMOR_LEATHER", "皮甲", "LEATHER = 2"),
        (1 << 3, "ITEM_SUBCLASS_ARMOR_MAIL", "锁甲", "MAIL = 3"),
        (1 << 4, "ITEM_SUBCLASS_ARMOR_PLATE", "板甲", "PLATE = 4"),
        (1 << 5, "ITEM_SUBCLASS_ARMOR_BUCKLER", "小圆盾", "BUCKLER = 5（旧）"),
        (1 << 6, "ITEM_SUBCLASS_ARMOR_SHIELD", "盾牌", "SHIELD = 6"),
        (1 << 7, "ITEM_SUBCLASS_ARMOR_LIBRAM", "圣契", "LIBRAM = 7"),
        (1 << 8, "ITEM_SUBCLASS_ARMOR_IDOL", "神像", "IDOL = 8"),
        (1 << 9, "ITEM_SUBCLASS_ARMOR_TOTEM", "图腾", "TOTEM = 9"),
    ]),
    6: ("弹药/投掷物子类 (ItemSubclassProjectile)", [
        (1 << 0, "ITEM_SUBCLASS_WAND", "魔杖", "WAND = 0"),
        (1 << 1, "ITEM_SUBCLASS_BOLT", "弩箭", "BOLT = 1"),
        (1 << 2, "ITEM_SUBCLASS_ARROW", "箭", "ARROW = 2"),
        (1 << 3, "ITEM_SUBCLASS_BULLET", "子弹", "BULLET = 3"),
        (1 << 4, "ITEM_SUBCLASS_THROWN", "投掷物", "THROWN = 4"),
    ]),
    7: ("商品子类 (ItemSubclassTradeGoods)", [
        (1 << 0, "ITEM_SUBCLASS_TRADE_GOODS", "商品", "TRADE_GOODS = 0"),
        (1 << 1, "ITEM_SUBCLASS_PARTS", "零件", "PARTS = 1"),
        (1 << 2, "ITEM_SUBCLASS_EXPLOSIVES", "爆炸物", "EXPLOSIVES = 2"),
        (1 << 3, "ITEM_SUBCLASS_DEVICES", "装置", "DEVICES = 3"),
        (1 << 5, "ITEM_SUBCLASS_CLOTH", "布料", "CLOTH = 5"),
        (1 << 6, "ITEM_SUBCLASS_LEATHER", "皮革", "LEATHER = 6"),
        (1 << 7, "ITEM_SUBCLASS_METAL_STONE", "金属/矿石", "METAL_STONE = 7"),
        (1 << 8, "ITEM_SUBCLASS_MEAT", "肉类", "MEAT = 8"),
        (1 << 9, "ITEM_SUBCLASS_HERB", "草药", "HERB = 9"),
        (1 << 10, "ITEM_SUBCLASS_ELEMENTAL", "元素材料", "ELEMENTAL = 10"),
        (1 << 11, "ITEM_SUBCLASS_TRADE_GOODS_OTHER", "其他商品", "TRADE_GOODS_OTHER = 11"),
        (1 << 12, "ITEM_SUBCLASS_ENCHANTING", "附魔材料", "ENCHANTING = 12"),
    ]),
    11: ("箭袋/弹药袋子类 (ItemSubclassQuiver)", [
        (1 << 0, "ITEM_SUBCLASS_QUIVER0", "箭袋0", "QUIVER0 = 0"),
        (1 << 1, "ITEM_SUBCLASS_QUIVER1", "箭袋1", "QUIVER1 = 1"),
        (1 << 2, "ITEM_SUBCLASS_QUIVER", "箭袋", "QUIVER = 2"),
        (1 << 3, "ITEM_SUBCLASS_AMMO_POUCH", "弹药袋", "AMMO_POUCH = 3"),
    ]),
    15: ("杂项子类 (ItemSubclassJunk)", [
        (1 << 0, "ITEM_SUBCLASS_JUNK", "杂项", "JUNK = 0"),
        (1 << 1, "ITEM_SUBCLASS_JUNK_REAGENT", "施法材料", "JUNK_REAGENT = 1"),
        (1 << 2, "ITEM_SUBCLASS_JUNK_PET", "宠物", "JUNK_PET = 2"),
        (1 << 3, "ITEM_SUBCLASS_JUNK_HOLIDAY", "节日物品", "JUNK_HOLIDAY = 3"),
        (1 << 4, "ITEM_SUBCLASS_JUNK_OTHER", "其他", "JUNK_OTHER = 4"),
        (1 << 5, "ITEM_SUBCLASS_JUNK_MOUNT", "坐骑", "JUNK_MOUNT = 5"),
    ]),
}


def subclass_flags(item_class):
    """按 EquippedItemClass 返回 (说明, 子类 flags 列表)；没有对应子类枚举返回 None。"""
    try:
        cls = int(item_class)
    except (TypeError, ValueError):
        return None
    if cls == 0xFFFFFFFF:  # 数据库里 -1 可能存成无符号
        cls = -1
    return SUBCLASS_FLAGS.get(cls)
