# PlayerBots 50 bots + AoE attack spread switch（2026-12-24）

本记录对应 `docs/13-playerbots-and-lua-manager.md` 的“后续更新1/2”。全程 live 只有 `.reload`/临时 Lua 自检，没有重启 `mangosd`、没有踢真人。

## 1. PlayerBots 10 → 50

修改前 live `~/eluna-build/install-termux/etc/aiplayerbot.conf`（已先备份为 `~/eluna-runtime/backups/aiplayerbot.conf.before-50-*`）：

```ini
AiPlayerbot.MinRandomBots = 10
AiPlayerbot.MaxRandomBots = 10
```

修改并同步仓库 `configs/aiplayerbot.termux.overrides.conf` 后：

```ini
AiPlayerbot.MinRandomBots = 50
AiPlayerbot.MaxRandomBots = 50
AiPlayerbot.RandomBotAccountCount = 10
AiPlayerbot.RandomBotMaps = 0,1
```

临时脚本在 world thread 调用 `PlayerBots.ReloadConfig()`（热读，不重启）；日志：

```text
[pb-50-reload] before runtime=10..10 online=11
[pb-50-reload] reload_queued=true
```

几十秒后 bot 登录完成；数据库按 RNDBOT 账号统计在线51，运行时自检：

```text
[aoe-selftest] runtime target=50..50 max_allowed=50 random_online=51
```

上游异步登录队列会超过目标。首次临时脚本调用 `RandomCommand("logout Grusotre")`（只下线，不删角色）从51降到50：

```text
[pb-trim] before online=51
[pb-trim] logout Grusotre -> logout: Grusotre - ok
online_bots 50
```

但没过多久登录队列继续把其他 RNDBOT 角色补到59，运行时读取 `random_online=59` 而 `target=50..50 max_allowed=50`。等队列不再增长后，第二个一次性脚本把 `GetRandomBots()` 列表中超出的9个逐个 `logout`（同一个 `RandomCommand`，仍只下线不删角色）：

```text
[pb-trim2] before online=59
[pb-trim2] logout Nesterra -> logout: Nesterra - ok
[pb-trim2] logout Itklu -> logout: Itklu - ok
[pb-trim2] logout Kuluwa -> logout: Kuluwa - ok
[pb-trim2] logout Clata -> logout: Clata - ok
[pb-trim2] logout Sabineria -> logout: Sabineria - ok
[pb-trim2] logout Nilaedya -> logout: Nilaedya - ok
[pb-trim2] logout Ragnugs -> logout: Ragnugs - ok
[pb-trim2] logout Munjusan -> logout: Munjusan - ok
[pb-trim2] logout Bielah -> logout: Bielah - ok
online_bots 50
```

再静置30秒仍为 `online_bots 50`。删除 `zz_trim_bots_to_50.lua`/marker 后 `.reload eluna` 最终加载24个脚本、三 state `master=false`，检查：

```text
online_bots 50
bot_count_target 50
ctl.sh status: players=51（50 bots + 1 真人）chars=91
mangosd RSS ≈ 0.52 GB, available ≈ 7.6 GB / 15.5 GB, CPU avg ≈ 9.5%
```

`ai_playerbot_random_bots` 的 `owner=0,event='bot_count'` 值为50；`characters WHERE online=1` 的 RNDBOT 角色50、真人1。上游没有按超额主动踢 bot 的逻辑，所以用 `logout` 修剪；上游登录队列在配置/重启后会短暂超登，本次是通过等待队列稳定后再修剪到50，并验证不再回涨。临时 `zz_*.lua` 脚本和 marker 都已删除，最终 Eluna 加载24个脚本（原23 + 新增开关模块）。

## 2. AoE 攻击开关：默认关闭、三类可独立控制

新增/修改的 live 文件（也同步到了设备源码 `modules/` 和 notes 仓库）：

| 文件（`bin/lua_scripts/` 下） | 作用 | SHA-256 |
|---|---|---|
| `combat/aoe_attack_switch.lua` | `_G.AOEAttackSwitch` 状态模块、文件持久化 | `117b151825b14e7a14509b9262f18a76a03fcdf0f20d3cc3bbad4c75948b4d02` |
| `combat/aoe_attack_switch.state` | 默认状态文件 | 初始/最终内容见下 |
| `combat/melee_spread.lua` | 普通攻击：近战白字，加 channel 门控 | `e13fe4f3cca14b9e4e36d0673fb913200715fddeee6e2bc34adc5c51c104f10c` |
| `combat/spell_spread.lua` | 技能（`spell`）与远程自动攻击75/5019/2764（`ranged`） | `5651722267b61811a0d9426fd5f019617c8a53868f5ac9e46b5a709b8293039b` |
| `playerbots_manager.lua` | 主菜单 AoE 入口、分类开关页、`!aoe` 快捷命令 | `f7195fa90cdbeda827370c35fcddfd4610290677b1575fef318b7d2a72fc68ad` |

