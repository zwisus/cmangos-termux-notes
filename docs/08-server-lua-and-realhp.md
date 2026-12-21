# 08 · 服务端 Lua 脚本安装与 RealHP

来源：`zwisus/Eluna-CMaNGOS-Classic` 的 `custom-classic-mods` 分支（本次读取时 head `8a3a1a9d3073b932f4a560c19aab52d14c69c425`）。上游基线是 `Eluna-Ports/Eluna-CMaNGOS-Classic` `ef43bba`；分支自带的自定义 Eluna 子模块与上游 `1b06f28` 相比只多了 Item 的 `GetCustomData/SetCustomData`，而 item 词条已被排除，因此服务端现有的上游 Eluna 足够加载其余脚本。

## 1. 筛选结果

### 已安装到服务器的普通 Lua（17 个）

归档位置 [`lua/server/`](../lua/server/)：

| 目录/文件 | 作用 |
|---|---|
| `masterscript.lua` | 原分支版本：仅移除 ASCII 启动横幅，无业务逻辑 |
| `aura/buff_extend.lua` | 把战斗怒吼、荆棘、野性印记等候选增益延长到 120 分钟 |
| `aura/debuff_clean.lua` | 每 2 秒遍历 1525 条候选负面光环并清理玩家/宠物 debuff |
| `class/paladin.lua` | 圣骑士自动圣印、审判附带十字军审判、延长圣印时长、登录补学自定义技能 50000 |
| `core/cd.lua` | 公共冷却工具表 `Cd` |
| `core/player_tick.lua` | 公共玩家 tick 调度器 `PlayerTick`（50ms 基础，支持逐回调间隔） |
| `item/custom_tooltip.lua` | 通用物品查询包覆盖框架，当前 `CFG.items` 为空，仅注册拦截、不改任何物品；**不是词条系统** |
| `movement/speed.lua` | 非战斗 250% 跑速、300% 泳速；战斗恢复 100%（见下方 C++ 容差修复） |
| `pet/pet_core.lua` | 宠物生命周期、血量、光环管理 |
| `pet/pet_combat.lua` | 宠物自动攻击与仇恨管理 |
| `pet/pet_unlock.lua` | 非猎人/术士职业登录解锁宠物 |
| `reward/reward_pool.lua` | 保底装备池与部位/属性评分（纯查询库） |
| `reward/reward.lua` | 每 20 只有效击杀按最弱部位发一件装备 |
| `service/player_service.lua` | 自动回血/回蓝（按点数扣铜）和菜单潜行 |
| `skills/weapon_skill.lua` | 登录/升级自动学习本职业武器与护甲熟练 |
| `travel/hearthstone.lua` | 炉石免读条传送菜单（主城/旅馆/副本/BOSS） |
| `util/player_stats.lua` | 玩家战斗属性读取工具 `PlayerStats`（纯查询库） |

17 个文件全部保留原分支内容；`masterscript.lua` 覆盖上游带横幅的版本。脚本均保持原配置（包括原默认开启的功能），没有把原分支的测试文件或客户端插件装进服务端。

### 明确排除的 item 词条内容

- `contrib/lua_scripts/item/affix.lua`（1190 行 ItemAffix 多词条系统）——不安装。
- `contrib/addons/ItemAffix/` 客户端词条插件——不安装、不归档到本仓库。
- `contrib/tests/lua/test_affix_effects.lua` 词条测试——不安装。
- `sql/updates/characters/z9999_03_characters_custom_item_custom_data.sql` 及 `item_custom_data` 表——不创建、不导入。
- 自定义 Eluna 子模块中仅有的 `Item:GetCustomData/SetCustomData` C++ 改动——不应用；服务端继续用上游 Eluna `1b06f28`。
- `item/custom_tooltip.lua` 虽在 `item/` 目录，但它是独立的物品查询显示覆盖框架，配置为空、与词条掩码/ItemAffix 无调用关系，按“只排除 item 词条”保留；启动日志确认 `配置条目数=0`。

### 群体攻击不放在普通 Lua 安装里

`combat/spell_spread.lua`、`combat/melee_spread.lua` 归入独立 [`modules/mod-combat-spread/`](../modules/mod-combat-spread/)，随 mod 一起编译和安装，见 [`09-combat-spread-mod.md`](09-combat-spread-mod.md)。

## 2. Paladin 依赖的 SQL

[`sql/mangos/z9999_01_mangos_custom_spells.sql`](../sql/mangos/z9999_01_mangos_custom_spells.sql) 来自原分支 `sql/updates/mangos/`，包含：

- `20154` 正义圣印的修正行（含中文名/蓝耗/审判效果相关字段）；
- 新法术 `50000` 十字军打击（中文名，自定义圣骑士技能）。

