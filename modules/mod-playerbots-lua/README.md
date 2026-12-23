# mod-playerbots-lua

独立 Eluna 桥接模块：把 CMaNGOS 的 **PlayerBots** 管理面开放成 Lua 全局表 `PlayerBots`，并附带一个由物品 **50000 机器人管理器**触发的聊天式菜单。

- 不修改 PlayerBots 本体；只依赖其公开的管理器、配置和 `PlayerbotAI` 接口。
- 桥接是独立的 `modules/mod-playerbots-lua`，可单独启用 `-DBUILD_MOD_PLAYERBOTS_LUA=OFF`。
- 需要 `BUILD_PLAYERBOTS=ON` + `BUILD_ELUNA=ON`。C++ 桥接在每个 Eluna state 创建时注册（一条带条件编译保护的 Eluna 扩展点，见下）。
- Lua 菜单脚本独立安装到 `bin/lua_scripts/playerbots_manager.lua`，不依赖核心 Lua 文件修改。

## 文件

| 文件 | 作用 |
|---|---|
| `CMakeLists.txt` | 把 C++ 桥接加入 `game` 目标，并在 enabled 时安装 Lua 文件 |
| `include/mod-playerbots-lua.h` | 模块注册入口声明 |
| `src/mod-playerbots-lua.cpp` | Lua C API 桥接；注册 `PlayerBots` 表和 `PlayerBots.CHEAT` 常量 |
| `lua/playerbots_manager.lua` | 物品 50000 的 `ITEM_EVENT_ON_USE` 处理 + `!bots` / `!pb` 聊天菜单 |

额外需要的补丁（与模块自身分离）：

1. [`0001-eluna-register-playerbots-table.patch`](../../patches/eluna-cmangos/mod-playerbots-lua/0001-eluna-register-playerbots-table.patch)：在 `Eluna::OpenLua()` 的 `RegisterMethods(this)` 后调用 `ModPlayerbotsLua::Register(this)`，编译由 `CMANGOS_MOD_PLAYERBOTS_LUA` 保护；没有该模块时无任何行为变化。
2. [`0002-eluna-spell-weakptr-null-guard.patch`](../../patches/eluna-cmangos/mod-playerbots-lua/0002-eluna-spell-weakptr-null-guard.patch)：`Spell::GetWeakPtr()` / `GetWeakPtrFor(Spell*)` 空值防护。实机 PlayerBots 的物品施法曾触发 Eluna SIGSEGV，详见 docs13。
3. [`0003-playerbots-item-spell-event.patch`](../../patches/eluna-cmangos/mod-playerbots-lua/0003-playerbots-item-spell-event.patch)：给 `BotUseItemSpell::ForceSpellStart` 补 `m_spellEvent = Event;`（根因修复；PlayerBots 的 `UseItemAction.cpp` 是 CRLF，应用用 `git apply --ignore-space-at-eol`）。

## Lua API：`PlayerBots`

所有函数都在每个 Eluna state 注册。玩家参数是 Eluna 的 `Player` userdata；机器人参数可用 `Player` userdata、在线角色名字（字符串）或 low GUID（数字）。名字解析通过 `sObjectAccessor`。

### 状态 / 列表 / 发现

| Lua 调用 | 说明 |
|---|---|
| `PlayerBots.IsEnabled()` | `AiPlayerbot.Enabled` 的布尔值 |
| `PlayerBots.GetVersion()` | 桥接版本字符串（当前 `1.0.0`） |
| `PlayerBots.GetStatus([player])` | 返回表：enabled、random_bot_autologin、party_bot_only、min/max_random_bots、account_count、min/max_level、guild/arena 数量、activity_percentage、random_bots_online、my_bots_online、max_allowed_bots、active_sessions、random_bot_maps 等 |
| `PlayerBots.GetMyBots(player)` | 返回该玩家 `PlayerbotMgr` 的在线机器人数组（每项为 bot info 表） |
| `PlayerBots.GetRandomBots()` | 返回随机管理器在线机器人数组 |
| `PlayerBots.GetBotInfo(botOrName)` | 返回一个 bot info 表；不在线返回 `nil` |
| `PlayerBots.GetBot(botOrName)` | 返回 Eluna `Player` userdata（不在线返回 `nil`） |
| `PlayerBots.GetHelp()` | `PlayerbotHolder` 的上游命令帮助数组，每项 `{name, help}` |
| `PlayerBots.GetRandomHelp()` | 随机管理器的帮助数组，每项 `{name, help}` |

bot info 表字段：`name, guid, level, class, race, map_id, zone_id, instance_id, x, y, z, is_bot, is_random, is_alt, is_alive, in_combat, health, max_health, mana, max_mana, state, cheat_mask, master`。

### 玩家机器人管理（走上游 `HandlePlayerbotCommand`）

