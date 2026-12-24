-- PlayerBots manager item for CMaNGOS Classic / Eluna.
-- Item entry 50000 uses the harmless Dummy Spell 18282. Clicking it fires
-- Eluna's ITEM gossip hooks, opens a real gossip dialog window, and returns
-- false from GOSSIP_EVENT_ON_HELLO so the dummy spell never casts.
--
-- Every operation is selected from the dialog. Nothing is written to chat
-- when the item is used; only short on-screen notifications report errors.

if not PlayerBots then
    print("[playerbots-manager] PlayerBots global API is missing; manager disabled")
    return
end

local ITEM_ENTRY = 50000
local SENDER = 50000
local VERSION = PlayerBots.GetVersion()
local UI_VERSION = "2.0-gossip"

local ICON = {
    CHAT = 0, BAG = 1, FLY = 2, BOOK = 3, WHEEL = 4, WHEEL2 = 5,
    MONEY = 6, TALK = 7, TABARD = 8, SWORD = 9, DOT = 10
}

-- Custom npc_text IDs created by z20261224_02_mangos_playerbot_manager_gossip_ui.sql
local HEADER = {
    MAIN = 59100, MY = 59101, RANDOM = 59102, BOT = 59103, ORDER = 59104,
    GLOBAL = 59105, CHEAT = 59106, DIAG = 59107, ADVANCED = 59108,
    HELP = 59109, RESULT = 59110, AOE = 59111
}

-- Small direct actions are < 100. Ranges never overlap:
--   MY_PAGE 1000+page, RANDOM_PAGE 2000+page, CHEAT_TOGGLE 3000+index,
--   ORDER 4000+index, PICK_SLOT 10000+slot.
local A = {
    MAIN = 1, CLOSE = 2, ACTION = 3, ORDERS = 4, GLOBAL = 5, CHEAT = 6,
    DIAG = 7, ADVANCED = 8, HELP = 9, RESULT = 10,
    RANDOMIZE_SUB = 11, REMOVE_CONFIRM = 12, DELETE_CONFIRM = 13,
    REMOVE_DO = 14, DELETE_DO = 15,
    AOE = 16, AOE_MASTER = 17, AOE_MELEE = 18, AOE_SPELL = 19, AOE_RANGED = 27,
    REVIVE = 20, REFRESH = 21, GEAR = 22, TELEPORT = 23, STRATEGY = 24, SUMMON = 25,
    RANDOM_FULL = 30, RANDOM_INSTA = 31, RANDOM_FIRST = 32,
    SCHED_TP_INPUT = 33, SCHED_STRAT_INPUT = 34,
    POP_UP = 40, POP_DOWN = 41, POP_INPUT = 42, ACT_UP = 43, ACT_DOWN = 44, ACT_INPUT = 45,
    MASS_REVIVE = 46, MASS_REFRESH = 47, MASS_RANDOMIZE = 48, RELOAD = 49,
    CHEAT_ALL = 50, CHEAT_NONE = 51,
    ADD_INPUT = 60, LOGOUT_INPUT = 61, PICK_NAME_INPUT = 62, CREATE_INPUT = 63,
    CMD_INPUT = 64, RND_INPUT = 65, ORDER_INPUT = 66,
    MY_PAGE = 1000, RANDOM_PAGE = 2000, CHEAT_TOGGLE = 3000,
    ORDER = 4000, PICK_SLOT = 10000
}

local CLASS_NAMES = {
    [1] = "战士", [2] = "圣骑士", [3] = "猎人", [4] = "盗贼",
    [5] = "牧师", [6] = "萨满", [7] = "法师", [8] = "术士", [9] = "德鲁伊"
}
local RACE_NAMES = {
    [1] = "人类", [2] = "兽人", [3] = "矮人", [4] = "暗夜精灵",
    [5] = "亡灵", [6] = "牛头人", [7] = "侏儒", [8] = "巨魔"
}
local RACE_EN = {
    [1] = "Human", [2] = "Orc", [3] = "Dwarf", [4] = "NightElf",
    [5] = "Undead", [6] = "Tauren", [7] = "Gnome", [8] = "Troll"
}
local CLASS_EN = {
    [1] = "Warrior", [2] = "Paladin", [3] = "Hunter", [4] = "Rogue",
    [5] = "Priest", [6] = "Shaman", [7] = "Mage", [8] = "Warlock", [9] = "Druid"
}

local CHEAT_FLAGS = {
    "TAXI", "GOLD", "HEALTH", "MANA", "POWER", "ITEM", "COOLDOWN",
    "REPAIR", "MOVESPEED", "ATTACKSPEED", "BREATH", "GLYPH", "QUEST"
}
local CHEAT_DESC = {
    TAXI = "飞行/出租", GOLD = "金币", HEALTH = "生命", MANA = "法力",
    POWER = "能量/怒气", ITEM = "物品/材料", COOLDOWN = "冷却",
    REPAIR = "修理", MOVESPEED = "移动速度", ATTACKSPEED = "攻击速度",
    BREATH = "水下呼吸", GLYPH = "雕文", QUEST = "任务"
}

local ORDERS = {
    { "follow", "跟随" }, { "stay", "原地待命" }, { "assist", "协助" },
    { "tank", "坦克" }, { "heal", "治疗" }, { "dps", "输出" },
    { "passive", "被动" }, { "reset", "重置策略" }, { "attack", "攻击" },
    { "pull", "开怪" }, { "release", "释放/收宠" }, { "flee", "逃跑" },
    { "spread", "分散" }
}

local sessions = {}

local function stateFor(player)
    local guid = player:GetGUIDLow()
    local st = sessions[guid]
    if not st then
        st = { selected = nil, slots = {}, result = nil }
        sessions[guid] = st
    end
    return st
end

local function getAoeSwitch()
    local sw = rawget(_G, "AOEAttackSwitch")
    if sw then return sw end
    local path = "lua_scripts/combat/aoe_attack_switch.lua"
    local f = io.open(path, "r")
    if not f then return nil end
    f:close()
    local chunk = loadfile(path)
    if not chunk then return nil end
    local ok, mod = pcall(chunk)
    if not ok then return nil end
    return rawget(_G, "AOEAttackSwitch") or (type(mod) == "table" and mod or nil)
end

