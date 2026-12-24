# PlayerBots + mod-playerbots-lua 验证记录

验证日期 2026-12-24，设备 Termux aarch64，`mangosd` Commit base `ef43bba`，PlayerBots `dd197baded11a517c3f56e81b24abd866f2c349c`。

## 构建与部署

```text
cmake configure (BUILD_PLAYERBOTS=ON): rc=0
  Playerbots module source dir: .../Eluna-CMaNGOS-Classic/src/modules/PlayerBots
  Module discovered: mod-playerbots-lua
  Module mod-playerbots-lua: enabled
ninja first PlayerBots build: rc=0, 1064/1064
cmake --install build-playerbots: rc=0

live mangosd before PlayerBots: backed up as
  ~/eluna-runtime/backups/playerbots-enable-20261224_073246/mangosd.before-playerbots
live mangosd final SHA256:
  6a72a449ce7857decf4cd024b7fcfbaef58c061bf2b9b591ce1b14e0eef1e9d8
live lua_scripts/playerbots_manager.lua SHA256:
  4e29ba1c20e3c0010959fcfcadd2cf2ea3a83e2d92e83506c75b0ff1e459d699
live ~/start-cmangos.sh SHA256:
  eaee7ddcacd71f324a3bfc3dafb89406ecdb55a752f9f421592c9b015d7a19a7
```

## 数据库

备份目录 `~/eluna-runtime/backups/playerbots-enable-20261224_073246/`：

```text
classicmangos.sql.gz       23,268,622 bytes
  sha256 526bba28e4d15ba6ba526833310e68c36cc63c921736cfbf4c89c800ca70c605
classiccharacters.sql.gz       14,453 bytes
  sha256 4565139660308ac24d73a48b80f1c49bf3453c0ee6de6cff74f1694236d41211
classicrealmd.sql.gz             6,620 bytes
  sha256 9def27b20269106655d03cebd732435bad8012fc1ff31a83b316a1e71e5f1229
```

SQL 源目录 `src/modules/PlayerBots/sql`，全部 `rc=0`：

```text
characters/ai_playerbot_ahbot.sql            0s
characters/ai_playerbot_cache.sql            0s
characters/ai_playerbot_custom_strategy.sql  0s
characters/ai_playerbot_db_store.sql         0s
characters/ai_playerbot_names.sql            1s (2,220,611 bytes)
characters/ai_playerbot_random_bots.sql      1s
world/ai_playerbot_indexes.sql               0s
world/ai_playerbot_rpg_races.sql             0s
world/ai_playerbot_texts.sql                 0s (2,617,015 bytes)
world/classic/ai_playerbot_enchants.sql      0s
world/classic/ai_playerbot_named_location.sql 4s (7,875,110 bytes)
world/classic/ai_playerbot_travel_nodes.sql  3s (20,808,711 bytes)
world/classic/ai_playerbot_weightscales.sql  0s
world/classic/ai_playerbot_zone_level.sql    0s
```

## PlayerBots 首次启动

配置见 `configs/aiplayerbot.termux.overrides.conf` 与 docs13。设备内存 15,521 MiB total，首次启动前 available 约7 GiB。

```text
first start:      2026-12-24 07:36:52
AI Playerbot:     2026-12-24 07:36:58 Initializing AI Playerbot by ike3...
World initialized:2026-12-24 07:42:57 (约6分4秒)
bots online:      10 (characters.online=1, 全部 RNDBOT 账号)
realms:           2 accounts before -> 12 accounts after (10 RNDBOT)
characters:       1 before -> 91 after (10账号*9角色=90 bot)
RSS:              约 1.0–1.2 GiB while active
```

缓存增量（首次启动后）：

```text
ai_playerbot_equip_cache      1,059,748
ai_playerbot_rnditem_cache       63,440
ai_playerbot_tele_cache         169,097
ai_playerbot_item_info_cache      9,415
```

启动中已有的无关历史错误（少数任务文字 BroadcastTextID、creature_conditional_spawn、已有 zzz 等）不来自本次 PlayerBots SQL；关键日志为 `AI Playerbot initialized` 与 `CMANGOS: World initialized`。玩家创建的 `my_bots_online` 以真实玩家登录为准，当前在线计数 10 是随机 bots。

## Lua API 实机自检（`.reload eluna` 后）

`mangosd-console.log`：

```text
[Eluna]: Searching for scripts in `.../install-termux/bin/lua_scripts`
[Eluna]: Loaded and precompiled 23 scripts in 9 ms
[playerbots-manager] loaded gossip-window ui=2.0-gossip api=1.0.0 item=50000 (npc_text=59100..59110)
[playerbots-manager] API boot check: enabled=true random_online=10 bots_at_load=10
[Eluna]: Executed 23 Lua scripts in 76 ms for map: 0, instance: 0
```

