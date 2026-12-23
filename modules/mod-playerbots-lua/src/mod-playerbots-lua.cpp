// mod-playerbots-lua: expose the CMaNGOS PlayerBots management surface to Eluna.
//
// The global Lua table is called PlayerBots.  Most player-facing operations go
// through PlayerbotHolder::HandlePlayerbotCommand (the same path as .bot/.rndbot)
// so security checks and existing command behavior are preserved.  Random-bot
// actions that touch another map are queued to the world thread.

#ifdef CMANGOS_MOD_PLAYERBOTS_LUA

#include "mod-playerbots-lua.h"

#include "LuaEngine/LuaEngine.h"
#include "ElunaIncludes.h"
#include "ElunaTemplate.h"

#include <list>

extern "C"
{
#include "lauxlib.h"
}

#include "playerbot/PlayerbotMgr.h"
#include "playerbot/RandomPlayerbotMgr.h"
#include "playerbot/PlayerbotAIConfig.h"
#include "playerbot/PlayerbotAI.h"

#include <algorithm>
#include <cmath>
#include <functional>
#include <sstream>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

namespace
{
constexpr const char* kGlobalName = "PlayerBots";
constexpr const char* kVersion = "1.0.0";

Eluna* Engine(lua_State* L)
{
    return Eluna::GetEluna(L);
}

void SetBool(lua_State* L, const char* key, bool value)
{
    lua_pushboolean(L, value);
    lua_setfield(L, -2, key);
}

void SetInt(lua_State* L, const char* key, lua_Integer value)
{
    lua_pushinteger(L, value);
    lua_setfield(L, -2, key);
}

void SetNumber(lua_State* L, const char* key, double value)
{
    lua_pushnumber(L, value);
    lua_setfield(L, -2, key);
}

void SetString(lua_State* L, const char* key, const std::string& value)
{
    lua_pushlstring(L, value.data(), value.size());
    lua_setfield(L, -2, key);
}

int PushMessages(lua_State* L, const std::list<std::string>& messages)
{
    lua_createtable(L, static_cast<int>(messages.size()), 0);
    int i = 1;
    for (std::string const& line : messages)
    {
        lua_pushlstring(L, line.data(), line.size());
        lua_rawseti(L, -2, i++);
    }
    return 1;
}

int PushMessage(lua_State* L, const std::string& message)
{
    lua_newtable(L);
    lua_pushlstring(L, message.data(), message.size());
    lua_rawseti(L, -2, 1);
    return 1;
}

Player* ResolveBot(lua_State* L, int index, bool allowRealPlayer = true)
{
    if (lua_isnoneornil(L, index))
        return nullptr;

    if (lua_isuserdata(L, index))
    {
        Player* player = Engine(L)->CHECKOBJ<Player>(index, false);
        if (!player || (!allowRealPlayer && !player->GetPlayerbotAI()))
            return nullptr;
        return player;
    }

    if (lua_isnumber(L, index))
    {
        uint32 lowGuid = static_cast<uint32>(lua_tointeger(L, index));
        for (auto const& entry : sRandomPlayerbotMgr.GetAllBots())
        {
            Player* bot = entry.second;
            if (bot && bot->GetGUIDLow() == lowGuid)
                return bot;
        }
        return nullptr;
    }

    if (lua_isstring(L, index))
    {
        std::string name = lua_tostring(L, index);
        Player* player = sObjectAccessor.FindPlayerByName(name.c_str());
        if (!player || (!allowRealPlayer && !player->GetPlayerbotAI()))
            return nullptr;
        return player;
    }

    return nullptr;
}

void PushBotInfo(lua_State* L, Player* bot)
{
    lua_createtable(L, 0, 25);
    if (!bot)
        return;

    PlayerbotAI* ai = bot->GetPlayerbotAI();
    SetString(L, "name", bot->GetName());
    SetInt(L, "guid", bot->GetGUIDLow());
    SetInt(L, "level", bot->GetLevel());
    SetInt(L, "class", bot->getClass());
    SetInt(L, "race", bot->getRace());
    SetInt(L, "map_id", bot->GetMapId());
    SetInt(L, "zone_id", bot->GetZoneId());
    SetInt(L, "instance_id", bot->GetInstanceId());
    SetNumber(L, "x", bot->GetPositionX());
    SetNumber(L, "y", bot->GetPositionY());
    SetNumber(L, "z", bot->GetPositionZ());
    SetBool(L, "is_bot", ai != nullptr);
    SetBool(L, "is_random", ai && sRandomPlayerbotMgr.IsRandomBot(bot));
    SetBool(L, "is_alt", ai && ai->IsAlt());
    SetBool(L, "is_alive", bot->IsAlive());
    SetBool(L, "in_combat", bot->IsInCombat());
    SetInt(L, "health", bot->GetHealth());
    SetInt(L, "max_health", bot->GetMaxHealth());
    SetInt(L, "mana", bot->GetPower(POWER_MANA));
    SetInt(L, "max_mana", bot->GetMaxPower(POWER_MANA));

    if (ai)
    {
        SetString(L, "state", PlayerbotAI::BotStateToString(ai->GetState()));
        SetInt(L, "cheat_mask", static_cast<uint32>(ai->GetCheat()));
        SetString(L, "master", ai->GetMaster() ? ai->GetMaster()->GetName() : std::string());
    }
    else
    {
        SetString(L, "state", "real-player");
        SetInt(L, "cheat_mask", 0);
        SetString(L, "master", "");
    }
}

void PushBotArray(lua_State* L, std::vector<Player*> const& bots)
{
    lua_createtable(L, static_cast<int>(bots.size()), 0);
    int i = 1;
    for (Player* bot : bots)
    {
        if (!bot)
            continue;
        PushBotInfo(L, bot);
        lua_rawseti(L, -2, i++);
    }
}

std::vector<Player*> CollectRandomBots()
{
    std::vector<Player*> result;
    result.reserve(sRandomPlayerbotMgr.GetAllBots().size());
    for (auto const& entry : sRandomPlayerbotMgr.GetAllBots())
        if (entry.second)
            result.push_back(entry.second);
    std::sort(result.begin(), result.end(), [](Player* a, Player* b)
    {
        return a->GetGUIDLow() < b->GetGUIDLow();
    });
    return result;
}

// PlayerbotHolder methods may add/delete players, teleport or mutate a map.
// Execute those on the world thread instead of from an arbitrary map thread.
void RunOnWorldThread(std::function<void()> action)
{
    if (!action)
        return;
    sWorld.GetMessager().AddMessage([action = std::move(action)](World*) { action(); });
}

std::list<std::string> DoPlayerCommand(Player* player, std::string const& args)
{
    if (!sPlayerbotAIConfig.enabled)
        return { "Playerbot system is disabled." };
    if (!player)
        return { "A real player is required." };
    if (!player->GetSession())
        return { "The player has no active session." };
    PlayerbotMgr* mgr = player->GetPlayerbotMgr();
    if (!mgr)
        return { "This player has no PlayerbotMgr." };
    return mgr->HandlePlayerbotCommand(args, player, player->GetSession()->GetSecurity());
}

int L_IsEnabled(lua_State* L)
{
    lua_pushboolean(L, sPlayerbotAIConfig.enabled);
    return 1;
}

int L_GetVersion(lua_State* L)
{
    lua_pushstring(L, kVersion);
    return 1;
}

int L_GetStatus(lua_State* L)
{
    Player* requester = (lua_gettop(L) >= 1 && !lua_isnil(L, 1))
        ? Engine(L)->CHECKOBJ<Player>(1, false) : nullptr;
    uint32 myCount = 0;
    if (requester && requester->GetPlayerbotMgr())
        myCount = requester->GetPlayerbotMgr()->GetPlayerbotsAmount();

    lua_createtable(L, 0, 35);
    SetString(L, "api_version", kVersion);
    SetBool(L, "enabled", sPlayerbotAIConfig.enabled);
    SetBool(L, "random_bot_autologin", sPlayerbotAIConfig.randomBotAutologin);
    SetBool(L, "party_bot_only", sPlayerbotAIConfig.partyBotOnly);
    SetBool(L, "random_bot_auto_create", sPlayerbotAIConfig.randomBotAutoCreate);
    SetBool(L, "random_bot_login_at_startup", sPlayerbotAIConfig.randomBotLoginAtStartup);
    SetBool(L, "random_bot_join_lfg", sPlayerbotAIConfig.randomBotJoinLfg);
    SetBool(L, "random_bot_join_bg", sPlayerbotAIConfig.randomBotJoinBG);
    SetBool(L, "random_bot_auto_join_bg", sPlayerbotAIConfig.randomBotAutoJoinBG);
    SetBool(L, "allow_guild_bots", sPlayerbotAIConfig.allowGuildBots);
    SetBool(L, "allow_multi_account_alt_bots", sPlayerbotAIConfig.allowMultiAccountAltBots);
    SetInt(L, "min_random_bots", sPlayerbotAIConfig.minRandomBots);
    SetInt(L, "max_random_bots", sPlayerbotAIConfig.maxRandomBots);
    SetInt(L, "random_bot_account_count", sPlayerbotAIConfig.randomBotAccountCount);
    SetInt(L, "random_bot_min_level", sPlayerbotAIConfig.randomBotMinLevel);
    SetInt(L, "random_bot_max_level", sPlayerbotAIConfig.randomBotMaxLevel);
    SetInt(L, "random_bot_guild_count", sPlayerbotAIConfig.randomBotGuildCount);
    SetInt(L, "random_bot_arena_team_count", sPlayerbotAIConfig.randomBotArenaTeamCount);
    SetInt(L, "iterations_per_tick", sPlayerbotAIConfig.iterationsPerTick);
    SetNumber(L, "activity_percentage", sRandomPlayerbotMgr.getActivityPercentage());
    SetInt(L, "random_bots_online", sRandomPlayerbotMgr.GetPlayerbotsAmount());
    SetInt(L, "my_bots_online", myCount);
    SetInt(L, "max_allowed_bots", sRandomPlayerbotMgr.GetMaxAllowedBotCount());
    SetInt(L, "active_sessions", sWorld.GetActiveSessionCount());
    SetString(L, "random_bot_maps", sPlayerbotAIConfig.randomBotMapsAsString);
    return 1;
}

int L_GetBotInfo(lua_State* L)
{
    Player* bot = ResolveBot(L, 1);
    if (!bot)
    {
        lua_pushnil(L);
        return 1;
    }
    PushBotInfo(L, bot);
    return 1;
}

int L_GetBot(lua_State* L)
{
    Player* bot = ResolveBot(L, 1);
    if (!bot)
    {
        lua_pushnil(L);
        return 1;
    }
    Engine(L)->Push(bot);
    return 1;
}

int L_GetMyBots(lua_State* L)
{
    if (lua_gettop(L) < 1 || lua_isnil(L, 1))
        return PushMessage(L, "GetMyBots(player) requires a player.");
    Player* player = Engine(L)->CHECKOBJ<Player>(1, false);
    if (!player || !player->GetPlayerbotMgr())
    {
        lua_newtable(L);
        return 1;
    }
    std::vector<Player*> bots;
    for (auto const& entry : player->GetPlayerbotMgr()->GetAllBots())
        if (entry.second)
            bots.push_back(entry.second);
    std::sort(bots.begin(), bots.end(), [](Player* a, Player* b)
    {
        return a->GetGUIDLow() < b->GetGUIDLow();
    });
    PushBotArray(L, bots);
    return 1;
}

int L_GetRandomBots(lua_State* L)
{
    PushBotArray(L, CollectRandomBots());
    return 1;
}

int L_Command(lua_State* L)
{
    Player* player = Engine(L)->CHECKOBJ<Player>(1, false);
    const char* args = lua_isstring(L, 2) ? lua_tostring(L, 2) : "";
    return PushMessages(L, DoPlayerCommand(player, args));
}

int L_RandomCommand(lua_State* L)
{
    const char* args = lua_isstring(L, 1) ? lua_tostring(L, 1) : "";
    AccountTypes security = SEC_ADMINISTRATOR;
    if (lua_gettop(L) >= 2 && !lua_isnil(L, 2))
    {
        Player* requester = Engine(L)->CHECKOBJ<Player>(2, false);
        if (!requester || !requester->GetSession())
            return PushMessage(L, "RandomCommand(args, player): invalid player.");
        security = requester->GetSession()->GetSecurity();
        if (security < SEC_GAMEMASTER)
            return PushMessage(L, "RandomCommand requires SEC_GAMEMASTER or higher.");
    }
    if (!sPlayerbotAIConfig.enabled)
        return PushMessage(L, "Playerbot system is disabled.");
    return PushMessages(L, sRandomPlayerbotMgr.HandlePlayerbotCommand(args, nullptr, security));
}

int L_AddBot(lua_State* L)
{
    Player* player = Engine(L)->CHECKOBJ<Player>(1, false);
    const char* name = lua_isstring(L, 2) ? lua_tostring(L, 2) : "";
    return PushMessages(L, DoPlayerCommand(player, std::string("add ") + name));
}

int L_LogoutBot(lua_State* L)
{
    Player* player = Engine(L)->CHECKOBJ<Player>(1, false);
    const char* name = lua_isstring(L, 2) ? lua_tostring(L, 2) : "";
    return PushMessages(L, DoPlayerCommand(player, std::string("logout ") + name));
}

int L_OrderBot(lua_State* L)
{
    Player* player = Engine(L)->CHECKOBJ<Player>(1, false);
    const char* name = lua_isstring(L, 2) ? lua_tostring(L, 2) : "";
    const char* order = lua_isstring(L, 3) ? lua_tostring(L, 3) : "";
    return PushMessages(L, DoPlayerCommand(player, std::string("c ") + name + " " + order));
}

int L_GetHelp(lua_State* L)
{
    std::unordered_map<std::string, std::string> help = PlayerbotHolder::GetCommandTexts();
    std::vector<std::pair<std::string, std::string>> entries(help.begin(), help.end());
    std::sort(entries.begin(), entries.end());
    lua_createtable(L, static_cast<int>(entries.size()), 0);
    int i = 1;
    for (auto const& entry : entries)
    {
        lua_createtable(L, 0, 2);
        SetString(L, "name", entry.first);
        SetString(L, "help", entry.second);
        lua_rawseti(L, -2, i++);
    }
    return 1;
}

int L_GetRandomHelp(lua_State* L)
{
    std::unordered_map<std::string, std::string> help = RandomPlayerbotMgr::GetCommandTexts();
    std::vector<std::pair<std::string, std::string>> entries(help.begin(), help.end());
    std::sort(entries.begin(), entries.end());
    lua_createtable(L, static_cast<int>(entries.size()), 0);
    int i = 1;
    for (auto const& entry : entries)
    {
        lua_createtable(L, 0, 2);
        SetString(L, "name", entry.first);
        SetString(L, "help", entry.second);
        lua_rawseti(L, -2, i++);
    }
    return 1;
}

int L_GetBotCheat(lua_State* L)
{
    Player* bot = ResolveBot(L, 1, false);
    if (!bot || !bot->GetPlayerbotAI())
        lua_pushinteger(L, -1);
    else
        lua_pushinteger(L, static_cast<uint32>(bot->GetPlayerbotAI()->GetCheat()));
    return 1;
}

int L_SetBotCheat(lua_State* L)
{
    Player* bot = ResolveBot(L, 1, false);
    uint32 mask = static_cast<uint32>(lua_tonumber(L, 2));
    if (!bot || !bot->GetPlayerbotAI())
    {
        lua_pushboolean(L, false);
        return 1;
    }
    bot->GetPlayerbotAI()->RunOnOwningThread(bot, [mask](Player* target)
    {
        if (target && target->GetPlayerbotAI())
            target->GetPlayerbotAI()->SetCheat(static_cast<BotCheatMask>(mask));
    });
    lua_pushboolean(L, true);
    return 1;
}

template <typename Fn>
int ScheduleBotAction(lua_State* L, Fn action)
{
    Player* bot = ResolveBot(L, 1, false);
    if (!bot || !bot->GetPlayerbotAI())
    {
        lua_pushboolean(L, false);
        return 1;
    }
    ObjectGuid guid = bot->GetObjectGuid();
    RunOnWorldThread([guid, action]()
    {
        Player* target = sObjectAccessor.FindPlayer(guid);
        if (target && target->GetPlayerbotAI())
            action(target);
    });
    lua_pushboolean(L, true);
    return 1;
}

int L_ReviveBot(lua_State* L)
{
    return ScheduleBotAction(L, [](Player* bot) { sRandomPlayerbotMgr.Revive(bot); });
}

int L_RefreshBot(lua_State* L)
{
    return ScheduleBotAction(L, [](Player* bot) { sRandomPlayerbotMgr.Refresh(bot); });
}

int L_UpdateGearBot(lua_State* L)
{
    return ScheduleBotAction(L, [](Player* bot) { sRandomPlayerbotMgr.UpdateGearSpells(bot); });
}

int L_RandomizeBot(lua_State* L)
{
    std::string mode = lua_isstring(L, 2) ? lua_tostring(L, 2) : "full";
    return ScheduleBotAction(L, [mode](Player* bot)
    {
        if (mode == "insta")
            sRandomPlayerbotMgr.InstaRandomize(bot);
        else if (mode == "first")
            sRandomPlayerbotMgr.RandomizeFirst(bot);
        else
            sRandomPlayerbotMgr.Randomize(bot);
    });
}

int L_TeleportBot(lua_State* L)
{
    return ScheduleBotAction(L, [](Player* bot) { sRandomPlayerbotMgr.RandomTeleportForLevel(bot); });
}

int L_ChangeStrategyBot(lua_State* L)
{
    return ScheduleBotAction(L, [](Player* bot) { sRandomPlayerbotMgr.ChangeStrategy(bot); });
}

int L_ScheduleTeleportBot(lua_State* L)
{
    uint32 delay = lua_gettop(L) >= 2 ? static_cast<uint32>(lua_tointeger(L, 2)) : 0;
    return ScheduleBotAction(L, [delay](Player* bot)
    {
        sRandomPlayerbotMgr.ScheduleTeleport(bot->GetGUIDLow(), delay);
    });
}

int L_ScheduleStrategyBot(lua_State* L)
{
    uint32 delay = lua_gettop(L) >= 2 ? static_cast<uint32>(lua_tointeger(L, 2)) : 0;
    return ScheduleBotAction(L, [delay](Player* bot)
    {
        sRandomPlayerbotMgr.ScheduleChangeStrategy(bot->GetGUIDLow(), delay);
    });
}

int L_SummonBot(lua_State* L)
{
    Player* player = Engine(L)->CHECKOBJ<Player>(1, false);
    Player* bot = ResolveBot(L, 2, false);
    if (!player || !bot || !bot->GetPlayerbotAI())
    {
        lua_pushboolean(L, false);
        return 1;
    }
    lua_pushboolean(L, PlayerbotAI::SendSummonRequest(player, bot));
    return 1;
}

int L_RemoveRandomBot(lua_State* L)
{
    Player* bot = ResolveBot(L, 1, false);
    if (!bot || !bot->GetPlayerbotAI() || !sRandomPlayerbotMgr.IsRandomBot(bot))
    {
        lua_pushboolean(L, false);
        return 1;
    }
    ObjectGuid guid = bot->GetObjectGuid();
    RunOnWorldThread([guid]()
    {
        Player* target = sObjectAccessor.FindPlayer(guid);
        if (target && target->GetPlayerbotAI())
            sRandomPlayerbotMgr.Remove(target);
    });
    lua_pushboolean(L, true);
    return 1;
}

int L_MassRevive(lua_State* L)
{
    if (!sPlayerbotAIConfig.enabled)
    {
        lua_pushboolean(L, false);
        return 1;
    }
    RunOnWorldThread([]()
    {
        sRandomPlayerbotMgr.ForEachPlayerbot([](Player* bot)
        {
            if (bot && bot->GetPlayerbotAI())
                sRandomPlayerbotMgr.Revive(bot);
        });
    });
    lua_pushboolean(L, true);
    return 1;
}

int L_MassRefresh(lua_State* L)
{
    if (!sPlayerbotAIConfig.enabled)
    {
        lua_pushboolean(L, false);
        return 1;
    }
    RunOnWorldThread([]()
    {
        sRandomPlayerbotMgr.ForEachPlayerbot([](Player* bot)
        {
            if (bot && bot->GetPlayerbotAI())
                sRandomPlayerbotMgr.Refresh(bot);
        });
    });
    lua_pushboolean(L, true);
    return 1;
}

int L_MassRandomize(lua_State* L)
{
    if (!sPlayerbotAIConfig.enabled)
    {
        lua_pushboolean(L, false);
        return 1;
    }
    RunOnWorldThread([]()
    {
        sRandomPlayerbotMgr.ForEachPlayerbot([](Player* bot)
        {
            if (bot && bot->GetPlayerbotAI())
                sRandomPlayerbotMgr.Randomize(bot);
        });
    });
    lua_pushboolean(L, true);
    return 1;
}

int L_SetActivityPercentage(lua_State* L)
{
    double value = static_cast<double>(lua_tonumber(L, 1));
    if (value < 0.0)
        value = 0.0;
    if (value > 100.0)
        value = 100.0;
    sRandomPlayerbotMgr.setActivityPercentage(static_cast<float>(value));
    lua_pushnumber(L, sRandomPlayerbotMgr.getActivityPercentage());
    return 1;
}

int L_SetBotPopulation(lua_State* L)
{
    lua_Integer minimum = lua_tointeger(L, 1);
    lua_Integer maximum = lua_tointeger(L, 2);
    if (minimum < 0 || maximum < 0 || minimum > maximum || maximum > 1000)
    {
        lua_pushboolean(L, false);
        lua_pushstring(L, "Expected 0 <= min <= max <= 1000.");
        return 2;
    }
    sPlayerbotAIConfig.minRandomBots = static_cast<uint32>(minimum);
    sPlayerbotAIConfig.maxRandomBots = static_cast<uint32>(maximum);
    lua_pushboolean(L, true);
    lua_pushinteger(L, static_cast<lua_Integer>(maximum));
    return 2;
}

int L_ReloadConfig(lua_State* L)
{
    RunOnWorldThread([]() { sPlayerbotAIConfig.Initialize(); });
    lua_pushboolean(L, true);
    return 1;
}

int L_RemoteCommand(lua_State* L)
{
    Player* bot = ResolveBot(L, 1, false);
    if (!bot || !bot->GetPlayerbotAI())
    {
        lua_pushnil(L);
        return 1;
    }
    std::string command = lua_isstring(L, 2) ? lua_tostring(L, 2) : "state";
    std::string value = bot->GetPlayerbotAI()->HandleRemoteCommand(command);
    lua_pushlstring(L, value.data(), value.size());
    return 1;
}

int L_GetBotDiagnostics(lua_State* L)
{
    Player* bot = ResolveBot(L, 1, false);
    if (!bot || !bot->GetPlayerbotAI())
    {
        lua_pushnil(L);
        return 1;
    }
    PlayerbotAI* ai = bot->GetPlayerbotAI();
    lua_createtable(L, 0, 10);
    static const char* commands[] = {
        "state", "position", "target", "hp", "combat", "strategy",
        "action", "travel", "traveldetail", "budget"
    };
    for (const char* command : commands)
        SetString(L, command, ai->HandleRemoteCommand(command));
    return 1;
}

const luaL_Reg* FunctionTable()
{
    static const luaL_Reg functions[] = {
        { "IsEnabled", &L_IsEnabled },
        { "GetVersion", &L_GetVersion },
        { "GetStatus", &L_GetStatus },
        { "GetBotInfo", &L_GetBotInfo },
        { "GetBot", &L_GetBot },
        { "GetMyBots", &L_GetMyBots },
        { "GetRandomBots", &L_GetRandomBots },
        { "Command", &L_Command },
        { "RandomCommand", &L_RandomCommand },
        { "AddBot", &L_AddBot },
        { "LogoutBot", &L_LogoutBot },
        { "OrderBot", &L_OrderBot },
        { "GetHelp", &L_GetHelp },
        { "GetRandomHelp", &L_GetRandomHelp },
        { "GetBotCheat", &L_GetBotCheat },
        { "SetBotCheat", &L_SetBotCheat },
        { "ReviveBot", &L_ReviveBot },
        { "RefreshBot", &L_RefreshBot },
        { "UpdateGearBot", &L_UpdateGearBot },
        { "RandomizeBot", &L_RandomizeBot },
        { "TeleportBot", &L_TeleportBot },
        { "ChangeStrategyBot", &L_ChangeStrategyBot },
        { "ScheduleTeleportBot", &L_ScheduleTeleportBot },
        { "ScheduleStrategyBot", &L_ScheduleStrategyBot },
        { "SummonBot", &L_SummonBot },
        { "RemoveRandomBot", &L_RemoveRandomBot },
        { "MassRevive", &L_MassRevive },
        { "MassRefresh", &L_MassRefresh },
        { "MassRandomize", &L_MassRandomize },
        { "SetActivityPercentage", &L_SetActivityPercentage },
        { "SetBotPopulation", &L_SetBotPopulation },
        { "ReloadConfig", &L_ReloadConfig },
        { "RemoteCommand", &L_RemoteCommand },
        { "GetBotDiagnostics", &L_GetBotDiagnostics },
        { nullptr, nullptr }
    };
    return functions;
}
} // namespace