local function clip(text, limit)
    text = tostring(text or "")
    limit = limit or 190
    if #text <= limit then return text end
    local cut = limit - 3
    while cut > 1 do
        local b = string.byte(text, cut + 1)
        if not b or b < 128 or b >= 192 then break end
        cut = cut - 1
    end
    return text:sub(1, cut) .. "..."
end

local function oneLine(text)
    return (tostring(text or ""):gsub("[%r%n]+", " "):gsub("%s+", " "))
end

local function notify(player, text)
    player:SendNotification(clip(oneLine(text), 220))
end

local function isAdmin(player)
    return (tonumber(player:GetGMRank()) or 0) >= 2
end

local function statusOf(player)
    return PlayerBots.GetStatus(player) or {}
end

local function percent(hp, maxHp)
    hp, maxHp = tonumber(hp) or 0, tonumber(maxHp) or 0
    if maxHp <= 0 then return 0 end
    return math.floor(hp * 100 / maxHp + 0.5)
end

local function shortBot(info)
    if not info then return "未选择" end
    return string.format("%s | Lv%d %s%s | HP %d%%",
        info.name or "?", info.level or 0,
        RACE_NAMES[info.race] or tostring(info.race or "?"),
        CLASS_NAMES[info.class] or tostring(info.class or "?"),
        percent(info.health, info.max_health))
end

local function selectedInfo(player)
    local st = stateFor(player)
    if not st.selected then return nil end
    local info = PlayerBots.GetBotInfo(st.selected)
    if not info then
        st.selected = nil
        return nil
    end
    return info
end

local function addOption(player, icon, label, action, coded, prompt)
    if coded then
        player:GossipMenuAddItem(icon, label, SENDER, action, true, prompt or "")
    else
        player:GossipMenuAddItem(icon, label, SENDER, action)
    end
end

local function sendMenu(player, item, headerId)
    player:GossipSendMenu(headerId, item)
end

