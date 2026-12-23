# 13 · PlayerBots 启用、Eluna Lua API 桥接与机器人管理器

日期：2026-12-24。目标：在当前 Termux CMaNGOS Classic 源码上启用 PlayerBots，新增独立 `mod-playerbots-lua` 把管理 API 开放给 Lua，并创建 ID `50000` 的机器人管理器物品。

## 结果速览

- `BUILD_PLAYERBOTS=ON` 编译成功；CMaNGOS commit `ef43bba`，PlayerBots 由 CMake FetchContent 从 `cmangos/playerbots` 拉取，commit `dd197baded11a517c3f56e81b24abd866f2c349c`。
- 已执行上游 PlayerBots 的 characters / world / classic SQL，配置 Termux 友好参数，实机 **10 个随机机器人上线**。
- 新模块：[`modules/mod-playerbots-lua`](../modules/mod-playerbots-lua/README.md)。Lua 全局表 `PlayerBots` 有 34 个函数 + `PlayerBots.CHEAT` 位常量；每个 Eluna state 自动注册。
- 新物品：`item_template.entry=50000`，名称 `机器人管理器`，复制自炉石 6948；图标显示 ID `15150`（Gnomish Universal Remote），使用已有无描述/无光环的 **Dummy Spell 18282（假人法术）**，`description` 空。
- 用物品触发 Eluna `ITEM_EVENT_ON_USE`：取消 18282 施法并打开 `!bots` 聊天管理器；输入 `!bots` / `!pb` 再次打开。已通过控制台 GM 邮件把 1 个物品寄给角色 `大领主`（mail id 1，item instance 2087）。
- 旧版 `mangosd` 已在启用前备份；旧数据库完整备份见下。

## 启用 PlayerBots

### 构建

工作源：`~/eluna-mod-work/Eluna-CMaNGOS-Classic`；新构建目录 `~/eluna-mod-work/build-playerbots`。配置核心参数：

```bash
cmake -S Eluna-CMaNGOS-Classic -B build-playerbots -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$HOME/eluna-mod-work/install-playerbots" \
  -DBUILD_ELUNA=ON -DPCH=ON -DBUILD_EXTRACTORS=OFF -DBUILD_PLAYERBOTS=ON \
  -DBUILD_MOD_AOE_LOOT=ON -DBUILD_MOD_COMBAT_SPREAD=ON
ninja -C build-playerbots -j4
cmake --install build-playerbots
```

第一次 PlayerBots 编译 `1064` 个目标全部成功（`build-playerbots.rc=0`）。PlayerBots 源自动拉到 `Eluna-CMaNGOS-Classic/src/modules/PlayerBots`，不复制进 notes 仓库，只记录上游 commit 与必要补丁。

### SQL

全量备份在设备 `~/eluna-runtime/backups/playerbots-enable-20261224_073246/`：

| 数据库备份 | gzip 字节 | SHA-256 |
|---|---:|---|
| `classicmangos.sql.gz` | 23,268,622 | `526bba28e4d15ba6ba526833310e68c36cc63c921736cfbf4c89c800ca70c605` |
| `classiccharacters.sql.gz` | 14,453 | `4565139660308ac24d73a48b80f1c49bf3453c0ee6de6cff74f1694236d41211` |
| `classicrealmd.sql.gz` | 6,620 | `9def27b20269106655d03cebd732435bad8012fc1ff31a83b316a1e71e5f1229` |

备份前先停 `mangosd`、`realmd`（MariaDB 保留运行），应用 SQL 后没有运行时玩家。应用的文件全部 return 0：

- `classiccharacters/`: `ai_playerbot_ahbot`, `ai_playerbot_cache`, `ai_playerbot_custom_strategy`, `ai_playerbot_db_store`, `ai_playerbot_names`, `ai_playerbot_random_bots`；
- `classicmangos/`: `world/ai_playerbot_indexes`, `world/ai_playerbot_rpg_races`, `world/ai_playerbot_texts` 以及 `world/classic/` 的 `ai_playerbot_enchants`, `ai_playerbot_named_location`, `ai_playerbot_travel_nodes`, `ai_playerbot_weightscales`, `ai_playerbot_zone_level`。

上游 `ai_playerbot_rpg_races.sql` 会 `DELETE FROM gossip_menu_option WHERE option_id=99`（上游脚本行为），所以做了世界库完整备份。

### 配置

live `~/eluna-build/install-termux/etc/aiplayerbot.conf` 从安装器生成的 `.dist` 改这些值（完整覆盖片段：[`configs/aiplayerbot.termux.overrides.conf`](../configs/aiplayerbot.termux.overrides.conf)）：

```ini
AiPlayerbot.Enabled = 1
AiPlayerbot.RandomBotAutologin = 1
AiPlayerbot.PartyBotOnly = 0
AiPlayerbot.RandomBotLoginAtStartup = 1
AiPlayerbot.RandomBotAutoCreate = 1
AiPlayerbot.MinRandomBots = 10
AiPlayerbot.MaxRandomBots = 10
AiPlayerbot.RandomBotMinLevel = 1
AiPlayerbot.RandomBotMaxLevel = 60
AiPlayerbot.RandomBotAccountCount = 10
AiPlayerbot.RandomBotGuildCount = 2
AiPlayerbot.RandomBotArenaTeamCount = 0
AiPlayerbot.RandomBotMaps = 0,1
```