namespace ModPlayerbotsLua
{
void Register(Eluna* engine)
{
    if (!engine || !engine->L)
        return;

    lua_State* L = engine->L;
    lua_newtable(L);

    for (const luaL_Reg* function = FunctionTable(); function->name; ++function)
    {
        lua_pushcclosure(L, function->func, 0);
        lua_setfield(L, -2, function->name);
    }

    lua_pushstring(L, kVersion);
    lua_setfield(L, -2, "_VERSION");

    lua_newtable(L);
    struct CheatEntry { const char* name; uint32 mask; };
    static const CheatEntry cheats[] = {
        { "NONE", 0 },
        { "TAXI", 1u << 0 },
        { "GOLD", 1u << 1 },
        { "HEALTH", 1u << 2 },
        { "MANA", 1u << 3 },
        { "POWER", 1u << 4 },
        { "ITEM", 1u << 5 },
        { "COOLDOWN", 1u << 6 },
        { "REPAIR", 1u << 7 },
        { "MOVESPEED", 1u << 8 },
        { "ATTACKSPEED", 1u << 9 },
        { "BREATH", 1u << 10 },
        { "GLYPH", 1u << 11 },
        { "QUEST", 1u << 12 },
        { "ALL", (1u << 13) - 1 }
    };
    for (CheatEntry const& cheat : cheats)
    {
        lua_pushinteger(L, cheat.mask);
        lua_setfield(L, -2, cheat.name);
    }
    lua_setfield(L, -2, "CHEAT");

    lua_setglobal(L, kGlobalName);
}
} // namespace ModPlayerbotsLua

#endif // CMANGOS_MOD_PLAYERBOTS_LUA
