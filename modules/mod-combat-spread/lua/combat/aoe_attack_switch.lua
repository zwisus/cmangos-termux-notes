--
-- AoEAttackSwitch —— 玩家 AoE 攻击扩散脚本的统一开关（默认关闭）
--
-- 覆盖：
--   master (enabled) : 总开关，默认 false
--   melee            : melee_spread.lua  近战白字普攻
--   spell            : spell_spread.lua  单体伤害技能/法术
--   ranged           : spell_spread.lua  猎人自动射击/魔杖/投掷等远程自动普攻
--
-- Eluna 每个地图有独立 Lua state，全局变量不能跨地图共享。因此把开关写入
-- bin/lua_scripts/combat/aoe_attack_switch.state 小文件，各 state 每秒最多
-- 读一次（os.time 缓存）。默认无文件/旧文件缺字段时为 enabled=false。
-- 对话窗口“AoE 攻击脚本”和聊天命令 !aoe 都调用本模块。
--

local STATE_PATH = "lua_scripts/combat/aoe_attack_switch.state"

local state = {
    enabled = false,
    melee = true,
    spell = true,
    ranged = true,
}
local lastRead = -1

local function parseBool(value, default)
    if value == nil then return default end
    local s = string.lower(tostring(value))
    if s == "1" or s == "true" or s == "on" or s == "yes" then return true end
    if s == "0" or s == "false" or s == "off" or s == "no" then return false end
    return default
end

local function loadState()
    local f = io.open(STATE_PATH, "r")
    if not f then
        return { enabled = false, melee = true, spell = true, ranged = true }
    end
    local values = {}
    for line in f:lines() do
        local key, value = line:match("^%s*([%w_]+)%s*=%s*(%S+)%s*$")
        if key then values[key] = value end
    end
    f:close()
    return {
        enabled = parseBool(values.enabled, false),
        melee = parseBool(values.melee, true),
        spell = parseBool(values.spell, true),
        ranged = parseBool(values.ranged, true),
    }
end

local function saveState()
    local tmp = STATE_PATH .. ".tmp"
    local f, err = io.open(tmp, "w")
    if not f then return false, err end
    f:write(string.format(
        "# AoE attack spread switch (default enabled=0/off)\n" ..
        "enabled=%s\nmelee=%s\nspell=%s\nranged=%s\n",
        state.enabled and "1" or "0",
        state.melee and "1" or "0",
        state.spell and "1" or "0",
        state.ranged and "1" or "0"))
    f:close()
    -- POSIX rename replaces atomically; fallback for platforms that need the target removed.
    local ok = os.rename(tmp, STATE_PATH)
    if not ok then
        os.remove(STATE_PATH)
        ok = os.rename(tmp, STATE_PATH)
    end
    return ok == true
end

local M = {}

function M.refresh(force)
    local now = os.time()
    if force or lastRead ~= now then
        lastRead = now
        state = loadState()
    end
    return state
end

function M.get()
    local s = M.refresh(false)
    return {
        enabled = s.enabled, melee = s.melee, spell = s.spell, ranged = s.ranged
    }
end

function M.isEnabled()
    return M.refresh(false).enabled == true
end

function M.isChannelActive(channel)
    local s = M.refresh(false)
    return s.enabled == true and s[channel] == true
end

function M.setEnabled(value)
    M.refresh(true)
    state.enabled = value == true
    lastRead = os.time()
    return saveState(), M.get()
end

function M.setChannel(channel, value)
    if channel ~= "melee" and channel ~= "spell" and channel ~= "ranged" then
        return false, M.get()
    end
    M.refresh(true)
    state[channel] = value == true
    lastRead = os.time()
    return saveState(), M.get()
end

function M.toggleEnabled()
    local s = M.refresh(true)
    return M.setEnabled(not s.enabled)
end

function M.statePath()
    return STATE_PATH
end

-- Expose to the other Eluna scripts in this state and to playerbots_manager.lua.
_G.AOEAttackSwitch = M
return M
