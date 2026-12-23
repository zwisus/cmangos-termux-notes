-- PlayerBots manager item for CMaNGOS Classic / Eluna.
-- Item entry 50000 uses a harmless dummy spell (18282); ITEM_EVENT_ON_USE
-- cancels that spell and opens this chat-driven manager instead.
--
-- The C++ half of mod-playerbots-lua registers the global table "PlayerBots".
-- This script is only a client of that public API and can be replaced/tuned
-- without rebuilding the server.

if not PlayerBots then
    print("[playerbots-manager] PlayerBots global API is missing; manager disabled")
    return
end

local ITEM_ENTRY = 50000
local PREFIX = "!bots"
local VERSION = PlayerBots.GetVersion()

local CLASS_NAMES = {
    [1] = "Warrior", [2] = "Paladin", [3] = "Hunter", [4] = "Rogue",
    [5] = "Priest", [6] = "Shaman", [7] = "Mage", [8] = "Warlock", [9] = "Druid"
}
local RACE_NAMES = {
    [1] = "Human", [2] = "Orc", [3] = "Dwarf", [4] = "NightElf",
    [5] = "Undead", [6] = "Tauren", [7] = "Gnome", [8] = "Troll"
}
local ORDER_SHORTCUTS = {
    follow = "follow", stay = "stay", assist = "assist", tank = "tank",
    heal = "heal", dps = "dps", passive = "passive", reset = "reset",
    attack = "attack", pull = "pull", release = "release", flee = "flee",
    spread = "spread"
}

local sessions = {}

local function session(player)
    local guid = player:GetGUIDLow()
    local state = sessions[guid]
    if not state then
        state = { selected = nil, lastList = {}, listKind = "my" }
        sessions[guid] = state
    end
    return state
end

local function say(player, text)
    player:SendBroadcastMessage(tostring(text or ""))
end

local function clip(text, limit)
    text = tostring(text or "")
    limit = limit or 235
    if #text > limit then
        return text:sub(1, limit - 3) .. "..."
    end
    return text
end

local function sayLines(player, lines, prefix)
    prefix = prefix or ""
    if type(lines) == "string" then
        lines = { lines }
    end
    if not lines then
        return
    end
    for _, line in ipairs(lines) do
        for part in (tostring(line) .. "\n"):gmatch("(.-)\n") do
            if part ~= "" then
                say(player, prefix .. clip(part))
            end
        end
    end
end

local function sendResult(player, result, title)
    if title then
        say(player, title)
    end
    sayLines(player, result, "  ")
end

local function statusTable(player)
    return PlayerBots.GetStatus(player) or {}
end

local function showStatus(player)
    local s = statusTable(player)
    local lines = {
        "===== PlayerBots 状态 =====",
        string.format("模块: %s | PlayerBots: %s | 随机: %s | 仅队伍机器人: %s",
            s.api_version or "?", s.enabled and "ON" or "OFF",
            s.random_bot_autologin and "ON" or "OFF", s.party_bot_only and "ON" or "OFF"),
        string.format("在线: 随机 %d | 我的 %d | 活跃会话 %d",
            s.random_bots_online or 0, s.my_bots_online or 0, s.active_sessions or 0),
        string.format("目标数量: %d..%d | 账号池: %d | 最大允许: %d",
            s.min_random_bots or 0, s.max_random_bots or 0,
            s.random_bot_account_count or 0, s.max_allowed_bots or 0),
        string.format("等级: %d..%d | 活动: %.0f%% | IterationsPerTick: %d",
            s.random_bot_min_level or 0, s.random_bot_max_level or 0,
            s.activity_percentage or 0, s.iterations_per_tick or 0),
        string.format("自动创建: %s | 启动登录: %s | 公会: %d | 竞技场队: %d",
            s.random_bot_auto_create and "ON" or "OFF",
            s.random_bot_login_at_startup and "ON" or "OFF",
            s.random_bot_guild_count or 0, s.random_bot_arena_team_count or 0),
        string.format("LFG: %s | BG: %s | 自动BG: %s | 允许公会机器人: %s",
            s.random_bot_join_lfg and "ON" or "OFF", s.random_bot_join_bg and "ON" or "OFF",
            s.random_bot_auto_join_bg and "ON" or "OFF", s.allow_guild_bots and "ON" or "OFF"),
        "随机地图: " .. tostring(s.random_bot_maps or "")
    }
    sayLines(player, lines)