初始状态文件（`configs/aoe_attack_switch.state` 同内容）：

```ini
# AoE attack spread switch (default enabled=0/off)
enabled=0
melee=1
spell=1
ranged=1
```

`enabled=0` 总开关默认关；`melee`/`spell`/`ranged` 的分类预备值都是1，但总开关 false 时 `isChannelActive` 恒为 false。文件不存在/缺字段时 `enabled` 也回退 false。两个扩散脚本在事件入口和延迟50ms回调都检查对应 channel；关闭即 return。

### 加载日志（`.reload eluna` 后）

三个 map state 都出现：

```text
[Eluna]: Loaded and precompiled 24 scripts in 14 ms
[playerbots-manager] AoE switch boot: master=false melee=true spell=true ranged=true
[playerbots-manager] AoE switch boot: master=false melee=true spell=true ranged=true
[playerbots-manager] AoE switch boot: master=false melee=true spell=true ranged=true
```

### live 写入自检（从未打开总开关）

临时 one-shot 脚本调用真实 `AOEAttackSwitch` 模块（只在第一个 state 执行，marker 防重复）：

```text
[aoe-selftest] initial master=false melee=true spell=true ranged=true
[aoe-selftest] channel toggle off ok=true master=false melee=false
[aoe-selftest] restore melee_ok=true master_off_ok=true final master=false melee=true spell=true ranged=true
```

自检只把分类 `melee` 由1切到0再恢复1，并调用 `setEnabled(false)`，总开关全程 false，没有在 live 启用过任何扩散伤害；最终 state 文件恢复为 `enabled=0, melee=1, spell=1, ranged=1`。模块的 `io.open` 写临时文件 + `os.rename` 替换在 live `io` 库可用，返回值 true。随后删除临时脚本/marker，再 `.reload eluna` 确认加载24脚本、三 state 仍 master=false。

### SQL（窗口标题）

`sql/mangos/z20261224_03_mangos_aoe_spread_gossip_header.sql` 新增 `npc_text` + `locales_npc_text` ID59111：

```text
backup ~/eluna-runtime/backups/aoe-spread-switch-20261224_132309/npc_text_before.sql.gz
backup bytes=563694
backup sha256=947d5bc34eb3d6e67a620a9888a5502dcb404b22115feba45bd4619d4de4e5ca
npc_existing=0, locale_existing=0 before insert
run patch twice rc=0; npc_text 59111=1 row, locale=1 row, history=1
```

之后 live `.reload npc_text` + `.reload eluna`。`npc_text`/`locales_npc_text` 是 MyISAM，插入前已备份。

## 3. 控制方式

- **管理器对话窗口**：点击物品50000 → 主菜单 `AoE 攻击脚本：总开关 关（默认）| 已启用分类 3/3（点击管理）` → 子页：
  - 总开关：关（默认）（点击开启）
  - [开] 普通攻击：近战白字扩散 — 总开关关闭，不生效
  - [开] 技能：单体伤害技能/法术扩散 — 总开关关闭，不生效
  - [开] 远程：猎人自动射击 / 魔杖 / 投掷 — 总开关关闭，不生效
  - 返回主菜单。
  点击写 state 文件并刷新同一窗口，不刷聊天。
- **聊天快捷**：`!aoe` 切换总开关；`!aoe on` / `!aoe off` / `!aoe status`。只回一条居中 `SendNotification`；分类独立开关用窗口。
- **文件**：`/data/data/com.termux/files/home/eluna-build/install-termux/bin/lua_scripts/combat/aoe_attack_switch.state` 写 `enabled=1/0` 等；其他地图 state 最迟1秒内重读。

## 4. 验证范围说明

- 已验证：live 配置读取目标50..50、实际在线50；三个 map state 加载新模块且总开关false；state 文件写入/恢复/持久化；默认状态；不重启/不踢真人；SQL 幂等与备份。
- 未在 live 打开总开关制造真实伤害来回归扩散数值（避免在玩家在线时误伤），扩散逻辑保持原上游规则，只加早退门控；需要用户按需在管理器里开启后游戏内实测。

发布前最后一次 live 玩家操作记录（玩家主动打开新页面，没有点击任何开启开关）：

```text
967225:[playerbots-manager] gossip hello player=大领主 item=50000
968116:[playerbots-manager] gossip select player=大领主 action=16 code=
968230:[playerbots-manager] gossip select player=大领主 action=16 code=
```

action 16 是新增的 AoE 攻击脚本开关页入口。两次进入均无异常，之后 state 仍是 `enabled=0, melee=1, spell=1, ranged=1`，在线仍50，说明主菜单新入口与 59111 标题在真实客户端可打开，且默认关闭未被验证流程改变。