`RandomBotMaps` 必须只留经典两张大陆图，否则上游模板的 530/571 会是无地图数据的 TBC/WotLK ID。`AhBot.Enabled=0`，AuctionHouseBot seller/buyer 均 0，不启用拍卖机器人。默认配置是 1000 bots / 200 accounts，对 Termux 太重，所以首次只开 10；可在 `!bots population` 运行时小步加，或改配置后重启。

### 首次启动与实际数据

- 第一轮启动从 07:36:53 到 07:42:57 `World initialized`，约 **6 分 4 秒**：上游首次填充装备/随机物品缓存并创建机器人。`ai_playerbot_equip_cache` 增到约 **1,059,748** 行、`ai_playerbot_rnditem_cache` **63,440** 行、`ai_playerbot_tele_cache` **169,097** 行、`ai_playerbot_item_info_cache` **9,415** 行。这是 one-time 缓存，后续启动约 21 秒。
- 自动创建了 **10 个 RNDBOT 账号**；`classiccharacters.characters` 由 1 行变为 **91 行**（每个账号上游自动补 9 个角色，合计 90 个 bot 角色）。实际在线由 `MinRandomBots/MaxRandomBots=10` 控制：`characters.online=1` 为 10 行且都是 RNDBOT 账号；真实玩家账号在线 0。`ctl.sh status` 的 `players=10` 统计的是在线角色，包括这 10 个 bot。
- 稳定后 `mangosd` RSS 约 1.0–1.2 GB，设备总内存 15.5 GB、剩余约 7 GB。没有 OOM。
- 验证日志：`AI Playerbot initialized`，`World initialized`，bot 上线；`aiplayerbot.conf` 的 13 个 override 全部命中。

## mod-playerbots-lua

路径：[`modules/mod-playerbots-lua`](../modules/mod-playerbots-lua/README.md)。组成部分：

1. `src/mod-playerbots-lua.cpp`：`ModPlayerbotsLua::Register(Eluna*)` 在每个 Eluna state 创建全局 `PlayerBots` 表；调用 PlayerbotMgr / RandomPlayerbotMgr 公开方法、保留客户端权限检查；跨地图动作排队到 `sWorld.GetMessager()`。
2. `lua/playerbots_manager.lua`：只使用 `PlayerBots` API 的物品 50000 菜单，以及 `!bots`/`!pb` 聊天事件。
3. 核心扩展点补丁 [`patches/eluna-cmangos/mod-playerbots-lua/0001-eluna-register-playerbots-table.patch`](../patches/eluna-cmangos/mod-playerbots-lua/0001-eluna-register-playerbots-table.patch)：`Eluna::OpenLua()` 中 `RegisterMethods(this)` 后调用模块注册函数；`#ifdef CMANGOS_MOD_PLAYERBOTS_LUA` 保护。

核心钩子后的实机 reload 日志（每个活跃 map state 都输出一次）：

```text
[playerbots-manager] loaded, item=50000 api=1.0.0 prefix=!bots (also !pb)
[playerbots-manager] API boot check: enabled=true random_online=10 target=10..10 activity=50% bots_at_load=10 help=51 random_help=21
[playerbots-manager] API bot check: name=Avataria info_ok=true player_ok=true cheat=0 diag_state=non-combat
```

证明 `GetStatus/GetRandomBots/GetHelp/GetRandomHelp/GetBotInfo/GetBot/GetBotCheat/GetBotDiagnostics` 在 live 上可用，Lua 事件注册无报错；reload 日志为 `Loaded and precompiled 23 scripts in 9 ms`，无 syntax error。所有 API 和经理菜单选项见模块 README。

## 机器人管理器物品

SQL：[`sql/mangos/z20261224_01_mangos_playerbot_manager_item.sql`](../sql/mangos/z20261224_01_mangos_playerbot_manager_item.sql)。先确认 `item_template` 最大 entry 25818，`50000` 未占用；`item_template` 是 MyISAM，所以变更前备份整表：

```text
~/eluna-runtime/backups/playerbot-manager-item-20261224_073158/item_template_before.sql.gz
SHA-256 d82dedbf3a770d3211bcd25a371cefce1b8b3f512314b38e80805285d3d2c178
```

实际新行：

```text
entry=50000  name=机器人管理器  displayid=15150  class=15 subclass=0 InventoryType=0 Flags=64
quality=1 stackable=1 maxcount=1 bonding=1
spellid_1=18282 spelltrigger_1=0 spellcooldown_1=-1 spellcategory_1=0 spellcategorycooldown_1=-1
description=''
```

`spell_template.Id=18282` 已有英文 `Dummy Spell` / 中文 `假人法术`，`Effect1=3, Effect2=Effect3=0, CastingTimeIndex=1, ManaCost=0`。客户端 Spell.dbc 里没有 Description/ToolTip 文本（查 1.12 客户端 DBC），不是改炉石技能 8690，因此不会传送。`ITEM_EVENT_ON_USE` 返回 false 后该 dummy 不实际施放。