| Lua 调用 | 等价/说明 |
|---|---|
| `PlayerBots.Command(player, args)` | 玩家自己的 `PlayerbotMgr`，等同 `.bot <args>`；沿用玩家实际安全级别 |
| `PlayerBots.AddBot(player, name)` | `add <name>`，把已有角色/随机机器人加入 |
| `PlayerBots.LogoutBot(player, name)` | `logout <name>`，从玩家持有者收回 |
| `PlayerBots.OrderBot(player, botName, text)` | `c <botName> <text>`，给指定机器人发聊天指令（follow/stay/tank/heal/dps/passive/...，也接受其他上游指令） |
| `PlayerBots.RandomCommand(args, player)` | 随机管理器 `HandlePlayerbotCommand`；显式传 `player` 时要求其 `SEC_GAMEMASTER` 或以上。可传 `args`（不带 player）供受信脚本使用 |

这些窗口把上游命令表全部暴露出来，包括 `list/help/create/group/p/g/r/rl/gear/equip/train/learn/food/drink/potions/consumes/reagents/prepare/init/enchants/ammo/pet/level/random/always/debug/c/w/cmd/do/record/read/clear` 等；`Command` 的返回值为逐行消息字符串数组，原样交给 Lua 显示。

### 对指定随机机器人的动作（排队到 world thread）

| Lua 调用 | 说明 |
|---|---|
| `PlayerBots.ReviveBot(bot)` | `RandomPlayerbotMgr::Revive` |
| `PlayerBots.RefreshBot(bot)` | `Refresh` |
| `PlayerBots.UpdateGearBot(bot)` | `UpdateGearSpells` |
| `PlayerBots.RandomizeBot(bot[, mode])` | mode=`insta`→`InstaRandomize`，`first`→`RandomizeFirst`，默认 `full`→`Randomize` |
| `PlayerBots.TeleportBot(bot)` | `RandomTeleportForLevel(bot)` |
| `PlayerBots.ChangeStrategyBot(bot)` | `ChangeStrategy(bot)` |
| `PlayerBots.ScheduleTeleportBot(bot[, seconds])` | `ScheduleTeleport(guid, seconds)` |
| `PlayerBots.ScheduleStrategyBot(bot[, seconds])` | `ScheduleChangeStrategy(guid, seconds)` |
| `PlayerBots.RemoveRandomBot(bot)` | `Remove(bot)`，只移除会话，不删除角色 |
| `PlayerBots.GetBotCheat(bot)` | 返回 `BotCheatMask` 整数值 |
| `PlayerBots.SetBotCheat(bot, mask)` | 通过 `RunOnOwningThread` 调 `PlayerbotAI::SetCheat` |
| `PlayerBots.SummonBot(player, bot)` | `PlayerbotAI::SendSummonRequest`，正常召唤请求 |
| `PlayerBots.GetBotDiagnostics(bot)` | 返回 `state, position, target, hp, combat, strategy, action, travel, traveldetail, budget` 表 |
| `PlayerBots.RemoteCommand(bot, command)` | `PlayerbotAI::HandleRemoteCommand` 原始返回值（支持 state/position/tpos/target/hp/combat/strategy/action/values/travel/traveldetail/budget） |

动作函数返回 `true` 表示已接受并排队；若机器人不在线或没有 AI 返回 `false`（`SummonBot` 返回正常召唤请求的布尔结果）。

### 全局管理

| Lua 调用 | 说明 |
|---|---|
| `PlayerBots.MassRevive()` / `MassRefresh()` / `MassRandomize()` | 对随机管理器全部在线机器人排队执行；返回是否已排队 |
| `PlayerBots.SetActivityPercentage(0..100)` | 设置并返回 clamping 后的 `activityMod*100` |
| `PlayerBots.SetBotPopulation(min, max)` | 设置 `minRandomBots/maxRandomBots`（0≤min≤max≤1000）；返回 `true, max` 或 `false, error` |
| `PlayerBots.ReloadConfig()` | 在 world thread 调 `sPlayerbotAIConfig.Initialize()` 重读 `aiplayerbot.conf` |
| `PlayerBots.CHEAT.NONE/TAXI/GOLD/HEALTH/MANA/POWER/ITEM/COOLDOWN/REPAIR/MOVESPEED/ATTACKSPEED/BREATH/GLYPH/QUEST/ALL` | `BotCheatMask` 位值常量；`ALL = 8191` |

创建/删除随机角色走 `PlayerBots.RandomCommand("create name=... race=... class=... level=...", player)` 与 `"delete <名字>"`（模块不再调用上游只有声明没有实现的 `CreateRandomBot/DeleteRandomBot`）。`RemoveRandomBot` 是已实现的 `Remove(Player*)` 快速路径。

### Lua 使用示例