end

local function shortBot(info)
    if not info then
        return "?"
    end
    return string.format("%s (guid=%d Lv%d %s%s%s)",
        info.name or "?", info.guid or 0, info.level or 0,
        RACE_NAMES[info.race] or tostring(info.race or "?"),
        "/", CLASS_NAMES[info.class] or tostring(info.class or "?"))
end

local function botLine(index, info)
    local flags = ""
    if not info.is_alive then flags = flags .. " DEAD" end
    if info.in_combat then flags = flags .. " COMBAT" end
    if info.is_random then flags = flags .. " RND" else flags = flags .. " ALT" end
    return string.format("[%d] %s Lv%d %s/%s guid=%d hp=%d/%d%s",
        index, info.name or "?", info.level or 0,
        RACE_NAMES[info.race] or tostring(info.race or "?"),
        CLASS_NAMES[info.class] or tostring(info.class or "?"),
        info.guid or 0, info.health or 0, info.max_health or 0, flags)
end

local function showBot(player, info, title)
    if not info then
        say(player, "找不到这个在线机器人。先用 !bots my 或 !bots random 查看名字。")
        return
    end
    local s = string.format("%s | guid=%d | Lv%d %s/%s | map=%d zone=%d inst=%d",
        info.name or "?", info.guid or 0, info.level or 0,
        RACE_NAMES[info.race] or tostring(info.race),
        CLASS_NAMES[info.class] or tostring(info.class),
        info.map_id or 0, info.zone_id or 0, info.instance_id or 0)
    local s2 = string.format("HP %d/%d | Mana %d/%d | %s | %s%s | state=%s | master=%s | cheat=%d",
        info.health or 0, info.max_health or 0, info.mana or 0, info.max_mana or 0,
        info.is_alive and "alive" or "dead", info.in_combat and "combat" or "idle",
        info.is_random and " random-bot" or (info.is_bot and " alt-bot" or " real-player"),
        tostring(info.state or "?"), tostring(info.master or ""), info.cheat_mask or 0)
    say(player, title or "[机器人]")
    say(player, s)
    say(player, s2)
    say(player, string.format("坐标 %.1f %.1f %.1f", info.x or 0, info.y or 0, info.z or 0))
end

