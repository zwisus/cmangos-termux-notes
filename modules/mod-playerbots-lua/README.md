# mod-playerbots-lua

独立 Eluna 桥接模块：把 CMaNGOS 的 **PlayerBots** 管理面开放成 Lua 全局表 `PlayerBots`，并附带一个由物品 **50000 机器人管理器**触发的**游戏内对话（gossip）窗口**。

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
| `lua/playerbots_manager.lua` | 物品 50000 的 `RegisterItemGossipEvent` HELLO/SELECT 处理 + 多级 gossip 窗口菜单；不再向聊天栏输出菜单 |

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
- 仍是 `class=15, subclass=0, InventoryType=0, Flags=64, stackable=1, maxcount=1, bonding=1`，所以可以像炉石一样点击使用。脚本注册的是 **Item Gossip**：`RegisterItemGossipEvent(50000, GOSSIP_EVENT_ON_HELLO/SELECT, ...)`。HELLO 返回 `false` 既取消 18282 施法，也让 Eluna 的 `OnItemGossip` 打开真正的 `SMSG_GOSSIP_MESSAGE` 窗口（选项用 `Player:GossipMenuAddItem`，`GossipSendMenu(headerId, item)` 用物品作为 source guid）。
- **点击物品不再往聊天栏写一大堆信息**：菜单、状态、按钮都显示在游戏原生对话窗口中。成功/失败只有一条居中的短 `SendNotification`，不打印聊天菜单。
- `!bots` / `!pb` 仍可键入，但现在只是重新打开同一个对话窗口（要求背包内有 50000），不输出文本菜单。GM 也可 `.additem 50000 1` 给自己。
- 窗口标题来自 `npc_text` 59100..59110 与 `locales_npc_text` zhCN(loc4)，SQL 为 `z20261224_02_mangos_playerbot_manager_gossip_ui.sql`；`npc_text`/locales 为 MyISAM，插入前备份两张表。

窗口菜单（主菜单点击进入子页，子页都有返回；列表 8 个/页，可翻页；点击机器人名即选中并进入操作页）：

1. **状态条**：随机在线/我的在线/目标人口/活动百分比，点击刷新。当前配置目标已按用户要求从10提高到50。
2. **我的机器人 / 随机机器人**：分页列表，显示 name、等级、种族职业、HP%、死亡/战斗/随机标记。点名字选中 → 单机器人操作页。
3. **单机器人操作**：复活、刷新物品装备、重算最佳装备与法术、随机重生子菜单（完整/立即/初始）、随机传送、重随策略、召唤、延迟传送/换策略（弹文本输入框填秒数）、移除随机机器人（二次确认）、删除随机角色（GM二次确认）、作弊、诊断。
4. **下指令**：follow/stay/assist/tank/heal/dps/passive/reset/attack/pull/release/flee/spread，另有“自定义指令”文本输入。返回内容异常时显示在窗口结果页。
5. **全局管理（GM 等级≥2）**：人口 +5/-5、精确输入 min max、活动强度 ±10% 或输入0-100、全体复活/刷新/随机重生、重读 `aiplayerbot.conf`。
6. **AoE 攻击脚本**：新增的独立开关页（`npc_text 59111`）。显示总开关（**默认关**）+ 普通攻击/技能/远程三个分类的开关与生效状态；点击写入 `lua_scripts/combat/aoe_attack_switch.state`，所有地图 state 1秒内同步。总开关关时三类都不扩散。也可聊天 `!aoe` / `!aoe on|off|status`。详见 `modules/mod-combat-spread/README.md`。
7. **作弊/辅助开关**：对当前选中 bot 显示 mask 和中文状态；ALL、NONE，以及 TAXI/GOLD/HEALTH/MANA/POWER/ITEM/COOLDOWN/REPAIR/MOVESPEED/ATTACKSPEED/BREATH/GLYPH/QUEST 13 个逐位开关。
8. **诊断**：状态/HP/位置/目标/战斗/最近动作/策略/旅行/预算都放进窗口选项标签，点击刷新。
9. **添加 / 创建 / 高级**：通过弹窗输入名字来添加/收回/按名选择；GM 创建随机角色（`名字 种族 职业 等级`）；玩家机器人管理器原始命令；随机管理器原始命令。命令返回内容显示在窗口“命令输出”页，不刷聊天。
10. **帮助 / Lua API**：版本、操作提示和 34 个 API 说明。

实测（live 玩家点击日志）：

```text
[playerbots-manager] gossip hello player=大领主 item=50000
[playerbots-manager] gossip select player=大领主 action=9 code=
[playerbots-manager] gossip select player=大领主 action=1 code=
[playerbots-manager] gossip select player=大领主 action=2001 code=
[playerbots-manager] gossip select player=大领主 action=2002 code=
[playerbots-manager] gossip select player=大领主 action=4 code=
```

分别对应物品打开 → 帮助 → 主菜单 → 随机列表第1/2页 → 下指令页；无脚本错误，也无任何 `SendBroadcastMessage` 菜单输出。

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