物品 SQL 连续执行两次验证幂等：仍 1 行、`custom_sql_patch_history` 1 条，字段未重复/未漂移。用服务器控制台 `.send items 大领主 "PlayerBots Manager" "Use this to manage PlayerBots. Type !bots for help." 50000:1` 寄出 1 个；`mail.id=1` 给角色 guid 2，`mail_items.item_template=50000`，`item_instance.guid=2087 itemEntry=50000 count=1`。角色可在邮箱领取。

## 踩坑：PlayerBots 施放物品技能导致 Eluna SIGSEGV

第一次启动成功（世界就绪、10 bots 在线）约 448 秒后 `mangosd` 崩溃。`logcat` 抓到的 tombstone 是 `SIGSEGV fault addr 0x28`，线程为 MapUpdater，backtrace 用 `llvm-symbolizer` 解析：

```text
Spell::GetWeakPtr() const
GetWeakPtrFor(Spell const*)
ElunaTemplate<Spell>::Push
Eluna::OnSpellCast(Player*, Spell*, bool)
Spell::cast
SpellEvent::Execute -> Player::Update -> Map::Update -> MapUpdater
```

原因：PlayerBots 的 `BotUseItemSpell::ForceSpellStart` 自己 `new SpellEvent(this)` 并 AddEvent，但没把该 event 写回基类 `Spell::m_spellEvent`。Eluna 的 Player ON_SPELL_CAST 钩子通过 `Spell::GetWeakPtr()` 访问 `m_spellEvent`，bot 使用物品施法时 m_spellEvent 为 nullptr 即崩溃。这是 PlayerBots + Eluna 的集成问题，不是 SQL/管理器菜单逻辑问题，也不影响普通未启用 PlayerBots 的旧构建。

修复（两处一起）：

- [`0003-playerbots-item-spell-event.patch`](../patches/eluna-cmangos/mod-playerbots-lua/0003-playerbots-item-spell-event.patch)：`BotUseItemSpell::ForceSpellStart` 在 new Event 后补 `m_spellEvent = Event;`，与核心 `Spell::SpellStart` 一致。
- [`0002-eluna-spell-weakptr-null-guard.patch`](../patches/eluna-cmangos/mod-playerbots-lua/0002-eluna-spell-weakptr-null-guard.patch)：`Spell::GetWeakPtr()` 在 m_spellEvent 为空时返回空 `unique_weak_ptr`；`GetWeakPtrFor(Spell*)` 对空 caster/obj 返回空，避免任何其他只用 `CheckCast`/自定义 Spell 路径再次空指针崩溃。

重新编译仅 7 个增量目标成功，live 新 `mangosd` SHA-256：`6a72a449ce7857decf4cd024b7fcfbaef58c061bf2b9b591ce1b14e0eef1e9d8`。第二次启动 caches 命中，07:47:03→07:47:24 约 21 秒到 `World initialized`；修复后的 PID 5830 连续运行 480 秒仍 `players=10`、`online_randombots=10`、RSS约955MB，已超过修前的448秒崩溃点且无新 SIGSEGV。随后又做了一次全停/手动启动（新 PID 11853），17秒到 World initialized，脚本 07:56:12 READY、退出码0，reload 后 API 自检仍正常。临时自测只原值设置 cheat、排一次 revive，返回 `setCheat=true reviveQueued=true activity=50`，测试脚本已删除。

## 部署与启动

新文件位置（live `~/eluna-build/install-termux`）：

```text
bin/mangosd                                新 PlayerBots + Lua bridge 二进制（旧版备份在 playerbots-enable-20261224_073246/mangosd.before-playerbots）
bin/lua_scripts/playerbots_manager.lua     管理器脚本
etc/aiplayerbot.conf                        10 bots 配置
etc/aiplayerbot.conf.dist / ahbot.conf.dist 上游模板
etc/ahbot.conf                              AhBot disabled
```

`~/start-cmangos.sh` 仍是手动启动 MariaDB+realmd+mangosd；不随 Termux 自动启动。启用 PlayerBots 后日志很长，45 秒且 `tail -n 500` 会误判就绪；脚本已改为记录启动前日志字节偏移、只搜新增内容，超时上限 300 秒，并保留相同 PID 的幂等 READY。更新脚本已在 live 验证重复运行立即 READY、退出码 0。完整启动/首次缓存耗时与注意见上。

## 复现所需公开文件

- `modules/mod-playerbots-lua/`：C++ bridge + Lua manager。
- `patches/eluna-cmangos/mod-playerbots-lua/0001-...`、`0002-...`、`0003-...`：Eluna 注册点、spell weakptr 防护、PlayerBots force-cast event 修复。
- `sql/mangos/z20261224_01_mangos_playerbot_manager_item.sql`：物品 50000。
- `configs/aiplayerbot.termux.overrides.conf`：Termux 适配配置。
- `scripts/termux/start-cmangos.sh`：并修好的手动启动脚本。
- `verification/playerbots/README.md`：构建、SQL、启动、API、崩溃修复和运行数据记录。