执行前已把 `classicmangos.spell_template` 中 `Id IN (20154,50000)` 的旧行导出到设备本地备份 `~/eluna-runtime/backups/custom-spells-20261221_141343/spell_template_rows_before.sql`（581 字节）。在 live `classicmangos` 上执行 SQL 退出码 0；验证 `20154` 存在、`50000` 新行存在（中文名“十字军打击”），`spell_template` 仍为 159 列。未导入任何 item_custom_data SQL。

## 3. 服务端配置：RealHP 真实血量

RealHP 是客户端 AddOn，不是服务端 Lua。它要求 `mangosd.conf`：

```ini
Visibility.FogOfWar.Health = 2
```

原 live 配置为 `0`，已改为 `2`（行 1352）。这使服务端在单位更新字段中下发真实 `UNIT_FIELD_HEALTH/MAXHEALTH`，而不是 0–100 压缩值；能力值原本就是真实值，客户端 `UnitHealth/UnitMana` 可直接读取。RealHP 不依赖额外的 C++ 修改；本轮新增的 C++ 修改都是独立的 mod/兼容补丁，已在仓库归档。

客户端目录 `F:\wow112\Interface\AddOns\RealHP` 原本已有 `RealHP.lua` 和 `RealHP.toc`，SHA-256 与分支 `contrib/addons/RealHP/` 逐字节一致：

- `RealHP.lua`：`7f99a6b2c3ea2dc0603a13809062d32659dab893471587eeba5ba61e1516ee3f`
- `RealHP.toc`：`73fd43301a43c2d0bb7bf5f8edd64d26f6257d318d7383263bf176c755bdf02f`

因此不需要改客户端文件；已把这两个文件归档到 [`addons/RealHP/`](../addons/RealHP/)，并把服务端配置改成其前提。客户端若仍显示百分比，需要重新登录/清缓存让新配置生效。

## 4. C++ 内部修改的归档

本轮涉及的 C++ 内容全部独立保存，不混进 Lua：

| 内容 | 位置 | 是否部署 |
|---|---|---|
| AoE 拾取 mod（上一阶段） | `modules/mod-aoe-loot/` + `patches/eluna-cmangos/modules/0001..0003` | 是，本次新 mangosd 一并启用 |
| 群体攻击 mod 的 WorldSession 出站包钩子 | `modules/mod-combat-spread/` + `patches/eluna-cmangos/mod-combat-spread/0001-outgoing-packet-hook.patch` | 是 |
| 非战斗加速的客户端 ACK 浮点容差修复 | `patches/eluna-cmangos/compat/0001-speed-ack-float-tolerance.patch` | 是 |

速度容差的原因：热重载 Lua 后，`movement/speed.lua` 将跑速设为 2.5 倍，客户端回 ACK 的 float 舍入与服务端期望值相差约 1e-6；上游 `MovementHandler.cpp` 用 `FLT_EPSILON` 比较，日志出现 `kicked for incorrect speed (must be 14.166666 instead 14.166666)`。已将 `WorldSession::HandleForceSpeedChangeAck` 的容差从 `FLT_EPSILON` 改为 `0.01f` yard/s，仅用于吸收客户端 32 位浮点/网络舍入，位置与其它移动校验不变；重新编译部署并重启后尚无该 kick。实际游戏内加速/重连行为由服务器所有者手动验证。

## 5. 实际部署与验证

live 脚本目录：`~/eluna-build/install-termux/bin/lua_scripts`；部署前备份到 `~/eluna-runtime/backups/custom-lua-mods-20261221_141400/`（包含旧 `lua_scripts/`、`mangosd`、`mangosd.conf`）。

部署结果：

- 19 个自定义 Lua 文件：17 个普通脚本 + 2 个属于 combat mod 的 `combat/*.lua`；另有 3 个 Eluna `.ext`。
- live `bin/mangosd` 替换为包含 AoE + combat-spread + speed 容差的新二进制，SHA-256 `cb3ed379e358b7b4a1c68617e584028ce131bee87fd751abcc6fce718177a92c`；`nm -C` 找到 `ModAoeLoot::OnLootCorpseOpened`、`ModCombatSpread::OnOutgoingPacket`、`Loot::AutoLootAll` 符号。
- `ctl.sh restart` 退出码 0（28 秒）：MariaDB 保持原 PID，`realmd`/`mangosd` 新 PID 30685/30850；`World initialized`，3306/3724/8085 服务正常。
- Eluna 重启日志：`Loaded and precompiled 22 scripts in 8 ms`、`Executed 22 Lua scripts`（19 个 Lua + 3 个 `.ext`）。
- 自定义脚本启动日志确认：BuffExtend 65 个法术/3 组、DebuffClean 1525 条、PlayerTick 启动并注册 7 个回调、Speed 250%/300%、Skill 已启用、Reward 每 20 杀、custom_tooltip 配置条目数 0；无 Lua 报错/堆栈/kick。
- 游戏内玩法未由自动化代替测试；按用户要求由用户手动测试。

运行状态会变，以上 PID 是本次重启后的记录。