同样 boot check 在每个 state（map0、map1、world -1）成功。说明 C++ 表、bot 查询、Player 对象回传、cheat 读取、诊断/客服 RemoteCommand 都无报错；无 Lua syntax error。

`PlayerBots` 暴露函数（与模块 README 一致）：`IsEnabled, GetVersion, GetStatus, GetBotInfo, GetBot, GetMyBots, GetRandomBots, Command, RandomCommand, AddBot, LogoutBot, OrderBot, GetHelp, GetRandomHelp, GetBotCheat, SetBotCheat, ReviveBot, RefreshBot, UpdateGearBot, RandomizeBot, TeleportBot, ChangeStrategyBot, ScheduleTeleportBot, ScheduleStrategyBot, SummonBot, RemoveRandomBot, MassRevive, MassRefresh, MassRandomize, SetActivityPercentage, SetBotPopulation, ReloadConfig, RemoteCommand, GetBotDiagnostics` 共34个，加 `PlayerBots.CHEAT` 常量。

## 机器人管理器物品 50000

应用前确认 `MAX(entry)=25818`，`entry=50000` 未有行；`item_template` 是 MyISAM，整表备份：

```text
~/eluna-runtime/backups/playerbot-manager-item-20261224_073158/item_template_before.sql.gz
sha256 d82dedbf3a770d3211bcd25a371cefce1b8b3f512314b38e80805285d3d2c178
```

应用并重跑 SQL 后只 1 行：

```text
entry 50000 | 机器人管理器 | displayid 15150 | quality 1 | class 15 | subclass 0
InventoryType 0 | Flags 64 | stackable 1 | maxcount 1 | bonding 1
spellid_1 18282 | spelltrigger_1 0 | spellcooldown_1 -1 | spellcategory_1 0 | spellcategorycooldown_1 -1
description ''
custom_sql_patch_history rows = 1
```

既有 `spell_template.Id=18282`：`Dummy Spell` / `假人法术`，Effect1=3 Effect2=0 Effect3=0，CastingTimeIndex=1，ManaCost=0；客户端 Spell.dbc 里 Description/ToolTip 空，没有传送效果。Lua `RegisterItemGossipEvent` 的 HELLO 返回 false，18282 不施放并打开对话窗口。

GM 邮件发放并验证：

```text
mail.id=1, receiver=2, receiver name=大领主, subject=PlayerBots Manager,
  has_items=1, checked=0
mail_items: mail_id=1, item_template=50000, receiver=2
item_instance.guid=2087, itemEntry=50000, count=1
```

角色登录后从邮箱领取并点击。第一次聊天栏文本版实测后，已按用户反馈重写为原生对话窗口；live 玩家点击日志见下节。

## 对话窗口（v2.0-gossip）实测与修复

用户反馈第一版点击物品后聊天栏出现大量信息，不是对话窗口。已删除聊天文本菜单实现，改为 Item Gossip：

```text
RegisterItemGossipEvent(50000, GOSSIP_EVENT_ON_HELLO, onItemGossipHello)
RegisterItemGossipEvent(50000, GOSSIP_EVENT_ON_SELECT, onItemGossipSelect)
player:GossipMenuAddItem(icon,label,SENDER,action[,true,prompt])
player:GossipSendMenu(npcTextId,item)
```

新 SQL `z20261224_02_mangos_playerbot_manager_gossip_ui.sql` 已应用：

```text
backup ~/eluna-runtime/backups/playerbot-manager-gossip-ui-20261224_130311/npc_text_before.sql.gz
backup bytes=562664
backup sha256=c1c6181abf972476b91788a547fc258577dd191ea39d30998846837407489eab
npc_text ids 59100..59110, locales_npc_text loc4 rows 11+11
npc_text/locales_npc_text engines MyISAM; backup before insert
run patch twice: each table 11 rows, history 1
```

live 执行 `.reload npc_text`（服务端显示 Re-Loading npc_text Table!）与 `.reload eluna`，未重启、未踢在线玩家。reload 输出：

```text
[Eluna]: Loaded and precompiled 23 scripts in 23 ms
[playerbots-manager] loaded gossip-window ui=2.0-gossip api=1.0.0 item=50000 (npc_text=59100..59110)
[playerbots-manager] API boot check: enabled=true random_online=10 bots_at_load=10
```

随后真实在线玩家 `大领主` 点击物品和窗口选项，服务端读到真实 Item Gossip 事件：