```lua
local s = PlayerBots.GetStatus(player)
print(string.format("random online=%d target=%d..%d", s.random_bots_online, s.min_random_bots, s.max_random_bots))

local bots = PlayerBots.GetRandomBots()
if #bots > 0 then
    PlayerBots.ReviveBot(bots[1].name)
    PlayerBots.SetBotCheat(bots[1].name, PlayerBots.CHEAT.HEALTH + PlayerBots.CHEAT.MANA)
end

local msgs = PlayerBots.Command(player, "help gear")
for _, line in ipairs(msgs) do player:SendBroadcastMessage(line) end
```

## 机器人管理器物品 50000

SQL：[`sql/mangos/z20261224_01_mangos_playerbot_manager_item.sql`](../../sql/mangos/z20261224_01_mangos_playerbot_manager_item.sql)。

- 以 Hearthstone `entry=6948` 为模板复制为 `entry=50000`（live 实测未占用，原 `item_template` 最大 25818）。
- 名称 `机器人管理器`；`displayid=15150`（Gnomish Universal Remote 图标，和炉石不同）。
- `spellid_1=18282` = 客户端已有的 **Dummy Spell / 假人法术**：瞬发、0 法力、无光环/无描述/无 tooltip；不是炉石 8690，没有传送效果。`description` 置空。
- 仍是 `class=15, subclass=0, InventoryType=0, Flags=64, stackable=1, maxcount=1, bonding=1`，所以可以像炉石一样点击使用；但 `ITEM_EVENT_ON_USE` 对 50000 返回 `false`，取消 18282 施法并打开聊天菜单。
- 使用后：菜单输出到聊天；输入 `!bots` 或 `!pb` 再次打开。GM 可 `.additem 50000 1` 给自己。

菜单包含：状态总览、我的/随机机器人列表与翻页、按编号/名字选择、`info`、加入/收回、`create/delete/remove`、单机器人 `revive/refresh/gear/randomize/teleport/strategy/summon`、延迟传送/换策略、`order` 与常用指令快捷、全局数量/活动率/全体操作/重载、全部 cheat 位开关/get、诊断 `diag/diagfull/remote`、`cmd/rnd/help/api` 原始命令与 API 清单，以及分类帮助。

示例流程：

```text
!bots my
!bots select 1
!bots gear
!bots revive
!bots diag
!bots cheat GOLD,HEALTH,MANA
!bots cheatnone
!bots order follow
!bots random
!bots select 3
!bots strategy
```

## 启用与构建

设备编译命令（在 `~/eluna-mod-work/Eluna-CMaNGOS-Classic` 工作源码旁）：

```bash
cmake -S Eluna-CMaNGOS-Classic -B build-playerbots -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$HOME/eluna-mod-work/install-playerbots" \
  -DBUILD_ELUNA=ON -DPCH=ON -DBUILD_EXTRACTORS=OFF -DBUILD_PLAYERBOTS=ON \
  -DBUILD_MOD_AOE_LOOT=ON -DBUILD_MOD_COMBAT_SPREAD=ON
ninja -C build-playerbots -j4
cmake --install build-playerbots
```

PlayerBots 源由核心 CMake `FetchContent` 拉取（本设备 commit `dd197baded11a517c3f56e81b24abd866f2c349c`，上游仓库 `cmangos/playerbots`）。构建时先应用 Eluna 扩展点补丁，再把本模块放进 `<core>/modules/mod-playerbots-lua`（核心已有模块 autoload）。

部署到 live 时只复制新的 `mangosd` 到 `~/eluna-build/install-termux/bin/mangosd`、新脚本到 `.../bin/lua_scripts/playerbots_manager.lua`，并生成 `etc/aiplayerbot.conf`（从安装器生成的 `.dist` + `configs/aiplayerbot.termux.overrides.conf`）。不需要覆盖 `mangosd.conf`/realmd 配置。旧 `mangosd` 备份在 `~/eluna-runtime/backups/playerbots-enable-20261224_073246/mangosd.before-playerbots`。

## 注意

- 本模块的 PlayerBots 动作只对**在线且有 `PlayerbotAI`** 的机器人有效；不是在线的角色请先添加。应用 0003 前，PlayerBots 的 bot 用物品施法可能让 Eluna `ON_SPELL_CAST` 空指针崩溃；必须一起应用。
- `SetBotPopulation`、`SetActivityPercentage`、cheat、随机化等都只影响运行时或按上游行为保存；配置文件默认值仍以 `aiplayerbot.conf` 为准。崩溃重启可恢复默认。
- `GetMyBots` 属于当前玩家持有的 bot；`GetRandomBots` 是随机管理器池。用 `info.is_random/is_alt` 区分。
- 跨地图的随机动作通过 world thread 队列执行，函数返回 true 只表示排队成功，不等于瞬时完成；用 `diag`/`GetBotInfo` 再看。
- 上游模块首次运行会构建装备/稀有度缓存并生成随机角色，Termux 上耗时长、占内存；适配配置见 [`docs/13-playerbots-and-lua-manager.md`](../../docs/13-playerbots-and-lua-manager.md)。