local function listBots(player, kind, rest)
    local state = session(player)
    local bots
    if kind == "my" then
        bots = PlayerBots.GetMyBots(player)
    else
        bots = PlayerBots.GetRandomBots()
    end
    bots = bots or {}
    local names = {}
    for _, info in ipairs(bots) do names[#names + 1] = info.name end
    state.lastList = names
    state.listKind = kind
    local page = tonumber(rest) or 1
    if page < 1 then page = 1 end
    local perPage = 12
    local pages = math.max(1, math.ceil(#bots / perPage))
    if page > pages then page = pages end
    say(player, string.format("===== %s机器人 (%d 个，页 %d/%d) =====",
        kind == "my" and "我的" or "随机在线", #bots, page, pages))
    if #bots == 0 then
        say(player, kind == "my" and "你没有在线机器人。用 !bots add <名字> 添加。" or "当前没有在线随机机器人。")
        return
    end
    for i = (page - 1) * perPage + 1, math.min(page * perPage, #bots) do
        say(player, botLine(i, bots[i]))
    end
    if pages > 1 then
        say(player, "翻页: !bots " .. kind .. " <页码>")
    end
    say(player, "选定: !bots select <编号|名字>  （编号按当前完整列表，不随翻页改变）")
end

local function selectedName(player, explicit)
    local state = session(player)
    local name = explicit
    if not name or name == "" then name = state.selected end
    return name
end

local function showMain(player)
    local s = statusTable(player)
    local state = session(player)
    sayLines(player, {
        string.format("===== 机器人管理器 v%s =====", VERSION),
        string.format("随机在线 %d | 我的在线 %d | 目标 %d..%d | 活动 %.0f%%",
            s.random_bots_online or 0, s.my_bots_online or 0,
            s.min_random_bots or 0, s.max_random_bots or 0,
            s.activity_percentage or 0),
        "当前选择: " .. (state.selected or "无（先 !bots select <名字|编号>）"),
        "[1] 状态总览   [2] 我的机器人   [3] 随机机器人",
        "[4] 单机器人动作   [5] 下指令   [6] 全局管理",
        "[7] 作弊/辅助   [8] 诊断   [9] 原始命令/API",
        "输入: !bots <数字|命令> [参数]   再次使用物品打开本页",
        "首选: !bots my 或 !bots random → !bots select 3 → !bots revive",
        "所有命令不区分大小写；机器人名字保持原样。"
    })
end

local function showActionsHelp(player)
    sayLines(player, {
        "===== 单机器人动作（先 select）=====",
        "revive [名字]        复活机器人",
        "refresh [名字]       刷新装备/物品",
        "gear [名字]          重算最佳装备与法术",
        "randomize [名字] [full|insta|first]  随机重生/装备/外观",
        "teleport [名字]      立刻随机传送到适合等级的地点",
        "strategy [名字]      立刻重随策略",
        "scheduleteleport [秒]  延迟传送当前选择",
        "schedulechange [秒]    延迟换策略当前选择",
        "summon [名字]        用正常召唤请求把机器人召到身边",
        "remove [名字]        从随机机器人会话中移除（不删角色）",
        "delete [名字]        删除随机机器人角色（GM，谨慎）",
        "例: !bots select 2 ; !bots revive ; !bots gear"
    })
end

local function showOrdersHelp(player)
    sayLines(player, {
        "===== 下指令（先 select）=====",
        "order <任意文字>     原样发送为机器人聊天指令",
        "快捷: follow stay assist tank heal dps passive reset attack pull release flee spread",
        "例: !bots order follow ; !bots order stop ; !bots dps",
        "Group/raid helpers: !bots cmd p <文字>（团队就绪）, !bots cmd g <文字>, !bots cmd rl",
        "也可直接使用全部上游命令: !bots cmd <子命令> ...",
        "注意: 不同策略能否执行取决于 bot 当前状态；可 !bots diag 看当前 action/strategy。"
    })
end

local function showGlobalHelp(player)
    sayLines(player, {
        "===== 全局管理 (GM/SEC_GAMEMASTER+) =====",
        "population <min> <max>   运行时改随机机器人目标数量 (也可 population <n>)",
        "activity <0..100>        运行时改随机机器人活动强度",
        "reviveall                全体随机机器人复活",
        "refreshall               全体随机机器人刷新",
        "randomizeall             全体随机机器人随机重生（可能较慢）",
        "reload                   重新读取 aiplayerbot.conf（运行时改的值会被文件覆盖）",
        "create <名字> <race> <class> <level>   创建随机机器人角色（随后 add <名字> 上线）",
        "  race 1-8, class 1-9, level 1-60; 例: create Botty 1 2 60",
        "delete <名字> / remove <名字>         删除/移除随机机器人",
        "rnd <参数...>            直接调用随机管理器 HandlePlayerbotCommand",
        "说明: population/activity 只改内存，重启回配置文件；确认 cpu/内存后再调高。"
    })
end

local function showCheatHelp(player)
    sayLines(player, {
        "===== 作弊/辅助（对当前选择的机器人）=====",
        "cheatall    = 打开全部 BotCheat 位（TAXI/GOLD/HEALTH/MANA/POWER/ITEM/COOLDOWN/REPAIR/MOVESPEED/ATTACKSPEED/BREATH/GLYPH/QUEST）",
        "cheatnone   = 清除全部",
        "cheatget    = 显示当前 mask",
        "cheat <数字> 或 cheat <名字,名字,...>   例: !bots cheat GOLD,HEALTH,MANA",
        "可在 API 中用 PlayerBots.CHEAT.<名字> 取得 bit 值。",
        "注意: 作弊会改变游戏平衡/任务经济，只在自己的测试机器人上使用。"
    })
end

local function showRawHelp(player)
    sayLines(player, {
        "===== 原始命令 / API =====",
        "cmd <参数>     调用你的 PlayerbotMgr（等同 .bot <参数>）",
        "  例: !bots cmd help ; !bots cmd list ; !bots cmd gear BotName",
        "rnd <参数>     调用随机管理器（GM；等同相应 .rndbot 子命令）",
        " 例: !bots rnd gear BotName ; !bots rnd help",
        "help <命令>    显示上游玩家 bot 命令帮助",
        "api            列出全局 Lua PlayerBots API",
        "diag           当前选择的状态/坐标/目标/HP/战斗/action/travel",
        "diagfull       再加 strategy/traveldetail/budget（可能多行）",
        "remote <命令>  原样调用 PlayerbotAI HandleRemoteCommand",
        "  state position tpos target hp combat strategy action values travel traveldetail budget",
        "api 版本: " .. VERSION
    })
end

local function choose(player, arg)
    local state = session(player)
    if arg and arg ~= "" and arg ~= "selected" then
        local number = tonumber(arg)
        if number and state.lastList[number] then
            return state.lastList[number]
        end
        return arg
    end
    return state.selected
end

local function needSelection(player, arg)
    local name = choose(player, arg)
    if not name or name == "" then
        say(player, "未选择机器人。先 !bots my / random，再 !bots select <编号|名字>。")
        return nil
    end
    local info = PlayerBots.GetBotInfo(name)
    if not info then
        say(player, "机器人不在线: " .. name .. "。用 !bots my / random 重新选择。")
        return nil
    end
    return name, info
end

local function selectCommand(player, arg)
    if not arg or arg == "" then
        say(player, "用法: !bots select <编号|名字>")
        return
    end
    local state = session(player)
    local name = arg
    local number = tonumber(arg)
    if number then
        name = state.lastList[number]
        if not name then
            say(player, "编号无效；先 !bots my 或 !bots random 列出机器人。")
            return
        end
    end
    local info = PlayerBots.GetBotInfo(name)
    if not info then
        say(player, "找不到在线机器人: " .. arg)
        return
    end
    state.selected = info.name
    showBot(player, info, "[已选择机器人]")
end

local function printHelpFor(player, arg)
    if not arg or arg == "" then
        showMain(player)
        return
    end
    local result = PlayerBots.Command(player, "help " .. arg)
    sendResult(player, result)
end

local function parseMask(text)
    local low = string.lower(text or "")
    local cheat = PlayerBots.CHEAT
    if low == "" then return nil end
    if low == "none" or low == "0" then return 0 end
    if low == "all" then return cheat.ALL end
    local numeric = tonumber(text)
    if numeric then return math.floor(numeric) end
    local mask = 0
    for name in low:gmatch("[^,+%s]+") do
        local value = cheat[string.upper(name)]
        if not value then return nil end
        -- Lua 5.2 has bit32; keep a tiny fallback for builds with bit library removed.
        if bit32 then
            mask = bit32.bor(mask, value)
        else
            local a, b, bit, result = mask, value, 1, 0
            for _ = 1, 16 do
                if (a % 2) == 1 or (b % 2) == 1 then result = result + bit end
                a = math.floor(a / 2)
                b = math.floor(b / 2)
                bit = bit * 2
            end
            mask = result
        end
    end
    return mask
end

local function maskName(mask)
    local t = {}
    for name, bit in pairs(PlayerBots.CHEAT) do
        if name ~= "ALL" and name ~= "NONE" and bit > 0 and (math.floor(mask / bit) % 2) == 1 then
            t[#t + 1] = name
        end
    end
    table.sort(t)
    if #t == 0 then return "NONE" end
    return table.concat(t, ",")
end

local function showDiagnostics(player, name, full)
    local info = PlayerBots.GetBotInfo(name)
    if not info then say(player, "机器人不在线: " .. tostring(name)); return end
    showBot(player, info, "[诊断]")
    local diag = PlayerBots.GetBotDiagnostics(name)
    if not diag then say(player, "无法读取 PlayerbotAI 诊断。"); return end
    local keys = full and { "state", "position", "target", "hp", "combat", "action", "strategy", "travel", "traveldetail", "budget" }
        or { "state", "position", "target", "hp", "combat", "action", "travel" }
    for _, key in ipairs(keys) do
        local value = tostring(diag[key] or "")
        if value ~= "" then
            sayLines(player, { "[" .. key .. "] " .. value }, "  ")
        end
    end
end

local function showApi(player)
    local names = {
        "IsEnabled GetVersion GetStatus GetBotInfo GetBot GetMyBots GetRandomBots",
        "Command RandomCommand AddBot LogoutBot OrderBot GetHelp GetRandomHelp",
        "GetBotCheat SetBotCheat ReviveBot RefreshBot UpdateGearBot",
        "RandomizeBot TeleportBot ChangeStrategyBot ScheduleTeleportBot ScheduleStrategyBot",
        "SummonBot RemoveRandomBot",
        "MassRevive MassRefresh MassRandomize SetActivityPercentage SetBotPopulation",
        "ReloadConfig RemoteCommand GetBotDiagnostics",
        "常量: PlayerBots.CHEAT.<NONE|TAXI|GOLD|HEALTH|MANA|POWER|ITEM|COOLDOWN|REPAIR|MOVESPEED|ATTACKSPEED|BREATH|GLYPH|QUEST|ALL>"
    }
    say(player, "===== Lua API PlayerBots v" .. VERSION .. " =====")
    sayLines(player, names, "  ")
    say(player, "示例: local s=PlayerBots.GetStatus(player); PlayerBots.ReviveBot('BotName')")
end

local function handleGlobal(player, rest)
    local command, arg = rest:match("^(%S+)%s*(.-)$")
    command = string.lower(command or "")
    arg = arg or ""
    if command == "population" then
        local a, b = arg:match("^(%d+)%s+(%d+)$")
        if not a then a = arg:match("^(%d+)$"); b = a end
        if not a then say(player, "用法: !bots population <min> <max> 或 !bots population <n>"); return end
        local ok, value = PlayerBots.SetBotPopulation(tonumber(a), tonumber(b))
        if ok then say(player, string.format("已设置运行时目标数量 %d..%d（重启回配置文件）。", tonumber(a), tonumber(b)))
        else say(player, "设置失败: 需要 0 <= min <= max <= 1000") end
        showStatus(player)
    elseif command == "activity" then
        local value = tonumber(arg)
        if not value then say(player, "用法: !bots activity <0..100>"); return end
        local actual = PlayerBots.SetActivityPercentage(value)
        say(player, string.format("活动强度已设为 %.0f%%", actual))
    elseif command == "reviveall" then
        say(player, PlayerBots.MassRevive() and "已排队：全体随机机器人复活" or "PlayerBots 未启用")
    elseif command == "refreshall" then
        say(player, PlayerBots.MassRefresh() and "已排队：全体随机机器人刷新" or "PlayerBots 未启用")
    elseif command == "randomizeall" then
        say(player, PlayerBots.MassRandomize() and "已排队：全体随机机器人随机重生" or "PlayerBots 未启用")
    elseif command == "reload" then
        say(player, PlayerBots.ReloadConfig() and "已排队：重新读取 aiplayerbot.conf" or "重载失败")
    elseif command == "create" then
        local name, race, cls, level = arg:match("^(%S+)%s+(%d+)%s+(%d+)%s+(%d+)$")
        if not name then say(player, "用法: !bots create <名字> <race 1-8> <class 1-9> <level 1-60>"); return end
        race, cls, level = tonumber(race), tonumber(cls), tonumber(level)
        if race < 1 or race > 8 or cls < 1 or cls > 9 or level < 1 or level > 60 or #name > 12 then
            say(player, "参数无效: race 1-8, class 1-9, level 1-60, 名字最长12字符。"); return
        end
        local result = PlayerBots.RandomCommand(string.format(
            "create name=%s race=%d class=%d level=%d", name, race, cls, level), player)
        sendResult(player, result, "[创建随机机器人]")
        say(player, "角色创建后可用: !bots add " .. name .. " 上线")
    elseif command == "delete" then
        local name = choose(player, arg)
        local info = name and PlayerBots.GetBotInfo(name)
        if not info then say(player, "找不到在线随机机器人。用法: !bots delete <名字|编号>"); return end
        local result = PlayerBots.RandomCommand("delete " .. info.name, player)
        sendResult(player, result, "[删除随机机器人]")
    elseif command == "remove" then
        local name = choose(player, arg)
        local info = name and PlayerBots.GetBotInfo(name)
        if not info then say(player, "找不到在线随机机器人。用法: !bots remove <名字|编号>"); return end
        local ok = PlayerBots.RemoveRandomBot(info.name)
        say(player, ok and ("已排队移除随机机器人 " .. info.name .. "（不删角色）") or "只能移除随机机器人。")
    else
        sayGlobalHelp(player)
    end
end

local function handle(player, body)
    body = (body or ""):gsub("^%s+", ""):gsub("%s+$", "")
    if body == "" then showMain(player); return end

    local numberToCommand = {
        ["1"] = "status", ["2"] = "my", ["3"] = "random", ["4"] = "actionshelp",
        ["5"] = "ordershelp", ["6"] = "globalhelp", ["7"] = "cheathelp",
        ["8"] = "diag", ["9"] = "rawhelp", ["0"] = "menu"
    }
    local alias = numberToCommand[body]
    if alias then body = alias end

    local command, rest = body:match("^(%S+)%s*(.-)$")
    command = string.lower(command or "")
    rest = rest or ""
    local state = session(player)

    if command == "menu" or command == "help" then
        if command == "help" and rest ~= "" then printHelpFor(player, rest) else showMain(player) end
    elseif command == "status" then showStatus(player)
    elseif command == "my" then listBots(player, "my", rest)
    elseif command == "random" or command == "rndlist" then listBots(player, "random", rest)
    elseif command == "select" then selectCommand(player, rest)
    elseif command == "info" or command == "who" then
        local name = choose(player, rest)
        if not name then say(player, "先 select 或用 info <名字>.") else showBot(player, PlayerBots.GetBotInfo(name)) end
    elseif command == "actionshelp" then showActionsHelp(player)
    elseif command == "ordershelp" then showOrdersHelp(player)
    elseif command == "globalhelp" then showGlobalHelp(player)
    elseif command == "cheathelp" then showCheatHelp(player)
    elseif command == "rawhelp" then showRawHelp(player)
    elseif command == "api" then showApi(player)
    elseif command == "add" then
        if rest == "" then say(player, "用法: !bots add <随机机器人名字>"); return end
        sendResult(player, PlayerBots.AddBot(player, rest), "[加入队伍/账户机器人]")
    elseif command == "logout" then
        local name = choose(player, rest)
        if not name then say(player, "用法: !bots logout [名字|编号]"); return end
        sendResult(player, PlayerBots.LogoutBot(player, name), "[收回机器人]")
    elseif command == "order" then
        local name = needSelection(player)
        if not name then return end
        if rest == "" then say(player, "用法: !bots order <follow|stay|tank|heal|dps|...|任意文字>"); return end
        sendResult(player, PlayerBots.OrderBot(player, name, rest), "[指令 → " .. name .. "]")
    elseif ORDER_SHORTCUTS[command] then
        local name = needSelection(player)
        if not name then return end
        sendResult(player, PlayerBots.OrderBot(player, name, ORDER_SHORTCUTS[command]), "[指令 → " .. name .. "]")
    elseif command == "revive" or command == "res" then
        local name = needSelection(player, rest); if not name then return end
        say(player, PlayerBots.ReviveBot(name) and ("已排队复活 " .. name) or ("操作失败: " .. name))
    elseif command == "refresh" then
        local name = needSelection(player, rest); if not name then return end
        say(player, PlayerBots.RefreshBot(name) and ("已排队刷新 " .. name) or ("操作失败: " .. name))
    elseif command == "gear" or command == "equip" then
        local name = needSelection(player, rest); if not name then return end
        say(player, PlayerBots.UpdateGearBot(name) and ("已排队重算装备 " .. name) or ("操作失败: " .. name))
    elseif command == "randomize" then
        local mode, explicit = rest:match("^(%S+)%s*(.*)$")
        local name
        if mode == "full" or mode == "insta" or mode == "first" then
            name = needSelection(player, explicit)
        else
            mode = "full"
            name = needSelection(player, rest)
        end
        if not name then return end
        say(player, PlayerBots.RandomizeBot(name, mode) and ("已排队随机重生 " .. name .. " (" .. mode .. ")") or ("操作失败: " .. name))
    elseif command == "teleport" or command == "tp" then
        local name = needSelection(player, rest); if not name then return end
        say(player, PlayerBots.TeleportBot(name) and ("已排队随机传送 " .. name) or ("操作失败: " .. name))
    elseif command == "strategy" then
        local name = needSelection(player, rest); if not name then return end
        say(player, PlayerBots.ChangeStrategyBot(name) and ("已排队换策略 " .. name) or ("操作失败: " .. name))
    elseif command == "scheduleteleport" then
        local name = needSelection(player); if not name then return end
        local delay = tonumber(rest) or 0
        say(player, PlayerBots.ScheduleTeleportBot(name, delay) and string.format("已排队: %s 在 %d 秒后传送", name, delay) or "操作失败")
    elseif command == "schedulechange" then
        local name = needSelection(player); if not name then return end
        local delay = tonumber(rest) or 0
        say(player, PlayerBots.ScheduleStrategyBot(name, delay) and string.format("已排队: %s 在 %d 秒后换策略", name, delay) or "操作失败")
    elseif command == "summon" then
        local name = needSelection(player, rest); if not name then return end
        say(player, PlayerBots.SummonBot(player, name) and ("已发送召唤请求给 " .. name) or "召唤失败（目标可能死亡/战斗/无会话，或未启用）")
    elseif command == "cheat" then
        local name = needSelection(player); if not name then return end
        local mask = parseMask(rest)
        if not mask then say(player, "无法解析 cheat 参数。用 none/all/数字/名字逗号列表，例 GOLD,HEALTH"); return end
        say(player, PlayerBots.SetBotCheat(name, mask) and string.format("已排队设置 %s cheat mask=%d (%s)", name, mask, maskName(mask)) or "设置失败")
    elseif command == "cheatall" then
        local name = needSelection(player); if not name then return end
        local mask = PlayerBots.CHEAT.ALL
        say(player, PlayerBots.SetBotCheat(name, mask) and ("已排队打开 " .. name .. " 全部 cheat，mask=" .. mask) or "设置失败")
    elseif command == "cheatnone" then
        local name = needSelection(player); if not name then return end
        say(player, PlayerBots.SetBotCheat(name, 0) and ("已排队关闭 " .. name .. " 的 cheat") or "设置失败")
    elseif command == "cheatget" then
        local name = needSelection(player); if not name then return end
        local mask = PlayerBots.GetBotCheat(name)
        say(player, string.format("%s cheat mask=%d (%s)", name, mask, mask >= 0 and maskName(mask) or "?"))
    elseif command == "diag" then
        local name = needSelection(player, rest); if not name then return end
        showDiagnostics(player, name, false)
    elseif command == "diagfull" then
        local name = needSelection(player, rest); if not name then return end
        showDiagnostics(player, name, true)
    elseif command == "remote" then
        local name = needSelection(player); if not name then return end
        if rest == "" then say(player, "用法: !bots remote <state|position|tpos|target|hp|combat|strategy|action|values|travel|traveldetail|budget>"); return end
        local value = PlayerBots.RemoteCommand(name, rest)
        if value == nil then say(player, "机器人不在线: " .. name) else sayLines(player, value, "[remote " .. rest .. "] ") end
    elseif command == "cmd" then
        if rest == "" then sayRawHelp(player); return end
        sendResult(player, PlayerBots.Command(player, rest), "[cmd]")
    elseif command == "rnd" then
        if rest == "" then sayRawHelp(player); return end
        sendResult(player, PlayerBots.RandomCommand(rest, player), "[rnd]")
    elseif command == "rndhelp" then
        if rest == "" then
            local help = PlayerBots.GetRandomHelp() or {}
            local names = {}
            for _, entry in ipairs(help) do names[#names + 1] = entry.name end
            sendResult(player, { table.concat(names, ", ") }, "[随机管理器命令]")
        else
            local help = PlayerBots.GetRandomHelp() or {}
            for _, entry in ipairs(help) do
                if entry.name == rest then
                    sendResult(player, { entry.help }, "[rnd help " .. rest .. "]")
                    return
                end
            end
            say(player, "随机管理器没有帮助项: " .. rest)
        end
    elseif command == "population" or command == "activity" or command == "reviveall"
        or command == "refreshall" or command == "randomizeall" or command == "reload"
        or command == "create" or command == "delete" or command == "remove" then
        handleGlobal(player, body)
    else
        say(player, "未知命令: " .. command .. "。输入 !bots 查看菜单，或 !bots cmd help 查上游命令。")
    end
end

local function onItemUse(event, player, item, target)
    if not player or not item or item:GetEntry() ~= ITEM_ENTRY then
        return true
    end
    showMain(player)
    -- The item points at 18282 Dummy Spell (no description, no effect).
    -- Returning false stops any spell cast; the item simply opens the menu.
    return false
end

local function onChat(event, player, message, messageType, language)
    if not player or not message then return end
    local rest = message:match("^%s*![Bb][Oo][Tt][Ss]%s*(.*)$")
        or message:match("^%s*![Pp][Bb]%s*(.*)$")
    if rest == nil then return end
    local ok, err = pcall(handle, player, rest)
    if not ok then
        say(player, "[机器人管理器错误] " .. tostring(err))
        print("[playerbots-manager] " .. tostring(err))
    end
    return false, ""
end

local itemEvent = ITEM_EVENT_ON_USE or 2
local chatEvent = PLAYER_EVENT_ON_CHAT or 18
RegisterItemEvent(ITEM_ENTRY, itemEvent, onItemUse)
RegisterPlayerEvent(chatEvent, onChat)
print("[playerbots-manager] loaded, item=" .. ITEM_ENTRY .. " api=" .. VERSION
    .. " prefix=" .. PREFIX .. " (also !pb)")
local boot = PlayerBots.GetStatus()
local bootBots = PlayerBots.GetRandomBots() or {}
local bootHelp = PlayerBots.GetHelp() or {}
local bootRandomHelp = PlayerBots.GetRandomHelp() or {}
print(string.format("[playerbots-manager] API boot check: enabled=%s random_online=%d target=%d..%d activity=%.0f%% bots_at_load=%d help=%d random_help=%d",
    tostring(boot and boot.enabled or false), tonumber(boot and boot.random_bots_online) or 0,
    tonumber(boot and boot.min_random_bots) or 0, tonumber(boot and boot.max_random_bots) or 0,
    tonumber(boot and boot.activity_percentage) or 0, #bootBots, #bootHelp, #bootRandomHelp))
if bootBots[1] then
    local first = bootBots[1]
    local info = PlayerBots.GetBotInfo(first.name)
    local online = PlayerBots.GetBot(first.name)
    local diag = PlayerBots.GetBotDiagnostics(first.name)
    print(string.format("[playerbots-manager] API bot check: name=%s info_ok=%s player_ok=%s cheat=%d diag_state=%s",
        tostring(first.name), tostring(info and info.name == first.name), tostring(online ~= nil),
        PlayerBots.GetBotCheat(first.name), tostring(diag and diag.state or "nil")))
end