```text
253378:[playerbots-manager] gossip hello player=大领主 item=50000
253383:[playerbots-manager] gossip select player=大领主 action=9 code=
253389:[playerbots-manager] gossip select player=大领主 action=1 code=
253390:[playerbots-manager] gossip select player=大领主 action=1 code=
253393:[playerbots-manager] gossip select player=大领主 action=2001 code=
253408:[playerbots-manager] gossip select player=大领主 action=2002 code=
253411:[playerbots-manager] gossip select player=大领主 action=1 code=
253412:[playerbots-manager] gossip select player=大领主 action=1001 code=
253415:[playerbots-manager] gossip select player=大领主 action=1 code=
253416:[playerbots-manager] gossip select player=大领主 action=2001 code=
253420:[playerbots-manager] gossip select player=大领主 action=2002 code=
253421:[playerbots-manager] gossip select player=大领主 action=1 code=
253425:[playerbots-manager] gossip select player=大领主 action=4 code=
253438:[playerbots-manager] gossip select player=大领主 action=2002 code=
```

action 9=帮助，1=主菜单，2001/2002=随机机器人第1/2页，1001=我的机器人第1页，4=下指令页。`grep` 所有 `playerbots-manager` 行无 `gossip select error`，新脚本源码完全没有 `SendBroadcastMessage`；打开物品不再打印任何聊天文本菜单。新 live Lua SHA-256：`d7c5e23c28c312540625bc6b6fb8895b4b28fd90bff2017c06a6c693e053772a`。在线仍为 `players=11`（10 bots + 1 真人），服务未重启。

## 发现的 SIGSEGV 与修复

首次世界就绪约 448 秒后进程在 bot 施放 on-use 物品技能时崩溃。设备 `logcat` tombstone：`SIGSEGV, fault addr 0x28`，PC 0x17504a0，用 `llvm-symbolizer -e mangosd` 解为：

```text
Spell::GetWeakPtr() const
GetWeakPtrFor(Spell const*)
ElunaTemplate<Spell>::Push(Eluna*, Spell const*)
Eluna::OnSpellCast(Player*, Spell*, bool)
Spell::cast(bool)
SpellEvent::Execute(...)
EventProcessor::Update -> Unit::Update -> Player::Update -> Map::Update
```

根因：PlayerBots `BotUseItemSpell::ForceSpellStart` 里 `new SpellEvent(this)` 后未赋给 `Spell::m_spellEvent`，而 Eluna 在 `PLAYER_EVENT_ON_SPELL_CAST` 中用 `Spell::GetWeakPtr` 读取 `m_spellEvent->GetSpellWeakPtr()` 空指针。修复补丁 `0003-playerbots-item-spell-event.patch`（补赋值）+ `0002-eluna-spell-weakptr-null-guard.patch`（空值保护）；重编 7 增量步成功。

修复后第二次启动：

```text
start 07:47:03, World initialized 07:47:24 (约21秒，caches命中)
10 random bots online
reload Eluna -> API boot/bot check success (见上)
```

修复后的实例（PID 5830）已连续运行到 `ELAPSED=08:00`（480秒）仍为 `players=10`、
`online_randombots=10`、RSS约955MB，超过修前约448秒的崩溃点且没有新的 SIGSEGV。

另外用临时 `zz_playerbots_selftest.lua`（只对第一只 bot 原值设置 cheat、排一次 revive，
随后已从 live 删除并 reload）验证动作桥：

```text
[pb-selftest] bot=Avataria mask=0 setCheat=true reviveQueued=true activity=50
```

证明 `SetBotCheat`、`ReviveBot` 的 world-thread 队列、`SetActivityPercentage` 可调用；
没有留下测试脚本。最终脚本数 reload 后仍为23。

## 手动启动脚本

启用 PlayerBots 后首次启动长日志使旧 `tail -n 500 | grep World initialized` 误报 45s 超时。`scripts/termux/start-cmangos.sh` 改为启动前字节偏移、5分钟上限，并支持已运行同 PID 幂等 READY。live 重跑：

```text
already running: mariadb
already running: realmd pid=30711
already running: mangosd pid=5830
[2026-12-24 07:48:53] READY: MariaDB :3306, realmd :3724, mangosd :8085
idempotent_launcher_rc=0
```

脚本仍是用户手动执行，无 Termux 自动启动。

再做一次真实的全停/手动启动（新 PID 11853）验证非幂等分支：

```text
2026-12-24 07:55:33 started: realmd pid=11764; started: mangosd pid=11853
2026-12-24 07:55:50 AI Playerbot initialized / CMANGOS: World initialized
2026-12-24 07:56:12 READY: MariaDB :3306, realmd :3724, mangosd :8085
fresh_launcher_rc=0, players=10
```

随后 `.reload eluna` 的 API 自检仍显示 enabled=true、random_online=10、
bots_at_load=10、help=51、random_help=21、info_ok/player_ok=true，
`Loaded and precompiled 23 scripts`，无 Lua error。最终运行中 mangosd PID 11853。