local function cheatMaskName(mask)
    mask = tonumber(mask) or 0
    if mask <= 0 then return "无" end
    local names = {}
    for _, name in ipairs(CHEAT_FLAGS) do
        local bit = tonumber(PlayerBots.CHEAT[name]) or 0
        if bit > 0 and math.floor(mask / bit) % 2 == 1 then names[#names + 1] = name end
    end
    if #names == 0 then return "未知" end
    return table.concat(names, ",")
end

local function splitLines(value)
    local out = {}
    if type(value) == "table" then
        for _, line in ipairs(value) do
            for part in (tostring(line) .. "\n"):gmatch("(.-)\n") do
                if part ~= "" then out[#out + 1] = oneLine(part) end
            end
        end
    elseif value ~= nil then
        for part in (tostring(value) .. "\n"):gmatch("(.-)\n") do
            if part ~= "" then out[#out + 1] = oneLine(part) end
        end
    end
    return out
end

local function setResult(player, title, value, backAction)
    local lines = splitLines(value)
    if #lines == 0 then lines = { "（无返回内容）" } end
    local kept = {}
    for i = 1, math.min(#lines, 20) do kept[i] = lines[i] end
    if #lines > 20 then
        kept[#kept + 1] = string.format("... 还有 %d 行未显示", #lines - 20)
    end
    stateFor(player).result = {
        title = oneLine(title), lines = kept, back = backAction or A.ADVANCED
    }
end

local function showMain(player, item)
    local st = stateFor(player)
    local s = statusOf(player)
    local info = selectedInfo(player)
    player:GossipClearMenu()
    addOption(player, ICON.DOT, string.format(
        "状态：随机在线 %d | 我的 %d | 目标 %d..%d | 活动 %.0f%%（点击刷新）",
        tonumber(s.random_bots_online) or 0, tonumber(s.my_bots_online) or 0,
        tonumber(s.min_random_bots) or 0, tonumber(s.max_random_bots) or 0,
        tonumber(s.activity_percentage) or 0), A.MAIN)
    if info then
        addOption(player, ICON.CHAT, "当前机器人：" .. shortBot(info) .. " — 打开操作", A.ACTION)
    else
        addOption(player, ICON.CHAT, "当前未选择机器人 — 打开随机列表选择", A.RANDOM_PAGE + 1)
    end
    addOption(player, ICON.CHAT, string.format("我的机器人（%d）", tonumber(s.my_bots_online) or 0), A.MY_PAGE + 1)
    addOption(player, ICON.BAG, string.format("随机机器人（%d）", tonumber(s.random_bots_online) or 0), A.RANDOM_PAGE + 1)
    addOption(player, ICON.WHEEL, "单机器人操作：复活 / 装备 / 传送 / 策略 / 召唤", A.ACTION)
    addOption(player, ICON.TALK, "下指令：跟随 / 战斗定位 / 自定义命令", A.ORDERS)
    if isAdmin(player) then
        addOption(player, ICON.TALK, "全局管理：人口 / 活动 / 全体动作 / 重载", A.GLOBAL)
    else
        addOption(player, ICON.TALK, "全局管理（需要 GM 等级 2）", A.GLOBAL)
    end
    local aoeSwitch = getAoeSwitch()
    local aoeState = aoeSwitch and aoeSwitch.get() or nil
    if aoeState then
        local subOn = (aoeState.melee and 1 or 0) + (aoeState.spell and 1 or 0) + (aoeState.ranged and 1 or 0)
        addOption(player, ICON.SWORD, string.format("AoE 攻击脚本：总开关 %s | 已启用分类 %d/3（点击管理）",
            aoeState.enabled and "开" or "关（默认）", subOn), A.AOE)
    else
        addOption(player, ICON.SWORD, "AoE 攻击脚本：开关模块未加载", A.AOE)
    end
    addOption(player, ICON.DOT, "作弊 / 辅助开关", A.CHEAT)
    addOption(player, ICON.BOOK, "诊断：状态 / 位置 / 目标 / 策略 / 动作", A.DIAG)
    addOption(player, ICON.BOOK, "添加 / 创建 / 高级输入", A.ADVANCED)
    addOption(player, ICON.CHAT, "帮助 / Lua API", A.HELP)
    addOption(player, ICON.BOOK, "关闭窗口", A.CLOSE)
    st.slots = {}
    sendMenu(player, item, HEADER.MAIN)
end

local function showBotList(player, item, kind, page)
    local st = stateFor(player)
    local bots = kind == "my" and PlayerBots.GetMyBots(player) or PlayerBots.GetRandomBots()
    bots = bots or {}
    local perPage = 8
    local pages = math.max(1, math.ceil(#bots / perPage))
    page = math.max(1, math.min(pages, tonumber(page) or 1))
    player:GossipClearMenu()
    st.slots = {}
    if #bots == 0 then
        addOption(player, ICON.DOT, kind == "my"
            and "没有在线的“我的机器人”。点击刷新；可在“添加/创建/高级”里添加。"
            or "没有在线的随机机器人。点击刷新。", kind == "my" and (A.MY_PAGE + 1) or (A.RANDOM_PAGE + 1))
    else
        local first, last = (page - 1) * perPage + 1, math.min(page * perPage, #bots)
        for i = first, last do
            local info = bots[i]
            local flags = info.is_alive and "" or " [死亡]"
            if info.in_combat then flags = flags .. " [战斗]" end
            if info.is_random then flags = flags .. " [随机]" else flags = flags .. " [我的]" end
            local label = string.format("%s | Lv%d %s%s | HP %d%%%s",
                info.name, info.level or 0,
                RACE_NAMES[info.race] or tostring(info.race or "?"),
                CLASS_NAMES[info.class] or tostring(info.class or "?"),
                percent(info.health, info.max_health), flags)
            local slot = #st.slots + 1
            st.slots[slot] = info.name
            addOption(player, ICON.CHAT, label, A.PICK_SLOT + slot)
        end
    end
    local base = kind == "my" and A.MY_PAGE or A.RANDOM_PAGE
    if page > 1 then
        addOption(player, ICON.BOOK, "‹ 上一页", base + page - 1)
    end
    if page < pages then
        addOption(player, ICON.BOOK, string.format("下一页 ›（第 %d / %d 页）", page, pages), base + page + 1)
    else
        addOption(player, ICON.DOT, string.format("第 %d / %d 页（点击刷新）", page, pages), base + page)
    end
    addOption(player, ICON.CHAT, "返回主菜单", A.MAIN)
    sendMenu(player, item, kind == "my" and HEADER.MY or HEADER.RANDOM)
end

local function requireBot(player, item, needAdmin)
    if needAdmin and not isAdmin(player) then
        notify(player, "需要 GM 权限等级 2 或以上")
        showMain(player, item)
        return nil
    end
    local info = selectedInfo(player)
    if not info then
        notify(player, "请先在“我的机器人”或“随机机器人”里选择一个机器人")
        showBotList(player, item, "random", 1)
        return nil
    end
    return info
end

local function showBotActions(player, item)
    local info = requireBot(player, item, false)
    if not info then return end
    player:GossipClearMenu()
    addOption(player, ICON.DOT, "当前目标：" .. shortBot(info) .. "（点击刷新）", A.ACTION)
    addOption(player, ICON.TALK, "复活", A.REVIVE)
    addOption(player, ICON.BOOK, "刷新物品与装备", A.REFRESH)
    addOption(player, ICON.BAG, "重算最佳装备与法术", A.GEAR)
    addOption(player, ICON.FLY, "随机重生：完整 / 立即 / 初始", A.RANDOMIZE_SUB)
    addOption(player, ICON.FLY, "随机传送到适合等级的地点", A.TELEPORT)
    addOption(player, ICON.BOOK, "重新随机策略", A.STRATEGY)
    addOption(player, ICON.TALK, "召唤到身边", A.SUMMON)
    addOption(player, ICON.BOOK, "延迟传送（输入秒数）", A.SCHED_TP_INPUT, true, "秒数 0-86400")
    addOption(player, ICON.BOOK, "延迟换策略（输入秒数）", A.SCHED_STRAT_INPUT, true, "秒数 0-86400")
    if info.is_random then
        addOption(player, ICON.TALK, "移除随机机器人（不删角色）", A.REMOVE_CONFIRM)
        if isAdmin(player) then
            addOption(player, ICON.SWORD, "删除随机机器人角色（危险）", A.DELETE_CONFIRM)
        end
    end
    addOption(player, ICON.DOT, "打开作弊 / 辅助开关", A.CHEAT)
    addOption(player, ICON.BOOK, "查看实时诊断", A.DIAG)
    addOption(player, ICON.CHAT, "下指令 / 快捷命令", A.ORDERS)
    addOption(player, ICON.CHAT, "返回主菜单", A.MAIN)
    sendMenu(player, item, HEADER.BOT)
end

local function showRandomizeSub(player, item)
    local info = requireBot(player, item, false)
    if not info then return end
    player:GossipClearMenu()
    addOption(player, ICON.DOT, "随机重生目标：" .. shortBot(info), A.RANDOMIZE_SUB)
    addOption(player, ICON.FLY, "完整随机重生（Randomize）", A.RANDOM_FULL)
    addOption(player, ICON.FLY, "立即随机重生（InstaRandomize）", A.RANDOM_INSTA)
    addOption(player, ICON.FLY, "初始随机化（RandomizeFirst）", A.RANDOM_FIRST)
    addOption(player, ICON.CHAT, "返回机器人操作", A.ACTION)
    addOption(player, ICON.CHAT, "返回主菜单", A.MAIN)
    sendMenu(player, item, HEADER.BOT)
end

local function showOrders(player, item)
    local info = requireBot(player, item, false)
    if not info then return end
    player:GossipClearMenu()
    addOption(player, ICON.DOT, "指令目标：" .. shortBot(info) .. "（点击刷新）", A.ORDERS)
    for i, order in ipairs(ORDERS) do
        addOption(player, (order[1] == "attack" or order[1] == "pull") and ICON.SWORD or ICON.TALK,
            string.format("%s — %s", order[1], order[2]), A.ORDER + i - 1)
    end
    addOption(player, ICON.TALK, "自定义指令（点击后输入文字）", A.ORDER_INPUT, true, "机器人指令，例如 follow / stop")
    addOption(player, ICON.CHAT, "返回机器人操作", A.ACTION)
    addOption(player, ICON.CHAT, "返回主菜单", A.MAIN)
    sendMenu(player, item, HEADER.ORDER)
end

local function showGlobal(player, item)
    if not isAdmin(player) then
        notify(player, "全局管理需要 GM 等级 2 或以上")
        showMain(player, item)
        return
    end
    local s = statusOf(player)
    local minBots, maxBots = tonumber(s.min_random_bots) or 0, tonumber(s.max_random_bots) or 0
    local activity = tonumber(s.activity_percentage) or 0
    player:GossipClearMenu()
    addOption(player, ICON.DOT, string.format(
        "随机在线 %d | 目标 %d..%d | 活动 %.0f%% | 最大允许 %d（点击刷新）",
        tonumber(s.random_bots_online) or 0, minBots, maxBots, activity,
        tonumber(s.max_allowed_bots) or 0), A.GLOBAL)
    addOption(player, ICON.TALK, string.format("目标人口 +5（当前 %d）", maxBots), A.POP_UP)
    addOption(player, ICON.TALK, string.format("目标人口 -5（当前 %d）", maxBots), A.POP_DOWN)
    addOption(player, ICON.BOOK, "输入精确人口（格式：最小值 最大值）", A.POP_INPUT, true, "例如 15 20；只填一个数字则 min=max")
    addOption(player, ICON.TALK, string.format("活动强度 +10%%（当前 %.0f%%）", activity), A.ACT_UP)
    addOption(player, ICON.TALK, string.format("活动强度 -10%%（当前 %.0f%%）", activity), A.ACT_DOWN)
    addOption(player, ICON.BOOK, "输入活动强度（0-100）", A.ACT_INPUT, true, "0 到 100")
    addOption(player, ICON.TALK, "全体随机机器人复活", A.MASS_REVIVE)
    addOption(player, ICON.TALK, "全体随机机器人刷新", A.MASS_REFRESH)
    addOption(player, ICON.TALK, "全体随机机器人随机重生（较慢）", A.MASS_RANDOMIZE)
    addOption(player, ICON.BOOK, "重新读取 aiplayerbot.conf", A.RELOAD)
    addOption(player, ICON.CHAT, "返回主菜单", A.MAIN)
    sendMenu(player, item, HEADER.GLOBAL)
end

local function showCheat(player, item)
    local info = requireBot(player, item, false)
    if not info then return end
    local mask = tonumber(PlayerBots.GetBotCheat(info.name)) or 0
    if mask < 0 then mask = 0 end
    player:GossipClearMenu()
    addOption(player, ICON.DOT, string.format("目标：%s | mask=%d | %s（点击刷新）",
        info.name, mask, cheatMaskName(mask)), A.CHEAT)
    addOption(player, ICON.TALK, "打开全部作弊位（ALL）", A.CHEAT_ALL)
    addOption(player, ICON.TALK, "关闭全部作弊位（NONE）", A.CHEAT_NONE)
    for i, name in ipairs(CHEAT_FLAGS) do
        local bit = tonumber(PlayerBots.CHEAT[name]) or 0
        local on = bit > 0 and math.floor(mask / bit) % 2 == 1
        addOption(player, on and ICON.DOT or ICON.CHAT,
            string.format("[%s] %s — %s", on and "开" or "关", name, CHEAT_DESC[name] or ""),
            A.CHEAT_TOGGLE + i - 1)
    end
    addOption(player, ICON.CHAT, "返回机器人操作", A.ACTION)
    addOption(player, ICON.CHAT, "返回主菜单", A.MAIN)
    sendMenu(player, item, HEADER.CHEAT)
end

local function showDiag(player, item)
    local info = requireBot(player, item, false)
    if not info then return end
    local diag = PlayerBots.GetBotDiagnostics(info.name) or {}
    player:GossipClearMenu()
    addOption(player, ICON.DOT, "刷新诊断：" .. shortBot(info), A.DIAG)
    addOption(player, ICON.DOT, "状态：" .. clip(oneLine(diag.state or "?"), 120)
        .. " | HP：" .. clip(oneLine(diag.hp or "?"), 80), A.DIAG)
    addOption(player, ICON.FLY, "位置：" .. clip(oneLine(diag.position or ""), 150), A.DIAG)
    addOption(player, ICON.SWORD, "目标：" .. clip(oneLine(diag.target or "无"), 150), A.DIAG)
    addOption(player, ICON.DOT, "战斗：" .. clip(oneLine(diag.combat or ""), 150), A.DIAG)
    addOption(player, ICON.BOOK, "动作：" .. clip(oneLine(diag.action or ""), 150), A.DIAG)
    addOption(player, ICON.BOOK, "策略：" .. clip(oneLine(diag.strategy or ""), 150), A.DIAG)
    addOption(player, ICON.FLY, "旅行：" .. clip(oneLine(diag.travel or ""), 150), A.DIAG)
    addOption(player, ICON.BAG, "预算：" .. clip(oneLine(diag.budget or ""), 150), A.DIAG)
    addOption(player, ICON.CHAT, "返回机器人操作", A.ACTION)
    addOption(player, ICON.CHAT, "返回主菜单", A.MAIN)
    sendMenu(player, item, HEADER.DIAG)
end

local function showAdvanced(player, item)
    player:GossipClearMenu()
    addOption(player, ICON.TALK, "添加机器人到队伍 / 账户（点击输入名字）", A.ADD_INPUT, true, "机器人名字")
    addOption(player, ICON.TALK, "收回我的机器人（点击输入名字）", A.LOGOUT_INPUT, true, "机器人名字")
    addOption(player, ICON.BOOK, "按名字选择机器人（点击输入名字）", A.PICK_NAME_INPUT, true, "机器人名字")
    if isAdmin(player) then
        addOption(player, ICON.TALK, "创建随机机器人（输入：名字 种族 职业 等级）", A.CREATE_INPUT, true, "例如 Botty 1 2 60")
    end
    addOption(player, ICON.BOOK, "玩家机器人管理器命令（输入参数）", A.CMD_INPUT, true, "例如 help / list / gear BotName")
    if isAdmin(player) then
        addOption(player, ICON.BOOK, "随机管理器命令（GM，输入参数）", A.RND_INPUT, true, "例如 help / gear BotName")
    end
    addOption(player, ICON.CHAT, "返回主菜单", A.MAIN)
    sendMenu(player, item, HEADER.ADVANCED)
end

local function showHelp(player, item)
    player:GossipClearMenu()
    addOption(player, ICON.DOT, "对话窗口 v" .. UI_VERSION .. " | Lua API v" .. VERSION, A.HELP)
    addOption(player, ICON.CHAT, "使用：点击带图标的条目执行；带“输入”的条目会弹出文本输入框。", A.HELP)
    addOption(player, ICON.CHAT, "选择机器人：进入“我的机器人”或“随机机器人”，点击名字即选中。", A.HELP)
    addOption(player, ICON.CHAT, "页面：列表支持上一页/下一页；各子页都有返回；物品可随时再次点击。", A.HELP)
    addOption(player, ICON.CHAT, "指令：常用 follow/stay/tank/heal/dps... 或自定义文字。", A.HELP)
    addOption(player, ICON.CHAT, "全局/创建/删除/原始命令需要 GM 等级 2+；作弊开关仅用于自己的测试机器人。", A.HELP)
    addOption(player, ICON.SWORD, "AoE 攻击脚本：主菜单进入管理；默认关闭，可分别开关普通攻击/技能/远程；!aoe 可快捷切总开关。", A.HELP)
    addOption(player, ICON.BOOK, "Lua API：全局 PlayerBots 表，34 个管理函数与 PlayerBots.CHEAT 常量。", A.HELP)
    addOption(player, ICON.CHAT, "返回主菜单", A.MAIN)
    sendMenu(player, item, HEADER.HELP)
end

local function showResult(player, item)
    local st = stateFor(player)
    local result = st.result or { title = "命令输出", lines = { "（空）" }, back = A.ADVANCED }
    player:GossipClearMenu()
    addOption(player, ICON.DOT, "结果：" .. clip(result.title, 170) .. "（点击刷新）", A.RESULT)
    for _, line in ipairs(result.lines) do
        addOption(player, ICON.CHAT, clip(line, 190), A.RESULT)
    end
    addOption(player, ICON.CHAT, "返回", result.back or A.ADVANCED)
    sendMenu(player, item, HEADER.RESULT)
end

local function showRemoveConfirm(player, item)
    local info = requireBot(player, item, false)
    if not info then return end
    player:GossipClearMenu()
    addOption(player, ICON.SWORD, "确认移除随机机器人：" .. info.name .. "（不删除角色）", A.REMOVE_DO)
    addOption(player, ICON.CHAT, "取消，返回机器人操作", A.ACTION)
    sendMenu(player, item, HEADER.BOT)
end

local function showDeleteConfirm(player, item)
    local info = requireBot(player, item, true)
    if not info then return end
    player:GossipClearMenu()
    addOption(player, ICON.SWORD, "确认永久删除随机机器人角色：" .. info.name, A.DELETE_DO)
    addOption(player, ICON.CHAT, "取消，返回机器人操作", A.ACTION)
    sendMenu(player, item, HEADER.BOT)
end

local function showAoeMenu(player, item)
    local sw = getAoeSwitch()
    if not sw then
        notify(player, "AoE 攻击开关模块未安装：lua_scripts/combat/aoe_attack_switch.lua")
        showMain(player, item)
        return
    end
    local s = sw.get()
    local function mark(v) return v and "开" or "关" end
    local function effective(channel)
        if not s.enabled then return "总开关关闭，不生效" end
        return s[channel] and "生效中" or "该分类已关闭"
    end
    player:GossipClearMenu()
    addOption(player, ICON.SWORD, string.format("总开关：%s（点击%s）",
        s.enabled and "开" or "关（默认）", s.enabled and "关闭" or "开启"), A.AOE_MASTER)
    addOption(player, ICON.SWORD, string.format("[%s] 普通攻击：近战白字扩散 — %s",
        mark(s.melee), effective("melee")), A.AOE_MELEE)
    addOption(player, ICON.SWORD, string.format("[%s] 技能：单体伤害技能/法术扩散 — %s",
        mark(s.spell), effective("spell")), A.AOE_SPELL)
    addOption(player, ICON.FLY, string.format("[%s] 远程：猎人自动射击 / 魔杖 / 投掷 — %s",
        mark(s.ranged), effective("ranged")), A.AOE_RANGED)
    addOption(player, ICON.DOT, "说明：三类都受总开关控制；总开关关闭时全部不扩散。", A.AOE)
    addOption(player, ICON.BOOK, "开关持久化到 lua_scripts/combat/aoe_attack_switch.state", A.AOE)
    addOption(player, ICON.CHAT, "返回主菜单", A.MAIN)
    sendMenu(player, item, HEADER.AOE)
end

local function firstMessage(result, fallback)
    if type(result) == "table" and result[1] then return oneLine(result[1]) end
    if result ~= nil then return oneLine(result) end
    return fallback or ""
end

local function afterSimpleAction(player, item, ok, successText, failText, page)
    if ok then notify(player, successText) else notify(player, failText or "操作失败") end
    if page == "cheat" then showCheat(player, item)
    elseif page == "orders" then showOrders(player, item)
    elseif page == "randomize" then showRandomizeSub(player, item)
    else showBotActions(player, item) end
end

local function setPopulation(player, item, minBots, maxBots)
    local ok, value = PlayerBots.SetBotPopulation(minBots, maxBots)
    if ok then
        notify(player, string.format("目标人口已设为 %d..%d（运行时）", minBots, maxBots))
    else
        notify(player, value or "人口设置失败")
    end
    showGlobal(player, item)
end

local function handleSelect(player, item, action, code)
    local st = stateFor(player)
    code = code and tostring(code) or ""
    if code ~= "" then code = code:gsub("^%s+", ""):gsub("%s+$", "") end
    action = tonumber(action) or 0

    if action == A.MAIN then showMain(player, item)
    elseif action == A.CLOSE then player:GossipComplete()
    elseif action == A.AOE then showAoeMenu(player, item)
    elseif action == A.AOE_MASTER or action == A.AOE_MELEE or action == A.AOE_SPELL or action == A.AOE_RANGED then
        local sw = getAoeSwitch()
        if not sw then notify(player, "AoE 攻击开关模块未加载"); showMain(player, item); return end
        local before = sw.get()
        local ok
        if action == A.AOE_MASTER then
            ok = sw.setEnabled(not before.enabled)
            notify(player, ok and ("AoE 攻击总开关已" .. (before.enabled and "关闭" or "开启")) or "写入 AoE 开关失败")
        else
            local channel = action == A.AOE_MELEE and "melee" or (action == A.AOE_SPELL and "spell" or "ranged")
            ok = sw.setChannel(channel, not before[channel])
            local label = channel == "melee" and "普通攻击" or (channel == "spell" and "技能" or "远程")
            notify(player, ok and ("AoE " .. label .. "扩散已" .. (before[channel] and "关闭" or "开启")) or "写入 AoE 开关失败")
        end
        showAoeMenu(player, item)
    elseif action == A.HELP then showHelp(player, item)
    elseif action == A.RESULT then showResult(player, item)
    elseif action == A.ADVANCED then showAdvanced(player, item)
    elseif action == A.ORDER_INPUT then
        local info = requireBot(player, item, false); if not info then return end
        if code == "" then showOrders(player, item); return end
        local result = PlayerBots.OrderBot(player, info.name, code)
        notify(player, "已发送指令：" .. code)
        setResult(player, "指令 → " .. info.name .. "：" .. code, result, A.ORDERS)
        showResult(player, item)
    elseif action == A.ADD_INPUT then
        if code == "" then showAdvanced(player, item); return end
        local result = PlayerBots.AddBot(player, code)
        setResult(player, "添加机器人：" .. code, result, A.ADVANCED)
        showResult(player, item)
    elseif action == A.LOGOUT_INPUT then
        if code == "" then showAdvanced(player, item); return end
        local result = PlayerBots.LogoutBot(player, code)
        setResult(player, "收回机器人：" .. code, result, A.ADVANCED)
        showResult(player, item)
    elseif action == A.PICK_NAME_INPUT then
        local info = code ~= "" and PlayerBots.GetBotInfo(code) or nil
        if not info then notify(player, "找不到在线机器人：" .. code); showAdvanced(player, item); return end
        st.selected = info.name
        showBotActions(player, item)
    elseif action == A.CREATE_INPUT then
        if not isAdmin(player) then notify(player, "创建随机机器人需要 GM 等级 2 或以上"); showAdvanced(player, item); return end
        local name, race, cls, level = code:match("^(%S+)%s+(%d+)%s+(%d+)%s+(%d+)$")
        race, cls, level = tonumber(race), tonumber(cls), tonumber(level)
        if not name or #name > 12 or not race or race < 1 or race > 8
            or not cls or cls < 1 or cls > 9 or not level or level < 1 or level > 60 then
            notify(player, "格式：名字 种族(1-8) 职业(1-9) 等级(1-60)，名字最长12字符")
            showAdvanced(player, item); return
        end
        local result = PlayerBots.RandomCommand(string.format(
            "create name=%s race=%d class=%d level=%d", name, race, cls, level), player)
        setResult(player, string.format("创建随机机器人 %s race=%d class=%d level=%d（随后用“添加机器人”上线）",
            name, race, cls, level), result, A.ADVANCED)
        showResult(player, item)
    elseif action == A.CMD_INPUT then
        if code == "" then showAdvanced(player, item); return end
        local result = PlayerBots.Command(player, code)
        setResult(player, "玩家机器人管理器命令：" .. code, result, A.ADVANCED)
        showResult(player, item)
    elseif action == A.RND_INPUT then
        if not isAdmin(player) then notify(player, "随机管理器命令需要 GM 等级 2 或以上"); showAdvanced(player, item); return end
        if code == "" then showAdvanced(player, item); return end
        local result = PlayerBots.RandomCommand(code, player)
        setResult(player, "随机管理器命令：" .. code, result, A.ADVANCED)
        showResult(player, item)
    elseif action == A.ORDERS then showOrders(player, item)
    elseif action == A.CHEAT then showCheat(player, item)
    elseif action == A.DIAG then showDiag(player, item)
    elseif action == A.GLOBAL then showGlobal(player, item)
    elseif action == A.ACTION then showBotActions(player, item)
    elseif action == A.RANDOMIZE_SUB then showRandomizeSub(player, item)
    elseif action == A.REMOVE_CONFIRM then showRemoveConfirm(player, item)
    elseif action == A.DELETE_CONFIRM then showDeleteConfirm(player, item)
    elseif action == A.REMOVE_DO then
        local info = requireBot(player, item, false); if not info then return end
        local ok = PlayerBots.RemoveRandomBot(info.name)
        if ok then st.selected = nil end
        notify(player, ok and ("已排队移除 " .. info.name) or "只能移除在线的随机机器人")
        if ok then showBotList(player, item, "random", 1) else showBotActions(player, item) end
    elseif action == A.DELETE_DO then
        local info = requireBot(player, item, true); if not info then return end
        if not info.is_random then notify(player, "只能删除在线随机机器人"); showBotActions(player, item); return end
        local result = PlayerBots.RandomCommand("delete " .. info.name, player)
        st.selected = nil
        setResult(player, "删除随机机器人：" .. info.name, result, A.RANDOM_PAGE + 1)
        local lines = splitLines(result)
        local ok = #lines > 0 and lines[1]:lower():find("ok", 1, true) ~= nil
        st.result.back = A.RANDOM_PAGE + 1
        if ok then showResult(player, item) else showResult(player, item) end
    elseif action == A.REVIVE then
        local info = requireBot(player, item, false); if not info then return end
        afterSimpleAction(player, item, PlayerBots.ReviveBot(info.name),
            "已排队复活 " .. info.name, "复活操作失败", "bot")
    elseif action == A.REFRESH then
        local info = requireBot(player, item, false); if not info then return end
        afterSimpleAction(player, item, PlayerBots.RefreshBot(info.name),
            "已排队刷新 " .. info.name, "刷新操作失败", "bot")
    elseif action == A.GEAR then
        local info = requireBot(player, item, false); if not info then return end
        afterSimpleAction(player, item, PlayerBots.UpdateGearBot(info.name),
            "已排队重算装备 " .. info.name, "装备操作失败", "bot")
    elseif action == A.TELEPORT then
        local info = requireBot(player, item, false); if not info then return end
        afterSimpleAction(player, item, PlayerBots.TeleportBot(info.name),
            "已排队随机传送 " .. info.name, "传送操作失败", "bot")
    elseif action == A.STRATEGY then
        local info = requireBot(player, item, false); if not info then return end
        afterSimpleAction(player, item, PlayerBots.ChangeStrategyBot(info.name),
            "已排队重随策略 " .. info.name, "换策略失败", "bot")
    elseif action == A.SUMMON then
        local info = requireBot(player, item, false); if not info then return end
        local ok = PlayerBots.SummonBot(player, info.name)
        notify(player, ok and ("已发送召唤请求给 " .. info.name) or "召唤失败：目标可能死亡/战斗中")
        showBotActions(player, item)
    elseif action == A.SCHED_TP_INPUT then
        local info = requireBot(player, item, false); if not info then return end
        local seconds = tonumber(code)
        if not seconds or seconds < 0 or seconds > 86400 then notify(player, "请输入 0-86400 的秒数"); showBotActions(player, item); return end
        seconds = math.floor(seconds)
        notify(player, PlayerBots.ScheduleTeleportBot(info.name, seconds)
            and string.format("已排队：%s 在 %d 秒后传送", info.name, seconds) or "排程传送失败")
        showBotActions(player, item)
    elseif action == A.SCHED_STRAT_INPUT then
        local info = requireBot(player, item, false); if not info then return end
        local seconds = tonumber(code)
        if not seconds or seconds < 0 or seconds > 86400 then notify(player, "请输入 0-86400 的秒数"); showBotActions(player, item); return end
        seconds = math.floor(seconds)
        notify(player, PlayerBots.ScheduleStrategyBot(info.name, seconds)
            and string.format("已排队：%s 在 %d 秒后换策略", info.name, seconds) or "排程换策略失败")
        showBotActions(player, item)
    elseif action == A.RANDOM_FULL or action == A.RANDOM_INSTA or action == A.RANDOM_FIRST then
        local info = requireBot(player, item, false); if not info then return end
        local mode = action == A.RANDOM_INSTA and "insta" or (action == A.RANDOM_FIRST and "first" or "full")
        afterSimpleAction(player, item, PlayerBots.RandomizeBot(info.name, mode),
            "已排队随机重生 " .. info.name .. "（" .. mode .. "）", "随机重生失败", "randomize")
    elseif action == A.POP_UP or action == A.POP_DOWN then
        if not isAdmin(player) then notify(player, "需要 GM 等级 2 或以上"); showMain(player, item); return end
        local s = statusOf(player)
        local current = tonumber(s.max_random_bots) or 0
        local delta = action == A.POP_UP and 5 or -5
        local target = math.max(0, math.min(1000, current + delta))
        setPopulation(player, item, target, target)
    elseif action == A.POP_INPUT then
        if not isAdmin(player) then notify(player, "需要 GM 等级 2 或以上"); showMain(player, item); return end
        local a, b = code:match("^(%d+)%s+(%d+)$")
        if not a then a = code:match("^(%d+)$"); b = a end
        local minBots, maxBots = tonumber(a), tonumber(b)
        if not minBots or not maxBots then notify(player, "格式：最小值 最大值（例如 15 20）"); showGlobal(player, item); return end
        setPopulation(player, item, minBots, maxBots)
    elseif action == A.ACT_UP or action == A.ACT_DOWN then
        if not isAdmin(player) then notify(player, "需要 GM 等级 2 或以上"); showMain(player, item); return end
        local current = tonumber(statusOf(player).activity_percentage) or 0
        local value = current + (action == A.ACT_UP and 10 or -10)
        local actual = PlayerBots.SetActivityPercentage(value)
        notify(player, string.format("活动强度已设为 %.0f%%", tonumber(actual) or 0))
        showGlobal(player, item)
    elseif action == A.ACT_INPUT then
        if not isAdmin(player) then notify(player, "需要 GM 等级 2 或以上"); showMain(player, item); return end
        local value = tonumber(code)
        if not value or value < 0 or value > 100 then notify(player, "请输入 0-100 的数字"); showGlobal(player, item); return end
        local actual = PlayerBots.SetActivityPercentage(value)
        notify(player, string.format("活动强度已设为 %.0f%%", tonumber(actual) or 0))
        showGlobal(player, item)
    elseif action == A.MASS_REVIVE then
        if not isAdmin(player) then notify(player, "需要 GM 等级 2 或以上"); showMain(player, item); return end
        notify(player, PlayerBots.MassRevive() and "已排队：全体随机机器人复活" or "PlayerBots 未启用")
        showGlobal(player, item)
    elseif action == A.MASS_REFRESH then
        if not isAdmin(player) then notify(player, "需要 GM 等级 2 或以上"); showMain(player, item); return end
        notify(player, PlayerBots.MassRefresh() and "已排队：全体随机机器人刷新" or "PlayerBots 未启用")
        showGlobal(player, item)
    elseif action == A.MASS_RANDOMIZE then
        if not isAdmin(player) then notify(player, "需要 GM 等级 2 或以上"); showMain(player, item); return end
        notify(player, PlayerBots.MassRandomize() and "已排队：全体随机机器人随机重生" or "PlayerBots 未启用")
        showGlobal(player, item)
    elseif action == A.RELOAD then
        if not isAdmin(player) then notify(player, "需要 GM 等级 2 或以上"); showMain(player, item); return end
        notify(player, PlayerBots.ReloadConfig() and "已排队：重新读取 aiplayerbot.conf" or "重载失败")
        showGlobal(player, item)
    elseif action == A.CHEAT_ALL or action == A.CHEAT_NONE then
        local info = requireBot(player, item, false); if not info then return end
        local mask = action == A.CHEAT_ALL and PlayerBots.CHEAT.ALL or 0
        notify(player, PlayerBots.SetBotCheat(info.name, mask)
            and ("已设置 " .. info.name .. " 作弊位：" .. cheatMaskName(mask)) or "设置作弊位失败")
        showCheat(player, item)
    elseif action >= A.MY_PAGE and action < A.RANDOM_PAGE then
        showBotList(player, item, "my", action - A.MY_PAGE)
    elseif action >= A.RANDOM_PAGE and action < A.CHEAT_TOGGLE then
        showBotList(player, item, "random", action - A.RANDOM_PAGE)
    elseif action >= A.CHEAT_TOGGLE and action < A.ORDER then
        local info = requireBot(player, item, false); if not info then return end
        local idx = action - A.CHEAT_TOGGLE + 1
        local name = CHEAT_FLAGS[idx]
        if not name then notify(player, "未知作弊位"); showCheat(player, item); return end
        local mask = tonumber(PlayerBots.GetBotCheat(info.name)) or 0
        if mask < 0 then mask = 0 end
        local bit = tonumber(PlayerBots.CHEAT[name]) or 0
        if bit > 0 and math.floor(mask / bit) % 2 == 1 then mask = mask - bit else mask = mask + bit end
        local ok = PlayerBots.SetBotCheat(info.name, mask)
        notify(player, ok and (name .. " 作弊位已切换为 " .. cheatMaskName(mask)) or "切换作弊位失败")
        showCheat(player, item)
    elseif action >= A.ORDER and action < A.PICK_SLOT then
        local info = requireBot(player, item, false); if not info then return end
        local idx = action - A.ORDER + 1
        local order = ORDERS[idx]
        if not order then notify(player, "未知指令"); showOrders(player, item); return end
        local result = PlayerBots.OrderBot(player, info.name, order[1])
        notify(player, "已发送指令：" .. order[1] .. "（" .. order[2] .. "）")
        local lines = splitLines(result)
        if #lines > 0 and not oneLine(lines[1]):lower():find("ok", 1, true) then
            setResult(player, "指令返回：" .. order[1], result, A.ORDERS)
            showResult(player, item)
        else
            showOrders(player, item)
        end
    elseif action >= A.PICK_SLOT then
        local slot = action - A.PICK_SLOT
        local name = st.slots[slot]
        local info = name and PlayerBots.GetBotInfo(name) or nil
        if not info then notify(player, "机器人已不在线，请重新从列表选择"); showBotList(player, item, "random", 1); return end
        st.selected = info.name
        showBotActions(player, item)
    else
        showMain(player, item)
    end
end

local function onItemGossipHello(event, player, item)
    if not player or not item then return true end
    print(string.format("[playerbots-manager] gossip hello player=%s item=%s",
        player:GetName(), tostring(item:GetEntry())))
    local ok, err = pcall(showMain, player, item)
    if not ok then
        print("[playerbots-manager] error opening gossip: " .. tostring(err))
        return true
    end
    -- Item gossip HELLO returning false also tells Eluna::OnUse to stop the dummy spell.
    return false
end

local function onItemGossipSelect(event, player, item, sender, action, code)
    if not player or not item or tonumber(sender) ~= SENDER then return end
    print(string.format("[playerbots-manager] gossip select player=%s action=%s code=%s",
        player:GetName(), tostring(action), tostring(code or "")))
    local ok, err = pcall(handleSelect, player, item, action, code)
    if not ok then
        print("[playerbots-manager] gossip select error: " .. tostring(err))
        notify(player, "操作失败：" .. tostring(err))
        local ok2 = pcall(showMain, player, item)
        if not ok2 then player:GossipComplete() end
    end
end

local function onChat(event, player, message, messageType, language)
    if not player or not message then return end
    local aoeArg = message:match("^%s*![Aa][Oo][Ee]%s*(.-)%s*$")
    if aoeArg ~= nil then
        local sw = getAoeSwitch()
        if not sw then
            notify(player, "AoE 攻击开关模块未加载")
            return false
        end
        local arg = string.lower(aoeArg)
        local function stateText(s)
            return string.format("总开关=%s 普通攻击=%s 技能=%s 远程=%s",
                s.enabled and "开" or "关", s.melee and "开" or "关",
                s.spell and "开" or "关", s.ranged and "开" or "关")
        end
        if arg == "" then
            local before = sw.get()
            local ok, after = sw.setEnabled(not before.enabled)
            notify(player, ok and ("AoE 攻击总开关已" .. (after.enabled and "开启（分类开关生效）" or "关闭（全部停止扩散）")) or "写入 AoE 开关失败")
        elseif arg == "on" then
            local ok, after = sw.setEnabled(true)
            notify(player, ok and ("AoE 攻击总开关已开启：" .. stateText(after)) or "写入 AoE 开关失败")
        elseif arg == "off" then
            local ok, after = sw.setEnabled(false)
            notify(player, ok and ("AoE 攻击总开关已关闭：" .. stateText(after)) or "写入 AoE 开关失败")
        elseif arg == "status" then
            notify(player, stateText(sw.get()))
        else
            notify(player, "用法：!aoe（切换总开关） | !aoe on | !aoe off | !aoe status；分类开关在管理器窗口")
        end
        return false
    end
    local matched = message:match("^%s*![Bb][Oo][Tt][Ss]%s*$") or message:match("^%s*![Pp][Bb]%s*$")
    if not matched then return end
    local item = player:GetItemByEntry(ITEM_ENTRY)
    if item then
        showMain(player, item)
    else
        notify(player, "背包里没有机器人管理器（物品 50000）")
    end
    return false
end

local GOSSIP_HELLO = GOSSIP_EVENT_ON_HELLO or 1
local GOSSIP_SELECT = GOSSIP_EVENT_ON_SELECT or 2
local CHAT_EVENT = PLAYER_EVENT_ON_CHAT or 18

RegisterItemGossipEvent(ITEM_ENTRY, GOSSIP_HELLO, onItemGossipHello)
RegisterItemGossipEvent(ITEM_ENTRY, GOSSIP_SELECT, onItemGossipSelect)
RegisterPlayerEvent(CHAT_EVENT, onChat)

print(string.format("[playerbots-manager] loaded gossip-window ui=%s api=%s item=%d (npc_text=%d..%d)",
    UI_VERSION, VERSION, ITEM_ENTRY, HEADER.MAIN, HEADER.RESULT))

local boot = PlayerBots.GetStatus()
local bootBots = PlayerBots.GetRandomBots() or {}
print(string.format("[playerbots-manager] API boot check: enabled=%s random_online=%d bots_at_load=%d",
    tostring(boot and boot.enabled or false), tonumber(boot and boot.random_bots_online) or 0, #bootBots))
local aoeBoot = getAoeSwitch()
local aoeState = aoeBoot and aoeBoot.get() or nil
if aoeState then
    print(string.format("[playerbots-manager] AoE switch boot: master=%s melee=%s spell=%s ranged=%s",
        tostring(aoeState.enabled), tostring(aoeState.melee), tostring(aoeState.spell), tostring(aoeState.ranged)))
else
    print("[playerbots-manager] AoE switch boot: module missing (all spread disabled)")
end
