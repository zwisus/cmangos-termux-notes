# 服务端 Lua / mod / RealHP / DBC 工具验证记录

以下为 2026-12-21 本次部署时在 Termux 与本机实际输出摘要；未上传含玩家名/地址的运行日志原文。

## 服务端部署

```text
live bin/mangosd sha256 = cb3ed379e358b7b4a1c68617e584028ce131bee87fd751abcc6fce718177a92c
backup dir = ~/eluna-runtime/backups/custom-lua-mods-20261221_141400/
backup contains old lua_scripts/, mangosd, mangosd.conf
sql row backup = ~/eluna-runtime/backups/custom-spells-20261221_141343/spell_template_rows_before.sql
```

部署脚本：

```text
ctl.sh restart
stopping: mangosd pid=20627
stopped: mangosd
stopping: realmd pid=20554
stopped: realmd
already running: mariadb
started: realmd pid=30685
started: mangosd pid=30850
restart_seconds=28
mysql=active mysql_pid=30365
```

启动验证：

```text
[Eluna]: Loaded and precompiled 22 scripts in 8 ms
[Eluna]: Executed 22 Lua scripts in 21 ms for map: -1, instance: 0
[BuffExtend] 已载入 65 个法术，覆盖 3 组增益
[DebuffClean] 已载入 1525 条负面光环，间隔 2000 ms
[PlayerTick] 已启动，基础间隔 50 ms
[custom_tooltip] 已注册物品查询拦截，配置条目数=0
[Speed] 非战斗加速已启用：跑速 250% / 泳速 300%，战斗恢复 100%
[Skill] 武器/护甲熟练自动学习已启用
[Reward] 保底奖励已启用，每 20 只有效击杀给 1 件，按最弱部位补
[PlayerTick] 注册回调 #1..#7
[Eluna]: Executed 22 Lua scripts ... map 0 / map 1
CMANGOS: World initialized
```

`22 scripts = 19 个自定义 .lua（17 普通 + 2 combat） + 3 个 Eluna .ext`。
重启后检查 `mangosd-console.log` 没有 `stack traceback`、`Lua error`、`kicked for`、`SpellSpread/MeleeSpread 出错` 等行。

live 二进制符号：

```text
0000000000c5bc90 T ModAoeLoot::OnLootCorpseOpened(Player*, Loot*)
0000000000c5ca4c T ModCombatSpread::OnOutgoingPacket(WorldSession const*, WorldPacket const&)
0000000000a0bad0 T Loot::AutoLootAll(Player*)
```

## SQL

`spell_template` 159 列；执行分支 `z9999_01_mangos_custom_spells.sql` 退出码 0。之后查询到：

```text
Id     SpellName                SpellName5   ManaCost  Effect1  IsServerSide
20154  Seal of Righteousness    正义圣印      20        6        0
50000  十字军打击                (空)          0         31       0
```

## 速度 ACK 修复

热重载旧二进制时日志出现：

```text
Player Xdgh ... kicked for incorrect speed (must be 14.166666 instead 14.166666)
```

随后应用 `patches/eluna-cmangos/compat/0001-speed-ack-float-tolerance.patch`（`FLT_EPSILON` → `0.01f` yard/s），增量构建 `build-speedfix.log` 退出码 0，部署并重启。重启后未见该 kick；实际客户端重连/加速由用户手动测试。

## RealHP

live `~/eluna-build/install-termux/etc/mangosd.conf` 行 1352：

```ini
Visibility.FogOfWar.Health  = 2
```

本地客户端 `F:\wow112\Interface\AddOns\RealHP` 的 `RealHP.lua` / `.toc` SHA-256 与分支 `contrib/addons/RealHP` 一致。

## DBC 编辑器 SFTP

```text
test_connection: 157 .dbc, 28,000,278 bytes, has Spell/SkillLineAbility, 0.47 s
pull #1: total=157 downloaded=157 unchanged=0 bytes=28,000,278 (26.7 MiB), 7.61 s
pull #2: downloaded=0 unchanged=157, 7.25 s
Spell.dbc sha256            be197208c231129d63854c33943953010c4977481870e88b3fcc58ea6e3ac930 (16,271,941 B)
SkillLineAbility.dbc sha256 3c09ed367dfbbc9e249e493ccc4dcd4d27cf1b781bed8f49ee2190dd612e586b (304,341 B)
schema check: ok, spec_count=159 db_count=159, 0.26 s
```

上传测试（隔离远程目录 `~/eluna-mod-work/sftp-push-test`）：`Spell.dbc` 与 `SkillLineAbility.dbc` 均上传成功，分别生成 `.bak.20261221_141712`，无 `.uploading` 残留，读回为新内容；测试目录已删除。未上传/修改服务器真实 DBC。

GUI 冒烟：用真实本机配置实例化 `SpellDbcTool.pyw` App，SFTP 控件和自动拉取入口正常；网络调用另用 stub 验证。未在 GUI 实际点击上传服务器真实 DBC。

## Termux 打开即启动（15:01–15:04 测试）

> 注意：以下为当时自动启动功能的历史测试；20:59 用户要求数据库和游戏服务器都不要随 Termux 启动，自动启动 hook 已从 `.bashrc` 移除，只保留手动 `~/start-cmangos.sh`。最终状态见 `docs/11-termux-game-autostart.md`。

设备重启后 `ctl.sh status` 全停（mysql=inactive，realmd/mangosd PID 空）。模拟交互式 shell 读取 `.bashrc` 自动触发启动脚本：

```text
15:01:46 start-cmangos --auto
starting: mariadb -> started pid=11247
started: realmd pid=11343
started: mangosd pid=11375
15:01:52 READY: MariaDB :3306, realmd :3724, mangosd :8085
```

发现并修复 flock 文件描述符被子守护进程继承的问题后，重新部署脚本并重置旧锁 inode。再次通过交互式 shell 自动启动已停止的 realmd/mangosd：

```text
15:03:42 start-cmangos --auto
already running: mariadb
started: realmd pid=13223
started: mangosd pid=13270
15:03:47 READY
```

之后手动执行 `~/start-cmangos.sh` 返回 0，输出 `already running` 与 `READY`；检查当前锁 inode 持有者数量为 0；`ctl.sh status`：mysql active、realmd/mangosd PID 13223/13270；Eluna 22 scripts、无 Lua 错误或 kick。
